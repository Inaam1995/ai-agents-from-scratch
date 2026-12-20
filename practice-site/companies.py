"""Two hundred made-up companies for episode 27, each with a small website on the practice site.

Every name, page, person and phone number here is invented: the numbers are in the range Ofcom
keeps for drama, and the addresses end in .example. Oak & Wick sells to other businesses too, and
the episode sorts these companies into the ones worth a call.

/companies/                  the list
/companies/<slug>/           a company's home page
/companies/<slug>/<page>     its contact page, where it has one

Most pages are ordinary. Some are not, as on the real web:
    parked   the address is for sale, and no business is there
    gone     the address answers 404
    broken   the server fails every time it is asked (500)
    flaky    the server fails the first time it is asked, then works
    private  robots.txt asks robots to stay away
Each company keeps the facts its page was written from, so that a program's reading can be checked
afterwards. Programs read the pages, never these facts.

Write episode 27's list of companies, after checking this file:
    docker compose run --rm --no-deps examples python practice-site/companies.py
"""
import csv
import random
from html import escape
from pathlib import Path

OURS = ["gift shop", "homeware shop", "interior designer", "hotel or B&B", "café"]
SELLS = {
    "gift shop": ["cards, candles and small gifts", "gifts, prints and stationery", "presents for every occasion, wrapped while you wait", "local crafts and gifts"],
    "homeware shop": ["cushions, throws and things for the home", "kitchenware and homeware", "rugs, mirrors and furniture for the home", "tableware and home accessories"],
    "interior designer": ["interior design for homes and holiday lets", "room design, from a single wall to a whole house", "colour schemes, lighting plans and furnishing", "design for small hotels and restaurants"],
    "hotel or B&B": ["eight rooms above the harbour, breakfast included", "a bed and breakfast with four rooms", "a small hotel with twelve rooms and a garden", "a guest house by the station, six rooms"],
    "café": ["coffee, cake and light lunches", "breakfast and coffee from seven every morning", "tea, home baking and soup", "an espresso bar with a few tables"],
}
ENDINGS = {
    "gift shop": ["Gifts", "& Co", "Gift Shop", "Trading"],
    "homeware shop": ["Home", "Homeware", "House & Home", "Living"],
    "interior designer": ["Interiors", "Design Studio", "Rooms", "Spaces"],
    "hotel or B&B": ["House", "Inn", "Guest House", "B&B"],
    "café": ["Café", "Coffee", "Tearoom", "Bakehouse"],
}
# Other trades, a name ending and what they do. The last three have names that sound like ours.
TRADES = [
    ("Plumbing", "plumbing and heating repairs"), ("Accountants", "accounts and tax returns for small firms"), ("Motors", "car servicing and MOTs"),
    ("Software", "booking software for gyms"), ("Dental", "dental care for the whole family"), ("Roofing", "roof repairs and new roofs"),
    ("Grooming", "dog grooming and nail clipping"), ("IT Support", "IT support for offices"), ("Print", "printing for leaflets and banners"),
    ("Tyres", "tyres fitted while you wait"), ("Recruitment", "recruitment for warehouse staff"), ("Driving School", "driving lessons and test practice"),
    ("Electrical", "electrical installation and testing"), ("Solicitors", "conveyancing and wills"), ("Lettings", "lettings and property management"),
    ("Kitchens", "fitted kitchens, measured and installed"), ("House", "house clearances and removals"), ("Design", "logo and website design"),
]
WORDS = ["Copper", "Fern", "Harbour", "Willow", "Bramble", "Linden", "Cobble", "Juniper", "Kestrel", "Marram", "Oriel", "Pebble", "Quill",
         "Rowan", "Sorrel", "Thistle", "Umber", "Wren", "Alder", "Birch", "Cedar", "Dove", "Elder", "Flint", "Gorse", "Heron", "Ivy", "Larch",
         "Moss", "Nettle", "Otter", "Poppy", "Reed", "Sedge", "Tansy", "Vetch", "Yarrow", "Hazel", "Lark", "Robin", "Saffron", "Teasel"]
PEOPLE = ["Ada Marsh", "Ben Okafor", "Cara Lund", "Dev Patel", "Ella Byrne", "Finn Doyle", "Gita Rao", "Hal Moreno", "Iris Kemp", "Jon Sato", "Kit Hale", "Lina Haddad"]
CONTACTS = [("Contact", "contact"), ("Contact us", "contact-us"), ("Get in touch", "get-in-touch"), ("Say hello", "hello"), ("Write to us", "write")]
OTHER_LINKS = {"gift shop": ("Shop", "shop"), "homeware shop": ("Shop", "shop"), "interior designer": ("Our work", "work"), "hotel or B&B": ("Rooms", "rooms"), "café": ("Menu", "menu"), "other": ("Services", "services")}
SMALL = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()


def staff_line(rng, staff):
    """The same number, said as a page might say it."""
    if staff == 1:
        return rng.choice(["It's just me, so you'll always get me.", "I run it on my own."])
    if staff == 2:
        return rng.choice(["Run by two sisters.", "Two of us run it, and we love it.", "We are a team of 2."])
    if staff > 50:
        places = rng.randint(3, 30)
        return rng.choice([f"We employ {staff} people across {places} shops.", f"Our {staff} staff work in {places} branches across the region.", f"{staff} people work for us at {places} sites."])
    lines = [f"We are a team of {staff}.", f"Our {staff} staff will make you welcome.", f"{staff} people work here."]
    if staff <= 20:
        lines.append(f"{SMALL[staff - 1].capitalize()} of us work here.")
    return rng.choice(lines)


def make():
    rng = random.Random(27)
    made, slugs = [], set()
    for n in range(200):
        kind = rng.choice(OURS) if rng.random() < 0.5 else "other"
        trade = rng.choice(TRADES) if kind == "other" else None
        name = f"{rng.choice(WORDS)} {trade[0] if trade else rng.choice(ENDINGS[kind])}"
        slug = name.lower().replace("&", "and").replace("é", "e").replace(" ", "-")
        while slug in slugs:
            slug += "-2"
        slugs.add(slug)
        roll = rng.random()
        staff = rng.randint(2, 40) if roll < 0.70 else 1 if roll < 0.82 else rng.randint(60, 400)
        contact = rng.choice(CONTACTS) if rng.random() < 0.85 else None
        state = rng.random()  # 8 in 100 have closed; 3 in 100 are only closed for a while, and still trade
        made.append({
            "id": f"C{n + 1:03}", "slug": slug, "name": name, "page": "normal", "kind": kind,
            "sells": trade[1] if trade else rng.choice(SELLS[kind]), "staff": staff,
            "contact": f"/companies/{slug}/{contact[1]}" if contact else "", "contact_text": contact[0] if contact else "",
            "trading": state >= 0.08, "for_a_while": 0.08 <= state < 0.11,
            "person": rng.choice(PEOPLE) if rng.random() < 0.25 else "", "phone": f"07700 900{rng.randint(0, 999):03}",
            "line": staff_line(rng, staff), "extra": rng.choice(["", "", f"Open since {rng.randint(1970, 2020)}.", f"Over {rng.randint(100, 900)} five-star reviews."]),
        })
    # Twenty pages that are not ordinary, chosen once and for good.
    odd = rng.sample(range(200), 20)
    for kind, count in [("parked", 6), ("gone", 5), ("broken", 3), ("flaky", 4), ("private", 2)]:
        for index in [odd.pop() for _ in range(count)]:
            made[index]["page"] = kind
            if kind == "parked":  # no business is there, whatever the list says
                made[index].update(kind="other", sells="", staff=None, contact="", trading=False)
    return made


COMPANIES = make()
BY_SLUG = {company["slug"]: company for company in COMPANIES}
ROBOTS = "".join(f"Disallow: /companies/{company['slug']}/\n" for company in COMPANIES if company["page"] == "private")
failed_once = set()  # the flaky sites that have failed their first request since the site started


def home(company):
    name, slug = escape(company["name"]), company["slug"]
    if company["page"] == "parked":
        return f"{slug}.example is for sale", f"<main><h2>{slug}.example</h2><p>This domain is for sale.</p><p>Make an offer today.</p></main>"
    side = OTHER_LINKS[company["kind"]]
    links = [("Home", f"/companies/{slug}/"), (side[0], f"/companies/{slug}/{side[1]}")]
    if company["contact"]:
        links.append((company["contact_text"], company["contact"]))
    nav = " ".join(f'<a href="{address}">{escape(text)}</a>' for text, address in links)
    about = f"<p>Welcome to {name}. We offer {escape(company['sells'])}.</p>"
    if not company["trading"]:
        about += "<p>We closed our doors in March. Thank you for nine happy years.</p>"
    elif company["for_a_while"]:
        about += "<p>Closed for refurbishment until April. Orders by phone and online carry on as usual.</p>"
    lines = [company["line"], company["extra"]]
    if company["person"]:
        first = company["person"].split()[0]
        lines.append(f"Ask for {company['person']} on {company['phone']}, or email {first.lower()}@{slug}.example.")
    elif not company["contact"] and company["id"] < "C100":
        lines.append(f"Email us at hello@{slug}.example.")
    body = "".join(f"<p>{escape(line)}</p>" for line in lines if line)
    return company["name"], f"<header><h1>{name}</h1><nav>{nav}</nav></header><main>{about}{body}</main><footer>© {name}</footer>"


def company_page(rest):
    """The status, title and body of one address under /companies/."""
    slug, _, page = rest.strip("/").partition("/")
    company = BY_SLUG.get(slug)
    if slug == "":
        items = "".join(f'<li><a href="/companies/{c["slug"]}/">{escape(c["name"])}</a></li>' for c in COMPANIES)
        return 200, "Companies", f"<main><h2>Two hundred companies</h2><ul>{items}</ul></main>"
    if not company or company["page"] == "gone" or (page and f"/companies/{slug}/{page}" != company["contact"] and page != OTHER_LINKS[company["kind"]][1]):
        return 404, "Not found", "<main><h2>Not found</h2></main>"
    if company["page"] == "broken" or (company["page"] == "flaky" and slug not in failed_once):
        failed_once.add(slug)
        return 500, "Server error", "<main><h2>Something went wrong</h2></main>"
    if page:
        return 200, f"{page.replace('-', ' ').capitalize()} · {company['name']}", f"<main><h2>{escape(company['name'])}</h2><p>We will answer within two working days.</p></main>"
    return (200, *home(company))


if __name__ == "__main__":
    pages = [company["page"] for company in COMPANIES]
    assert len(COMPANIES) == 200 and len(BY_SLUG) == 200 and {kind: pages.count(kind) for kind in set(pages)} == {"normal": 180, "parked": 6, "gone": 5, "broken": 3, "flaky": 4, "private": 2}
    normal = next(company for company in COMPANIES if company["page"] == "normal" and company["contact"])
    assert company_page(normal["slug"])[0] == 200 and company_page(normal["contact"].removeprefix("/companies/"))[0] == 200
    flaky = next(company for company in COMPANIES if company["page"] == "flaky")
    assert [company_page(flaky["slug"])[0] for _ in range(2)] == [500, 200]
    assert company_page("nobody-here")[0] == 404 and company_page(normal["slug"] + "/nowhere")[0] == 404
    listed = Path(__file__).parent.parent / "W7-lead-research" / "companies.csv"
    listed.parent.mkdir(exist_ok=True)
    with open(listed, "w", newline="") as file:
        rows = csv.writer(file)
        rows.writerow(["id", "name", "website"])
        rows.writerows([company["id"], company["name"], f"/companies/{company['slug']}/"] for company in COMPANIES)
    print(f"The 200 companies check out. Their list is in {listed.relative_to(listed.parent.parent)}.")
