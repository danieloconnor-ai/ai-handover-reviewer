"""Verify the first author response maps exactly to the public evaluation inputs."""

import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
raw = (root / "author-response.json").read_bytes()
mapping = {
    "R": ("inspection", "ready"),
    "N": ("notice", "delivered"),
    "F": ("payment", "refunded"),
    "P": ("invoice", "paid"),
}
expected = []
for n, row in enumerate(json.loads(raw), 1):
    ids = sorted(row["cite"])
    events = [
        dict(
            id=k,
            site="Fern House",
            room="Green Room",
            minute=719,
            type=mapping[k][0],
            state=mapping[k][1],
        )
        for k in row["available"]
    ]
    expected.append(
        dict(
            name=f"blind-{n:02}",
            group="supported" if ids else "unsupported",
            input=dict(
                site="Fern House",
                room="Green Room",
                cutoff=720,
                message=row["message"],
                events=events,
            ),
            expected=dict(decision="approve" if ids else "refer", evidence=ids),
        )
    )
if json.loads((root / "cases.json").read_bytes()) != expected:
    raise SystemExit("Author response and benchmark fixtures differ")
print("Verified author-response SHA-256", hashlib.sha256(raw).hexdigest())
