# Episode 2 · Tokens and context windows: why AI forgets, and what it costs

The code behind episode 2: two short Python programs, and a year of made-up support email for them to read.

| File | What it is |
|---|---|
| `window.py` | Counts the year's emails in tokens, sends them all to a small model that cannot hold them, tests what the model still knows on a full desk, and then does the job in pieces. The video's pictures are drawn from what it saves. |
| `one_call.py` | Sends the same year of email to Claude in one call, and saves the tokens that went in and came out. |
| `window.json`, `one_call.json` | What the last run saved. The video reads every number from these two files. |
| `../shop/emails.json` | The 200 emails. They are sample data, written by `../shop/make_emails.py`. The first one is Dana's, from episode 1. |

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing.

```sh
docker compose run --rm examples python L2-tokens-and-context-windows/window.py
docker compose run --rm --no-deps examples python L2-tokens-and-context-windows/one_call.py
```

- `window.py` needs no sign-in. The small model starts by itself. One run takes about ten minutes, because the model reads a full window twice.
- `one_call.py` calls Claude through the Claude Agent SDK, signed in with a Claude subscription. No API key is involved. Sign in once:

  ```sh
  docker compose run --rm --no-deps examples claude setup-token
  ```

  Open the link it prints and approve. The browser shows a code: paste it back into the terminal. The terminal then prints the token. Put the token, not the browser's code, in `.env` as `CLAUDE_CODE_OAUTH_TOKEN=...`. It lasts a year. Treat it as a password.

Without Docker you need Python 3.10 or newer. For `window.py`, start llama.cpp's server yourself with `llama-server -hf HuggingFaceTB/SmolLM2-360M-Instruct-GGUF --port 8080 --cache-ram 0`.

## A subscription is for your own use

Signing in with a Claude subscription is meant for your own work on your own computer. Anthropic's terms say that a product you build for other people must use an API key instead, and must not pass your subscription sign-in on to them. The same code works with an API key: set `ANTHROPIC_API_KEY` and leave the token out.

## Time and cost of one run

| Program | Time | Cost |
|---|---|---|
| `window.py` | 9 minutes 27 seconds. Two of its calls fill the model's window, and each of those took about three minutes. The 15 calls of the part that works in pieces took 197 seconds together. | Nothing |
| `one_call.py` | 172 seconds. It asks Claude Opus 5.5 for maximum effort, so the model reasons for most of that time. | Part of the subscription. It counts against the plan's usage limits. At pay-as-you-go prices the tokens come to $0.54: see below. |

Measured on 8 December 2026 on a MacBook Pro (M1 Pro), in Docker, with the local model limited to 4 cores and 2 GB, while three other containers on the laptop each kept a core busy. The model's container used at most about 1 GB.

## What the last run showed

The model is SmolLM2-360M-Instruct. Its window holds 8,192 tokens.

- The 200 emails are 10,129 words and 13,494 of this model's tokens. They do not fit.
- Sent all at once, the server refuses: "request (13509 tokens) exceeds the available context size (8192 tokens), try increasing it".
- Asked for the order number of Dana's desk lamp, which is #1042 and stands only in the first email of the year:

  | What is on the desk | Tokens in | Time | It answered |
  |---|---|---|---|
  | The first 10 emails | 762 | 8.2 s | "Order #1042". Right. |
  | The newest 119 emails, which is what fits. Dana's email has fallen off. | 8,040 | 179.3 s | "…is 2656." Another customer's order: Chloe's, from email 168, which was still on the desk. |
  | The oldest 119 emails. Dana's email is on the desk, at the far end. | 8,078 | 181.6 s | "…is 1069." Wrong, although the answer was in front of it. |

- In pieces of at most 1,000 tokens of email, the year is 14 pieces. With one more call on the 14 notes, that is 15 calls: 14,824 tokens in, 744 tokens out, 197 seconds.
- From the notes, the model said that customers write most about "the delayed delivery of their orders". The labels in the sample data agree: 62 of the 200 emails are about a late delivery, more than about anything else.

- Claude read the same 200 emails in one call: 18,178 tokens in, against the 13,494 the small model counts for the emails alone. Its request also holds one line of instructions and two questions. It wrote 23,288 tokens, of which 23,120 were its own reasoning and 168 the answer.
- Its answer names late deliveries (62 emails), returns and refunds (38) and damage on arrival (31). Those are exactly the counts of the labels in the sample data. It also gave Dana's order number, #1042.
- At list prices that is $0.07 for the tokens in ($4 for a million) and $0.47 for the tokens out ($20 for a million). The SDK's own estimate for the call is higher, $0.61. The likely reason is that Claude Code stores the prompt in its cache, and writing to the cache costs more than plain input. That reason is a reading of the numbers: the run does not report it.

The first three results are checked on every run: the year does not fit, every piece does, and the model answers #1042 with ten emails on the desk and something else once Dana's email has fallen off. What it answers with the oldest 119 emails on the desk is not checked. It can differ on another computer or another version of llama.cpp. `one_call.py` checks that more went in than the small model's window holds, and that the reply has Dana's order number in it. Every run of it gives a different reply and different numbers.

## Three things that are not obvious

- The model is very small, and its notes are rough. Some of them state things no customer wrote. The method is the point here, not the quality of this model's summary.
- `window.py` asks in chat form, with `temperature` 0, so a rerun on the same computer gives the same answers.
- The small model's count is not Claude's count. Every model family cuts text into tokens in its own way, so the same emails come to a different number of tokens on Claude. Count with the model you are going to use.
