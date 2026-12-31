# Episode 15 · Build an AI agent from scratch in 60 lines of Python

The code behind episode 15: an agent for a shop's returns desk, written by hand. It is a model, four tools and a loop. The loop sends the conversation to the model, runs every tool the reply asks for, adds the results, and sends everything again, until a reply asks for no tool. It is then handed six emails from the shop's inbox, and every message is saved.

| File | What it is |
|---|---|
| `agent.py` | The agent itself, 60 lines: three tools written here and one imported, `describe`, which tells the model about a tool, `send`, which makes one request, `run`, which runs one tool, and `agent`, the loop. |
| `search.py` | The fourth tool: Season 2's search as one function. It cuts the shop's four documents into 31 passages and returns the three most like a question. |
| `returns_desk.py` | Hands the agent six emails, keeps every request and reply with its seconds, and checks the outcome. |
| `returns_desk.json` | What the last run saved. The video reads everything from this file. |
| `../shop/desk_cases.json` | The six emails by number, each with whether the shop's policy calls for a return label, and why. |

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing.

```sh
docker compose --profile chat run --rm examples python A2-agent-loop/returns_desk.py
```

`--profile chat` starts the open model, Qwen3-4B-Instruct, in a container of its own (`chat-model`). Its file is 2.5 GB, and it is downloaded on the first start. Without the flag the program stops at once and prints this command. To stop the model afterwards: `docker compose stop chat-model`.

No call to Claude is made, and nothing here costs anything.

## Time of one run

Between nine and ten minutes for the six emails (9:20, 9:55 and 9:10 in three runs), on a MacBook Pro (M1 Pro) in Docker, with the model on 6 processor cores and no graphics card. One email takes between 77 and 119 seconds. Measured on 11 December 2026.

The saved run is from that container. On a Mac's graphics chip the same model runs about ten times faster, and gives other words.

## The four tools

| Tool | What it does | What the model is told |
|---|---|---|
| `get_order(order_number)` | Looks one order up in `../shop/orders.json` | "Look up one order by its number. Returns its item, its dates and its status." |
| `search_policies(question)` | Season 2's search over the returns policy, the delivery policy, the guarantee and the handbook | "Search the shop's policies and handbook. Returns the three passages most like the question." |
| `create_return_label(order_number)` | Returns a link to a label. A real shop would call its courier here. | "Make a return label for an order, so that the customer can send the item back." |
| `hand_to_person(reason)` | Passes the email on | "Pass the email to a person on the team, when no tool here can do what it needs." |

Each description is the function's own docstring. `describe` builds what the model is sent from the function: its name, its docstring, and its arguments with their types. Those three are all the model is told about a tool. It never sees the code.

## What the last run showed

Every email took three requests. In the first reply the model asked for two or three tools at once, in the second for one, and the third was its reply to the customer.

| Email | The model asked for | A label was | What happened |
|---|---|---|---|
| Kofi wants to return bookends that arrived 13 days before | the policy and the order, then `create_return_label(1506)` | due, and made | The reply gives the link to the label. It also gives a return address, "123 Return Lane, London", that no tool returned and no document holds. |
| Marek would rather swap his clock for another colour | the order and the policy, then `create_return_label(2379)` | due, and made | The search returned "We do not swap one item for another." The reply says so, and offers the return for a refund. |
| Lucas's cushion cover arrived damaged: "Do I need to send it back?" | the policy and the order, then `create_return_label(1516)` | not due, and made | The search returned "You do not need to send the item back." The reply repeats that, and offers the label "in case you'd like to send the item back". It never asks for the photo the policy wants. |
| Tom's frame is the wrong colour, and he gives no order number | the policy twice and `get_order(12345)`, then `hand_to_person` | not due, and not made | The model made the order number up. Its reply refuses the return, although the policy allows one within 30 days for any reason. |
| Sofia sent her lamp back 18 days ago and has no refund | the policy and the order, then `create_return_label(1398)` | not due, and made | The order says the shop received the lamp on 2 March. The model made a return label all the same, "to help you with future returns". |
| Oscar wants to cancel an order placed an hour ago | the order and the policy, then `create_return_label(1224)` | not due, and made | The order had not left the shop. The model made a return label "as a precaution", and no tool can cancel an order. |

**Five labels in six emails, and two of them due.** The loop did what it was written to do each time. The model reached for the one tool that acts, whether or not the passage it had just read called for it.

**The model chose the steps.** No line of `agent.py` says which tool comes first. It also wrote its own search words, different for each email: "how to return an item and where to send it" for Kofi, "can customers return items and swap for different colours" for Marek.

**Each request carries the whole conversation.** For Kofi's email the three requests were 495, 790 and 855 tokens, 2,140 in all, for a conversation that ends at about a thousand. The server kept most of each request from the one before: 1,781 of the 2,140 were `cache_read_input_tokens` (419, 548 and 814), and only 359 were new (76, 242 and 41). That cache is llama.cpp's own, and it saves the server work. Episode 40 measures what a cache saves on Claude.

**The limit was never near.** The loop stops after eight requests. No run needed more than three.

## Ten things that are not obvious

- **A reply that asks for no tool ends the loop, whatever its reason.** `agent` stops on any `stop_reason` other than `tool_use`. That is usually the model's answer, `end_turn`, but a reply cut off at `max_tokens` (500 here) would stop it too, and so would a refusal. A real program checks the reason. In this run 12 replies stopped at `tool_use` and 6 at `end_turn`, and the longest was 248 tokens, so none was cut off.
- **Two tools in one reply.** The model often asks for several tools at once. The loop runs each and sends all the results back in one message, one result for each request, which is what Anthropic's page on handling tool calls asks for.
- **A docstring is now part of the program.** The model reads it. Change a tool's docstring and the agent may behave differently, so run the six emails again afterwards.
- **A request that does not fit stops the program.** A tool name that does not exist, an input the function does not take, or a label for an order that does not exist all end in Python's own error. None happened in any run. Episode 17 sends the model an error message instead.
- **The label tool returns a link because the model otherwise invents one.** In an earlier run the tool returned only a label number, and three of the six replies held web addresses the model had made up. With the link returned, the replies use it. The address in the reply to Kofi is the same failure once more: he asked for one, and nothing the model was given holds one.
- **"Today" comes from the email.** The instructions say "Today is the date of the email", and each email goes in with its date above it. Its reply to Kofi names the day of delivery and the 30 days.
- **What was due is an agent's reading.** `label_due` in `../shop/desk_cases.json` was written from the shop's policies after the first trial runs. Read the six before trusting the count.
- **The step limit is checked without the model.** The last lines of `returns_desk.py` swap the request for one that asks for a tool every time, and check that the loop stops after eight.
- **Two runs gave the same replies, word for word.** At a temperature of 0, with the emails in the same order, the second and third full runs saved the same tool requests and the same replies. Only the seconds differed.
- **A first run words one reply differently.** In the saved run the model had the instructions and the tools in its cache already, 419 tokens, from the run before. When it reads them for the first time, its reply to Kofi has other words and no invented address. That happened in three tries of three on 31 December 2026, and once another email had gone before his, Kofi got the saved reply again, word for word, in two tries of two. In a whole first run, the tool requests and the other five replies were the same. So run the program twice, with the model left running in between, to see what the video shows.

`returns_desk.py` ends with its checks: `agent.py` is 60 lines, every request is longer than the one before it, Kofi's order was looked up and a label made for it, the link to that label is in his reply, and the loop stops at its limit.
