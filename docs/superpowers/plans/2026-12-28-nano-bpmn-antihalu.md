# Anti-Halu BPMN nano — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** BPMN nano tidak bisa lagi melompati konfirmasi outline (gerbang exit 3) dan outline-nya anti-halu (kolom `Sumber` wajib + lint istilah teknis/gateway/lane/ringkasan Alur), dibuktikan pada kasus nyata Validasi Level 1 `-v2`.

**Architecture:** Tiga lapisan pada toolchain BPMN yang sudah ada: (1) parser outline (`bpmn_lib.py` ↔ `bpmn-lib.mjs`, mirror) membaca kolom baru `Sumber` + flag keberadaan kolom; (2) lint outline baru Python-stdlib (`lint-outline-bpmn.py`) sebagai satu-satunya tempat aturan anti-halu; (3) gerbang persetujuan mentah-teks di `generate-bpmn.mjs` (exit 3) yang dijalankan paling awal. Format ref & SKILL.md diperbarui; ditutup pilot kasus nyata.

**Tech Stack:** Python 3 stdlib (re, argparse-free CLI sederhana) + Node 20 ESM — tanpa dependency baru.

**Spec:** `docs/superpowers/specs/2026-12-28-nano-bpmn-antihalu-design.md` (disetujui user 2026-12-28)

## Global Constraints

- Tanpa dependency baru — lint & validator stdlib Python; Node ESM pola file yang ada.
- Parser identifikasi kolom **by nama header** (lowercase); kolom `Sumber` opsional — **file outline lama tanpa kolom itu tetap ter-parse** (penolakan format lama = kerja lint, bukan parser).
- Exit codes generator (`generate-bpmn.mjs`) makna lama tidak berubah: `0` sukses · `1` outline error · `2` out-of-auto-layout · **`3` baru = belum disetujui**.
- Exit codes lint: `0` bersih (warning boleh ada) · `1` pelanggaran keras · `2` butuh jawaban user. **Exit 2 menang** bila temuan 1 & 2 campur; lint tetap mencetak SEMUA temuan.
- Aturan lint **hanya di Python** (satu sumber kebenaran); Node tidak di-mirror untuk lint. `TECH_TERMS` tinggal di `bpmn_lib.py`.
- Pesan error/gagal: satu baris, bahasa Indonesia, actionable, tanpa stack trace.
- Versi berpasangan `-v2` dst.; artefak lama tidak pernah ditimpa.
- Sumber resmi = `skills/nano/` di repo; sinkron ke `~/.claude/skills/nano/` via `./setup.sh`.
- Baris `> Disetujui user:` hanya boleh ditulis SETELAH jawaban setuju eksplisit user di percakapan (disiplin SKILL.md — ditulis tegas, bukan dijamin teknis).
- Suite penuh wajib hijau di tiap penutup task: `python3 -m unittest discover -s skills/nano/test` dan `node --test skills/nano/test/` (dari root repo).

## Review Focus

Input yang paling likely menggigit pengguna, dan test yang menguncinya:

1. **Outline lama tanpa kolom `Sumber`** harus tetap ter-parse (generator jalan, lint yang menolak) → test `test_legacy_outline_without_sumber_still_parses` (Task 1) + mirror Node (Task 2).
2. **`oleh: nano (…)` dengan keterangan kurung** — pola nyata di repo — harus ditolak gerbang → test `oleh: nano ditolak` (Task 5).
3. **Tanggal persetujuan masa depan / rusak** (`2099-01-01`, `2026-13-99`) harus exit 3 → test Task 5.
4. **Baris tabel ekor-pendek** (sel `Sumber` dibuang model) harus ter-parse jadi `None`, lalu ditangkap lint L3 → test Task 1 + Task 3.
5. **Temuan campuran keras + butuh-user** harus mencetak semua temuan dengan exit 2 → test Task 3.

---

### Task 1: Parser Python — kolom `Sumber`, flag `has_sumber`, toleransi baris ekor-pendek

**Files:**
- Modify: `skills/nano/scripts/bpmn_lib.py` (`_TableReader.row`, `parse_outline`)
- Test: `skills/nano/test/test_outline_parser.py`

**Interfaces:**
- Produces (dipakai Task 3/4 dan validator yang ada): `parse_outline(text)` → `{'title': str, 'lanes': [{'id','name'}], 'steps': [{'id','lane','type','name','sumber'}], 'flows': [{'from','to','label'}], 'has_sumber': bool}`. `sumber` SELALU ada di tiap step (`None` bila kosong/kolom tak ada). `has_sumber` = True hanya bila header tabel Steps memuat kolom `Sumber`.
- Kontrak baris pendek: sel kurang dari header (hanya mungkin di ekor) → kolom hilang bernilai `None`; `OutlineError` "jumlah kolom kurang" DIHAPUS dari `row()`.

- [ ] **Step 1: Tambah test gagal di `test_outline_parser.py`**

Tambahkan fixture + 4 test (SRC lama TIDAK diubah — ia menjadi kasus "format lama"):

```python
SRC_SUMBER = textwrap.dedent('''\
    # BPMN Outline — X: Y
    > Alur: Operator memverifikasi usulan lalu menyimpan verdict.
    > Disetujui user: 2026-12-07, oleh: fixture parser
    ## Lanes
    | Lane | Aktor |
    |------|-------|
    | L1 | Penilai |
    ## Steps
    | ID | Lane | Tipe | Nama | Sumber |
    |----|------|------|------|--------|
    | Start_1 | L1 | start | Mulai | |
    | T_Login | L1 | userTask | Login aplikasi | PRD §6-2 |
    ## Flows
    | Dari | Ke | Label |
    |------|----|-------|
    | Start_1 | T_Login | |
''')

def test_sumber_column_parsed(self):
    o = parse_outline(SRC_SUMBER)
    self.assertIs(o['has_sumber'], True)
    self.assertIsNone(o['steps'][0]['sumber'])           # start tanpa sumber
    self.assertEqual(o['steps'][1]['sumber'], 'PRD §6-2')

def test_legacy_outline_without_sumber_still_parses(self):
    o = parse_outline(SRC)                                # SRC lama 4-kolom
    self.assertIs(o['has_sumber'], False)
    self.assertIsNone(o['steps'][1]['sumber'])            # key tetap ada

def test_trailing_short_row_tolerated(self):
    short = SRC_SUMBER.replace('| T_Login | L1 | userTask | Login aplikasi | PRD §6-2 |',
                               '| T_Login | L1 | userTask | Login aplikasi |')
    o = parse_outline(short)                              # tidak raise
    self.assertIsNone(o['steps'][1]['sumber'])
```

Perbarui `test_parse_ok`: expected dict `steps[1]` jadi `{'id': 'T_Login', 'lane': 'L1', 'type': 'userTask', 'name': 'Login aplikasi', 'sumber': None}`.

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `python3 skills/nano/test/test_outline_parser.py -v`
Expected: FAIL — `KeyError: 'sumber'` / `has_sumber` tidak ada / `OutlineError: jumlah kolom`.

- [ ] **Step 3: Implementasi di `bpmn_lib.py`**

- `_TableReader.row`: hapus raise "jumlah kolom kurang"; bangun dict dengan `v = cells[i] if i < len(cells) else ''` lalu `'' → None` (perilaku sel kosong yang sudah ada).
- `parse_outline`: flag `has_sumber = False`; di cabang `section == 'steps'`, setelah header pertama terbaca `if 'sumber' in table.cols: has_sumber = True`; `steps.append({'id':…, 'lane':…, 'type':…, 'name':…, 'sumber': row.get('sumber')})`; return dict ditambah `'has_sumber': has_sumber`.

- [ ] **Step 4: Jalankan test + suite Python penuh**

Run: `python3 skills/nano/test/test_outline_parser.py -v` → PASS 6 test; lalu `python3 -m unittest discover -s skills/nano/test` → semua PASS (grep dulu: tidak ada test lain yang mengandalkan pesan "kurang dari header" — sudah diverifikasi kosong).

- [ ] **Step 5: Commit**

```bash
git add skills/nano/scripts/bpmn_lib.py skills/nano/test/test_outline_parser.py
git commit -m "feat(nano-bpmn): parser python baca kolom Sumber + toleransi baris ekor-pendek"
```

---

### Task 2: Mirror Node — `sumber` + `hasSumber` + baris ekor-pendek

**Files:**
- Modify: `skills/nano/scripts/bpmn-lib.mjs` (`TableReader.row`, `parseOutline`)
- Test: `skills/nano/test/bpmn-lib.test.mjs`

**Interfaces:**
- Produces: `parseOutline(text)` → `{title, lanes, steps: [{id,lane,type,name,sumber}], flows, hasSumber: boolean}` — mirror persis Task 1 (`sumber` selalu ada, `null` default).
- Consumer validator Node tidak ada (validator Python) — mirror ini dijaga oleh test bentuk data.

- [ ] **Step 1: Tambah test gagal di `bpmn-lib.test.mjs`**

```js
const SRC_SUMBER = `${SRC.replace('| ID | Lane | Tipe | Nama |', '| ID | Lane | Tipe | Nama | Sumber |')
  .replace('|----|------|------|------|', '|----|------|------|------|--------|')
  .replace('| T_Login | L1 | userTask | Login aplikasi |', '| T_Login | L1 | userTask | Login aplikasi | PRD §6-2 |')}`;

test('sumber column parsed & hasSumber flag', () => {
  const o = parseOutline(SRC_SUMBER);
  assert.equal(o.hasSumber, true);
  assert.equal(o.steps[0].sumber, null);
  assert.equal(o.steps[1].sumber, 'PRD §6-2');
});

test('legacy outline without sumber still parses', () => {
  const o = parseOutline(SRC);
  assert.equal(o.hasSumber, false);
  assert.equal(o.steps[1].sumber, null);
});

test('trailing short row tolerated (missing tail cell → null)', () => {
  const short = SRC_SUMBER.replace('| T_Login | L1 | userTask | Login aplikasi | PRD §6-2 |',
    '| T_Login | L1 | userTask | Login aplikasi |');
  const o = parseOutline(short);
  assert.equal(o.steps[1].sumber, null);
});
```

Perbarui `parseOutline parses 3 tables by header`: `deepEqual(o.steps[1], { id:'T_Login', lane:'L1', type:'userTask', name:'Login aplikasi', sumber:null })`.

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `node --test skills/nano/test/bpmn-lib.test.mjs`
Expected: FAIL (`hasSumber` undefined / `sumber` undefined / throw "jumlah kolom").

- [ ] **Step 3: Implementasi di `bpmn-lib.mjs` (mirror persis Task 1)**

- `TableReader.row`: hapus throw panjang kolom; `row[k] = (v === undefined || v === '') ? null : v`.
- `parseOutline`: `hasSumber` flag (header steps memuat kolom `sumber` — `this.cols` sudah lowercase), steps push `sumber: row.sumber ?? null`, return `{ title, lanes, steps, flows, hasSumber }`.

- [ ] **Step 4: Jalankan test + suite Node penuh**

Run: `node --test skills/nano/test/bpmn-lib.test.mjs` → PASS; lalu `node --test skills/nano/test/` → semua PASS.

- [ ] **Step 5: Commit**

```bash
git add skills/nano/scripts/bpmn-lib.mjs skills/nano/test/bpmn-lib.test.mjs
git commit -m "feat(nano-bpmn): mirror node parser — Sumber + hasSumber + baris ekor-pendek"
```

---

### Task 3: Lint outline inti (L1–L4) + presedensi exit

**Files:**
- Create: `skills/nano/scripts/lint-outline-bpmn.py`
- Test: `skills/nano/test/test_lint_outline.py`

**Interfaces:**
- Consumes: `parse_outline` dari Task 1 (`has_sumber`, `steps[i]['sumber']`).
- Produces: CLI `python3 skills/nano/scripts/lint-outline-bpmn.py <outline.md>` — cetak temuan satu baris per temuan (`[FAIL] kode: pesan` / `[TANYA-USER] sumber-kosong: <ID>` / `[WARN] …`), exit `0/1/2` (2 menang bila campur; semua temuan tetap dicetak). Task 4 menambah L5–L7 ke skrip yang sama.
- Konvensi level internal: `need-user` (exit 2) · `fail` (exit 1) · `warn` (tidak mengubah exit).

- [ ] **Step 1: Tulis test gagal `test_lint_outline.py`**

Fixture helper di file test: `OUT_OK` = outline valid lengkap (2 lane `L1 Operator` / `L2 Sistem`; start; `T_Pilih` userTask sumber `PRD §6-4`; `G_Sesuai` gateway sumber `BR-3`; `S_Simpan` serviceTask sumber `FR-6`; end; blok `> Alur: Operator memilih bidang ilmu dan verdict. Setelah lengkap, sistem menyimpan verdict dosen.`; baris persetujuan; semua flow gateway berlabel `Ya`/`Tidak`). Turunan per kasus via `.replace(...)`:

- `test_bersih_exit_0` — OUT_OK → exit 0, stdout tidak mengandung `[FAIL]`/`[TANYA-USER]`.
- `test_alur_hilang_exit_1` — buang baris `> Alur:` → exit 1, stdout memuat `alur`.
- `test_kolom_sumber_hilang_exit_1` — buang kolom `Sumber` dari header (dan selnya) → exit 1, stdout memuat `Sumber`.
- `test_sumber_kosong_exit_2_dengan_id` — kosongkan sel Sumber `T_Pilih` → exit 2, stdout memuat `T_Pilih`.
- `test_perlu_konfirmasi_exit_2` — Sumber `T_Pilih` = `PERLU-KONFIRMASI` → exit 2.
- `test_campuran_exit_2_semua_temuan_tampil` — buang `> Alur:` **dan** kosongkan Sumber `T_Pilih` → exit 2, stdout memuat **keduanya** (`alur` dan `T_Pilih`).
- `test_start_end_tanpa_sumber_tidak_ditanyakan` — start/end tanpa Sumber tetap exit 0.

Runner CLI via `subprocess.run(['python3', 'skills/nano/scripts/lint-outline-bpmn.py', path], ...)` — tulis outline ke tmp file per test (pola `generate-bpmn.test.mjs`).

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `python3 skills/nano/test/test_lint_outline.py -v`
Expected: FAIL — `No such file ... lint-outline-bpmn.py`.

- [ ] **Step 3: Implementasi `lint-outline-bpmn.py` (stdlib, ~120 baris)**

- Baca teks mentah → `parse_outline` (Task 1). Kumpulkan `findings: list[(level, kode, pesan)]`.
- **L1** `alur-hilang` (fail): tidak ada baris match `^>\s*Alur:\s*(\S.*)$` ATAU jumlah kalimat < 2 (split `[.!?]`, buang kosong).
- **L2** `kolom-sumber-hilang` (fail): `parsed['has_sumber']` False.
- **L3** `sumber-kosong` (need-user): tiap step dengan `type.lower()` di `TASK_LIKE = {'task','usertask','servicetask','manualtask','businessruletask','sendtask','receivetask','callactivity','gateway'}` dan `sumber` kosong → satu temuan per ID.
- **L4** `perlu-konfirmasi` (need-user): `sumber.strip().upper() == 'PERLU-KONFIRMASI'`.
- Exit: `2` bila ada need-user; elif ada fail → `1`; else `0`. Cetak SEMUA temuan (warn menyusul di Task 4) + ringkas akhir bila bersih: `OK: outline lolos lint (N cek)`.

- [ ] **Step 4: Jalankan test + suite Python penuh**

Run: `python3 skills/nano/test/test_lint_outline.py -v` → PASS; `python3 -m unittest discover -s skills/nano/test` → hijau.

- [ ] **Step 5: Commit**

```bash
git add skills/nano/scripts/lint-outline-bpmn.py skills/nano/test/test_lint_outline.py
git commit -m "feat(nano-bpmn): lint outline inti — Alur wajib, Sumber wajib (exit 2 = tanya user)"
```

---

### Task 4: Lint L5–L7 — istilah teknis, gateway negasi, lane sistem

**Files:**
- Modify: `skills/nano/scripts/bpmn_lib.py` (tambah `TECH_TERMS`)
- Modify: `skills/nano/scripts/lint-outline-bpmn.py` (L5–L7)
- Test: `skills/nano/test/test_lint_outline.py`

**Interfaces:**
- Consumes: struktur lint Task 3 (findings/exit), `parse_outline` (steps `name`/`type`, flows `label`).
- Produces: `bpmn_lib.TECH_TERMS: list[tuple[str, re.Pattern]]` — SATU sumber daftar (dipakai lint & test; test boleh mengimpor untuk assert keanggotaan).

- [ ] **Step 1: Tambah test gagal**

Pin nilai eksak berikut sebagai data test:

```python
from bpmn_lib import TECH_TERMS   # sys.path ../scripts, pola test_outline_parser

def test_tech_terms_memuat_kasus_nyata(self):
    nama = [lbl for lbl, _ in TECH_TERMS]
    for wajib in ('updateOrCreate', 'polimorfik', 'read-only', 'guard', 'API', 'snake_case', 'camelCase'):
        self.assertIn(wajib, nama)
```

Kasus lint (turunan OUT_OK):
- `test_istilah_teknis_exit_1` — `T_Pilih` nama = `Pilih bidang ilmu (updateOrCreate)` → exit 1, stdout memuat `updateOrCreate` dan `T_Pilih`.
- `test_snake_case_status_internal_exit_1` — nama = `Ubah status ke prodi_selesai` → exit 1 (term `snake_case`).
- `test_gateway_dobel_negasi_exit_1` — gateway `G_Sesuai` nama = `Tidak sesuai?` dan label cabang = `tidak (sesuai)` → exit 1, stdout memuat `dobel-negasi`.
- `test_gateway_negasi_tunggal_warn_exit_0` — gateway nama = `Tidak sesuai?`, label cabang = `Ya` / `Sesuai` → exit 0 dengan `[WARN] negasi-tunggal`.
- `test_gateway_positif_label_tidak_aman_exit_0` — gateway `Sudah sesuai?` + label `Ya`/`Tidak` → exit 0 TANPA warn negasi (negasi di label saja tidak dilanggar).
- `test_lane_tunggal_dengan_sistem_warn_exit_0` — hapus lane L2 (steps `S_Simpan` pindah L1) → exit 0 dengan `[WARN] lane-tunggal`; dengan 2 lane → tanpa warn.

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `python3 skills/nano/test/test_lint_outline.py -v` → FAIL (`TECH_TERMS` tidak ada / cek L5-L7 belum ada).

- [ ] **Step 3: Implementasi**

`bpmn_lib.py` — daftar TEPAT ini (case-sensitive kecuali disebut; alasan anti-false-positive: `api` = kata benda Indonesia "api", jadi `API` uppercase saja):

```python
import re
TECH_TERMS = [
    ('updateOrCreate', re.compile(r'updateOrCreate', re.IGNORECASE)),
    ('camelCase',      re.compile(r'\b[a-z]+[A-Z][A-Za-z]*\b')),
    ('snake_case',     re.compile(r'\b[a-z0-9]+(?:_[a-z0-9]+)+\b')),
    ('polimorfik',     re.compile(r'polimorf', re.IGNORECASE)),
    ('read-only',      re.compile(r'read[\s-]?only', re.IGNORECASE)),
    ('guard',          re.compile(r'\bguard\b', re.IGNORECASE)),
    ('idempoten',      re.compile(r'idempoten', re.IGNORECASE)),
    ('nullable',       re.compile(r'nullable', re.IGNORECASE)),
    ('foreign key',    re.compile(r'foreign\s+key', re.IGNORECASE)),
    ('endpoint',       re.compile(r'\bendpoint\b', re.IGNORECASE)),
    ('API',            re.compile(r'\bAPI\b')),
    ('SQL',            re.compile(r'\bSQL\b')),
    ('CRUD',           re.compile(r'\bCRUD\b')),
    ('database',       re.compile(r'\bdatabase\b|\bDB\b', re.IGNORECASE)),
    ('path',           re.compile(r'(?:^|\s)/[A-Za-z0-9_\-./]+')),
]
```

`lint-outline-bpmn.py`:
- `NEGATIONS = ('tidak', 'belum', 'bukan', 'jangan', 'batal')` (keputusan desain §6).
- **L5** `istilah-teknis` (fail): untuk tiap step `name` dan tiap flow `label` → term pertama yang match → temuan `<ID> memuat <term>: '<teks>'`.
- **L6**: tiap gateway — `name` memuat negasi → jika ADA label flow keluar yang memuat negasi → fail `dobel-negasi`; else warn `negasi-tunggal`. Gateway tanpa negasi di nama → tidak diperiksa (label `Tidak` sendiri sah).
- **L7** `lane-tunggal` (warn): ada step `type.lower()` di `{'servicetask','sendtask','receivetask','businessruletask'}` dan `len(lanes) == 1`.

- [ ] **Step 4: Jalankan test + suite penuh**

Run: `python3 skills/nano/test/test_lint_outline.py -v` → PASS; suite Python penuh hijau. **Sanity anti-overfit:** `python3 -c` kecil yang menjalankan L5 atas string `'Simpan penilaian & hitung skor'`, `'Login aplikasi'`, `'Draf atau kirim?'` → tidak ada match (jika match, rapikan regex, jangan lemahkan test).

- [ ] **Step 5: Commit**

```bash
git add skills/nano/scripts/bpmn_lib.py skills/nano/scripts/lint-outline-bpmn.py skills/nano/test/test_lint_outline.py
git commit -m "feat(nano-bpmn): lint anti-halu L5-L7 — istilah teknis, gateway negasi, lane sistem"
```

---

### Task 5: Gerbang persetujuan di generator (exit 3) + fixture inline ber-persetujuan

**Files:**
- Modify: `skills/nano/scripts/generate-bpmn.mjs` (`main`)
- Test: `skills/nano/test/generate-bpmn.test.mjs`

**Interfaces:**
- Consumes: tidak ada (gerbang membaca teks mentah, sebelum `parseOutline`).
- Produces: perilaku CLI — outline tanpa baris `> Disetujui user: <YYYY-MM-DD>, oleh: <nama>` valid → **exit 3**, stderr satu baris, TANPA menulis file. Gerbang dijalankan **paling awal** (sebelum parse & sebelum `detectOutOfScope`).

- [ ] **Step 1: Tulis test gagal di `generate-bpmn.test.mjs`**

Tambah konstanta & 5 test:

```js
const APPROVE = '> Disetujui user: 2026-12-07, oleh: fixture uji otomatis';
const addApproval = (md) => md.replace('\n## Lanes', `\n${APPROVE}\n## Lanes`);
const BASE = `# BPMN Outline — Uji: gerbang
## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Orang |
## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| S | L1 | start | Mulai |
| T | L1 | task | Proses |
| E | L1 | end | Selesai |
## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| S | T | |
| T | E | |
`;
```

- `test('outline tanpa persetujuan → exit 3, tanpa file')` — tulis BASE tanpa approval → exit 3, stderr memuat `Disetujui`, `!existsSync(out)`.
- `test('oleh: nano ditolak (self-approval)')` — approval `> Disetujui user: 2026-12-07, oleh: nano (cek sendiri)` → exit 3, stderr memuat `nama manusia`.
- `test('tanggal masa depan ditolak')` — `> Disetujui user: 2099-01-01, oleh: Budi` → exit 3, stderr memuat `tanggal`.
- `test('tanggal rusak ditolak')` — `> Disetujui user: 2026-13-99, oleh: Budi` → exit 3.
- `test('oleh manusia dengan keterangan kurung lolos')` — `> Disetujui user: 2026-12-07, oleh: Budi (pemilik proses)` + BASE → generate sukses, file ada.
- Perbarui SEMUA inline outline lama agar lolos gerbang: `OUTLINE_PARALLEL`, outline "tipe asing", outline "reserved", outline "escape", outline "pipe" → bungkus dengan `addApproval(...)` (OUTLINE_PARALLEL tetap menguji exit 2 out-of-scope — kini dengan persetujuan).

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `node --test skills/nano/test/generate-bpmn.test.mjs`
Expected: FAIL — 5 test gerbang gagal (exit 0/1, bukan 3); sebagian test lama gagal exit 3 (belum ber-persetujuan).

- [ ] **Step 3: Implementasi gerbang di `generate-bpmn.mjs`**

- Fungsi `checkApproval(raw)` → `string | null` (null = lolos):
  - Cari baris `/^>\s*Disetujui user:\s*(\d{4})-(\d{2})-(\d{2})\s*,\s*oleh:\s*(\S.*)$/im`. Tidak ada → `'outline belum disetujui — tampilkan outline + ringkasan Alur ke user, minta konfirmasi, baru isi baris "> Disetujui user: YYYY-MM-DD, oleh: <nama>"'`.
  - Tanggal: bulan 1–12, hari 1–31 untuk bulan itu, dan `new Date(y, m-1, d) <= hari-ini` → else `'tanggal persetujuan tidak valid atau di masa depan'`.
  - Nama `/nano/i` pada grup 4 → `'persetujuan harus atas nama manusia, bukan nano'`.
- `main()`: setelah `readFileSync`, panggil `checkApproval` **sebelum** `parseOutline` & sebelum `detectOutOfScope`; gagal → `console.error(pesan)`, `return 3`.

- [ ] **Step 4: Jalankan test + suite penuh**

Run: `node --test skills/nano/test/generate-bpmn.test.mjs` → PASS semua (test gerbang + test lama); lalu `node --test skills/nano/test/` dan `python3 -m unittest discover -s skills/nano/test` → hijau (fixture `fixtures/*.md` sudah ber-persetujuan — diverifikasi; `pipeline`/`render` tidak terdampak).

- [ ] **Step 5: Commit**

```bash
git add skills/nano/scripts/generate-bpmn.mjs skills/nano/test/generate-bpmn.test.mjs
git commit -m "feat(nano-bpmn): gerbang persetujuan user — exit 3, tolak self-approval & tanggal masa depan"
```

---

### Task 6: Perbarui `references/bpmn-outline-format.md` (sumber format baru)

**Files:**
- Modify: `skills/nano/references/bpmn-outline-format.md`

**Interfaces:**
- Produces: dokumentasi format yang dipakai nano saat menyusun outline; contoh outline di dokumen WAJIB lolos lint (Task 3/4) & gerbang (Task 5) — diverifikasi di Step 2.

- [ ] **Step 1: Perbarui dokumen**

- §1 contoh struktur: tambah blok `> Alur: …` + `> Disetujui user:` (dengan catatan "WAJIB terisi sebelum generate — gerbang exit 3") dan kolom `| ID | Lane | Tipe | Nama | Sumber |` dengan contoh nilai (`PRD §6-4`, `FR-6`, `BR-3`, `Notulensi <tanggal> poin <n>`, `ASUMSI: <alasan>`, `PERLU-KONFIRMASI`).
- Aturan baru (section sendiri, sebelum §2): (a) `Sumber` wajib utk semua tipe task & gateway (start/end bebas); `PERLU-KONFIRMASI` = status sementara — outline final yang masih memuatnya ditolak lint (exit 2); nano WAJIB bertanya, dilarang mengisi sendiri; (b) label = bahasa proses bisnis — istilah teknis ditolak lint (daftar `TECH_TERMS`); (c) pertanyaan gateway bentuk positif, label cabang konsisten — dobel negasi ditolak; (d) lane aktor manusia vs sistem dipisah bila ada langkah sistem (warning bila 1 lane).
- §6 pipeline → 7 langkah persis spec §5.4 (susun dari narasi sumber dulu → lint → tampilkan+konfirmasi → tulis persetujuan → generate → validate → render), plus exit codes generator `0/1/2/3` dan lint `0/1/2`.
- §7 keterbatasan: tambah catatan kejujuran (gerbang memaksa keberadaan, bukan kejujuran; generator tidak memeriksa Sumber — penangkalnya urutan pipeline).
- Tabel parameter layout (§3) & auto-size (§4) & scope (§5) TIDAK berubah.

- [ ] **Step 2: Verifikasi contoh di dokumen lolos toolchain**

Ekstrak contoh outline §1 dari dokumen ke `/tmp/format-contoh.outline.md`, tambahkan baris persetujuan (contoh dokumen sengaja tanpa tanggal bila dianggap template — isi `2026-12-07, oleh: contoh format`), lalu:
Run: `python3 skills/nano/scripts/lint-outline-bpmn.py /tmp/format-contoh.outline.md; echo "exit=$?"`
Expected: `exit=0` (contoh memenuhi L1–L7). Bila gagal → perbaiki contoh dokumen (bukan lint).

- [ ] **Step 3: Commit**

```bash
git add skills/nano/references/bpmn-outline-format.md
git commit -m "docs(nano-bpmn): format outline v2 — kolom Sumber, blok Alur, gerbang & pipeline 7 langkah"
```

---

### Task 7: Perbarui `skills/nano/SKILL.md` (alur & aturan nano)

**Files:**
- Modify: `skills/nano/SKILL.md` (sub-bagian `#### BPMN — alur dua tahap…` ±baris 118–150; tabel skill ±baris 411; daftar Knowledge bawaan ±baris 435)

**Interfaces:** konsumen = nano sendiri saat menjalankan BPMN (prosedur wajib).

- [ ] **Step 1: Perbarui sub-bagian BPMN**

- Judul: `#### BPMN — alur dua tahap (outline → konfirmasi → lint → generate → validasi → render)`.
- Pipeline kode perintah (blok bash eksisting) diperluas jadi 7 langkah spec §5.4, termasuk:
  `python3 ~/.claude/skills/nano/scripts/lint-outline-bpmn.py <outline.md>   # 0 bersih · 1 perbaiki · 2 TANYA user (jangan mengarang)`
  dan penjelasan exit generator `3 = belum disetujui`.
- Aturan tegas (bullet baru): (1) susun outline dari **narasi alur sumber** langkah demi langkah — FR/BR sebagai pembanding & pengisi Sumber, bukan bahan menyusun ulang urutan; (2) tiap task/gateway wajib `Sumber`; tanpa sumber → **berhenti & tanya**, dilarang mengarang diam-diam; (3) label = bahasa proses bisnis (larangan istilah teknis); (4) gateway positif, cabang Ya/Tidak konsisten; (5) lane aktor vs sistem dipisah bila ada langkah sistem; (6) `> Alur:` ringkasan 2–4 kalimat wajib ditampilkan saat konfirmasi; (7) **baris `Disetujui user` hanya ditulis setelah jawaban setuju eksplisit user** — menulisnya sebelum user menjawab = pelanggaran alur nano.
- Blok "10 aturan validator" tetap; tambah satu kalimat: lint outline (L1–L7) dijalankan SEBELUM konfirmasi & generate.

- [ ] **Step 2: Perbarui tabel skill & Knowledge bawaan**

- Baris tabel "Diskusi & Analisis": tambah `+ lint-outline-bpmn.py (lint anti-halu outline)` di sel BPMN.
- Daftar Knowledge bawaan: entri `references/bpmn-outline-format.md` diperbarui ("kolom Sumber + blok Alur + gerbang persetujuan"); tambah bullet `scripts/lint-outline-bpmn.py — lint anti-halu outline BPMN (istilah teknis, gateway negasi, lane, Sumber; exit 0/1/2)`.

- [ ] **Step 3: Verifikasi konsistensi dokumen**

Run: `grep -n "lint-outline-bpmn\|exit 3\|Disetujui user" skills/nano/SKILL.md | head`
Expected: sub-bagian BPMN, tabel skill, dan Knowledge semuanya menyebut mekanisme baru; tidak ada sisa instruksi "Jangan generate sebelum outline disetujui" yang kini tak punya penjelasan gerbang (paragraf itu diperbarui, bukan dihapus maknanya).

- [ ] **Step 4: Commit**

```bash
git add skills/nano/SKILL.md
git commit -m "docs(nano): SKILL.md — alur BPMN 7 langkah, aturan Sumber/label/gateway/lane, larangan self-approval"
```

---

### Task 8: Sinkron ke `~/.claude` + verifikasi lint berjalan global

**Files:** tidak ada perubahan kode — verifikasi `setup.sh`.

- [ ] **Step 1: Jalankan sinkron**

Run: `./setup.sh`
Expected: langkah "[2/4] Menyalin skill" sukses tanpa error (cp -R menyalin seluruh isi `skills/nano/` — `lint-outline-bpmn.py` ikut otomatis; tidak ada perubahan setup.sh yang diperlukan).

- [ ] **Step 2: Verifikasi salinan global berfungsi**

Run: `ls ~/.claude/skills/nano/scripts/lint-outline-bpmn.py && printf '# BPMN Outline — T\n> Alur: Uji dua kalimat. Ini kalimat kedua.\n> Disetujui user: 2026-12-07, oleh: uji global\n## Lanes\n| Lane | Aktor |\n|------|-------|\n| L1 | Orang |\n## Steps\n| ID | Lane | Tipe | Nama | Sumber |\n|----|------|------|------|--------|\n| S | L1 | start | Mulai | |\n| E | L1 | end | Selesai | |\n## Flows\n| Dari | Ke | Label |\n|------|----|-------|\n| S | E | |\n' > /tmp/lint-global.outline.md && python3 ~/.claude/skills/nano/scripts/lint-outline-bpmn.py /tmp/lint-global.outline.md; echo "exit=$?"`
Expected: file ada; output `OK: …`; `exit=0`.

- [ ] **Step 3: Commit (bila ada perubahan; biasanya tidak ada — checklist saja)**

Tidak ada file berubah → tidak commit; catat hasil verifikasi di pesan task.

---

### Task 9: Pilot kasus nyata — Validasi Level 1 `-v2` (MEMILUKI GERBANG MANUSIA)

**Files:**
- Create: `docs/bpmn/validasi-level-1/sumber/prd-extract.md` (ekstrak PRD §4–§9)
- Create: `docs/bpmn/validasi-level-1/sumber/ocr-diagram.md` (teks OCR 4 diagram + tabel perbandingan 5 pola dari spec §1)
- Create: `docs/bpmn/validasi-level-1/03-alur-validasi-level-1-v2.outline.md` (+ `.bpmn` + `.png`)
- Create: `docs/bpmn/validasi-level-1/pilot-bukti.md` (bukti per pola + vonis user)
- Modify: `docs/nano/state.md` (akhir pekerjaan)

**Interfaces:**
- Consumes: seluruh toolchain Task 1–8; PRD Confluence page `1443692548`; pembanding = teks OCR diagram revisi user (page `1443725315`).
- **Eksekutor: nano UTAMA di sesi (BUKAN subagent)** — Task ini berhenti menunggu jawaban user dua kali (Step 3 & Step 8); subagent tidak bisa berbicara dengan user.

- [ ] **Step 1: Simpan bahan sumber ke repo**

Buat folder `docs/bpmn/validasi-level-1/sumber/`; simpan ekstrak PRD (baca ulang via `read-page.mjs "1443692548"` — bukan salinan /tmp yang bisa hilang) dan teks OCR 4 diagram + tabel 5 pola (unduh ulang PNG dari Confluence bila /tmp sudah dibersihkan, OCR via `attachment-to-text.sh`).

- [ ] **Step 2: Susun outline `-v2` sesuai format baru**

`03-alur-validasi-level-1-v2.outline.md`: blok `> Alur:` (2–4 kalimat, dari PRD §6 langkah 1–6), **2 lane** (`L1 Operator Prodi`, `L2 Sistem PAK`), langkah dari NARASI §6 (bukan penyusunan ulang FR/BR): buka menu/dashboard → (bila PIA belum selesai: nilai PIA) → buka Verifikasi → tab Data Diri (pilih bidang ilmu Sesuai/Disesuaikan + verdict, catatan wajib bila Tidak) → tab Validasi Kegiatan (nilai per kegiatan, massal) → gateway kelengkapan → Simpan validasi (modal konfirmasi, **di lane Operator**) → sistem simpan verdict dosen + kegiatan → status `prodi_selesai` dalam bahasa bisnis ("ubah status usulan menjadi prodi selesai") → selesai. Tiap task/gateway ber-`Sumber` (§6-n / FR-n / BR-n); label TANPA istilah teknis; gateway positif. Langkah yang tidak ditemukan sumbernya → `PERLU-KONFIRMASI` sementara. **Belum ada baris persetujuan.**

- [ ] **Step 3: Lint, lalu berhenti menunggu jawaban user (gerbang 1)**

Run: `python3 ~/.claude/skills/nano/scripts/lint-outline-bpmn.py docs/bpmn/validasi-level-1/03-alur-validasi-level-1-v2.outline.md`
Exit 2 → **bertanya ke user** soal tiap langkah `sumber-kosong`/`perlu-konfirmasi` (jawaban → isi `Sumber` rujukan atau `ASUMSI: …` yang disetujui), ulangi lint sampai exit 0. Exit 1 → perbaiki, ulangi.
**STOP — JANGAN melangkah ke Step 4 sebelum lint exit 0.**

- [ ] **Step 4: Tampilkan outline + `Alur` ke user, minta konfirmasi (gerbang 2 — WAJIB eksplisit)**

Tampilkan tabel outline lengkap + ringkasan Alur + penekanan mapping lane & cabang gateway. Tunggu jawaban setuju user di percakapan. Revisi diminta user → ulangi Step 3–4.

- [ ] **Step 5: Tulis baris persetujuan (hanya setelah Step 4 lolos)**

`> Disetujui user: <hari ini>, oleh: <nama user>` (tanyakan nama bila belum diketahui; dilarang `nano`).

- [ ] **Step 6: Generate → validate → render**

```bash
node ~/.claude/skills/nano/scripts/generate-bpmn.mjs docs/bpmn/validasi-level-1/03-alur-validasi-level-1-v2.outline.md -o docs/bpmn/validasi-level-1/03-alur-validasi-level-1-v2.bpmn
python3 ~/.claude/skills/nano/scripts/validate-bpmn.py docs/bpmn/validasi-level-1/03-alur-validasi-level-1-v2.outline.md docs/bpmn/validasi-level-1/03-alur-validasi-level-1-v2.bpmn   # wajib 10/10 PASS exit 0
node ~/.claude/skills/nano/scripts/render-bpmn.mjs --files docs/bpmn/validasi-level-1/03-alur-validasi-level-1-v2.bpmn --out docs/bpmn/validasi-level-1/
```
Expected: `OK → …` · validator `Rule 1..10: PASS` · PNG terlahir. (Exit 3 di sini = gerbang terbukti bekerja; perbaiki persetujuan, jangan bypass.)

- [ ] **Step 7: Susun `pilot-bukti.md` — bukti per pola (teks)**

Tabel 5 pola spec §1, tiap baris: pola · bukti di outline v2 (kutip langkah/label) · pembanding OCR revisi user · status (hilang/masih). Pola: (1) label bersih vs `TECH_TERMS`; (2) posisi langkah simpan vs FR-6; (3) pertanyaan & label gateway; (4) tabel Lanes; (5) langkah pertama setelah start.

- [ ] **Step 8: Minta vonis user (gerbang 3) — nano tidak memvonis visual**

Serahkan PNG + `pilot-bukti.md`; user memeriksa visual & menyatakan lolos/tidak. Bila tidak lolos → catat temuan, kembali ke Step 2 dengan versi `-v3`.

- [ ] **Step 9: Commit + perbarui `state.md`**

```bash
git add docs/bpmn/validasi-level-1/
git commit -m "pilot(nano-bpmn): Validasi Level 1 -v2 — bukti anti-halu 5 pola + vonis user"
```
Perbarui `docs/nano/state.md` (fase selesai, keputusan, pelajaran) — konvensi nano akhir sesi.

---

## Self-Review (dijalankan penulis plan — hasil)

1. **Spec coverage:** G1 gerbang → Task 5 · G2 Sumber+berhenti-tanya → Task 1/3 (+pipeline Task 6/7) · G3 istilah → Task 4 · G4 gateway/lane → Task 4 · G5 Alur → Task 3 · G6 pilot → Task 9 · format ref → Task 6 · SKILL.md → Task 7 · setup → Task 8 · kejujuran §5.7 → Task 6/7 docs + Global Constraints. Tidak ada butir spec tanpa task.
2. **Step scan:** tiap step satu aksi dengan hasil cekable; tidak ada badan kode yang sekadar transkrip (implementasi ditulis sebagai signature+nilai pin).
3. **Type consistency:** `sumber`/`has_sumber` (py) ↔ `sumber`/`hasSumber` (js) konsisten lintas task; `TECH_TERMS` hanya di `bpmn_lib.py`; konvensi level lint (`fail`/`need-user`/`warn`) dipakai Task 3 & 4 sama.
4. **Review Focus:** kelima mode punya test di task pemiliknya (lihat daftar atas).
5. **Proporsi:** plan ±1.4× panjang spec — tanpa transkrip program.
