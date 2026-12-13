"""Exercise the Rust CLI and Python reference against the frozen public receipts."""

import json
import subprocess
from pathlib import Path
from parser_regressions import check
from reviewer import route
from score import score


def rust(case, flags):
    process = subprocess.run(
        ["rust/target/debug/handover-reviewer", "-", *flags],
        input=json.dumps(case),
        text=True,
        capture_output=True,
        check=True,
    )
    result = json.loads(process.stdout)
    return {key: result[key] for key in ("decision", "evidence")}


def compare(folder):
    fixtures = folder / "cases.json"
    cases = json.loads(fixtures.read_text())
    receipt = json.loads((folder / "results.json").read_text())
    score(receipt, fixtures)
    for mode in ("rules", "fallback"):
        correct = false_approvals = 0
        for case, row in zip(cases, receipt["rows"], strict=True):
            raw = row["model"]["raw"]
            use_model = mode == "fallback"
            flags = ["--replay", raw or "null"] if use_model else ["--rules-only"]
            py = route(
                case["input"],
                receipt["model"] if use_model else None,
                replay=True,
                raw=raw,
            )["final"]
            actual = rust(case["input"], flags)
            if actual != py:
                raise ValueError(f"{case['name']} ({mode}): Rust {actual}, Python {py}")
            correct += actual == case["expected"]
            false_approvals += (
                actual["decision"] == "approve"
                and case["expected"]["decision"] == "refer"
            )
        print(
            f"{fixtures} {mode}: matched {len(cases)}/{len(cases)}, "
            f"correct {correct}/{len(cases)}, false approvals {false_approvals}"
        )


if __name__ == "__main__":
    subprocess.run(
        ["cargo", "build", "--locked", "--manifest-path", "rust/Cargo.toml"], check=True
    )
    for folder in (Path("."), Path("challenge")):
        compare(folder)
    check()
