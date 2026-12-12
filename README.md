# Can the client reopen the room?

An inspection clears the Atrium. A proposed client update says **all rooms can reopen**. The inspection is genuine. Does it support the whole sentence?

This read-only Python exhibit compares an exact-wording rules reviewer with a local language model plus a deterministic citation check. Each receives the same proposed message, site, room, cutoff minute and inspection history. Each returns an approval with evidence IDs or a supervisor referral. The program reads fictional records and prints a decision. It has no publishing, billing or portal integration.

## What happened in the comparison

One local run, 12 fixed fictional cases, four supported messages and eight requiring referral. Correctness means the final decision and evidence IDs both matched the answer key. A referral can include diagnostic information.

| Result | Rules | Qwen 2.5 1.5B + citation check |
|---|---:|---:|
| Correct final decisions and citations | 11/12 | 10/12 |
| Unsupported messages approved | 0/8 | 2/8 |
| Supported messages referred | 1/4 | 0/4 |
| Total supervisor referrals | 9/12 | 6/12 |
| Median elapsed time on this machine | under 1 ms | 0.58 s |

The model accepted “The Atrium is ready to open again.” The rules referred it because they recognise one explicit sentence form. The model also approved “All rooms can reopen” and “Atrium can reopen and the invoice has been paid.” Both cited the correct room inspection. The citation check verifies the record, while the model judges how much the sentence claims. That division of responsibility left two false approvals.

For this service workflow I would keep a person responsible for publishing model-reviewed copy. A useful next experiment is to split each sentence into individual claims and require evidence for every claim before comparing on fresh, independently written cases. These fixtures were authored for this exhibit and frozen before the comparison. They are neither client traffic nor an independent holdout.

[Read the cases and answer key](cases.json) · [Inspect every result and timing](results.json) · [Review the implementation](reviewer.py)

## Try it

From the repository root with Python 3.12:

```sh
python3 reviewer.py example.json
python3 -m unittest -v
```

The first command returns an approval citing s1. Change the event’s site from Juniper to Cedar in a copy and run it again. It should refer the message with an empty evidence list. Minutes are integers on a shared fictional clock. The cutoff is inclusive; a later closure cannot change an earlier decision.

To reproduce the model comparison, start Ollama locally with the qwen2.5:1.5b model installed, then run:

```sh
python3 reviewer.py example.json --model qwen2.5:1.5b
python3 benchmark.py --model qwen2.5:1.5b > replay.json
```

The benchmark sends only the input object to Ollama on loopback. The model never receives the expected answer. Invalid output, unsupported citations and model timeouts return a referral with a diagnostic reason. Rules-only CI runs without Ollama. Timing includes the local request and any model loading. Results can vary by runtime or model version.

## Project and contribution

Daniel O’Connor’s service-business portfolio. The operating question comes from Daniel’s work on client handovers. Codex implemented the comparison, authored the fictional fixtures and ran the checks. An independent human replay is pending. Python’s standard library keeps the deterministic reviewer runnable without a model installation or package dependencies.

Contributors should run the unit tests, the example and the wrong-site variation above. When changing the policy, freeze a new answer key before running the model and report false approvals and referrals separately.
