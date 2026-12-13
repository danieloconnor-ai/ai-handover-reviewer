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
