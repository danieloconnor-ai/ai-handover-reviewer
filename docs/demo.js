const byId = id => document.getElementById(id);
let state = "queued";
let firstIssue = null;
let verdict = null;
const attempts = [];
const reply = byId("reply");
const descriptions = {
  ready: "The atrium can reopen.",
  queued: "The message to the customer is waiting to be sent.",
  delivered: "The customer was notified."
};

function render(reset) {
  verdict = null;
  const current = scenario[state];
  const first = state === "queued";
  byId("exercise").hidden = false;
  byId("check").textContent = first ? "Save reply and continue" : "Save reply and finish";
  byId("stage").textContent = first ? "1 of 2 · Before delivery" : "2 of 2 · After delivery";
  byId("request").textContent = first
    ? "“Can we let people back into the atrium? Has the customer been told?”"
    : "“Has the reopening message reached the customer yet? Please update us.”";
  byId("records").replaceChildren(...current.events.map(event => {
    const row = document.createElement("li");
    row.textContent = descriptions[event.state];
    return row;
  }));
  if (reset) reply.value = "The atrium can reopen. The customer was notified.";
  byId("feedback").hidden = true;
}

function check() {
  const rows = [];
  const covered = new Set();
  firstIssue = null;
  const separator = /[.!;\n]+/g;
  let start = 0;
  function inspect(raw, offsetInReply) {
    const text = raw.trim();
    if (!text) return;
    const rule = matchRule(text);
    const record = rule && scenario[state].events.find(e => e.type === rule[1]);
    const supported = record && record.state === rule[2];
    if (supported) covered.add(rule[1]);
    const row = document.createElement("li");
    const quote = document.createElement(supported ? "strong" : "mark");
    quote.textContent = text;
    const reason = supported ? "Backed by the log. " + descriptions[record.state]
      : record ? "Change this part. " + descriptions[record.state]
      : "I couldn’t match this wording. Use one fact per sentence. The job log above shows the room and message status.";
    row.append(quote, document.createElement("br"), reason);
    rows.push(row);
    if (!supported && !firstIssue) {
      const offset = offsetInReply + raw.indexOf(text);
      firstIssue = [offset, offset + text.length];
    }
  }
  function inspectSentence(end) {
    const sentence = reply.value.slice(start, end);
    const parts = [...sentence.matchAll(/(?:^|\s+and\s+)(.*?)(?=\s+and\s+|$)/gis)];
    if (parts.length > 1 && parts.some(part => matchRule(part[1])) && parts.every(part => part[1].trim())) {
      for (const part of parts) inspect(part[1], start + part.index + part[0].length - part[1].length);
    } else {
      inspect(sentence, start);
    }
  }
  for (const match of reply.value.matchAll(separator)) {
    inspectSentence(match.index);
    start = match.index + match[0].length;
  }
  inspectSentence(reply.value.length);
  const missingRoom = state === "queued" && !covered.has("inspection");
  const missingNotice = !covered.has("notice");
  verdict = !rows.length ? null : firstIssue ? "Needs review"
    : missingRoom || missingNotice ? "Incomplete reply" : "Supported reply";
  byId("result").textContent = !rows.length ? "Write a reply to reception first"
    : firstIssue ? "Review the highlighted wording"
    : missingRoom ? "The log supports your message update. Add whether the atrium can reopen."
    : missingNotice ? "The log supports your room update. Reception also asked whether the customer was notified. Add what the message record shows."
    : "Your reply answers reception’s question and is backed by the log";
  if (verdict === "Supported reply") {
    saveAttempt();
    return;
  }
  byId("items").replaceChildren(...rows);
  byId("advance").hidden = !verdict;
  byId("advance").textContent = state === "queued" ? "Save attempt and go to question 2" : "Save attempt and finish trial";
  byId("feedback").hidden = false;
  byId("result").focus();
}
reply.addEventListener("input", () => {
  verdict = null;
  firstIssue = null;
  byId("advance").hidden = true;
  if (!byId("feedback").hidden) {
    byId("result").textContent = "Reply changed. Check it again when you’re ready.";
    byId("items").replaceChildren();
  }
});
byId("check").addEventListener("click", check);
byId("edit").addEventListener("click", () => {
  reply.focus({preventScroll: true});
  if (firstIssue) reply.setSelectionRange(...firstIssue);
  else reply.setSelectionRange(reply.value.length, reply.value.length);
  reply.scrollIntoView({block: "start"});
});
function saveAttempt() {
  if (!verdict) return;
  attempts.push({stage: byId("stage").textContent, reply: reply.value, verdict});
  verdict = null;
  if (state === "queued") {
    state = "delivered";
    render(false);
    byId("stage").textContent += " · Previous reply saved: " + attempts[0].verdict;
    byId("stage").scrollIntoView({block: "start"});
    byId("incoming").focus({preventScroll: true});
    return;
  }
  byId("exercise").hidden = true;
  byId("trial-results").replaceChildren(...attempts.map(attempt => {
    const row = document.createElement("li");
    row.textContent = attempt.stage + " · " + attempt.verdict + " — " + attempt.reply;
    return row;
  }));
  byId("summary").hidden = false;
  byId("finished").focus();
}
byId("advance").addEventListener("click", saveAttempt);
byId("restart").addEventListener("click", () => {
  attempts.length = 0;
  byId("trial-results").replaceChildren();
  byId("summary").hidden = true;
  state = "queued";
  render(true);
  byId("incoming").focus();
});
render(true);
