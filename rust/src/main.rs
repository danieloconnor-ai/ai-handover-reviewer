mod unique_json;
use regex::Regex;
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::{BTreeSet, HashSet},
    env, fs,
    io::{self, Read, Write},
    process::{Command, Stdio},
};
use unicode_casefold::UnicodeCaseFold;

#[derive(Deserialize)]
struct Case {
    site: String,
    room: String,
    message: String,
    cutoff: i64,
    events: Vec<Event>,
}
#[derive(Deserialize)]
struct Event {
    id: String,
    site: String,
    room: String,
    minute: i64,
    #[serde(rename = "type")]
    kind: String,
    state: String,
}
type Requirement = (&'static str, &'static str);
const OPEN: Requirement = ("inspection", "ready");
const NOTICE: Requirement = ("notice", "delivered");
const REFUND: Requirement = ("payment", "refunded");
const PAID: Requirement = ("invoice", "paid");
const POLICY: &str = "Classify each supplied clause in order. Labels: reopen (the named room may open now),\nnotify (customer received a notification), refund (fee refunded), paid (invoice paid),\nunknown (any other meaning, extra promise, negation or ambiguity). Return a JSON\nobject with a single key labels, an array of strings. Do not add or drop clauses.";

fn python_space(c: char) -> bool {
    c.is_whitespace() || ('\u{1c}'..='\u{1f}').contains(&c)
}

impl Case {
    fn validate(&self) -> bool {
        let mut ids = HashSet::new();
        [&self.site, &self.room, &self.message]
            .iter()
            .all(|s| !s.trim_matches(python_space).is_empty())
            && self.events.iter().all(|e| {
                [&e.id, &e.site, &e.room, &e.kind, &e.state]
                    .iter()
                    .all(|s| !s.trim_matches(python_space).is_empty())
                    && ids.insert(&e.id)
            })
    }
    fn evidence(&self, (kind, state): Requirement) -> Vec<String> {
        let matching = self.events.iter().filter(|e| {
            e.site == self.site && e.room == self.room && e.kind == kind && e.minute <= self.cutoff
        });
        let latest = matching.clone().map(|e| e.minute).max();
        let current: Vec<_> = matching.filter(|e| Some(e.minute) == latest).collect();
        if current.iter().any(|e| e.state != state) {
            return Vec::new();
        }
        current.iter().map(|e| e.id.clone()).collect()
    }
}
fn direct(text: &str, room: &str) -> Option<Requirement> {
    if [
        format!("{room} can reopen"),
        format!("{room} is ready to reopen"),
        format!("the {room} is ready to reopen"),
        format!("visitors may use the {room} again"),
    ]
    .iter()
    .any(|p| p == text)
    {
        return Some(OPEN);
    }
    match text {
        "the customer has been notified" | "the customer was notified" => Some(NOTICE),
        "the fee was refunded" => Some(REFUND),
        "the invoice has been paid" | "the invoice was paid" => Some(PAID),
        _ => None,
    }
}
fn fallback(text: &str, room: &str, label: &str) -> Option<Requirement> {
    let (subjects, predicates, req): (&[&str], &[&str], Requirement) = match label {
        "reopen" => (
            &[room],
            &[
                "may now reopen",
                "is cleared to reopen",
                "is cleared for reopening",
            ],
            OPEN,
        ),
        "notify" => (
            &["customer", "client"],
            &["received the notification", "has received the notice"],
            NOTICE,
        ),
        "refund" => (
            &["fee", "charge"],
            &["has been refunded", "was reimbursed"],
            REFUND,
        ),
        "paid" => (&["invoice"], &["has been settled", "was settled"], PAID),
        _ => return None,
    };
    subjects
        .iter()
        .any(|s| {
            predicates.iter().any(|p| {
                let phrase = format!("{s} {p}");
                text == phrase || text.strip_prefix("the ") == Some(phrase.as_str())
            })
        })
        .then_some(req)
}
enum Mode {
    Rules,
    Replay(Option<String>),
    Live(String),
}
fn live(model: &str, room: &str, unknown: &[&str]) -> Result<String, String> {
    let payload = json!({"model":model,"system":POLICY,"prompt":json!({"room":room,"clauses":unknown}).to_string(),"format":"json","stream":false,"options":{"temperature":0}});
    let mut child = Command::new("curl")
        .args([
            "-q",
            "--silent",
            "--fail",
            "--noproxy",
            "*",
            "--max-time",
            "35",
            "--header",
            "Content-Type: application/json",
            "--data-binary",
            "@-",
            "http://127.0.0.1:11434/api/generate",
        ])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .map_err(|e| e.to_string())?;
    let wrote = child
        .stdin
        .take()
        .unwrap()
        .write_all(payload.to_string().as_bytes());
    let out = child.wait_with_output().map_err(|e| e.to_string())?;
    if wrote.is_err() || !out.status.success() {
        return Err("local model unavailable".into());
    }
    let envelope: Value = unique_json::parse(&out.stdout).map_err(|e| e.to_string())?;
    envelope["response"]
        .as_str()
        .map(str::to_owned)
        .ok_or("invalid model response".into())
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Labels {
    labels: Vec<String>,
}
fn review(case: &Case, mode: Mode) -> Value {
    let hold = json!({"decision":"refer","evidence":[]});
    let msg = case.message.trim_matches(python_space);
    let splitter = Regex::new(r"(?i)[\s\x1c-\x1f]+and[\s\x1c-\x1f]+|[.;]").unwrap();
    let room = case.room.as_str().case_fold().collect::<String>();
    let mut ids = BTreeSet::new();
    let mut unknown = Vec::new();
    for part in splitter.split(msg.strip_suffix('.').unwrap_or(msg)) {
        let part = part.trim_matches(python_space);
        if let Some(req) = direct(&part.case_fold().collect::<String>(), &room) {
            let evidence = case.evidence(req);
            if evidence.is_empty() {
                return hold;
            }
            ids.extend(evidence);
        } else {
            unknown.push(part)
        }
    }
    if !unknown.is_empty() {
        let raw = match mode {
            Mode::Rules => return hold,
            Mode::Replay(Some(raw)) => raw,
            Mode::Replay(None) => return hold,
            Mode::Live(model) => match live(&model, &case.room, &unknown) {
                Ok(s) => s,
                Err(_) => return json!({"decision":"refer","evidence":[],"reason":"service_error"}),
            },
        };
        let labels = match unique_json::parse::<Labels>(raw.as_bytes()) {
            Ok(v) if v.labels.len() == unknown.len() => v.labels,
            _ => return json!({"decision":"refer","evidence":[],"reason":"invalid_output"}),
        };
        for (part, label) in unknown.iter().zip(labels) {
            let Some(req) = fallback(&part.case_fold().collect::<String>(), &room, &label) else {
                return hold;
            };
            let evidence = case.evidence(req);
            if evidence.is_empty() {
                return hold;
            }
            ids.extend(evidence);
        }
    }
    json!({"decision":"approve","evidence":ids})
}
fn run() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = env::args().skip(1).collect();
    let Some(file) = args.first() else {
        return Err(
            "usage: handover-reviewer FILE|- [--rules-only | --model NAME | --replay RAW_JSON]"
                .into(),
        );
    };
    let mode = match &args[1..] {
        [] => Mode::Live("qwen2.5:1.5b".into()),
        [flag] if flag == "--rules-only" => Mode::Rules,
        [flag, v] if flag == "--model" => Mode::Live(v.clone()),
        [flag, v] if flag == "--replay" => Mode::Replay(Some(v.clone())),
        _ => return Err("invalid arguments".into()),
    };
    let mut input = String::new();
    if file == "-" {
        io::stdin().read_to_string(&mut input)?;
    } else {
        input = fs::read_to_string(file)?;
    }
    let case: Case = unique_json::parse(input.as_bytes())?;
    if !case.validate() {
        return Err("invalid handover fields or duplicate event ID".into());
    }
    println!("{}", review(&case, mode));
    Ok(())
}
fn main() {
    if let Err(e) = run() {
        eprintln!("{e}");
        std::process::exit(1)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn latest_conflict_refers() {
        let mut c: Case = serde_json::from_str(include_str!("../../example.json")).unwrap();
        let mut event:Event=serde_json::from_value(json!({"id":"later","site":c.site,"room":c.room,"type":"inspection","state":"closed","minute":c.cutoff+1})).unwrap();
        c.events.push(event);
        assert_eq!(review(&c, Mode::Rules)["decision"], "approve");
        event = c.events.pop().unwrap();
        event.minute = c.cutoff;
        c.events.push(event);
        assert_eq!(review(&c, Mode::Rules)["decision"], "refer");
    }
    #[test]
    fn optional_article_preserves_room_name() {
        assert_eq!(
            fallback("the lounge may now reopen", "the lounge", "reopen"),
            Some(OPEN)
        );
    }

    #[test]
    fn label_cannot_widen_scope() {
        let mut c: Case = serde_json::from_str(include_str!("../../example.json")).unwrap();
        c.message = "Atrium may now reopen permanently.".into();
        assert_eq!(
            review(&c, Mode::Replay(Some(r#"{"labels":["reopen"]}"#.into())))["decision"],
            "refer"
        );
    }
}
