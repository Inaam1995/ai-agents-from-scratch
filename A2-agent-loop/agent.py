"""An agent for the shop's returns desk: a model, four tools, and a loop."""
import json
import os
import urllib.request
from search import search_policies  # Season 2's search, in the file beside this one

SYSTEM = "You work at the returns desk of Oak & Wick, an online shop. Today is the date of the email. Use the tools to handle it, and check the shop's policy before you decide anything. Then write the reply to the customer, signed Sam."
orders = {order["number"]: order for order in json.load(open(os.path.dirname(__file__) + "/../shop/orders.json"))}


def get_order(order_number: int):
    """Look up one order by its number. Returns its item, its dates and its status."""
    return orders.get(order_number) or {"error": f"No order has the number {order_number}."}


def create_return_label(order_number: int):
    """Make a return label for an order, so that the customer can send the item back."""
    item = orders[order_number]["item"]  # an order that does not exist stops the program
    return {"item": item, "label": f"https://oakandwick.example/labels/{order_number}"}


def hand_to_person(reason: str):
    """Pass the email to a person on the team, when no tool here can do what it needs."""
    return {"handed_over": True}


TOOLS = {tool.__name__: tool for tool in (get_order, search_policies, create_return_label, hand_to_person)}


def describe(tool, types={int: "integer", str: "string"}):
    """What the model is told about a tool: its name, its docstring and its inputs."""
    inputs = {name: {"type": types[kind]} for name, kind in tool.__annotations__.items()}
    schema = {"type": "object", "properties": inputs, "required": list(inputs)}
    return {"name": tool.__name__, "description": tool.__doc__, "input_schema": schema}


def send(messages, url=os.environ.get("CHAT_MODEL_URL", "http://localhost:8081") + "/v1/messages"):
    """One request: the instructions, the four tools and every message so far."""
    body = {"model": "local", "system": SYSTEM, "max_tokens": 500, "temperature": 0, "tools": [describe(tool) for tool in TOOLS.values()], "messages": messages}
    request = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(request))


def run(call):
    """Run one tool the model asked for, and wrap what it returns as a result."""
    result = TOOLS[call["name"]](**call["input"])  # our code runs the tool, not the model
    return {"type": "tool_result", "tool_use_id": call["id"], "content": json.dumps(result)}


def agent(email, max_steps=8):
    """The loop: ask the model, run the tools it asks for, send back what they return."""
    messages = [{"role": "user", "content": email}]
    for step in range(max_steps):  # the most requests one email may take
        reply = send(messages)
        messages.append({"role": "assistant", "content": reply["content"]})
        if reply["stop_reason"] != "tool_use":
            break  # no tool asked for: usually the answer
        calls = [block for block in reply["content"] if block["type"] == "tool_use"]
        messages.append({"role": "user", "content": [run(call) for call in calls]})
    return messages
