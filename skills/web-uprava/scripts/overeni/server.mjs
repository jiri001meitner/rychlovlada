// Sdílené pomůcky pro kontrola_{lighthouse,html,axe}.mjs (argumenty, lokální HTTP server).
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.webp': 'image/webp',
  '.avif': 'image/avif',
  '.woff2': 'font/woff2',
  '.ico': 'image/x-icon',
  '.xml': 'application/xml; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
};

export function parseArgs(argv) {
  const opts = { target: '', pages: ['/'], headersFile: null, storageState: null, runs: 3, schemes: ['light', 'dark'] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--pages' && argv[i + 1]) opts.pages = argv[++i].split(/[\s,]+/).filter(Boolean);
    else if (a === '--headers-file' && argv[i + 1]) opts.headersFile = argv[++i];
    else if (a === '--storage-state' && argv[i + 1]) opts.storageState = argv[++i];
    else if (a === '--runs' && argv[i + 1]) opts.runs = Math.max(1, Number(argv[++i]) || 3);
    else if (a === '--schemes' && argv[i + 1]) opts.schemes = argv[++i].split(/[\s,]+/).filter(Boolean);
    else if (!a.startsWith('-') && !opts.target) opts.target = a;
  }
  if (!opts.target) throw new Error('Chybí cíl (adresář buildu nebo URL https://…)');
  return opts;
}

export function loadHeaders(headersFile) {
  return headersFile ? JSON.parse(fs.readFileSync(headersFile, 'utf8')) : {};
}

export async function withTarget(target, fn) {
  if (/^https?:\/\//i.test(target)) return fn(target.replace(/\/+$/, ''), false);
  const root = path.resolve(target);
  const server = http.createServer((req, res) => {
    const rawPath = decodeURIComponent((req.url || '/').split('?')[0]);
    let filePath = path.join(root, rawPath);
    if (fs.existsSync(filePath) && fs.statSync(filePath).isDirectory()) filePath = path.join(filePath, 'index.html');
    if (!filePath.startsWith(root) || !fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
      res.writeHead(404); res.end('Not found'); return;
    }
    const ext = path.extname(filePath).toLowerCase();
    res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
    fs.createReadStream(filePath).pipe(res);
  });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const { port } = server.address();
  try {
    return await fn(`http://127.0.0.1:${port}`, true);
  } finally {
    server.close();
  }
}

export function resolveChrome(chromium) {
  try {
    const p = chromium.executablePath();
    if (p && fs.existsSync(p)) return p;
  } catch { /* fallback níže */ }
  for (const bin of ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser']) {
    if (fs.existsSync(bin)) return bin;
  }
  throw new Error('Nenalezen Chromium/Chrome pro spuštění kontroly.');
}
