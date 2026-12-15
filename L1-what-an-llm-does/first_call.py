"""A first call to Claude: send the customer's email, print the reply as it arrives.

It goes through the Claude Agent SDK, signed in with a Claude subscription. No API key.
Sign in once (../README.md, "Sign in to Claude"), then:
    docker compose run --rm examples python L1-what-an-llm-does/first_call.py
It saves first_call.json for the video.
"""
import asyncio
import json
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, StreamEvent, query

here = Path(__file__).parent
email = (here / "email.txt").read_text()

options = ClaudeAgentOptions(
    model="claude-opus-5-5",
    effort="max",  # let it think as long as it needs before it answers
    system_prompt="Answer customer emails for a small online shop. Be calm, kind and brief.",
    tools=[],  # a plain question and answer: the model gets no tools
    include_partial_messages=True,  # hand over the reply piece by piece
)


async def main():
    async for message in query(prompt=email, options=options):
        if isinstance(message, StreamEvent):  # the reply, a few tokens at a time
            print(message.event.get("delta", {}).get("text", ""), end="", flush=True)
        if isinstance(message, ResultMessage):  # the last message: what the call used
            result = message
    return result


result = asyncio.run(main())
assert not result.is_error, f"Claude did not answer: {result.result or result.errors}"

# What it used. Tokens the model read from its cache still count as tokens in.
usage = result.usage
tokens_in = usage["input_tokens"] + usage.get("cache_creation_input_tokens", 0) + usage.get("cache_read_input_tokens", 0)
# At this effort the model reasons before it writes. That reasoning is counted as tokens out.
thinking = (usage.get("output_tokens_details") or {}).get("thinking_tokens")
seconds = result.duration_ms / 1000
# On a subscription the call is part of the plan. The SDK also estimates what the same tokens
# would cost at the pay-as-you-go price.
dollars = result.total_cost_usd or 0
print(f"\n\n{tokens_in} tokens in, {usage['output_tokens']} tokens out, {seconds:.1f} s, about ${dollars:.4f} at pay-as-you-go prices")
if thinking is not None:
    print(f"{thinking} of the tokens out were the model's own reasoning")

saved = {"model": options.model, "reply": result.result, "input_tokens": tokens_in, "output_tokens": usage["output_tokens"], "thinking_tokens": thinking, "seconds": round(seconds, 1), "dollars": round(dollars, 4)}
(here / "first_call.json").write_text(json.dumps(saved, indent=2) + "\n")
