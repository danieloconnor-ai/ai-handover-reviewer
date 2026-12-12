# Can the client reopen the room?

An inspection clears the Atrium. A proposed client update says **all rooms can reopen**. The inspection is genuine. Does it support the whole sentence?

This read-only fictional service desk compares an exact-wording reopening rule, a local model and that same model with a claim-by-claim evidence check. A supervisor retains responsibility for customer communication.

## One message, two receipts

“Map Room can reopen and the customer was notified.” One clause needs a ready inspection. The other needs a delivered notice. The guard checks the latest applicable events for each type at the same site and room by the cutoff. A queued notice, an event for a different room or a conflict at the latest minute leaves the claim unsupported. To approve, the model must cite exactly the union of the supporting IDs. Each clause and its evidence appear in the [saved traces](results.json).

The guard recognises a small, explicit vocabulary for reopening, notification, refunds and invoice payment. It consumes the entire message, splitting on “and”, periods and semicolons. Unrecognised wording goes to a supervisor, including valid paraphrases outside the vocabulary. Each fixture represents one handover with one customer and invoice context; a real multi-customer system would need recipient, transaction and job identifiers. The rules-only baseline still recognises one reopening template.

## Results

The six earlier false approvals were replayed using their original model responses. The new guard referred all six. The regression test and [original inputs and responses](scope_regressions.json) are included.

The policy and guard were committed before the 20 fresh fictional cases. The answer key was committed before one local Qwen 2.5 1.5B run. A correct result requires the expected decision and evidence IDs.

| Fresh cases | Exact-wording rules | Raw model | Model + claim check |
|---|---:|---:|---:|
| Supported compound messages | 0/6 | 5/6 | 4/6 |
| Supported single claims | 1/4 | 4/4 | 4/4 |
| Unsupported messages correctly referred | 10/10 | 0/10 | 10/10 |
| Overall correct | 11/20 | 9/20 | 18/20 |
| False approvals among 10 unsupported messages | 0 | 10 | 0 |

Two supported messages were referred. One used an unfamiliar notification paraphrase. For the other the model returned an invalid verdict. Across all twenty cases the guard accepted eight model approvals, blocked ten for missing or unrecognised claims and referred two invalid responses. One of the ten unsupported messages was referred on invalid output. This is a single authored fixture set, with no independent human holdout or production outcome.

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
