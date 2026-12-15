"""What a language model does at each step: score every token it knows, then pick one.

A small open model that runs on a laptop will show its scores. This asks it for them and
saves next_token.json, the numbers the video's diagram is drawn from.

Run (the model starts by itself):
    docker compose run --rm examples python L1-what-an-llm-does/next_token.py
"""
import json
import math
import os
import urllib.request
from pathlib import Path

MODEL_URL = os.environ.get("LOCAL_MODEL_URL", "http://localhost:8080")
here = Path(__file__).parent
email = (here / "email.txt").read_text()


def ask(path, body=None):
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(MODEL_URL + path, data, {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(request))


def predict(text, tokens=1, **how_to_pick):
    """Continue the text. For each new token: the one picked, and the five likeliest with their chances."""
    reply = ask("/completion", {"prompt": text, "n_predict": tokens, "n_probs": 5, "cache_prompt": False, **how_to_pick})
    return [
        {
            "picked": step["token"],
            "top": [{"token": t["token"], "percent": round(math.exp(t["logprob"]) * 100, 1)} for t in step["top_logprobs"]],
        }
        for step in reply["completion_probabilities"]
    ]


# Pick by rolling dice weighted by the scores. The seed makes a rerun roll the same dice.
dice = {"temperature": 1.0, "top_k": 0, "top_p": 1.0, "min_p": 0.0, "seed": 3}
likeliest = {"temperature": 0}

model = ask("/v1/models")["data"][0]
sentence = "It still hasn't arrived, and nobody has answered my last two emails."
opening = "Dear Dana,\n\nI am very sorry that your"
with_email = email + "\nReply from the shop:\n\n"
shipped = "Dear Dana,\n\nYour order #1042 was shipped on"
invented = predict(with_email + shipped, tokens=12, **likeliest)

result = {
    "model": {"name": "SmolLM2-360M-Instruct", "parameters": model["meta"]["n_params"], "vocabulary": model["meta"]["n_vocab"]},
    # 1. Text becomes tokens, and each token is a number.
    "sentence": sentence,
    "tokens": ask("/tokenize", {"content": sentence, "with_pieces": True})["tokens"],
    "email_tokens": len(ask("/tokenize", {"content": email})["tokens"]),
    # 2. The same opening words, scored without the email and then with it in front.
    "opening": opening,
    "without_email": predict(opening, **dice)[0]["top"],
    # 3. With the email: nine tokens, one at a time.
    "with_email": predict(with_email + opening, tokens=9, **dice),
    # 4. The token that means "I am done", which ends a reply.
    "end_token": ask("/props")["eos_token"],
    # 5. A fact the model cannot know. It writes a date anyway.
    "invented": {"opening": shipped, "text": "".join(step["picked"] for step in invented).split(".")[0] + ".", "top": invented[0]["top"]},
}

(here / "next_token.json").write_text(json.dumps(result, indent=2) + "\n")
print(opening + "".join(step["picked"] for step in result["with_email"]))
print("without the email:", result["without_email"])
print("with the email:   ", result["with_email"][0]["top"])
print("invented:         ", shipped + result["invented"]["text"])

# The point of the episode, checked on every run: the email changes what comes next.
assert result["without_email"][0]["token"] != result["with_email"][0]["top"][0]["token"]
assert all(len(step["top"]) == 5 for step in result["with_email"])
