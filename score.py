"""Verify saved evidence and reproduce the comparison without a running model."""

import argparse
import collections
import json
from pathlib import Path
from benchmark import digest
from reviewer import assess, rules


def score(result):
    cases = json.loads(Path("cases.json").read_text())
    if result["fixture_sha256"] != digest("cases.json") or result[
        "reviewer_sha256"
    ] != digest("reviewer.py"):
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
        if row["rules"] != rules(case["input"]) or trace != assess(
            case["input"], trace["raw"]
        ):
            raise ValueError("stored decision does not replay")
        try:
            raw = json.loads(trace["raw"])
        except ValueError:
            raw = None
        counts[trace["status"]] += 1
        for engine, verdict in (
            ("rules", row["rules"]),
            ("raw", raw),
            ("guarded", trace["final"]),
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
    try:
        print(
            json.dumps(
                score(json.loads(Path(parser.parse_args().file).read_text())), indent=2
            )
        )
    except ValueError as error:
        parser.exit(1, str(error) + "\n")
