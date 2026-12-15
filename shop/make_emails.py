"""Writes the shop's support inbox for one year: 200 made-up customer emails, in emails.json.

They are sample data. The first one is Dana's, from episode 1. The rest are put together from
the phrases below, with a fixed seed, so a rerun writes the same file.
    docker compose run --rm --no-deps examples python shop/make_emails.py

It also writes orders.json: the shop's own record of every order that an email names, as it
stood on the day the email came. Season 3's tools look orders up there.
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path

here = Path(__file__).parent
rng = random.Random(2026)

PRODUCTS = ["desk lamp", "wall clock", "ceramic mug set", "linen cushion cover", "oak picture frame", "reading light", "plant pot", "wool throw", "pair of bookends", "candle set"]
NAMES = "Priya Tom Aisha Marek Chloe Daniel Sofia Liam Noor Hannah Kofi Elena Jack Mei Omar Grace Ravi Isla Mateo Zara Ben Yuki Fatima Lucas Ana Samir Ruth Diego Lena Arjun Emma Tariq Nina Oscar Leila Hugo Amara Finn Rosa Eli".split()
PLACES = ["Ireland", "Norway", "Canada", "Portugal", "New Zealand"]

# One entry per kind of email: how many of the 200, its subjects, what happened, details the
# customer adds, and what they ask for. {p} is a product, {o} another product, {n} the order
# number, {d} a number of days, {place} a country.
TOPICS = {
    "late delivery": (62,
        ["Where is my order?", "Order #{n} still not here", "Late delivery", "Has my {p} been sent?", "Tracking has not moved", "Still waiting"],
        ["I ordered a {p} {d} days ago (order #{n}) and it has not arrived.", "My {p} was meant to arrive last week. The order number is #{n}.", "The tracking page for order #{n} has said \"label created\" for {d} days.", "Order #{n}, a {p}, was promised in three to five days. It has now been {d}.", "I paid for express shipping on order #{n} and I am still waiting for my {p} after {d} days."],
        ["The money left my account the same day.", "Your site said it was in stock when I ordered.", "The courier's page shows nothing since the day it was collected.", "I chose your shop because delivery was supposed to be quick.", "I have stayed at home three mornings in case it came.", "Nobody answered my last email about this."],
        ["Can you tell me where it is?", "Please send it again or refund me.", "It is a present, so I need to know whether it will come by Friday.", "If it is lost I would like my money back.", "Could you check with the courier?"]),
    "damaged on arrival": (31,
        ["Arrived broken", "Damaged {p}", "Cracked on arrival", "The box was crushed"],
        ["My {p} arrived today with a crack down one side.", "The box for order #{n} was crushed and the {p} inside is chipped.", "The {p} from order #{n} came out of the box in two pieces.", "There is a deep scratch across the {p} I received this morning (order #{n})."],
        ["The outer box looked fine, so it must have happened before it was packed.", "There were loose pieces at the bottom of the box.", "It was packed with almost no padding.", "I have kept all the packaging.", "It was meant to be a gift this weekend."],
        ["I can send a photo.", "Can you send a replacement?", "I would like a refund.", "Do I need to send it back?"]),
    "return or refund": (38,
        ["How do I return this?", "Return for order #{n}", "Refund not received", "Changed my mind", "Wrong size"],
        ["I would like to return the {p} from order #{n}. It is unused and still in its box.", "The {p} is smaller than I expected, so I want to send it back.", "I sent my {p} back {d} days ago and have not seen the refund.", "The colour of the {p} does not match the photo on your site.", "I bought the {p} as a gift and they already have one."],
        ["I still have the receipt and the original packaging.", "It arrived {d} days ago and has not been used.", "Your site says returns are easy, but I cannot find the form.", "I paid by card, if that matters.", "I can post it back this week."],
        ["What address do I send it to?", "Who pays for the postage?", "How long does the refund take?", "Can I swap it for a different colour instead?", "Please let me know what happens next."]),
    "wrong item": (17,
        ["Wrong item sent", "This is not what I ordered", "Mix-up with order #{n}"],
        ["I ordered a {p} and received a {o} instead.", "Order #{n} arrived with a {o} in the box. I ordered a {p}.", "You sent two of the {p}. I ordered one and was charged for one (order #{n})."],
        ["The packing slip in the box lists the right item.", "I have not opened the one you sent.", "I need the right one before the end of the month.", "This is the first time this has happened with you."],
        ["How do we fix this?", "Should I send the wrong one back?", "Please send the right one quickly.", "I do not want to pay postage for your mistake."]),
    "question before buying": (24,
        ["Question about the {p}", "Is the {p} in stock?", "Delivery to {place}?", "Gift wrapping"],
        ["How big is the {p}? The page does not say.", "Will the {p} be back in stock before December?", "Do you deliver to {place}, and what does it cost?", "Can you gift wrap a {p} and add a short note?", "Is the {p} the same one that was in your newsletter last month?"],
        ["I am buying for a small flat, so the size matters.", "I looked through your questions page first and could not find it.", "It would be a present for a colleague who is leaving.", "I have ordered from you twice before."],
        ["Thanks in advance.", "I would like to order this week.", "A quick answer would help."]),
    "change or cancel": (16,
        ["Change of address", "Please cancel order #{n}", "Change to my order"],
        ["I just placed order #{n} and typed the wrong postcode.", "Please cancel order #{n}. I ordered the {p} twice by mistake.", "Can I change the {p} in order #{n} to the {o}?", "I need order #{n} to go to my work address instead."],
        ["I placed it about an hour ago.", "The confirmation email arrived a few minutes ago.", "It still shows as processing in my account.", "I did not check the basket properly before paying."],
        ["Has it been sent yet?", "Please confirm.", "Sorry for the trouble.", "I can pay the difference."]),
    "thanks": (12,
        ["Thank you", "Lovely {p}", "Great service"],
        ["The {p} arrived yesterday and it is perfect.", "Thank you for sorting out order #{n} so quickly.", "Just wanted to say that the {p} was packed beautifully.", "The replacement {p} came this morning, a day early."],
        ["The colour is exactly as it looked in the photos.", "I had almost given up on it.", "It is rare to get a reply from a real person these days.", "It looks great where I put it."],
        ["I will order again.", "Please pass that on to whoever packed it.", "My sister wants one now."]),
}
# How some customers begin, so that the emails do not all sound the same. Only an email with a
# complaint in it can begin with a grumble.
GREETINGS = ["", "", "Hello,", "Hi there,", "Good morning,"]
GRUMBLES = ["This is the second time I am writing.", "I am not happy.", "I hope you can help.", "Sorry to bother you."]
COMPLAINTS = {"late delivery", "damaged on arrival", "return or refund", "wrong item"}

dana = (here.parent / "L1-what-an-llm-does" / "email.txt").read_text().strip().split("\n\n")
emails = [{"topic": "late delivery", "name": "Dana", "subject": dana[0].removeprefix("Subject: "), "body": dana[1].replace("\n", " ")}]

kinds = [topic for topic, (count, *_) in TOPICS.items() for _ in range(count)]
kinds.remove("late delivery")  # Dana's is one of the 62
rng.shuffle(kinds)
for topic in kinds:
    _, subjects, happened, details, asks = TOPICS[topic]
    product, other = rng.sample(PRODUCTS, 2)
    words = {"p": product, "o": other, "n": 0, "d": rng.randint(6, 19), "place": rng.choice(PLACES)}
    opening = rng.choice(GREETINGS + GRUMBLES if topic in COMPLAINTS else GREETINGS)
    body = " ".join(filter(None, [opening, rng.choice(happened), *rng.sample(details, rng.choice([1, 2, 2])), *rng.sample(asks, rng.choice([1, 1, 2]))]))
    emails.append({"topic": topic, "name": rng.choice(NAMES), "subject": rng.choice(subjects), "body": body, "words": words})

def record(email, words, day):
    """The order an email names, as the shop's own system had it that day."""
    body, days = email["body"], words.get("d", 12)  # Dana ordered twelve days before she wrote
    on = lambda ago: f"{(day - timedelta(days=ago)).day} {day - timedelta(days=ago):%B}"
    order = {"number": words["n"], "customer": email["from"], "item": words.get("p", "desk lamp"), "shipping": "express" if "express" in body else "standard"}
    if email["topic"] == "late delivery":
        waiting = "label created, not yet collected" if "label created" in body else "collected by the courier, no scan since"
        return {**order, "ordered": on(days), "status": "sent", "sent": on(days - 1), "tracking": waiting}
    if email["topic"] == "change or cancel":
        return {**order, "ordered": on(0), "status": "processing"}
    if "back" in body and "have not seen the refund" in body:
        return {**order, "ordered": on(days + 9), "status": "returned", "delivered": on(days + 5), "return_received": on(days - 3)}
    arrived = days if email["topic"] == "return or refund" else 1 if email["topic"] in ("wrong item", "thanks") else 0
    return {**order, "ordered": on(arrived + 4), "status": "delivered", "delivered": on(arrived)}


# Spread over one year in the order they arrived. Order numbers rise with the date.
days = sorted(rng.sample(range(5, 365), len(emails) - 1))
order = 1042
orders = []
for i, email in enumerate(emails):
    day = date(2026, 1, 1) + timedelta(days=days[i - 1] if i else 4)
    words = email.pop("words", {})
    order += rng.randint(3, 17) if i else 0
    words["n"] = order
    emails[i] = {"id": i + 1, "date": f"{day.day} {day:%B}", "from": email["name"], "topic": email["topic"], "subject": email["subject"].format(**words), "body": email["body"].format(**words)}
    if f"#{order}" in emails[i]["subject"] + emails[i]["body"]:
        orders.append(record(emails[i], words, day))

(here / "emails.json").write_text(json.dumps(emails, indent=1) + "\n")
(here / "orders.json").write_text(json.dumps(orders, indent=1) + "\n")
print(len(emails), "emails,", sum(len((e["subject"] + " " + e["body"]).split()) for e in emails), "words")
for email in emails[:3] + emails[-2:]:
    print(email)

assert len(emails) == 200 and emails[0]["from"] == "Dana" and "#1042" in emails[0]["body"]
assert {e["topic"] for e in emails} == set(TOPICS)
assert len({o["number"] for o in orders}) == len(orders) and orders[0]["number"] == 1042
