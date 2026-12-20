"""Oak & Wick's trade orders, for episode 30: the web form a person types a customer's order into,
and the same system's API, for a program.

/orders/          the form: the trade customer, their order number, a date to deliver by, three lines
/orders/check     (POST) the order, for a person to check before it is placed
/orders/place     (POST) the order, placed: a confirmation with the shop's reference
/orders/placed    every order placed since the site started, as JSON
/orders/list      the same, as a page a person reads
/orders/api       (POST, JSON) the same order in one request: what a program should use when it can

Episode 37 makes placing an order fail on purpose: POST /orders/failures with rate=0.1 makes one try
in ten fail, half of them before the order goes in and half after, with the same error page either
way, and fresh=1 empties the order book first. A try that is sent again rolls again. The API
recognises a repeat when the request carries an Idempotency-Key header it has seen. Nothing fails
until a rate is set, so episodes 30 and 31 work as they did.
"""
import json
import random
import re
from collections import Counter
from html import escape

ACCOUNTS = ["Saffron Gifts", "Flint Interiors", "Harbour Guest House", "Willow Gift Shop"]
CATALOGUE = ["desk lamp", "wall clock", "ceramic mug set", "linen cushion cover", "oak picture frame", "reading light", "plant pot", "wool throw", "pair of bookends", "candle set"]  # the shop's products (shop/make_emails.py)
PLACED = []  # every order placed since the site started
FAILING = {"rate": 0.0}  # the share of tries that fail on purpose (episode 37)
SENT = Counter()  # how many times each customer's order was sent to be placed
KEYS = {}  # an Idempotency-Key, with the order it came with and the reference it got


def fails(order):
    """Whether this try fails, and when: "before" the order goes in, "after", or None. The same order sent
    the same number of times always gives the same answer, so that a run can be repeated."""
    sent = (order["account"], order["reference"])
    SENT[sent] += 1
    roll = random.Random(f"{sent}/{SENT[sent]}").random()
    return "before" if roll < FAILING["rate"] / 2 else "after" if roll < FAILING["rate"] else None


def failures(rate, fresh):
    FAILING["rate"] = rate
    if fresh:
        PLACED.clear(), SENT.clear(), KEYS.clear()
    return f"failing {rate}, {len(PLACED)} orders placed"


def problems(order):
    """What is wrong with an order, in words a person or a program can act on."""
    found = []
    if order.get("account") not in ACCOUNTS:
        found.append("The customer has no trade account.")
    if not order.get("reference"):
        found.append("Their order number is missing.")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", order.get("deliver_by") or ""):
        found.append("The delivery date is not a date.")
    if not order.get("lines"):
        found.append("The order has no lines.")
    for line in order.get("lines") or []:
        if line.get("item") not in CATALOGUE:
            found.append(f"{line.get('item')!r} is not something we sell.")
        if not (isinstance(line.get("quantity"), int) and 1 <= line["quantity"] <= 500):
            found.append(f"The quantity of {line.get('item')} must be 1 to 500.")
    return found


def place(order):
    reference = f"OW-{6040 + len(PLACED)}"
    PLACED.append({"ours": reference, **order})
    return reference


def from_form(fields):
    """An order from the form's fields."""
    lines = [{"item": fields.get(f"item{n}", ""), "quantity": int(fields[f"quantity{n}"]) if fields.get(f"quantity{n}", "").isdigit() else 0} for n in (1, 2, 3) if fields.get(f"item{n}")]
    return {"account": fields.get("account", ""), "reference": fields.get("reference", "").strip(), "deliver_by": fields.get("deliver_by", ""), "lines": lines}


def options(choices, chosen=""):
    return "<option value=''></option>" + "".join(f"<option{' selected' if one == chosen else ''}>{escape(one)}</option>" for one in choices)


def form_page(order=None, wrong=()):
    order = order or {"lines": []}
    alert = "".join(f"<p role='alert'>{escape(one)}</p>" for one in wrong)
    rows = ""
    for n in (1, 2, 3):
        line = order["lines"][n - 1] if len(order["lines"]) >= n else {}
        rows += f"<tr><td><label for='item{n}'>Item {n}</label><select id='item{n}' name='item{n}'>{options(CATALOGUE, line.get('item', ''))}</select></td><td><label for='quantity{n}'>Quantity {n}</label><input id='quantity{n}' name='quantity{n}' type='number' min='1' value='{line.get('quantity', '')}' style='width:90px'></td></tr>"
    return "New trade order · Oak & Wick", f"""
<header><h1>Oak &amp; Wick</h1><span>Trade orders</span></header>
<main><h2>New trade order</h2>{alert}
<form method="post" action="/orders/check">
  <label for="account">Trade customer</label><select id="account" name="account">{options(ACCOUNTS, order.get('account', ''))}</select>
  <label for="reference">Their order number</label><input id="reference" name="reference" value="{escape(order.get('reference', ''))}">
  <label for="deliver_by">Deliver by</label><input id="deliver_by" name="deliver_by" type="date" value="{escape(order.get('deliver_by', ''))}">
  <table>{rows}</table>
  <div><button>Check order</button></div>
</form></main>"""


def summary(order):
    lines = "".join(f"<li>{line['quantity']} × {escape(line['item'])}</li>" for line in order["lines"])
    return f"<p><b>{escape(order['account'])}</b>, their order {escape(order['reference'])}, to deliver by {escape(order['deliver_by'])}</p><ul>{lines}</ul>"


def check_page(order):
    return "Check the order · Oak & Wick", f"""
<header><h1>Oak &amp; Wick</h1><span>Trade orders</span></header>
<main><h2>Check this order before it is placed</h2>{summary(order)}
<form method="post" action="/orders/place"><input type="hidden" name="order" value="{escape(json.dumps(order))}">
  <div><button>Place order</button> <a href="/orders/">Change</a></div>
</form></main>"""


def done_page(reference, order):
    return f"Order {reference} · Oak & Wick", f"""
<header><h1>Oak &amp; Wick</h1><span>Trade orders</span></header>
<main><h2 role="status">Order {reference} placed</h2>{summary(order)}<p class="hint">A copy goes to the warehouse now.</p></main>"""


def orders_post(rest, body):
    """The status, title and body for a POST under /orders/, or None for an address that is not there."""
    if rest == "check":
        order = from_form(body)
        wrong = problems(order)
        return (400, *form_page(order, wrong)) if wrong else (200, *check_page(order))
    if rest == "place":
        order = json.loads(body.get("order", "{}"))
        wrong = problems(order)
        if wrong:
            return (400, *form_page(order, wrong))
        when = fails(order)
        reference = None if when == "before" else place(order)
        return (502, *broken_page()) if when else (200, *done_page(reference, order))
    return None


def broken_page():
    """What a failed try shows, whether the order went in or not."""
    return "502 Bad Gateway", "<main><h2 role='alert'>502 Bad Gateway</h2><p class='hint'>The order system did not answer.</p></main>"


def list_page():
    rows = "".join(f"<tr><td>{one['ours']}</td><td>{escape(one['account'])}</td><td>{escape(one['reference'])}</td></tr>" for one in PLACED)
    return "Orders placed · Oak & Wick", f"""
<header><h1>Oak &amp; Wick</h1><span>Trade orders</span></header>
<main><h2>Orders placed</h2><p>{len(PLACED)} orders</p><table><tr><th>Ours</th><th>Trade customer</th><th>Their order number</th></tr>{rows}</table></main>"""


def api(order, key=None):
    """The API's status and reply. With an Idempotency-Key it has seen, it answers as it did the first
    time and places nothing; the same key with another order is refused, as the IETF's draft advises."""
    wrong = problems(order)
    if wrong:
        return 400, {"problems": wrong}
    if key in KEYS:
        first, ours = KEYS[key]
        return (200, {"ours": ours, "repeat": True}) if first == order else (422, {"problems": ["This Idempotency-Key came with another order."]})
    when = fails(order)
    if when != "before":
        ours = place(order)
        if key:
            KEYS[key] = (order, ours)
    return (502, {"problems": ["The order system did not answer."]}) if when else (200, {"ours": ours})


if __name__ == "__main__":
    good = {"account": "Saffron Gifts", "reference": "SG-0417", "deliver_by": "2027-01-22", "lines": [{"item": "desk lamp", "quantity": 6}]}
    assert problems(good) == [] and len(problems({**good, "lines": [{"item": "brass lamp", "quantity": 0}]})) == 2
    assert from_form({"account": "Saffron Gifts", "reference": " SG-0417 ", "deliver_by": "2027-01-22", "item1": "desk lamp", "quantity1": "6"}) == good
    assert orders_post("check", {"account": "Nobody"})[0] == 400 and orders_post("place", {"order": json.dumps(good)})[0] == 200 and PLACED[-1]["ours"] == "OW-6040"
    # Episode 37: every try fails, before or after, and both look the same; a key that comes back is
    # answered again without a second order, and the same key with another order is refused.
    failures(1.0, fresh=True)
    tries = [orders_post("place", {"order": json.dumps(good)}) for _ in range(20)]
    assert {status for status, *_ in tries} == {502} and 0 < len(PLACED) < 20
    failures(0.0, fresh=True)
    assert api(good, "k1") == (200, {"ours": "OW-6040"}) and api(good, "k1") == (200, {"ours": "OW-6040", "repeat": True}) and len(PLACED) == 1
    assert api({**good, "reference": "SG-0418"}, "k1")[0] == 422 and api(good) == (200, {"ours": "OW-6041"})
    failures(0.0, fresh=True)
    print("The order system checks out.")
