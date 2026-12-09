// Sdílená automatická kontrola přístupnosti (@axe-core/playwright, WCAG 2.2 AA).
import { createRequire } from 'node:module';
import path from 'node:path';
import { loadHeaders, parseArgs, resolveChrome, withTarget } from './server.mjs';

const cacheDir = process.env.OVERENI_CACHE;
const require = createRequire(path.join(cacheDir, 'package.json'));
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;

const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const opts = parseArgs(process.argv.slice(2));
const headers = loadHeaders(opts.headersFile);
const chromePath = resolveChrome(chromium);

let totalViolations = 0;

await withTarget(opts.target, async (base) => {
  const browser = await chromium.launch({ executablePath: chromePath });
  try {
    for (const scheme of opts.schemes) {
      const ctxOpts = { viewport: { width: 1440, height: 900 }, colorScheme: scheme };
      if (Object.keys(headers).length) ctxOpts.extraHTTPHeaders = headers;
      if (opts.storageState) ctxOpts.storageState = opts.storageState;
      const ctx = await browser.newContext(ctxOpts);
      for (const route of opts.pages) {
        const url = route.startsWith('http') ? route : `${base}${route.startsWith('/') ? route : `/${route}`}`;
        const page = await ctx.newPage();
        await page.goto(url, { waitUntil: 'networkidle' });
        await page.waitForTimeout(300);
        const res = await new AxeBuilder({ page }).withTags(TAGS).analyze();
        totalViolations += res.violations.length;
        console.log(`${res.violations.length ? 'FAIL' : 'PASS'}  [${scheme}] ${route} (${res.violations.length} porušení)`);
        for (const v of res.violations) {
          console.log(`      [${v.impact}] ${v.id} (${v.nodes.length}×): ${v.help}`);
        }
        await page.close();
      }
      await ctx.close();
    }
  } finally {
    await browser.close();
  }
});

console.log(`RESULT: ${totalViolations ? 'FAIL' : 'PASS'} (${totalViolations} porušení)`);
process.exit(totalViolations ? 1 : 0);
