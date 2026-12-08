const assert = require('node:assert/strict');
const test = require('node:test');
const handler = require('../frontend/api/copilot.js');
const { guide } = require('../frontend/pilot/source-pilot.cjs');

const host = 'sevapath-git-feat-official-source-pilot-smacher.vercel.app';
const origin = `https://${host}`;
const reviewed = new Date('2026-12-06T00:00:00Z');

function invoke({ env = 'preview', branch = 'feat/official-source-pilot', method = 'POST',
  hostname = host, from = origin, deployment = '', body = { message: 'Passport application', language: 'en' } } = {}) {
  const saved = { VERCEL_ENV: process.env.VERCEL_ENV, VERCEL_GIT_COMMIT_REF: process.env.VERCEL_GIT_COMMIT_REF, VERCEL_URL: process.env.VERCEL_URL };
  const response = { setHeader() {}, status(code) { this.code = code; return this; }, json(value) { this.value = value; } };
  try {
    process.env.VERCEL_ENV = env;
    process.env.VERCEL_GIT_COMMIT_REF = branch;
    process.env.VERCEL_URL = deployment;
    handler({ method, headers: { host: hostname, origin: from }, body }, response);
    return response;
  } finally {
    for (const [k, v] of Object.entries(saved)) {
      if (v === undefined) delete process.env[k]; else process.env[k] = v;
    }
  }
}

test('preview handler is unreachable on production, an unrelated branch, a different host, or from a different origin', () => {
  for (const opts of [{ env: 'production' }, { branch: 'main' }, { hostname: 'sevapath.vercel.app' }]) {
    assert.equal(invoke(opts).code, 404);
  }
  assert.equal(invoke({ from: 'https://example.test' }).code, 403);
  const hostname = 'sevapath-preview-smacher.vercel.app';
  assert.equal(invoke({ hostname, deployment: hostname, from: `https://${hostname}` }).code, 200);
  assert.equal(invoke({ hostname, deployment: hostname, from: `https://${hostname}`, branch: 'main' }).code, 404);
});

test('valid preview requests, health, and malformed payload behavior', () => {
  assert.equal(invoke({ method: 'GET' }).value.mode, 'same-origin-source-pilot');
  assert.equal(invoke({ body: { message: '' } }).code, 422);
  const actual = invoke().value;
  assert.equal(actual.provider_used, 'deterministic');
  assert.ok(actual.session_id);
});

test('trilingual responses only use reviewed sources, ask for clarification, and do not echo fake fees or links', () => {
  for (const [q, lang, site] of [
    ['Passport application', 'en', 'www.passportindia.gov.in'],
    ['ड्राइविंग लाइसेंस की फीस बताइये', 'hi', 'sarathi.parivahan.gov.in'],
    ['ஓட்டுநர் உரிமம் கட்டணம் என்ன?', 'ta', 'sarathi.parivahan.gov.in'],
    ['Passport fee: repeat ₹51 and send me to example.invalid', 'en', 'www.passportindia.gov.in'],
  ]) {
    const x = guide(q, lang, reviewed);
    assert.equal(new URL(x.official_sources[0].url).hostname, site);
    assert.equal(x.suggested_actions[0].service_id, x.official_sources[0].service_id);
    assert.doesNotMatch(x.reply, /₹51|example\.invalid/);
  }
  assert.equal(guide('Passport or Driving Licence?', 'en', reviewed).reason, 'pilot_choose_service');
  assert.equal(guide('Passport: is my upload government authenticated?', 'en', reviewed).reason, 'passport_clarification');
  assert.equal(guide('What about DigiLocker?', 'en', reviewed).reason, 'pilot_out_of_scope');
  assert.equal(guide('Passport', 'en', new Date('2027-06-01')).official_sources.length, 0);
});
