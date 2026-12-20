# Episode 5 · Browser automation in 5 minutes

The code behind episode 5: one Python program that drives a real browser. No model is involved.

| File | What it is |
|---|---|
| `download.py` | Signs in to the practice supplier portal, downloads the invoice it is told to fetch (BL-2291), and checks that the file arrived. It does that once slowly, with the browser recorded, and once at full speed. Then it tries the same job on two redesigns of the portal, finding things two ways. |
| `download.json` | What the last run saved. The video reads every result from it. |
| `downloads/BL-2291.csv` | The invoice the run downloaded. |
| `../practice-site/server.py` | The practice site: a made-up supplier's portal, in three versions. Every web episode works on it. |

The run also records the browser. The recording goes to `public/W1-browser-automation/portal.webm` at the top of this repository, where the video plays it from. It is not in Git: run the program to make it.

## Run it

With Docker, from the top folder of the repository. Nothing else needs installing.

```sh
docker compose run --rm browser python W1-browser-automation/download.py
```

The practice site starts by itself. To look at it in your own browser, start it and open http://localhost:3002/portal/:

```sh
docker compose up -d practice-site
```

Sign in as `sam@oakandwick.example` with the password `practice-only`. Both are printed on the page. They are not secrets.

Without Docker you need Python 3.10 or newer, `pip install playwright==1.65.3` and `playwright install chromium`. Start the site with `python ../practice-site/server.py`, and run the program with `PRACTICE_SITE_URL=http://localhost:8000 RECORDINGS=recordings python download.py`.

## Time and cost of one run

About 25 seconds, and it costs nothing. The recorded part takes 7 seconds, because there the browser pauses for a second after each move. Two of the later tries wait four seconds each before they give up.

Measured on 8 December 2026 on a MacBook Pro (M1 Pro), in Docker, with the browser's container limited to 2 cores and 2 GB. It used about 0.3 GB. The first build of that container downloads Chromium and its libraries: its image is 2.65 GB, of which 1.5 GB comes on top of the other examples' image.

## What the last run showed

It downloaded `BL-2291.csv`, three lines, and the program's last lines check that it is the invoice that was asked for. At full speed, opening the portal, signing in and saving the file took 1.4 seconds. Earlier runs the same day took 1.5.

The same job, on the portal as it was and on two redesigns of it:

| The portal | Finding things by role and name | Finding things by path |
|---|---|---|
| As the script was written for | worked | worked |
| A new layout: a banner on top, and one more column in the table | worked | failed: "Locator.click: Timeout 4000ms exceeded." |
| New words: the button to sign in is called "Log in" | failed: "Locator.click: Timeout 4000ms exceeded." | worked |

So each way breaks on a different kind of change. The program checks the first two rows and the left half of the third on every run.

## What is in `download.json`

| Name | What it holds |
|---|---|
| `file`, `lines` | The file that was saved, and its lines |
| `seconds` | How long the job took at full speed |
| `moves` | What happened in the recorded browser, and how many seconds into the recording |
| `link` | Where the download link sits in the recording, so that the video can circle it |
| `tree`, `table` | The sign-in page and the invoices page as Playwright reads them: a line for each thing, with its role and its name |
| `redesigns` | For each version of the portal: what changed, what each way of finding things came to, and the page a failed try gave up on |

## Things that are not obvious

- **It fetches the invoice it is told to, not the newest.** `fetch_invoice` takes an invoice number, and the program passes BL-2291, which is March's. The newest in the portal is BL-2409, of 2 June 2026. To fetch the newest each month, read the table first (the run saves it in `download.json` as `table`) and take the row with the latest date. That is one more step, and this program does not take it.
- **There is no window because Playwright starts browsers headless.** Neither `chromium.launch` call sets `headless`, and Playwright's default is true. Pass `headless=False` to watch the browser on a computer with a screen. Inside the container there is no display, so a browser that asks for a window cannot open one there.
- **`fill` puts the text in at once.** It focuses the box and fires one input event. A page that reacts to each key needs `press_sequentially`, which types key by key, as a person does.
- **Four seconds is this program's own limit.** `page.set_default_timeout(4000)` shortens Playwright's default of 30 seconds, so that the tries that fail end sooner.
- **It only touches a site that is ours.** The practice site is in this repository and runs on your own computer. Point a script like this at someone else's site only if its terms allow it.
- **Nothing in the script sleeps before the invoices appear.** The practice site fills in its table 1.2 seconds after the page opens. Playwright waits until the link is there and can be clicked. The one fixed wait in the program holds the last picture of the recording for a moment.
- **`slow_mo=1000` is for the camera.** Only the recorded browser has it. The second browser has none, and that is the one the program times.
- **The recorded pages are drawn at twice their size.** One line of the program sets `zoom` on every page of the recorded browser, so that the words can be read in a video. `device_scale_factor` does not do this: it sharpens a screenshot, but Playwright still records at the page's own size and leaves the rest of the picture grey.
- **A recording has its own clock.** It starts with the first picture the browser draws, which was 0 to 1 second after the program's own clock in different runs. Its end is steady: Playwright 1.65 holds the last picture for one second after the context is closed. So the program reads the recording's length from the file and times each move back from the end. Over eight runs that was right to within a tenth of a second. Check it again after changing the version of Playwright: the captions in the video would be early or late.
