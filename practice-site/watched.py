"""Three pages that change from one morning to the next, for episode 29's monitor.

/watch/prices/    Brass Tacks's lamps and frames, the competitor shop of episode 8
/watch/stock/     Brightside Lighting's stock, Oak & Wick's supplier from episode 5
/watch/tenders/   the open tenders of Eskwater District Council, a made-up council

The site keeps a clock for them, a day from 1 to 7, so that a demonstration can run a week of mornings
in a minute. Only the clock moves them: a POST to /watch/clock with day=N sets it. A monitor never asks.
    day 1  the first look
    day 2  nothing changes
    day 3  Brass Tacks cuts a price, and Brightside runs out of reading lights
    day 4  Brass Tacks redesigns its page, and nothing on it changes
    day 5  the council asks for bids on lighting, and the reading lights are back
    day 6  the council's page fails
    day 7  Brass Tacks adds a smaller desk lamp, so its list shows the lower of two prices, "from £19.00";
           the council's page still fails
Episode 29 runs days 1 to 6, and episode 44 the whole week, days 1 to 7.
"""
import json
from html import escape
from pathlib import Path

clock = {"day": 1}
BRASS = [product for shop in json.loads((Path(__file__).parent / "shops.json").read_text()) if shop["id"] == "brasstacks" for product in shop["products"]]


def prices(day):
    """Brass Tacks's products: the Foundry desk lamp is cut from £29.50 to £26.00 on day 3."""
    return [(product["name"], 26.0 if product["name"] == "Foundry desk lamp" and day >= 3 else product["price"]) for product in BRASS]


def stock(day):
    reading = 12 if day < 3 else 0 if day < 5 else 30
    return [("desk lamp (brass)", 40), ("reading light", reading), ("linen lamp shade", 18)]


def tenders(day):
    open_now = [("Grounds maintenance, three parks", "29 January"), ("Office cleaning, town hall", "5 February")]
    return open_now + ([("Lighting for the town library", "26 February")] if day >= 5 else [])


def watch_page(rest):
    """The status, title and body of one address under /watch/."""
    day, name = clock["day"], rest.strip("/")
    if name == "prices" and day < 4:
        cards = "".join(f"<div class='card'><h3>{escape(item)}</h3><p>£{price:.2f}</p></div>" for item, price in prices(day))
        return 200, "Brass Tacks", f"<main><h2>Brass Tacks</h2><p>Lamps and frames, made in our workshop.</p>{cards}</main>"
    if name == "prices":  # the redesign of day 4: a banner, a table, the same products at the same prices
        shown = lambda item, price: "from £19.00" if day >= 7 and item == "Foundry desk lamp" else f"£{price:.2f}"  # day 7: a second, smaller size
        rows = "".join(f"<tr><td>{escape(item)}</td><td>{shown(item, price)}</td></tr>" for item, price in prices(day))
        news = "<p>New this week: the Foundry desk lamp in a smaller size.</p>" if day >= 7 else ""
        return 200, "Brass Tacks", f"<div class='banner'>Our new look! Same lamps, same prices.</div><main><h2>Brass Tacks · the workshop shop</h2><table><tr><th>Product</th><th>Price</th></tr>{rows}</table>{news}</main>"
    if name == "stock":
        rows = "".join(f"<tr><td>{escape(item)}</td><td>{f'{count} in stock' if count else 'Out of stock'}</td></tr>" for item, count in stock(day))
        return 200, "Brightside Lighting", f"<main><h2>Brightside Lighting: stock for trade customers</h2><table><tr><th>Item</th><th>Stock</th></tr>{rows}</table></main>"
    if name == "tenders" and day >= 6:
        return 500, "Server error", "<main><h2>Something went wrong</h2></main>"
    if name == "tenders":
        items = "".join(f"<li>{escape(title)}: bids close on {closes}</li>" for title, closes in tenders(day))
        return 200, "Eskwater District Council", f"<main><h2>Eskwater District Council: open tenders</h2><ul>{items}</ul></main>"
    return 404, "Not found", "<main><h2>Not found</h2></main>"


if __name__ == "__main__":
    for day in range(1, 8):
        clock["day"] = day
        print(day, [watch_page(name)[0] for name in ("prices", "stock", "tenders")])
    clock["day"] = 3
    before = watch_page("prices")[2]
    clock["day"] = 4
    assert watch_page("prices")[2] != before and prices(3) == prices(4)  # day 4 is a new layout with the same data
    clock["day"] = 7
    assert "from £19.00" in watch_page("prices")[2] and prices(7) == prices(6)  # day 7: the full-size lamp's price has not moved
    clock["day"] = 1
    print("The watched pages check out.")
