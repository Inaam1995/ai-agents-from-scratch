"""Episode 35's portal: the supplier's portal again, after it added a one-time code and sessions that end.

/portal-4/         sign in with the email and the password, as before, then
/portal-4/code     type the six-digit code from the authenticator. A session then lasts 8 hours.
/authenticator/    the authenticator, played by the practice site: the code a person's phone would show.
POST /portal-4/clock with hours=N moves the portal's clock on, so that a session can end in a moment.

The code is RFC 6238's time-based one-time password: HMAC-SHA1 over the number of 30-second steps
since 1970, cut to six digits. The secret is made up, and is shared by the portal and the "phone".
"""
import hashlib
import hmac
import secrets
import struct
import time

SECRET = b"oak-and-wick-practice-only"
HOURS = 8  # how long a session lasts
SESSIONS, PENDING, CLOCK = {}, set(), {"hours": 0}  # session -> when it ends; who passed the password; the clock's move


def now():
    return time.time() + 3600 * CLOCK["hours"]


def code(at=None, step=30):
    counter = int((time.time() if at is None else at) // step)
    digest = hmac.new(SECRET, struct.pack(">Q", counter), hashlib.sha1).digest()
    start = digest[-1] & 0x0F
    return f"{(struct.unpack('>I', digest[start:start + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"


def code_ok(given):
    """This step's code or the last one's, for a person who types it as it changes."""
    return given in (code(), code(time.time() - 30))


def start_pending():
    token = secrets.token_hex(8)
    PENDING.add(token)
    return token


def start_session(pending):
    PENDING.discard(pending)
    token = secrets.token_hex(16)
    SESSIONS[token] = now() + 3600 * HOURS
    return token


def valid(token):
    return token in SESSIONS and SESSIONS[token] > now()


def code_page(wrong=False):
    alert = "<p role='alert'>That code is not right. Codes change every 30 seconds.</p>" if wrong else ""
    return "Your code · Brightside Lighting", f"""
<header><h1>Brightside Lighting</h1><span>Customer portal</span></header>
<main>
  <h2>Enter the code from your authenticator</h2>{alert}
  <form method="post" action="/portal-4/code">
    <label for="code">Six-digit code</label><input id="code" name="code" inputmode="numeric" autocomplete="one-time-code">
    <div><button>Continue</button></div>
  </form>
  <p class="hint">Practice site. The code is on /authenticator/, as it would be on your phone.</p>
</main>"""


def authenticator_page():
    left = 30 - int(time.time()) % 30
    return "Authenticator", f"<main><h2>Brightside Lighting</h2><p style='font:700 44px monospace;letter-spacing:6px' id='code'>{code()}</p><p class='hint'>Changes in {left} seconds.</p></main>"


if __name__ == "__main__":
    # RFC 6238's own test vector for SHA-1, at 59 seconds, with its 20-byte secret: 94287082, of which six digits.
    SECRET, kept = b"12345678901234567890", SECRET
    assert code(59) == "287082"
    SECRET = kept
    pending = start_pending()
    token = start_session(pending)
    assert valid(token) and pending not in PENDING
    CLOCK["hours"] = HOURS + 1
    assert not valid(token)
    print("ok")
