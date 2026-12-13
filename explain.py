"""Explain a handover decision to the operator."""

import argparse
import json
import sys

from reviewer import DEFAULT_MODEL, route, unique_fields


RECORD_NEEDED = {
    ("inspection", "ready"): "an inspection marking the room ready",
    ("notice", "delivered"): "a record that the customer notification was delivered",
    ("payment", "refunded"): "a record that the fee was refunded",
    ("invoice", "paid"): "a record that the invoice was paid",
}


def explain(trace):
    if trace["final"]["decision"] == "approve":
        return "Ready to send. Supporting records: " + ", ".join(trace["final"]["evidence"])
    lines = ["Hold for a supervisor."]
    for claim in trace["claims"]:
        if claim["evidence"]:
            continue
        required = claim["requires"]
        reason = ("Needs " + RECORD_NEEDED[tuple(required)]
                  if required else "The reviewer could not verify this wording")
        lines.append(f'{claim["text"]!r}: {reason}.')
    return "\n".join(lines)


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
        case = json.load(args.file, object_pairs_hook=unique_fields)
        model = None if args.rules_only else args.model
        print(explain(route(case, model)))
    except (KeyError, ValueError, TypeError) as error:
        sys.exit("Invalid handover input: " + str(error))
