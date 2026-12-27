# Episode 12 · Hybrid search and reranking: when RAG misses the obvious

The code behind episode 12: the shop's 200 emails searched four ways, twenty searches, and a count of what each stage adds and what it costs in time.

| File | What it is |
|---|---|
| `search.py` | The whole example. `by_meaning` is episode 9's search. `rare` and `by_word` are a keyword search (BM25) in plain Python. `fuse` makes one list out of two, by the places each email got (reciprocal rank fusion). `rerank` has a reranking model read the search with each email of that list. |
| `search.json` | What the last run saved: for every search and every way of searching, the place of the first email that answers, the first ten emails with their scores, the counts, and the seconds. The video reads everything from this file. |
| `../shop/searches.json` | The twenty searches. Each has the words that an email holds when it answers. |
| `../shop/emails.json` | The 200 emails: the made-up year from episode 2. |

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing, and there is no sign-in: no chat model is called, and Claude is not used.

```sh
docker compose --profile reranker run --rm examples python R5-hybrid-search/search.py
```

The embedding model and the reranking model start by themselves, each in a container of its own (`embedder` and `reranker`). `--profile reranker` is what starts the second one: it is the largest helper so far, so the other episodes' examples leave it alone. Without the flag the program stops at once and prints this command. The first start downloads the reranking model's file, 438 MB. To stop them afterwards, with the other helpers: `docker compose stop local-model embedder reranker practice-site`.

## Time and cost of one run

About 3 minutes 40 seconds (219 s, 221 s and 222 s on 11 December, 223 s on 17 December), and it costs nothing. Nearly all of it is the reranking model: it read 364 emails, at 0.55 seconds each (0.56 in two of the runs). Turning the 200 emails into numbers takes 16 seconds.

Measured on 11 and 17 December 2026 on a MacBook Pro (M1 Pro), in Docker, with the `reranker` container limited to 4 cores and 1 GB. It used 404 MB.

Six runs on 11 December agreed on every place, score and count. Only the timings change. The run of 17 December added the rule for ties below, and gave the same lists by meaning, by word and after the reranking model.

## How a search is scored

A search is a hit when an email that answers it is among the first three. An email answers when it holds the words listed with the search in `searches.json`. No model judges anything.

- **Ten searches are an order number**, such as "order #1042". Each number is in exactly one email. The ten are every fourteenth of the 134 emails that hold one.
- **Ten are a message in other words** than the customer used. "returned it weeks ago and still no money" is answered by the emails that say "have not seen the refund". Between four and thirteen emails answer each of them.

The twenty were written before the first run, and were not changed after it.

## What the last run showed

| How the emails were searched | Order numbers | Other words | Hits, of 20 | First place | Time for one search |
|---|---|---|---|---|---|
| By meaning (episode 9's search) | 2 of 10 | 9 of 10 | 11 | 9 | 0.020 s |
| By word (BM25) | 10 of 10 | 0 of 10 | 10 | 10 | 0.001 s |
| Both: the first ten of each list, fused | 6 of 10 | 7 of 10 | 13 | 6 | under a thousandth of a second more |
| Both, then the reranking model | 8 of 10 | 8 of 10 | 16 | 12 | 10.0 s more (10.0 to 10.2 over the runs) |

**Each search is blind where the other one sees.** By meaning, the email with order #1042 comes 25th, and one order number's email comes 97th. By word, every order number's email is first, and no message in other words finds an answer in the first three.

**Fusing gives a short list that holds the answer, not a list with the answer on top.** After fusing the first ten of each, an email that answers is somewhere in the list for 20 of the 20 searches. It is in the first three for 13. An email that is in both lists gets two shares and passes one that is first in a single list: for "order #1042", the email that is 7th by meaning and 2nd by word (0.0311), and one that is 3rd and 7th (0.0308), are ahead of the one email that holds the number (0.0164). The first email by meaning also has 0.0164, and it is newer, so the number's email is 4th.

**A tie needs a rule, and here the rule moves the count.** The two lists of a search share few emails, so many emails hold a single share: an email that is first in one list only gets 1/61, and so does the first of the other. `fuse` gives a tie to the newer email, so that neither list wins every tie. With every tie going to the older email instead, the merged list scores 15 of 20 (7 order numbers and 8 messages), and the reranking model then adds one hit, not three. Before 17 December the code had no rule: Python's sort kept the order in which the lists were added, so every tie went to the search by meaning, and the merged list scored 13 with 5 order numbers and 8 messages.

**The reranking model puts most of them right, at ten seconds a search.** "order #1042" goes from 4th to 1st, with a score of 1.17 where the next email has -4.56. It also gets some wrong. For "order #2016" the fused list had the right email first, and the reranking model put it 15th of 16.

**How many of each list are fused matters more than the reranking model did:**

| Fused | Hits, of 20 | Searches with an answer anywhere in the list |
|---|---|---|
| The first 5 of each list | 18 | 19 |
| The first 10 of each list | 13 | 20 |
| The first 20 of each list | 9 | 20 |
| The whole lists | 9 | 20 |

With the first five of each, one search loses its email altogether: its answer was 8th by meaning. With twenty of each, or the whole lists, the score is below either search alone. Five was chosen after seeing these twenty searches, so it has not been tested on new ones. Episode 13's thirty questions find 23 of 25 with three, five or ten of each list alike.

## Five things that are not obvious

- **One search and one email go to the reranking model in each request.** With several emails in one request, llama.cpp's server gave scores that changed a little from run to run (by up to 0.14), and the order with them. One pair a request gives the same score every time, and takes the same time in all.
- **The reranking model is weak on an exact number.** A larger build of the same model (Q8_0) was asked "order #2016" as well, and it also scored the email that holds #2016 (-6.8) below Dana's, which holds #1042 (-4.6). So it is the model, not the smaller file.
- **An email with none of the search's words is not in the keyword list at all.** Without that, 200 emails with a score of zero would each still earn a share when the lists are fused.
- **The keyword search splits text into lower-case words and numbers.** "#1042" is the word "1042", and "ordered" is not "order".
- **These numbers are from twenty searches and 200 made-up emails.** The searches are of two pure kinds, which no real inbox is. They show how to measure. They are not a rule for other data.

The program ends with two checks on its own input and output: every search has an email that answers it, so a miss is the search's fault, and the keyword search puts every order number's email first.
