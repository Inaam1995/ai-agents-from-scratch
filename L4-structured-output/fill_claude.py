"""The same form, filled in by Claude: here the finished answer is checked against the schema.

The Claude Agent SDK takes the form as a JSON schema. It checks the model's answer against the
schema and asks again when the answer does not fit. All five invoices go in one call.

It goes through the Claude Agent SDK, signed in with a Claude subscription. No API key.
Sign in once (../README.md, "Sign in to Claude"), then:
    docker compose run --rm --no-deps examples python L4-structured-output/fill_claude.py
It saves fill_claude.json for the video, and fill_claude.csv.
"""
import asyncio
import json
from pathlib import Path

from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, ToolUseBlock, query

from check import adds_up, differs, write_rows

here = Path(__file__).parent
form = json.loads((here / "form.json").read_text())  # the form, as a JSON schema
invoices = json.loads((here.parent / "shop" / "invoices.json").read_text())

# One call for all five invoices: the answer is a list of forms, each with the same shape.
forms = {
    "type": "object",
    "properties": {"invoices": {"type": "array", "items": form}},
    "required": ["invoices"],
    "additionalProperties": False,
}

options = ClaudeAgentOptions(
    model="claude-opus-5-5",
    effort="max",  # let it think as long as it needs before it answers
    system_prompt="You copy the details of a supplier's invoice into a form.",
    tools=[],  # a plain question and answer: the model gets no tools
    output_format={"type": "json_schema", "schema": forms},  # the SDK checks against this
)
emails = "\n\n-----\n\n".join(invoice["email"] for invoice in invoices)
task = "\n\n-----\n\nFill in one form for each of these invoices, in the order they are given."


async def main():
    attempts = 0  # how often the model handed in an answer: more than once if one did not fit
    async for message in query(prompt=emails + task, options=options):
        if isinstance(message, AssistantMessage):
            attempts += sum(isinstance(block, ToolUseBlock) and block.name == "StructuredOutput" for block in message.content)
        if isinstance(message, ResultMessage):  # the last message: the answer, and what the call used
            result = message
    return result, attempts


result, attempts = asyncio.run(main())
assert not result.is_error, f"Claude did not answer: {result.result or result.errors}"

answers = result.structured_output["invoices"]
filled = [
    {"id": invoice["id"], "form": answer, "adds_up": adds_up(answer), "wrong": differs(answer, invoice["truth"])}
    for invoice, answer in zip(invoices, answers)
]
for f in filled:
    print(f"{f['id']}: adds up: {f['adds_up']}. Not what the invoice says: {f['wrong'] or 'nothing'}")
write_rows(answers, here / "fill_claude.csv")

# Tokens the model read from its cache still count as tokens in.
usage = result.usage
saved = {
    "model": options.model,
    "attempts": attempts,
    "filled": filled,
    "input_tokens": usage["input_tokens"] + usage.get("cache_creation_input_tokens", 0) + usage.get("cache_read_input_tokens", 0),
    "output_tokens": usage["output_tokens"],
    # At this effort the model reasons before it writes. That reasoning is counted as tokens out.
    "thinking_tokens": (usage.get("output_tokens_details") or {}).get("thinking_tokens"),
    "seconds": round(result.duration_ms / 1000, 1),
    # On a subscription the call is part of the plan. This is the SDK's estimate at pay-as-you-go prices.
    "dollars": round(result.total_cost_usd or 0, 4),
}
(here / "fill_claude.json").write_text(json.dumps(saved, indent=2) + "\n")
print(f"{attempts} answer handed in, {saved['input_tokens']} tokens in, {saved['output_tokens']} tokens out, {saved['seconds']} s")

# One form for each invoice came back, in the shape the schema asks for.
assert len(answers) == len(invoices) and all(set(answer) == set(form["required"]) for answer in answers)
