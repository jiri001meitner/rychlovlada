import fs from 'node:fs/promises';
import path from 'node:path';
import zlib from 'node:zlib';

type CompressionExt = '.zst' | '.br' | '.gz';

const DIST = path.resolve(import.meta.dirname, '..', '_site');
const COMPRESS_EXT = new Set([
  '.html',
  '.css',
  '.js',
  '.mjs',
  '.svg',
  '.json',
  '.xml',
  '.txt',
  '.webmanifest',
  '.map',
  '.ttf',
  '.otf',
  '.eot',
]);
const SIDE_EXT = new Set(['.zst', '.br', '.gz']);
const ALGOS: readonly CompressionExt[] = ['.zst', '.br', '.gz'];

async function walk(dir: string): Promise<string[]> {
  const entries = await fs.readdir(dir, { withFileTypes: true });
  const files: string[] = [];
  for (const entry of entries) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      files.push(...(await walk(full)));
    } else if (entry.isFile()) {
      files.push(full);
    }
  }
  return files;
}

function compressVariant(raw: Buffer, algo: CompressionExt): Buffer {
  if (algo === '.gz') {
    return zlib.gzipSync(raw, { level: 9 });
  }
  if (algo === '.br') {
    return zlib.brotliCompressSync(raw, {
      params: { [zlib.constants.BROTLI_PARAM_QUALITY]: 11 },
    });
  }
  return zlib.zstdCompressSync(raw, {
    params: { [zlib.constants.ZSTD_c_compressionLevel]: 19 },
  });
}

async function main(): Promise<void> {
  const files = await walk(DIST);
  let removed = 0;
  let created = 0;
  for (const file of files) {
    if (SIDE_EXT.has(path.extname(file))) {
      await fs.unlink(file);
      removed += 1;
    }
  }
  for (const file of files) {
    const ext = path.extname(file).toLowerCase();
    if (!COMPRESS_EXT.has(ext)) continue;
    const raw = await fs.readFile(file);
    if (raw.length < 128) continue;
    for (const algo of ALGOS) {
      const out = compressVariant(raw, algo);
      if (out.length < raw.length) {
        await fs.writeFile(`${file}${algo}`, out);
        created += 1;
      }
    }
  }
  console.log(`postbuild: smazáno ${removed} starých, vytvořeno ${created} komprimovaných variant.`);
}

main().catch((err: unknown) => {
  console.error(err);
  process.exit(1);
});
