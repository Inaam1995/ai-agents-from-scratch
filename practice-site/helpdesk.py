"""Oak & Wick's help desk and staff page, for episode 38.

/helpdesk/              the tickets customers have written
/helpdesk/tickets       (POST, JSON) a new ticket. The help desk then calls the web address registered
                        for new tickets, a webhook, with the ticket, signed with the shared secret the way
                        GitHub signs its webhooks: an HMAC-SHA256 of the body in X-Signature-256
/helpdesk/webhook       (POST, JSON) registers that address and secret, as a help desk's settings would
/helpdesk/redeliver     (POST, JSON) sends a ticket's delivery again, with the same delivery id
/helpdesk/deliveries    every delivery and what the address answered, as JSON
/staff/                 the staff page: alarms raised by programs that nobody watches
/staff/alarms           (POST, JSON) raises one; (GET) the alarms, as JSON
/staff/reports          (POST, JSON) puts up a report, a title and its HTML, for episode 44's weekly job
/staff/reports/<n>      the report itself
"""
import hashlib
import hmac
import json
import threading
import time
import urllib.request
import uuid
from html import escape

TICKETS, DELIVERIES, ALARMS, REPORTS = [], [], [], []
HOOK = {"url": "", "secret": ""}


def new_ticket(fields):
    ticket = {"id": f"T-{1001 + len(TICKETS)}", **{key: fields[key] for key in ("from", "date", "subject", "body")}}
    TICKETS.append(ticket)
    if HOOK["url"]:  # sent in the background, so that the customer's page does not wait for it
        threading.Thread(target=deliver, args=(ticket, uuid.uuid4().hex)).start()
    return ticket


def deliver(ticket, delivery):
    body = json.dumps({"event": "ticket.created", "ticket": ticket}).encode()
    signature = "sha256=" + hmac.new(HOOK["secret"].encode(), body, hashlib.sha256).hexdigest()
    headers = {"content-type": "application/json", "X-Signature-256": signature, "X-Delivery": delivery}
    try:
        with urllib.request.urlopen(urllib.request.Request(HOOK["url"], body, headers), timeout=10) as answer:
            status, said = answer.status, json.load(answer)
    except Exception as error:  # the address is down or slow: the delivery is marked failed, to send again later
        status, said = None, str(error)
    DELIVERIES.append({"ticket": ticket["id"], "delivery": delivery, "status": status, "answer": said})


def redeliver(ticket_id):
    first = next(one for one in DELIVERIES if one["ticket"] == ticket_id)
    deliver(next(ticket for ticket in TICKETS if ticket["id"] == ticket_id), first["delivery"])
    return DELIVERIES[-1]


def raise_alarm(text):
    ALARMS.append({"at": time.strftime("%H:%M:%S"), "text": text})
    return ALARMS[-1]


def report_page(number):
    """The title and body of report number n, or None."""
    return (REPORTS[int(number) - 1]["title"], REPORTS[int(number) - 1]["html"]) if number.isdigit() and 0 < int(number) <= len(REPORTS) else None


def desk_page():
    rows = "".join(f"<tr><td>{t['id']}</td><td>{escape(t['from'])}</td><td>{escape(t['subject'])}</td></tr>" for t in TICKETS)
    return "Help desk · Oak & Wick", f"""
<header><h1>Oak &amp; Wick</h1><span>Help desk</span></header>
<main><h2>Tickets</h2><p>{len(TICKETS)} tickets</p><table><tr><th>Ticket</th><th>From</th><th>Subject</th></tr>{rows}</table></main>"""


def staff_page():
    rows = "".join(f"<li role='alert'>{alarm['at']} {escape(alarm['text'])}</li>" for alarm in ALARMS) or "<li>No alarms.</li>"
    reports = "".join(f"<li>{report['at']} <a href='/staff/reports/{n}'>{escape(report['title'])}</a></li>" for n, report in enumerate(REPORTS, start=1)) or "<li>No reports.</li>"
    return "Staff · Oak & Wick", f"""
<header><h1>Oak &amp; Wick</h1><span>Staff</span></header>
<main><h2>Alarms</h2><ul>{rows}</ul><h2>Reports</h2><ul>{reports}</ul></main>"""


def helpdesk_post(rest, body):
    """The status and JSON reply for a POST under /helpdesk/ or /staff/, or None for an address that is not there."""
    if rest == "tickets":
        return 201, new_ticket(body)
    if rest == "webhook":
        HOOK.update(url=body["url"], secret=body["secret"])
        return 200, {"url": HOOK["url"]}
    if rest == "redeliver":
        return 200, redeliver(body["ticket"])
    if rest == "alarms":
        return 201, raise_alarm(body["text"])
    if rest == "reports":
        REPORTS.append({"at": time.strftime("%H:%M:%S"), "title": body["title"], "html": body["html"]})
        return 201, {"number": len(REPORTS)}
    return None


if __name__ == "__main__":  # with no address registered a ticket is kept and nothing is sent; an alarm shows on the staff page
    assert helpdesk_post("tickets", {"from": "A", "date": "1 May", "subject": "S", "body": "B"}) == (201, TICKETS[0]) and TICKETS[0]["id"] == "T-1001" and not DELIVERIES
    assert helpdesk_post("alarms", {"text": "x"})[0] == 201 and "role='alert'" in staff_page()[1] and helpdesk_post("nowhere", {}) is None
    assert helpdesk_post("reports", {"title": "Week", "html": "<p>r</p>"}) == (201, {"number": 1}) and report_page("1") == ("Week", "<p>r</p>") and report_page("2") is None and "/staff/reports/1" in staff_page()[1]
    print("The help desk checks out.")
