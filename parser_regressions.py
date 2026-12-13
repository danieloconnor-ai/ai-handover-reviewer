"""Run after building Rust. Check both real CLIs and the saved-label boundary."""

import json
import subprocess
import sys
from pathlib import Path

from reviewer import route


def check():
    case = json.loads(Path("example.json").read_text())
    doc = json.dumps(case)
    commands = [
        [sys.executable, "reviewer.py", "/dev/stdin", "--rules-only"],
        ["rust/target/debug/handover-reviewer", "-", "--rules-only"],
    ]

    def both(raw, expected):
        for command in commands:
            out = subprocess.run(command, input=raw, text=True, capture_output=True)
            if expected is None:
                if out.returncode == 0 or out.stdout:
                    raise ValueError("duplicate or invalid input accepted")
            elif out.returncode or json.loads(out.stdout) != expected:
                raise ValueError(f"{command[0]} gave unexpected output")

    for extra in [
        '"site":"other",',
        '"extra":{"x":1,"x":2},',
        '"extra":[{"a":1,"\\u0061":2}],',
    ]:
        both("{" + extra + doc[1:], None)
    approve = {"decision": "approve", "evidence": ["s1"]}
    for code in range(0x1C, 0x20):
        gap = chr(code)
        both(json.dumps({**case, "message": gap + "Atrium can reopen." + gap}), approve)
        both(
            json.dumps(
                {
                    **case,
                    "message": "Atrium can reopen"
                    + gap
                    + "AND"
                    + gap
                    + "Atrium can reopen.",
                }
            ),
            approve,
        )
        both(json.dumps({**case, "site": gap}), None)
    unknown = {**case, "message": "Atrium may now reopen."}
    for raw in [
        '{"labels":["unknown"],"labels":["reopen"]}',
        '{"labels":["reopen"],"labels":["unknown"]}',
    ]:
        py = route(unknown, replay=True, raw=raw)
        rs = json.loads(
            subprocess.check_output(
                ["rust/target/debug/handover-reviewer", "-", "--replay", raw],
                input=json.dumps(unknown),
                text=True,
            )
        )
        if (
            py["status"] != "invalid_output"
            or rs.get("reason") != "invalid_output"
            or rs["decision"] != py["final"]["decision"]
            or rs["evidence"] != []
        ):
            raise ValueError("ambiguous labels were not rejected")
    print("Parser regression checks passed in Python and Rust.")
