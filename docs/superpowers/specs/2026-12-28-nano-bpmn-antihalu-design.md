# Desain: Anti-Halu BPMN nano — Gerbang Persetujuan Wajib + Lint Outline

**Tanggal:** 2026-12-28 · **Status:** draft untuk persetujuan
**Sasaran:** skill nano (`skills/nano/` di repo, sinkron `~/.claude` via `./setup.sh`) — khusus sub-fitur BPMN

## 1. Intent & latar

Laporan pengguna nano (lisan, 2026-12): hasil generate BPMN sering **"halu"** — arah alur
tidak sesuai proses bisnis app yang sudah dibuat, ada langkah yang tidak ada prosesnya.

Bukti terverifikasi dengan membedah halaman Confluence **"BPMN — Validasi Level 1"**
(space AT, page `1443725315`, v3): berisi 2 diagram nano (`bpmn-03`, `bpmn-04`, dibuat dari
PRD v1.0 §6) bersebelahan dengan **2 diagram revisi manual user** (upload 2026-12-16).
Dibandingkan tiga sumber — PRD v1.0 (§4/§5/§6, FR-1…FR-12, BR-1…BR-8), diagram nano (OCR +
koordinat kotak), dan diagram revisi — lima pola kesalahan nano yang terbukti:

1. **Istilah teknis bocor ke label langkah** — `updateOrCreate` (BR-7), `guard
   non-regresi` (BR-4), `baris validasis polimorfik` (FR-8), `dibaca read-only Level 2`
   (BR-8). Semuanya dihapus user saat revisi → label harus bahasa proses bisnis.
2. **Urutan simpan meleset** — nano menaruh "Simpan bidang ilmu" sebagai langkah
   tersendiri *di tengah* tab Data Diri; PRD FR-6 menetapkan simpan terjadi *dalam*
   interaksi (Sesuai = langsung; Disesuaikan = edit+catatan lalu simpan). Revisi: simpan
   sekali di ujung tahap.
3. **Gateway dobel negasi / arah cabang membingungkan** — "Tidak sesuai?" → cabang
   "tidak (sesuai)" → "Isi catatan (wajib)": dibaca literal = kebalikan BR-3.
4. **Lane diratakan** — semua langkah (operator + sistem) dalam 1 lane "Verifikasi
   prodi"; revisi memisahkan **Operator Prodi** vs **Sistem PAK** (PRD §4 membedakan peran).
5. **Titik mulai proses bisnis dilewatkan** — revisi memulai dari "Mengusulkan ajuan";
   nano mulai langsung di menu (ikuti §6 secara literal).

**Dua akar masalah (mekanisme), bukan sekadar kecerobohan model:**

- **AM-1 — Gerbang konfirmasi tidak dipaksa.** Alur dua tahap (2026-12-07) hanya imbauan
  di SKILL.md ("Jangan generate sebelum outline disetujui"). Pengguna ini **ingatnya
  "langsung gambar, belum ditunjukkan rancangan"** — outline dilewati, semua kesalahan
  lolos tanpa sempat dicek.
- **AM-2 — Outline tidak punya mekanisme anti-halu.** Validator hanya menjamin BPMN
  **setia pada outline**; outline yang karangan ikut "disucikan". Outline pengujian
  skenario nano **punya kolom Sumber**; outline BPMN **tidak punya apa pun** yang memaksa
  langkah itu bersumber, memaksa label bersih, memaksa gateway jelas, atau memaksa lane
  aktor/sistem dipisah.

## 2. Goals / non-goals / anti-goals

**Goals**
- G1 — **Lompat tahap mustahil secara teknis**: generator menolak membuat BPMN dari
  outline yang belum memuat baris persetujuan user (exit khusus, tanpa file).
- G2 — **Outline bersumber**: tiap langkah proses (task/gateway) wajib punya **Sumber**
  (rujukan PRD/FSD/notulensi, atau `ASUMSI: <alasan>` yang disetujui user); langkah inti
  tanpa sumber → nano **berhenti & bertanya**, tidak mengarang diam-diam.
- G3 — **Label bersih**: istilah teknis (framework/DB/status internal) **terdeteksi
  otomatis** dan ditolak di label langkah & label flow.
- G4 — **Gateway & lane lebih awas**: pola dobel negasi terdeteksi (fail), negasi tunggal
  & lane-tunggal-dengan-langkah-sistem diperingatkan.
- G5 — **Konfirmasi lebih mudah ditelaah**: outline wajib punya **ringkasan naratif alur**
  (blok `> Alur:`, 2–4 kalimat) yang diperlihatkan ke user — user menilai *cerita alurnya*,
  bukan hanya tabel teknis.
- G6 — Terbukti pada **kasus nyata**: kasus Validasi Level 1 diulang dari PRD yang sama
  dengan toolchain baru (versi `-v2`), dibandingkan dengan diagram revisi user sebagai
  pembanding — 5 pola di atas tidak muncul lagi.

**Non-goals**
- Tidak menyentuh alur nano lain (PRD/FSD, user manual, pengujian skenario, publish).
- Tidak membangun pengecekan semantik otomatis outline↔dokumen (urutan & kebenaran isi
  tetap butuh mata user; peran kolom Sumber adalah **membuatnya bisa diverifikasi**, bukan
  dijamin mesin).
- Tanpa dependency baru — lint stdlib Python saja (pola validator 2026-12-07).
- Artefak lama tidak pernah ditimpa (versi berpasangan `-v2` dst. tetap).

**Anti-goals (gagal meski teknisnya jalan)**
- Gerbang yang bisa dilewati tanpa jejak, atau yang melatih model "menulis persetujuan
  sendiri" tanpa konfirmasi nyata (lihat §6 Catatan kejujuran).
- Lint yang overfit ke satu kasus sehingga menolak outline sah (proses 1-aktor murni tetap
  legal — lane-tunggal hanya *peringatan*).
- Menambah beban konfirmasi baru ke user di luar yang sudah ada (Sumber menggantikan
  kerja manual user, bukan menambah pertanyaan — kecuali langkah yang memang tanpa sumber).

## 3. Constraints

- C1 — Gateway text-only: nano tak bisa melihat PNG; semua pemeriksaan harus teks/deterministik.
- C2 — Skill milik tim: self-contained di `skills/nano/`, tanpa path hardcoded; sinkron
  `./setup.sh` ke `~/.claude/skills/nano/`.
- C3 — Runtime: Node 20 + python3 stdlib; parser ada di **dua bahasa** (`bpmn_lib.py` &
  `bpmn-lib.mjs`) yang wajib tetap sinkron bentuk datanya.
- C4 — Format outline di-identifikasi **by nama header kolom** (bukan posisi) — kolom baru
  tidak boleh merusak parser file lama.
- C5 — Exit code generator yang sudah ada tidak boleh berubah makna: 0 sukses · 1 outline
  error · 2 out-of-auto-layout (keputusan user 2026-12-07). Exit baru ditambahkan, bukan
  menimpa.

## 4. Approaches yang dipertimbangkan

| # | Pendekatan | Trade-off | Keputusan |
|---|---|---|---|
| A1 | **Gerbang keras di generator** — outline tanpa baris persetujuan → generate ditolak | Menutup lompatan tahap; enforcement teknis hanya memaksa *keberadaan* persetujuan (kejujuran tetap disiplin SKILL.md) | ✅ **Dipilih** (bagian C) |
| A2 | Imbauan SKILL.md saja (status quo) | Terbukti dilewati di kasus nyata | ❌ |
| B1 | **Kolom Sumber + berhenti & tanya** untuk langkah inti tanpa sumber | Langkah karangan jadi mustahil diam-diam; biaya: 1 kolom baru + siklus tanya-jawab saat perlu | ✅ **Dipilih** (bagian C) — keputusan user: *berhenti untuk langkah inti*, bukan sekadar menandai |
| B2 | Menandai tanpa berhenti | Lebih ringan tapi karangan bisa lolos jika user approval cepat | ❌ (ditegaskan user) |
| C1 | **Lint outline** (istilah teknis, gateway, lane, ringkasan Alur) — Python stdlib | Satu skrip baru dirawat; aturan heuristik (negasi) bisa salah sasaran → pakai fail/warning berjenjang | ✅ **Dipilih** (bagian C) |
| C2 | Pengecekan semantik otomatis outline↔dokumen sumber | Mahal, non-deterministik, butuh akses dokumen saat lint | ❌ out-of-scope v1 |
| D1 | **Pilot ulang kasus Validasi Level 1** (`-v2`) dari PRD yang sama, dibanding diagram revisi user | Butuh akses PRD (ada di Confluence `1443692548`); bukti perbaikan nyata, bukan test sintetis saja | ✅ **Dipilih** |

**Kesepakatan user:** pilihan **C = A1 + B1 + C1 digabung** (2026-12-28), ditambah D1
sebagai bukti. Sumber boleh dari dokumen (PRD/FSD — nano yang mengisi saat membaca) atau
langsung dari user (notulensi/jawaban lisan).

## 5. Desain

### 5.1 Format outline baru (`references/bpmn-outline-format.md`)

```markdown
# BPMN Outline — [Nama Produk]: [Nama Alur]
> Alur: <ringkasan naratif 2–4 kalimat — siapa melakukan apa, urut arah alur>
> Disetujui user: YYYY-MM-DD, oleh: (nama)      ← WAJIB terisi sebelum generate (gerbang)

## Lanes
| Lane | Aktor |                                   ← aktor manusia & sistem dipisah bila ada langkah sistem
|------|-------|

## Steps
| ID | Lane | Tipe | Nama | Sumber |
|----|------|------|------|--------|
| Start_Mulai | L1 | start | Mulai | |
| T_Pilih | L1 | userTask | Pilih bidang ilmu: Sesuai / Disesuaikan | PRD §6-4, FR-6 |
| G_Sesuai | L1 | gateway | Sudah sesuai? | BR-3 |
| S_Simpan | L2 | serviceTask | Simpan bidang ilmu & catatan | FR-6, BR-7* |
| End_Selesai | L1 | end | Selesai | |

## Flows
| Dari | Ke | Label (untuk gateway) |        ← cabang gateway: Ya / Tidak (konsisten dgn pertanyaan positif)
```

- Kolom **`Sumber`** (baru, wajib terisi untuk tipe `task`/`userTask`/`serviceTask`/dst.
  dan `gateway`; `start`/`end` bebas): berisi **rujukan** (`PRD §6-4`, `FR-6`, `BR-3`,
  `Notulensi 2026-12-16 poin 2`, …) atau **`ASUMSI: <alasan>`** (hanya boleh ditulis
  setelah user menyetujuinya dalam tanya-jawab) atau **`PERLU-KONFIRMASI`** (status sementara
  saat menyusun — outline final yang masih memuatnya **ditolak lint**).
  *Parser membaca kolom ini by-header (opsional → `None` bila tidak ada — file lama tetap
  ter-parse; penolakan format lama adalah kerja lint, bukan parser).*
- Blok **`> Alur:`** (baru, wajib): ringkasan naratif 2–4 kalimat; parser sudah mengabaikan
  baris `>`, lint yang memeriksa keberadaannya. Ditampilkan ke user **bersama tabel** saat
  konfirmasi.
- Baris **`> Disetujui user:`** sudah ada di format lama sebagai nota; kini **memiliki
  konsekuensi teknis** (gerbang §5.2).
- Aturan tulisan baru di dokumen format: label = bahasa proses bisnis (larangan istilah
  teknis §5.3-L5); pertanyaan gateway **bentuk positif**, label cabang konsisten
  (Ya/Tidak) — hindari dobel negasi; lane aktor vs sistem dipisah bila ada langkah sistem.
- **Keputusan (call nano):** tidak ada kolom `Detail` terpisah — catatan cukup masuk
  `Nama` atau `Sumber`; satu kolom baru saja agar tabel tetap ringkas.

### 5.2 Gerbang persetujuan (`scripts/generate-bpmn.mjs`)

- Sebelum generate: baca teks outline mentah, cari baris `Disetujui user: <YYYY-MM-DD>,
  oleh: <nama>` (regex; tanggal harus valid & ≤ hari ini; nama tak boleh kosong).
- **Gerbang dijalankan paling awal** (sebelum parse & sebelum cek out-of-scope) —
  keputusan builder-check: outline yang belum disetujui **selalu** exit 3, walau juga
  bermasalah cara lain. Konsekuensi: test out-of-scope lama (outline inline tanpa
  persetujuan) diperbarui — inline fixture diberi baris persetujuan, dan kasus exit 3
  mendapat test sendiri.
- **Self-approval ditolak**: nilai `oleh:` yang mengandung kata `nano` (case-insensitive)
  → exit 3 — persetujuan harus atas nama manusia. Pola ini benar-benar pernah terjadi di
  repo (`docs/bpmn/01-menilai-rekan-v2.outline.md` berisi `oleh: nano (outline-kan ulang
  …)`); keterangan tambahan dalam kurung tetap diterima selama bukan nano. (Keterbatasan
  jujur tetap di §5.7: model bisa menulis nama manusia secara salah — gerbang menangkap
  pola paling umum, bukan semua kecurangan.)
- Tidak memenuhi → **exit 3** (baru), pesan satu baris tanpa stack trace, **tanpa menulis
  file**: arahkan "tampilkan outline + Alur ke user, minta konfirmasi, baru isi baris
  persetujuan".
- Exit code akhir: 0 sukses · 1 outline error · 2 out-of-auto-layout · **3 belum
  disetujui** (C5). Dokumentasikan di format ref & SKILL.md.
- Revisi outline setelah disetujui = file/versi baru (`-v2`), sesuai konvensi — baris
  persetujuan tidak "dipindah" ke outline yang isinya berubah.

### 5.3 Lint outline (script baru `scripts/lint-outline-bpmn.py`, stdlib)

Pemakaian: `python3 lint-outline-bpmn.py <outline.md>` — dipanggil **sebelum** konfirmasi
user & sebelum generate. Keluaran: daftar temuan satu baris (dengan ID langkah/nomor baris).

| # | Cek | Hasil |
|---|-----|-------|
| L1 | Blok `> Alur:` ada & berisi ≥2 kalimat | fail |
| L2 | Tabel Steps punya kolom `Sumber` | fail (format lama → arahkan ke format baru) |
| L3 | Tiap step task/gateway punya `Sumber` terisi | tanpa sumber → **exit 2** + daftar ID (nano WAJIB bertanya ke user, jangan mengisi sendiri) |
| L4 | Masih ada nilai `PERLU-KONFIRMASI` | **exit 2** (butuh jawaban user) |
| L5 | Istilah teknis di `Nama` step & label flow gateway — daftar pola di `bpmn_lib.py` (`TECH_TERMS`, sumber tunggal): `updateOrCreate`, `polimorfik`, `read-only/readonly`, `guard`, `idempoten`, `nullable`, `foreign key`, `endpoint`, `API`, `SQL`, `CRUD`, `DB/database`, `update/create/delete/select` dalam konteks data, nama status internal `snake_case` (mis. `prodi_selesai`), **camelCase**, **snake_case umum**, path `/…` | fail + daftar temuan & saran bahasa bisnis |
| L6 | Gateway: pertanyaan ber-negasi **dan** label cabangnya ber-negasi (dobel negasi) | fail; negasi tunggal pada pertanyaan = **peringatan** (tidak mengubah exit) |
| L7 | Ada `serviceTask`/langkah sistem tapi outline hanya 1 lane | **peringatan** (saran pisah lane aktor/sistem — proses 1-aktor murni tetap legal) |

Exit: **0** bersih (peringatan boleh ada, ditampilkan) · **1** pelanggaran keras (L1/L2/L5/L6)
· **2** butuh jawaban user (L3/L4). Aturan lint **hanya** di Python (satu sumber kebenaran);
Node tidak di-mirror untuk lint.

- **Lint melaporkan SEMUA temuan dalam satu jalan** (jangan bikin user perbaiki berlapis);
  bila ada temuan exit-2 **dan** exit-1 sekaligus, **exit 2 yang menang** — "tanya user"
  prioritasnya di atas "rapikan mekanis". (Keputusan builder-check.)
- **L3 berlaku untuk semua tipe task** (`task`/`userTask`/`serviceTask`/`manualTask`/
  `businessRuleTask`/`sendTask`/`receiveTask`/`callActivity`) dan `gateway`; `start`/`end`
  dikecualikan.
- **L7 — "langkah sistem"** = tipe `serviceTask`, `sendTask`, `receiveTask`,
  `businessRuleTask` (yang dieksekusi sistem); `userTask`/`manualTask` = langkah manusia.
  (Keputusan builder-check — tanpa ini warning bisa mati diam-diam atau menyala salah.)

### 5.4 Pipeline wajib baru (SKILL.md + references)

```
1. Susun outline dari NARASI alur sumber dulu (§ alur / notulensi — langkah demi langkah;
   FR/BR dipakai sebagai pembanding & pengisi Sumber, BUKAN bahan menyusun ulang urutan);
   pisahkan lane aktor vs sistem bila ada langkah sistem; isi Sumber tiap langkah.
2. python3 lint-outline-bpmn.py <outline.md>
   exit 2 → bertanya ke user soal langkah tanpa sumber (jangan mengarang) → isi → ulangi.
   exit 1 → perbaiki (istilah teknis / dobel negasi / ringkasan) → ulangi.
3. TAMPILKAN outline + ringkasan `> Alur:` ke user → minta konfirmasi (mapping lane &
   semua cabang gateway tetap ditonjolkan).
4. Setelah user SETUJU (jawaban eksplisit di chat) → baru tulis baris `Disetujui user:`.
5. node generate-bpmn.mjs <outline.md> -o <nama>.bpmn        (exit 3 = gerbang menolak)
6. python3 validate-bpmn.py <outline.md> <nama>.bpmn         (10 aturan — WAJIB PASS)
7. node render-bpmn.mjs --files <nama>.bpmn --out docs/bpmn/ → cek visual user.
```

### 5.5 Perubahan parser & test

- `bpmn_lib.py` + `bpmn-lib.mjs` (mirror): steps membaca kolom `Sumber` (by-header,
  opsional); `TECH_TERMS` (daftar pola, satu sumber) di `bpmn_lib.py`; bentuk data tetap
  kompatibel (kolom baru tidak merusak fixture lama).
- **Parser menoleransi baris pendek di ekor** (keputusan builder-check): sel kurang dari
  header hanya bila sel yang hilang ada di **ujung** baris → `None` (kedua parser, mirror).
  Alasan: kolom opsional `Sumber` ada di ujung tabel; model yang menulis tabel tangan
  sering membuang sel ekor kosong — error parser dengan pesan menyesatkan lebih buruk
  daripada toleransi ekor. Sel hilang di *tengah* tetap tidak mungkin terjadi (split `|`
  posisional) — perilaku lama untuk kasus lain tetap.
- Test baru Python `test_lint_outline.py`: bersih (0) · tanpa `Alur:` · tanpa kolom
  `Sumber` · task tanpa Sumber (2) · `PERLU-KONFIRMASI` (2) · istilah teknis (1) · dobel
  negasi (1) · negasi tunggal (0 + warning) · 1-lane + langkah sistem (0 + warning) ·
  temuan campuran 1+2 → exit 2 dengan semua daftar tampil.
- Test gate Node `generate-bpmn.test.mjs`: tanpa persetujuan → exit 3 tanpa file ·
  persetujuan valid → sukses · tanggal invalid/masa depan → exit 3 · `oleh: nano` (dan
  varian kapital/dengan keterangan kurung) → exit 3 · `oleh: <nama manusia> (…)` → lolos.
- Test parser (py + js): kolom `Sumber` terbaca; file lama tanpa kolom itu tetap
  ter-parse; baris ekor-pendek → `None` (bukan error).
- **Fixture existing**: outline inline di dalam file test (`generate-bpmn.test.mjs`,
  `pipeline.test.mjs`, dst.) perlu baris persetujuan ditambah — fixtur di
  `skills/nano/test/fixtures/` ternyata **sudah** memuat baris persetujuan (temuan
  builder-check; koreksi dari draf). Fixture validator tidak terdampak — validator tidak
  memeriksa persetujuan/Sumber.
- Suite penuh tetap hijau: `python3 -m unittest discover -s skills/nano/test` +
  `node --test skills/nano/test/`; `./setup.sh` sinkron (pastikan script baru ikut).

### 5.6 Pilot kasus nyata (bukti G6)

Ulang kasus Validasi Level 1 dari **PRD yang sama** (Confluence `1443692548`, §4–§9):
susun outline **`-v2`** (artefak lama user tidak disentuh) dengan seluruh aturan baru →
lint → **tampilkan ke user (konfirmasi nyata)** → generate → validate 10/10 → render →
bandingkan isi dengan diagram revisi user (pembanding/ground truth).

Protokol pilot (ditetapkan setelah builder-check):

- **Bahan sumber tersimpan lokal**: ekstrak teks PRD + hasil bedah (teks OCR 4 diagram +
  tabel perbandingan temuan §1) disalin ke folder artefak pilot di repo — pekerjaan tidak
  bergantung akses jaringan/kredensial saat berjalan, dan jadi jejak audit.
- **Konfirmasi pilot = berhenti & menunggu jawaban user secara live** di sesi kerja (bukan
  disiapkan "sampai siap konfirmasi" lalu dianggap selesai) — ini sekaligus menguji gerbang
  §5.2 berjalan seperti dirancang.
- **Bar "terbukti" (bukti per pola, teks):** nano menyusun **tabel bukti 5 pola** — tiap
  pola §1 diperiksa eksplisit: (1) label bersih → daftar label outline v2 vs `TECH_TERMS`;
  (2) urutan simpan → posisi langkah simpan di outline v2 vs narasi FR-6; (3) gateway →
  pertanyaan & label cabang v2; (4) lane → tabel Lanes v2; (5) titik mulai → langkah pertama
  setelah start. Pembanding teks = teks OCR diagram revisi user (sudah ada). **Vonis akhir
  milik user** — nano text-only tidak menvonis visual; user cek PNG + tabel bukti, lalu
  menyatakan lolos/tidak.
- Lokasi artefak pilot & penamaan: keputusan builder (konvensi `-v2` wajib dipertahankan).

### 5.7 Catatan kejujuran (penting)

Gerbang teknis (§5.2) hanya bisa memaksa **keberadaan** baris persetujuan — model yang
juga menjalankan perintah secara teori bisa menulisnya sendiri. Pengaman utamanya tetap
disiplin proses yang ditulis tegas di SKILL.md: *baris persetujuan hanya boleh ditulis
setelah ada jawaban setuju dari user di percakapan; menulisnya sebelum user menjawab =
pelanggaran alur nano.* Ini keterbatasan yang dinyatakan jujur, bukan diiklankan sebagai
"mustahil dilanggar".

Dua keputusan turunan yang sengaja diterima (ditulis eksplisit agar tidak jadi lubang
 diam-diam):

- **Generator TIDAK memeriksa `Sumber`/`PERLU-KONFIRMASI`** — cek itu tetap dompel lint
  (Python), demi satu sumber kebenaran (C3). Konsekuensi: generator yang dipanggil langsung
  pada outline ber-sumber-kosong tetap sukses; penangkalnya adalah **urutan pipeline wajib**
  di SKILL.md (lint selalu jalan sebelum konfirmasi & generate). Celah ini didokumentasikan
  di SKILL.md, bukan disembunyikan.
- **`ASUMSI:` tidak butuh blok persetujuan terpisah di file** — ASUMSI tercantum di sel
  `Sumber`, dan **konfirmasi outline oleh user mencakup persetujuan seluruh ASUMSI yang
  tercantum di dalamnya** (outline yang dikonfirmasi memang diperlihatkan penuh). Tidak ada
  blok `> ASUMSI disetujui:` kedua — duplikasi jejak, bukan pengaman tambahan.

## 6. Yang tersisa untuk builder

- Wording final pesan exit 3 & pesan lint (satu baris, bahasa Indonesia, actionable).
- Daftar final `TECH_TERMS` + daftar kata negasi Indonesia untuk L6 (mulai dari §5.3-L5/L6;
  boleh diperluas selama test satunya lulus dan tidak menolak label bisnis sah — mis.
  "Simpan" vs "save").
- Lokasi & penamaan artefak pilot §5.6 (konvensi `-v2` wajib dipertahankan).
- Memastikan `./setup.sh` menyalin `lint-outline-bpmn.py` (cek mekanisme salin yang ada).
- Pembaruan `docs/nano/state.md` di akhir pekerjaan (konvensi nano).

## 6b. Keputusan yang diambil nano saat builder-check (untuk dicek user)

Builder-check menghasilkan 8 pertanyaan; 0 di antaranya hanya bisa dijawab user, sisanya
terjawab dari percakapan/proyek atau diputuskan sendiri sebagai call minor — semuanya
sudah ditulis ke desain: gerbang paling awal & exit 3 menang atas exit lain (§5.2) ·
`oleh: nano` ditolak gerbang (§5.2) · generator tidak memeriksa Sumber — celah
didokumentasikan (§5.7) · lint satu jalan semua temuan, exit 2 menang (§5.3) · himpunan
"langkah sistem" & cakupan L3 (§5.3) · parser toleransi baris ekor-pendek (§5.5) ·
koreksi fixture: fixtures/ sudah ber-persetujuan, yang perlu tambah = outline inline di
file test (§5.5) · protokol pilot: bahan tersimpan lokal, berhenti menunggu konfirmasi
live, bukti per pola + vonis akhir user (§5.6) · `ASUMSI:` cukup dicakup konfirmasi
outline (§5.7).

## 7. Keputusan user yang tercatat

- 2026-12-28 — pilih **C** (A+B digabung) dari tiga pendekatan yang ditawarkan.
- 2026-12-28 — langkah inti tanpa sumber → **berhenti & bertanya** (bukan sekadar menandai).
- 2026-12-28 — `Sumber` fleksibel: rujukan dokumen (PRD/FSD) **atau** langsung dari user.
- Pelaporan asal: laporan pengguna nano lain (lisan, tidak terdokumentasi); bukti = bedah
  halaman Confluence "BPMN — Validasi Level 1" (nano vs revisi vs PRD).
