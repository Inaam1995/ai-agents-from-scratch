"""Why a model makes things up, and three ways to make it rarer, shown on a small open model.

1. It is asked for a fact it cannot know, five times, and writes five different dates.
2. A customer asks about the shop's rules. The model answers with nothing to go on, then with
   the returns policy in front of it, then with leave to say that the policy does not say.
3. All thirty customers: every answer has to quote the sentence of the policy it rests on, and
   code checks that the sentence is really there.

Run (the model starts by itself, and this takes about five minutes):
    docker compose run --rm examples python L5-why-llms-make-things-up/invent.py
It saves invent.json, which the video's pictures are drawn from.
"""
import json
import math
import os
import urllib.request
from pathlib import Path

from check import DESK, FORM, ONLY, QUOTE, ROLE, questions, supported

MODEL_URL = os.environ.get("LOCAL_MODEL_URL", "http://localhost:8080")
here = Path(__file__).parent
SHORT = " Answer in one or two sentences."
# Pick each token by rolling dice weighted by the scores, as in episode 1. A seed fixes the roll.
dice = {"temperature": 1.0, "top_k": 0, "top_p": 1.0, "min_p": 0.0}
likeliest = {"temperature": 0}


def ask(path, body):
    request = urllib.request.Request(MODEL_URL + path, json.dumps(body).encode(), {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(request))


def complete(text, tokens, **how):
    return ask("/completion", {"prompt": text, "n_predict": tokens, "cache_prompt": False, **how})


def as_chat(instructions, customer):
    """The text the model really gets: the instructions and the customer's message, in its chat format."""
    return ask("/apply-template", {"messages": [{"role": "system", "content": instructions}, {"role": "user", "content": customer}]})["prompt"]


def first_words(text):
    """The five likeliest ways to begin, with their chances."""
    top = complete(text, 1, n_probs=5, **likeliest)["completion_probabilities"][0]["top_logprobs"]
    return [{"token": t["token"], "percent": round(math.exp(t["logprob"]) * 100, 1)} for t in top]


def reply(instructions, customer, **how):
    text = as_chat(instructions + SHORT, customer)
    return {"reply": complete(text, 60, **{**likeliest, **how})["content"].strip(), "first": first_words(text)}


# 1. A fact it cannot know. The opening is the one from episode 1: the model has Dana's email
# and nothing else, and no order system to look in.
email = (here.parent / "L1-what-an-llm-does" / "email.txt").read_text()
opening = "Dear Dana,\n\nYour order #1042 was shipped on"
unknown = email + "\nReply from the shop:\n\n" + opening
shipped = {
    "opening": opening,
    "first": first_words(unknown),
    "tries": [complete(unknown, 12, seed=seed, **dice)["content"].split("\n")[0].split(". ")[0] for seed in range(1, 6)],
}
for text in shipped["tries"]:
    print(opening + text)

# 2. One customer, three desks. And a second customer, whose question the policy does not answer.
swap, canada = questions[0], questions[6]
desks = {"nothing": ROLE, "the policy": ROLE + DESK, "the policy, and leave to not know": ROLE + ONLY + DESK}
asked = [
    {"customer": customer["text"], "expected": customer["expected"], "desks": {name: reply(instructions, customer["text"]) for name, instructions in desks.items()}}
    for customer in (swap, canada)
]
# With nothing on its desk, the same question three more times, with the dice.
asked[0]["again"] = [complete(as_chat(ROLE + SHORT, swap["text"]), 40, seed=seed, **dice)["content"].strip().split("\n")[0] for seed in (1, 2, 4)]
for one in asked:
    print("\n" + one["customer"])
    for name, got in one["desks"].items():
        print(f"  with {name}: {got['reply']}")

# 3. All thirty, each answer as a form with the sentence it rests on. Then the check, in code.
# This small model does not always stop writing, so here each text in the form gets a limit.
short = {"type": "string", "maxLength": 200}
small_form = {**FORM, "properties": {**FORM["properties"], "quote": short, "reply": short}}
answers = []
for customer in questions:
    form = complete(as_chat(ROLE + ONLY + QUOTE + DESK, customer["text"]), 200, json_schema=small_form, **likeliest)["content"]
    answer = json.loads(form)
    answers.append({"id": customer["id"], **answer, "supported": supported(answer)})
passed = sum(answer["supported"] for answer in answers)
print(f"\n{passed} of {len(answers)} answers quote a sentence that is in the policy.")

result = {"model": "SmolLM2-360M-Instruct", "shipped": shipped, "asked": asked, "answers": answers, "supported": passed}
(here / "invent.json").write_text(json.dumps(result, indent=2) + "\n")

# The point of the episode, checked on every run: it writes a date it cannot know, and not the
# same one twice. And no answer gets past the check on a sentence that is not in the policy.
assert len(set(shipped["tries"])) > 1
assert all(supported(answer) == answer["supported"] for answer in answers)
