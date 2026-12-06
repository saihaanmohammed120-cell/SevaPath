/* Local test server for the compiled preview and exact Vercel function. */
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const handler = require('../frontend/api/copilot.js');

const build = path.join(__dirname, '../frontend/build');
const HOST = 'sevapath-git-feat-official-source-pilot-smacher.vercel.app';
const MIME = { '.html': 'text/html', '.js': 'application/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json' };
process.env.VERCEL_ENV = 'preview';
process.env.VERCEL_GIT_COMMIT_REF = 'feat/official-source-pilot';
http.createServer((request, response) => {
  const pathname = new URL(request.url, 'http://127.0.0.1').pathname;
  if (pathname === '/api/copilot') {
    const parts = [];
    request.on('data', chunk => parts.push(chunk));
    request.on('end', () => {
      let body;
      try { if (parts.length) body = JSON.parse(Buffer.concat(parts)); } catch {}
      handler({ body, method: request.method, headers: { host: HOST, origin: `https://${HOST}` } }, {
        setHeader: response.setHeader.bind(response),
        status(code) {
          response.statusCode = code;
          return { json: value => {
            response.setHeader('content-type', 'application/json');
            response.end(JSON.stringify(value));
          } };
        },
      });
    });
    return;
  }
  if (pathname.startsWith('/api/')) {
    response.statusCode = 404; response.end(); return;
  }
  const file = path.resolve(build, `.${pathname === '/' ? '/index.html' : pathname}`);
  if (!file.startsWith(build + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
    response.statusCode = 404; response.end(); return;
  }
  response.setHeader('content-type', MIME[path.extname(file)] || 'application/octet-stream');
  fs.createReadStream(file).pipe(response);
}).listen(3000, '127.0.0.1');
