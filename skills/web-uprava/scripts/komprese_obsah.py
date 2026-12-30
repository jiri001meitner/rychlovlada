"""Shoda obsahu předkomprimovaných variant (`.zst`, `.br`, `.gz`) s originálem.

Caddy (`file_server { precompressed … }`) stáří variant neporovnává: zastaralá
varianta by tiše servírovala starý obsah. Rozbaluje Node.js (`node:zlib`),
standardní knihovna Pythonu brotli nemá.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

VARIANTY = (".zst", ".br", ".gz")
LIMIT_S = 300
_JS = """
const fs = require('node:fs'), z = require('node:zlib');
const F = { '.zst': z.zstdDecompressSync, '.br': z.brotliDecompressSync, '.gz': z.gunzipSync };
const chyby = [];
for (const p of JSON.parse(fs.readFileSync(0, 'utf8'))) {
  const raw = fs.readFileSync(p);
  for (const [e, rozbal] of Object.entries(F)) {
    if (!fs.existsSync(p + e)) continue;
    try {
      if (!rozbal(fs.readFileSync(p + e)).equals(raw)) chyby.push([p, e, 'má jiný obsah než originál']);
    } catch { chyby.push([p, e, 'nejde rozbalit']); }
  }
}
console.log(JSON.stringify(chyby));
"""


def neshody(dist: Path, soubory: list[Path]) -> list[str]:
    """Varianty, které se po rozbalení liší od originálu nebo originál nemají."""
    chyby = [
        f"komprese {p.relative_to(dist).as_posix()}: varianta bez originálu"
        for p in sorted(dist.rglob("*"))
        if p.suffix in VARIANTY and p.is_file() and not p.with_suffix("").is_file()
    ]
    s_variantou = [p for p in soubory if any(p.with_name(p.name + e).is_file() for e in VARIANTY)]
    if not s_variantou:
        return chyby
    node = shutil.which("node")
    if node is None:
        return [*chyby, "komprese: shodu variant s originálem nejde ověřit, chybí node"]
    try:
        beh = subprocess.run(
            [node, "-e", _JS],
            input=json.dumps([str(p) for p in s_variantou]),
            capture_output=True,
            text=True,
            timeout=LIMIT_S,
            check=True,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as chyba:
        return [*chyby, f"komprese: shodu variant s originálem nejde ověřit ({chyba})"]
    for cesta, pripona, duvod in json.loads(beh.stdout):
        rel = Path(cesta).relative_to(dist).as_posix()
        chyby.append(f"komprese {rel}{pripona}: {duvod}")
    return chyby


__all__ = ["neshody"]
