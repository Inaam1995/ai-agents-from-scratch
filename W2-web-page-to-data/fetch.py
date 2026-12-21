"""Fetch a web page politely.

Four habits, in a few lines: ask the site's robots.txt first, say who is asking, wait between
two requests, and keep a copy so that no page is fetched twice.
"""
import hashlib
import time
import urllib.request
import urllib.robotparser
from pathlib import Path
from urllib.parse import urlsplit

AGENT = "OakAndWickPriceCheck/1.0 (sam@oakandwick.example)"  # who is asking, and how to reach them
PAUSE = 1.0  # seconds between two requests to one site. No standard sets this: it is our choice.
cache = Path(__file__).parent / "cache"
rules, last = {}, {}  # each site's robots.txt, and when that site was last asked for anything


def ask(url):
    """One request, never sooner than PAUSE after the last one to the same site."""
    site = urlsplit(url).netloc
    time.sleep(max(0, last.get(site, 0) + PAUSE - time.time()))
    page = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT})).read().decode()
    last[site] = time.time()
    return page


def get(url):
    """The page at this address, or None if the site's robots.txt asks us to leave it alone."""
    home = "{0.scheme}://{0.netloc}".format(urlsplit(url))
    if home not in rules:  # ponytail: read once a run. A job that runs for days reads it again daily.
        robots = urllib.robotparser.RobotFileParser()
        robots.parse(ask(home + "/robots.txt").splitlines())  # if this fails, nothing is fetched, and it asks again next time
        rules[home] = robots
    if not rules[home].can_fetch(AGENT, url):
        return None
    saved = cache / hashlib.sha256(url.encode()).hexdigest()
    if not saved.exists():  # ponytail: a copy never goes stale. Delete cache/ to fetch afresh.
        cache.mkdir(exist_ok=True)
        saved.write_text(ask(url))
    return saved.read_text()
