"""Five made-up competitors of Oak & Wick: the same facts on five differently built pages.

Each shop sells four things, and each page says the name, the price and whether it can be
bought, in its own way: a table, cards, a list, plain sentences, a grid with noise around it.
shops.json holds what each shop really sells, so an example can check what it read.
    /shops/              the five shops
    /shops/lumen/        one shop's page (also brasstacks, nordlys, hearth, kiln)
    /robots.txt          what a polite visitor is asked to leave alone
"""
import json
from html import escape
from pathlib import Path

SHOPS = {shop["id"]: shop for shop in json.loads((Path(__file__).parent / "shops.json").read_text())}
ROBOTS = "User-agent: *\nDisallow: /shops/kiln/basket\nDisallow: /shops/hearth/account\n"


def pounds(price, always_pence=True):
    return f"£{price:.2f}" if always_pence or price % 1 else f"£{price:.0f}"


def table(shop):
    rows = "".join(f"<tr><td>{escape(p['name'])}</td><td>{pounds(p['price'])}</td><td>{'In stock' if p['in_stock'] else 'Out of stock'}</td></tr>" for p in shop["products"])
    return f"<h2>This week's range</h2><table><thead><tr><th>Product</th><th>Price</th><th>Availability</th></tr></thead><tbody>{rows}</tbody></table>"


def cards(shop):
    return "<h2>Our bestsellers</h2>" + "".join(f"<article><h3>{escape(p['name'])}</h3><p>{p['price']:.2f} GBP</p><p>{'Ships today' if p['in_stock'] else 'Sold out'}</p></article>" for p in shop["products"])


def stock_list(shop):
    items = "".join(f"<li><strong>{pounds(p['price'], False)}</strong> {escape(p['name'])} <em>({p['left']} left)</em></li>" for p in shop["products"])
    return f"<h2>Light for long evenings</h2><ul>{items}</ul>"


def prose(shop):
    return "<h2>News from the workshop</h2>" + "".join(f"<p>{escape(p['says'])}</p>" for p in shop["products"]) + "<p><a href='/shops/hearth/account'>Your account</a></p>"


def grid(shop):
    def tile(p):
        price = f"<s>Was {pounds(p['was'])}</s> Now {pounds(p['price'])}" if "was" in p else pounds(p["price"])
        return f"<section><h3>{escape(p['name'])}</h3><p>{price}</p><button{'' if p['in_stock'] else ' disabled'}>{'Add to basket' if p['in_stock'] else 'Notify me'}</button></section>"

    return (
        "<nav>Lamps · Frames · Sale: up to 20% off · <a href='/shops/kiln/basket'>Basket (0)</a></nav><h2>Made by hand in our studio</h2>"
        + "".join(tile(p) for p in shop["products"])
        + "<aside>Free delivery on orders over £50. Ask about our 30-day returns.</aside><footer>We use cookies. Prices include VAT.</footer>"
    )


LAYOUTS = {"table": table, "cards": cards, "list": stock_list, "prose": prose, "grid": grid}


def shop_page(path):
    """The title and the body of the page at /shops/<path>, or None when there is no such page."""
    shop_id, _, rest = path.partition("/")
    if not shop_id:
        return "Five shops", "<main><h2>Five shops</h2><ul>" + "".join(f"<li><a href='/shops/{s['id']}/'>{escape(s['name'])}</a></li>" for s in SHOPS.values()) + "</ul></main>"
    shop = SHOPS.get(shop_id)
    if not shop or rest not in ("", "basket", "account"):
        return None
    body = LAYOUTS[shop["layout"]](shop) if not rest else f"<h2>Your {rest}</h2><p>There is nothing here yet.</p>"
    return shop["name"], f"<header><h1>{escape(shop['name'])}</h1><span>Lamps and frames</span></header><main>{body}</main>"
