// Match complete clauses only. Extra promises and unfamiliar wording need review.
const requirements = [
  ...[
    /^(?:the )?atrium (?:can (?:now )?|may now )(?:reopen|open again|be reopened)$/,
    /^(?:the )?atrium is (?:now )?(?:ready to reopen|cleared to reopen|cleared for reopening|ready to use again)$/,
    /^(?:we|you) (?:can|may) (?:now )?reopen the atrium$/,
    /^(?:people|visitors) (?:can|may) (?:now )?(?:use the atrium again|go back into the atrium|return to the atrium)$/,
    /^(?:we|you) (?:can|may) (?:now )?let (?:people|visitors) back into the atrium$/,
  ].map(pattern => [pattern, "inspection", "ready"]),
  [/^(?:the )?(?:customer|client) (?:was notified|has (?:now )?been (?:notified|told)|received the notification|has received the notice)$/i, "notice", "delivered"],
  [/^(?:the (?:message|notification) to the customer (?:is queued|is waiting to be sent)|the customer (?:has not|hasn[’']t) (?:yet )?been (?:notified|told)(?: yet)?)$/i, "notice", "queued"]
];

function matchRule(text) {
  const normalized = text.toLowerCase().trim().replace(/\s+/g, " ");
  for (const rule of requirements) {
    // “Now” qualifies the reopening permission only. Keep all other qualifiers.
    const claim = rule[1] === "inspection"
      ? normalized.replace(/^yes, /, "").replace(/^now,? /, "").replace(/ (?:right )?now$/, "")
      : normalized;
    if (rule[0].test(claim)) return rule;
  }
}

function assessReply(message, events, state) {
  const clauses = [];
  const covered = new Set();
  let firstIssue = null;
  const separator = /[.!;\n]+/g;
  let start = 0;
  function inspect(raw, offsetInReply) {
    const text = raw.trim();
    if (!text) return;
    const rule = matchRule(text);
    const record = rule && events.find(e => e.type === rule[1]);
    const supported = record && record.state === rule[2];
    if (supported) covered.add(rule[1]);
    clauses.push({text, record, supported: Boolean(supported)});
    if (!supported && !firstIssue) {
      const offset = offsetInReply + raw.indexOf(text);
      firstIssue = [offset, offset + text.length];
    }
  }
  function inspectSentence(end) {
    const sentence = message.slice(start, end);
    const parts = [...sentence.matchAll(/(?:^|\s+and\s+)(.*?)(?=\s+and\s+|$)/gis)];
    if (parts.length > 1 && parts.some(part => matchRule(part[1])) && parts.every(part => part[1].trim())) {
      for (const part of parts) inspect(part[1], start + part.index + part[0].length - part[1].length);
    } else {
      inspect(sentence, start);
    }
  }
  for (const match of message.matchAll(separator)) {
    inspectSentence(match.index);
    start = match.index + match[0].length;
  }
  inspectSentence(message.length);
  const missingRoom = state === "queued" && !covered.has("inspection");
  const missingNotice = !covered.has("notice");
  const verdict = !clauses.length ? null : firstIssue ? "Needs review"
    : missingRoom || missingNotice ? "Incomplete reply" : "Supported reply";
  return {clauses, firstIssue, verdict, missingRoom, missingNotice};
}
