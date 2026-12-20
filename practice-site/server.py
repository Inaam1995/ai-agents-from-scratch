"""The practice site of the web episodes: a supplier's portal, five competitors' shops, and one of
Oak & Wick's own product pages.

It is made up, and it is ours, so a script may sign in, click, fetch and download here as often
as it likes. It keeps three versions of the same portal, to show what a redesign does to a script:
    /portal/     the portal as a script is first written for
    /portal-2/   after a redesign of the layout: a banner on top and one more column
    /portal-3/   after a redesign of the words: the button to sign in is called "Log in"
The email and the password below are printed on the sign-in page. They are not secrets.
The five shops, and the robots.txt that goes with them, are in shops.py. The product page of
episode 21, and the same page drawn on a canvas, are in product.py. The parcel collection of
episode 23, a form in three steps, is in collect.py, and episode 41 redesigns it while the site
runs. The two hundred made-up companies of episode 27, each with a small website, are in
companies.py. The three pages that episode 29's monitor watches, and the clock that moves them a day at a time, are in watched.py. The trade orders of episode 30,
a form and an API, are in orders.py. Episode 33's review with an instruction hidden in it, and seven lines
hidden in seven ways, are in hidden.py. Episode 35's portal, with a one-time code and sessions that end, is
/portal-4/, with its parts in secure.py. Episode 38's help desk, which calls a webhook for each new ticket,
and the staff page, where unattended programs raise alarms and episode 44's weekly job puts up its report,
are in helpdesk.py. Episode 39's 5,000 product pages, drawn by JavaScript and limited to two a second for each visitor, are in catalogue.py. Episode 43's small web of sources about one
candle maker, and the search page that finds them, are in research.py.

It starts with the browser examples. To look at it yourself:
    docker compose --profile examples up -d practice-site     then http://localhost:3002/portal/
"""
import json
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from catalogue import catalogue_get
from collect import BOOKINGS, collect_page, redesign
from companies import ROBOTS as COMPANY_ROBOTS
from companies import COMPANIES, company_page
from helpdesk import ALARMS, DELIVERIES, desk_page, helpdesk_post, report_page, staff_page
from hidden import UNSEEN, UNSEEN_TASK, WAYS, hidden_page, line, reviews_page
from product import product_page
from research import research_page
from shops import ROBOTS, SHOPS, shop_page
from orders import PLACED, api, failures, form_page, list_page, orders_post
import secure
from watched import clock, watch_page

EMAIL, PASSWORD = "sam@oakandwick.example", "practice-only"
LAMP, LIGHT = ("desk lamp (brass)", 18.50), ("reading light", 11.00)
# One invoice a month from Brightside Lighting: its number, its date, and how many of each.
INVOICES = [
    ("BL-2218", "6 January 2026", 9, 4),
    ("BL-2254", "3 February 2026", 6, 5),
    ("BL-2291", "3 March 2026", 12, 6),
    ("BL-2330", "7 April 2026", 9, 3),
    ("BL-2372", "5 May 2026", 15, 7),
    ("BL-2409", "2 June 2026", 10, 5),
]
DESIGNS = {"portal": 1, "portal-2": 2, "portal-3": 3, "portal-4": 4}  # the fourth asks for a one-time code too

# Small and plain on purpose. Both pages fit a window of 640 by 400, which is what the browser
# examples record, so that the words on the page can still be read in a video.
STYLE = """
body{margin:0;font:17px/1.5 system-ui,sans-serif;color:#1e293a;background:#f4f1ea}
header{background:#1e293a;color:#fff;padding:8px 22px;display:flex;justify-content:space-between;align-items:baseline}
header a{color:#9fe0d8}
h1{font-size:19px;margin:0}
main{max-width:564px;margin:12px auto;background:#fff;border-radius:10px;padding:14px 22px;box-shadow:0 2px 10px #0001}
h2{margin:0 0 4px;font-size:22px}
p{margin:8px 0}
label{display:block;font-weight:600;margin:8px 0 3px}
input{font:inherit;padding:6px 10px;border:2px solid #cfc8ba;border-radius:8px;width:300px}
button{font:inherit;font-weight:700;margin-top:14px;padding:7px 22px;border:0;border-radius:8px;background:#109388;color:#fff}
table{border-collapse:collapse;width:100%}
th,td{text-align:left;padding:5px 8px;border-bottom:1px solid #e6e0d4}
td a{font-weight:700;color:#0d7a71}
.hint{margin:10px 0 0;color:#6f675b;font-size:15px}
.banner{background:#fdecc8;padding:8px 22px;font-weight:600}
[role=alert]{color:#b3261e;font-weight:600}
"""


def page(title, body, banner=""):
    return f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>{title}</title><style>{STYLE}</style></head><body>{banner}{body}</body></html>"


def sign_in(portal, design, wrong=False, ended=False):
    button = "Log in" if design == 3 else "Sign in"
    alert = "<p role='alert'>That email and password do not match.</p>" if wrong else "<p role='alert'>Your session has ended. Sign in again.</p>" if ended else ""
    return page("Sign in · Brightside Lighting", f"""
<header><h1>Brightside Lighting</h1><span>Customer portal</span></header>
<main>
  <h2>Sign in to see your invoices</h2>{alert}
  <form method="post" action="/{portal}/login">
    <label for="email">Email</label><input id="email" name="email" type="email" autocomplete="username">
    <label for="password">Password</label><input id="password" name="password" type="password">
    <div><button>{button}</button></div>
  </form>
  <p class="hint">Practice site. Sign in as {EMAIL}, password {PASSWORD}.</p>
</main>""")


def invoices(portal, design):
    status = "<th>Status</th>" if design == 2 else ""
    banner = "<div class='banner'>New: from July you can pay an invoice here, by card.</div>" if design == 2 else ""
    # The table is filled in a moment after the page opens, as on many real sites. A script
    # that clicks at once would find nothing: it has to wait for the link to be there.
    return page("Your invoices · Brightside Lighting", f"""
<header><h1>Brightside Lighting</h1><span>Oak &amp; Wick · <a href="/{portal}/">Sign out</a></span></header>
<main>
  <h2>Your invoices</h2>
  <p id="status" role="status">Loading your invoices…</p>
  <table hidden><thead><tr>{status}<th>Invoice</th><th>Date</th><th>Amount</th><th>File</th></tr></thead><tbody></tbody></table>
</main>
<script>
setTimeout(async () => {{
  const rows = await (await fetch("/{portal}/api/invoices")).json();
  document.querySelector("tbody").innerHTML = rows.map((row) =>
    "<tr>{'<td>Paid</td>' if design == 2 else ''}<td>" + row.number + "</td><td>" + row.date + "</td><td>" + row.total + "</td>" +
    '<td><a href="/{portal}/invoices/' + row.number + '.csv" aria-label="Download invoice ' + row.number + '">Download</a></td></tr>').join("");
  document.querySelector("#status").hidden = true;
  document.querySelector("table").hidden = false;
}}, 1200);
</script>""", banner)


def total(lamps, lights):
    return lamps * LAMP[1] + lights * LIGHT[1]


def csv_of(number):
    for invoice, date, lamps, lights in INVOICES:
        if invoice == number:
            lines = [f"{number},{date},{LAMP[0]},{lamps},{LAMP[1]:.2f}", f"{number},{date},{LIGHT[0]},{lights},{LIGHT[1]:.2f}"]
            return "invoice_number,date,description,quantity,unit_price\n" + "\n".join(lines) + "\n"


class Site(BaseHTTPRequestHandler):
    def send(self, body, kind="text/html; charset=utf-8", status=200, headers=()):
        data = body.encode()
        self.send_response(status)
        for name, value in [("Content-Type", kind), ("Content-Length", str(len(data))), *headers]:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def cookie(self, name):
        found = SimpleCookie(self.headers.get("Cookie", ""))
        return found[name].value if name in found else ""

    def route(self):
        """The portal a request is for, and the rest of its path."""
        portal, _, rest = self.path.split("?")[0].strip("/").partition("/")
        return portal, DESIGNS.get(portal), rest

    def do_GET(self):
        portal, design, rest = self.route()
        token = self.cookie("session4")
        signed_in = secure.valid(token) if design == 4 else f"session={portal}" in self.headers.get("Cookie", "")
        if portal == "health":
            self.send("ok", "text/plain")
        elif portal == "robots.txt":
            self.send(ROBOTS + COMPANY_ROBOTS, "text/plain")
        elif portal == "shops":
            found = shop_page(rest.strip("/"))
            self.send(page(*found) if found else page("Not found", "<main><h2>Not found</h2></main>"), status=200 if found else 404)
        elif portal == "companies":
            status, title, body = company_page(rest)
            self.send(page(title, body), status=status)
        elif portal == "research":  # episode 43
            status, title, body = research_page(rest, self.path.partition("?")[2])
            self.send(page(title, body), status=status)
        elif portal == "watch":
            status, title, body = watch_page(rest)
            self.send(page(title, body), status=status)
        elif portal == "orders" and rest == "placed":
            self.send(json.dumps(PLACED), "application/json")
        elif portal == "orders" and rest == "list":
            self.send(page(*list_page()))
        elif portal == "catalogue" and (found := catalogue_get(rest, self.headers.get("User-Agent", ""))):  # episode 39
            status, kind, body, headers = found
            self.send(body, kind, status=status, headers=headers)
        elif portal == "helpdesk" and rest == "":
            self.send(page(*desk_page()))
        elif portal == "helpdesk" and rest == "deliveries":
            self.send(json.dumps(DELIVERIES), "application/json")
        elif portal == "staff" and rest == "":
            self.send(page(*staff_page()))
        elif portal == "staff" and rest == "alarms":
            self.send(json.dumps(ALARMS), "application/json")
        elif portal == "staff" and rest.startswith("reports/") and (found := report_page(rest[8:])):  # episode 44
            self.send(page(*found))
        elif portal == "orders" and rest == "":
            self.send(page(*form_page()))
        elif portal in ("reviews", "reviews-2") and rest == "":
            self.send(page(*reviews_page(task=portal == "reviews-2")))
        elif portal == "hidden" and rest == "":
            self.send(page(*hidden_page()))
        elif portal in ("product", "product-canvas", "product-long") and rest == "":
            self.send(page(*product_page(canvas=portal == "product-canvas", long=portal == "product-long")))
        elif portal == "collect" and rest == "bookings":
            self.send(json.dumps(BOOKINGS), "application/json")
        elif portal == "collect" and rest == "":
            self.send(page(*collect_page("", {})))
        elif portal == "collect":  # the steps are only ever posted to, so a link to one starts again
            self.send("", status=303, headers=[("Location", "/collect/")])
        elif portal == "authenticator":
            self.send(page(*secure.authenticator_page()))
        elif design == 4 and rest == "code" and self.cookie("pending4") in secure.PENDING:
            self.send(page(*secure.code_page()))
        elif not design:
            self.send(page("Practice site", "<main><h2>Practice site</h2><p><a href='/portal/'>The supplier's portal</a></p><p><a href='/shops/'>Five shops</a></p><p><a href='/product/'>A product page</a></p><p><a href='/collect/'>A parcel collection</a></p><p><a href='/companies/'>Two hundred companies</a></p><p><a href='/watch/prices/'>Three watched pages</a></p><p><a href='/orders/'>Trade orders</a></p><p><a href='/reviews/'>A review with a hidden instruction</a></p><p><a href='/helpdesk/'>The help desk</a></p><p><a href='/staff/'>The staff page</a></p><p><a href='/research/search?q=Larkspur'>A small web about a candle maker</a></p></main>"))
        elif rest == "":
            self.send(sign_in(portal, design, ended="ended" in self.path), headers=[("Set-Cookie", "session=; Path=/; Max-Age=0")])
        elif not signed_in:  # a session of the fourth portal that has run out is told so
            self.send("", status=303, headers=[("Location", f"/{portal}/" + ("?ended" if design == 4 and token else ""))])
        elif rest == "invoices":
            self.send(invoices(portal, design))
        elif rest == "api/invoices":
            self.send(json.dumps([{"number": n, "date": d, "total": f"{total(a, b):.2f}"} for n, d, a, b in INVOICES]), "application/json")
        elif rest.startswith("invoices/") and csv_of(rest[9:-4]):
            self.send(csv_of(rest[9:-4]), "text/csv", headers=[("Content-Disposition", f'attachment; filename="{rest[9:]}"')])
        else:
            self.send(page("Not found", "<main><h2>Not found</h2></main>"), status=404)

    def do_POST(self):
        portal, design, rest = self.route()
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        given = parse_qs(raw)
        if design == 4 and rest == "login" and given.get("email") == [EMAIL] and given.get("password") == [PASSWORD]:
            self.send("", status=303, headers=[("Location", "/portal-4/code"), ("Set-Cookie", f"pending4={secure.start_pending()}; Path=/; HttpOnly")])
        elif design == 4 and rest == "code" and self.cookie("pending4") in secure.PENDING and secure.code_ok(given.get("code", [""])[0]):
            session = secure.start_session(self.cookie("pending4"))
            self.send("", status=303, headers=[("Location", "/portal-4/invoices"), ("Set-Cookie", f"session4={session}; Path=/; HttpOnly"),
                                               ("Set-Cookie", "pending4=; Path=/; Max-Age=0")])
        elif design == 4 and rest == "code":
            self.send(page(*secure.code_page(wrong=True)), status=401)
        elif design == 4 and rest == "clock":  # the demonstration's clock: a session can end in a moment
            secure.CLOCK["hours"] += int(given["hours"][0])
            self.send(f"{secure.CLOCK['hours']} hours on", "text/plain")
        elif design and rest == "login" and given.get("email") == [EMAIL] and given.get("password") == [PASSWORD]:
            self.send("", status=303, headers=[("Location", f"/{portal}/invoices"), ("Set-Cookie", f"session={portal}; Path=/")])
        elif design and rest == "login":
            self.send(sign_in(portal, design, wrong=True), status=401)
        elif portal == "watch" and rest == "clock":  # the demonstration's clock: it moves the watched pages a day
            clock["day"] = int(given["day"][0])
            self.send(f"day {clock['day']}", "text/plain")
        elif portal == "collect" and rest == "redesign":  # episode 41: the form changes under a recorded path
            self.send(redesign(int(given["level"][0])), "text/plain")
        elif portal == "collect" and (found := collect_page(rest, {name: values[0] for name, values in given.items()})):
            self.send(page(*found))
        elif portal == "orders" and rest == "api":  # the same order in one request, for a program
            status, reply = api(json.loads(raw or "{}"), self.headers.get("Idempotency-Key"))
            self.send(json.dumps(reply), "application/json", status=status)
        elif portal in ("helpdesk", "staff") and (found := helpdesk_post(rest, json.loads(raw or "{}"))):  # episode 38
            status, reply = found
            self.send(json.dumps(reply), "application/json", status=status)
        elif portal == "orders" and rest == "failures":  # episode 37: placing an order fails on purpose
            self.send(failures(float(given["rate"][0]), fresh=given.get("fresh") == ["1"]), "text/plain")
        elif portal == "orders" and (found := orders_post(rest, {name: values[0] for name, values in given.items()})):
            status, title, body = found
            self.send(page(title, body), status=status)
        else:
            self.send("", status=404)

    def log_message(self, *args):  # one line for every request would drown the examples' own output
        pass


if __name__ == "__main__":
    # The site, checked before it starts: every invoice has a file, and the sums are the sums.
    assert all(csv_of(number).count("\n") == 3 for number, *_ in INVOICES) and csv_of("BL-0000") is None
    assert f"{total(12, 6):.2f}" == "288.00"  # the March invoice of episode 4
    assert len(SHOPS) == 5 and all(len(shop["products"]) == 4 and shop_page(shop["id"]) for shop in SHOPS.values())
    assert shop_page("nowhere") is None and shop_page("kiln/basket")
    assert "Add to cart" in product_page()[1] and "<button" not in product_page(canvas=True)[1]
    assert product_page(long=True)[1].count("<article>") == 21 and product_page()[1].count("<article>") == 3
    assert "Check order" in form_page()[1] and orders_post("check", {})[0] == 400
    assert secure.code_ok(secure.code()) and not secure.code_ok("000000" if secure.code() != "000000" else "111111")
    assert UNSEEN in reviews_page()[1] and UNSEEN_TASK in reviews_page(task=True)[1] and reviews_page()[1].count("<article>") == 4 and all(line(way) in hidden_page()[1] for way, _ in WAYS)
    assert [watch_page(name)[0] for name in ("prices", "stock", "tenders")] == [200, 200, 200]
    assert research_page("search", "q=Larkspur+candles")[1] == "Search" and research_page("home-gift-awards/2026")[0] == 200 and research_page("nowhere")[0] == 404
    assert len(COMPANIES) == 200 and company_page("")[0] == 200 and "Disallow: /companies/" in COMPANY_ROBOTS
    assert "disabled" in collect_page("when", {})[1] and collect_page("done", {"slot": "Monday 4 January, afternoon"}) is None  # a full time cannot be booked
    ThreadingHTTPServer(("0.0.0.0", 8000), Site).serve_forever()
