#!/usr/bin/env node
// render-bpmn.mjs — render file .bpmn → PNG via bpmn-js viewer (di-vendor, offline)
// + Playwright. PNG untuk konfirmasi visual user & asset publish Confluence.
// Pemakaian: node render-bpmn.mjs --files <a.bpmn> [<b.bpmn>...] --out <dir>
import { createRequire } from 'node:module';
import { basename, dirname, join } from 'node:path';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { homedir } from 'node:os';
import { fileURLToPath } from 'node:url';

const VIEWER_DIR = join(dirname(fileURLToPath(import.meta.url)), 'bpmn-viewer');

function parseArgs(argv) {
  const args = argv.slice(2);
  const iF = args.indexOf('--files');
  const iO = args.indexOf('--out');
  if (iF === -1 || iO === -1) {
    console.error('Pemakaian: render-bpmn.mjs --files <a.bpmn> [<b.bpmn>...] --out <dir>');
    process.exit(1);
  }
  const iOEnd = iO === -1 ? args.length : iO;
  const files = args.slice(iF + 1, iO).filter((a) => !a.startsWith('--'));
  const out = args[iO + 1];
  if (!files.length || !out) {
    console.error('Pemakaian: render-bpmn.mjs --files <a.bpmn> [<b.bpmn>...] --out <dir>');
    process.exit(1);
  }
  return { files, out };
}

// Deteksi lokasi playwright (C3 — portabel, review #6): cwd repo target dulu,
// lalu resolve dari lokasi skill, fallback proyek lain / env / npm global.
function requirePlaywright() {
  const candidates = [
    () => join(process.cwd(), 'node_modules', 'playwright'),   // node_modules repo target (cwd)
    () => 'playwright',                                        // resolve dari lokasi skrip
    () => join(homedir(), 'Documents/Belajar_VS_Code/App_Purnatugas/frontend/node_modules/playwright'),
    ...(process.env.PLAYWRIGHT ? [() => process.env.PLAYWRIGHT] : []),
    () => join(execFileSync('npm', ['root', '-g'], { encoding: 'utf8' }).trim(), 'playwright'),
  ];
  for (const c of candidates) {
    try {
      return createRequire(import.meta.url)(c());
    } catch { /* kandidat berikutnya */ }
  }
  console.error('playwright tidak ditemukan. Pasang salah satu:\n' +
    '  - npm i playwright (di repo target) + npx playwright install chromium\n' +
    '  - atau set env PLAYWRIGHT=<path-modul-playwright>');
  process.exit(1);
}

const { files, out } = parseArgs(process.argv);
for (const f of files) {
  if (!existsSync(f)) {
    console.error(`berkas tidak ada: ${f}`);
    process.exit(1);
  }
}
mkdirSync(out, { recursive: true });

// viewer-input.js — konten inline (menghindari fetch file:// yang diblokir Chrome).
// Ditulis ke direktori --out (bukan folder skill — review #5) lalu di-inject
// via page.addScriptTag.
const entries = files.map((f) => ({
  name: basename(f).replace(/\.bpmn$/i, ''),
  content: readFileSync(f, 'utf8'),
}));
const inputPath = join(out, 'viewer-input.js');
writeFileSync(inputPath, `window.BPMN_FILES = ${JSON.stringify(entries)};\n`, 'utf8');

const { chromium } = requirePlaywright();
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1600, height: 1200 }, deviceScaleFactor: 2 });
page.on('pageerror', (e) => console.error('[pageerror]', e.message));

// viewer-input di-inject via addInitScript — dijamin jalan SEBELUM IIFE viewer
// membaca window.BPMN_FILES (race saat addScriptTag setelah 'load').
await page.addInitScript({ path: inputPath });
await page.goto(`file://${VIEWER_DIR}/viewer.html`, { waitUntil: 'load' });
try {
  await page.waitForFunction(() => typeof window.__READY !== 'undefined', { timeout: 60000 });
} catch {
  console.error('RENDER GAGAL — viewer tidak pernah siap (dist lokal & CDN gagal?)');
  await browser.close();
  process.exit(1);
}
const ready = await page.evaluate(() => window.__READY);
if (ready < 0) {
  const err = await page.evaluate(() => (document.getElementById('err') || {}).textContent || '');
  console.error(err || 'RENDER GAGAL — lihat #err di viewer');
  await browser.close();
  process.exit(1);
}

for (const entry of entries) {
  const host = page.locator(`.canvas-host[data-name="${entry.name}"]`);
  const png = join(out, `${entry.name}.png`);
  await host.screenshot({ path: png });
  console.log(`rendered: ${png}`);
}
await browser.close();
