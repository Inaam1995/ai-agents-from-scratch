"""Brief the model like a new hire: one customer email, answered three ways.

  1. A bare request: the one line of instructions that episode 1 used.
  2. A briefing: who we are, the task, the rules, the format, and the returns policy.
  3. The briefing, and three replies the shop has sent before.
Then the third way drafts a reply to each of the five emails.

It goes through the Claude Agent SDK, signed in with a Claude subscription. No API key.
Sign in once (../README.md, "Sign in to Claude"), then:
    docker compose run --rm --no-deps examples python L3-prompts-that-work/draft.py
It makes seven calls, one after another, and saves draft.json for the video.
"""
import asyncio
import json
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

here = Path(__file__).parent
emails = json.loads((here / "emails.json").read_text())
examples = json.loads((here / "example_replies.json").read_text())
policy = (here.parent / "shop" / "returns_policy.md").read_text().strip()

bare = "Answer customer emails for a small online shop. Be calm, kind and brief."  # all of episode 1's instructions
briefing = (here / "briefing.md").read_text().replace("{policy}", policy)
sent = "\n".join(f"<example>\n<email>\n{e['email']}\n</email>\n<reply>\n{e['reply']}\n</reply>\n</example>" for e in examples)
with_examples = f"{briefing}\n<examples>\nThree replies Sam has sent. Match their voice and their length.\n{sent}\n</examples>\n"


async def draft(instructions, email):
    """One call. The instructions and the customer's email travel in two separate slots."""
    options = ClaudeAgentOptions(
        model="claude-opus-5-5",
        effort="max",  # let it think as long as it needs before it answers
        system_prompt=instructions,  # slot one: what we tell the model
        tools=[],  # a plain question and answer: the model gets no tools
    )
    async for message in query(prompt=email, options=options):  # slot two: the email
        if isinstance(message, ResultMessage):  # the last message holds the reply
            result = message
    return result


def used(result):
    """The reply, and what the call used. Tokens the model read from its cache still count as tokens in."""
    assert not result.is_error, f"Claude did not answer: {result.result or result.errors}"
    usage = result.usage
    return {
        "reply": result.result.strip(),
        "words": len(result.result.split()),
        "input_tokens": usage["input_tokens"] + usage.get("cache_creation_input_tokens", 0) + usage.get("cache_read_input_tokens", 0),
        "output_tokens": usage["output_tokens"],
        # At this effort the model reasons before it writes. That reasoning is counted as tokens out.
        "thinking_tokens": (usage.get("output_tokens_details") or {}).get("thinking_tokens"),
        "seconds": round(result.duration_ms / 1000, 1),
        # On a subscription the call is part of the plan. This is the SDK's estimate at pay-as-you-go prices.
        "dollars": round(result.total_cost_usd or 0, 4),
    }


async def main():
    first = emails[0]
    ways = []
    for way, instructions in [("bare", bare), ("briefing", briefing), ("with examples", with_examples)]:
        ways.append({"way": way, **used(await draft(instructions, first["text"]))})
        print(f"--- {way}, to {first['from']}\n{ways[-1]['reply']}\n")
    drafts = [{"email": first["id"], **ways[-1]}]
    for email in emails[1:]:
        drafts.append({"email": email["id"], "way": "with examples", **used(await draft(with_examples, email["text"]))})
        print(f"--- with examples, to {email['from']}\n{drafts[-1]['reply']}\n")
    return {"model": "claude-opus-5-5", "email": first["id"], "ways": ways, "drafts": drafts}


saved = asyncio.run(main())
(here / "draft.json").write_text(json.dumps(saved, indent=2) + "\n")
calls = saved["ways"] + saved["drafts"][1:]
print(f"{len(calls)} calls, {sum(c['seconds'] for c in calls):.0f} s, {sum(c['output_tokens'] for c in calls)} tokens out, about ${sum(c['dollars'] for c in calls):.2f} at pay-as-you-go prices")

# The briefing's format rules, checked on all five drafts: nothing left in brackets, and signed.
for d in saved["drafts"]:
    assert "[" not in d["reply"], f"The reply to \"{d['email']}\" has a placeholder left in it."
    assert "Sam" in d["reply"].splitlines(), f"The reply to \"{d['email']}\" is not signed."
assert len({w["reply"] for w in saved["ways"]}) == 3
