"""What this episode's two programs share: the questions, the instructions, the form, and the check.

The check is the third fix: an answer has to quote the sentence of the policy it rests on,
and code looks whether that sentence is really there. Test it by itself:
    docker compose run --rm --no-deps examples python L5-why-llms-make-things-up/check.py
"""
import json
import re
from pathlib import Path

shop = Path(__file__).parent.parent / "shop"
policy = (shop / "returns_policy.md").read_text()
questions = json.loads((shop / "questions.json").read_text())  # thirty customers, one question each

ROLE = "You answer customers of Oak & Wick, an online shop that sells lamps and picture frames."
# Fix 1: the facts go on the desk.
DESK = "\n\nThe shop's returns policy:\n\n" + policy
# Fix 2: it may say that it does not know.
ONLY = " Answer only from the returns policy below. If the policy does not answer the customer, say that you do not know."
# Fix 3: it has to show where its answer is from, so that the answer can be checked.
QUOTE = (
    ' Give a verdict: "yes" or "no" to what the customer asks.'
    " Copy the one sentence of the policy that your answer rests on, word for word."
    ' If no sentence answers the customer, leave the quote empty and give the verdict "not in the policy".'
    " Then write the reply to the customer, in one or two sentences."
)
# An answer comes back as a form (episode 4): the sentence it rests on, a verdict, and the reply.
FORM = {
    "type": "object",
    "properties": {
        "quote": {"type": "string"},
        "verdict": {"enum": ["yes", "no", "not in the policy"]},
        "reply": {"type": "string"},
    },
    "required": ["quote", "verdict", "reply"],
    "additionalProperties": False,
}


def plain(text):
    """The text without its bold marks, with every run of white space as one space."""
    return re.sub(r"\s+", " ", text.replace("**", "")).strip()


def supported(answer):
    """Fix 3: is the sentence this answer quotes really in the policy?"""
    quote = plain(answer["quote"])
    if not quote:  # nothing quoted: fine only for an answer that says the policy does not say
        return answer["verdict"] == "not in the policy"
    return len(quote) >= 20 and quote in plain(policy)  # a word or two is not a sentence


if __name__ == "__main__":
    real = "We do not swap one item for another."
    assert supported({"quote": real, "verdict": "no", "reply": ""})
    assert supported({"quote": "We do not swap\n one item  for another.", "verdict": "no", "reply": ""})  # spacing does not matter
    assert not supported({"quote": "Yes, you can swap your lamp for a different colour.", "verdict": "yes", "reply": ""})  # made up
    assert not supported({"quote": "We do", "verdict": "yes", "reply": ""})  # too short to be a sentence
    assert supported({"quote": "", "verdict": "not in the policy", "reply": ""})
    assert not supported({"quote": "", "verdict": "yes", "reply": ""})  # a yes with nothing to show for it
    assert all(q["rule"] is None or supported({"quote": q["rule"], "verdict": q["expected"], "reply": ""}) for q in questions)
    print("The check works: a real sentence passes, a made-up one does not.")
