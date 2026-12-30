"""Give a model one tool, and follow the whole round trip.

A model cannot look anything up: it only writes text. So it is told that a tool exists. When it
wants the tool, it writes a request for it and stops. Our code runs the tool and sends the
result back, and the model writes its answer from that.

Every request and every reply is saved exactly as it crossed the wire.

Run (the chat model starts by itself, and this takes under two minutes once it has started):
    docker compose --profile chat run --rm examples python A1-tool-calling/order_status.py
It saves order_status.json, which the video's pictures are drawn from.
"""
import json
import os
import time
import urllib.request
from pathlib import Path

CHAT_MODEL_URL = os.environ.get("CHAT_MODEL_URL", "http://localhost:8081")
here = Path(__file__).parent
orders = {order["number"]: order for order in json.loads((here.parent / "shop" / "orders.json").read_text())}
SYSTEM = "You answer customers of Oak & Wick, an online shop that sells lamps and picture frames."

try:  # the chat model only runs when it is asked for, with --profile chat
    urllib.request.urlopen(CHAT_MODEL_URL + "/health", timeout=5)
except OSError:
    raise SystemExit("The chat model is not running. Start it with the example:\n    docker compose --profile chat run --rm examples python A1-tool-calling/order_status.py")


def get_order_status(order_number):
    """The tool itself: ordinary Python that looks one order up. The model never runs it."""
    return orders.get(order_number) or {"error": f"No order has the number {order_number}."}


# All the model is told about the tool: its name, what it is for, and the form of its input.
TOOL = {
    "name": "get_order_status",
    "description": "Look up one order of the shop by its number."
    " Returns the item, the dates and where the order is now.",
    "input_schema": {
        "type": "object",
        "properties": {
            "order_number": {"type": "integer", "description": "The number, without the #"},
        },
        "required": ["order_number"],
    },
}


def send(messages, tool):
    """One request to the model and its reply, both exactly as they cross the wire."""
    request = {"model": "local", "system": SYSTEM, "max_tokens": 300, "temperature": 0, "tools": [tool], "messages": messages}
    wire = urllib.request.Request(CHAT_MODEL_URL + "/v1/messages", json.dumps(request).encode(), {"content-type": "application/json"})
    started = time.time()
    reply = json.load(urllib.request.urlopen(wire))
    reply.pop("timings", None)  # the server's own stopwatch, which is not part of the message
    return {"request": request, "reply": reply, "seconds": round(time.time() - started, 1)}


# The result that goes back for a tool request this round trip does not run. Claude's API
# refuses a request in which a tool request has no result after it.
NOT_RUN = {"type": "tool_result", "is_error": True, "content": "Not run: this program runs only one tool request for each question."}


# ponytail: a request that does not fit the function stops the program. Episode 17 sends the
# model an error message instead, so that it can try again.
def ask(question, tool=TOOL):
    """The round trip: the model asks for the tool, our code runs it, the model answers."""
    asked = {"role": "user", "content": question}
    first = send([asked], tool)
    wanted = [block for block in first["reply"]["content"] if block["type"] == "tool_use"]
    if not wanted:  # the model answered by itself
        return {"question": question, "steps": [first]}
    call = wanted[0]
    result = get_order_status(**call["input"])  # our code runs the tool, not the model
    wants = {"role": "assistant", "content": first["reply"]["content"]}
    got = [{"type": "tool_result", "tool_use_id": call["id"], "content": json.dumps(result)}]
    # Every request needs a result, so one that we do not run gets an error that says so.
    got += [{**NOT_RUN, "tool_use_id": other["id"]} for other in wanted[1:]]
    second = send([asked, wants, {"role": "user", "content": got}], tool)
    return {"question": question, "steps": [first, second], "call": call, "result": result}


def said(case):
    """What the customer would read: the text of the last reply."""
    return " ".join(block["text"] for block in case["steps"][-1]["reply"]["content"] if block["type"] == "text")


cases = {
    "round trip": ask("Where is order #1042?"),
    "no tool needed": ask("Thank you, that is all I needed."),
    "no number": ask("Where is my order?"),
    "unknown number": ask("Where is order #9999?"),
    "not about an order": ask("Do you sell floor lamps?"),
    "two orders": ask("Where are orders #1042 and #1059?"),
}
for name, case in cases.items():
    wanted = [block for block in case["steps"][0]["reply"]["content"] if block["type"] == "tool_use"]
    call = ", ".join(f"{block['name']}({json.dumps(block['input'])})" for block in wanted) or "no tool"
    print(f"\n{name}: {case['question']}\n  {call}  [{sum(step['seconds'] for step in case['steps'])} s]\n  {said(case)}")

result = {"model": "Qwen3-4B-Instruct", "system": SYSTEM, "tool": TOOL, "cases": {name: {**case, "said": said(case)} for name, case in cases.items()}}
(here / "order_status.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")

# Checked on every run: the model asked for the right order and then stopped, our code found
# that order, and the second reply is an answer and not another request.
trip = cases["round trip"]
assert [len(step["request"]["messages"]) for step in trip["steps"]] == [1, 3]
assert trip["steps"][0]["reply"]["stop_reason"] == "tool_use" and trip["call"]["input"] == {"order_number": 1042}
assert trip["result"]["customer"] == "Dana" and trip["steps"][1]["reply"]["stop_reason"] == "end_turn"
# And where one round trip stops: the model asked for two orders, and both requests got a
# result, in order, but only the first was run.
two = [block for block in cases["two orders"]["steps"][0]["reply"]["content"] if block["type"] == "tool_use"]
back = cases["two orders"]["steps"][1]["request"]["messages"][2]["content"]
assert [one["tool_use_id"] for one in back] == [one["id"] for one in two] and len(two) == 2
assert [one.get("is_error", False) for one in back] == [False, True]
