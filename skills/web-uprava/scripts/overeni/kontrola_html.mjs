// Sdílená validace HTML (html-validate) nad adresářem buildu nebo běžícími URL.
import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { loadHeaders, parseArgs } from './server.mjs';

const cacheDir = process.env.OVERENI_CACHE;
const require = createRequire(path.join(cacheDir, 'package.json'));
const { HtmlValidate } = require('html-validate');

const opts = parseArgs(process.argv.slice(2));
const validator = new HtmlValidate({ extends: ['html-validate:recommended'] });
let totalErrors = 0;

function reportResult(label, report) {
  const errs = report.results.flatMap((r) => r.messages.filter((m) => m.severity === 2));
  totalErrors += errs.length;
  console.log(`${errs.length ? 'FAIL' : 'PASS'}  ${label} (${errs.length} chyb)`);
  for (const e of errs.slice(0, 10)) {
    console.log(`      ${e.line}:${e.column} [${e.ruleId}] ${e.message}`);
  }
}

function collectHtml(dir, acc = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) collectHtml(full, acc);
    else if (entry.name.endsWith('.html')) acc.push(full);
  }
  return acc;
}

if (/^https?:\/\//i.test(opts.target)) {
  const base = opts.target.replace(/\/+$/, '');
  const headers = loadHeaders(opts.headersFile);
  for (const route of opts.pages) {
    const url = route.startsWith('http') ? route : `${base}${route.startsWith('/') ? route : `/${route}`}`;
    const res = await fetch(url, { headers });
    if (!res.ok) {
      totalErrors += 1;
      console.log(`FAIL  ${route} (HTTP ${res.status})`);
      continue;
    }
    const html = await res.text();
    reportResult(route, await validator.validateString(html, url));
  }
} else {
  const root = path.resolve(opts.target);
  const files = collectHtml(root).sort();
  if (!files.length) {
    console.error(`FAIL: v ${root} nebyly nalezeny žádné .html soubory`);
    process.exit(1);
  }
  for (const file of files) {
    const rel = path.relative(root, file);
    reportResult(rel, await validator.validateFile(file));
  }
}

console.log(`RESULT: ${totalErrors ? 'FAIL' : 'PASS'} (${totalErrors} chyb)`);
process.exit(totalErrors ? 1 : 0);
