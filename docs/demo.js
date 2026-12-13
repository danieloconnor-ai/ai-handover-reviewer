const byId = id => document.getElementById(id);
let state = "queued";
const descriptions = {
  ready: "Inspection marked the room ready to reopen.",
  queued: "Customer notification is waiting to be sent.",
  delivered: "The message to the customer was delivered."
};

function list(id, items) {
  byId(id).replaceChildren(...items.map(text => {
    const item = document.createElement("li");
    item.textContent = text;
    return item;
  }));
}

function render() {
  const {claims, events} = scenario[state];
  byId("exercise").hidden = false;
  document.querySelectorAll("[data-choice]").forEach(b => b.setAttribute("aria-pressed", "false"));
  byId("draft").textContent = claims.map(c => c.text + ".").join(" ");
  list("records", events.map(e => descriptions[e.state]));
  byId("stage").textContent = state === "queued" ? "1 of 2 · Notification queued" : "2 of 2 · Notification delivered";
  const first = state === "queued";
  byId("request").textContent = first
    ? "“Can we let people back into the atrium? Has the customer been told it’s ready?”"
    : "“We’ve checked the room status. Can you confirm whether the reopening message reached the customer?”";
  byId("question").textContent = first
    ? "Which part of the suggested reply can you give reception right now?"
    : "With the new delivery receipt, which reply answers both of reception’s questions?";
  byId("context").textContent = first
    ? "Check each sentence against the job log. Choose the full reply, just the room update, or wait."
    : "The inspection is the same. The customer’s reopening message has gone from waiting to delivered. Choose what you would tell the front desk now.";
  byId("feedback").hidden = true;
}

function choose(choice) {
  const {claims, decision, shortDecision} = scenario[state];
  const complete = decision === "approve";
  const answer = {
    both: complete ? "The inspection confirms the atrium can reopen. The delivery record now confirms the customer was notified, so you can include both details in your reply." : "The inspection supports reopening. The customer’s message is still waiting to go out, so telling reception it arrived would be premature.",
    room: shortDecision === "approve" ? (complete ? "The reopening sentence is supported. You can now include the notification update too." : "You can tell reception the room is ready. Leave out the notification until delivery is confirmed.") : "The reopening sentence needs evidence.",
    hold: complete ? "You can hold it for a person to review, although both sentences now have evidence." : "Holding the full draft is reasonable. You could still send the reopening sentence on its own."
  };
  const outcome = {
    both: complete ? "You can give reception both updates" : "Reception could get the wrong impression",
    room: shortDecision === "approve" ? "You can give reception the room update" : "Check the room status before replying",
    hold: "You chose to wait. Reception would still be waiting for an answer."
  };
  byId("result").textContent = outcome[choice];
  document.querySelectorAll("[data-choice]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.choice === choice)));
  byId("answer").textContent = answer[choice];
  list("evidence", claims.map(c => c.text + " — " + (c.evidence.map(id => descriptions[scenario[state].events.find(event => event.id === id).state]).join(" ") || "no delivery receipt")));
  byId("advance").textContent = state === "delivered" ? "Start again" : "See what changes when the message arrives";
  byId("feedback").hidden = false;
  byId("result").focus();
}
document.querySelectorAll("[data-choice]").forEach(button => {
  button.addEventListener("click", () => choose(button.dataset.choice));
});
byId("advance").addEventListener("click", () => {
  state = state === "queued" ? "delivered" : "queued";
  render();
  byId("incoming").focus();
});
render();
