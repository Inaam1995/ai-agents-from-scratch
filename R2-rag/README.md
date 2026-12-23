# Episode 10 · RAG explained in one picture: answers from your own documents

The code behind episode 10: a program that answers a customer's question from the shop's own policies, and says which passage each sentence of the answer rests on. Retrieve, augment, generate, with no framework.

| File | What it is |
|---|---|
| `answer.py` | The whole example. It cuts the three policies into passages, turns each into numbers with the embedding model from episode 9, finds the three passages most like a question, and puts them, numbered, in front of the question for Claude. |
| `answer.json` | What the last run saved: for each question the three passages found, the place of every other passage, Claude's answer, the passages it names, and what the call used. The video reads everything from this file. |
| `../shop/returns_policy.md`, `delivery_policy.md`, `guarantee.md` | The shop's three policies: 18 passages in all. They are sample data, not legal advice. |

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing.

```sh
docker compose run --rm examples python R2-rag/answer.py
```

The embedding model starts by itself. The answers come from Claude, through the Claude Agent SDK, signed in with a Claude subscription. No API key is involved. Sign in once:

```sh
docker compose run --rm --no-deps examples claude setup-token
```

Open the link it prints and approve. The browser shows a code: paste it back into the terminal. The terminal then prints the token. Put the token, not the browser's code, in `.env` as `CLAUDE_CODE_OAUTH_TOKEN=...`. It lasts a year. Treat it as a password.

## A subscription is for your own use

Signing in with a Claude subscription is meant for your own work on your own computer. Anthropic's terms say that a product you build for other people must use an API key instead, and must not pass your subscription sign-in on to them. The same code works with an API key: set `ANTHROPIC_API_KEY` and leave the token out.

## Time and cost of one run

Under a minute. Cutting the policies and embedding the 18 passages takes about two seconds, and the three searches a tenth of a second. Then one call to Claude Opus 5.5 at maximum effort for each question:

| Question | Time | Tokens in | Tokens out | Of which reasoning |
|---|---|---|---|---|
| "Do you deliver to Canada?" | 4.5 s | 571 | 405 | 347 |
| "My desk lamp stopped working after 14 months. What can I do?" | 18.5 s | 656 | 1,873 | 1,788 |
| "Do you offer gift wrapping?" | 2.0 s | 584 | 123 | 113 |

The calls are part of the subscription. The SDK's estimate for the three at pay-as-you-go prices is $0.05. Measured on 8 December 2026 on a MacBook Pro (M1 Pro), in Docker.

## What the last run showed

| Question | The three passages found, with their scores | Claude's answer |
|---|---|---|
| "Do you deliver to Canada?" | "Where we deliver" 0.787, "Tracking" 0.691, "Changing an order" 0.661 | "I'm sorry, we can't deliver to Canada because we don't deliver abroad yet [1]. For now, we only deliver to addresses in the United Kingdom [1]." |
| "My desk lamp stopped working after 14 months. What can I do?" | "Two years on lamps" 0.696, "Damaged or faulty" 0.613, "After the guarantee" 0.597 | The lamp is still covered, it will be repaired or replaced free of charge, and refunded in full if neither can be done. Each of the three sentences names passage [1]. |
| "Do you offer gift wrapping?" | "Exchanges" 0.661, "Personalised items" 0.655, "Made to order" 0.604 | "Not enough evidence." |

**The catch.** Each sentence of the answer about the lamp matches the passage it names, and still it is half an answer. It does not say what the customer has to do. That is in the guarantee, under "How to claim": write with the order number and a photo or a short video. The search put that passage in 11th place of 18, with a score of 0.498, and only three passages reach the model. It also put "What is not covered" in 4th place, with 0.565: the guarantee leaves out bulbs, damage from an accident or water, and a repair someone else did. So the answer promises a free repair with no condition, which is wrong if the bulb has simply worn out.

**Before and after, with the same model.** In episode 6, Claude had only the returns policy and told Lena "I'm sorry, I don't know". Here the search hands it the delivery policy's line, and it answers and names the passage. The small model's "Yes, we deliver to Canada." from episode 6 shows what a model can do without the passage, not what this program fixed.

**The scores do not say which passage is useful.** The passage that answered the lamp scored 0.696. The best passage for gift wrapping, which was no use, scored 0.661. "How to claim", which was needed, scored 0.498. No cut-off separates them, so the program has none: the model reads the passages and says when they are not enough.

## Eight things that are not obvious

- **These three policies do not need a search.** Together they are 3,364 characters, which fit in any prompt, and then the right line is always on the desk. Anthropic's advice: "If your knowledge base is smaller than 200,000 tokens (about 500 pages of material), you can just include the entire knowledge base in the prompt". They are used here because every step can be watched. Episode 46 compares the two ways.
- **The numbers after the sentences are asked for, not checked.** The instructions say "Use only the numbered passages you are given", and the last check in the program only tests that each number names a passage on the desk. Whether that passage says what the sentence says is for you to read, and episode 13 measures how often it does not.
- **A passage is one paragraph of a policy.** `answer.py` cuts a policy at its blank lines and leaves out its title, its date and its last line. That is the simplest cut there is, and the next episode is about better ones.
- **The 18 lists of numbers are kept in a Python list.** There is no vector database, because 18 passages need none.
- **Three passages go to the model.** `TOP` at the top of `answer.py` sets that.
- **The model, not the code, decides when the passages are not enough.** The instructions tell it to reply only "Not enough evidence." The program checks at its end that every answer either names a passage it was given or says that.
- **Four lines were re-wrapped after the run,** so that the two functions fit a code box in the video. The saved answers were not made again. A check without Claude showed that the new lines give the saved order of all 18 passages and the saved prompt for all three questions.
- **The delivery policy answers two of the thirty questions that episodes 6 and 7 label "not in the policy".** That is not a contradiction: those episodes put only the returns policy in front of the model, and their labels say what that one policy says.

The search is the embedding model of episode 9, bge-small-en-v1.5, in the `embedder` container. A new run of `answer.py` gives the same passages and, within a thousandth, the same scores. Claude's words, tokens and seconds change from run to run.
