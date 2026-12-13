const assert = require('node:assert/strict');
const {test} = require('node:test');
const {guide: evaluateGuide} = require('../frontend/src/lib/sourceGuide.mjs');
const source = require('../frontend/src/lib/service-checklist-sources.json');
const current = new Date('2026-12-13T00:00:00Z');
const guide = (...args) => evaluateGuide(source, ...args);
test('supported spelling, normalized punctuation, safe official URL and provenance', () => {
 for (const [query, lang, service] of [
   ['  How do I apply for a driver license?!  ','en','driving'],
   ['Driving Licence (ड्राइविंग लाइसेंस)','hi','driving'],
   ['கடவுச்சீட்டு விண்ணப்பம்！','ta','passport'],
 ]) {
   const actual=guide(query,lang,current);
   assert.equal(actual.kind,'answer');
   assert.equal(actual.url,source.services[service].url);
   assert.equal(actual.checked,source.checked);
 }
});
test('expiry inclusive, future source and invalid clock fail closed', () => {
 for (const [date, expected] of [['2026-12-05','stale'], ['2027-03-06','answer'], ['2027-03-07','stale'], ['bad','stale']]) {
   const actual=guide('passport','en',new Date(date));
   assert.equal(actual.kind,expected);
   assert.equal(Boolean(actual.url),expected==='answer');
 }
});
test('unknown input and unsupported requests do not show a source', () => {
 for(const query of [null, 123, '', 'a'.repeat(301), 'fictional citizen grant', 'passport or driving licence refund', 'passport fee', 'driving licence application status']) {
   const result=guide(query,'en',current);
   assert.equal(result.kind,'abstain');
   assert.equal(result.url,null);
 }
});
test('clarification never guesses or links, unsupported locale defaults safely', () => {
 for(const query of ['passport and driving licence', 'How do I apply?']) {
   const result=guide(query,'constructor',current);
   assert.equal(result.kind,'clarify');
   assert.equal(result.url,null);
 }
});
