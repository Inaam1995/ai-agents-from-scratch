"""Measure a question-answering program in two places: its search, and its answers.

The program is episode 10's, with the handbook added: the shop's four documents cut into
passages, three passages put in front of a model, and an answer that names its passages.
Thirty questions are asked. For 25 of them the words that answer are marked, so code can say
whether the search found them. Five have no answer in the documents.

It is measured twice. Before: the search goes by meaning alone. After: the keyword search of
episode 12 is added, and the two lists are made into one.

This part runs on the laptop and costs nothing. It scores the search, and an open model writes
the answers. judge.py then has Claude say whether each answer sticks to its passages.

Run (the models start by themselves, and this takes about a quarter of an hour):
    docker compose --profile chat run --rm examples python R8-measuring-rag/measure.py
It saves measure.json, which judge.py and the video's pictures read.
"""
import json
import math
import os
import re
import time
import urllib.request
from collections import Counter

from rag import INSTRUCTIONS, TOP, desk, found, here, passages, questions, shop  # the passages are cut in rag.py, which episode 46 shares

EMBEDDER_URL = os.environ.get("EMBEDDER_URL", "http://localhost:8080")
CHAT_MODEL_URL = os.environ.get("CHAT_MODEL_URL", "http://localhost:8081")
FIRST = 5  # how many of each list go into the one list: the best setting episode 12 found


def post(url, body):
    request = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(request))


def embed(texts):
    return [item["embedding"] for start in range(0, len(texts), 20) for item in post(EMBEDDER_URL + "/v1/embeddings", {"input": texts[start : start + 20]})["data"]]


def alike(a, b):
    return sum(x * y for x, y in zip(a, b))


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


try:  # the model that writes the answers only runs when it is asked for, with --profile chat
    urllib.request.urlopen(CHAT_MODEL_URL + "/health", timeout=5)
except OSError:
    raise SystemExit("The chat model is not running. Start it with the example:\n    docker compose --profile chat run --rm examples python R8-measuring-rag/measure.py")

vectors = embed([passage["text"] for passage in passages])
# What the keyword search keeps: each passage as its words, and how many passages hold each word.
texts = [words(passage["text"]) for passage in passages]
average = sum(len(text) for text in texts) / len(texts)
holders = Counter(word for text in texts for word in set(text))


def by_meaning(question):
    """Every passage, the most like the question first (episode 9)."""
    asked = embed([question])[0]
    return sorted(range(len(passages)), key=lambda i: -alike(asked, vectors[i]))


def by_word(question, k1=1.2, b=0.75):
    """The passages that hold a word of the question, the best match first (BM25, episode 12)."""
    scores = []
    for text in texts:
        score = 0
        for word in set(words(question)):
            rare = math.log(1 + (len(texts) - holders[word] + 0.5) / (holders[word] + 0.5))
            often = text.count(word)
            score += rare * often / (often + k1 * (1 - b + b * len(text) / average))
        scores.append(score)
    return sorted((i for i in range(len(texts)) if scores[i] > 0), key=lambda i: -scores[i])


def both(question, k=60):
    """The first few of each list, made into one list by their places (episode 12)."""
    scores = Counter()
    for one in (by_meaning(question)[:FIRST], by_word(question)[:FIRST]):
        for place, i in enumerate(one, 1):
            scores[i] += 1 / (k + place)
    # A tie goes to the later passage, the higher i, as in episode 12, so that neither list wins it.
    return sorted(scores, key=lambda i: (-scores[i], -i))


answers = {}  # one answer for one prompt: the second run asks the model only where its passages differ


def answer(question, handed):
    """The model's answer, from the passages it is handed."""
    prompt = desk(handed, question)
    if prompt not in answers:
        messages = [{"role": "system", "content": INSTRUCTIONS}, {"role": "user", "content": prompt}]
        reply = post(CHAT_MODEL_URL + "/v1/chat/completions", {"messages": messages, "temperature": 0, "max_tokens": 200})
        answers[prompt] = reply["choices"][0]["message"]["content"].strip()
    return answers[prompt]


def measure(search):
    """One run: every question searched, scored and answered."""
    asked = []
    for question in questions:
        order = search(question["question"])
        handed = [passages[i]["text"] for i in order[:TOP]]
        # Where the first passage that answers came in the list: 1 is the top. None when it is not in it.
        place = next((n for n, i in enumerate(order, 1) if any(needed in passages[i]["text"] for needed in question["needs"])), None)
        given = answer(question["question"], handed)
        asked.append(
            {
                **question,
                "passages": [{"document": passages[i]["document"], "text": passages[i]["text"]} for i in order[:TOP]],
                "found": found(question, handed),
                "place": place,
                "answer": given,
                "cites": sorted({int(n) for n in re.findall(r"\[(\d+)\]", given)}),  # the passages it names
            }
        )
        print(f"{question['id']:2}  found: {str(asked[-1]['found']):5}  place: {str(place):4}  {given[:100]!r}")
    with_answer = [one for one in asked if one["needs"]]
    # The same list, with fewer or more passages handed over: how many questions would then have their answer.
    more = [{"passages": top, "hits": sum(one["place"] is not None and one["place"] <= top for one in with_answer)} for top in (1, TOP, 5, 10)]
    return {"hits": sum(one["found"] for one in with_answer), "more": more, "asked": asked}


started = time.time()
runs = {}
for name, search in (("before", by_meaning), ("after", both)):
    print(f"\n{name}")
    runs[name] = measure(search)
    print(f"The search found a passage that answers for {runs[name]['hits']} of {sum(1 for question in questions if question['needs'])} questions.")
seconds = round(time.time() - started)
# How much the second search changed what the model was handed.
changed = [one["id"] for one, other in zip(runs["before"]["asked"], runs["after"]["asked"]) if one["passages"] != other["passages"]]
print(f"\n{len(changed)} of {len(questions)} questions were handed other passages, or the same in another order, the second time.")

result = {
    "embedder": "bge-small-en-v1.5",
    "model": "Qwen3-4B-Instruct",
    "passages": len(passages),
    "documents": 4,
    "top": TOP,
    "first": FIRST,
    "with_answer": sum(1 for question in questions if question["needs"]),
    "changed": changed,
    "seconds": seconds,
    "runs": runs,
}
(here / "measure.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
print(f"{len(questions)} questions searched and answered twice in {seconds} s")

# Checked on every run: the words that answer a question are in the shop's documents, so a
# miss is the search's fault and not the test set's. And an answer names only passages it was given.
for question in questions:
    assert all(any(needed in passage["text"] for passage in passages) for needed in question["needs"]), question["id"]
assert all(1 <= n <= TOP for run in runs.values() for one in run["asked"] for n in one["cites"])
