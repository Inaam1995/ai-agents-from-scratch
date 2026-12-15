"""The same year of email, in one call to Claude. Its desk holds a million tokens, so it fits.

Afterwards the call reports what it used: the tokens that went in and the tokens that came out.

It goes through the Claude Agent SDK, signed in with a Claude subscription. No API key.
Sign in once (../README.md, "Sign in to Claude"), then:
    docker compose run --rm --no-deps examples python L2-tokens-and-context-windows/one_call.py
It saves one_call.json for the video.
"""
import asyncio
import json
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

here = Path(__file__).parent
emails = json.loads((here.parent / "shop" / "emails.json").read_text())
year = "".join(f"{e['date']}, from {e['from']}\nSubject: {e['subject']}\n{e['body']}\n\n" for e in emails)

# What Claude Opus 5.5 can hold at once, in tokens. Anthropic's page on context windows, read on
# 8 December 2026: https://platform.claude.com/docs/en/build-with-claude/context-windows
WINDOW = 1_000_000
# Dollars for a million tokens of Claude Opus 5.5, in and out. Anthropic's pricing page, read on
# 8 December 2026: https://platform.claude.com/docs/en/about-claude/pricing
PRICE_IN, PRICE_OUT = 4, 20

options = ClaudeAgentOptions(
    model="claude-opus-5-5",
    effort="max",  # let it think as long as it needs before it answers
    system_prompt="You read the support inbox of a small online shop and report to its owner.",
    tools=[],  # a plain question and answer: the model gets no tools
)
# The long text goes first and the questions last, which is Anthropic's advice for long inputs.
questions = (
    "These are all the emails the shop received this year.\n"
    "1. What do customers write about most? Name the three biggest problems, and roughly what share of the emails each one is. Under 60 words.\n"
    "2. On a new line: what is the order number of Dana's desk lamp?"
)


async def main():
    async for message in query(prompt=year + questions, options=options):
        if isinstance(message, ResultMessage):  # the last message: the reply, and what the call used
            result = message
    return result


result = asyncio.run(main())
assert not result.is_error, f"Claude did not answer: {result.result or result.errors}"

# Tokens the model read from its cache still count as tokens in.
usage = result.usage
tokens_in = usage["input_tokens"] + usage.get("cache_creation_input_tokens", 0) + usage.get("cache_read_input_tokens", 0)
saved = {
    "model": options.model,
    "reply": result.result.strip(),
    "input_tokens": tokens_in,
    "output_tokens": usage["output_tokens"],
    # At this effort the model reasons before it writes. That reasoning is counted as tokens out.
    "thinking_tokens": (usage.get("output_tokens_details") or {}).get("thinking_tokens"),
    "seconds": round(result.duration_ms / 1000, 1),
    # On a subscription the call is part of the plan. This is the SDK's estimate at pay-as-you-go prices.
    "dollars": round(result.total_cost_usd or 0, 4),
    # The same sum by hand: tokens times the price of a million, for each direction.
    "price_per_million": {"in": PRICE_IN, "out": PRICE_OUT},
    "dollars_in": round(tokens_in * PRICE_IN / 1_000_000, 4),
    "dollars_out": round(usage["output_tokens"] * PRICE_OUT / 1_000_000, 4),
}
(here / "one_call.json").write_text(json.dumps(saved, indent=2) + "\n")
print(saved["reply"])
print(f"\n{tokens_in} tokens in, {saved['output_tokens']} tokens out, {saved['seconds']} s, about ${saved['dollars']:.4f} at pay-as-you-go prices")

# The whole year went in at once, with room to spare, and the detail at the far end of the desk
# was still found.
assert 8192 < tokens_in < WINDOW and "1042" in saved["reply"]
