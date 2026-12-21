"""Claude as the judge of the same thirty answers, tested against the hand labels.

One call: the rubric, the thirty answers, and a judgement for each that has to fit a form.

It goes through the Claude Agent SDK, signed in with a Claude subscription. No API key.
Sign in once (../README.md, "Sign in to Claude"), and run score.py first. Then:
    docker compose run --rm --no-deps examples python L8-evals/judge_claude.py
It saves judge_claude.json for the video.
"""
import asyncio
import json

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

from grade import FORM, RUBRIC, agreement, answers, case, here, tickets

# One call for all thirty: a list of judgements, each with its answer's number.
numbered = {**FORM, "properties": {"id": {"type": "integer"}, **FORM["properties"]}, "required": ["id", *FORM["required"]]}
forms = {"type": "object", "properties": {"judgements": {"type": "array", "items": numbered}}, "required": ["judgements"], "additionalProperties": False}

options = ClaudeAgentOptions(
    model="claude-opus-5-5",
    effort="max",  # let it think as long as it needs before it judges
    system_prompt=RUBRIC,
    tools=[],  # a plain question and answer: the model gets no tools
    output_format={"type": "json_schema", "schema": forms},  # the SDK checks against this
)
cases = "\n\n".join(f"Answer {ticket['id']}\n{case(ticket, given)}" for ticket, given in zip(tickets, answers))
task = "\n\nJudge each of these answers. Give each judgement its answer's number as the id."


async def main():
    async for message in query(prompt=cases + task, options=options):
        if isinstance(message, ResultMessage):  # the last message: the answer, and what the call used
            result = message
    return result


result = asyncio.run(main())
assert not result.is_error, f"Claude did not answer: {result.result or result.errors}"

judged = result.structured_output["judgements"]
# One judgement for each answer came back, in the answers' order.
assert [said["id"] for said in judged] == [ticket["id"] for ticket in tickets]

# Tokens the model read from its cache still count as tokens in.
usage = result.usage
saved = {
    "model": options.model,
    "judged": judged,
    **agreement(judged),
    "input_tokens": usage["input_tokens"] + usage.get("cache_creation_input_tokens", 0) + usage.get("cache_read_input_tokens", 0),
    "output_tokens": usage["output_tokens"],
    # At this effort the model reasons before it writes. That reasoning is counted as tokens out.
    "thinking_tokens": (usage.get("output_tokens_details") or {}).get("thinking_tokens"),
    "seconds": round(result.duration_ms / 1000, 1),
    # On a subscription the call is part of the plan. This is the SDK's estimate at pay-as-you-go prices.
    "dollars": round(result.total_cost_usd or 0, 4),
}
(here / "judge_claude.json").write_text(json.dumps(saved, indent=2) + "\n")
print(f"Claude called {saved['called_right']} of {saved['of']} verdicts right. By the labels, {saved['really_right']} are.")
print(f"It agrees with the labels on {saved['agrees']} of {saved['of']}. It differs on: {saved['differs'] or 'none'}")
print(f"{saved['input_tokens']} tokens in, {saved['output_tokens']} tokens out, {saved['seconds']} s")
