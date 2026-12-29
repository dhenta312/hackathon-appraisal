# Format Outline BPMN nano (source of truth diagram)

> Outline Markdown ini adalah **satu-satunya input generator** (`generate-bpmn.mjs`).
> Nano **wajib** menyusun outline dulu, **me-lint**-nya (`lint-outline-bpmn.py`),
> **menampilkannya ke user untuk konfirmasi** (khususnya mapping lane & cabang gateway),
> menulis baris persetujuan, dan **baru** menjalankan pipeline. Simulator kejadian
> "aktor salah lane / percabangan meleset / langkah karangan" tertangkap di sini —
> saat masih teks, murah diperbaiki.

## 1. Struktur file — `<nama>.outline.md`

```markdown
# BPMN Outline — [Nama Produk]: [Nama Alur]
> Alur: Penilai login lalu mengisi skor penilaian. Setelah dikirim, sistem menyimpan penilaian dan menghitung skor.
> Disetujui user: YYYY-MM-DD, oleh: (nama)

## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Penilai |
| L2 | Sistem |

## Steps
| ID | Lane | Tipe | Nama | Sumber |
|----|------|------|------|--------|
| Start_Mulai | L1 | start | Mulai | |
| T_Login | L1 | userTask | Login aplikasi | PRD §3-2 |
| G_Aksi | L1 | gateway | Draf atau kirim? | BR-2 |
| S_Simpan | L2 | serviceTask | Simpan penilaian & hitung skor | FR-4 |
| End_Draf | L1 | end | Draf tersimpan | |
| End_Tersimpan | L2 | end | Penilaian terkirim | |

## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| Start_Mulai | T_Login | |
| T_Login | G_Aksi | |
| G_Aksi | S_Simpan | Kirim |
| G_Aksi | End_Draf | Draf |
| S_Simpan | End_Tersimpan | |
```

Aturan:
- Kolom **diidentifikasi by nama header** (bukan posisi) — `Dari/Ke/Label`,
  `Lane/Aktor`, `ID/Lane/Tipe/Nama`, `Sumber`. Sel kosong = tanpa label/nilai.
- Kolom **`Sumber` opsional bagi parser** — file outline lama (4 kolom) tetap
  ter-parse; **penolakan format lama adalah kerja lint**, bukan parser. Baris dengan
  sel ekor kurang (kolom `Sumber` dibuang) tetap ter-parse → nilai kosong (`None`).
- `Lane` di tabel Steps **wajib** merujuk id yang ada di tabel Lanes (validator/parser
  menolak bila tidak) — inilah penangkal "aktor salah lane".
- Setiap cabang gateway **wajib berlabel** (bpmn: `name` pada sequenceFlow keluar
  gateway split). Gateway *converging* (≥2 masuk, 1 keluar) boleh tanpa label.
- Satu alur = satu file outline; outline + `.bpmn` + `.png` **diversi bersama**
  (`-v2`, `-v3` …); artefak lama tidak pernah ditimpa.

## 1b. Aturan v2 — anti-halu (dicek `lint-outline-bpmn.py`)

- **`Sumber` wajib** untuk semua tipe task (`task`/`userTask`/`serviceTask`/`manualTask`/
  `businessRuleTask`/`sendTask`/`receiveTask`/`callActivity`) dan `gateway`;
  `start`/`end` bebas. Nilai yang sah:
  - **rujukan** — `PRD §6-4`, `FR-6`, `BR-3`, `Notulensi 2026-12-16 poin 2`, dst.;
  - **`ASUMSI: <alasan>`** — hanya boleh ditulis setelah user menyetujuinya di
    tanya-jawab (konfirmasi outline mencakup seluruh ASUMSI yang tercantum di dalamnya);
  - **`PERLU-KONFIRMASI`** — status sementara SAAT menyusun; outline final yang masih
    memuatnya **ditolak lint (exit 2)**. Nano **wajib bertanya ke user, dilarang
    mengisi sendiri** (keputusan user 2026-12-28: berhenti untuk langkah inti).
- **Label = bahasa proses bisnis.** Istilah teknis — daftar `TECH_TERMS` di
  `bpmn_lib.py` (`updateOrCreate`, `polimorfik`, `read-only`, `guard`, `camelCase`,
  `snake_case`, path `/…`, `API`, `SQL`, `CRUD`, dst.) — **ditolak lint (exit 1)**,
  di Nama langkah maupun label flow.
- **Pertanyaan gateway bentuk positif**; label cabang konsisten menjawab pertanyaan
  (Ya/Tidak). **Dobel negasi** (pertanyaan & cabang sama-sama ber-negasi) **ditolak
  (exit 1)**; negasi di pertanyaan saja = peringatan (bentuk positif lebih jelas).
- **Lane aktor manusia vs sistem dipisah** bila ada langkah sistem
  (`serviceTask`/`sendTask`/`receiveTask`/`businessRuleTask`) — outline 1 lane =
  peringatan `lane-tunggal`.
- **Blok `> Alur:` wajib** — ringkasan naratif 2–4 kalimat (siapa melakukan apa,
  urut arah alur); diperlihatkan ke user bersama tabel saat konfirmasi. Lint menolak
  bila hilang atau kurang dari 2 kalimat.
- **Baris `> Disetujui user: <tanggal>, oleh: <nama>` hanya ditulis SETELAH user
  menjawab setuju** di percakapan. `oleh:` harus nama manusia — gerbang generator
  menolak `oleh: nano` (self-approval) dan tanggal invalid/di masa depan.

## 2. Tipe langkah yang didukung

| Tipe | Elemen BPMN | Ukuran (default) |
|---|---|---|
| `start` | `bpmn:startEvent` | 36×36 |
| `end` | `bpmn:endEvent` | 36×36 |
| `gateway` | `bpmn:exclusiveGateway` | 50×50 |
| `task` / `userTask` / `serviceTask` / `manualTask` / `businessRuleTask` / `sendTask` / `receiveTask` | elemen sejenis | auto-size, min 100×80 |
| `callActivity`, `parallelGateway`/`parallel`, `inclusiveGateway`, `subprocess*` | — | **di luar auto-layout** (lihat §5) |

## 3. Parameter layout — HARUS SINKRON dengan kode

> Sumber tunggal nilai ini: `scripts/bpmn-lib.mjs` (`LAYOUT`) dan
> `scripts/validate-bpmn.py` (`TEXT_PARAMS`). **Bila mengubah satu, ubah ketiganya**
> (file ini + dua kode), lalu jalankan seluruh test (`python3 -m unittest discover
> -s skills/nano/test` dan `node --test skills/nano/test/`).

| Parameter | Nilai | Arti |
|---|---|---|
| `CHAR_W` | 7.0 | estimasi lebar 1 karakter label (px) |
| `LINE_H` | 15 | tinggi 1 baris label (px) |
| `PAD_X` | 14 | padding horizontal dalam kotak |
| `PAD_Y` | 8 | padding vertikal dalam kotak |
| `TASK_MIN_W` | 100 | lebar minimum task |
| `TASK_MIN_H` | 80 | tinggi minimum task |
| `TASK_MAX_W` | 240 | lebar maksimum task |
| `GATEWAY` | 50 | sisi gateway |
| `EVENT` | 36 | sisi start/end |
| `GAP_X` | 80 | jarak horizontal antar langkah |
| `GAP_Y` | 60 | jarak vertikal antar baris cabang |
| `LANE_HEADER_W` | 140 | lebar header swimlane |
| `OVERLAP_MARGIN` | 10 | margin minimum antar shape (validator rule 6) |

## 4. Auto-size (kotak menyesuaikan nama — keputusan user #1)

- Lebar task dicoba dari `TASK_MIN_W`, naik `+10` hingga label **≤ 2 baris** atau
  `TASK_MAX_W`; tinggi `= max(TASK_MIN_H, lines*LINE_H + 2*PAD_Y)`.
- Validator rule 10 memakai estimasi yang sama (`cols = floor((w-PAD_X)/CHAR_W)`,
  `lines = ceil(len(name)/cols)`) — diagram generator **selalu lolos** rule 10.
- Label **tidak perlu dipendekkan** — nama boleh persis draf tim; kotak yang
  menyesuaikan.

## 5. Batas scope auto-layout (keputusan user #2 — berhenti di outline)

Pola di luar scope: `parallelGateway`/`parallel`, `inclusiveGateway`, `callActivity`,
`subprocess*`, siklus kompleks (>1 node saling menunggu). Bila outline memuatnya,
`generate-bpmn.mjs` **exit 2 tanpa menulis file** dan nano melaporkan:
"di luar auto-layout — serahkan outline yang disetujui ini sebagai acuan **edit manual di
Camunda**". Loop spin-back sederhana (kembali ke gateway sebelumnya) **masuk** scope.

## 6. Pipeline wajib (7 langkah — urutan tidak boleh dilompati)

```
1. Susun outline dari NARASI alur sumber dulu (§ alur / notulensi — langkah demi
   langkah); FR/BR sebagai pembanding & pengisi Sumber, BUKAN bahan menyusun ulang
   urutan. Pisahkan lane aktor vs sistem bila ada langkah sistem.
2. python3 ~/.claude/skills/nano/scripts/lint-outline-bpmn.py <outline.md>
   exit 2 → bertanya ke user soal langkah tanpa Sumber (jangan mengarang) → isi → ulangi.
   exit 1 → perbaiki (istilah teknis / dobel negasi / Alur) → ulangi.
3. TAMPILKAN outline + blok Alur ke user → minta konfirmasi (mapping lane & cabang
   gateway tetap ditonjolkan).
4. Setelah user SETUJU (jawaban eksplisit di percakapan) → tulis baris
   "> Disetujui user: <hari ini>, oleh: <nama user>".
5. node ~/.claude/skills/nano/scripts/generate-bpmn.mjs <outline.md> -o <nama>.bpmn
6. python3 ~/.claude/skills/nano/scripts/validate-bpmn.py <outline.md> <nama>.bpmn
7. node ~/.claude/skills/nano/scripts/render-bpmn.mjs --files <nama>.bpmn --out docs/bpmn/
```

Exit codes — **generator**: `0` sukses · `1` outline error · `2` di luar auto-layout
(berhenti di outline, keputusan user #2) · **`3` belum disetujui user (gerbang)**.
**Lint**: `0` bersih (warning boleh ada) · `1` pelanggaran keras · `2` butuh jawaban
user — bila temuan 1 & 2 campur, **exit 2 yang menang** dan semua temuan tetap dicetak.

12 aturan validator: 1 kelengkapan DI · 2 gateway split berlabel (converging bebas) ·
3 reachability start→end · 4 tanpa node menggantung · 5 setia pada outline (node, lane,
flow) · 6 tanpa overlap shape · 7 edge ortogonal · 8 edge tak menembus shape · 9 node
dalam lane-nya · 10 label muat di kotak · **11 tanpa segmen garis yang tumpang tindih** ·
**12 label bebas dari shape & garis flow lain** (11-12: spec anti-halu 2026-12-28 — vonis
user "tidak lolos" pilot v2). **Kebijakan: wajib PASS sebelum diserahkan/publish.**
Lint outline (L1–L7) dijalankan **sebelum** konfirmasi & generate — bukan pengganti
validator (lint memeriksa outline; validator memeriksa diagram vs outline).

## 7. Keterbatasan yang jujur

- nano berjalan di gateway **text-only** — tidak bisa melihat PNG. Cek visual akhir
  selalu milik **user**; kerapian dijamin oleh layout deterministik + validator.
- Layout menghasilkan alur kiri→kanan, lane = baris horizontal, cabang paralel vertikal.
  Penataan artistik di luar itu = edit manual di Camunda di atas hasil generator.
- **Gerbang memaksa keberadaan, bukan kejujuran** (spec §5.7): generator hanya mengecek
  baris persetujuan ada & valid (tanggal ≤ hari ini, bukan `oleh: nano`); bahwa user
  benar-benar setuju tetap disiplin proses di SKILL.md. Generator juga **tidak**
  memeriksa `Sumber` — penangkalnya **urutan pipeline**: lint selalu jalan sebelum
  konfirmasi & generate.
