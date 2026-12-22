// Sdílené laboratorní měření Lighthouse (mobilní profil, simulovaný throttling, medián).
import { execFile } from 'node:child_process';
import fs from 'node:fs';
import { createRequire } from 'node:module';
import os from 'node:os';
import path from 'node:path';
import { promisify } from 'node:util';
import { hlidanyChrome } from './chrome_hlidac.mjs';
import { parseArgs, resolveChrome, withTarget } from './server.mjs';

const cacheDir = process.env.OVERENI_CACHE;
const require = createRequire(path.join(cacheDir, 'package.json'));
const { chromium } = require('playwright');
const lhBin = path.join(cacheDir, 'node_modules', '.bin', 'lighthouse');
// Asynchronně: lokální HTTP server z withTarget běží v témže event loopu,
// synchronní execFileSync by ho zablokoval a Lighthouse by navždy visel.
const execFileAsync = promisify(execFile);

const median = (vals) => {
  const s = [...vals].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};

const opts = parseArgs(process.argv.slice(2));
const chromePath = resolveChrome(chromium);
const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'web-lh-'));
const chromeEnv = hlidanyChrome(chromePath, tmpDir);
// Při přerušení (Ctrl+C, časový limit) uklidit i adresář testu; Chromium
// zabije jádro (chrome_hlidac.mjs).
let lighthouse = null;
for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP']) {
  process.on(signal, () => {
    lighthouse?.kill('SIGKILL');
    fs.rmSync(tmpDir, { recursive: true, force: true });
    process.exit(128 + os.constants.signals[signal]);
  });
}

try {
  await withTarget(opts.target, async (base) => {
    for (const route of opts.pages) {
      const url = route.startsWith('http') ? route : `${base}${route.startsWith('/') ? route : `/${route}`}`;
      const samples = [];
      for (let i = 1; i <= opts.runs; i++) {
        const outPath = path.join(tmpDir, `lh-${route.replace(/[^a-z0-9]/gi, '_')}-${i}.json`);
        const args = [
          url,
          '--output=json',
          `--output-path=${outPath}`,
          '--form-factor=mobile',
          '--throttling-method=simulate',
          '--only-categories=performance,accessibility,best-practices,seo',
          '--chrome-flags=--headless=new --no-sandbox --disable-gpu',
          '--no-enable-error-reporting',
          '--quiet',
        ];
        if (opts.headersFile) args.push(`--extra-headers=${opts.headersFile}`);
        const beh = execFileAsync(lhBin, args, {
          env: { ...process.env, ...chromeEnv },
          maxBuffer: 64 * 1024 * 1024,
        });
        lighthouse = beh.child;
        await beh;
        lighthouse = null;
        const data = JSON.parse(fs.readFileSync(outPath, 'utf8'));
        samples.push({
          perf: Math.round((data.categories.performance?.score ?? 0) * 100),
          a11y: Math.round((data.categories.accessibility?.score ?? 0) * 100),
          bp: Math.round((data.categories['best-practices']?.score ?? 0) * 100),
          seo: Math.round((data.categories.seo?.score ?? 0) * 100),
          lcp: Math.round(data.audits['largest-contentful-paint']?.numericValue ?? 0),
          tbt: Math.round(data.audits['total-blocking-time']?.numericValue ?? 0),
          cls: Number((data.audits['cumulative-layout-shift']?.numericValue ?? 0).toFixed(4)),
        });
      }
      console.log(
        `[lighthouse lab | mobile simulated | median of ${opts.runs}] ${route} -> ` +
          `Perf=${median(samples.map((s) => s.perf))} A11y=${median(samples.map((s) => s.a11y))} ` +
          `BP=${median(samples.map((s) => s.bp))} SEO=${median(samples.map((s) => s.seo))} | ` +
          `LCP=${median(samples.map((s) => s.lcp))}ms TBT=${median(samples.map((s) => s.tbt))}ms CLS=${median(samples.map((s) => s.cls))}`,
      );
    }
  });
} finally {
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
