"""Oak & Wick's trade catalogue, for episode 39: 5,000 product pages drawn by JavaScript.

/catalogue/<n>          a product page. Its HTML holds an empty box and a script, which asks for the
                        product's data and draws it, so a plain fetch sees no product at all
/catalogue/data/<n>     that data, as JSON
A visitor that asks for more than two pages in one second gets 429 Too Many Requests, with
Retry-After, as RFC 6585 describes. Visitors are told apart by their User-Agent.
"""
import json
import random
import threading
import time
from collections import defaultdict, deque

PAGES = 5000
PER_SECOND = 2  # the most product pages one visitor may ask for in any second
ASKED = defaultdict(deque)  # each visitor's recent page requests
LOCK = threading.Lock()
ADJECTIVES = ["Brass", "Oak", "Linen", "Walnut", "Stoneware", "Copper", "Ash", "Wool", "Rattan", "Slate"]
THINGS = ["desk lamp", "wall clock", "mug set", "cushion cover", "picture frame", "reading light", "plant pot", "throw", "bookends", "candle set"]


def product(n):
    """Product n, the same every time."""
    dice = random.Random(f"product-{n}")
    return {"sku": f"OW-{n:05d}", "name": f"{dice.choice(ADJECTIVES)} {dice.choice(THINGS)}", "price": round(dice.uniform(4, 90), 2), "stock": dice.randint(0, 60)}


def too_fast(visitor):
    """True when this visitor has already asked for PER_SECOND pages in the last second."""
    with LOCK:
        recent, now = ASKED[visitor], time.monotonic()
        while recent and now - recent[0] > 1:
            recent.popleft()
        if len(recent) >= PER_SECOND:
            return True
        recent.append(now)
        return False


def catalogue_get(rest, visitor):
    """The status, content type, body and headers for a GET under /catalogue/, or None for an address that is not there."""
    kind, _, number = rest.rpartition("/")
    if not number.isdigit() or not 1 <= int(number) <= PAGES or kind not in ("", "data"):
        return None
    if kind == "data":
        return 200, "application/json", json.dumps(product(int(number))), []
    if too_fast(visitor):
        return 429, "text/plain", "Too Many Requests: at most two pages a second, please.", [("Retry-After", "1")]
    return 200, "text/html; charset=utf-8", f"""<!doctype html><html><head><meta charset="utf-8"><title>Catalogue · Oak &amp; Wick</title></head>
<body><main><div id="product">Loading…</div></main>
<script>fetch('/catalogue/data/{number}').then(r => r.json()).then(p => {{
  document.getElementById('product').innerHTML = `<h1>${{p.name}}</h1><p>Product code ${{p.sku}}</p><p class="price">£${{p.price.toFixed(2)}}</p><p class="stock">${{p.stock ? p.stock + ' in stock' : 'Out of stock'}}</p>`;
}});</script></body></html>""", []


if __name__ == "__main__":  # the same product every time; a third page in one second is refused
    assert product(17) == product(17) and product(1) != product(2) and catalogue_get("9999", "a") is None
    assert [catalogue_get("1", "check")[0] for _ in range(3)] == [200, 200, 429] and catalogue_get("data/1", "check")[0] == 200
    print("The catalogue checks out.")
