"""What this episode's two programs share, and episode 46 too: the thirty questions, the instructions the
answering model works from, how a question and its passages are laid out for a model to read, and
the shop's four documents cut into passages."""
import json
from pathlib import Path

here = Path(__file__).parent
shop = here.parent / "shop"
# The test set. 25 questions come with the words of a passage that answers them: any one of the
# phrases in "needs" will do. Five have none, because nothing in the shop's documents answers them.
questions = json.loads((shop / "rag_questions.json").read_text())
NOT_ENOUGH = "Not enough evidence."
TOP = 3  # how many passages go in front of the model

INSTRUCTIONS = (
    "You answer a customer of Oak & Wick, an online shop, in two or three sentences."
    " Use only the numbered passages you are given. After each thing you say, put the number of"
    f" the passage it rests on, like [2]. If the passages do not answer the question, reply only: {NOT_ENOUGH}"
)


def desk(passages, question):
    """What the answering model reads: its passages, numbered, and under them the question."""
    return "\n\n".join(f"[{n}] {text}" for n, text in enumerate(passages, 1)) + f"\n\nCustomer: {question}"


def found(question, passages):
    """Score one: was a passage that answers handed over? None when nothing answers."""
    if not question["needs"]:
        return None
    return any(words in text for words in question["needs"] for text in passages)


# The documents, cut into passages. A policy is cut at its blank lines, as in episode 10. The
# handbook is cut the same way, and each piece keeps the headings it stood under, as in episode 11.
passages = []
for name in ("returns_policy.md", "delivery_policy.md", "guarantee.md"):
    for paragraph in (shop / name).read_text().split("\n\n")[2:-1]:  # without the title, the date and the last line
        passages.append({"document": name, "text": paragraph.replace("**", "")})
above = []
for block in (shop / "handbook.md").read_text().split("\n\n")[2:-1]:
    if block.startswith("#"):
        level = len(block) - len(block.lstrip("#"))
        above = above[: level - 2] + [block.lstrip("# ")]
    else:
        passages.append({"document": "handbook.md", "text": " > ".join(above) + ". " + block})
