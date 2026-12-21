# Episode 8 · Any web page to clean data, with an LLM

The code behind episode 8: a polite fetcher, a page turned into plain text, and one form that a model fills in for five differently built shop pages.

| File | What it is |
|---|---|
| `fetch.py` | The polite fetcher, about twenty lines. It asks the site's robots.txt first, says who is asking, waits a second between two requests to one site, and keeps a copy of every page. |
| `page.py` | What the two programs share: a page as plain text (`text_of`), the instructions and the form, the three checks code can run on a row (`problems`), and the comparison with what the shops really sell (`mistakes`, `right`). |
| `read_local.py` | Fetches the five shops' pages, twice, and one address that robots.txt rules out. Then the small open model fills in the form for each page, and every row is checked. |
| `read_claude.py` | Claude fills in the same form for the same five texts, in one call. Nothing is fetched here. |
| `read_local.json`, `read_claude.json` | What the last runs saved. The video reads every result from them. |
| `prices_local.csv`, `prices_claude.csv` | The two tables, as a spreadsheet opens them. |
| `cache/` | The copies of the fetched pages. Not in Git. `read_local.py` empties it when it starts. |
| `../practice-site/shops.py`, `shops.json` | Five made-up shops on the practice site, each with four products and its own layout, and what each really sells. |

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing.

```sh
docker compose run --rm examples python W2-web-page-to-data/read_local.py
docker compose run --rm --no-deps examples python W2-web-page-to-data/read_claude.py
docker compose run --rm --no-deps examples python W2-web-page-to-data/page.py
```

The first needs the practice site and the small local model, which both start by themselves. The second reads the texts that the first one saved, so run the first one before it. It calls Claude through your Claude subscription: sign in once, as the repository's first page says. No API key is used. The third tests the cleaning and the checks by themselves.

To look at the five shops in your own browser, open http://localhost:3002/shops/ while the practice site runs.

## Time and cost of one run

- `read_local.py`: about a minute, and it costs nothing. Measured twice: 58 and 50 seconds, of which five are the fetcher waiting. Both runs saved the same file, byte for byte.
- `read_claude.py`: one call to `claude-opus-5-5` at maximum effort. It took 12.4 seconds, with 1,783 tokens in and 1,572 out, of which 827 were the model's reasoning. The SDK's estimate at pay-as-you-go prices was $0.05. On a subscription the call counts against the plan's limits and costs nothing extra.

Measured on 8 December 2026 on a MacBook Pro (M1 Pro), in Docker, with the local model's container limited to 4 cores and 2 GB.

## What the last runs showed

**The fetcher.** It names itself `OakAndWickPriceCheck/1.0 (sam@oakandwick.example)`. The practice site's robots.txt rules out two addresses, `/shops/kiln/basket` and `/shops/hearth/account`.

| Round | The five shop pages | `/shops/kiln/basket` |
|---|---|---|
| First | Fetched, 1.0 second apart | Left alone: robots.txt says no |
| Second | Taken from our copy, with no request to the site | Left alone again |

Both rounds are in one run. A new run of `read_local.py` empties `cache/` first, and asks for the robots file again, so it fetches every page anew.

**Page to text.** Kiln Street Studio's page is 1,859 characters as it is sent, and 376 characters of text. That page hides nothing, so all 376 are on show.

**The form, filled in for five pages.**

| | Rows | Rows that code could fault | Mistakes against what the shops sell | Products read exactly right |
|---|---|---|---|---|
| The small model | 33 | 2 | 37 | 6 of 20 |
| Claude | 20 | 0 | 0 | 20 of 20 |

The small model listed page headings as products ("Kiln Street Studio Lamps and frames"), took an old price (55 where the page says "Now £44.00"), and listed three sold-out products as in stock: one marked "Out of stock", one "Sold out", and one with a "Notify me" button. On the page that is a list it wrote the price and the stock into each name ("£41 Fjord reading light (0 left)"), so none of those four rows is a product the shop sells. The one page it mostly got right is the table: 3 of 4.

**Names are compared exactly.** Seven of the ten missing products are in the table under a longer name: the four on the list page, and "The Ember table lamp", "The Walnut photo frame" and "The Double walnut frame". Each counts twice, as missing and as a row that is no product, so they make 14 of the 37 mistakes. Three of those seven rows have the right price and stock too, so with names matched loosely 9 of the 20 products would be right. Exact names are the stricter test, and the one the video uses: a name with a price in it is no use in a price table.

## Six things that are not obvious

- **Text a page hides from people stays in.** `text_of` drops tags and what is inside `head`, `script` and `style`, and reads no CSS. Text set white on white, one pixel high, off the screen, with `display: none` or with the `hidden` attribute all comes through, and the model reads it. A picture's `alt` text and HTML comments are left out. Episode 33 is about what hidden text can do.
- **The two readers did not get quite the same job.** Both got the same five texts and the same three blanks. The small model read one page a call, with its list capped at 8 rows and each name at 60 characters, because it does not always stop writing; Brass Tacks and Kiln hit the 8. Claude read all five pages in one call, with no cap.

- **It only fetches from a site that is ours.** The five shops are in this repository and run on your own computer. Before you point `fetch.py` at a real site, read that site's terms and its robots.txt, and use its API if it has one.
- **robots.txt is not a permission.** RFC 9309 says: "These rules are not a form of access authorization." The fetcher obeys the file. Whether you may use what you fetch is a separate question.
- **The one-second pause is our own choice.** The standard has no crawl delay. Change `PAUSE` at the top of `fetch.py`.
- **The three checks catch almost nothing, and that is the lesson.** A heading and an old price are both on the page, so "the name is on the page" and "the price is on the page" pass. The 37 mistakes only show because `shops.json` says what the shops really sell. On a real site you have no such file, and have to read a sample of the rows yourself.

The fetcher has four known limits, each marked in the code with a `ponytail:` note or here: it reads a site's robots.txt once a run, a copy in `cache/` never goes stale, an error while fetching robots.txt stops the run, and it sets no time limit of its own, which episode 29 adds. A program that catches that error and goes on fetches nothing from the site, and asks for the file again next time. Until 17 December 2026 it refused every later page of the site instead, as if robots.txt had said no.
