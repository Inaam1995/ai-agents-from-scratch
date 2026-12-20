"""Get a filled form out of a model instead of prose, by allowing only the tokens that fit.

A small open model reads a supplier's invoice. Left alone it answers with a letter. Given the
form as a JSON schema, its server rules out, at every step, each token that would break the
form. This shows both, token by token, and then fills in the form for five invoices.

Run (the model starts by itself):
    docker compose run --rm examples python L4-structured-output/fill_local.py
It saves fill_local.json, the numbers the video's pictures are drawn from, and fill_local.csv.
"""
import json
import math
import os
import re
import urllib.request
from pathlib import Path

from check import adds_up, differs, write_rows

MODEL_URL = os.environ.get("LOCAL_MODEL_URL", "http://localhost:8080")
here = Path(__file__).parent
form = json.loads((here / "form.json").read_text())  # the form, as a JSON schema
invoices = json.loads((here.parent / "shop" / "invoices.json").read_text())

ROLE = "You copy the details of a supplier's invoice into a form."
TASK = "\n\nFill in the form for this invoice."


def ask(path, body):
    request = urllib.request.Request(MODEL_URL + path, json.dumps(body).encode(), {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(request))


def messages(email):
    return [{"role": "system", "content": ROLE}, {"role": "user", "content": email + TASK}]


def percent(candidates, chance):
    return [{"token": c["token"], "percent": round(chance(c) * 100, 1)} for c in candidates]


# 1. The first invoice, with no form: the model writes what it likes.
text = ask("/apply-template", {"messages": messages(invoices[0]["email"])})["prompt"]
free = ask("/completion", {"prompt": text, "n_predict": 40, "temperature": 0, "cache_prompt": False})["content"]
print("Left alone it writes:", free.split("\n")[0], "...")

# 2. The same invoice, with the form. Each new token is picked by rolling dice weighted by the
# scores, as in episode 1, and the seed makes a rerun roll the same dice. Asked twice, the
# server tells us what the model wanted at each step, and the list it picked from. llama.cpp
# applies the form only when its first draw breaks it, so that list shows the form at work only
# at such a step. Where the first draw fitted, it is the model's own list (README).
dice = {"prompt": text, "json_schema": form, "n_predict": 34, "n_probs": 5, "seed": 1, "temperature": 1.0, "top_k": 0, "top_p": 1.0, "min_p": 0.0, "cache_prompt": False}
wanted = ask("/completion", dice)["completion_probabilities"]
allowed = ask("/completion", {**dice, "post_sampling_probs": True})["completion_probabilities"]
steps = [
    {
        "picked": w["token"],
        "wanted": percent(w["top_logprobs"], lambda c: math.exp(c["logprob"])),
        "allowed": percent(a["top_probs"], lambda c: c["prob"]),
    }
    for w, a in zip(wanted, allowed)
]
for step in steps:
    step["blocked"] = step["wanted"][0]["token"] != step["allowed"][0]["token"]  # its first wish was ruled out
blocked = [step for step in steps if step["blocked"]]
print(f"With the form, {len(blocked)} of its first {len(steps)} tokens were not the one it wanted most:")
for step in blocked:
    print(f"   wanted {step['wanted'][0]['token']!r} ({step['wanted'][0]['percent']}%), wrote {step['picked']!r}")

# 3. All five invoices through the form, each time with the likeliest token that fits.
filled = []
for invoice in invoices:
    schema = {"type": "json_schema", "schema": form}
    reply = ask("/v1/chat/completions", {"messages": messages(invoice["email"]), "response_format": schema, "temperature": 0, "max_tokens": 600, "cache_prompt": False})
    answer = json.loads(reply["choices"][0]["message"]["content"])
    filled.append({"id": invoice["id"], "form": answer, "adds_up": adds_up(answer), "wrong": differs(answer, invoice["truth"])})
    print(f"{invoice['id']}: a valid form. Adds up: {filled[-1]['adds_up']}. Not what the invoice says: {filled[-1]['wrong'] or 'nothing'}")

write_rows([f["form"] for f in filled], here / "fill_local.csv")
result = {"model": "SmolLM2-360M-Instruct", "task": ROLE + TASK, "free": free, "seed": dice["seed"], "steps": steps, "filled": filled}
(here / "fill_local.json").write_text(json.dumps(result, indent=2) + "\n")

# The point of the episode, checked on every run. Every answer that finished fits the form: it
# has exactly its fields, a date in its pattern, and no more lines than it allows. (An answer cut
# off at max_tokens would not be valid JSON, and json.loads above would stop the run.) And the
# form overruled the model at least once.
for f in filled:
    assert set(f["form"]) == set(form["required"]) and len(f["form"]["items"]) <= form["properties"]["items"]["maxItems"]
    assert re.fullmatch(form["properties"]["date"]["pattern"], f["form"]["date"])
assert blocked and not free.lstrip().startswith("{")
