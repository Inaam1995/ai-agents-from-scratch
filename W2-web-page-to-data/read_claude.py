"""The same five pages, read by Claude into the same form, in one call.

The pages are the copies that read_local.py fetched, so run that first. Nothing is fetched here.

It goes through the Claude Agent SDK, signed in with a Claude subscription. No API key.
Sign in once (../README.md, "Sign in to Claude"), then:
    docker compose run --rm --no-deps examples python W2-web-page-to-data/read_claude.py
It saves read_claude.json for the video, and prices_claude.csv.
"""
import asyncio
import csv
import json
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

from page import FORM, ROLE, mistakes, problems, right, shops

here = Path(__file__).parent
texts = {page["shop"]: page["text"] for page in json.loads((here / "read_local.json").read_text())["pages"]}

# One call for all five pages: a list of forms, each with the name of its shop.
one_shop = {**FORM, "properties": {"shop": {"enum": list(texts)}, **FORM["properties"]}, "required": ["shop", *FORM["required"]]}
forms = {"type": "object", "properties": {"shops": {"type": "array", "items": one_shop}}, "required": ["shops"], "additionalProperties": False}

options = ClaudeAgentOptions(
    model="claude-opus-5-5",
    effort="max",  # let it think as long as it needs before it answers
    system_prompt=ROLE,
    tools=[],  # a plain question and answer: the model gets no tools
    output_format={"type": "json_schema", "schema": forms},  # the SDK checks against this
)
pages = "\n\n-----\n\n".join(f"Shop: {shop}\n\n{text}" for shop, text in texts.items())
task = "\n\n-----\n\nFill in one form for each of these five pages."


async def main():
    async for message in query(prompt=pages + task, options=options):
        if isinstance(message, ResultMessage):  # the last message: the answer, and what the call used
            result = message
    return result


result = asyncio.run(main())
assert not result.is_error, f"Claude did not answer: {result.result or result.errors}"

read = {form["shop"]: form["products"] for form in result.structured_output["shops"]}
assert set(read) == set(texts), "one form for each page"
checked = [
    {
        "shop": shop["id"],
        "name": shop["name"],
        "products": [{**product, "problems": problems(product, texts[shop["id"]])} for product in read[shop["id"]]],
        "mistakes": mistakes(read[shop["id"]], shop),
        "right": right(read[shop["id"]], shop),
    }
    for shop in shops
]
for page in checked:
    print(f"{page['name']}: {len(page['products'])} rows, {page['right']} right. {page['mistakes'] or ''}")

with open(here / "prices_claude.csv", "w", newline="") as file:
    rows = csv.writer(file)
    rows.writerow(["shop", "name", "price", "in_stock"])
    rows.writerows([page["name"], product["name"], product["price"], product["in_stock"]] for page in checked for product in page["products"])

# Tokens the model read from its cache still count as tokens in.
usage = result.usage
saved = {
    "model": options.model,
    "pages": checked,
    "rows": sum(len(page["products"]) for page in checked),
    "faulted": sum(bool(product["problems"]) for page in checked for product in page["products"]),
    "mistakes": sum(len(page["mistakes"]) for page in checked),
    "right": sum(page["right"] for page in checked),
    "real": sum(len(shop["products"]) for shop in shops),
    "input_tokens": usage["input_tokens"] + usage.get("cache_creation_input_tokens", 0) + usage.get("cache_read_input_tokens", 0),
    "output_tokens": usage["output_tokens"],
    # At this effort the model reasons before it writes. That reasoning is counted as tokens out.
    "thinking_tokens": (usage.get("output_tokens_details") or {}).get("thinking_tokens"),
    "seconds": round(result.duration_ms / 1000, 1),
    # On a subscription the call is part of the plan. This is the SDK's estimate at pay-as-you-go prices.
    "dollars": round(result.total_cost_usd or 0, 4),
}
(here / "read_claude.json").write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n")
print(f"{saved['right']} of {saved['real']} products read right. {saved['input_tokens']} tokens in, {saved['output_tokens']} tokens out, {saved['seconds']} s")
