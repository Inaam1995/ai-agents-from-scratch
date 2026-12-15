"""Will a year of support email fit in one call? Count it, send it anyway, see what a full
desk loses, and then do the job in pieces.

It uses a small open model that runs on a laptop, because its limit is small enough to reach:
8,192 tokens. Run (the model starts by itself, and one run takes about ten minutes):
    docker compose run --rm examples python L2-tokens-and-context-windows/window.py
It saves window.json, the numbers the video's pictures are drawn from.
"""
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

MODEL_URL = os.environ.get("LOCAL_MODEL_URL", "http://localhost:8080")
here = Path(__file__).parent
emails = json.loads((here.parent / "shop" / "emails.json").read_text())

ROLE = "You answer questions about the support emails of a small online shop."
SUMMARISE = "What do these customers write about most? Answer in two short sentences."
RECALL = "What is the order number of Dana's desk lamp? Answer with the number only."
ANSWER = 80  # tokens kept free for the model's answer: it is written on the same desk


def ask(path, body=None):
    """One request to the model's server. A refusal comes back as its error message."""
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(MODEL_URL + path, data, {"content-type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(request))
    except urllib.error.HTTPError as refusal:
        return json.load(refusal)


def show(email):
    """An email as the model reads it."""
    return f"{email['date']}, from {email['from']}\nSubject: {email['subject']}\n{email['body']}\n\n"


def read(some):
    """These emails as one text."""
    return "".join(map(show, some))


def count(text):
    return len(ask("/tokenize", {"content": text})["tokens"])


def chat(text, question):
    """Ask a question about this text. Tokens are counted on the way in and on the way out."""
    started = time.time()
    messages = [{"role": "system", "content": ROLE}, {"role": "user", "content": text + question}]
    reply = ask("/v1/chat/completions", {"messages": messages, "max_tokens": ANSWER, "temperature": 0, "cache_prompt": False})
    return {
        "reply": reply["choices"][0]["message"]["content"].strip(),
        "tokens_in": reply["usage"]["prompt_tokens"],
        "tokens_out": reply["usage"]["completion_tokens"],
        "seconds": round(time.time() - started, 1),
    }


# 1. Count. The window is the size of the desk: everything the model can see at once.
window = ask("/props")["default_generation_settings"]["n_ctx"]
sizes = [count(show(email)) for email in emails]
year = read(emails)
print(f"{len(emails)} emails, {len(year.split())} words, {sum(sizes)} tokens. The window holds {window}.")

# 2. Send the whole year anyway. The server refuses, and says why.
refused = ask("/completion", {"prompt": year + SUMMARISE, "n_predict": ANSWER})["error"]
print("Sent it all:", refused["message"])


# 3. What a full desk loses. Dana's email is the first of the year. Put some emails on the desk
# and ask for her order number, which only her email holds.
def fitting(some, room):
    """As many of these emails as fit in `room` tokens, in the order given."""
    kept = []
    for email in some:
        room -= sizes[email["id"] - 1]
        if room < 0:
            break
        kept.append(email)
    return kept


def recall(name, desk):
    answer = chat(read(desk), RECALL)
    wrote = re.search(r"\d+|$", answer["reply"]).group()  # the number in its answer, if it gave one
    print(f"{name}: {len(desk)} emails, {answer['tokens_in']} tokens, {answer['seconds']} s. It answered: {answer['reply']}")
    on_desk = {"name": name, "emails": len(desk), "first": desk[0]["id"], "since": desk[0]["date"]}
    return {**on_desk, **answer, "wrote": wrote, "right": wrote == "1042"}


room = window - ANSWER - count(ROLE + RECALL) - 40  # 40 for the marks a chat puts round each message
desks = [
    recall("a few emails", emails[:10]),
    recall("the newest that fit", fitting(reversed(emails), room)[::-1]),  # the oldest fall off: Dana's is gone
    recall("the oldest that fit", fitting(emails, room)),  # Dana's is on the desk, at the far end
]

# 4. In pieces. Each piece is far smaller than the window, so it fits with room to spare.
PIECE = 1000  # tokens of email in one piece
pieces, used = [[]], 0
for email, size in zip(emails, sizes):
    if used + size > PIECE:  # the next email will not fit: start a new piece
        pieces.append([])
        used = 0
    pieces[-1].append(email)
    used += size

notes = [chat(read(piece), SUMMARISE) for piece in pieces]  # one call for each piece
together = "\n".join(note["reply"] for note in notes) + "\n\n"
summary = chat(together, SUMMARISE)  # and one more call, on the notes
print(f"{len(pieces)} pieces. Then, from the notes:\n{summary['reply']}")

result = {
    "model": {"name": "SmolLM2-360M-Instruct", "window": window},
    "year": {"emails": len(emails), "words": len(year.split()), "tokens": sum(sizes)},
    "sizes": sizes,  # the tokens of each email, in order
    "refused": refused,
    "question": RECALL,
    "desks": desks,
    "piece": PIECE,
    "pieces": [
        {"emails": len(piece), "from": piece[0]["date"], "to": piece[-1]["date"], **note}
        for piece, note in zip(pieces, notes)
    ],
    "summary": summary,
}
(here / "window.json").write_text(json.dumps(result, indent=2) + "\n")

# The point of the episode, checked on every run: the year does not fit, every piece does, and
# the model knows Dana's order number only while her email is on a desk it can take in.
assert refused["type"] == "exceed_context_size_error" and sum(sizes) > window
assert all(note["tokens_in"] + ANSWER <= window for note in notes + [summary])
assert desks[0]["right"] and not desks[1]["right"]
