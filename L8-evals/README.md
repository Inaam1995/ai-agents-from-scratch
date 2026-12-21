# Episode 7 · Is it actually good? Evals in 7 minutes

The code behind episode 7: a test set of thirty labelled questions, a scorer written by hand, and two judges.

| File | What it is |
|---|---|
| `../shop/questions.json` | The test set: thirty customers' questions about returns. Each was labelled by hand with what the shop's policy says (yes, no, or not in the policy: ten of each), and with the sentence of the policy that the label rests on. |
| `score.py` | The scorer. A small open model answers all thirty, then answers them again after one change: it writes its reply before its verdict. A check in code counts the verdicts that match the labels. It also works out what a score has to beat, and scores the thirty answers Claude gave in episode 6. |
| `grade.py` | What the two judges share: the rubric, the form a judgement comes back in, the thirty answers to judge (the small model's second run), and the count of how often a judge agrees with the labels. |
| `judge_local.py` | The small model as the judge. |
| `judge_claude.py` | Claude as the judge: one call for all thirty, each judgement in a form that the Claude Agent SDK checks. |
| `score.json`, `judge_local.json`, `judge_claude.json` | What the last runs saved. The video reads every number from these three files. |
| `../L5-why-llms-make-things-up/grounded.json` | Episode 6's saved run: Claude's thirty answers to the same customers. `score.py` reads it. |

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing. Run them in this order, because the judges read what `score.py` saved.

```sh
docker compose run --rm examples python L8-evals/score.py
docker compose run --rm examples python L8-evals/judge_local.py
docker compose run --rm --no-deps examples python L8-evals/judge_claude.py
```

- `score.py` and `judge_local.py` need no sign-in. The small model starts by itself.
- `judge_claude.py` calls Claude through the Claude Agent SDK, signed in with a Claude subscription. No API key is involved. Sign in once:

  ```sh
  docker compose run --rm --no-deps examples claude setup-token
  ```

  Open the link it prints and approve. The browser shows a code: paste it back into the terminal. The terminal then prints the token. Put the token, not the browser's code, in `.env` as `CLAUDE_CODE_OAUTH_TOKEN=...`. It lasts a year. Treat it as a password.

## A subscription is for your own use

Signing in with a Claude subscription is meant for your own work on your own computer. Anthropic's terms say that a product you build for other people must use an API key instead, and must not pass your subscription sign-in on to them. The same code works with an API key: set `ANTHROPIC_API_KEY` and leave the token out.

## Time and cost of one run

| Program | Time | Cost |
|---|---|---|
| `score.py` | About five and a half minutes for its 60 calls to the small model: 332 and 329 seconds in two runs. | Nothing |
| `judge_local.py` | About four minutes for its 30 calls: 230 seconds. | Nothing |
| `judge_claude.py` | 160 seconds: one call to Claude Opus 5.5 at maximum effort, for all thirty answers. 4,661 tokens in and 19,695 out, of which 17,081 were reasoning. | Part of the subscription. The SDK's estimate at pay-as-you-go prices is $0.43. |

Measured on 8 December 2026 on a MacBook Pro (M1 Pro), in Docker. The small model is slow here because every call reads the whole returns policy again.

## What the last run showed

**The small model's two scores are not a result.**

| Who answered | Verdicts that match the labels |
|---|---|
| The small model, verdict written first | 9 of 30 |
| The small model, reply written first | 11 of 30 |
| One verdict for every customer (yes, or no, or not in the policy) | 10 of 30 |
| Blind guessing among the three verdicts | 6 to 14, in 92% of tries |
| Claude's thirty answers from episode 6 | 30 of 30 |

With the verdict first, the small model said yes 18 times, no 11 times and "not in the policy" once. With the reply first it said yes 16 times, "not in the policy" 13 times and no once. Both scores are inside the band that blind guessing lands in.

The band says each score can't be told from guessing. It does not say the two can't be told apart, so compare them ticket by ticket too. Only ten tickets went from wrong to right or back: 6, 8, 24, 25, 29 and 30 were right only after the change, and 5, 16, 18 and 19 only before it. If the change did nothing, each of those ten would go either way like a coin, and ten tosses split six to four or more unevenly 75% of the time (an exact sign test, p = 0.75).

**The judges were tested on answers whose verdicts we already know.** They judged the small model's second run, where the labels say 11 verdicts are right. A judge does not get the labels.

| Judge | Verdicts it called right | Agrees with the labels on |
|---|---|---|
| Claude | 11 | 30 of 30 |
| The small model | 20 | 11 of 30 |

The small model judged answers it had written itself. Anthropic's guide to evaluations advises against that: "Generally best practice to evaluate with a different model from the one used to generate the evaluated output."

**The judge read what the scorer cannot.** Of the 11 answers whose verdict is right, Claude's judge found 3 replies that fit their verdict and promise or refuse nothing more than the policy does. Customer 2 asks whether she has to post a broken lamp back. The small model's verdict is "no", as the label expects, and its reply begins "Yes, you must post the item back to us before we can help you."

**Its calls on the replies were checked by hand.** The labels say nothing about the replies, so the test above covers the judge's verdicts only. Each of the eleven replies was then read against the returns policy, and every one of Claude's calls on them was agreed with: it passes 3, 6 and 13, and fails 2, 8, 10, 14, 24, 25, 29 and 30. A judge is trusted on what it was tested on, so test it on the field it is used for.

## Seven things that are not obvious

- **The same answers come out every time.** The small model picks its likeliest token at every step (`temperature` 0), and two runs of `score.py` gave the same thirty answers twice. So the difference between 9 and 11 is not a difference between two runs of one prompt. What makes it meaningless is that only ten tickets changed, six for the better and four for the worse, a split that chance gives three times in four.
- **The small model is not faster here.** Its thirty answers took about as long as Claude's thirty in episode 6 (about 166 seconds against 179). What it saves is the plan's limits or the bill.
- **Run the judges again after `score.py`,** if its answers changed. Another computer or another build of llama.cpp may give other answers, and the judges judge the answers in `score.json`.
- **`score.py` reads episode 6's saved run.** If `../L5-why-llms-make-things-up/grounded.json` still holds `null`, the line about Claude's answers is left out and `score.json` holds `null` in its place.
- **The labels were written for this course,** from `../shop/returns_policy.md`, before any model answered. Each names its sentence of the policy. Changing a question or a label changes every number here and in the video.
- **The band for blind guessing is arithmetic,** not a measurement: thirty questions, three verdicts, each picked with the same chance. `guessing()` in `score.py` works it out.
- **Each text the small model writes has a limit** (200 characters for a reply, 160 for a judge's reason). Without one it sometimes does not stop writing, and the form is cut off.
