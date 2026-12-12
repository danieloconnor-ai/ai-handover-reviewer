"""Remove one evidence check in a disposable copy. Require the named CLI test to fail."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
changes = [
    ('e["minute"] <= case["cutoff"]', "True", "one minute later"),
    ('e["site"] == case["site"]', "True", "other site"),
    ('e["room"] == case["room"]', "True", "other room"),
    ('all(e["state"] == state for e in current)', "True", "queued"),
    (
        'all(e["state"] == state for e in current)',
        'any(e["state"] == state for e in current)',
        "conflicting latest receipts",
    ),
]
for before, after, label in changes:
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for filename in ("test_evidence_boundaries.py", "example.json"):
            shutil.copy(root / filename, folder / filename)
        source = (root / "reviewer.py").read_text()
        if source.count(before) != 1:
            raise SystemExit("Mutation target changed: " + label)
        (folder / "reviewer.py").write_text(source.replace(before, after))
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "test_evidence_boundaries"],
            cwd=folder,
            capture_output=True,
            text=True,
        )
        if (
            result.returncode != 1
            or f"label='{label}'" not in result.stderr
            or "AssertionError" not in result.stderr
        ):
            raise SystemExit("Expected assertion failure missing: " + label)
        print("Caught mutation:", label)
