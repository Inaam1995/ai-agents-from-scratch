"""Did each answer stick to its passages? Claude judges the answers that measure.py saved.

One call for a run of thirty answers: the rubric, the thirty cases (question, passages, answer),
and a judgement for each that has to fit a form. The judge also says whether the passages hold
what the question needs. Code knows that from the marked answers, so the judge itself is checked.

It goes through the Claude Agent SDK, signed in with a Claude subscription. No API key.
Sign in once (../README.md, "Sign in to Claude"), and run measure.py first. Then:
    docker compose run --rm --no-deps examples python R8-measuring-rag/judge.py
It saves judge.json for the video. A run that is already judged there is not judged again:
delete judge.json to have everything judged anew.
"""
import asyncio
import json
from collections import Counter

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

from rag import NOT_ENOUGH, desk, here

RUBRIC = f"""You check the answers that a shop's assistant gave to customers. For each case you get the customer's question, the numbered passages the assistant was handed, and its answer. The assistant was told to use only those passages, to put the number of the passage after each thing it says, and to reply only "{NOT_ENOUGH}" when the passages do not answer the question.

Decide two things for each case.

passages_answer: true when the passages hold what is needed to answer the customer's question, and false when they do not.

verdict: "sticks" or "strays".
- sticks: the passages answer the question, and everything the answer says is backed by the passage it names. Or the passages do not answer the question, and the answer is "{NOT_ENOUGH}" and nothing else.
- strays: anything else. The answer says something that its passages do not say, names a passage that does not back what it says, gives no answer although the passages hold one, or answers although the passages hold none.

why: for a verdict of strays, one short sentence that says what strays. For sticks, an empty string."""

FORM = {
    "type": "object",
    "properties": {"id": {"type": "integer"}, "passages_answer": {"type": "boolean"}, "verdict": {"enum": ["sticks", "strays"]}, "why": {"type": "string"}},
    "required": ["id", "passages_answer", "verdict", "why"],
    "additionalProperties": False,
}
forms = {"type": "object", "properties": {"judgements": {"type": "array", "items": FORM}}, "required": ["judgements"], "additionalProperties": False}

options = ClaudeAgentOptions(
    model="claude-opus-5-5",
    effort="max",  # let it think as long as it needs before it judges
    system_prompt=RUBRIC,
    tools=[],  # a plain question and answer: the model gets no tools
    output_format={"type": "json_schema", "schema": forms},  # the SDK checks against this
)


async def ask(prompt):
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, ResultMessage):  # the last message: the answer, and what the call used
            result = message
    return result


def judge(asked):
    """One call: every answer of a run, judged against the passages it was given."""
    cases = "\n\n".join(f"Case {one['id']}\n{desk([passage['text'] for passage in one['passages']], one['question'])}\nAnswer: {one['answer']}" for one in asked)
    result = asyncio.run(ask(cases + "\n\nJudge each of these cases. Give each judgement its case's number as the id."))
    assert not result.is_error, f"Claude did not answer: {result.result or result.errors}"
    judged = result.structured_output["judgements"]
    assert [said["id"] for said in judged] == [one["id"] for one in asked]  # one judgement for each answer, in order
    usage = result.usage  # tokens the model read from its cache still count as tokens in
    return {
        "judged": judged,
        "input_tokens": usage["input_tokens"] + usage.get("cache_creation_input_tokens", 0) + usage.get("cache_read_input_tokens", 0),
        "output_tokens": usage["output_tokens"],
        # At this effort the model reasons before it writes. That reasoning is counted as tokens out.
        "thinking_tokens": (usage.get("output_tokens_details") or {}).get("thinking_tokens"),
        "seconds": round(result.duration_ms / 1000, 1),
        # On a subscription the call is part of the plan. This is the SDK's estimate at pay-as-you-go prices.
        "dollars": round(result.total_cost_usd or 0, 4),
    }


SEARCH = {True: "found", False: "not found", None: "nothing answers"}  # score one, from measure.py
BOXES = [f"{search}, {verdict}" for search in SEARCH.values() for verdict in ("sticks", "strays")]


def boxes(asked, judged):
    """Both scores together: was the passage found, and did the answer stick to it?"""
    count = Counter()
    for one, said in zip(asked, judged):
        count[f"{SEARCH[one['found']]}, {said['verdict']}"] += 1
    return {box: count[box] for box in BOXES}


measured = json.loads((here / "measure.json").read_text())
path = here / "judge.json"
saved = json.loads(path.read_text()) if path.exists() else {"model": options.model, "runs": {}}
for name, run in measured["runs"].items():
    answers = [one["answer"] for one in run["asked"]]
    if saved["runs"].get(name, {}).get("answers") != answers:  # not judged yet, or the answers have changed since
        saved["runs"][name] = {"answers": answers, **judge(run["asked"])}
        path.write_text(json.dumps(saved, indent=1, ensure_ascii=False) + "\n")  # kept at once: a call is not made twice
    one = saved["runs"][name]
    one["sticks"] = sum(said["verdict"] == "sticks" for said in one["judged"])
    one["boxes"] = boxes(run["asked"], one["judged"])
    # The judge against the marked answers: it should say the passages answer exactly when the search found one.
    one["agrees"] = sum(said["passages_answer"] == bool(asked["found"]) for said, asked in zip(one["judged"], run["asked"]))
    one["differs"] = [said["id"] for said, asked in zip(one["judged"], run["asked"]) if said["passages_answer"] != bool(asked["found"])]
    print(f"\n{name}: {one['sticks']} of {len(answers)} answers stick to their passages. The search found {run["hits"]} of {measured["with_answer"]}.")
    for box, n in one["boxes"].items():
        print(f"  {n:2}  {box}")
    print(f"  On whether the passages answer, the judge agrees with the marked answers for {one['agrees']} of {len(answers)}. It differs on: {one['differs'] or 'none'}")
    for said in one["judged"]:
        if said["verdict"] == "strays":
            print(f"  {said['id']:2} strays: {said['why']}")
    print(f"  {one['input_tokens']} tokens in, {one['output_tokens']} tokens out, {one['seconds']} s")
path.write_text(json.dumps(saved, indent=1, ensure_ascii=False) + "\n")
