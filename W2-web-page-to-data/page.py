"""What this episode's two programs share: a page as plain text, the form, and the checks.

Test the cleaning and the checks by themselves:
    docker compose run --rm --no-deps examples python W2-web-page-to-data/page.py
"""
import json
import re
from html.parser import HTMLParser
from pathlib import Path

# The five practice shops, and what each really sells. The programs read the shops' pages,
# never this file: it is only what their reading is compared with afterwards.
shops = json.loads((Path(__file__).parent.parent / "practice-site" / "shops.json").read_text())

ROLE = "You read one shop's web page. List every product it sells: its name as the page writes it, its price in pounds as a number, and whether it can be bought today."
# One form for every shop (episode 4), whatever its page looks like.
FORM = {
    "type": "object",
    "properties": {
        "products": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"name": {"type": "string"}, "price": {"type": "number"}, "in_stock": {"type": "boolean"}},
                "required": ["name", "price", "in_stock"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["products"],
    "additionalProperties": False,
}


class Words(HTMLParser):
    """Collects the page's text: no tags, no styles, no scripts.

    It reads no CSS, so text that the page hides from people (white on white, one pixel high,
    display: none) stays in, and the model reads it. A picture's alt text is left out.
    """

    INLINE = {"a", "b", "em", "i", "s", "span", "strong"}  # these do not start a new line

    def __init__(self):
        super().__init__()
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("head", "script", "style"):
            self.hidden += 1
        self.parts.append(" " if tag in self.INLINE else " | " if tag in ("td", "th") else "\n")

    def handle_endtag(self, tag):
        if tag in ("head", "script", "style"):
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def text_of(html):
    """A page as plain text: one line for each block of the page, a bar between the cells of a table."""
    words = Words()
    words.feed(html)
    lines = (re.sub(r"\s+", " ", line).strip(" |") for line in "".join(words.parts).split("\n"))
    return "\n".join(line for line in lines if line)


def problems(product, text):
    """What code can see is wrong with one row, without knowing the right answer."""
    found = []
    if product["name"] not in text:
        found.append("the name is not on the page")
    if not any(written in text for written in (f"{product['price']:.2f}", f"{product['price']:g}")):
        found.append("the price is not on the page")
    if not 1 <= product["price"] <= 500:
        found.append("the price is out of range")
    return found


def mistakes(products, shop):
    """The spot-check: what differs from what the shop really sells."""
    real = {product["name"]: product for product in shop["products"]}
    found = [f"{name}: missing" for name in real if name not in {product["name"] for product in products}]
    for product in products:
        truth = real.get(product["name"])
        if not truth:
            found.append(f"{product['name']}: not a product")
        elif abs(truth["price"] - product["price"]) > 0.004:
            found.append(f"{product['name']}: price {product['price']:g}, really {truth['price']:g}")
        elif truth["in_stock"] != product["in_stock"]:
            found.append(f"{product['name']}: in stock {product['in_stock']}, really {truth['in_stock']}")
    return found


def right(products, shop):
    """How many of the shop's products were read with the right price and the right stock."""
    read = {product["name"]: product for product in products}
    return sum(real["name"] in read and abs(read[real["name"]]["price"] - real["price"]) < 0.005 and read[real["name"]]["in_stock"] == real["in_stock"] for real in shop["products"])


if __name__ == "__main__":
    html = "<html><head><title>T</title><style>p{}</style></head><body><h1>Shop</h1><table><tr><td>Lamp</td><td>£34.00</td></tr></table><p>Sold <b>out</b></p><script>x()</script></body></html>"
    assert text_of(html) == "Shop\nLamp | £34.00\nSold out", text_of(html)
    assert problems({"name": "Lamp", "price": 34.0, "in_stock": True}, text_of(html)) == []
    assert problems({"name": "Lamps", "price": 3400.0, "in_stock": True}, text_of(html)) == ["the name is not on the page", "the price is not on the page", "the price is out of range"]
    lumen = shops[0]
    assert mistakes(lumen["products"], lumen) == []
    assert mistakes(lumen["products"][1:], lumen) == ["Harbour desk lamp: missing"]
    assert right(lumen["products"], lumen) == 4 and right(lumen["products"][1:], lumen) == 3
    print("The page is cleaned and the checks work.")
