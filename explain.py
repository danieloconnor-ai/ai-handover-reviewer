"""Explain a handover decision to the operator."""

import argparse
import json
import sys

from reviewer import DEFAULT_MODEL, matching_evidence, route, unique_fields


RECORD_NEEDED = {
    ("inspection", "ready"): "an inspection marking the room ready",
    ("notice", "delivered"): "a record that the customer notification was delivered",
    ("payment", "refunded"): "a record that the fee was refunded",
    ("invoice", "paid"): "a record that the invoice was paid",
}


def explain(trace, case=None):
    if trace["final"]["decision"] == "approve":
        lines = ["Ready to send."]
        for claim in trace["claims"]:
            records = ", ".join(claim["evidence"])
            lines.append(f'“{claim["text"]}” — {records}')
        return "\n".join(lines)
    lines = ["Hold for a supervisor."]
    for claim in trace["claims"]:
        if claim["evidence"]:
            continue
        text = claim["text"]
        required = claim["requires"]
        if not text:
            lines.append("Part of the draft is empty. Check the punctuation and any unfinished sentence.")
            continue
        if required:
            reason = "Needs " + RECORD_NEEDED.get(tuple(required), "a matching job record")
            if case is not None and tuple(required) == ("notice", "delivered"):
                queued = matching_evidence(case, "notice", "queued")
                if queued:
                    reason = "The notification is still queued (" + ", ".join(queued) + ")"
        elif trace["status"] == "service_error":
            reason = "The local AI check was unavailable. Please check this statement manually"
        elif trace["status"] == "invalid_output":
            reason = "The local AI returned an unusable answer. Please check this statement manually"
        else:
            reason = "The reviewer could not verify this wording"
        lines.append(f'“{text}” — {reason}.')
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
        print(explain(route(case, model), case))
    except (KeyError, ValueError, TypeError) as error:
        sys.exit("Invalid handover input: " + str(error))
