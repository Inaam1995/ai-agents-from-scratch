"""The small open model as the judge of thirty answers, tested against the hand labels.

Run after score.py (the model starts by itself, and this takes about four minutes):
    docker compose run --rm examples python L8-evals/judge_local.py
It saves judge_local.json for the video.
"""
import json
import os
import urllib.request

from grade import FORM, RUBRIC, agreement, answers, case, here, tickets

MODEL_URL = os.environ.get("LOCAL_MODEL_URL", "http://localhost:8080")


def ask(path, body):
    request = urllib.request.Request(MODEL_URL + path, json.dumps(body).encode(), {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(request))


# This small model does not always stop writing, so its reason gets a limit.
form = {**FORM, "properties": {**FORM["properties"], "reason": {"type": "string", "maxLength": 160}}}
judged = []
for ticket, given in zip(tickets, answers):
    text = ask("/apply-template", {"messages": [{"role": "system", "content": RUBRIC}, {"role": "user", "content": case(ticket, given)}]})["prompt"]
    said = json.loads(ask("/completion", {"prompt": text, "json_schema": form, "n_predict": 120, "temperature": 0, "cache_prompt": False})["content"])
    judged.append({"id": ticket["id"], **said})

result = {"model": "SmolLM2-360M-Instruct", "judged": judged, **agreement(judged)}
(here / "judge_local.json").write_text(json.dumps(result, indent=2) + "\n")
print(f"The small model called {result['called_right']} of {result['of']} verdicts right. By the labels, {result['really_right']} are.")
print(f"It agrees with the labels on {result['agrees']} of {result['of']}.")

assert len(judged) == len(tickets)
