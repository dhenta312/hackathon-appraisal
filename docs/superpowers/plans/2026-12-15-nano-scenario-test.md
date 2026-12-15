# Pengujian Berbasis Skenario nano — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kemampuan fase Dokumentasi nano untuk menguji aplikasi pre-release berbasis outline skenario yang disetujui user — eksekusi agentic (UI via browser-driver script, API via curl, data via SQLite/API baca) — menghasilkan bukti results terstruktur + 1 report QA TEST (docx+pdf) dengan vonis GO/NO-GO deterministik.

**Architecture:** Hybrid (desain §4-C): eksekusi agentic oleh AI, dokumentasi deterministik oleh script. Toolchain mengikuti pola BPMN (`references/` format source-of-truth → parser/validator → generator): outline Markdown diparse Python, browser dikendarai via driver CLI (Playwright `connectOverCDP` ke Chrome persisten — state login antar perintah), AI menulis `results.json` inkremental, generator Python merakit docx (python-docx) + HTML → PDF (Chrome headless).

**Tech Stack:** Python 3 stdlib + `python-docx` + `pypdf`; Node ESM + `playwright-core` (resolve dari cwd aplikasi frontend, terpasang 1.64.1); Chrome headless (CDP `--remote-debugging-port=9222`, print-to-pdf).

**Spec:** `docs/superpowers/specs/2026-12-15-nano-scenario-test-design.md` (plan ini berargumen dari spec — executor wajib membaca keduanya)

## Global Constraints

- **Text-only:** tidak ada byte gambar yang pernah masuk konteks model — driver/generator hanya mencetak teks & menulis file PNG ke disk; screenshot diverifikasi user, bukan nano (spec §3).
- **Versi berpasangan:** outline + results + report berbagi nama dasar, revisi `-v2` dst, artefak lama TIDAK pernah ditimpa (spec §5).
- Pesan error satu baris, bahasa Indonesia, dengan exit code: 0 sukses · 1 error input (pola `generate-bpmn.mjs`).
- Python: stdlib + `python-docx` + `pypdf` saja. Node: `playwright-core` resolve via `createRequire` dari **cwd pemanggil** (dari `frontend/` aplikasi target) — tanpa dependensi baru di skill.
- Port lokal kanonik repo ini: frontend `http://localhost:4300`, API `http://127.0.0.1:8002/api` (harus cocok `frontend/src/app/api-url.ts` — URL API ter-compile ke build). Port 4200 milik proyek lain, jangan disentuh.
- Kredensial TIDAK pernah masuk git: profil environment file terpisah gitignored; generator hanya menerima label environment sebagai argumen string (`--env-label`), tidak pernah mem-parse kredensial.
- Verdict rule (spec §5, diterapkan generator): ada FAIL `blocker`/`critical` **atau** ada skenario `BLOCKED` → **NO-GO**; hanya FAIL `major`/`minor` → **GO dengan catatan**; selainnya → **GO**.
- Work di repo `skills/nano/` (bukan salinan `~/.claude` langsung); sinkron ke `~/.claude/skills/nano/` via `./setup.sh` di akhir.

## Review Focus

Input yang paling likely menggigit user, dan test yang menahannya:

1. **Teks langkah mengandung `|`** (mis. "isi |password| salah") — parser tidak boleh salah kolom. → test escape `\|` di Task 1.
2. **Results tidak lengkap / tidak setia outline** (FAIL tanpa severity atau tanpa screenshot; PASS tanpa bukti; id skenario outline tak ada di results; file screenshot path salah) — generator harus MENOLAK dengan pesan per-id, bukan menghasilkan report cacat. → test di Task 3.
3. **Run mati di tengah** — hasil skenario yang sudah selesai tetap ada (results ditulis inkremental), skenario yang belum dieksekusi ditolak generator dengan daftar id yang hilang. → test di Task 3.
4. **Chrome/CDP belum jalan atau URL salah** — driver memberi pesan satu baris yang bisa ditindaklanjuti ("Chrome debug port tidak merespons di …; jalankan: …"), bukan stack trace. → test di Task 2.
5. **Halaman menyimpang saat eksekusi** (elemen tak ketemu, navigasi gagal) — driver keluar exit 1 dengan URL saat itu + petunjuk `snapshot` untuk melihat kondisi halaman. → test di Task 2.

---

### Task 1: Format outline skenario + parser/validator Python

**Files:**
- Create: `skills/nano/references/test-scenario-outline-format.md`
- Create: `skills/nano/scripts/test-lib.py`
- Test: `skills/nano/test/test_test_outline.py`

**Interfaces:**
- Produces: `parse_outline(path: str) -> dict` (key: `title`, `approved`, `env`, `scenarios: [{id, nama, tipe, prioritas, sumber, langkah: [{no, langkah, expected}], datachecks: [{verifikasi, via, expected}]}]`, `docgaps: [{dokumen, kenyataan, dampak}]`), `class OutlineError(Exception)`, `validate_outline(parsed: dict) -> list[str]` (daftar pesan; kosong = valid). Dipakai generator di Task 3.
- Produces: dokumen format yang jadi kontrak penulisan outline oleh AI (eksekusi) — tabel diidentifikasi **by nama header** (pola `bpmn-outline-format.md` §1).

- [ ] **Step 1: Tulis dokumen format** `references/test-scenario-outline-format.md` — struktur persis:

```markdown
# Test Outline — [Nama Sistem] v[versi]
> Disetujui user: YYYY-MM-DD, oleh: (nama)
> Profil environment: local — frontend http://localhost:4300, api http://127.0.0.1:8002/api

## Skenario
| ID | Nama | Tipe | Prioritas | Sumber |
|----|------|------|-----------|--------|
| S01 | Login dengan password salah | UI | kritis | doc |

## Langkah — S01: Login dengan password salah
| No | Langkah | Expected |
|----|---------|----------|
| 1 | Buka halaman /login | Form login tampil |

## DataChecks — S01
| Verifikasi | Via | Expected |
|------------|-----|----------|
| Attempt login tercatat | api: GET /api/login-attempts | status 200, data berisi |

## DocGaps
| Dokumen bilang | Kenyataan saat eksplorasi | Dampak |
|----------------|---------------------------|--------|
| Fitur ekspor PDF | Tidak ditemukan di app | Temuan awal |
```

  Aturan di dokumen: tabel by nama header · `Langkah — <ID>: <nama>` wajib ada untuk **tiap** baris Skenario · `Expected` tidak boleh kosong · `Tipe` ∈ `UI|API|DATA` · `Prioritas` ∈ `kritis|normal` · `Sumber` ∈ `doc|eksplorasi` · `DataChecks`/`DocGaps` opsional · escape `\|` di dalam sel · status `SKIPPED` ditulis di results (bukan outline) dengan alasan · satu sesi uji = satu file, versi `-v2` dst.

- [ ] **Step 2: Tulis test gagal** `test_test_outline.py` (unittest, pola `test_outline_parser.py`):

```python
def test_parse_outline_valid(self):        # fixture inline (textwrap.dedent): 2 skenario
    # UI dgn 2 langkah + 1 datacheck; API tanpa browser; ada 1 docgap
    parsed = parse_outline(path)
    assert parsed["scenarios"][0]["id"] == "S01"
    assert parsed["scenarios"][0]["langkah"][1]["expected"] == "..."

def test_pipe_dalam_sel_tidak_merusak_kolom(self):
    # sel berisi "isi \|password\| salah" → kolom tetap benar, nilai berisi '|password|'

def test_validate_menolak(self):
    # expected kosong → pesan menyebut ID + no langkah
    # tipe "E2E" → pesan menyebut Tipe yang diizinkan
    # skenario S02 tanpa tabel Langkah → pesan menyebut S02
    # langkah merujuk DataChecks via yang tak ada → lolos (opsional), bukan error
```

- [ ] **Step 3: Jalankan test — verify FAIL** — Run: `python3 -m unittest skills/nano/test/test_test_outline.py -v` → Expected: FAIL (`ModuleNotFoundError: test_lib` / fungsi belum ada)
- [ ] **Step 4: Implementasi** `test-lib.py` — parser tabel Markdown by header name (port konvensi `bpmn_lib.py`: split `|`, strip, unescape `\|`); `validate_outline` menerapkan semua aturan dokumen format; pesan error bahasa Indonesia menyebut ID/no.
- [ ] **Step 5: Jalankan test — verify PASS** — Run yang sama → Expected: OK
- [ ] **Step 6: Commit** — `git add skills/nano/references/test-scenario-outline-format.md skills/nano/scripts/test-lib.py skills/nano/test/test_test_outline.py && git commit -m "feat(nano-test): format outline skenario + parser/validator"`

### Task 2: Browser driver CLI (Playwright via CDP persisten)

**Files:**
- Create: `skills/nano/scripts/test-driver.mjs`
- Test: `skills/nano/test/test-driver.test.mjs`

**Interfaces:**
- Produces (kontrak CLI, dipakai AI saat eksekusi — Task 6): semua perintah **cetak teks saja**, exit 0 sukses / 1 gagal:
  - `goto <url>` → cetak `OK <url> → <url-akhir> [<title>]`
  - `click <selector>` · `fill <selector> <teks>` · `press <key>` → `OK`
  - `snapshot` → cetak aria-snapshot YAML halaman (`page.locator('body').ariaSnapshot()`)
  - `shot <path.png> [--full]` → **tulis file**, cetak `OK <path> <WxH>` (tanpa data gambar)
  - `storage <key> <value>` → set localStorage origin saat ini (untuk inject token)
  - `wait <selector>` · `url` · `console` (log/error halaman) · `close`
  - Koneksi: env `NANO_CDP_URL` (default `http://127.0.0.1:9222`); resolve `playwright-core` via `createRequire(process.cwd() + '/package.json')` — dijalankan dari `frontend/` aplikasi target.
  - Gagal koneksi → `Chrome debug port tidak merespons di <url>; jalankan dulu: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --remote-debugging-port=9222 about:blank` (exit 1).
  - Elemen tak ketemu → `GAGAL: <selector> tidak ditemukan di <url-saat-ini>; cek: node test-driver.mjs snapshot` (exit 1).

- [ ] **Step 1: Tulis test gagal** `test-driver.test.mjs` (node:test): test start **http server fixture** (HTML: input `#email`, input `#pass`, button `#login`, div `#panel` muncul setelah klik) lalu spawn driver sebagai subprocess **tanpa** Chrome (verbatim):

```js
// test_koneksi_gagal: execFile node test-driver.mjs ["goto","http://127.0.0.1:1/"],
//   env {NANO_CDP_URL:"http://127.0.0.1:1"} → exit 1, stderr match /tidak merespons/
```

  dan (bagian kedua, butuh Chrome headless di port 9333 via env `NANO_CDP_URL` — **skip test jika Chrome tidak ada** di `/Applications/Google Chrome.app`): `goto` fixture → `fill #email` → `click #login` → `snapshot` stdout match `/panel/` → `shot /tmp/...png` → assert file ada & size > 0 & stdout match `/OK .* \d+x\d+/`; `click #tidak-ada` → exit 1 + pesan `tidak ditemukan`.
- [ ] **Step 2: Jalankan — verify FAIL** — Run: `node --test skills/nano/test/test-driver.test.mjs` → Expected: FAIL (file driver belum ada)
- [ ] **Step 3: Implementasi** `test-driver.mjs`: parse argv, `connectOverCDP(NANO_CDP_URL)` → ambil context/page pertama (atau `context.newPage()`), dispatch perintah, **semua output text**; tangkap error → satu baris + exit 1.
- [ ] **Step 4: Jalankan — verify PASS** (test koneksi-gagal wajib lulus; bagian Chrome lulus/skip sesuai lingkungan)
- [ ] **Step 5: Commit** — `git add skills/nano/scripts/test-driver.mjs skills/nano/test/test-driver.test.mjs && git commit -m "feat(nano-test): browser driver CLI via CDP persisten (teks-only)"`

### Task 3: Generator report QA TEST (docx) + validasi results

**Files:**
- Create: `skills/nano/scripts/generate-test-report.py`
- Test: `skills/nano/test/test_generate_test_report.py`

**Interfaces:**
- Consumes: `parse_outline`, `OutlineError` dari Task 1 (import `test_lib`).
- Produces: `node`-style CLI `python3 generate-test-report.py --outline <f> --results <f> --tester "<nama>" --date YYYY-MM-DD --env-label "<teks>" --out <base>` → menulis `<base>.docx` (+ `<base>.html` di Task 4); exit 0 / 1 error. Fungsi inti: `compute_verdict(results: dict) -> tuple[str, str]` (vonis, alasan) dan `validate_results(parsed_outline, results: dict) -> list[str]`.

- [ ] **Step 1: Tulis test gagal** `test_generate_test_report.py` — fixtures: outline 3 skenario (S01 UI PASS, S02 UI FAIL critical, S03 API PASS) + results JSON sesuai skema:

```python
RESULTS_SKEMA = {
  "sistem": "...", "versi": "v1.0",
  "scenarios": [{
    "id": "S01", "nama": "...", "tipe": "UI", "status": "PASS",
    "langkah_dijalankan": ["buka /login", "isi form"], "hasil_aktual": "...",
    "langkah_reproduksi": [], "screenshots": ["shots/s01-final.png"],
    "bukti_api": "", "bukti_data": "", "catatan": ""
  }, { "id": "S02", "status": "FAIL", "severity": "critical", ... },
     { "id": "S03", "tipe": "API", "status": "PASS", ... }]}
```

  Assertions (buka ulang docx via python-docx):
  - `test_verdict_no_go_karena_critical` — paragraf/table berisi `NO-GO` + alasan menyebut `S02`
  - `test_tabel_metadata_lengkap` — table 1 memuat Tester/Testing Date/Environment/Scenario/Description + nilai argumen
  - `test_success_error_skipped_tables` — Success berisi S01,S03 dgn pill hijau (shading `E6F4EA`, teks `1E7B34`); Error berisi S02 + severity + langkah reproduksi; **S02 TIDAK ada di Success**
  - `test_screenshot_tanam_per_skenario` — `len(doc.inline_shapes) == 3` (1 representatif per skenario ber-screenshot; S02 pakai screenshot momen gagal)
  - `test_validate_results_menolak`: FAIL tanpa `severity` → pesan sebut `S02`; PASS tanpa `screenshots` → pesan; id outline tak ada di results → pesan daftar id hilang; path screenshot tak ada di disk → pesan; `BLOCKED` tanpa alasan → pesan
  - `test_verdict_rules`: FAIL major saja → `GO dengan catatan`; ada BLOCKED → `NO-GO`; semua PASS → `GO`
- [ ] **Step 2: Jalankan — verify FAIL** — Run: `python3 -m unittest skills/nano/test/test_generate_test_report.py -v` → FAIL (modul belum ada)
- [ ] **Step 3: Implementasi** `generate-test-report.py`: baca outline (`test_lib`) + results JSON → `validate_results` (semua pesan sekaligus, exit 1 bila ada) → `compute_verdict` → susun docx python-docx **pola `QA-Test-Report.docx`** (tabel dengan `columnWidths` + width per cell DXA, shading `CLEAR`): metadata table · Success Scenario (`No|Test Case|Steps|Expected Result|Actual Result|Status|Screenshot`, pill per status: PASS hijau `E6F4EA`/`1E7B34`, FAIL merah `FCE8E6`/`C5221F`, BLOCKED kuning `FEF7E0`/`B06000`, SKIPPED abu `F1F3F4`/`5F6368`) · Error Scenario (temuan + DocGaps sebagai baris pill kuning) · Tidak Diuji (SKIPPED) · vonis di atas. Screenshot representatif = `screenshots[-1]` untuk PASS, screenshot momen gagal (field `screenshots[0]` yang ditandai gagal / fallback pertama) untuk FAIL — gambar `width=Inches(2.4)` di sel Screenshot. PNG fixture dibuat test via Pillow? — **tidak**: fixture PNG ditulis sebagai byte PNG minimal (konstanta 1×1 px) ke tmp.
- [ ] **Step 4: Jalankan — verify PASS**
- [ ] **Step 5: Commit** — `git add skills/nano/scripts/generate-test-report.py skills/nano/test/test_generate_test_report.py && git commit -m "feat(nano-test): generator QA TEST docx + validasi results + verdict"`

### Task 4: Report HTML + PDF (Chrome headless)

**Files:**
- Modify: `skills/nano/scripts/generate-test-report.py` (tambah `--pdf`, builder HTML)
- Test: `skills/nano/test/test_generate_test_report.py` (tambah class test)

**Interfaces:**
- Produces: flag `--pdf` → menulis `<base>.html` (self-contained: CSS print `@page A4`, gambar **base64 inline**) lalu render via Chrome headless `--headless=new --no-pdf-header-footer --print-to-pdf=<base>.pdf file://<base>.html`; Chrome dicari di `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` → bila tidak ada: pesan satu baris + keluar 1 (docx & html tetap tertulis).

- [ ] **Step 1: Tambah test gagal** — `test_html_dan_pdf`: jalankan generator dgn `--pdf` pada fixture Task 3 → `<base>.html` ada & berisi `NO-GO` + `data:image/png;base64` (tanpa path relatif rusak); `<base>.pdf` ada → `pypdf` baca: `len(reader.pages) >= 1`, teks halaman 1 mengandung nama sistem; **tanpa** karakter `**` literal.
- [ ] **Step 2: Jalankan — verify FAIL** (flag `--pdf` belum ada)
- [ ] **Step 3: Implementasi** builder HTML (tabel + pill warna sama dgn docx, embed base64) + pemanggilan Chrome subprocess; skip render bila Chrome absen (error jelas).
- [ ] **Step 4: Jalankan — verify PASS** (PDF test skip bila Chrome tidak ada; HTML test wajib lulus)
- [ ] **Step 5: Commit** — `git commit -am "feat(nano-test): report HTML self-contained + PDF via Chrome headless"`

### Task 5: Dokumentasi SKILL.md + sinkronisasi + regresi penuh

**Files:**
- Modify: `skills/nano/SKILL.md` (fase Dokumentasi)
- Modify: `docs/nano/state.md` (catat progres — diisi saat eksekusi, bukan sekarang)

**Interfaces:**
- Produces: kontrak alur bagi AI eksekutor (dipakai Task 6): sub-bagian **"Pengujian berbasis skenario (pre-release)"** di fase Dokumentasi.

- [ ] **Step 1: Tulis sub-bagian SKILL.md** — isi wajib: alur end-to-end (spec §6.6 verbatim: pilih profil → cek app → reset seed berkonfirmasi → docs+eksplorasi → outline → KONFIRMASI → eksekusi inkremental → generator → review user → tawaran format/Confluence); perintah yang eksak:

```bash
# 0. Chrome persisten (sekali per sesi)
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new \
  --remote-debugging-port=9222 --user-data-dir=/tmp/nano-test-chrome about:blank &
# 1. Validasi outline sebelum eksekusi
python3 ~/.claude/skills/nano/scripts/test-lib.py <outline.md>          # mode CLI: cetak OK / error
# 2. Eksekusi (dari frontend/ aplikasi) — per langkah, contoh:
cd frontend && node ~/.claude/skills/nano/scripts/test-driver.mjs goto http://localhost:4300/login
node ~/.claude/skills/nano/scripts/test-driver.mjs snapshot
node ~/.claude/skills/nano/scripts/test-driver.mjs shot ../docs/testing/<sistem>/v1/screenshots/s01-01.png
# 3. Report
python3 ~/.claude/skills/nano/scripts/generate-test-report.py --outline <f> --results <f> \
  --tester "<nama>" --date YYYY-MM-DD --env-label "local (frontend :4300, api :8002)" \
  --out docs/testing/<sistem>/v1/QA-Test-Report --pdf
```

  plus: skema results.json (field per skenario, status enum, severity enum, kewajiban bukti), aturan results inkremental (tulis ulang file setelah tiap skenario), profil environment gitignored (format bebas-md, field: frontend_base/api_base/db/login/kredensial), aturan environment non-lokal (dev/staging = verifikasi data via **API baca-saja**, tanpa sentuh DB; reset seed hanya untuk local), kendala text-only, jalur lama spec-Playwright tetap sebagai alternatif regresi, update tabel "Skill yang dipanggil nano" & daftar Knowledge bawaan (reference format + 3 script).
- [ ] **Step 2: Tambah mode CLI ke `test-lib.py`** — `python3 test-lib.py <outline.md>` → `OK: N skenario, M docgap` / error exit 1 (dipakai manusia & AI sebelum eksekusi).
- [ ] **Step 3: Regresi penuh** — Run: `python3 -m unittest discover -s skills/nano/test -v && node --test skills/nano/test/` → Expected: semua PASS (test lama BPMN tidak rusak)
- [ ] **Step 4: Sinkron ke `~/.claude`** — Run: `./setup.sh` (dari root repo) → verify: `ls ~/.claude/skills/nano/scripts/test-driver.mjs` ada
- [ ] **Step 5: Commit** — `git add skills/nano/SKILL.md skills/nano/scripts/test-lib.py && git commit -m "docs(nano): alur pengujian berbasis skenario di fase Dokumentasi"`

### Task 6: Pilot end-to-end di app penilaian (definition of done v1)

**Files:**
- Create: `docs/testing/penilaian/v1/` → `penilaian.outline.md` · `penilaian.results.json` · `screenshots/*.png` · `QA-Test-Report.docx` · `QA-Test-Report.pdf`

**Interfaces:**
- Consumes: seluruh toolchain Task 1–5 + persetujuan user di 3 checkpoint (outline, reset seed, review report).

- [ ] **Step 1: Siapkan app** — cek dependency (`frontend/node_modules`, `backend/vendor`, `.env`+key+sqlite) → **minta konfirmasi user** → start backend (`php artisan serve --port=8002`) + frontend (`ng serve --port 4300`) di background → verify: `curl http://127.0.0.1:8002/api/...` merespons.
- [ ] **Step 2: Reset seed** — **minta konfirmasi user** (destruktif) → `php artisan migrate:fresh --seed` → verify akun seed bisa login via API.
- [ ] **Step 3: Susun outline** — baca PRD/dokumen penilaian + eksplorasi via driver (`goto`/`snapshot`) → tulis outline (≥ alur kritis: login sukses/gagal, alur menilai rekan end-to-end, simpan draf, verifikasi data via DataChecks; DocGaps dari eksplorasi) → jalankan `test-lib.py` sampai `OK` → **tampilkan ke user, MINTA PERSETUJUAN**.
- [ ] **Step 4: Eksekusi** — per skenario urut outline: driver (UI) / curl (API) / `sqlite3 backend/database.sqlite` atau API baca (DataChecks) → tulis `penilaian.results.json` **inkremental** (rewrite setelah tiap skenario) → screenshot ke `screenshots/` per langkah kunci.
- [ ] **Step 5: Generate report** — perintah generator dengan `--pdf` → verify: exit 0, verdict konsisten dgn results, `pypdf` halaman ≥ 1.
- [ ] **Step 6: Review user** — serahkan docx+pdf + folder screenshots → **user cek visual** (nano text-only) → catat umpan balik; revisi = versi `-v2` (artefak v1 tidak ditimpa).
- [ ] **Step 7: Commit artefak + state.md** — `git add docs/testing/penilaian/ docs/nano/state.md && git commit -m "test(penilaian): pilot pengujian berbasis skenario v1"`

---

## Catatan eksekusi

- Task 1→3 bergantung interface (`parse_outline`, skema results) — kerjakan berurutan; Task 2 independen, boleh paralel.
- Task 6 butuh user (3 checkpoint) — jangan diotomasi penuh.
- Test suite akhir wajib: `python3 -m unittest discover -s skills/nano/test` + `node --test skills/nano/test/` — semua hijau sebelum Task 5 Step 4.
