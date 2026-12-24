// Sdílené pomůcky pro kontrola_{lighthouse,html,axe}.ts (argumenty, balíky z cache, lokální HTTP server).
import fs from 'node:fs';
import http from 'node:http';
import { createRequire } from 'node:module';
import path from 'node:path';
import type { Chromium } from './typy.ts';

export interface Volby {
  target: string;
  pages: string[];
  headersFile: string | null;
  storageState: string | null;
  runs: number;
  schemes: string[];
}

const MIME: Record<string, string> = {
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

/** Balíky nainstalované do cache (ensure.sh); typ určuje volající (typy.ts). */
export function balikyZCache(): { cacheDir: string; nacti: <T>(balik: string) => T } {
  const cacheDir = process.env.OVERENI_CACHE;
  if (!cacheDir) throw new Error('Chybí OVERENI_CACHE (spouštěj přes spust_*.sh)');
  const require = createRequire(path.join(cacheDir, 'package.json'));
  return { cacheDir, nacti: <T>(balik: string) => require(balik) as T };
}

export function urlStranky(base: string, route: string): string {
  if (route.startsWith('http')) return route;
  return `${base}${route.startsWith('/') ? route : `/${route}`}`;
}

export function parseArgs(argv: string[]): Volby {
  const opts: Volby = { target: '', pages: ['/'], headersFile: null, storageState: null, runs: 3, schemes: ['light', 'dark'] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i] ?? '';
    const hodnota = argv[i + 1];
    if (a === '--pages' && hodnota) { opts.pages = hodnota.split(/[\s,]+/).filter(Boolean); i++; }
    else if (a === '--headers-file' && hodnota) { opts.headersFile = hodnota; i++; }
    else if (a === '--storage-state' && hodnota) { opts.storageState = hodnota; i++; }
    else if (a === '--runs' && hodnota) { opts.runs = Math.max(1, Number(hodnota) || 3); i++; }
    else if (a === '--schemes' && hodnota) { opts.schemes = hodnota.split(/[\s,]+/).filter(Boolean); i++; }
    else if (!a.startsWith('-') && !opts.target) opts.target = a;
  }
  if (!opts.target) throw new Error('Chybí cíl (adresář buildu nebo URL https://…)');
  return opts;
}

export function loadHeaders(headersFile: string | null): Record<string, string> {
  return headersFile ? (JSON.parse(fs.readFileSync(headersFile, 'utf8')) as Record<string, string>) : {};
}

export async function withTarget<T>(target: string, fn: (base: string) => Promise<T>): Promise<T> {
  if (/^https?:\/\//i.test(target)) return fn(target.replace(/\/+$/, ''));
  const root = path.resolve(target);
  const server = http.createServer((req, res) => {
    const rawPath = decodeURIComponent((req.url || '/').split('?')[0] ?? '/');
    let filePath = path.join(root, rawPath);
    if (fs.existsSync(filePath) && fs.statSync(filePath).isDirectory()) filePath = path.join(filePath, 'index.html');
    if (!filePath.startsWith(root) || !fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
      res.writeHead(404); res.end('Not found'); return;
    }
    const ext = path.extname(filePath).toLowerCase();
    res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
    fs.createReadStream(filePath).pipe(res);
  });
  await new Promise<void>((resolve) => { server.listen(0, '127.0.0.1', resolve); });
  const adresa = server.address();
  if (!adresa || typeof adresa === 'string') throw new Error('Lokální server nemá port');
  try {
    return await fn(`http://127.0.0.1:${adresa.port}`);
  } finally {
    server.close();
  }
}

export function resolveChrome(chromium: Chromium): string {
  try {
    const p = chromium.executablePath();
    if (p && fs.existsSync(p)) return p;
  } catch { /* fallback níže */ }
  for (const bin of ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser']) {
    if (fs.existsSync(bin)) return bin;
  }
  throw new Error('Nenalezen Chromium/Chrome pro spuštění kontroly.');
}
