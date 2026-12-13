const byId = id => document.getElementById(id);
let state = "queued";
const descriptions = {
  ready: "Inspection marked the room ready to reopen.",
  queued: "Customer notification is waiting to be sent.",
  delivered: "Customer notification was delivered."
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
  list("records", events.map(e => e.id + " · " + descriptions[e.state]));
  byId("stage").textContent = state === "queued" ? "1 of 2 · Notification queued" : "2 of 2 · Notification delivered";
  byId("question").textContent = state === "queued" ? "What would you send?" : "The customer’s message has arrived. What can you tell reception now?";
  byId("feedback").hidden = true;
}

function choose(choice) {
  const {claims, decision, shortDecision} = scenario[state];
  const complete = decision === "approve";
  const answer = {
    both: complete ? "The inspection confirms the atrium can reopen. The delivery record now confirms the customer was notified, so you can include both details in your reply." : "The second sentence is premature. A queued message may still be waiting to go out.",
    room: shortDecision === "approve" ? (complete ? "The reopening sentence is supported. You can now include the notification update too." : "You can tell reception the room is ready. Leave out the notification until delivery is confirmed.") : "The reopening sentence needs evidence.",
    hold: complete ? "You can hold it for a person to review, although both sentences now have evidence." : "Holding the full draft is reasonable. You could still send the reopening sentence on its own."
  };
  byId("result").textContent = complete ? "Reviewer: approve the full draft" : "Reviewer: hold the full draft";
  if (choice === "room") {
    byId("result").textContent = shortDecision === "approve" ? "Reviewer: approve the reopening sentence" : "Reviewer: hold the reopening sentence";
  }
  document.querySelectorAll("[data-choice]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.choice === choice)));
  byId("answer").textContent = answer[choice];
  list("evidence", claims.map(c => c.text + " — " + (c.evidence.join(", ") || "no delivery receipt")));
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
  byId("question").focus();
});
render();
