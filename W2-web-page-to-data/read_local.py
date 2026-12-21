"""Five shops, five page layouts, one form: read by a small open model.

1. Fetch each shop's page politely (fetch.py). One more address is off limits, and is left alone.
2. Turn each page into plain text.
3. Ask the small model to fill in the same form for every page.
4. Check each row with code, then against what the shops really sell.

Run (the practice site and the model start by themselves, and this takes about a minute):
    docker compose run --rm examples python W2-web-page-to-data/read_local.py
It saves read_local.json for the video, and prices_local.csv.
"""
import csv
import hashlib
import json
import os
import shutil
import time
import urllib.request
from pathlib import Path

import fetch
from page import FORM, ROLE, mistakes, problems, right, shops, text_of

SITE = os.environ.get("PRACTICE_SITE_URL", "http://localhost:3002")
MODEL_URL = os.environ.get("LOCAL_MODEL_URL", "http://localhost:8080")
here = Path(__file__).parent


def fetched(address):
    """Fetch one address, and say what happened: fetched, taken from our copy, or left alone."""
    copy = fetch.cache / hashlib.sha256(address.encode()).hexdigest()
    had_copy, started = copy.exists(), time.time()
    page = fetch.get(address)
    how = "left alone: robots.txt says no" if page is None else "from our copy" if had_copy else "fetched"
    return page, {"address": address.removeprefix(SITE), "how": how, "seconds": round(time.time() - started, 1)}


def model(path, body):
    request = urllib.request.Request(MODEL_URL + path, json.dumps(body).encode(), {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(request))


# 1. Fetch. The copies of an earlier run are thrown away first, so that a run shows both a real
# fetch and, the second time round, a page taken from our copy.
shutil.rmtree(fetch.cache, ignore_errors=True)
addresses = [f"{SITE}/shops/{shop['id']}/" for shop in shops] + [f"{SITE}/shops/kiln/basket"]
first = [fetched(address) for address in addresses]
again = [fetched(address) for address in addresses]
for _, log in first + again:
    print(f"{log['address']:22} {log['how']:32} {log['seconds']} s")

# 2 to 4. Clean, fill in the form, check. This small model does not always stop writing, so
# here the list and each name get a limit.
limited = json.loads(json.dumps(FORM))
limited["properties"]["products"]["maxItems"] = 8
limited["properties"]["products"]["items"]["properties"]["name"]["maxLength"] = 60
pages = []
for shop, (html, _) in zip(shops, first):
    text = text_of(html)
    asked = model("/apply-template", {"messages": [{"role": "system", "content": ROLE}, {"role": "user", "content": text}]})["prompt"]
    products = json.loads(model("/completion", {"prompt": asked, "json_schema": limited, "n_predict": 400, "temperature": 0, "cache_prompt": False})["content"])["products"]
    pages.append(
        {
            "shop": shop["id"],
            "name": shop["name"],
            "html": len(html),  # characters of the page as it was sent
            "text": text,
            "products": [{**product, "problems": problems(product, text)} for product in products],
            "mistakes": mistakes(products, shop),
            "right": right(products, shop),
        }
    )
    print(f"\n{shop['name']}: {len(products)} rows, {sum(bool(p['problems']) for p in pages[-1]['products'])} that code can fault, {len(pages[-1]['mistakes'])} mistakes against the shop")
    for line in pages[-1]["mistakes"]:
        print("   ", line)

with open(here / "prices_local.csv", "w", newline="") as file:
    rows = csv.writer(file)
    rows.writerow(["shop", "name", "price", "in_stock"])
    rows.writerows([page["name"], product["name"], product["price"], product["in_stock"]] for page in pages for product in page["products"])

result = {
    "model": "SmolLM2-360M-Instruct",
    "agent": fetch.AGENT,
    "pause": fetch.PAUSE,
    "robots": fetch.ask(SITE + "/robots.txt"),
    "first": [log for _, log in first],
    "again": [log for _, log in again],
    "pages": pages,
    "rows": sum(len(page["products"]) for page in pages),
    "faulted": sum(bool(product["problems"]) for page in pages for product in page["products"]),
    "mistakes": sum(len(page["mistakes"]) for page in pages),
    "right": sum(page["right"] for page in pages),
    "real": sum(len(shop["products"]) for shop in shops),
}
(here / "read_local.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
print(f"\n{result['rows']} rows. Code can fault {result['faulted']}. Against the shops, {result['mistakes']} mistakes, and {result['right']} of {result['real']} products read right.")

# The fetcher, checked on every run: the address that robots.txt rules out was left alone, the
# second round asked the site for nothing, and two requests were never less than a pause apart.
assert first[-1][0] is None and all(html for html, _ in first[:-1])
assert all(log["how"] != "fetched" for _, log in again)
assert all(log["seconds"] >= fetch.PAUSE - 0.2 for _, log in first[1:-1])
