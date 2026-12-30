"""Season 2's search, as one function the agent can use as a tool.

The shop's four documents are cut into passages as in episode 13, and a question is compared
with each passage by meaning, as in episode 9. The three passages most like it come back.
"""
import json
import os
import urllib.request
from pathlib import Path

EMBEDDER_URL = os.environ.get("EMBEDDER_URL", "http://localhost:8080")
shop = Path(__file__).parent.parent / "shop"


def embed(texts):
    """Each text as a list of numbers, twenty texts to a request."""
    vectors = []
    for start in range(0, len(texts), 20):
        request = urllib.request.Request(EMBEDDER_URL + "/v1/embeddings", json.dumps({"input": texts[start : start + 20]}).encode(), {"content-type": "application/json"})
        vectors += [item["embedding"] for item in json.load(urllib.request.urlopen(request))["data"]]
    return vectors


# A policy is cut at its blank lines. The handbook is cut the same way, and each piece keeps
# the headings it stood under.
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
vectors = embed([passage["text"] for passage in passages])


def search_policies(question: str):
    """Search the shop's policies and handbook. Returns the three passages most like the question."""
    asked = embed([question])[0]
    alike = lambda vector: sum(x * y for x, y in zip(asked, vector))
    return [passages[i] for i in sorted(range(len(passages)), key=lambda i: -alike(vectors[i]))[:3]]
