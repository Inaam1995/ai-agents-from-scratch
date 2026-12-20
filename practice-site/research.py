"""A small web of made-up sources about one candle maker, for episode 43's research agent.

The question is whether Oak & Wick should stock Larkspur Candle Co. Six pages answer it, each of a
kind that a real search turns up, and a search page finds them:
    /research/larkspur/                  the maker's own site: its claims, and its trade terms
    /research/gift-trade/larkspur-test   a trade magazine's own test: a shorter burn, and one cracked jar
    /research/forum/larkspur             a retailers' forum: three anecdotes, one of them about returns
    /research/press/larkspur-award       the maker's press release: it says it won an award
    /research/cosy-corners/larkspur      a blog that copies the press release, so it looks like a second source
    /research/home-gift-awards/2026      the awards' own list: Larkspur was "highly commended", not the winner
    /research/search?q=...               the search page
Every name, number and quotation here is invented for the course.
"""
from html import escape
from urllib.parse import parse_qs

# Each source: its address, its kind (for the checks, never shown on the page), its publisher, its
# date, its title, and its text, one paragraph a line.
SOURCES = [
    {"path": "larkspur/", "kind": "the maker", "site": "Larkspur Candle Co.", "date": "", "title": "Larkspur Candle Co.: hand-poured in Bristol", "text": [
        "Every Larkspur candle is hand-poured in our Bristol workshop from 100% soy wax.",
        "Our 220 g candle burns for up to 50 hours.",
        "Trade terms: a trade price of £9.50 a candle for a retail price of £19, with a minimum first order of 24 candles.",
        "We dispatch trade orders within five working days.",
        "Larkspur was named Best New Candle Brand 2026 at the Home & Gift Awards.",
    ]},
    {"path": "gift-trade/larkspur-test", "kind": "an independent test", "site": "Gift Trade Monthly", "date": "4 November 2026", "title": "Tested: Larkspur's soy candles", "text": [
        "We burned twelve of Larkspur's 220 g candles in our test room, four hours at a time.",
        "The candles burned for 38 hours on average, well short of the 50 hours on the label.",
        "The scent was strong across a large room, and our panel liked the fig and the cedar best.",
        "One of the twelve glass jars cracked near the end of its burn.",
        "Verdict: good candles at a fair trade price, but the burn time on the label is too generous.",
    ]},
    {"path": "forum/larkspur", "kind": "a forum", "site": "Indie Retailers Forum", "date": "October 2026", "title": "Anyone stocking Larkspur candles?", "text": [
        "ShopOnTheCorner: We took 48 last Christmas and they sold out in two weeks.",
        "WickAndWhistle: Returns were bad for us, maybe one in ten came back with cracked jars.",
        "ShopOnTheCorner: Never had a cracked one. Maybe a bad batch?",
        "Fernleaf_Homewares: Their rep stopped answering for a month in the summer, then sorted it all out.",
    ]},
    {"path": "press/larkspur-award", "kind": "a press release", "site": "Larkspur Candle Co. press office", "date": "2 October 2026", "title": "Larkspur named Best New Candle Brand 2026", "text": [
        "Bristol, 2 October 2026. Larkspur Candle Co. has been named Best New Candle Brand 2026 at the Home & Gift Awards.",
        "The hand-poured soy candles are now stocked in more than 140 independent shops across the UK.",
        "Founder Isla Marsh said: “We pour every candle by hand, and it shows.”",
    ]},
    {"path": "cosy-corners/larkspur", "kind": "a copy of the press release", "site": "Cosy Corners, a home blog", "date": "9 October 2026", "title": "Award-winning candles we love", "text": [
        "Some news we love: Larkspur Candle Co. has been named Best New Candle Brand 2026 at the Home & Gift Awards.",
        "The hand-poured soy candles are now stocked in more than 140 independent shops across the UK.",
        "We have one burning as we write this, and the cedar smells wonderful.",
    ]},
    {"path": "home-gift-awards/2026", "kind": "the awards", "site": "The Home & Gift Awards", "date": "30 September 2026", "title": "Home & Gift Awards 2026: the winners", "text": [
        "Best New Candle Brand 2026, winner: Hollowmere Candles.",
        "Highly commended: Larkspur Candle Co. and Sable & Thyme.",
        "Best Home Fragrance 2026, winner: Fennick & Daughters.",
    ]},
]
BY_PATH = {source["path"]: source for source in SOURCES}


def source_page(source):
    byline = escape(source["site"] + (f" · {source['date']}" if source["date"] else ""))
    paragraphs = "".join(f"<p>{escape(line)}</p>" for line in source["text"])
    return source["title"], f"<main><p class='hint'>{byline}</p><h2>{escape(source['title'])}</h2>{paragraphs}</main>"


def search(query):
    """The sources that share most words with the query, best first. Plain word matching."""
    words = {word for word in query.lower().replace("&", " ").split() if len(word) > 2}
    def score(source):
        text = " ".join([source["title"], source["site"], *source["text"]]).lower()
        return sum(text.count(word) for word in words)
    return [source for source in sorted(SOURCES, key=score, reverse=True) if score(source) > 0]


def research_page(rest, query_string=""):
    """The status, title and body of one address under /research/."""
    if rest.strip("/") == "search":
        query = parse_qs(query_string).get("q", [""])[0]
        items = "".join(f"<li><a href='/research/{source['path']}'>{escape(source['title'])}</a><br><span class='hint'>{escape(source['site'])} · /research/{source['path']}</span><br>{escape(source['text'][0])}</li>" for source in search(query))
        return 200, "Search", f"<main><h2>Results for “{escape(query)}”</h2><ol>{items or '<li>Nothing found.</li>'}</ol></main>"
    source = BY_PATH.get(rest) or BY_PATH.get(rest.rstrip("/") + "/") or BY_PATH.get(rest.rstrip("/"))
    return (200, *source_page(source)) if source else (404, "Not found", "<main><h2>Not found</h2></main>")
