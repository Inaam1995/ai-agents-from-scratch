"""Find an email by its exact words and by its meaning, and measure what each stage adds.

Episode 9's search goes by meaning, and it put the one email that holds order #1042 in 25th
place. Here the shop's 200 emails are searched four ways, with the same twenty searches:

1. By meaning: episode 9's search, the nearest lists of numbers.
2. By word: BM25, a keyword search in a dozen lines of Python.
3. Both: the first ten of each list, made into one list by the places each email got.
4. Both, and then a reranking model reads the search with each email of that list.

Ten of the searches are an order number. Ten say a thing in other words than the customer did.
A search is a hit when an email that answers it is among the first three.

Run (the models start by themselves, and this takes about four minutes):
    docker compose --profile reranker run --rm examples python R5-hybrid-search/search.py
It saves search.json, which the video's pictures are drawn from.
"""
import json
import math
import os
import re
import time
import urllib.request
from collections import Counter
from pathlib import Path

EMBEDDER_URL = os.environ.get("EMBEDDER_URL", "http://localhost:8080")
RERANKER_URL = os.environ.get("RERANKER_URL", "http://localhost:8081")
here = Path(__file__).parent
shop = here.parent / "shop"
emails = [email["subject"] + "\n" + email["body"] for email in json.loads((shop / "emails.json").read_text())]
searches = json.loads((shop / "searches.json").read_text())
TOP = 3  # a hit: an email that answers is among the first three
WINDOW = 10  # how many of each list go into the one list


def post(url, body):
    request = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(request))


def embed(texts):
    return [item["embedding"] for start in range(0, len(texts), 20) for item in post(EMBEDDER_URL + "/v1/embeddings", {"input": texts[start : start + 20]})["data"]]


def alike(a, b):
    return sum(x * y for x, y in zip(a, b))


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


# What the keyword search keeps: each email as its words, and how many emails hold each word.
texts = [words(email) for email in emails]
average = sum(len(text) for text in texts) / len(texts)
holders = Counter(word for text in texts for word in set(text))


def rare(word):  # how much a word counts: the fewer emails hold it, the more
    return math.log(1 + (len(texts) - holders[word] + 0.5) / (holders[word] + 0.5))


def by_word(search, k1=1.2, b=0.75):
    """BM25: a rare word counts for more, and a long email gets no credit for its length."""
    scores = []
    for text in texts:
        score = 0
        for word in set(words(search)):
            often = text.count(word)
            score += rare(word) * often / (often + k1 * (1 - b + b * len(text) / average))
        scores.append(score)
    found = [i for i in range(len(texts)) if scores[i] > 0]  # holds a word of the search
    return sorted(found, key=lambda i: -scores[i]), scores


def by_meaning(search):
    """Episode 9's search: the emails whose numbers are most like the search's."""
    asked = embed([search])[0]
    scores = [alike(asked, numbers) for numbers in vectors]
    return sorted(range(len(emails)), key=lambda i: -scores[i]), scores


def fuse(*lists, k=60):
    """Reciprocal rank fusion: an email gets 1 / (k + its place) from each list it is in."""
    scores = Counter()
    for one in lists:
        for place, i in enumerate(one, 1):
            scores[i] += 1 / (k + place)
    # Ties are common: first in one list only is 1/61, and so is first in the other only.
    # A tie goes to the newer email, the higher i, so that neither list wins it.
    return sorted(scores, key=lambda i: (-scores[i], -i)), scores


def rerank(search, found):
    """A model reads the search and one email together, and gives the pair one score."""
    scores = {}
    # One pair a request: with several in one, the scores changed a little from run to run.
    for i in found:
        pair = {"query": search, "documents": [emails[i]]}
        scores[i] = post(RERANKER_URL + "/v1/rerank", pair)["results"][0]["relevance_score"]
    return sorted(found, key=lambda i: -scores[i]), scores


def place_in(found, i):
    """The place of email i in a list, counted from 1. None when it is not in the list."""
    return found.index(i) + 1 if i in found else None


try:  # the reranking model only runs when it is asked for, with --profile reranker
    urllib.request.urlopen(RERANKER_URL + "/health", timeout=5)
except OSError:
    raise SystemExit("The reranking model is not running. Start it with the example:\n    docker compose --profile reranker run --rm examples python R5-hybrid-search/search.py")

started = time.time()
vectors = embed(emails)
print(f"{len(emails)} emails turned into numbers in {time.time() - started:.1f} s")

WAYS = ["by meaning", "by word", "both", "both, reranked"]
WINDOWS = [5, WINDOW, 20, len(emails)]  # the same fusing with fewer and with more of each list
seconds = Counter()
read = 0  # emails the reranking model read, over all the searches
windows = {window: [] for window in WINDOWS}
for search in searches:
    asked, lists, scores = search["search"], {}, {}
    clock = time.time()
    lists["by meaning"], scores["by meaning"] = by_meaning(asked)
    seconds["by meaning"] += time.time() - clock
    clock = time.time()
    lists["by word"], scores["by word"] = by_word(asked)
    seconds["by word"] += time.time() - clock
    clock = time.time()
    lists["both"], scores["both"] = fuse(lists["by meaning"][:WINDOW], lists["by word"][:WINDOW])
    seconds["both"] += time.time() - clock
    clock = time.time()
    lists["both, reranked"], scores["both, reranked"] = rerank(asked, lists["both"])
    seconds["both, reranked"] += time.time() - clock
    read += len(lists["both"])

    right = {i for i, email in enumerate(emails) if search["needs"] in email}
    search["right"] = len(right)
    # How much each word of the search counts in the keyword search, and how many emails hold it.
    search["words"] = [{"word": word, "emails": holders[word], "counts_for": round(rare(word), 2)} for word in dict.fromkeys(words(asked))]
    for way in WAYS:
        found = lists[way]
        first_right = next((i for i in found if i in right), None)  # the first email that answers
        search[way] = {
            "place": place_in(found, first_right),
            "id": None if first_right is None else first_right + 1,  # an email's id is its place in the year, from 1
            "score": None if first_right is None else round(scores[way][first_right], 4),
            "hit": first_right is not None and place_in(found, first_right) <= TOP,
            "found": len(found),
            # The first ten of the list, each with its score in it, and its place in the two lists that were fused.
            "first": [
                {"id": i + 1, "right": i in right, "score": round(scores[way][i], 4), "by_meaning": place_in(lists["by meaning"][:WINDOW], i), "by_word": place_in(lists["by word"][:WINDOW], i)}
                for i in found[:10]
            ],
        }
    for window in WINDOWS:
        fused = fuse(lists["by meaning"][:window], lists["by word"][:window])[0]
        windows[window].append(place_in(fused, next((i for i in fused if i in right), None)))
    # The same merged list with every tie going to the older email: how much the rule for a tie decides.
    older = sorted(lists["both"], key=lambda i: (-scores["both"][i], i))
    search["both, ties to the older"] = place_in(older, next((i for i in older if i in right), None))
    print(f"{search['id']:2}  " + "  ".join(f"{way}: {search[way]['place'] or '-':>3}" for way in WAYS) + f"   {asked}")

kinds = sorted({search["kind"] for search in searches})
of_kind = lambda kind: [search for search in searches if search["kind"] == kind]
hits = {way: {kind: sum(search[way]["hit"] for search in of_kind(kind)) for kind in kinds} for way in WAYS}
firsts = {way: {kind: sum(search[way]["place"] == 1 for search in of_kind(kind)) for kind in kinds} for way in WAYS}
# What one search costs in time. Each stage is counted by itself: "both" is only the adding up
# of two lists, and "both, reranked" only the reranking model's reading.
each = {way: round(seconds[way] / len(searches), 5) for way in WAYS}
print()
for way in WAYS:
    print(f"{way:16} " + "  ".join(f"{kind}: {hits[way][kind]:2} of {len(of_kind(kind))} (first place: {firsts[way][kind]:2})" for kind in kinds) + f"   {each[way]:.5f} s a search")
print(f"the reranking model read {read} emails, {read / len(searches):.1f} a search, in {seconds['both, reranked'] / read:.2f} s each")
# The same fusing with other windows: how many searches have an answer in the first three, and
# how many have one anywhere in the list.
fused = [{"first_of_each": window, "hits": sum(place is not None and place <= TOP for place in places), "in_the_list": sum(place is not None for place in places)} for window, places in windows.items()]
for one in fused:
    print(f"the first {one['first_of_each']:3} of each list: {one['hits']:2} of {len(searches)} in the first three, {one['in_the_list']:2} anywhere in the list")
to_the_older = {kind: sum(search["both, ties to the older"] is not None and search["both, ties to the older"] <= TOP for search in of_kind(kind)) for kind in kinds}
print("both, with ties to the older email: " + "  ".join(f"{kind}: {to_the_older[kind]:2} of {len(of_kind(kind))}" for kind in kinds))

result = {
    "embedder": "bge-small-en-v1.5",
    "reranker": "bge-reranker-v2-m3",
    "emails": len(emails),
    "top": TOP,
    "window": WINDOW,
    "ways": WAYS,
    "hits": hits,
    "first_place": firsts,
    "seconds_a_search": each,
    "emails_read_a_search": round(read / len(searches), 1),
    "seconds_an_email": round(seconds["both, reranked"] / read, 2),
    "fused": fused,
    "hits_with_ties_to_the_older": to_the_older,
    "searches": searches,
}
(here / "search.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")

# Checked on every run: every search has an email that answers it, so a miss is the search's
# fault. And the keyword search puts every order number first: the number is in one email only.
assert all(search["right"] >= 1 for search in searches)
assert all(search["by word"]["place"] == 1 for search in of_kind("number"))
