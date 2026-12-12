"""Read-only reviewer for a single fictional floor reopening decision."""

import argparse
import json
import re
import sys
import urllib.request


def referral():
    return {"decision": "refer", "evidence": []}


LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))
POLICY = """Check every assertion in the customer message. Approve only when all are
supported for this handover's site and room at the cutoff minute. Reopening
requires a ready inspection; notification requires a delivered notice; a refund
requires a refunded payment; invoice payment requires a paid invoice. For each
type use all latest matching events up to the cutoff, rejecting conflicts.
Never infer another room, a guarantee or a different event from an inspection.
Return only {"decision":"approve","evidence":[all supporting IDs]} or
{"decision":"refer","evidence":[]}."""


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


def rules(case):
    validate(case)
    ids = matching_evidence(case, "inspection", "ready")
    message = case["message"].strip().casefold().rstrip(".")
    if ids and message == case["room"].casefold() + " can reopen":
        return {"decision": "approve", "evidence": ids}
    return referral()


def model_trace(case, model, timeout=35):
    validate(case)
    payload = {
        "model": model,
        "system": POLICY,
        "prompt": json.dumps(case),
        "format": "json",
        "stream": False,
        "options": {"temperature": 0},
    }
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with LOCAL.open(req, timeout=timeout) as response:
            raw = json.load(response)["response"]
            if not isinstance(raw, str):
                raise ValueError("invalid model response envelope")
    except (OSError, ValueError, TypeError, KeyError) as error:
        return {
            "status": "service_error",
            "error": type(error).__name__,
            "raw": None,
            "final": referral(),
        }
    return assess(case, raw)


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


def assess(case, raw):
    try:
        verdict = json.loads(raw)
    except ValueError:
        verdict = None
    claims = check_claims(case)
    status = "invalid_output"
    final = referral()
    if verdict == final:
        status = "accepted"
    elif (
        isinstance(verdict, dict)
        and set(verdict) == {"decision", "evidence"}
        and verdict["decision"] == "approve"
    ):
        ids = verdict["evidence"]
        if isinstance(ids, list) and ids and all(isinstance(i, str) for i in ids):
            if not all(claim["evidence"] for claim in claims):
                status = "claim_block"
            elif sorted(ids) == sorted(
                {i for claim in claims for i in claim["evidence"]}
            ):
                status = "accepted"
                final = {"decision": "approve", "evidence": sorted(ids)}
            else:
                status = "citation_block"
    return {"status": status, "raw": raw, "final": final, "claims": claims}


def review(case, model=None, timeout=35):
    if model is None:
        return rules(case)
    trace = model_trace(case, model, timeout)
    if trace["status"] == "accepted":
        return trace["final"]
    return {**trace["final"], "reason": trace.get("error", trace["status"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=argparse.FileType("r"))
    parser.add_argument("--model", help="local Ollama model; omit for rules")
    args = parser.parse_args()
    try:
        print(json.dumps(review(json.load(args.file), args.model)))
    except (KeyError, ValueError, TypeError) as error:
        sys.exit("Invalid handover input: " + str(error))
