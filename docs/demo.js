const byId = id => document.getElementById(id);
let state = "queued";
let firstIssue = null;
let passed = false;
const reply = byId("reply");
const descriptions = {
  ready: "The atrium can reopen.",
  queued: "The message to the customer is waiting to be sent.",
  delivered: "The customer was notified."
};

// Match complete clauses only. Extra promises and unfamiliar wording need review.
const requirements = [
  [/^(?:(?:the )?atrium (?:can reopen|may now reopen|is (?:ready|cleared) to reopen|is cleared for reopening)|(?:visitors|people) (?:may|can) use the atrium again)$/i, "inspection", "ready"],
  [/^(?:the )?(?:customer|client) (?:was notified|has been notified|received the notification|has received the notice)$/i, "notice", "delivered"],
  [/^(?:the (?:message|notification) to the customer (?:is queued|is waiting to be sent)|the customer (?:has not|hasn[’']t) been notified yet)$/i, "notice", "queued"]
];

function render(reset) {
  passed = false;
  const current = scenario[state];
  const first = state === "queued";
  byId("exercise").hidden = false;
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
  const separator = /[.!;]+/g;
  let start = 0;
  const matchRule = text => requirements.find(([pattern]) => pattern.test(text.trim().replace(/\s+/g, " ")));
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
  passed = rows.length > 0 && !firstIssue && !missingRoom && !missingNotice;
  byId("result").textContent = !rows.length ? "Write a reply to reception first"
    : firstIssue ? "Review the highlighted wording"
    : missingRoom ? "Your wording is supported. Can reception reopen the atrium?"
    : missingNotice ? "Your wording is supported. What does the log say about the customer’s message?"
    : "Your reply answers reception’s question and is backed by the log";
  byId("items").replaceChildren(...rows);
  byId("advance").hidden = !passed;
  byId("advance").textContent = state === "queued" ? "See what changes when the message arrives" : "Start again";
  byId("feedback").hidden = false;
  byId("result").focus();
}
reply.addEventListener("input", () => {
  passed = false;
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
  reply.scrollIntoView({block: "start"});
});
byId("advance").addEventListener("click", () => {
  if (!passed) return;
  state = state === "queued" ? "delivered" : "queued";
  render(state === "queued");
  byId("incoming").focus();
});
render(true);
