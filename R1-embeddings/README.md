# Episode 9 · Embeddings: how a computer knows "money back" means "refund"

The code behind episode 9: a small model turns each of the shop's 200 emails into a list of 384 numbers, and a new question finds the emails that mean nearly the same.

| File | What it is |
|---|---|
| `embed.py` | The whole example. `embed` sends texts to the embedding model and gets the lists back, `alike` scores two lists, and `nearest` finds the emails most like a question. `flat` squeezes the 384 numbers onto two, for the map in the video. |
| `embed.json` | What the last run saved. The video reads every number, every email and every point of its map from this file. |
| `../shop/emails.json` | The 200 emails: the made-up year from episode 2. Each has a topic, which the embedding model is never shown. |

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing, and there is no sign-in: no chat model is called, and Claude is not used.

```sh
docker compose run --rm examples python R1-embeddings/embed.py
```

The embedding model starts by itself, in a container of its own called `embedder`. The first start downloads its file, 37 MB. To stop it afterwards, with the other helpers: `docker compose stop local-model embedder practice-site`.

## Time and cost of one run

About 20 seconds, and it costs nothing. Turning the 200 emails into numbers takes 16 of them: 16.4, 16.1 and 16.2 seconds in three runs.

Measured on 8 December 2026 on a MacBook Pro (M1 Pro), in Docker, with the `embedder` container limited to 2 cores and 512 MB. It used 77 MB.

## What the last run showed

**Two sentences with no word in common score highest.**

| Pair | Score |
|---|---|
| "I want my money back." and "Please refund me." | 0.872 |
| "I want my money back." and "Where is my parcel?" | 0.554 |
| "Please refund me." and "Where is my parcel?" | 0.598 |

**Emails on the same topic end up near each other.** For 194 of the 200 emails, the email most like it has the same topic. On the flat map in the video that is true for 120. The emails were written from templates, and emails on one topic share whole sentences, so a real inbox will not gather this neatly.

**A new question finds its topic.**

| Question | Its three nearest emails | Scores |
|---|---|---|
| "The frame turned up with cracked glass." | all "damaged on arrival" | 0.681, 0.668, 0.667 |
| "Can I still change where my order is sent?" | all "change or cancel" | 0.788, 0.775, 0.774 |
| "How do I get my money back?" | all "return or refund" | 0.765, 0.744, 0.738 |

None of the three emails nearest to "How do I get my money back?" has the word "money" in it.

**The catch: an exact string.** One email of the 200 holds "#1042". A search for "order #1042" puts it in 25th place. The first three are emails about other orders, with other numbers.

## Seven things that are not obvious

- **It reads at most 512 tokens.** That is the model's limit (`max_position_embeddings` in its `config.json`). Every text gives 384 numbers up to that length, and the `embedder` refuses a longer one with an error ("input (637 tokens) is too large to process"). Other tools may cut it short without saying so. A long document has to be cut into pieces first, and each piece gets its own list: episode 11 is about that.
- **The question gets no instruction in front of it.** The model's card says version 1.5 works without one "in all cases for convenience", and recommends one for short queries that look for long documents: "Represent this sentence for searching relevant passages: ". Tried once on 17 December 2026: with it, "order #1042" came 45th instead of 25th, and the three questions kept their topics. Its advice is to pick "the setting that achieves better performance on your task".
- **The model is bge-small-en-v1.5**, under the MIT licence, as the file `Q8_0` from `CompendiumLabs/bge-small-en-v1.5-gguf`. It runs on llama.cpp's server with the flag `--embedding`. Which model, and its limits, are in the `embedder` service in `compose.yaml`.
- **`alike` is a plain sum of products.** That is enough because the server makes every list one unit long, so the sum is the cosine similarity and cannot go above one. An embedder that does not do this needs the sum divided by both lists' lengths, or a longer list scores higher whatever it means.
- **The map is a picture of the numbers, not the numbers.** `flat` finds the two directions along which the 200 lists differ most, in plain Python. Most of what the 384 numbers hold is lost on the way, and the two counts above say how much.
- **The topics are tidier than a real inbox's.** The emails were written from templates, each with one topic. Cut into sentences, the 200 bodies hold 934, of which only 233 differ: "This is the second time I am writing." alone occurs 22 times. Emails on one topic share wording, which makes 194 of 200 easy. Real emails mix topics and their words.
- **Two runs differ a little.** The time changes, and some points of the map move in the fourth decimal. The scores, the counts, the nearest emails and the 25th place were the same in three runs.

The program ends with two checks on its own output: the two sentences that mean the same score higher than either does with the third, and the three nearest emails to each question share one topic.
