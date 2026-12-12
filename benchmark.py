"""Record both engines. A service failure invalidates the comparison."""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from reviewer import rules, model_trace


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(model):
    rows = []
    for case in json.loads(Path("cases.json").read_text()):
        start = time.perf_counter()
        baseline = rules(case["input"])
        mid = time.perf_counter()
        trace = model_trace(case["input"], model)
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
        fixture_sha256=digest("cases.json"),
        reviewer_sha256=digest("reviewer.py"),
        rows=rows,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    result = run(parser.parse_args().model)
    print(json.dumps(result, indent=2))
    sys.exit(int(any(r["model"]["status"] == "service_error" for r in result["rows"])))
