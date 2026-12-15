# Episode 1 · What an LLM actually does

The code behind episode 1: two short Python programs and one made-up customer email.

| File | What it is |
|---|---|
| `email.txt` | The email both programs use. |
| `first_call.py` | Sends the email to Claude and prints the reply as it streams in. This is the program shown in the video. |
| `next_token.py` | Asks a small open model for its five likeliest next tokens, with and without the email in front. The video's diagram is drawn from what it saves. |
| `next_token.json`, `first_call.json` | What the last run saved. The video reads every number from these two files. |

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing.

```sh
docker compose run --rm examples python L1-what-an-llm-does/next_token.py
docker compose run --rm examples python L1-what-an-llm-does/first_call.py
```

- `next_token.py` needs no sign-in. Its first run downloads the model, about 385 MB.
- `first_call.py` calls Claude through the Claude Agent SDK, signed in with a Claude subscription. No API key is involved. Sign in once:

  ```sh
  docker compose run --rm --no-deps examples claude setup-token
  ```

  Open the link it prints and approve. The browser shows a code: paste it back into the terminal. The terminal then prints the token. Put the token, not the browser's code, in `.env` as `CLAUDE_CODE_OAUTH_TOKEN=...`. It lasts a year. Treat it as a password.

Without Docker you need Python 3.10 or newer and, from the top folder of the repository, `pip install -r requirements.txt`, which also installs Claude Code. For `next_token.py`, start llama.cpp's server yourself with `llama-server -hf HuggingFaceTB/SmolLM2-360M-Instruct-GGUF --port 8080`.

## A subscription is for your own use

Signing in with a Claude subscription is meant for your own work on your own computer. Anthropic's terms say that a product you build for other people must use an API key instead, and must not pass your subscription sign-in on to them. The same code works with an API key: set `ANTHROPIC_API_KEY` and leave the token out.

## Time and cost of one run

| Program | Time | Cost |
|---|---|---|
| `next_token.py` | 6 seconds. The first run takes about 30 seconds longer while the model downloads and loads. | Nothing |
| `first_call.py` | 66 seconds and 102 seconds in two runs. It asks Claude Opus 5.5 for maximum effort, so the model reasons for most of that time. | Part of the subscription. It counts against the plan's usage limits. The program also prints what the same tokens would cost at pay-as-you-go prices: $0.14 and $0.20 for those two runs, an estimate. |

Measured on 7 and 8 December 2026 on a MacBook Pro (M1 Pro), in Docker, with the local model limited to 4 cores and 2 GB.

## What the last run showed

The model is SmolLM2-360M-Instruct: 361,821,120 parameters and a vocabulary of 49,152 tokens.

- The sentence "It still hasn't arrived, and nobody has answered my last two emails." is 12 words and 15 tokens.
- After "Dear Dana, I am very sorry that your", the likeliest next token is "daughter" at 15.9%. With the email in front of the same words it is "order" at 92.9%.
- Asked to continue "Your order #1042 was shipped on", it writes "December 12, 2015." It has no way to know that.

- Claude's reply to the email used 472 tokens in and 9,955 tokens out. Of the tokens out, 9,674 were the model's own reasoning and 281 were the reply. Reasoning is counted, and priced, as tokens out.

The second result holds on every run, because the script checks it. The sentence it writes depends on the seed in the script, and can differ on another computer or another version of llama.cpp.

## Three things that are not obvious

- `first_call.py` sets `effort="max"`. Leave that line out and the model answers in a few seconds with far fewer tokens. Every run gives a different reply and different numbers, and the video shows whichever run was saved last.
- `first_call.py` gives the model no tools (`tools=[]`) and its own instructions, so it is a plain question and answer. Left at its defaults, the SDK would start a full coding agent.
- In chat mode the small model answers "I don't have real-time capabilities" when asked about an order. It invents the date only when it is given plain text to continue, which is how `next_token.py` asks.
