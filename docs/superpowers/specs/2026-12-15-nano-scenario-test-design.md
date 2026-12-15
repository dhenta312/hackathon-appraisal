# Desain: Pengujian Berbasis Skenario pada Skill nano (Eksekusi Agentic + Bukti Screenshot + Report QA TEST)

**Tanggal:** 2026-12-15 · **Status:** draft untuk persetujuan
**Sasaran:** skill nano (`~/.claude/skills/nano/`, sinkron dari repo `skills/nano/`) — kemampuan fase **Dokumentasi**

## 1. Intent & latar

Kondisi sekarang: "automated test" nano berarti AI menulis spec Playwright dulu
(`frontend/e2e/penilaian.spec.ts`, 1 alur), menjalankannya, lalu merangkai report via
skill `generating-test-reports`. Persoalannya:

- **Skenario hidup sebagai kode.** Menambah/mengubah skenario berarti menulis & memperbaiki
  spec — lambat, dan justru menarik beban kerja ke arah yang ingin dipercepat.
- **Coveragenya tipis** karena menulis spec per alur itu mahal.

Kebutuhan user (disepakati di sesi brainstorming 2026-12-15):

1. Untuk **aplikasi yang hendak rilis** — pengujian berperan sebagai *release gate*, report
   dibaca stakeholder untuk memutuskan rilis/tidak.
2. **Skenario tidak sepenuhnya ditulis user** — AI menyusunnya untuk mempercepat kerja.
3. AI **mengeksekusi** berdasarkan skenario, **mencatat temuan disertai screenshot**,
   mencatat yang lolos sebagai **aman**, dan semuanya terkumpul jadi **satu dokumen test
   report**.
4. Cakupan **UI + API + verifikasi data** (opsi paling menyeluruh dari tiga yang ditawarkan).
5. Target bisa **lokal** (sekarang) atau **server dev/staging** di luar lokal (nanti,
   perlu login).

Kendala lingkungan yang membentuk desain (pola yang sama dengan perbaikan BPMN 2026-12-07):

- nano berjalan di gateway text-only — **tidak bisa melihat screenshot**. Penilaian saat
  eksekusi harus dari bukti tekstual (snapshot aksesibilitas/DOM, output API/DB);
  screenshot adalah **bukti untuk pembaca manusia**, dan cek visual akhir milik user.
- Sesi AI bisa mati di tengah run panjang → hasil harus **tertulis inkremental**, bukan
  hanya hidup di percakapan.

## 2. Goals / non-goals / anti-goals

**Goals**

- **G1 — Scenario-driven dua tahap:** AI menyusun outline skenario dari **dokumen
  (PRD/FSD/BPMN) sebagai sumber utama** + **eksplorasi app untuk validasi** → outline
  direview & disetujui user → baru eksekusi (pola outline→konfirmasi yang sudah terbukti
  di BPMN).
- **G2 — Eksekusi agentic menyeluruh:** per skenario, AI mengendarai browser (Playwright
  MCP), memeriksa API (HTTP langsung), dan memverifikasi efek data (DB lokal via MCP
  `database-query`; staging via endpoint API baca-saja).
- **G3 — Bukti tercatat deterministik:** tiap skenario menghasilkan entri results
  terstruktur — PASS (aman) atau temuan (FAIL/BLOCKED) lengkap dengan severity, langkah
  reproduksi, path screenshot, dan bukti API/data. Ditulis inkremental selama eksekusi.
- **G4 — Satu dokumen report:** generator deterministik merakit report QA TEST (docx + pdf)
  dari outline + results — format mengikuti template QA TEST yang sudah baku (metadata
  table; tabel Success Scenario; tabel Error Scenario; screenshot tertanam per baris).
- **G5 — Multi-environment:** profil environment (`local` sekarang; `dev`/`staging`
  nanti) menyimpan baseURL, cara login, kredensial — di file terpisah yang gitignored.
- **G6 — Tersedia untuk seluruh tim:** alur, format outline, format results, dan
  generator tercatat di SKILL.md + references, sehingga anggota tim mana pun menghasilkan
  proses & report yang sama.

**Non-goals (v1)**

- Tidak menghasilkan spec Playwright otomatis (regresi cepat) — fase 2 opsional setelah
  v1 stabil.
- Tidak ada integrasi CI/CD.
- Tidak menjalankan PHPUnit suite penuh — verifikasi API cukup via HTTP langsung.
- Tidak ada setup/teardown data uji otomatis — memakai data seed/akun yang tersedia.
- Tidak mengubah fase nano lain (PRD/FSD/BPMN/user manual tidak tersentuh); skill
  `generating-test-reports` & format QA TEST tetap jadi acuan format report.

**Anti-goals (gagal meski teknisnya jalan)**

- Eksekusi tanpa outline yang disetujui user — mengulang kesalahan "satu lempar".
- Penilaian PASS/FAIL dari kesan tanpa bukti yang tertulis di file results.
- Report dirakit manual per run (inkonsisten antar run, tidak bisa dirakit ulang).
- Kredensial environment masuk git.

## 3. Kendala

- **Text-only:** penilaian eksekusi wajib dari snapshot aksesibilitas/DOM + output
  API/DB. Verifikasi visual screenshot = user, di akhir (pola PNG BPMN).
- **Run bisa terputus:** results ditulis per skenario segera setelah skenario selesai.
- **App target harus hidup** sebelum eksekusi: cek dependency & minta konfirmasi (pola
  "Jalankan demo app"), lalu start backend+frontend bila lokal.
- **Staging:** verifikasi data hanya lewat API baca-saja (atau izin eksplisit user untuk
  akses lain); tidak pernah menulis data di lingkungan bersama tanpa konfirmasi.

## 4. Pendekatan yang dipertimbangkan

- **A — Full agentic tanpa jejak:** tambah Playwright MCP, AI langsung eksekusi dari
  daftar skenario. Paling sedikit kode, paling adaptif, tapi run panjang tanpa jejak
  (mati di tengah = hilang semua), hasil antar-run bervariasi, report dirakit manual.
- **B — Harness deterministik, AI jadi juri:** bangun runner Node+Playwright; outline
  diparse jadi langkah terstruktur (goto/fill/klik by-label) dieksekusi mesin →
  `results.json` → AI menilai. Cepat & murah untuk regresi, tapi langkah terikat
  selektor — UI sedikit berubah patah, AI tak bisa bereaksi saat kondisi tak terduga;
  rawan false-fail untuk pengujian pre-release yang kaya kejutan.
- **C — Hybrid bertahap (DIPILIH):** eksekusi **agentic** (dari A) + dokumentasi
  **deterministik** (dari B): AI wajib mencatat tiap hasil ke file results terstruktur,
  generator merakit report dari data itu. Run mati di tengah tetap meninggalkan jejak;
  report selalu bisa dirakit ulang dari data sama; fleksibilitas AI tetap utuh.
  Trade-off: membangun dua komponen kecil (format results + generator) — pola yang sama
  dengan toolchain BPMN (outline → generate → validate → render).

## 5. Keputusan yang sudah disepakati user

- Cakupan **UI + API + verifikasi data** (opsi 3).
- Sumber skenario: **dokumen sumber utama + eksplorasi untuk validasi**.
- Environment: **lokal dulu, dev/staging nanti** (perlu login).
- Pendekatan **C**.
- **Expected result eksplisit** di tiap langkah skenario, direview user sebelum eksekusi.
- Temuan diberi **severity** (blocker/critical/major/minor) + langkah reproduksi.
- Pola **versi berpasangan** ala BPMN: outline + results + report berbagi nama dasar,
  revisi = `-v2` dst, artefak lama tidak ditimpa.
- **Vonis rilis eksplisit GO/NO-GO** di report — dihitung **deterministik** oleh generator
  dari aturan severity (ada FAIL blocker/critical → **NO-GO**; hanya major/minor →
  **GO** dengan catatan). Aturan tertulis di referensi, bukan opini AI saat eksekusi.
- **Run lokal diawali reset seed:** `php artisan migrate:fresh --seed` **dengan konfirmasi
  user tiap kali** (destruktif terhadap DB lokal, terkontrol; pola yang sudah dipakai
  skill `generating-test-reports`) → kondisi awal kanonik, run bisa direproduksi &
  dibandingkan antar versi.
- **Definition of done v1:** toolchain + test suite + dokumentasi **dan satu pilot penuh**
  di app penilaian repo ini (app jalan → outline disetujui user → eksekusi → report
  direview user, termasuk cek visual screenshot).

## 6. Rancangan komponen

### 6.1 Artefak per sesi uji

Direktori hasil uji per sistem (usulan: `docs/testing/<sistem>/`), berisi pasangan
versi: `nn-skenario.outline.md` · `nn-results.md|json` · `nn-screenshots/` ·
`nn-QA-Test-Report.docx|.pdf`.

### 6.2 Outline skenario (`references/test-scenario-outline-format.md`)

Format tabel ala `bpmn-outline-format.md` (source of truth generator/parser):

- **Header metadata:** nama sistem, profil environment, dokumen sumber (PRD/FSD/BPMN),
  tanggal, versi.
- **Tabel `Scenarios`:** No · Nama skenario · Tipe (`UI`/`API`/`DATA`) · Prioritas
  (kritis/normal) · Sumber (`doc`/`eksplorasi`).
- **Tabel `Steps` per skenario:** No · Langkah (bahasa manusia) · Expected result.
- **Tabel `DataChecks`** (bila skenario butuh verifikasi data): Apa yang diverifikasi ·
  Via (DB/API) · Expected.
- **Bagian `DocGaps`:** fitur yang disebut dokumen tapi tidak ditemukan saat eksplorasi
  (atau berperilaku lain) — gap ini sendiri menjadi temuan awal yang dilaporkan.
- Skenario out-of-scope eksekusi agentic (mis. butuh perangkat fisik/email keluar)
  ditandai `SKIPPED` dengan alasan — tidak dibungkam.

### 6.3 File results

Per skenario: `id`, `nama`, `tipe`, `status` (`PASS`/`FAIL`/`BLOCKED`/`SKIPPED`),
`severity` (untuk gagal), `langkah_dijalankan`, `hasil_aktual`, `langkah_reproduksi`,
`paths` screenshot, bukti API/data ringkas (request/respons penting), `catatan`.
Ditulis inkremental — segera setelah tiap skenario selesai dieksekusi.

### 6.4 Generator report

Satu perintah CLI: outline + results + profil environment → **QA TEST report**
(docx via pola python-docx yang sudah terbukti, + PDF). Isi:

- **Metadata table** (Tester · Testing Date · Environment · Scenario · Description)
  + **vonis rilis GO/NO-GO** hasil hitungan deterministik dari aturan severity.
- **Tabel Success Scenario:** `No | Test Case | Steps | Expected Result | Actual Result |
  Status | Screenshot` — **satu baris per skenario** (format QA TEST utuh); kolom
  Screenshot menanam **1 screenshot representatif** (kondisi akhir untuk PASS, momen
  gagal untuk FAIL/BLOCKED) — set lengkap tetap tersimpan di `screenshots/` dan
  dirujuk di results.
- **Tabel Error Scenario:** temuan + severity + langkah reproduksi + screenshot.
  **DocGaps masuk di sini** sebagai temuan (gap dokumen-vs-realita, pill kuning,
  sel Screenshot boleh "—").
- **Tabel kecil "Tidak Diuji (SKIPPED)":** skenario yang dilewati + alasannya —
  tidak dibungkam.
- Deterministik: data results sama → dokumen sama.

### 6.5 Profil environment

File gitignored (format ringkas, mis. `.env`-style atau YAML kecil): nama profil,
baseURL, metode login (form / inject token), kredensial, mode cek data (DB lokal /
API baca-saja). Pilih profil di awal sesi; default `local`. Staging = API baca-saja.

### 6.6 Alur sesi uji (end-to-end)

```
pilih profil env → cek app hidup (konfirmasi user; start bila lokal)
  → [khusus local, dengan konfirmasi] reset seed: php artisan migrate:fresh --seed
  → baca docs + eksplorasi app → susun outline (termasuk DocGaps)
  → KONFIRMASI USER (outline)
  → eksekusi per skenario (browser/API/data + screenshot; results inkremental)
  → generator report (docx+pdf, termasuk vonis GO/NO-GO)
  → REVIEW USER (report + cek visual screenshot)
  → opsional: format lain / publish Confluence (tawaran tetap dua, terpisah)
```

### 6.7 SKILL.md

Sub-bagian baru di fase **Dokumentasi**: alur di atas, aturan dua tahap, kendala
text-only, referensi format outline & results, perintah generator, tautan
`generating-test-reports` untuk format report. Alur scenario-driven menjadi **jalur
default** pengujian; jalur lama (AI menulis spec Playwright untuk regresi) **tetap
tersedia sebagai alternatif** — tidak dihapus (call nano, bisa dikoreksi).

### 6.8 Keputusan teknis (call nano dari builder check — bisa dikoreksi)

- **Aturan keras: tidak ada byte gambar yang pernah masuk konteks model** — satu gambar
  inline = seluruh request ditolak gateway (400) dan run panjang mati di tengah. Karena
  itu capture screenshot via **script (Chrome CDP / Playwright script → tulis PNG ke
  disk) sebagai jalur utama**; Playwright MCP hanya dipakai bila terbukti bisa
  konfigurasi file-only. Verifikasi tooling = kriteria penerimaan.
- **Skema profil environment:** `frontend_base` + `api_base` + `db` + metode login
  (form / inject token) + kredensial — URL API **wajib cocok dengan `api-url.ts`**
  frontend karena ter-compile ke build (profil tidak bisa me-redirect aplikasi ke
  port lain). Nilai `local` kanonik repo ini: frontend `http://localhost:4300`, API
  `http://127.0.0.1:8002/api` (port 4200 milik proyek lain).

## 7. Yang tersisa untuk builder

- Skema final file results (JSON vs Markdown) dan bahasa/CLI generator (python-docx
  sudah terbukti untuk QA report; toolchain BPMN memakai Node+Python).
- Detail skema tabel outline final & konvensi penamaan screenshot.
- Detail mekanisme login (form vs inject token) per profil & lokasi file profil
  (field skema sudah diputuskan — lihat 6.8).
- Verifikasi tooling: pastikan jalur capture utama (script CDP/Playwright → file)
  benar-benar tidak pernah mengirim gambar ke konteks model; Playwright MCP dipakai
  hanya bila lolos uji file-only.
- Ukuran & cakupan test suite ala BPMN (parser outline, generator report).
- Template docx report (pola `QA-Test-Report.docx` yang sudah ada di `docs/nano/contoh/`).
- Rencana & pelaksanaan **pilot end-to-end** di app penilaian (bagian definition of
  done v1 — lihat bagian 5).

## 8. Langkah setelah persetujuan

Desain disetujui → lanjut ke `superpowers:writing-plans` (rencana implementasi),
baru pembangunan.
