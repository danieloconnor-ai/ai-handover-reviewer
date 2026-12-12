# Can the client reopen the room?

An inspection clears the Atrium. A proposed client update says **all rooms can reopen**. The inspection is genuine. Does it support the whole sentence?

This read-only Python exhibit compares an exact-wording rules reviewer with a local language model plus a deterministic citation check. Each receives the same proposed message, site, room, cutoff minute and inspection history. Each returns an approval with evidence IDs or a supervisor referral. The program reads fictional records and prints a decision. It has no publishing, billing or portal integration.

## What happened in the comparison

The reviewer and prompt were committed before writing 18 fresh fictional cases. The answer key was committed before the local Qwen 2.5 1.5B run. Each group has six cases. These are authored fixtures from one run, with no independent human holdout.

| Correct decision and evidence | Exact-wording rules | Raw model | Model + citation check |
|---|---:|---:|---:|
| Supported reopening messages | 2/6 | 5/6 | 5/6 |
| Missing, wrong or conflicting records | 6/6 | 0/6 | 6/6 |
| Genuine inspection, overbroad message | 6/6 | 0/6 | 0/6 |
| Overall | 14/18 | 5/18 | 11/18 |
| False approvals among 12 unsupported messages | 0 | 11 | 6 |

The model understood several paraphrases. It also accepted “Library can reopen and the customer has been notified.” The Library inspection supported reopening; it supplied no notification evidence. All six overbroad claims survived the citation check. The rules sent four supported messages to a supervisor. The guarded reviewer referred one supported message over a citation mismatch.

Across all 18 responses the guard accepted 11, blocked six citation mismatches and referred one invalid output. The model service returned a response for every case. The scoring script checks fixture and reviewer hashes and replays decisions from the saved raw output. Any service outage invalidates the benchmark and exits nonzero. The interactive CLI still refers the handover for supervisor review.

[Read the cases and answer key](cases.json) · [Inspect every result and timing](results.json) · [Review the implementation](reviewer.py)

## Try it

From the repository root with Python 3.12:

```sh
python3 reviewer.py example.json
python3 -m unittest -v
python3 score.py results.json
```

The first command returns an approval citing s1. Change the event’s site from Juniper to Cedar in a copy and run it again. It should refer the message with an empty evidence list. Minutes are integers on a shared fictional clock. The cutoff is inclusive; a later closure cannot change an earlier decision.

To reproduce the model comparison, start Ollama locally with the qwen2.5:1.5b model installed, then run:

```sh
python3 reviewer.py example.json --model qwen2.5:1.5b
python3 benchmark.py --model qwen2.5:1.5b > replay.json
python3 score.py replay.json
```

The benchmark sends only the input object to Ollama on loopback. The model never receives the expected answer. Invalid output, unsupported citations and model timeouts return a referral with a diagnostic reason. Rules-only CI runs without Ollama. Timing includes the local request and any model loading. Results can vary by runtime or model version.

## Project and contribution

Daniel O’Connor’s service-business portfolio. The operating question comes from Daniel’s work on client handovers. Codex implemented the comparison, authored the fictional fixtures and ran the checks. An independent human replay is pending. Python’s standard library keeps the deterministic reviewer runnable without a model installation or package dependencies.

Contributors should run the unit tests, the example and the wrong-site variation above. When changing the policy, freeze a new answer key before running the model and report false approvals and referrals separately.
