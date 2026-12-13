"""Read-only reviewer for a single fictional floor reopening decision."""

import argparse
import http.client
import json
import re
import sys
import urllib.request


def referral():
    return {"decision": "refer", "evidence": []}


LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))
DEFAULT_MODEL = "qwen2.5:1.5b"
POLICY = """Classify each supplied clause in order. Labels: reopen (the named room may open now),
notify (customer received a notification), refund (fee refunded), paid (invoice paid),
unknown (any other meaning, extra promise, negation or ambiguity). Return a JSON
object with a single key labels, an array of strings. Do not add or drop clauses."""


def unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def validate(case):
    for key in ("site", "room", "message"):
        if not isinstance(case[key], str) or not case[key].strip():
            raise ValueError("invalid " + key)
    if type(case["cutoff"]) is not int or not isinstance(case["events"], list):
        raise ValueError("invalid cutoff or events")
    ids = set()
    for event in case["events"]:
        for key in ("id", "site", "room", "type", "state"):
            if not isinstance(event[key], str) or not event[key].strip():
                raise ValueError("invalid event " + key)
        if type(event["minute"]) is not int or event["id"] in ids:
            raise ValueError("invalid minute or duplicate ID")
        ids.add(event["id"])


def matching_evidence(case, kind, state):
    events = [
        e
        for e in case["events"]
        if e["site"] == case["site"]
        and e["room"] == case["room"]
        and e["type"] == kind
        and e["minute"] <= case["cutoff"]
    ]
    latest = max((e["minute"] for e in events), default=None)
    current = [e for e in events if e["minute"] == latest]
    if current and all(e["state"] == state for e in current):
        return sorted(e["id"] for e in current)
    return []


def request_labels(room, clauses, model, timeout):
    payload = {
        "model": model,
        "system": POLICY,
        "prompt": json.dumps({"room": room, "clauses": clauses}),
        "format": "json",
        "stream": False,
        "options": {"temperature": 0},
    }
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with LOCAL.open(req, timeout=timeout) as response:
        raw = json.load(response, object_pairs_hook=unique_fields)["response"]
        if not isinstance(raw, str):
            raise ValueError("invalid model response envelope")
        return raw


def check_claims(case):
    room = case["room"].casefold()
    phrases = {
        f"{room} can reopen": ("inspection", "ready"),
        f"{room} is ready to reopen": ("inspection", "ready"),
        f"the {room} is ready to reopen": ("inspection", "ready"),
        f"visitors may use the {room} again": ("inspection", "ready"),
        "the customer has been notified": ("notice", "delivered"),
        "the customer was notified": ("notice", "delivered"),
        "the fee was refunded": ("payment", "refunded"),
        "the invoice has been paid": ("invoice", "paid"),
        "the invoice was paid": ("invoice", "paid"),
    }
    message = case["message"].strip().removesuffix(".")
    parts = re.split(r"\s+and\s+|[.;]", message, flags=re.IGNORECASE)
    claims = []
    for part in parts:
        text = part.strip()
        requirement = phrases.get(text.casefold())
        ids = matching_evidence(case, *requirement) if requirement else []
        claims.append(
            {
                "text": text,
                "requires": list(requirement) if requirement else None,
                "evidence": ids,
            }
        )
    return claims


def combined(claims):
    if not all(c["evidence"] for c in claims):
        return referral()
    return {
        "decision": "approve",
        "evidence": sorted({i for c in claims for i in c["evidence"]}),
    }


def rules(case):
    validate(case)
    return combined(check_claims(case))


def fallback_intents(room):
    room = re.escape(room.casefold())
    return {
        "reopen": (
            rf"(?:the )?{room} (?:may now reopen|is cleared to reopen|is cleared for reopening)",
            ("inspection", "ready"),
        ),
        "notify": (
            r"(?:the )?(?:customer|client) (?:received the notification|has received the notice)",
            ("notice", "delivered"),
        ),
        "refund": (
            r"(?:the )?(?:fee|charge) (?:has been refunded|was reimbursed)",
            ("payment", "refunded"),
        ),
        "paid": (
            r"(?:the )?invoice (?:has been settled|was settled)",
            ("invoice", "paid"),
        ),
    }


def route(case, model=DEFAULT_MODEL, timeout=35, *, replay=False, raw=None):
    validate(case)
    claims = check_claims(case)
    unknown = [c for c in claims if c["requires"] is None]
    trace = {
        "status": "rules",
        "called": False,
        "raw": None,
        "claims": claims,
        "final": combined(claims),
    }
    if (
        not model
        or not unknown
        or any(c["requires"] and not c["evidence"] for c in claims)
    ):
        return trace
    trace["called"] = True
    try:
        if not replay:
            raw = request_labels(
                case["room"], [c["text"] for c in unknown], model, timeout
            )
        trace["raw"] = raw
        labels = json.loads(raw, object_pairs_hook=unique_fields)
        if not isinstance(labels, dict) or set(labels) != {"labels"}:
            raise ValueError("invalid label schema")
        labels = labels["labels"]
        if (
            not isinstance(labels, list)
            or len(labels) != len(unknown)
            or not all(isinstance(x, str) for x in labels)
        ):
            raise ValueError("invalid label count")
    except (
        OSError,
        KeyError,
        ValueError,
        TypeError,
        RecursionError,
        http.client.HTTPException,
    ) as error:
        trace["status"] = "service_error" if trace["raw"] is None else "invalid_output"
        trace["error"] = type(error).__name__
        return trace
    intents = fallback_intents(case["room"])
    for claim, label in zip(unknown, labels):
        spec = intents.get(label)
        claim["proposed_label"] = label
        if spec and re.fullmatch(spec[0], claim["text"].casefold()):
            claim["requires"] = list(spec[1])
            claim["evidence"] = matching_evidence(case, *spec[1])
    trace["final"] = combined(claims)
    trace["status"] = "fallback"
    return trace


def review(case, model=DEFAULT_MODEL, timeout=35):
    trace = route(case, model, timeout)
    if trace["status"] in {"invalid_output", "service_error"}:
        return {**trace["final"], "reason": trace["error"]}
    return trace["final"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=argparse.FileType("r"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--model", default=DEFAULT_MODEL, help="local Ollama fallback model"
    )
    mode.add_argument(
        "--rules-only", action="store_true", help="disable model fallback"
    )
    args = parser.parse_args()
    try:
        print(
            json.dumps(
                review(
                    json.load(args.file, object_pairs_hook=unique_fields),
                    None if args.rules_only else args.model,
                )
            )
        )
    except (KeyError, ValueError, TypeError) as error:
        sys.exit("Invalid handover input: " + str(error))
