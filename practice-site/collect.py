"""A parcel collection to book, for episode 23: a form in three steps, and a page to check it.

/collect/          step 1: how many parcels, and how big the largest is
/collect/when      step 2: the day and the time, some of them full
/collect/who       step 3: a name and an email
/collect/check     every answer once more, and the button that books it
/collect/done      the booking, with its reference
Each step posts to the next and carries the answers so far in hidden fields, so the site keeps
nothing between steps. A booking is kept in BOOKINGS while the site runs, and /collect/bookings
lists them, so that an example can check what its agent booked.

For episode 41 the form can be redesigned while the site runs: POST /collect/redesign with level=1 renames
three things (the buttons, the parcels field, the final button), and level=2 also asks for the name
before the time. level=0 puts it back.
"""
from html import escape

SIZES = ["Small, up to 2 kg", "Medium, up to 10 kg", "Large, up to 25 kg"]
SLOTS = {  # made up: the times, and whether each one is free
    "Monday 4 January, morning": True, "Monday 4 January, afternoon": False,
    "Tuesday 5 January, morning": False, "Tuesday 5 January, afternoon": True,
    "Wednesday 6 January, morning": True, "Wednesday 6 January, afternoon": True,
}
BOOKINGS = []
LOOK = {"level": 0}  # episode 41: 0 as built, 1 new words, 2 new words and the name before the time
WORDS = {"Next": "Continue", "Number of parcels": "How many parcels?", "Confirm booking": "Book this collection"}
STYLE = "<style>input[type=radio]{width:auto;margin:0 8px 0 0}fieldset{border:0;padding:0;margin:6px 0}legend{font-weight:600}.choice{font-weight:400;margin:2px 0}dt{float:left;width:110px;color:#6f675b}dd{margin:0 0 2px 110px;font-weight:600}</style>"


def frame(step, title, inside):
    return f"{STYLE}<header><h1>Parcel collection</h1><span>{step}</span></header><main><h2>{title}</h2>{inside}</main>"


def carried(given):
    """The answers so far, as hidden fields, so that the next step has them too."""
    return "".join(f"<input type='hidden' name='{name}' value='{escape(value, quote=True)}'>" for name, value in given.items())


def say(words):
    return WORDS[words] if LOOK["level"] else words


def redesign(level):
    LOOK["level"] = level
    return f"The collection form is at level {level}."


def collect_page(step, given):
    """The page for one step, given the answers so far. None for a step that does not exist."""
    order = ["", "who", "when", "check"] if LOOK["level"] == 2 else ["", "when", "who", "check"]
    after = order[order.index(step) + 1] if step in order[:3] else ""
    if step == "":
        sizes = "".join(f"<label class='choice'><input type='radio' name='size' value='{size.split(',')[0]}'{' checked' if n == 0 else ''}>{size}</label>" for n, size in enumerate(SIZES))
        return "Your parcels", frame("Step 1 of 3", "Your parcels", f"<form method='post' action='/collect/{after}'><label for='parcels'>{say('Number of parcels')}</label><input id='parcels' name='parcels' type='number' min='1' max='10' value='1'><fieldset><legend>Size of the largest</legend>{sizes}</fieldset><button>{say('Next')}</button></form>")
    if step == "when":
        slots = "".join(f"<label class='choice'><input type='radio' name='slot' value='{slot}' required{'' if free else ' disabled'}>{slot}{'' if free else ' (full)'}</label>" for slot, free in SLOTS.items())
        return "Collection time", frame(f"Step {order.index(step) + 1} of 3", "When can we collect?", f"<form method='post' action='/collect/{after}'>{carried(given)}<fieldset><legend>Day and time</legend>{slots}</fieldset><button>{say('Next')}</button></form>")
    if step == "who":
        return "Your details", frame(f"Step {order.index(step) + 1} of 3", "Who do we ask for?", f"<form method='post' action='/collect/{after}'>{carried(given)}<label for='name'>Name</label><input id='name' name='name' required><label for='email'>Email</label><input id='email' name='email' type='email' required><button>{say('Next')}</button></form>")
    if step == "check":
        rows = "".join(f"<dt>{label}</dt><dd>{escape(given.get(name, ''))}</dd>" for name, label in [("parcels", "Parcels"), ("size", "Largest"), ("slot", "Collection"), ("name", "Name"), ("email", "Email")])
        return "Check and book", frame("Check", "Is this right?", f"<dl>{rows}</dl><form method='post' action='/collect/done'>{carried(given)}<button>{say('Confirm booking')}</button></form><p class='hint'>Nothing is booked until you confirm.</p>")
    if step == "done" and SLOTS.get(given.get("slot", "")):
        BOOKINGS.append({"reference": f"CL-{4471 + len(BOOKINGS)}", **given})
        booked = BOOKINGS[-1]
        return "Booked", frame("Booked", "Collection booked", f"<p>Reference <b>{booked['reference']}</b></p><p>{escape(booked['slot'])}: {escape(booked['parcels'])} parcels, the largest of them {escape(booked['size']).lower()}.</p>")
    return None
