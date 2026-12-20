# Episode 4 · Structured output: turn messy text into data

The code behind episode 4: one form, written as a JSON schema, and two ways to make a model's answer fit it.

| File | What it is |
|---|---|
| `form.json` | The form: supplier, invoice number, date, the lines of the invoice, total. Both programs use it. |
| `fill_local.py` | The first way. A small open model on the laptop, with every token that would break the form ruled out as it writes. It shows, token by token, what the model wanted and what the form allowed. |
| `fill_claude.py` | The second way. Claude writes its answer, and the Claude Agent SDK checks the finished answer against the schema and asks again if it does not fit. |
| `check.py` | What both do with a filled form: check in code that the lines add up to the total, compare it with what the invoice says, and write a CSV. `python check.py` tests the check itself. |
| `fill_local.json`, `fill_claude.json` | What the last run saved. The video reads every number and every form from these two files. |
| `fill_local.csv`, `fill_claude.csv` | The rows for the spreadsheet: one for each line of each invoice. |
| `../shop/invoices.json` | Five made-up supplier invoices, as emails, each with the correct reading beside it. The fifth supplier added up its own invoice wrongly, on purpose. |

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing.

```sh
docker compose run --rm examples python L4-structured-output/fill_local.py
docker compose run --rm --no-deps examples python L4-structured-output/fill_claude.py
```

- `fill_local.py` needs no sign-in. The small model starts by itself.
- `fill_claude.py` calls Claude through the Claude Agent SDK, signed in with a Claude subscription. No API key is involved. Sign in once:

  ```sh
  docker compose run --rm --no-deps examples claude setup-token
  ```

  Open the link it prints and approve. The browser shows a code: paste it back into the terminal. The terminal then prints the token. Put the token, not the browser's code, in `.env` as `CLAUDE_CODE_OAUTH_TOKEN=...`. It lasts a year. Treat it as a password.

## A subscription is for your own use

Signing in with a Claude subscription is meant for your own work on your own computer. Anthropic's terms say that a product you build for other people must use an API key instead, and must not pass your subscription sign-in on to them. The same code works with an API key: set `ANTHROPIC_API_KEY` and leave the token out.

## Time and cost of one run

| Program | Time | Cost |
|---|---|---|
| `fill_local.py` | About 40 seconds for its eight calls to the small model. | Nothing |
| `fill_claude.py` | 32 seconds: one call to Claude Opus 5.5 at maximum effort, for all five invoices. 1,890 tokens in and 4,167 out, of which 3,328 were reasoning. | Part of the subscription. The SDK's estimate at pay-as-you-go prices is $0.10. |

Measured on 8 December 2026 on a MacBook Pro (M1 Pro), in Docker.

## What the last run showed

**Left alone, the small model writes a letter.** Asked to fill in the form for the first invoice, it began "Invoice BL-2291. Dear Sam, I hope this message finds you well."

**With the form, the server overruled it.** Of the first 34 tokens it wrote, 5 were not the token it wanted most:

| It wanted | Chance | The form allowed | It wrote |
|---|---|---|---|
| `Inv` | 11.6% | only tokens that begin with `{` (`{` and `{"`) | `{` |
| `Inv` | 64.5% | only spellings of `supplier` | `supp` |
| `_` | 46.5% | the end of the label | `":` |
| `inv` | 32.5% | only spellings of `date` | `date` |
| ` March` | 93.4% | only digits | `0` |

**All five forms came out valid, and none was right.**

| Invoice | Lines add up to the total | Not what the invoice says |
|---|---|---|
| Brightside Lighting | No | The date (3003-03-20), and a third line called "Total Due" |
| Hartwell Ceramics | No | The date (1404-04-20), and all six lines |
| Tick & Tock Clockworks | Yes | The supplier's name ("Ticktock Clocks") |
| Loomhouse | Yes | The date (9600-06-09), and a third line that is not on the invoice |
| Frameworks | No | The date (2176-07-26), and both quantities |

The check in code sends three of the five to a person. Two wrong forms pass it: it only checks the sums.

**Claude's five forms all say what the invoices say.** It handed in one answer and that answer fit the schema. Four forms add up. The fifth does not, and that is the invoice's fault: 18 at 12.00 and 8 at 16.50 come to 348.00, and the supplier wrote 358.00. The check sends that one to a person.

`fill_local.py` checks on every run that each answer has exactly the form's fields, a date in its pattern and no more lines than it allows, and that the form overruled the model at least once. `fill_claude.py` checks that five forms came back in that shape. What the values are is not checked by either: they change with the model, and Claude's change from run to run.

## Things that are not obvious

- **The small model never sees the form.** The schema goes only to llama.cpp's server, which uses it to rule tokens out. The model's prompt holds the role, the email and "Fill in the form for this invoice." llama.cpp's grammar README says so: "The model has no visibility into the schema, so if you want it to understand the expected structure, describe it explicitly in your prompt." This example leaves the form out of the prompt on purpose, to show what holding the model to it does by itself. In your own program, describe the form in the prompt too. Claude, the second way, does get the schema: the SDK hands it to Claude as a tool named `StructuredOutput`.
- **A valid form is guaranteed only for an answer that finishes.** `"maxItems": 6` in the form is what stops the small model. Without it, it wrote lines for one invoice until it ran out of room (`max_tokens` is 600), and the answer was cut off in the middle: no longer valid JSON. Claude's API says the same of its own way of holding tokens to a schema ("Token limit reached"), and the SDK's way ends in an error, `error_max_structured_output_retries`, when no try fits.
- **The "allowed" list shows the form at work only where the form acted.** llama.cpp draws a token first and applies the form only when that draw breaks it, and `post_sampling_probs` returns the list as it stood then. So at a step where the first draw fitted, the "allowed" list is the model's own, and can hold tokens the form forbids: right after `{` it lists `Inv`. The video shows only steps where this makes no difference.
- The steps with their chances come from picking each token by weighted dice, with a seed, as episode 1 did. The five whole forms are written with the likeliest token that fits each time. So the date in the steps starts "30", and the date in the finished form is "3003-03-20".
- **The check in `check.py` assumes no tax or delivery.** These made-up invoices have none, so their lines add up to the total. On a real invoice, add the tax and the delivery to the lines before you compare.
- The check's verdicts in `fill_claude.json` were worked out again after the run, from the forms as Claude returned them. The first version of `check.py` compared the total 288 with 288.0 as text and called them different.
