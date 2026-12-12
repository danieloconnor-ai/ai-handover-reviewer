# Can a service desk trust this customer update?

The reviewer sent **all six evidence-backed messages to a supervisor** in a separately authored fictional wording test. One was “Your fee has been refunded.” The saved model response proposed the label `refund` and the fee receipt was present. The wording check still blocked the update.

The default CLI checks each clause against the service desk's claim rules. Familiar, evidenced messages are approved locally. A familiar clause missing its receipt goes straight to a supervisor. If wording is unfamiliar, the CLI asks local Ollama to label only those clauses. The model receives the room and clause text. It cannot approve a message or choose its receipts.

Each proposed label must match a whole-clause fallback pattern. The rules then require the corresponding ready inspection, delivered notice, refunded payment or paid invoice for the same site and room at the cutoff. Every clause must pass. Contradictory latest records, unknown wording and unavailable model service result in referral. This fictional single-handover context assumes one customer and invoice.

## What happened with separately written wording?

A fresh Claude session received only a [service-desk brief](challenge/brief.txt). Its first response supplied twelve fictional messages, the available receipts and an answer key. The wording and key were frozen before the local Qwen run. [Verbatim author response](challenge/author-response.json) · [Exact fixture transformation and verification](challenge/verify.py). The author ran via Claude CLI on 12 December 2026; the session did not capture an exact Claude model identifier. Author-response SHA-256: 003d70255ea3a2f4f7203b3ba85ba1b017ad152580f0282a9372cbe60951d576. The reviewer and its vocabulary stayed at the preceding published revision. This was a separate AI author, with no human customer participation.

| On the twelve new messages | Original rules | Hybrid | Expanded rules |
|---|---:|---:|---:|
| Supported updates approved | 0/6 | 0/6 | 0/6 |
| Unsupported updates approved | 0/6 | 0/6 | 0/6 |
| Total referred | 12/12 | 12/12 | 12/12 |

For **“Your fee has been refunded.”** the fixture supplied the refund receipt. The hybrid still sent the message to a supervisor. Its fallback patterns did not cover that wording. Eleven calls to the local model produced no additional approvals on this set. A reviewer that referred everything would earn the same 6/12 overall. The earlier 20/22 figure describes the authored coverage set.

**Try the failure yourself.** The first command checks both source digests and replays all twelve decisions, then displays the expected and observed decision for this message. The second exercises a separate evidence check: keep the same customer sentence, then change the notice's site, room, time or delivery status.

```sh
python3 score.py challenge/results.json --cases challenge/cases.json --case blind-03
python3 -m unittest -v test_evidence_boundaries
```

The CLI boundary test approved the complete handover and referred all six altered versions. Run `python3 challenge/mutations.py` to remove five checks one at a time in disposable copies. The tests detect all five changes: cutoff, site, room, delivery status and conflicting latest receipts. The next evidence needed is independently labelled, consented operator wording with a useful approval rate for supported messages. An actual customer pilot remains untested.

## Expanded rules recovered six messages. Did the AI label gate help?

One local Qwen 2.5 1.5B run on 22 newly authored fictional handovers. “Unfamiliar” means outside the original phrase list. The same author wrote the fallback patterns and fixtures; six positive examples deliberately exercise those patterns. This is a coverage test, not an independent language evaluation. Git history records the routing freeze, then the fixtures and key, then the run receipt. Approval requires exactly the expected evidence IDs.

| Result | Original claim vocabulary | Default rules + AI fallback | Expanded patterns alone |
|---|---:|---:|---:|
| Familiar valid messages approved | 2/2 | 2/2 | 2/2 |
| Unfamiliar valid messages approved | 0/8 | 6/8 | 6/8 |
| Unsupported messages approved | 0/12 | 0/12 | 0/12 |
| Correct decisions and citations | 14/22 | 20/22 | 20/22 |

The expanded patterns supply the extra coverage. The model selects a proposed label as an additional gate; it cannot authorise wording beyond those patterns. The original rules referred 20 messages, the hybrid and expanded rules each referred 14. The default route called the model on 18 messages and resolved four locally. Two valid paraphrases remained outside its patterns. The model-free control used the same expanded patterns to choose labels directly and matched the hybrid. The six recoveries therefore demonstrate a gain over the original vocabulary, with no observed gain from using AI over the expanded vocabulary alone. This single authored fixture set cannot establish a production false-approval rate.

[Fresh cases and answer key](cases.json) · [Raw fallback responses and per-clause evidence](results.json) · [Scorer and model-free control](score.py)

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

Use the --rules-only flag to disable the fallback. The benchmark sends only unfamiliar clauses and the room to Ollama on loopback. The model never receives the expected answer. Invalid model output and service failures return a referral with a diagnostic reason. Missing evidence also causes referral. CI replays saved responses without Ollama. Site and room event keys are case-sensitive. The clause splitter can also refer valid room names containing “and”. Timing includes the local request and any model loading. Results can vary by runtime or model version.

## Project and contribution

Daniel O’Connor’s service-business portfolio. The operating question comes from Daniel’s work on client handovers. Codex implemented the comparison, authored the original 22-case set and ran the checks. Claude supplied the blind messages and answer key. Codex encoded the brief’s site and room and assigned minute 719 to each available receipt for the noon cutoff. An independent human replay is pending. Python’s standard library keeps the deterministic reviewer runnable without a model installation or package dependencies.

Contributors should run the unit tests, the example and the wrong-site variation above. When changing the policy, freeze a new answer key before running the model and report false approvals and referrals separately.
