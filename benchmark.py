"""Record both engines. A service failure invalidates the comparison."""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from reviewer import rules, route


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(model, cases_path=Path("cases.json")):
    rows = []
    for case in json.loads(cases_path.read_text()):
        start = time.perf_counter()
        baseline = rules(case["input"])
        mid = time.perf_counter()
        trace = route(case["input"], model)
        rows.append(
            dict(
                name=case["name"],
                rules=baseline,
                model=trace,
                rules_seconds=mid - start,
                model_seconds=time.perf_counter() - mid,
            )
        )
    return dict(
        model=model,
        fixture_sha256=digest(cases_path),
        reviewer_sha256=digest("reviewer.py"),
        rows=rows,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--cases", type=Path, default=Path("cases.json"))
    args = parser.parse_args()
    result = run(args.model, args.cases)
    print(json.dumps(result, indent=2))
    sys.exit(int(any(r["model"]["status"] == "service_error" for r in result["rows"])))
