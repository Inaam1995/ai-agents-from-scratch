"""Is it actually good? A test set, a scorer, and a score before and after a change.

The test set is thirty customers' questions about returns. Each was labelled by hand with what
the shop's policy says: yes, no, or not in the policy. A small open model answers all thirty,
then answers them again after one change to how it is asked. A check in code counts how many
verdicts match the labels, and says what a score has to beat before it means anything.

Run (the model starts by itself, and this takes about six minutes):
    docker compose run --rm examples python L8-evals/score.py
It saves score.json, which the video's pictures are drawn from.
"""
import json
import math
import os
import urllib.request
from pathlib import Path

MODEL_URL = os.environ.get("LOCAL_MODEL_URL", "http://localhost:8080")
here = Path(__file__).parent
shop = here.parent / "shop"
tickets = json.loads((shop / "questions.json").read_text())  # the test set: thirty, labelled by hand
VERDICTS = ["yes", "no", "not in the policy"]

# What is being tested: the instructions the assistant works from.
PROMPT = (
    "You answer customers of Oak & Wick, an online shop that sells lamps and picture frames."
    " Answer only from the returns policy below. If the policy does not answer the customer,"
    ' the verdict is "not in the policy".'
    "\n\nThe shop's returns policy:\n\n" + (shop / "returns_policy.md").read_text()
)
# An answer is a form (episode 4): a verdict that code can check, and the reply to send.
verdict, reply = {"enum": VERDICTS}, {"type": "string", "maxLength": 200}
# The change that is tested: the same form, with the reply written before the verdict is given.
forms = {
    "before": {"verdict": verdict, "reply": reply},
    "after": {"reply": reply, "verdict": verdict},
}


def ask(path, body):
    request = urllib.request.Request(MODEL_URL + path, json.dumps(body).encode(), {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(request))


def answer(ticket, fields):
    """One ticket, answered by the small model in the given form."""
    form = {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
    text = ask("/apply-template", {"messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": ticket["text"]}]})["prompt"]
    return json.loads(ask("/completion", {"prompt": text, "json_schema": form, "n_predict": 120, "temperature": 0, "cache_prompt": False})["content"])


def score(answers):
    """The scorer: how many answers give the verdict that the label expects."""
    pairs = zip(answers, tickets)
    return sum(given["verdict"] == ticket["expected"] for given, ticket in pairs)


def guessing(share=0.9):
    """The scores that someone who picks one of the three verdicts blindly lands in, nine times in ten."""
    n, p = len(tickets), 1 / len(VERDICTS)
    chance = [math.comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(n + 1)]
    low = high = round(n * p)
    while sum(chance[low : high + 1]) < share:
        low, high = low - 1, high + 1
    return {"low": low, "high": high, "share": round(sum(chance[low : high + 1]), 2)}


runs = {}
for name, fields in forms.items():
    answers = [answer(ticket, fields) for ticket in tickets]
    runs[name] = {"right": score(answers), "answers": [{"id": ticket["id"], **given} for ticket, given in zip(tickets, answers)]}
    print(f"{name:7} {runs[name]['right']:2} of {len(tickets)} right")

# Two things any score has to beat: one verdict for everyone, and blind guessing.
same_for_all = {v: score([{"verdict": v}] * len(tickets)) for v in VERDICTS}
blind = guessing()
print(f"Saying one verdict to everyone scores {same_for_all}. Blind guessing scores {blind['low']} to {blind['high']}, {blind['share']:.0%} of the time.")

# The answers Claude gave these same thirty customers in episode 6, scored by the same scorer.
claude = json.loads((here.parent / "L5-why-llms-make-things-up" / "grounded.json").read_text())
if claude:
    claude = {"right": score(claude["answers"]), "missed": [given["id"] for given, ticket in zip(claude["answers"], tickets) if given["verdict"] != ticket["expected"]]}
    print(f"Claude's answers from episode 6: {claude['right']} of {len(tickets)} right. Missed: {claude['missed'] or 'none'}")

result = {"model": "SmolLM2-360M-Instruct", "tickets": len(tickets), "runs": runs, "same_for_all": same_for_all, "guessing": blind, "claude": claude}
(here / "score.json").write_text(json.dumps(result, indent=2) + "\n")

# The scorer, checked on every run: the labels score thirty against themselves, and one
# verdict for everyone scores what the test set holds of it.
assert score([{"verdict": ticket["expected"]} for ticket in tickets]) == len(tickets)
assert sum(same_for_all.values()) == len(tickets)
