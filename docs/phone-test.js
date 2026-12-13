// Optional, local-only receipt. Store categorical observations, never reply text.
const phoneTest = (() => {
  const mode = new URLSearchParams(location.search).get("test") === "phone";
  const key = "reception-phone-test-v1";
  const el = id => document.getElementById(id);
  const names = {queued: "Before delivery", delivered: "After delivery"};
  let data, active = false, edited = false;
  const blank = () => ({checks: [], stuck: [], editedAfterFlag: false, fixed: false, help: null, saved: null});
  function persist() {
    try { localStorage.setItem(key, JSON.stringify(data)); }
    catch { el("storage-status").textContent = "Device storage unavailable. Share or download before closing."; }
  }
  function text() {
    const lines = ["Reception phone test", data.status];
    for (const [stage, row] of Object.entries(data.stages)) {
      lines.push("", names[stage], "Checks: " + (row.checks.join(" → ") || "none"),
        "Reported sticking points: " + (row.stuck.join(", ") || "none marked"),
        "Correction: " + (row.fixed ? "edited and rechecked successfully" : row.editedAfterFlag ? "edit observed; successful fix not observed" : "successful fix not observed"),
        "Help with correction (tester report): " + (row.help || "not reported"),
        "Saved attempt: " + (row.saved || "none"));
    }
    return lines.join("\n");
  }
  function showReceipt() {
    el("receipt").hidden = false;
    el("receipt-text").textContent = text();
    el("assistance").replaceChildren();
    for (const [stage,row] of Object.entries(data.stages)) {
      if (!row.fixed || row.help) continue;
      const p = document.createElement("p");
      p.textContent = names[stage] + ": Did another person help you fix this reply?";
      el("assistance").append(p);
      for (const [label,value] of [["No, I fixed it myself","no human hint"],["Yes, someone helped","human hint"],["Prefer not to say","declined"]]) {
        const button = document.createElement("button");
        button.textContent = label;
        button.onclick = () => { row.help = value; persist(); showReceipt(); };
        el("assistance").append(button);
      }
    }
  }
  function finish(status) {
    if (!active) return;
    active = false;
    data.status = status;
    persist(); showReceipt();
    el("receipt").scrollIntoView();
  }
  function start(render, stageNow) {
    if (!mode) { render(); return; }
    el("intake").hidden = false;
    try { data = JSON.parse(localStorage.getItem(key)); if (data?.stages) showReceipt(); }
    catch { data = null; }
    el("record").onclick = () => {
      if (data?.stages && !confirm("Replace the previous result on this device? Share or download it first if needed.")) return;
      data = {status:"In progress · before delivery", stages:{queued:blank()}};
      active = true; edited = false; persist();
      el("intake").hidden = el("receipt").hidden = true;
      el("observer").hidden = false; render();
    };
    el("practice").onclick = () => { el("intake").hidden = el("receipt").hidden = true; render(); };
    el("stuck").onclick = () => {
      const stage = stageNow(), value = el("stuck-at").value;
      data.stages[stage].stuck.push(value); persist();
      el("marker").textContent = "Recorded for this question: " + value;
    };
    el("stop-test").onclick = () => {
      el("exercise").hidden = true;
      finish("Stopped during: " + names[stageNow()]);
    };
    el("share-result").onclick = async () => {
      try {
        if (navigator.share) await navigator.share({title:"Reception phone test",text:text()});
        else { await navigator.clipboard.writeText(text()); el("storage-status").textContent = "Copied. Paste the result into your message to Daniel."; }
      } catch (e) { if (e.name !== "AbortError") el("storage-status").textContent = "Sharing unavailable. Use Download result."; }
    };
    el("download-result").onclick = () => {
      const url = URL.createObjectURL(new Blob([text()], {type:"text/plain"}));
      const a = document.createElement("a"); a.href=url; a.download="reception-phone-test.txt"; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    };
  }
  function check(stage, verdict, missingRoom, missingNotice) {
    if (!active) return;
    const row = data.stages[stage];
    if (edited && verdict === "Supported reply" && row.checks.length) row.fixed = true;
    const detail = verdict === "Incomplete reply" ? (missingRoom ? " · room update missing" : missingNotice ? " · message status missing" : "") : "";
    row.checks.push((verdict || "Empty reply") + detail);
    edited = false; persist();
  }
  function edit(stage) {
    if (!active) return;
    const row = data.stages[stage];
    if (row.checks.some(v => v.startsWith("Incomplete reply") || v === "Needs review")) {
      edited = true;
      if (!row.editedAfterFlag) {row.editedAfterFlag = true; persist();}
    }
  }
  function advance(stage, verdict) {
    if (!active) return;
    data.stages[stage].saved = verdict;
    if (stage === "queued") {
      data.stages.delivered = blank(); data.status = "In progress · after delivery";
      edited = false; el("marker").textContent = "";
    }
    persist();
  }
  return {mode,start,check,edit,advance,finish};
})();
