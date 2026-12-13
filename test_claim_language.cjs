const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const source = fs.readFileSync('docs/claim-language.js', 'utf8');
const recognize = vm.runInNewContext(source + '\n(text => matchRule(text)?.slice(1).join("/"))');
for (const phrase of [
  'The atrium can reopen now', 'THE ATRIUM CAN NOW REOPEN', 'Now, we can reopen the atrium',
  'Visitors may return to the atrium right now', 'We can let people back into the atrium',
  'The atrium is now ready to use again', 'The atrium may now reopen',
  'Yes, the atrium can reopen now', 'You may reopen the atrium', 'The atrium can be reopened', 'People can use the atrium again'
]) assert.equal(recognize(phrase), 'inspection/ready', phrase);
for (const phrase of [
  'The atrium may reopen', 'Only staff can return to the atrium', 'The atrium cannot reopen now', 'The atrium can reopen tomorrow', 'Can the atrium reopen now?',
  'The atrium can reopen if inspected', 'The hall can reopen now', 'The atrium is already open',
  'The atrium can reopen now unless the alarm sounds', 'Visitors returned to the atrium',
  'The atrium can reopen now and the customer read the message'
]) assert.equal(recognize(phrase), undefined, phrase);

assert.equal(recognize('The customer has not yet been told'), 'notice/queued');
assert.equal(recognize('The customer has now been notified'), 'notice/delivered');
