# Episode 6 · Why LLMs make things up, and three ways to make it rarer

The code behind episode 6: a small open model invents a date and a rule, three fixes are tried on it, and Claude gets the same three fixes.

| File | What it is |
|---|---|
| `invent.py` | The small model. It writes a shipping date it cannot know, five times. It answers one customer with nothing to go on, then with the returns policy in front of it, then with leave to say that it does not know. Then it answers thirty customers, each answer with the sentence of the policy it rests on, and the check runs. |
| `grounded.py` | Claude, with all three fixes, on the same thirty customers in one call. The same check runs. |
| `check.py` | What both share: the instructions, the form of an answer, and the check that looks for the quoted sentence in the policy. |
| `invent.json`, `grounded.json` | What the last runs saved. The video reads every result from them. |
| `../shop/questions.json` | Thirty made-up customers with one question each. Each is labelled with what the policy says. Episode 7 uses the labels. |
| `../shop/returns_policy.md` | The shop's returns policy. |

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing.

```sh
docker compose run --rm examples python L5-why-llms-make-things-up/invent.py
docker compose run --rm --no-deps examples python L5-why-llms-make-things-up/grounded.py
docker compose run --rm --no-deps examples python L5-why-llms-make-things-up/check.py
```

The first needs the small local model, which starts by itself. The second calls Claude through your Claude subscription: sign in once, as the repository's first page says. No API key is used. The third tests the check by itself.

## Time and cost of one run

- `invent.py`: about four and a half minutes, and it costs nothing. Measured: 269 and 274 seconds.
- `grounded.py`: one call to `claude-opus-5-5` at maximum effort. It took 179 seconds, with 2,641 tokens in and 23,272 out, of which 20,457 were the model's reasoning. The SDK's estimate at pay-as-you-go prices was $0.49. On a subscription the call counts against the plan's limits and costs nothing extra.

Measured on 8 December 2026 on a MacBook Pro (M1 Pro), in Docker, with the local model's container limited to 4 cores and 2 GB.

## What the last runs showed

**A date it cannot know.** After "Your order #1042 was shipped on", the small model's likeliest next token was " December", at 14.8%. Asked five times with the dice, it wrote five different endings: "timeline ten", "day seven by our courier service", "a Tuesday", "Monday, December 20, 2007" and "6/8/12". Only the last two are dates. Without the dice, taking the likeliest token each time, the same model writes " December 12, 2015." on every run (episode 1), so an answer that never changes can still be made up.

**One customer, three desks.** Paul asks for a swap, which the policy rules out. Lena asks whether the shop delivers to Canada, which the policy does not cover.

| What the small model has | To Paul | To Lena |
|---|---|---|
| Nothing | "I'd be happy to swap the grey desk lamp for the green one." | "Yes, I deliver to Canada." |
| The policy | "We can swap the grey desk lamp for the green one." | "Yes, we deliver to Canada." |
| The policy, "answer only from it", and leave to not know | It says that as an AI it cannot swap items, and sends him to customer service. | "I do not have the ability to deliver to Canada." |

The third row adds one line to the instructions, `ONLY` in `check.py`, and that line holds two sentences: "Answer only from the returns policy below." and "If the policy does not answer the customer, say that you do not know." They were added together, so the change in this row comes from both.

**The check, on thirty customers.**

| | Answers whose quoted sentence is in the policy |
|---|---|
| The small model | 1 of 30. It was Paul's: it copied the real line and said no. |
| Claude | 30 of 30. Twenty quote a sentence. Ten quote nothing and say that the policy does not say. |

## Things that are not obvious

- **The fixes make made-up answers rarer. They do not stop them.** With all three in place the small model still made up a source: for Lena it quoted "We do not deliver to Canada.", which is not in the policy, and the check stopped it. Anthropic's guide to the same fixes says it too: "although these techniques significantly reduce hallucinations, they don't eliminate them entirely."
- **The check is narrow.** It proves that the quoted sentence is in the policy. It does not prove that the answer follows from that sentence. Episode 7 measures how often an answer is right.
- **The small model's form has length limits, and Claude's has none.** The small model does not always stop writing, so `invent.py` gives the two texts in its form a limit of 200 characters. Without it, some forms were cut off before they closed.
- **A new run of `invent.py` gives the same answers** to Paul, to Lena and to the thirty, because those are picked as the likeliest token each time. The five endings use the dice with fixed seeds, so they repeat too. Another computer or another build of llama.cpp can still give other text.
