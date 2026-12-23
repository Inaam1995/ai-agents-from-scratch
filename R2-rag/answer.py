"""Answer questions from the shop's own documents, and say which passage each answer rests on.

Retrieve, augment, generate, with no framework:
1. Split the three policies into passages, and turn each passage into numbers (episode 9).
2. For a question, take the three passages that are most like it.
3. Put those three, numbered, in front of the model with the question. It answers from them,
   gives the number of the passage after each claim, and says so when they are not enough.

The search runs on the small embedding model. The answer is one call to Claude for each question,
through the Claude Agent SDK, signed in with a Claude subscription. No API key.
Sign in once (../README.md, "Sign in to Claude"), then:
    docker compose run --rm examples python R2-rag/answer.py
It saves answer.json for the video.
"""
import asyncio
import json
import os
import re
import urllib.request
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

EMBEDDER_URL = os.environ.get("EMBEDDER_URL", "http://localhost:8080")
here = Path(__file__).parent
shop = here.parent / "shop"
NOT_ENOUGH = "Not enough evidence."
TOP = 3  # how many passages go in front of the model


def embed(texts):
    body = json.dumps({"input": texts}).encode()
    request = urllib.request.Request(EMBEDDER_URL + "/v1/embeddings", body, {"content-type": "application/json"})
    return [item["embedding"] for item in json.load(urllib.request.urlopen(request))["data"]]


def alike(a, b):
    return sum(x * y for x, y in zip(a, b))


# 1. Split, and embed. A passage is one paragraph of a policy, with the name of its document.
passages = [
    {"document": name, "text": paragraph.replace("**", "")}
    for name in ("returns_policy.md", "delivery_policy.md", "guarantee.md")
    for paragraph in (shop / name).read_text().split("\n\n")[2:-1]  # without the title, the date and the last line
]
for passage, numbers in zip(passages, embed([passage["text"] for passage in passages])):
    passage["numbers"] = numbers  # kept in memory: a list is the whole "database" here


def retrieve(question):
    """2. Every passage with how alike it is to the question, the most alike first."""
    asked = embed([question])[0]
    scored = [[alike(asked, passage["numbers"]), passage] for passage in passages]
    return sorted(scored, key=lambda pair: -pair[0])


options = ClaudeAgentOptions(
    model="claude-opus-5-5",
    effort="max",  # let it think as long as it needs before it answers
    system_prompt=(
        "You answer a customer of Oak & Wick, an online shop, in two or three sentences."
        " Use only the numbered passages you are given. After each thing you say, put the number of"
        f" the passage it rests on, like [2]. If the passages do not answer the question, reply only: {NOT_ENOUGH}"
    ),
    tools=[],  # a plain question and answer: the model gets no tools
)


async def answer(question):
    """3. Augment: the passages go in front of the question. Generate: the model answers."""
    ranked = retrieve(question)
    top = [passage for _, passage in ranked[:TOP]]
    desk = "\n\n".join(f"[{n}] {passage['text']}" for n, passage in enumerate(top, 1))
    async for message in query(prompt=f"{desk}\n\nCustomer: {question}", options=options):
        if isinstance(message, ResultMessage):  # the last message holds the answer
            result = message
    assert not result.is_error, f"Claude did not answer: {result.result or result.errors}"
    return ranked, result


questions = [
    "Do you deliver to Canada?",
    "My desk lamp stopped working after 14 months. What can I do?",
    "Do you offer gift wrapping?",
]
asked = []
for question in questions:
    ranked, result = asyncio.run(answer(question))
    usage = result.usage
    asked.append(
        {
            "question": question,
            "found": [{"document": passage["document"], "text": passage["text"], "alike": round(score, 3)} for score, passage in ranked[:TOP]],
            # Every passage in the order the search put it, by its first words: what the model never saw is in here too.
            "ranking": [{"document": passage["document"], "heading": passage["text"].split(". ")[0], "alike": round(score, 3)} for score, passage in ranked],
            "answer": result.result.strip(),
            "cites": sorted({int(n) for n in re.findall(r"\[(\d)\]", result.result)}),  # the passages it says it used
            "input_tokens": usage["input_tokens"] + usage.get("cache_creation_input_tokens", 0) + usage.get("cache_read_input_tokens", 0),
            "output_tokens": usage["output_tokens"],
            "thinking_tokens": (usage.get("output_tokens_details") or {}).get("thinking_tokens"),
            "seconds": round(result.duration_ms / 1000, 1),
            "dollars": round(result.total_cost_usd or 0, 4),
        }
    )
    print(f"\n{question}\n  found: {[p['document'] + ' ' + p['text'][:40] for p in asked[-1]['found']]}\n  {asked[-1]['answer']}")

saved = {"model": options.model, "embedder": "bge-small-en-v1.5", "passages": len(passages), "documents": 3, "asked": asked}
(here / "answer.json").write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n")

# Checked on every run: an answer cites only passages it was given, and it either cites one
# or says that the passages are not enough.
for one in asked:
    assert all(1 <= n <= len(one["found"]) for n in one["cites"])
    assert one["cites"] or NOT_ENOUGH.rstrip(".") in one["answer"]
