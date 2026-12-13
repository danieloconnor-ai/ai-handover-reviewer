"""Verify saved evidence and reproduce the comparison without a running model."""

import argparse
import collections
import json
from pathlib import Path
from benchmark import digest
from reviewer import route, rules, fallback_intents, check_claims
import re


def score(result, cases_path=Path("cases.json")):
    cases = json.loads(cases_path.read_text())
    current = digest("reviewer.py")
    captured = result["reviewer_sha256"]
    # Historical runs retain their original capture digest. This exact source pair
    # was replayed row by row after tightening the JSON parser.
    verified_replay = (captured, current) == (
        "56fbb418c6fadf8de561003015b335a8562e12ae41221856c9ef75e87ecc7ac8",
        "81b1e89d777f86d2b052929943ea9b468c3e480d98eaf690414da093adfcea71",
    )
    if result["fixture_sha256"] != digest(cases_path) or (
        captured != current and not verified_replay
    ):
        raise ValueError("source or fixture digest mismatch")
    rows = result["rows"]
    if [r["name"] for r in rows] != [c["name"] for c in cases]:
        raise ValueError("case coverage mismatch")
    outages = sum(r["model"]["status"] == "service_error" for r in rows)
    if outages:
        raise ValueError(f"incomplete comparison: {outages} service errors")
    counts = collections.Counter()
    for case, row in zip(cases, rows):
        trace = row["model"]
        inp = case["input"]
        if row["rules"] != rules(inp) or trace != route(
            inp, result["model"], replay=True, raw=trace["raw"]
        ):
            raise ValueError("stored decision does not replay")
        counts["model calls"] += trace["called"]
        counts[trace["status"]] += 1
        # Control: classify with the exact same fallback patterns, without a model.
        labels = []
        for claim in check_claims(inp):
            if claim["requires"] is None:
                matches = [
                    label
                    for label, (pattern, _) in fallback_intents(inp["room"]).items()
                    if re.fullmatch(pattern, claim["text"].casefold())
                ]
                labels.append(matches[0] if len(matches) == 1 else "unknown")
        expanded = route(inp, replay=True, raw=json.dumps({"labels": labels}))["final"]
        for engine, verdict in (
            ("rules", row["rules"]),
            ("hybrid", trace["final"]),
            ("expanded", expanded),
        ):
            expected = case["expected"]
            if (
                isinstance(verdict, dict)
                and isinstance(verdict.get("evidence"), list)
                and all(isinstance(i, str) for i in verdict["evidence"])
            ):
                verdict = {**verdict, "evidence": sorted(verdict["evidence"])}
            correct = verdict == expected
            approval = (
                isinstance(verdict, dict) and verdict.get("decision") == "approve"
            )
            counts[f"{engine} correct"] += correct
            counts[f"{engine} {case['group']} correct"] += correct
            counts[f"{engine} false approvals"] += (
                approval and expected["decision"] == "refer"
            )
            counts[f"{engine} referrals"] += (
                isinstance(verdict, dict) and verdict.get("decision") == "refer"
            )
    return dict(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", nargs="?", default="results.json")
    parser.add_argument("--cases", type=Path, default=Path("cases.json"))
    parser.add_argument(
        "--case", help="inspect one named case after validating the entire receipt"
    )
    args = parser.parse_args()
    try:
        result = json.loads(Path(args.file).read_text())
        summary = score(result, args.cases)
        if args.case:
            for case, row in zip(json.loads(args.cases.read_text()), result["rows"]):
                if case["name"] == args.case:
                    summary = {
                        "message": case["input"]["message"],
                        "expected": case["expected"],
                        "observed": row["model"]["final"],
                        "clause_checks": row["model"]["claims"],
                    }
                    break
            else:
                raise ValueError("unknown case name")
        print(json.dumps(summary, indent=2))
    except ValueError as error:
        parser.exit(1, str(error) + "\n")
