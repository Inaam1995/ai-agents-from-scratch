# AI Agents from Scratch

The code from *AI Agents from Scratch*, a free course of short animated episodes [on YouTube](https://www.youtube.com/@jiddatlabs) by [Jiddat Labs](https://jiddatlabs.com). Each episode has a folder here with the Python programs it shows, the data they use, and what their last run saved, which is where the numbers in the video come from.

| Episode | Title | Code |
|---|---|---|
| 1 | [What an LLM actually does](https://youtu.be/wSMehSTSUXI) | [L1-what-an-llm-does](L1-what-an-llm-does/) |
| 2 | [Tokens and context windows: why AI forgets, and what it costs](https://youtu.be/Iz0amp8rMBU) | [L2-tokens-and-context-windows](L2-tokens-and-context-windows/) |
| 3 | [Prompts that work: brief the model like a new hire](https://youtu.be/WCM2Mdn0Vrw) | [L3-prompts-that-work](L3-prompts-that-work/) |
| 4 | [Structured output: turn messy text into data](https://youtu.be/crO6Fyw1ytY) | [L4-structured-output](L4-structured-output/) |
| 5 | [Browser automation in 5 minutes, with Python and Playwright](https://youtu.be/XPvX4Aeexpg) | [W1-browser-automation](W1-browser-automation/) |
| 6 | [LLM hallucinations: why models make things up, and 3 fixes](https://youtu.be/AUQ-HQQQp8w) | [L5-why-llms-make-things-up](L5-why-llms-make-things-up/) |
| 7 | [LLM evals in 7 minutes: is your prompt actually good?](https://youtu.be/e6Smb6QP3u0) | [L8-evals](L8-evals/) |
| 8 | [Web scraping with an LLM: any page into clean data](https://youtu.be/HQML7phZU2M) | [W2-web-page-to-data](W2-web-page-to-data/) |
| 9 | [Embeddings: how a computer knows "money back" means "refund"](https://youtu.be/E0ScIjjwTpA) | [R1-embeddings](R1-embeddings/) |
| 10 | [RAG explained in one picture: answers from your own documents](https://youtu.be/Wx9QV4IOaCY) | [R2-rag](R2-rag/) |
| 11 | [Chunking: the step that makes or breaks RAG](https://youtu.be/qzJlPzJF3OQ) | [R4-chunking](R4-chunking/) |
| 12 | [Hybrid search and reranking: when RAG misses the obvious](https://youtu.be/8SYwJtJNeXQ) | [R5-hybrid-search](R5-hybrid-search/) |
| 13 | [Measuring RAG: is the search or the model to blame?](https://youtu.be/KK51AJPStFQ) | [R8-measuring-rag](R8-measuring-rag/) |
| 14 | [Tool calling: how an LLM takes actions](https://youtu.be/qZfvBmUYYR4) | [A1-tool-calling](A1-tool-calling/) |
| 15 | [Build an AI agent from scratch in 60 lines of Python](https://youtu.be/pIT7P9t4Dvo) | [A2-agent-loop](A2-agent-loop/) |

A folder is named after the episode's place in the course plan, and the episode's number is in the title of its README.

## Run the code

Everything runs in Docker, so you need Docker and nothing else (Docker Desktop on a Mac or Windows). In this folder:

```sh
cp .env.example .env
docker compose run --rm examples python L1-what-an-llm-does/next_token.py
```

The first run builds the image and downloads a small open model of about 385 MB. Each episode's README says what to run, what it needs, and what the last run showed.

## Sign in to Claude

Some programs call Claude through the Claude Agent SDK, signed in with a Claude subscription. No API key is involved. Each episode's README says which of its programs do: episode 1's `next_token.py`, for one, needs no sign-in. Sign in once:

```sh
docker compose run --rm --no-deps examples claude setup-token
```

Open the link it prints and approve. The browser shows a code: paste it back into the terminal, which then prints the token. Put the token, not the browser's code, in `.env` as `CLAUDE_CODE_OAUTH_TOKEN=...`. It lasts a year. Treat it as a password.

Signing in with a subscription is meant for your own work on your own computer. Anthropic's terms say that a product you build for other people must use an API key instead, and must not pass your subscription sign-in on to them.

## Found a mistake?

If something here is wrong, or no longer runs, please open an issue.
