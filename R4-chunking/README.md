# Episode 11 · Chunking: the step that makes or breaks RAG

The code behind episode 11: one document cut into pieces four ways, ten questions, and a count of how often the search hands over the piece that answers.

| File | What it is |
|---|---|
| `chunk.py` | The whole example. `by_size` cuts every so many characters. `by_paragraph` cuts at blank lines and remembers the headings above each piece. `with_note` puts a note on each piece: the headings, or a note the small model wrote with the whole handbook in front of it, from Anthropic's own prompt (`SITUATE`). `measure` counts the hits. |
| `chunk.json` | What the last run saved: every piece of every way of cutting, the small model's notes, and for each question the three pieces the search put first. The video reads everything from this file. |
| `../shop/handbook.md` | The document: the shop's customer handbook, 2,886 characters, with headings, a table and a rule that runs across the table and two paragraphs. |
| `../shop/handbook_questions.json` | Ten questions about the handbook. Each has the exact words that answer it. |

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing, and there is no sign-in: Claude is not used.

```sh
docker compose run --rm examples python R4-chunking/chunk.py
```

The embedding model and the small chat model start by themselves. To stop them afterwards: `docker compose stop local-model embedder practice-site`.

## Time and cost of one run

About three and a half minutes, and it costs nothing: 199 seconds on 17 December 2026, on a MacBook Pro (M1 Pro), in Docker. Nearly all of it is the small model reading the whole handbook again for each of the 15 notes, about 900 tokens each time. Before the notes were written that way, a run took about 35 seconds, and three runs on 8 December saved the same file, byte for byte. The run of 17 December gave the same counts for the other three ways and the four sizes.

## How a way of cutting is scored

A question is a hit when the words that answer it are in the three pieces the search puts first. The search is episode 9's: every piece and every question becomes a list of numbers, and the nearest pieces win. No model judges anything, so the count is the same on every run.

One question needs two pieces: a desk lamp that was registered is covered for the two years in the table plus the one year in the paragraph under it.

## What the last run showed

| How the handbook was cut | Pieces | Hits with three pieces | Hits with the first piece alone | Characters handed over a question |
|---|---|---|---|---|
| A piece every 300 characters | 10 | 6 of 10 | 4 | 900 |
| A piece for each paragraph or table | 15 | 10 of 10 | 5 | 597 |
| The same, each with the headings above it as a note | 15 | 10 of 10 | 7 | 647 |
| The same, each with a note the small model wrote with the whole handbook in front of it | 15 | 8 of 10 | 5 | 579 |

**A cut every 300 characters slices answers in two.** Three of its four misses are questions whose answer is in no single piece: "Do not use the" ends one piece and "m in a bathroom, in a garden" starts the next. The fourth miss has its answer whole, in a piece from the middle of the table that the search did not put among the first three.

**The headings help the first piece, not the first three.** With the headings written onto each piece, the piece that answers comes first for seven questions where it was five. The piece about claiming moved from second place to first.

**The small model's notes made it worse.** It was given Anthropic's prompt for this, word for word: the whole handbook, one piece, and a request for "a short succinct context to situate this chunk within the overall document". Nine of its fifteen notes are their piece's own words, and the other six begin "This chunk is about". For the piece about claiming it wrote "This chunk is about the warranty and repair options for lamps.", and that piece dropped out of the first three. For the question about bulbs the table dropped out too: its note names the lamps, the shades and the frames, but not the bulbs. That is 8 of 10, where the same pieces with no note scored 10.

Until 17 December the model saw only the piece, never the handbook. Its notes were then mostly the start of their piece, one was the single word "Lamps", and for the piece about claiming it made up "Order number: XXXX-XXXX". That scored 9 of 10. An accuracy audit pointed out that Anthropic's method gives the model the whole document, so the notes are now written that way. The handbook fits easily in the small model's window of 8,192 tokens.

**The same cut at four sizes:**

| A piece every | Pieces | Hits with three pieces | Characters handed over a question |
|---|---|---|---|
| 150 characters | 20 | 4 of 10 | 450 |
| 300 characters | 10 | 6 of 10 | 900 |
| 600 characters | 5 | 8 of 10 | 1,709 |
| 1,200 characters | 3 | 9 of 10 | 2,886 |

At 1,200 characters there are three pieces and the search hands over three, which is the whole handbook. It still misses question 2, because the cut at character 1,200 goes through the row for desk lamps, as a cut every 300 characters does. An answer cut in two counts as missing even when both halves are handed over.

## Six things that are not obvious

- **The cut by size has no overlap, on purpose.** Splitters can let neighbouring pieces share some text, so that a short answer cut at one edge is whole in the next piece. Microsoft's guide to chunking recommends starting with an overlap of 25%. `by_size` leaves it out to show the problem plainly, and an overlap was not measured here.
- **Keeping a paragraph or a table whole has a limit.** The embedding model reads at most 512 tokens, so a long table or paragraph would have to be cut too. The longest piece here, the table, is 399 characters.
- **The handbook is Markdown, not a PDF.** Reading a PDF needs a package, and this episode is about where to cut.
- **A heading is not a piece.** `by_paragraph` keeps it as the place its pieces came from, in `from`.
- **"Characters handed over" counts the pieces' own text,** not the notes on them.
- **These numbers are from ten questions and one short document.** They show how to measure. They are not a rule for other documents.

The program ends with two checks on its own input and output: every answer is in the handbook, so a miss is the cutting's fault, and the pieces of a cut by size, joined again, are the handbook.
