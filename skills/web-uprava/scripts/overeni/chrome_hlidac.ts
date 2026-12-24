// Chromium pro Lighthouse nesmí přežít test.
//
// chrome-launcher (uvnitř Lighthouse) spouští Chromium odděleně (detached)
// a zavře ho jen při normálním konci nebo SIGINT/SIGTERM. Když proces
// Lighthouse skončí jinak (SIGKILL od časového limitu nebo agenta), Chromium
// běží dál bez rodiče napořád (2026-12-17: 1,1 GB paměti čtyři dny).
//
// Obal spustí Chromium přes `setpriv --pdeathsig KILL`: jádro ho zabije,
// jakmile zanikne jeho rodič (proces Lighthouse), ať skončí jakkoli.
// TMPDIR míří do adresáře testu, takže profil `lighthouse.*` (mktemp -t)
// zmizí s ním.
import fs from 'node:fs';
import path from 'node:path';

const SETPRIV = '/usr/bin/setpriv';

export function hlidanyChrome(chromePath: string, tmpDir: string): { CHROME_PATH: string; TMPDIR: string } {
  if (!fs.existsSync(SETPRIV)) {
    throw new Error(`chybí ${SETPRIV} (balík util-linux): bez něj by Chromium mohlo přežít test`);
  }
  const obal = path.join(tmpDir, 'chrome-pdeathsig');
  const citace = (s: string): string => `'${s.replaceAll("'", "'\\''")}'`;
  fs.writeFileSync(obal, `#!/bin/sh\nexec ${SETPRIV} --pdeathsig KILL -- ${citace(chromePath)} "$@"\n`, { mode: 0o755 });
  const profily = path.join(tmpDir, 'profily');
  fs.mkdirSync(profily, { recursive: true });
  return { CHROME_PATH: obal, TMPDIR: profily };
}
