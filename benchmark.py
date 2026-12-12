"""Run the fixed comparison. Only fictional inputs reach the model."""

import argparse
import hashlib
import json
import time
from pathlib import Path
from reviewer import review

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    fixture = Path("cases.json").read_bytes()
    results = []
    for case in json.loads(fixture):
        for engine in ("rules", args.model):
            start = time.monotonic()
            actual = review(case["input"], None if engine == "rules" else engine)
            results.append(
                {
                    "case": case["name"],
                    "engine": engine,
                    "expected": case["expected"],
                    "actual": actual,
                    "seconds": round(time.monotonic() - start, 4),
                }
            )
    print(
        json.dumps(
            {"fixture_sha256": hashlib.sha256(fixture).hexdigest(), "results": results},
            indent=2,
        )
    )
