"""Hand the agent six emails from the shop's inbox, and keep every message.

agent.py is the agent itself: four tools and a loop, in sixty lines. This file gives it work.
Each email goes in as it arrived. The agent decides which tools to ask for, and in what order.
Every request and every reply is saved, with the seconds it took.

Run (the chat model starts by itself, and this takes about ten minutes):
    docker compose --profile chat run --rm examples python A2-agent-loop/returns_desk.py
It saves returns_desk.json, which the video's pictures are drawn from.
"""
import json
import os
import time
import urllib.request
from pathlib import Path

try:  # the chat model only runs when it is asked for, with --profile chat
    urllib.request.urlopen(os.environ.get("CHAT_MODEL_URL", "http://localhost:8081") + "/health", timeout=5)
except OSError:
    raise SystemExit("The chat model is not running. Start it with the example:\n    docker compose --profile chat run --rm examples python A2-agent-loop/returns_desk.py")

import agent  # after the check, because it loads the search, which needs the embedding model

here = Path(__file__).parent
shop = here.parent / "shop"
emails = {email["id"]: email for email in json.loads((shop / "emails.json").read_text())}
# Six emails of the shop's two hundred, each with whether the policy calls for a return label.
CASES = json.loads((shop / "desk_cases.json").read_text())

steps = []
plain = agent.send


def recorded(messages):
    """agent.send, keeping what the agent itself throws away: the size of each request and its seconds."""
    started = time.time()
    reply = plain(messages)
    reply.pop("timings", None)  # the server's own stopwatch, which is not part of the message
    steps.append({"messages": len(messages), "reply": reply, "seconds": round(time.time() - started, 1)})
    return reply


agent.send = recorded


def handle(number):
    """One email through the agent, and everything that happened on the way."""
    email = emails[number]
    steps.clear()
    text = f"From: {email['from']}\nDate: {email['date']}\nSubject: {email['subject']}\n\n{email['body']}"
    messages = agent.agent(text)
    calls = [block for message in messages if message["role"] == "assistant" for block in message["content"] if block["type"] == "tool_use"]
    reply = " ".join(block["text"] for block in messages[-1]["content"] if block["type"] == "text")
    return {"email": email, "messages": messages, "steps": list(steps), "calls": [{"name": call["name"], "input": call["input"]} for call in calls], "answered": messages[-1]["role"] == "assistant", "reply": reply}


cases = {}
for name, number in ((case["name"], case["email"]) for case in CASES):
    case = cases[name] = handle(number)
    print(f"\n{name}: email {number}, from {case['email']['from']}", flush=True)
    for step in case["steps"]:
        asked = ", ".join(f"{block['name']}({json.dumps(block['input'])})" for block in step["reply"]["content"] if block["type"] == "tool_use")
        print(f"  request of {step['messages']} messages, {step['seconds']} s: {asked or 'the reply'}")
    print("  " + (case["reply"].replace("\n", "\n  ") if case["answered"] else "No reply: the steps ran out."))

made = {name for name, case in cases.items() if "create_return_label" in [call["name"] for call in case["calls"]]}
due = {case["name"] for case in CASES if case["label_due"]}
print(f"\nA return label was made for {len(made)} of {len(cases)} emails. It was due for {len(due)}, and {len(made & due)} of those got one.")

result = {"model": "Qwen3-4B-Instruct", "system": agent.SYSTEM, "tools": [agent.describe(tool) for tool in agent.TOOLS.values()], "max_steps": 8, "cases": cases}
(here / "returns_desk.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")

# Checked on every run. The agent is sixty lines. Every request held the whole conversation so
# far, so each is longer than the one before. And the plain return went the way it should:
# the order looked up, a label made for that order, and a reply written.
assert len((here / "agent.py").read_text().splitlines()) == 60
for case in cases.values():
    sizes = [step["messages"] for step in case["steps"]]
    assert sizes == sorted(set(sizes)) and len(sizes) <= 8
plain_return = cases["a return"]
names = [call["name"] for call in plain_return["calls"]]
assert plain_return["answered"] and "get_order" in names and names[-1] == "create_return_label"
assert plain_return["calls"][-1]["input"] == {"order_number": 1506} and "oakandwick.example/labels/1506" in plain_return["reply"]
# And the limit, checked without the model: a reply that asks for a tool every time is cut off
# after eight requests, with the email, eight requests and eight results in the list.
agent.send = lambda messages: {"stop_reason": "tool_use", "content": [{"type": "tool_use", "id": "x", "name": "hand_to_person", "input": {"reason": "again"}}]}
assert len(agent.agent("an email that never gets its answer")) == 1 + 2 * 8
