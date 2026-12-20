"""The same thirty customers, answered by Claude with all three fixes in place.

The policy is on the desk, it may say that the policy does not say, and every answer has to
quote the sentence it rests on. The same check as for the small model then looks whether each
quoted sentence is really in the policy. All thirty customers go in one call.

It goes through the Claude Agent SDK, signed in with a Claude subscription. No API key.
Sign in once (../README.md, "Sign in to Claude"), then:
    docker compose run --rm --no-deps examples python L5-why-llms-make-things-up/grounded.py
It saves grounded.json for the video.
"""
import asyncio
import json
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

from check import DESK, FORM, ONLY, QUOTE, ROLE, questions, supported

here = Path(__file__).parent

# One call for all thirty: the answer is a list of forms, each with its customer's number.
numbered = {**FORM, "properties": {"id": {"type": "integer"}, **FORM["properties"]}, "required": ["id", *FORM["required"]]}
forms = {"type": "object", "properties": {"answers": {"type": "array", "items": numbered}}, "required": ["answers"], "additionalProperties": False}

options = ClaudeAgentOptions(
    model="claude-opus-5-5",
    effort="max",  # let it think as long as it needs before it answers
    system_prompt=ROLE + ONLY + QUOTE + DESK,  # the three fixes, in the instructions
    tools=[],  # a plain question and answer: the model gets no tools
    output_format={"type": "json_schema", "schema": forms},  # the SDK checks against this
)
customers = "\n\n".join(f"Customer {customer['id']}: {customer['text']}" for customer in questions)
task = "\n\nAnswer each of these customers. Give each answer its customer's number as the id."


async def main():
    async for message in query(prompt=customers + task, options=options):
        if isinstance(message, ResultMessage):  # the last message: the answer, and what the call used
            result = message
    return result


result = asyncio.run(main())
assert not result.is_error, f"Claude did not answer: {result.result or result.errors}"

answers = [{**answer, "supported": supported(answer)} for answer in result.structured_output["answers"]]
passed = sum(answer["supported"] for answer in answers)
for answer in answers:
    print(f"{answer['id']:2}  {answer['verdict']:17}  quote in the policy: {answer['supported']}  {answer['reply'][:70]}")
print(f"{passed} of {len(answers)} answers quote a sentence that is in the policy, or quote nothing and say so.")

# Tokens the model read from its cache still count as tokens in.
usage = result.usage
saved = {
    "model": options.model,
    "answers": answers,
    "supported": passed,
    "input_tokens": usage["input_tokens"] + usage.get("cache_creation_input_tokens", 0) + usage.get("cache_read_input_tokens", 0),
    "output_tokens": usage["output_tokens"],
    # At this effort the model reasons before it writes. That reasoning is counted as tokens out.
    "thinking_tokens": (usage.get("output_tokens_details") or {}).get("thinking_tokens"),
    "seconds": round(result.duration_ms / 1000, 1),
    # On a subscription the call is part of the plan. This is the SDK's estimate at pay-as-you-go prices.
    "dollars": round(result.total_cost_usd or 0, 4),
}
(here / "grounded.json").write_text(json.dumps(saved, indent=2) + "\n")
print(f"{saved['input_tokens']} tokens in, {saved['output_tokens']} tokens out, {saved['seconds']} s")

# One answer for each customer came back, in the customers' order.
assert [answer["id"] for answer in answers] == [customer["id"] for customer in questions]
