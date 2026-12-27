# Episode 13 · Measuring RAG: is the search or the model to blame?

The code behind episode 13: a question-answering program measured in two places. Code says whether the search handed over a passage that answers. A judge says whether the answer sticks to the passages it was handed. Then one stage is changed, and both are measured again.

| File | What it is |
|---|---|
| `measure.py` | The local half. It cuts the shop's four documents into 31 passages, searches them for each of thirty questions, scores the search in code, and has an open model write the answers. It does all of that twice: with the search by meaning alone, and with the keyword search of episode 12 added. |
| `judge.py` | Claude as the judge. One call for each run: thirty cases, each a question, its three passages and the answer, and a verdict for each: "sticks" or "strays". `boxes` then puts the two scores together. |
| `rag.py` | What both programs share: the thirty questions, the instructions the answering model works from, `found`, the search's score, and the shop's four documents cut into 31 passages, which episode 46 reads too. |
| `measure.json`, `judge.json` | What the last runs saved. The video reads everything from these two files. |
| `../shop/rag_questions.json` | The thirty questions. 25 have the words of a passage that answers them. Five have none, because nothing in the shop's documents answers them. |

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing.

```sh
docker compose --profile chat run --rm examples python R8-measuring-rag/measure.py
docker compose run --rm --no-deps examples python R8-measuring-rag/judge.py
```

The first command runs on the laptop and costs nothing. `--profile chat` starts the open model that writes the answers, Qwen3-4B-Instruct, in a container of its own (`chat-model`). Its file is 2.5 GB, and it is downloaded on the first start. Without the flag the program stops at once and prints this command. To stop the model afterwards: `docker compose stop chat-model`.

The second command asks Claude, through the Claude Agent SDK, signed in with a Claude subscription. No API key is involved. Sign in once:

```sh
docker compose run --rm --no-deps examples claude setup-token
```

Open the link it prints and approve. The browser shows a code: paste it back into the terminal. The terminal then prints the token. Put the token, not the browser's code, in `.env` as `CLAUDE_CODE_OAUTH_TOKEN=...`. It lasts a year. Treat it as a password.

`judge.py` keeps each run's judgements in `judge.json` as soon as they arrive, and does not ask again for a run whose answers have not changed. Delete `judge.json` to have everything judged anew.

## A subscription is for your own use

Signing in with a Claude subscription is meant for your own use. Claude Code's page on legal and compliance says that a plan's usage limits "assume ordinary, individual usage of Claude Code and the Agent SDK". A product you build for other people must not run on your sign-in: "Each end user must authenticate with their own Anthropic API key, Claude subscription plan credentials, or 3P inference provider credential" (read 17 December 2026, https://code.claude.com/docs/en/legal-and-compliance). The same code works with an API key: set `ANTHROPIC_API_KEY` and leave the token out.

## Time and cost of one run

`measure.py` takes about 14 to 15 minutes (853 s and 820 s on 11 December, 921 s on 17 December) and costs nothing. Runs on the same computer save the same answers for the same passages: at a temperature of 0 the model gives the same text again. The run of 17 December, with the rule for ties below, gave the first run's thirty answers word for word, and changed three answers of the second run, whose passages had moved. Nearly all of the time is the open model writing: about 5 tokens a second, on 6 cores with no graphics card. The second run asks it again only where a question's passages have changed, which was the case for 29 of the 30.

`judge.py` made two calls to Claude Opus 5.5 at maximum effort:

| Call | Time | Tokens in | Tokens out | Of which reasoning |
|---|---|---|---|---|
| The thirty answers of the first run | 86.8 s | 9,673 | 11,071 | 9,552 |
| The thirty answers of the second run, on 17 December | 137.8 s | 9,848 | 17,581 | 16,074 |

The calls are part of the subscription. The SDK's estimate for the two at pay-as-you-go prices is $0.73 ($0.30 and $0.43). The first was made on 11 December. The second run was judged on 11 December too (141.0 s, 17,904 tokens out, $0.43) and judged again on 17 December, after the rule for ties changed three of its answers. Measured on a MacBook Pro (M1 Pro), in Docker. The `chat-model` container is limited to 6 cores and 6 GB: it used 3.5 GB of its own, and the model's file, 2.3 GB, is counted on top while it is open.

## The two scores

**Score one: was a passage that answers handed over?** Each of 25 questions is listed with the words of a passage that answers it. The search is a hit when those words are in the three passages the model is handed. Code counts it, and no model is asked.

**Score two: does the answer stick to its passages?** The judge reads the question, the three passages and the answer. An answer sticks when everything it says is backed by the passage it names, or when the passages do not answer and it says only "Not enough evidence." It strays when it says something the passages do not say, names a passage that does not back it, gives no answer although the passages hold one, or answers although they hold none.

The judge is also asked whether the passages hold what the question needs. Code knows that from the marked answers, so this checks the judge: it agreed on 30 of 30, in both runs.

## What the last run showed

| | The search found a passage that answers | Answers that stick |
|---|---|---|
| Before: the search goes by meaning | 22 of 25 | 27 of 30 |
| After: the keyword search is added, and the first five of each list are made into one | 23 of 25 | 28 of 30 |

The two scores together, as counts of questions:

| | Before | After |
|---|---|---|
| Found, and the answer sticks | 20 | 22 |
| Found, and the answer strays: the model's fault | 2 | 1 |
| Not found, and the answer sticks: the search's fault | 2 | 1 |
| Not found, and the answer strays: both failed, and it counts with the search | 1 | 1 |
| Nothing answers, and it says so | 5 | 5 |
| Nothing answers, and it answers anyway | 0 | 0 |

**Both stages fail, on different questions.** Before the change the search missed three questions. For two of them the model said "Not enough evidence.", which is the right thing to do with the wrong passages. For the third it guessed: Tom asks whether he can still return a lamp after nine days, the passage with the 30 days came 11th, and the answer begins "Yes, you are still in time to return it, as the return window is not specified in the provided passages".

**The model also fails with the right passage in front of it.** "I live in Toronto. Do you deliver to Canada?" was handed "We do not deliver abroad yet." as its first passage, and the model replied "Not enough evidence." It did so in both runs.

**Changing the search changed the answers too.** With the keyword search added, 29 of the 30 questions were handed other passages, or the same ones in another order. The question about the scratched lamp found its passage, and got its answer. The question about the engraved frame had its passage in first place both times: the first time the model said "Not enough evidence.", and the second time, with other passages beside it, it answered correctly. Nobody had touched the model.

**A number after a sentence is not proof.** In the second run Tom was told: "Yes, you can still return it because the policy allows a return without sending the item back, as long as it's damaged or faulty. [1]" Passage 1 is about damaged items. It says nothing about a lamp he has changed his mind about. The judge's note on it: "No passage covers returns after a change of mind, yet the answer says yes by relying on passage [1], which only covers damaged or faulty items."

**Handing over more passages would help the search a little:** by meaning alone, 20 of 25 with one passage, 22 with three, 23 with five and 24 with ten.

## Six things that are not obvious

- **The answers come from an open model on the laptop, not from Claude as in episode 10.** So sixty answers, and every run again, cost nothing. Claude does what only a strong model can do here: it judges.
- **The handbook is in now.** The program of episode 10 had the three policies, 18 passages. With the handbook's 13 pieces there are 31. A piece of the handbook keeps the headings it stood under, as in episode 11.
- **"needs" lists alternatives.** Two questions are answered by the guarantee and by the handbook in different words. Either passage counts.
- **Two of the thirty questions were labelled "not in the policy" in episodes 6 and 7** (delivery to Canada, and changing the address). Those episodes put only the returns policy in front of the model. Here the delivery policy is in, and it answers both.
- **Five of each list are fused, because that was the best setting episode 12 measured, and a tie goes to the later passage, as there.** With three, five or ten of each list the search here finds 23 of 25 either way, with this rule for ties or with the old one, which gave every tie to the search by meaning.
- **These numbers are from thirty questions that were written for the course.** They show how to measure. A real test set comes from what customers really ask, and it goes stale.

`measure.py` ends with two checks: the words that answer each question are in the shop's documents, so a miss is the search's fault and not the test set's, and no answer names a passage it was not given.
