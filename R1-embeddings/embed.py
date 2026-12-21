"""Turn text into lists of numbers, and find the texts that mean nearly the same.

A small embedding model turns each of the shop's 200 emails into 384 numbers. Texts that mean
similar things get similar numbers. So the emails nearest to a new question are found by
arithmetic, even when they share no word with it.

Run (the embedding model starts by itself, and this takes about half a minute):
    docker compose run --rm examples python R1-embeddings/embed.py
It saves embed.json, which the video's pictures are drawn from.
"""
import json
import math
import os
import time
import urllib.request
from pathlib import Path

EMBEDDER_URL = os.environ.get("EMBEDDER_URL", "http://localhost:8080")
here = Path(__file__).parent
emails = json.loads((here.parent / "shop" / "emails.json").read_text())  # 200, each with a topic


def embed(texts):
    """Each text as a list of numbers. The model makes every list one unit long."""
    body = json.dumps({"input": texts}).encode()
    request = urllib.request.Request(EMBEDDER_URL + "/v1/embeddings", body, {"content-type": "application/json"})
    return [item["embedding"] for item in json.load(urllib.request.urlopen(request))["data"]]


def alike(a, b):
    """How alike two texts are: near 1 for the same meaning, lower for others."""
    return sum(x * y for x, y in zip(a, b))


def nearest(question, top=3):
    """The emails that are most like the question, best first."""
    asked = embed([question])[0]
    ranked = sorted(range(len(emails)), key=lambda i: -alike(asked, vectors[i]))
    return asked, ranked[:top], ranked


def flat(points, axes=2):
    """A map of the points: the two directions along which they differ most. Returns how to place a point."""
    middle = [sum(column) / len(points) for column in zip(*points)]
    rest = [[x - m for x, m in zip(point, middle)] for point in points]
    directions = []
    for _ in range(axes):
        along = [1.0] * len(middle)
        for _ in range(50):  # each round turns `along` further towards the widest spread
            spread = [alike(row, along) for row in rest]
            along = [sum(s * row[k] for s, row in zip(spread, rest)) for k in range(len(middle))]
            length = math.sqrt(alike(along, along))
            along = [a / length for a in along]
        directions.append(along)
        rest = [[x - alike(row, along) * a for x, a in zip(row, along)] for row in rest]  # take that spread out
    return lambda point: [round(alike([x - m for x, m in zip(point, middle)], along), 4) for along in directions]


# 1. Three sentences. Two say the same thing with no word in common.
sentences = ["I want my money back.", "Please refund me.", "Where is my parcel?"]
three = embed(sentences)
pairs = [{"a": sentences[a], "b": sentences[b], "alike": round(alike(three[a], three[b]), 3)} for a, b in ((0, 1), (0, 2), (1, 2))]
for pair in pairs:
    print(f"{pair['alike']:.3f}  {pair['a']}  |  {pair['b']}")

# 2. All 200 emails, twenty at a time.
started = time.time()
vectors = []
for first in range(0, len(emails), 20):
    vectors += embed([email["subject"] + "\n" + email["body"] for email in emails[first : first + 20]])
seconds = round(time.time() - started, 1)
print(f"{len(vectors)} emails, {len(vectors[0])} numbers each, in {seconds} s")

# 3. Do emails on the same topic end up near each other? For each email, find the one most like it.
same = sum(emails[max((j for j in range(len(emails)) if j != i), key=lambda j: alike(vectors[i], vectors[j]))]["topic"] == emails[i]["topic"] for i in range(len(emails)))
print(f"For {same} of {len(emails)} emails, the most alike email has the same topic.")

# 4. A map for the video: 384 directions squeezed onto two. Much is lost on the way, so count
# again how many emails still have one of their own topic as the nearest point.
place = flat(vectors)
spots = [place(vector) for vector in vectors]
apart = lambda a, b: (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
same_on_map = sum(emails[min((j for j in range(len(emails)) if j != i), key=lambda j: apart(spots[i], spots[j]))]["topic"] == emails[i]["topic"] for i in range(len(emails)))
print(f"On the flat map that is still true for {same_on_map} of {len(emails)}.")

# 5. Three new questions, each put in its own words. The three nearest emails to each.
questions = []
for question in ["The frame turned up with cracked glass.", "Can I still change where my order is sent?", "How do I get my money back?"]:
    asked, top, _ = nearest(question)
    questions.append({"text": question, "at": place(asked), "nearest": [{"id": emails[i]["id"], "topic": emails[i]["topic"], "subject": emails[i]["subject"], "body": emails[i]["body"], "alike": round(alike(asked, vectors[i]), 3)} for i in top]})
    print("\n" + question)
    for found in questions[-1]["nearest"]:
        print(f"   {found['alike']:.3f}  {found['topic']:22} {found['body'][:70]}")

# 6. The catch: an exact string. One email holds order #1042. Where does a search for it land?
number = "#1042"
holders = [i for i, email in enumerate(emails) if number in email["body"]]
_, top, ranked = nearest("order " + number)
exact = {
    "question": "order " + number,
    "holders": len(holders),
    "rank": ranked.index(holders[0]) + 1,
    "nearest": [{"id": emails[i]["id"], "topic": emails[i]["topic"], "body": emails[i]["body"]} for i in top],
}
print(f"\n'{exact['question']}': the one email with {number} in it comes {exact['rank']}th of {len(emails)}.")

result = {
    "model": "bge-small-en-v1.5",
    "numbers": len(vectors[0]),
    "first": [round(x, 3) for x in three[0][:8]],  # the start of one list, to show what one looks like
    "pairs": pairs,
    "seconds": seconds,
    "same_topic": same,
    "same_topic_on_map": same_on_map,
    "emails": [{"id": email["id"], "topic": email["topic"], "at": spot} for email, spot in zip(emails, spots)],
    "questions": questions,
    "exact": exact,
}
(here / "embed.json").write_text(json.dumps(result, indent=1) + "\n")

# The point of the episode, checked on every run: the two sentences that mean the same are more
# alike than either is to the third. And every question's nearest emails share one topic.
assert pairs[0]["alike"] > max(pairs[1]["alike"], pairs[2]["alike"])
assert all(len({found["topic"] for found in question["nearest"]}) == 1 for question in questions)
