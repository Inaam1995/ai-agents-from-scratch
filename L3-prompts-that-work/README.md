# Episode 3 · Prompts that work: brief the model like a new hire

The code behind episode 3: one program that answers the same customer email three ways, and then drafts a reply to each of five emails.

| File | What it is |
|---|---|
| `draft.py` | The program. It briefs Claude three ways and saves every reply. |
| `briefing.md` | The briefing: who the shop is, the task, the rules and the format. The returns policy is put in where it says `{policy}`. |
| `example_replies.json` | Three emails with the replies the shop sent. They are made up for this course. The third way shows them to the model. |
| `emails.json` | Five made-up customer emails. Each one tests a different rule of the returns policy, and its `rule` field says which. |
| `../shop/returns_policy.md` | The shop's returns policy. Later episodes use it too. It is made up, and was written to agree with the UK's rules for online sales as its government describes them. It is sample data, not legal advice. |
| `draft.json` | What the last run saved. The video reads every reply and number from it. |

## The three ways

| Way | What the model is given |
|---|---|
| Bare | One line: "Answer customer emails for a small online shop. Be calm, kind and brief." That was all of episode 1's instructions. |
| Briefing | `briefing.md` with the returns policy inside it: context, task, rules, format. |
| With examples | The briefing, and the three replies from `example_replies.json`. |

All three answer the first email in `emails.json`. The third way then answers the other four.

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing.

```sh
docker compose run --rm --no-deps examples python L3-prompts-that-work/draft.py
```

It calls Claude through the Claude Agent SDK, signed in with a Claude subscription. No API key is involved. Sign in once:

```sh
docker compose run --rm --no-deps examples claude setup-token
```

Open the link it prints and approve. The browser shows a code: paste it back into the terminal. The terminal then prints the token. Put the token, not the browser's code, in `.env` as `CLAUDE_CODE_OAUTH_TOKEN=...`. It lasts a year. Treat it as a password.

## A subscription is for your own use

Signing in with a Claude subscription is meant for your own work on your own computer. Anthropic's terms say that a product you build for other people must use an API key instead, and must not pass your subscription sign-in on to them. The same code works with an API key: set `ANTHROPIC_API_KEY` and leave the token out.

## Time and cost of one run

One run took 22 minutes: seven calls to Claude Opus 5.5 at maximum effort, one after another.

| Call | Words in the reply | Tokens in | Tokens out | Of which reasoning | Time |
|---|---|---|---|---|---|
| Bare, to Marcus | 170 | 512 | 7,257 | 6,933 | 71 s |
| Briefing, to Marcus | 89 | 1,267 | 30,718 | 30,554 | 274 s |
| With examples, to Marcus | 58 | 1,774 | 27,312 | 27,215 | 251 s |
| With examples, to Hannah | 81 | 1,737 | 27,786 | 27,646 | 250 s |
| With examples, to Kofi | 56 | 1,743 | 20,559 | 20,454 | 188 s |
| With examples, to Elena | 56 | 1,759 | 14,166 | 14,059 | 129 s |
| With examples, to Tariq | 89 | 1,736 | 17,430 | 17,274 | 158 s |
| All seven | | 10,528 | 145,228 | 144,135 | 1,320 s |

The calls are part of the subscription and count against the plan's usage limits. The SDK's estimate at pay-as-you-go prices is $2.95 for the seven.

Nearly all the tokens out are the model's reasoning. That is the maximum effort setting, which this course uses. Leave the `effort` line out of `draft.py` and the model answers far sooner, with far fewer tokens.

Measured on 8 December 2026. Every run gives different replies and different numbers.

If a call fails, nothing is saved, and a rerun makes all seven calls again.

## What the last run showed

- **Bare.** The reply cannot be sent. It has a subject line and five blanks in brackets: the return address, the postage, the number of days, a name and the shop's name. Above it the model left a note: "I don't have your returns policy or return address".
- **Briefing.** 89 words, every fact from the policy, nothing in brackets, signed Sam. It reads like the policy: "a change of mind rather than a fault", "unused and undamaged".
- **With examples.** 58 words, the same facts, in the plainer voice of the three examples.
- **The five drafts.** All keep to the format. The one to Tariq does not guess whether his parcel arrived, and ends with a `CHECK:` line for Sam, as the briefing asks. The one to Kofi offers "a replacement mug or refund you for the broken one", where the policy says a replacement or a refund in full: a promise the briefing did not cover.

## Three things that are not obvious

- The instructions travel in `system_prompt` and the customer's email in `prompt`. They are two separate slots, so the model knows which words are the shop's and which are the customer's.
- The policy and the examples are wrapped in tags (`<policy>`, `<examples>`, `<example>`). Anthropic's prompting guide recommends that, so the model can tell instructions, reference text and examples apart.
- The program ends by checking two of the briefing's own format rules on all five drafts: nothing left in brackets, and a line that holds only "Sam". If the model breaks one, the run stops and says which reply.
