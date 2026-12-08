const { randomUUID } = require('node:crypto');
const { guide } = require('../pilot/source-pilot.cjs');

const HOST = 'sevapath-git-feat-official-source-pilot-smacher.vercel.app';
const BRANCH = 'feat/official-source-pilot';

function handler(req, res) {
  // Explicitly unavailable outside the approved Vercel branch preview.
  const host = String(req.headers.host || '').toLowerCase();
  const branch = process.env.VERCEL_GIT_COMMIT_REF;
  const isImmutablePreview = branch === BRANCH && host && host === process.env.VERCEL_URL &&
    host.endsWith('.vercel.app');
  if (process.env.VERCEL_ENV !== 'preview' || (host !== HOST && !isImmutablePreview) ||
      (branch && branch !== BRANCH)) {
    return res.status(404).json({ detail: 'Not found' });
  }
  res.setHeader('Cache-Control', 'no-store');
  const origin = req.headers.origin;
  if (origin && origin !== `https://${host}`) return res.status(403).json({ detail: 'Origin not allowed' });
  if (req.method === 'GET') return res.status(200).json({ ok: true, mode: 'same-origin-source-pilot' });
  if (req.method !== 'POST') return res.status(405).json({ detail: 'Method not allowed' });
  if (Number(req.headers['content-length'] || 0) > 8192) return res.status(413).json({ detail: 'Request too large' });
  const body = req.body;
  if (!body || typeof body.message !== 'string' || !body.message.trim() || body.message.length > 1000) {
    return res.status(422).json({ detail: 'Provide a message of 1 to 1000 characters' });
  }
  const candidate = body.session_id;
  const session = typeof candidate === 'string' && /^[\da-f-]{36}$/i.test(candidate) ? candidate : randomUUID();
  return res.status(200).json({ ...guide(body.message, body.language), session_id: session });
}
module.exports = handler;
