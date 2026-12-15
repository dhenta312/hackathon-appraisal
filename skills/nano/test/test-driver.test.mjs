// test-driver.test.mjs — driver CLI browser (CDP persisten, keluaran teks saja).
// Kontrak: exit 0 sukses / 1 gagal; tidak ada byte gambar yang pernah ke stdout/stderr.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer, get } from 'node:http';
import { existsSync, statSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

// absolut (relatif ke file test ini) — test spawn driver dengan cwd frontend/
const DRIVER = fileURLToPath(new URL('../scripts/test-driver.mjs', import.meta.url));
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const PAGE = `<!doctype html><html><body>
<input id="email"><input id="pass">
<select id="hub"><option>— pilih —</option><option>Rekan sejawat</option></select>
<button id="login" onclick="document.getElementById('panel').style.display='block'">Masuk</button>
<div id="panel" class="q-card" style="display:none">Panel utama</div>
</body></html>`;

const server = createServer((_req, res) => { res.setHeader('Content-Type', 'text/html'); res.end(PAGE); });
await new Promise((r) => server.listen(0, '127.0.0.1', r));
server.unref();
const FIXTURE = `http://127.0.0.1:${server.address().port}/`;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const httpGetOk = (url) => new Promise((resolve) => {
  get(url, (res) => { res.resume(); resolve(res.statusCode === 200); }).on('error', () => resolve(false));
});

// driver selalu dijalankan dari frontend/ aplikasi target (resolve playwright-core dari cwd).
// spawn ASYNC — spawnSync memblokir event loop sehingga server fixture in-process mati.
const run = (args, cdp) => new Promise((resolve) => {
  const p = spawn('node', [DRIVER, ...args], {
    cwd: 'frontend',
    env: { ...process.env, NANO_CDP_URL: cdp ?? 'http://127.0.0.1:9222' },
  });
  let out = '', err = '';
  p.stdout.on('data', (d) => { out += d; });
  p.stderr.on('data', (d) => { err += d; });
  p.on('close', (code) => resolve({ status: code, stdout: out, stderr: err }));
});

test('koneksi gagal → exit 1 + pesan satu baris yang bisa ditindaklanjuti', async () => {
  const r = await run(['goto', 'http://127.0.0.1:1/'], 'http://127.0.0.1:1');   // port pasti mati
  assert.equal(r.status, 1, `exit harus 1\n${r.stdout}\n${r.stderr}`);
  const out = `${r.stdout}\n${r.stderr}`;
  assert.match(out, /tidak merespons/);
  assert.match(out, /remote-debugging-port/);        // sertakan perintah perbaikannya
  assert.ok(out.split('\n').filter((l) => l.trim()).length <= 3, 'pesan harus ringkas');
});

test('alur penuh di Chrome headless: goto→fill→click→snapshot→shot, elemen tak ada → exit 1', { skip: !existsSync(CHROME) }, async () => {
  const dir = mkdtempSync(join(tmpdir(), 'nano-driver-'));
  const chrome = spawn(CHROME, [
    '--headless=new', '--disable-gpu', '--remote-debugging-port=9333',
    `--user-data-dir=${join(dir, 'profile')}`, 'about:blank',
  ], { stdio: 'ignore' });
  try {
    let up = false;
    for (let i = 0; i < 50 && !up; i++) { up = await httpGetOk('http://127.0.0.1:9333/json/version'); if (!up) await sleep(200); }
    assert.ok(up, 'chrome debug port 9333 harus siap');

    const cdp = 'http://127.0.0.1:9333';
    let r = await run(['goto', FIXTURE], cdp);
    assert.equal(r.status, 0, r.stderr);
    assert.match(r.stdout, /OK .*→/);

    r = await run(['fill', '#email', 'aku@contoh.id'], cdp);
    assert.equal(r.status, 0, r.stderr);

    r = await run(['click', '#login'], cdp);
    assert.equal(r.status, 0, r.stderr);

    r = await run(['snapshot'], cdp);
    assert.equal(r.status, 0, r.stderr);
    assert.match(r.stdout, /panel/i);

    const shot = join(dir, '01-panel.png');
    r = await run(['shot', shot], cdp);
    assert.equal(r.status, 0, r.stderr);
    assert.match(r.stdout, /OK .*\d+x\d+/);
    assert.ok(existsSync(shot), 'file PNG harus ditulis');
    assert.ok(statSync(shot).size > 0, 'PNG tidak boleh kosong');

    r = await run(['select', '#hub', 'Rekan sejawat'], cdp);
    assert.equal(r.status, 0, r.stderr);
    r = await run(['snapshot'], cdp);
    assert.match(r.stdout, /Rekan sejawat.*selected|selected.*Rekan sejawat/s, 'opsi harus terpilih');

    r = await run(['dump', '#panel'], cdp);
    assert.equal(r.status, 0, r.stderr);
    assert.match(r.stdout, /q-card/, 'dump harus mencetak HTML asli elemen');

    r = await run(['probe', '#login'], cdp);
    assert.equal(r.status, 0, r.stderr);
    assert.match(r.stdout, /rect=/, 'probe harus cetak rect');
    assert.match(r.stdout, /hit=/, 'probe harus cetak elementFromPoint');
    assert.match(r.stdout, /pointer-events: auto/, 'probe harus cetak pointer-events');

    r = await run(['click', '#tidak-ada'], cdp);
    assert.equal(r.status, 1, 'klik elemen hantu harus exit 1');
    const out = `${r.stdout}\n${r.stderr}`;
    assert.match(out, /tidak ditemukan/);
    assert.match(out, /snapshot/);                     // arahkan ke cara cek kondisi halaman
  } finally {
    chrome.kill('SIGKILL');
    await sleep(300);
  }
});
