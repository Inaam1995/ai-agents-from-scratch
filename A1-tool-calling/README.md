# Episode 14 · Tool calling: how an LLM takes actions

The code behind episode 14: a model is offered one tool, and every message of the round trip is saved exactly as it crossed the wire. A customer asks where an order is. The model replies with a request for the tool, the program runs an ordinary Python function, the result goes back, and the model writes the answer.

| File | What it is |
|---|---|
| `order_status.py` | The whole example. `get_order_status` is the tool, `TOOL` is all the model is told about it, `send` posts one request, and `ask` is the round trip in fifteen lines. It then asks six questions. |
| `order_status.json` | What the last run saved: each request and each reply in full, with the seconds it took. The video reads everything from this file. |
| `../shop/orders.json` | The shop's order system: 134 orders, one for each order number in the year of emails. `../shop/make_emails.py` writes it beside the emails. |

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing.

```sh
docker compose --profile chat run --rm examples python A1-tool-calling/order_status.py
```

`--profile chat` starts the open model, Qwen3-4B-Instruct, in a container of its own (`chat-model`). Its file is 2.5 GB, and it is downloaded on the first start. Without the flag the program stops at once and prints this command. To stop the model afterwards: `docker compose stop chat-model`.

No call to Claude is made, and nothing here costs anything.

## Time of one run

Under two minutes for the six questions, once the model has started: 104 seconds in the last run, on a MacBook Pro (M1 Pro) in Docker, with the model on 6 cores and no graphics card. The round trip for one order took 18.9 and 15.3 seconds, 34 in all. Three runs on 11 December took 30, 27 and 27 seconds for it. Measured on 11 and 17 December 2026.

## What the model is on

llama.cpp's server answers at `/v1/messages` in the form of Anthropic's Messages API, so the messages here carry the names Claude's API uses: `tools`, `input_schema`, a `tool_use` block, a `tool_result` block and `stop_reason`. The model is not Claude. The server turns those messages into the form Qwen was trained on, and turns what the model writes back into a `tool_use` block. That was checked against the running server, build 13043.

## What the last run showed

| The customer writes | The model asks for | What happened |
|---|---|---|
| "Where is order #1042?" | `get_order_status`, with `{"order_number": 1042}` | The function returned the record, and the second reply said: `Order #1042 is currently marked as "sent." It was shipped express on 25 December and was collected by the courier. No further tracking updates are available since then. The item ordered was a desk lamp.` |
| "Thank you, that is all I needed." | no tool | "You're welcome! ..." |
| "Where is my order?" | no tool | "Could you please provide your order number so I can check the status for you?" |
| "Where is order #9999?" | `get_order_status`, with `{"order_number": 9999}` | The function returned `{"error": "No order has the number 9999."}`, and the model told the customer that the shop has no record of that order. |
| "Do you sell floor lamps?" | no tool | "Yes, we sell floor lamps! ..." Nothing it was given says so: the shop's one line of instructions says it sells lamps and picture frames. |
| "Where are orders #1042 and #1059?" | `get_order_status` twice, in one reply | `ask` runs the first request only, and sends two results back: the record of #1042, and for #1059 an error, `"is_error": true`, that says it was not run. The answer covers #1042, and says of #1059: "I don't have information about its status at this time." |

**The first request is 205 tokens for a question of four words.** The shop's line of instructions, the tool's description and the text the server puts around the tools travel with every request. That text is the model's chat template, which the server applies: when there are tools, it writes "# Tools", "You may call one or more functions to assist with the user query." and how to write a call. How many of the 205 tokens each part takes was not measured. The second request, with the question, the model's own request and the result, is 307.

**The model asked for the tool only when it had a number to put in.** With no number it asked the customer for one. With a number that does not exist, it asked for the tool, and passed the function's error on politely.

**One round trip is not enough for two orders.** The model's reply held two `tool_use` blocks, and `ask` was written to run one. Episode 15 puts the round trip in a loop, which runs every request and goes on until the model stops asking.

## Five things that are not obvious

- **Every tool request needs a result, even one that is not run.** Anthropic's page on handling tool calls says to add "one `tool_result` block for each `tool_use` block", "even if the tool failed", and its page on parallel tool use says that for a call you choose not to run you "still return a `tool_result` for it with `is_error: true` and a brief explanation" (both read 17 December 2026). Claude's API refuses the next request otherwise. llama.cpp's server is not as strict: until 17 December this example sent one result for two requests, and the server let it through. Now `ask` sends `NOT_RUN` for every request it does not run, so the same code works against Claude.
- **A request that does not fit the function stops the program.** `ask` calls `get_order_status(**call["input"])`. If the model left the number out, or sent a name the function does not take, Python raises an error. That did not happen in any run. Episode 17 sends the model an error message instead, so that it can try again.
- **The wording of an answer can change from run to run, even at a temperature of 0.** The server keeps what it has just read, and a reply depends a little on what was asked before it. The tool requests were the same in every run: which tool, and which number.
- **A vague description did not make this model fail here.** In a trial the tool was named `lookup`, described as "Looks something up." and its input was called `id`. The model still asked for it with 1042. One tool and one number in the question leave little to get wrong, so the trial is not in the example. Episode 17 measures descriptions on a harder case.
- **The order records are sample data.** `make_emails.py` makes one order for each order number in the emails, with a date and a status that fit what the customer wrote. Order #1042 is Dana's desk lamp from episode 1.

`order_status.py` ends with its checks: the first request holds one message and the second three, the first reply stops for the tool and asks for order 1042, the function finds Dana's order, the second reply is an answer and not another request, and both requests for two orders got a result, in their order, with only the first one run.
