"""Drive a browser from Python: find, act, wait, check.

It signs in to the practice supplier portal, downloads one invoice, and checks that the file
arrived. It does that once slowly, with the browser recorded, and once at full speed. Then the
same job is tried on two redesigns of the portal, once finding things by what they are called
and once by where they sit.

No model is involved. Run (the practice site starts by itself):
    docker compose run --rm browser python W1-browser-automation/download.py
It saves download.json for the video, the invoice in downloads/, and the recording of the
browser in public/W1-browser-automation/portal.webm, where the video plays it from.
"""
import json
import os
import shutil
import struct
import time
from pathlib import Path

from playwright.sync_api import TimeoutError, sync_playwright

SITE = os.environ.get("PRACTICE_SITE_URL", "http://localhost:3002")
EMAIL, PASSWORD = "sam@oakandwick.example", "practice-only"  # the practice site's own sign-in, not a secret
here = Path(__file__).parent
downloads = here / "downloads"
recordings = Path(os.environ.get("RECORDINGS", "/app/public")) / here.name


def fetch_invoice(page, portal, number):
    """Find each thing by what it is and what it is called."""
    page.goto(portal)
    page.get_by_label("Email").fill(EMAIL)
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Sign in").click()
    with page.expect_download() as download:  # wait here until a file starts to arrive
        page.get_by_role("link", name=f"Download invoice {number}").click()
    file = downloads / download.value.suggested_filename
    download.value.save_as(file)
    return file


def fetch_by_path(page, portal, row):
    """The same job, finding each thing by where it sits in the page."""
    page.goto(portal)
    page.locator("form input:nth-of-type(1)").fill(EMAIL)
    page.locator("form input:nth-of-type(2)").fill(PASSWORD)
    page.locator("form button").click()
    with page.expect_download() as download:
        page.locator(f"tbody tr:nth-child({row}) td:nth-child(4) a").click()  # third row, fourth cell
    file = downloads / download.value.suggested_filename
    download.value.save_as(file)
    return file


with sync_playwright() as playwright:
    # 1. The portal the script was written for, with the browser recorded. It is slowed down, a
    #    second between moves, so that the recording can be followed. And every page is drawn at
    #    twice its size, so that the words on it can be read in a video.
    browser = playwright.chromium.launch(slow_mo=1000)
    size = {"width": 1280, "height": 800}
    context = browser.new_context(viewport=size, record_video_dir=recordings, record_video_size=size)
    context.add_init_script("addEventListener('DOMContentLoaded', () => document.documentElement.style.zoom = 2)")
    page = context.new_page()
    started = time.time()
    # What happens in the browser, and when: the video's captions.
    moves = []
    note = lambda what: moves.append({"what": what, "at": time.time() - started})
    page.on("load", lambda _: note("the invoices page opens" if moves else "the portal opens"))
    page.on("request", lambda request: request.method == "POST" and note("it signs in"))
    page.on("response", lambda response: "api/invoices" in response.url and note("the invoices arrive"))
    page.on("download", lambda _: note("the file arrives"))
    fetch_invoice(page, SITE + "/portal/", "BL-2291")
    table = page.locator("main").aria_snapshot()  # the invoices page, as a script reads it
    link = page.get_by_role("link", name="Download invoice BL-2291").bounding_box()  # where the link is, for a mark on the recording
    page.wait_for_timeout(1500)  # hold the last picture for a moment
    ended = time.time() - started
    context.close()  # the recording is written when the context closes
    video = recordings / "portal.webm"
    shutil.move(page.video.path(), video)
    browser.close()
    # A recording starts with the first picture the browser draws. That is later than the clock
    # above, and not by the same amount every time. Its end is sure: Playwright 1.65 holds the
    # last picture for one second after the context closes, and closing takes about a tenth. A
    # .webm file says how long it is, in thousandths of a second, after the bytes 44 89 88. So
    # each move is timed back from the end.
    head = video.read_bytes()[:1000]
    length = struct.unpack(">d", head[head.index(b"\x44\x89\x88") + 3 :][:8])[0] / 1000
    began = ended + 1.1 - length  # when the recording began, on the clock above
    for move in moves:
        move["at"] = round(max(0.0, move["at"] - began), 2)

    # 2. The same job at full speed: nothing slowed down, and nothing recorded.
    browser = playwright.chromium.launch()
    page = browser.new_page()
    started = time.time()
    file = fetch_invoice(page, SITE + "/portal/", "BL-2291")
    seconds = round(time.time() - started, 1)
    print(f"Downloaded {file.name} in {seconds} s:\n{file.read_text()}")

    # What a script has to go on: the sign-in page as a tree of things with roles and names.
    page.goto(SITE + "/portal/")
    tree = page.locator("main").aria_snapshot()
    page.close()
    print(tree)

    # 3. The portal as it was, and two redesigns of it, each tried both ways.
    portals = [
        ("/portal/", "nothing"),
        ("/portal-2/", "the layout: a banner on top, and one more column"),
        ("/portal-3/", "the words: the button is called Log in"),
    ]
    redesigns = []
    for portal, changed in portals:
        tried = {"portal": portal, "changed": changed}
        for way, find in [("by role and name", lambda p: fetch_invoice(p, SITE + portal, "BL-2291")), ("by path", lambda p: fetch_by_path(p, SITE + portal, 3))]:
            page = browser.new_page()
            page.set_default_timeout(4000)  # give up after four seconds, not the usual thirty
            try:
                find(page)
                tried[way] = "worked"
            except TimeoutError as error:
                tried[way] = str(error).split("\n")[0]
                tried["stuck on"] = page.locator("body").aria_snapshot()  # the page it gave up on, as a script reads it
            page.close()
            print(f"{portal} {way}: {tried[way]}")
        redesigns.append(tried)
    browser.close()

result = {"file": file.name, "lines": file.read_text().splitlines(), "seconds": seconds, "moves": moves, "link": link, "tree": tree, "table": table, "redesigns": redesigns}
(here / "download.json").write_text(json.dumps(result, indent=2) + "\n")

# The check: the file arrived, and it is the invoice that was asked for. And the two ways of
# finding things behave as the episode says: names survive a new layout, paths do not, and
# nothing survives a button that is called something else.
lines = result["lines"]
assert lines[0].startswith("invoice_number")  # it is an invoice file
assert all("BL-2291" in line for line in lines[1:])  # and it is the one that was asked for
as_written, new_layout, new_words = redesigns
assert as_written["by role and name"] == as_written["by path"] == "worked"
assert new_layout["by role and name"] == "worked" and new_layout["by path"] != "worked"
assert new_words["by role and name"] != "worked"
