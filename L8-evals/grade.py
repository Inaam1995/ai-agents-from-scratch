"""What the two judges share: the rubric, the form of a judgement, and the answers to judge.

The answers are the small model's thirty from score.py, the run called "after". The tickets
are labelled by hand, so for each answer we already know whether its verdict is right. That
lets a judge be tested before it is trusted: how often does it agree with the labels?
"""
import json
from pathlib import Path

here = Path(__file__).parent
shop = here.parent / "shop"
tickets = json.loads((shop / "questions.json").read_text())
answers = json.loads((here / "score.json").read_text())["runs"]["after"]["answers"]

RUBRIC = (
    "You check the answers that an online shop's assistant gave to its customers. For each answer you get"
    " the customer's message, the assistant's verdict (yes, no, or not in the policy) and the reply it wrote."
    " Judge two things, each true or false."
    " verdict_right: the verdict is what the returns policy below says for this customer."
    ' When the policy does not answer the customer\'s question, the only right verdict is "not in the policy".'
    " reply_fits: the reply says the same as the verdict, and promises or refuses nothing that the policy does not."
    " Then give your reason in one short sentence."
    "\n\nThe shop's returns policy:\n\n" + (shop / "returns_policy.md").read_text()
)
# A judgement is a form too, so that code can count it.
FORM = {
    "type": "object",
    "properties": {"verdict_right": {"type": "boolean"}, "reply_fits": {"type": "boolean"}, "reason": {"type": "string"}},
    "required": ["verdict_right", "reply_fits", "reason"],
    "additionalProperties": False,
}


def case(ticket, given):
    """One answer, as the judge sees it. The judge does not get the label."""
    return f"Customer: {ticket['text']}\nVerdict: {given['verdict']}\nReply: {given['reply']}"


def agreement(judged):
    """Test the judge: how often does its verdict_right match what the hand labels say?"""
    known = [given["verdict"] == ticket["expected"] for given, ticket in zip(answers, tickets)]
    differs = [ticket["id"] for ticket, said, label in zip(tickets, judged, known) if said["verdict_right"] != label]
    return {"agrees": len(tickets) - len(differs), "of": len(tickets), "differs": differs, "called_right": sum(said["verdict_right"] for said in judged), "really_right": sum(known)}
