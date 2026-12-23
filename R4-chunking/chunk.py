"""Cut one document into pieces four ways, and measure which way finds the right piece.

The document is the shop's customer handbook. Ten questions each come with the words that
answer them. A way of cutting scores a hit when those words are in the three pieces that the
search puts first (the search is episode 9's).

1. A piece every so many characters, at several sizes.
2. A piece for each paragraph or table.
3. The same pieces, each with a note of where it came from: the headings above it.
4. The same pieces, each with a note that a small model wrote with the whole handbook in front of it.

Run (the two local models start by themselves, and this takes about three and a half minutes):
    docker compose run --rm examples python R4-chunking/chunk.py
It saves chunk.json, which the video's pictures are drawn from.
"""
import json
import os
import urllib.request
from pathlib import Path

EMBEDDER_URL = os.environ.get("EMBEDDER_URL", "http://localhost:8080")
MODEL_URL = os.environ.get("LOCAL_MODEL_URL", "http://localhost:8080")
here = Path(__file__).parent
shop = here.parent / "shop"
handbook = (shop / "handbook.md").read_text()
questions = json.loads((shop / "handbook_questions.json").read_text())
TOP = 3  # how many pieces the search hands over


def post(url, body):
    request = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(request))


def embed(texts):
    return [item["embedding"] for start in range(0, len(texts), 20) for item in post(EMBEDDER_URL + "/v1/embeddings", {"input": texts[start : start + 20]})["data"]]


def alike(a, b):
    return sum(x * y for x, y in zip(a, b))


def by_size(text, size):
    """1. A piece every `size` characters, wherever that falls."""
    return [{"text": text[start : start + size]} for start in range(0, len(text), size)]


def by_paragraph(text):
    """2. A piece for each paragraph or table. A heading says where its pieces came from."""
    pieces, above = [], []
    for block in text.split("\n\n"):
        if block.startswith("#"):
            level = len(block) - len(block.lstrip("#"))
            above = above[: level - 1] + [block.lstrip("# ")]
        else:
            pieces.append({"text": block, "from": " > ".join(above)})
    return pieces


def with_note(pieces, note):
    """3 and 4. The same pieces, each found by its note and its own words together."""
    return [{**piece, "note": note(piece)} for piece in pieces]


# Anthropic's prompt for a note on each piece, word for word ("Introducing Contextual Retrieval", 2024).
# The model reads the whole document, and then the piece.
SITUATE = """<document>
{{WHOLE_DOCUMENT}}
</document>
Here is the chunk we want to situate within the whole document
<chunk>
{{CHUNK_CONTENT}}
</chunk>
Please give a short succinct context to situate this chunk within the overall document for the purposes of improving search retrieval of the chunk. Answer only with the succinct context and nothing else."""


def written_note(piece):
    """4. A note in the small model's own words, written with the whole handbook in front of it."""
    asked = [{"role": "user", "content": SITUATE.replace("{{WHOLE_DOCUMENT}}", handbook).replace("{{CHUNK_CONTENT}}", piece["text"])}]
    text = post(MODEL_URL + "/apply-template", {"messages": asked})["prompt"]
    return post(MODEL_URL + "/completion", {"prompt": text, "n_predict": 100, "temperature": 0, "cache_prompt": False})["content"].strip()


def measure(pieces):
    """How many of the ten questions find everything they need in the three pieces put first."""
    numbers = embed([(piece.get("note", "") + "\n" + piece["text"]).strip() for piece in pieces])
    asked = embed([question["question"] for question in questions])
    results = []
    for question, vector in zip(questions, asked):
        first = sorted(range(len(pieces)), key=lambda i: -alike(vector, numbers[i]))[:TOP]
        has = lambda count: all(words in " ".join(pieces[i]["text"] for i in first[:count]) for words in question["needs"])
        results.append({"id": question["id"], "hit": has(TOP), "hit_with_one": has(1), "first": first})
    hits = sum(result["hit"] for result in results)
    # How much text reaches the model: the three pieces of each question, on average.
    handed = round(sum(len(pieces[i]["text"]) for result in results for i in result["first"]) / len(results))
    return {"pieces": len(pieces), "hits": hits, "hits_with_one": sum(result["hit_with_one"] for result in results), "characters_handed_over": handed, "questions": results}


paragraphs = by_paragraph(handbook)
ways = {
    "every 300 characters": by_size(handbook, 300),
    "by paragraph": paragraphs,
    "by paragraph, with where it came from": with_note(paragraphs, lambda piece: piece["from"]),
    "by paragraph, with a note the small model wrote": with_note(paragraphs, written_note),
}
measured = {}
for name, pieces in ways.items():
    measured[name] = {**measure(pieces), "all": pieces}
    print(f"{measured[name]['hits']:2} of {len(questions)} with three pieces, {measured[name]['hits_with_one']:2} with one  {name}  ({len(pieces)} pieces, {measured[name]['characters_handed_over']} characters handed over)")

# No size is right everywhere: the same cut at other sizes.
sizes = [{"size": size, **{key: value for key, value in measure(by_size(handbook, size)).items() if key != "questions"}} for size in (150, 300, 600, 1200)]
for one in sizes:
    print(f"{one['hits']:2} of {len(questions)} with three pieces, {one['hits_with_one']:2} with one  every {one['size']} characters  ({one['pieces']} pieces, {one['characters_handed_over']} characters handed over)")

result = {"embedder": "bge-small-en-v1.5", "model": "SmolLM2-360M-Instruct", "characters": len(handbook), "questions": questions, "top": TOP, "ways": measured, "sizes": sizes}
(here / "chunk.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")

# Checked on every run: every answer is in the handbook, so a miss is the cutting's fault. And
# the pieces of a cut by size, joined again, are the handbook: no character is lost or doubled.
assert all(words in handbook for question in questions for words in question["needs"])
assert "".join(piece["text"] for piece in ways["every 300 characters"]) == handbook
