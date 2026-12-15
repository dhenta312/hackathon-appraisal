#!/usr/bin/env node
// test-driver.mjs — driver browser teks-only untuk eksekusi skenario uji nano.
// Koneksi ke Chrome persisten via CDP (env NANO_CDP_URL, default :9222) — state
// login antar perintah tetap di browser; keluaran SELALU teks (PNG ke file, bukan
// stdout — gateway text-only menolak byte gambar di konteks model).
// Pemakaian (dari frontend/ aplikasi target):
//   node test-driver.mjs goto|click|fill|select|dump|probe|press|snapshot|shot|storage|wait|url|console|close ...
// exit 0 sukses · 1 gagal (pesan satu baris, bahasa Indonesia).
import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';

const CDP = process.env.NANO_CDP_URL || 'http://127.0.0.1:9222';
const [,, cmd, ...rest] = process.argv;

const fail = (msg) => { console.error(msg); process.exit(1); };
const ok = (msg = 'OK') => { console.log(msg); process.exit(0); };
const firstLine = (e) => String(e?.message ?? e).split('\n')[0].trim();

if (!cmd) {
  fail('Pemakaian: node test-driver.mjs <goto|click|fill|select|dump|press|snapshot|shot|storage|wait|url|console|close> <arg> ...');
}

let chromium;
try {
  chromium = createRequire(process.cwd() + '/package.json')('playwright-core').chromium;
} catch {
  fail(`playwright-core tidak ditemukan dari ${process.cwd()} — jalankan dari frontend/ aplikasi target`);
}

let browser;
try {
  browser = await chromium.connectOverCDP(CDP);
} catch {
  fail(`Chrome debug port tidak merespons di ${CDP}; jalankan dulu: `
     + `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new `
     + `--remote-debugging-port=9222 --user-data-dir=/tmp/nano-test-chrome about:blank`);
}

const ctx = browser.contexts()[0] ?? await browser.newContext();
const page = ctx.pages()[0] ?? await ctx.newPage();
await page.bringToFront();   // wajib: tab ter-oklusi (jendela tak fokus) membuang input CDP diam-diam

// Kumpulkan error JS halaman lintas perintah (disimpan di window, dibaca via `console`).
await page.addInitScript(() => {
  window.__nanoErrors = window.__nanoErrors ?? [];
  window.addEventListener('error', (e) => window.__nanoErrors.push(`${e.message} @ ${e.filename}:${e.lineno}`));
  window.addEventListener('unhandledrejection', (e) => window.__nanoErrors.push(`unhandledrejection: ${e.reason}`));
});

const locate = async (sel) => {
  const el = page.locator(sel);
  if (await el.count() === 0) {
    fail(`GAGAL: ${sel} tidak ditemukan di ${page.url()}; cek: node test-driver.mjs snapshot`);
  }
  return el.first();
};

const pngSize = (buf) => ({ w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) });   // IHDR

try {
  switch (cmd) {
    case 'goto': {
      const url = rest[0];
      if (!url) fail('Pemakaian: goto <url>');
      await page.goto(url, { waitUntil: 'load', timeout: 30000 });
      ok(`OK ${url} → ${page.url()} [${await page.title()}]`);
    }
    case 'click': {
      if (!rest[0]) fail('Pemakaian: click <selector>');
      await (await locate(rest[0])).click({ timeout: 10000 });
      ok();
    }
    case 'fill': {
      if (rest.length < 2) fail('Pemakaian: fill <selector> <teks>');
      await (await locate(rest[0])).fill(rest.slice(1).join(' '), { timeout: 10000 });
      ok();
    }
    case 'select': {
      if (rest.length < 2) fail('Pemakaian: select <selector> <label-opsi>');
      await (await locate(rest[0])).selectOption({ label: rest.slice(1).join(' ') }, { timeout: 10000 });
      ok(`OK ${rest[0]} = ${rest.slice(1).join(' ')}`);
    }
    case 'dump': {
      if (!rest[0]) fail('Pemakaian: dump <selector>  (cetak HTML asli elemen pertama, maks 2000 karakter)');
      const el = await locate(rest[0]);
      const html = await el.evaluate((node) => node.outerHTML);
      ok(html.length > 2000 ? html.slice(0, 2000) + '\n…(dipotong)' : html);
    }
    case 'probe': {
      if (!rest[0]) fail('Pemakaian: probe <selector>  (diagnosa klik: rect, elementFromPoint, pointer-events)');
      const info = await (await locate(rest[0])).evaluate((node) => {
        const r = node.getBoundingClientRect();
        const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
        const at = document.elementFromPoint(cx, cy);
        const pe = getComputedStyle(node).pointerEvents;
        return `rect=(${Math.round(r.x)},${Math.round(r.y)} ${Math.round(r.width)}x${Math.round(r.height)}) `
             + `center=(${Math.round(cx)},${Math.round(cy)}) `
             + `hit=${at === node ? 'TARGET' : at ? at.tagName + '.' + (at.className || '').toString().slice(0, 40) : 'null'} `
             + `pointer-events: ${pe} href=${node.href ?? '-'}`;
      });
      ok(info);
    }
    case 'press': {
      if (!rest[0]) fail('Pemakaian: press <key>  (mis. Enter, Tab)');
      await page.keyboard.press(rest[0]);
      ok();
    }
    case 'snapshot': {
      ok(await page.locator('body').ariaSnapshot());
    }
    case 'shot': {
      const path = rest[0];
      if (!path) fail('Pemakaian: shot <path.png> [--full]');
      const full = rest.includes('--full');
      const buf = await page.screenshot({ fullPage: full, timeout: 20000 });
      mkdirSync(dirname(path), { recursive: true });
      writeFileSync(path, buf);
      const { w, h } = pngSize(buf);
      ok(`OK ${path} ${w}x${h}${full ? ' (fullpage)' : ''}`);
    }
    case 'storage': {
      if (rest.length < 2) fail('Pemakaian: storage <key> <value>  (origin saat ini)');
      if (!page.url().startsWith('http')) fail('storage butuh origin http — goto dulu ke app, baru set storage');
      await page.evaluate(([k, v]) => localStorage.setItem(k, v), [rest[0], rest.slice(1).join(' ')]);
      ok(`OK storage[${rest[0]}]`);
    }
    case 'wait': {
      if (!rest[0]) fail('Pemakaian: wait <selector>');
      await page.locator(rest[0]).first().waitFor({ state: 'visible', timeout: 15000 });
      ok();
    }
    case 'url': {
      ok(page.url());
    }
    case 'console': {
      const errs = await page.evaluate(() => window.__nanoErrors ?? []);
      ok(errs.length ? `ERROR TERKUMPUL:\n- ${errs.join('\n- ')}` : 'OK (tidak ada error JS tercatat)');
    }
    case 'close': {
      await page.close();
      ok('OK tab ditutup (Chrome tetap hidup)');
    }
    default:
      fail(`Perintah tak dikenal: '${cmd}' — lihat header file untuk daftar perintah`);
  }
} catch (e) {
  fail(`GAGAL: ${firstLine(e)}; cek: node test-driver.mjs snapshot`);
}
