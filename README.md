# Check a customer update before sending it

A staff member writes a customer update. The handover reviewer compares each statement with the job records and gives the staff member one of two answers: **approve the draft** or **hold it for a supervisor**. A person decides what to send.

**[Try the two-minute service-desk demo](https://danieloconnor-ai.github.io/ai-handover-reviewer/)**. Write a reply to reception, check each part against the job log, edit flagged wording, then revisit your reply after delivery. A small browser-side phrase checker marks unfamiliar wording for human review. It runs in your browser using two fictional snapshots from the Python rules.

**First try:** Check the suggested reply without editing it. Notice which sentence the log cannot support. Save the attempt, then check the same words after delivery. Only the delivery record has changed.

**Limits:** The browser exercise runs locally with two fictional states and sends nothing. The separate evaluation below scored both the rules and the hybrid reviewer at 6/12 on independently worded cases. The checks can refer valid wording to a person. The results do not establish production accuracy.

[Try the reviewer in the client handover portal](https://danieloconnor-ai.github.io/client-handover-portal/inspection.html). A supervisor closes the atrium after the operator drafts an update. Try publishing the old draft, then correct it and compare the client view.

Suppose a cleaning supervisor writes **“Atrium can reopen. The customer was notified.”** That short update makes two promises a customer might rely on.

| What the job records show | What the reviewer does |
|---|---|
| The Atrium passed inspection. The notification is queued. | **Hold.** The inspection supports reopening. A queued message could still be waiting to go out. |
| The same inspection is on file. The notification now shows as delivered. | **Approve.** Both statements have supporting records. |

The rules check familiar wording first. For an unfamiliar phrase, a local AI model suggests a meaning, such as “refund”. The rules still check the wording and look for the matching record for that room and site at the time of the update. A supervisor reviews anything the tool cannot verify.

## Can an operator find the right record faster?

A service-desk operator can agree that a draft is ready and still struggle to point to the record behind a particular sentence. Daniel tested a small change to the approval message at Pristine. One version grouped the record IDs at the end. The other put each ID beside the statement it supported. Both versions gave the operator the same kind of choice menu, with the time and a plain-English description beside each ID.

One operator reviewed eight fictional drafts after an untimed practice question. Each display had three approvals and one hold. On each approval the operator chose a record for a named statement. The record-choice clock started when the choices appeared, after the send decision. The comparison paired different drafts testing the same kind of claim and counted a pair only if the operator got both decisions and both records right without help.

| Result | Grouped IDs | ID beside each statement |
|---|---:|---:|
| Correct send or hold decisions | 4/4 | 4/4 |
| Correct record selections on approvals | 3/3 | 3/3 |
| Supervisor referrals | 0 | 0 |

**The operator picked the correct record faster with the per-statement display in all three qualifying pairs. The median paired saving was 2.95 seconds.** This was one operator working through fictional drafts. It gives us a reason to test the display with more people. Live customer outcomes and time saved over a shift remain unmeasured. [Approval display tested](https://github.com/danieloconnor-ai/ai-handover-reviewer/commit/cc2acd4)

## See what needs checking

Run the Python reviewer on the fictional queued-notification example:

```sh
python3 explain.py example-hold.json --rules-only
```

```text
Hold for a supervisor.
“The customer was notified” — The notification is still queued (n1).
```

The inspection already supports reopening, so the hold lists only the part that needs attention. Try changing the notification state from `queued` to `delivered` in a copy and run it again to see each approved statement alongside its own supporting record IDs. Use `reviewer.py` for JSON output.

## Python and Rust on the same customer updates

The Rust CLI implements the claim rules, evidence selection and local-model fallback independently. Daniel chose Rust for this portfolio exercise to demonstrate that the customer-facing decision can survive a change of implementation. Codex implemented and tested the port.

Both versions reviewed **34 fictional messages** in two modes. All **68 comparisons** matched on the approve-or-refer decision and the exact sorted evidence IDs. The fallback comparison reuses the same recorded model text in both languages. One additional live Ollama smoke test approved “Atrium may now reopen.” with receipt `s1` in both versions.

| Public set | Rules only · correct in each language | With recorded AI labels · correct in each language |
|---|---:|---:|
| 22 examples authored alongside the rules | 14/22 | 20/22 |
| 12 separately worded examples | 6/12 | 6/12 |

On the second set both implementations referred all twelve messages, including six supported by the records. The port reproduced this limitation. The comparison measures decisions and evidence on these inputs; runtime, memory use, diagnostic text and general compatibility outside this set were not benchmarked.

From the repository root, with Python 3.12 and current stable Rust installed:

```sh
cargo build --locked --manifest-path rust/Cargo.toml
rust/target/debug/handover-reviewer example.json --rules-only
python3 compare_rust.py
```

The comparison rebuilds Rust before every run. The original 68 comparisons comprise 10 matching approvals and 58 matching referrals. Separate regression checks exercise duplicate JSON keys in handovers and model labels, and whitespace characters U+001C through U+001F at field boundaries and around “and”. Both input parsers reject repeated object keys, including keys in nested metadata. Ambiguous model labels refer the handover. Rust also preserves an initial “The” in a room name when interpreting reopening language.

The replay is offline after dependencies are installed. For a live model run, omit `--rules-only` and have curl and Ollama with `qwen2.5:1.5b` available. CI also runs Rust formatting, Clippy, unit tests and the cross-language comparison. [Rust implementation](rust/src/main.rs) · [Comparison runner](compare_rust.py)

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

To work on the public demo, open `docs/index.html` in a browser. Regenerate the two reviewer snapshots with `python3 build_demo.py` and run `python3 -m unittest -v test_demo` before publishing.
