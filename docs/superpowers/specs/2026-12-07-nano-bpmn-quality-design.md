# Desain: Perbaikan Kualitas BPMN pada Skill nano (Layout Deterministik + Alur Dua Tahap + Validasi Otomatis)

**Tanggal:** 2026-12-07 · **Status:** draft untuk persetujuan
**Sasaran:** skill nano (`~/.claude/skills/nano/`) — bukan file BPMN tertentu

## 1. Intent & latar

Feedback dari pengguna BPMN buatan nano (banyak reviewer):

1. **Tidak rapi** — teks tumpang tindih, garis alur tidak sejajar, diagonal menyilang.
2. **Tidak akurat** — aktor sering salah lane; percabangan gateway berbeda dari rancangan.

Akar masalah yang terverifikasi dengan membedah `docs/bpmn/01-menilai-rekan.bpmn`:

- **Koordinat ditulis manual oleh model.** Nano menulis XML BPMN termasuk `dc:Bounds`
  dan `di:waypoint` dengan "angka kira-kira". Contoh bukti: `Flow_4` diagonal
  `(670,340) → (250,440)` melintasi kotak lain; `Flow_13` diagonal `(250,840) → (830,920)`;
  posisi x acak (`150, 620, 645, 780, 805`). Model bahasa lemah dalam geometri presisi —
  ini tidak akan membaik dengan "menulis lebih hati-hati".
- **Pembuatan satu lempar tanpa verifikasi.** Bahan mentah → XML langsung, tanpa tahap
  konfirmasi alur dengan manusia, tanpa validasi struktural. Kesalahan lane/cabang lahir
  di sini.
- **Kendala lingkungan:** nano berjalan di gateway LiteLLM text-only — **tidak bisa
  melihat PNG** hasil render, sehingga QA visual oleh nano mustahil. Kerapian harus
  dijamin secara deterministik (oleh kode) dan terverifikasi numerik (oleh validator),
  bukan dengan mata.

## 2. Goals / non-goals / anti-goals

**Goals**
- G1 — BPMN hasil nano **rapi secara konstruksi**: node align grid, garis orthogonal
  (tanpa diagonal), tidak ada overlap shape, lane memuat node miliknya.
- G2 — BPMN hasil nano **setia pada rancangan yang disetujui user**: lane aktor dan
  cabang gateway ter-cross-check otomatis terhadap outline yang sudah dikonfirmasi.
- G3 — Alur kerja BPMN nano berubah jadi **dua tahap**: outline teks → konfirmasi user
  → generate + validasi + render.
- G4 — Semua aturan & tooling tercatat di SKILL.md sehingga **setiap anggota tim**
  (bukan hanya mesin ini) menghasilkan BPMN yang sama rapi & akuratnya.

**Non-goals**
- Tidak membangun editor BPMN interaktif.
- Tidak mengubah alur nano di fase lain (PRD/FSD/user manual tidak tersentuh).
- Publish Confluence tetap opsional & terpisah (tidak berubah perilakunya).

**Anti-goals (gagal meski teknisnya jalan)**
- Menjanjikan "rapi" tanpa validator PASS — angka kira-kira boleh tidak kembali.
- Menjadikan pengguna harus menebak isi diagram karena nano tidak pernah meminta
  konfirmasi outline.
- Tooling yang hanya jalan di satu mesin (path hardcoded proyek lain).

## 3. Constraints

- **C1 — Gateway text-only:** nano tidak dapat membaca gambar/PDF; verifikasi visual
  akhir selalu oleh manusia. Tooling tidak boleh mengandalkan "nano lihat hasilnya".
- **C2 — Skill nano milik semua tim:** aset baru harus self-contained di
  `~/.claude/skills/nano/` (skrip + referensi), tanpa path hardcoded ke repo lain.
- **C3 — Runtime tersedia:** Node v20 + npm 10; python3 (stdlib cukup — validator
  tanpa dependency baru); Playwright ada di `node_modules` proyek lain
  (App_Purnatugas) — untuk render PNG, skrip harus parametrik dan menoleransi
  lokasi playwright yang berbeda (deteksi beberapa lokasi umum / `npx playwright`).
- **C4 — Prinsip nano:** konfirmasi manusia tiap akhir tahap; satu sumber resmi di
  repo; riwayat terjaga (tidak menimpa artefak lama tanpa versi baru).
- **C5 — BPMN target:** proses bisnis dengan **swimlane baris** (1 lane per aktor),
  alur kiri→kanan, exclusive gateway berlabel. (Pattern-majority proses UII; kasus
  parallel gateway/loop kompleks → keluar scope, ditandai "butuh edit manual di
  Camunda".)

## 4. Approaches yang dipertimbangkan

| # | Pendekatan | Trade-off | Keputusan |
|---|---|---|---|
| A1 | **Layout engine custom** (skrip menghitung grid + routing orthogonal dari struktur logis) | Tanpa dependency/network; kendali penuh atas swimlane; risiko bug routing sendiri | ✅ **Dipilih** — swimlane + label adalah kebutuhan inti yang library generik tangani lemah, dan determinism-nya bisa diuji |
| A2 | Library `bpmn-auto-layout` (bpmn-io) | Teruji, tapi dukung lane terbatas; butuh `npm install` (network) di tiap mesin tim; hasil kurang dikendalikan | ❌ alternatif cadangan; boleh jadi inspirasi algoritma |
| B1 | **Alur dua tahap** (outline teks per-lane → konfirmasi → generate) | Satu langkah konfirmasi ekstra; kesalahan tertangkap saat masih murah | ✅ **Dipilih** — langsung menyasar "aktor salah lane & percabangan meleset" |
| B2 | Generate langsung + minta user review XML | Review XML tidak ramah reviewer non-teknis; tetap rawan salah lane | ❌ tidak menutup akar masalah |
| C1 | **Validator otomatis** (struktur BPM + geometri + cross-check vs outline) | Skrip tambahan yang dirawat; mencegah regresi permanen | ✅ **Dipilih** — satu-satunya QA yang nano bisa jalankan sendiri di gateway text-only |
| C2 | Hanya mengandalkan review visual user | Nano tak bisa self-check; masalah kembali berkala | ❌ |

**Kesepakatan user:** sasaran perbaikan adalah **skill nano itu sendiri**, pendekatan
**A1 + B1 + C1 digabung**.

**Keputusan yang dikonfirmasi user (2026-12-07):**
1. **Label panjang → kotak menyesuaikan nama (opsi A):** nama langkah dibiarkan persis
   seperti draf tim; generator **auto-size** kotak (lebar/tambah baris) agar teks muat.
   Praktisnya: default task 100×80, tapi kotak melebar secara deterministik berdasakan
   estimasi panjang teks (dengan paksa-rapi: lebar naik bertahap, wrap di titik spasi,
   tinggi menyesuaikan baris). Validator menyertakan aturan "teks muat di shape"
   (estimasi berbasis karakter, lihat 5.3 aturan #10).
2. **Pola di luar scope (5.5/C5) → berhenti di outline:** bila outline terbukti out-of-scope,
   nano **tidak generate** — serahkan outline disetujui + catatan "di luar auto-layout,
   perlu edit manual di Camunda". Tidak ada artefak setengah jadi.
3. **Gateway merger didukung** (lihat 5.3 aturan #2 — split berlabel; converging tanpa label).
4. **Viewer bpmn-js di-vendor ke skill** (`skills/nano/scripts/bpmn-viewer/`, ~1–2 MB),
   render dijamin jalan offline; fallback CDN disediakan.
5. **Script `render-bpmn.mjs` di skill `generating-confluence-docs` TIDAK disentuh**
   (di luar scope, amankan alur publish App_Purnatugas) — nano punya script sendiri.
6. **Versi berpasangan:** outline + bpmn + png diveri bersama; validator dipanggil dengan
   pasangan file agar cross-check tidak salah pasang.

## 5. Desain

### 5.1 Sumber kebenaran: outline (tahap 1 dari alur dua tahap)

Nano menyusun **outline** dalam bentuk file Markdown terstruktur
(`docs/bpmn/<nama>.outline.md`), contoh:

```markdown
# BPMN Outline — [Nama Produk]: [Nama Alur]
> Disetujui user: 2026-12-07, oleh: (nama)

## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Penilai |

## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| Start_1 | L1 | start | Mulai |
| T_Login | L1 | userTask | Login aplikasi |
| G_Aksi | L1 | gateway | Draf atau kirim? |

## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| Start_1 | T_Login | |
| G_Aksi | T_Simpan | Draf |
```

- **Tabel Steps** memetakan **setiap node ke lane-nya secara eksplisit** — inilah
  penangkal "aktor salah lane": mapping aktor ditulis dan disetujui user dulu.
- **Tabel Flows** mendefinisikan **setiap cabang gateway dengan label & target** —
  penangkal "percabangan meleset".
- Outline disimpan (riwayat/audit) dan menjadi **input tunggal generator** —
  generator tidak boleh "memperbaiki/menambah" apa pun di luar outline.

### 5.2 Generator: `scripts/generate-bpmn.mjs` (tahap 2a)

Input: outline markdown (sudah disetujui). Output: `.bpmn` XML lengkap (semantic +
BPMNDI). Aturan layout deterministik:

- **Lane** = baris horizontal penuh; tinggi lane mengikuti tinggi konten; urutan lane
  mengikuti urutan di outline.
- **Node** align grid: task `100×80`, gateway `50×50`, start/end `36×36`;
  gap horizontal konsisten (mis. 80px) antar langkah; node ber-urutan → kolom
  berikutnya; cabang gateway → digambar paralel vertikal di bawah cabang utama
  (offset lane-internal), tetap dalam lane milik node target.
- **Edge orthogonal saja**: keluar dari sisi kanan node sumber, masuk sisi kiri node
  target; belokan L-shape dengan waypoint di tengah gap; **tidak ada diagonal**.
  Label flow diletakkan di segmen horizontal pertama.
- Semua posisi dihitung dari aturan di atas — **model tidak pernah menulis angka
  koordinat lagi**.

### 5.3 Validator: `scripts/validate-bpmn.py` (tahap 2b, python3 stdlib)

Input: `.bpmn` + `.outline.md` (untuk cross-check). Keluaran: laporan per aturan,
exit code ≠ 0 bila FAIL. Aturan:

**Struktur (semantic):**
1. Setiap `flowNode` punya shape DI; setiap `sequenceFlow` punya edge DI.
2. **Gateway dibedakan per peran:**
   - **Split** (≥2 outgoing): semua outgoing **berlabel** (nama flow terisi) — sasaran
     user "percabangan meleset".
   - **Converging** (≥2 incoming, 1 outgoing): **tanpa label** diizinkan — pola merge
     standar (sesuai keputusan user #3), mengikuti BPMN lama repo ini (`Flow_12+13`).
3. Setiap node reachable dari suatu start event; ada ≥1 start dan ≥1 end.
4. Tidak ada node tanpa incoming (kecuali start) / tanpa outgoing (kecuali end).
5. **Cross-check vs outline:** set node & lane tiap node & pasangan (dari→ke, label)
   identik dengan tabel outline.
10. **Label muat di shape:** estimasi lebar teks (jumlah karakter × faktor per font,
    ambang lebar kotak) tidak meluber dari bounding box shape terkait (keputusan user #1 —
    boleh jadi auto-size saat generate, tapi validator tetap menolak yang jelas meluap).

**Geometri (DI):**
6. Tidak ada dua shape yang bounding-nya beririsan (dengan margin, mis. 10px).
7. Semua edge orthogonal: setiap pasangan waypoint bertetangka berbagi `x` atau `y`.
8. Edge tidak melintasi bounding box shape pihak ketiga.
9. Setiap node berada di dalam bounds lane miliknya.

**Kebijakan nano:** validator **wajib PASS** sebelum diagram diserahkan/dipublish;
FAIL → perbaiki generator/outline, ulangi. Ini menggantikan "mata nano" yang tidak ada.

### 5.4 Render PNG generik: `scripts/render-bpmn.mjs` (tahap 2c)

- Script **baru milik nano** (bukan mengubah `generating-confluence-docs/scripts/render-bpmn.mjs`
  yang hardcoded ke `App_Purnatugas` — tetap tidak disentuh, keputusan user #5).
- Parametrik (`--files a.bpmn b.bpmn --out dir`), viewer HTML **di-vendor di skill**
  (`scripts/bpmn-viewer/`, bpmn-js dist ~1–2 MB, keputusan user #4) agar render jalan
  offline di tiap mesin tim; fallback CDN disediakan.
- Render via bpmn-js viewer + Playwright dengan **deteksi lokasi playwright**
  (node_modules repo target → App_Purnatugas → `npx playwright`), semuanya lokal.
- PNG untuk konfirmasi visual user (dan asset publish Confluence).

### 5.5 Perubahan SKILL.md (fase Diskusi & Analisis → bagian BPMN)

Sub-bagian BPMN ditulis ulang menjadi alur wajib:

1. **Tahap 1 — outline:** susun `.outline.md` (tabel lanes/steps/flows) dari bahan
   mentah → **tampilkan ke user & minta konfirmasi** (khususnya mapping lane & cabang
   gateway). Jangan generate sebelum disetujui.
2. **Deteksi scope:** bila outline memuat pola parallel gateway / subprocess / loop
   kompleks → **berhenti di outline yang disetujui + catatan** "di luar auto-layout,
   perlu edit manual di Camunda" — tidak generate (keputusan user #2).
3. **Tahap 2 — generate + validasi + render:** `generate-bpmn.mjs` →
   `validate-bpmn.py` (harus PASS) → `render-bpmn.mjs` → serahkan PNG ke user untuk
   cek visual akhir.
4. Catatan keterbatasan: nano tidak melihat PNG (gateway text-only) — cek visual akhir
   adalah bagian user; box otomatis menyesuaikan nama yang panjang (auto-size).
- Tabel "Skill yang dipanggil nano" & daftar Knowledge bawaan diperbarui dengan 3 skrip baru.

### 5.6 Testing / penerimaan

1. **Positif:** buat outline contoh (a) alur linear, (b) branching 2 cabang lintas
   lane, (c) branching bertingkat (gateway → gateway) → generate → validator PASS →
   render PNG.
2. **Regenerasi kasus nyata:** outline-kan ulang 2 BPMN lama repo ini
   (`01-menilai-rekan`, `02-melihat-hasil`) → generate ulang → validator PASS → PNG.
   Diagram lama tidak ditimpa (versi baru disimpan, riwayat terjaga).
3. **Negatif:** mutasi XML (hapus label gateway, geser bounds membuat overlap,
   pindahkan node ke lane salah) → validator **harus FAIL** dengan pesan tepat.
4. **User acceptance:** user melihat PNG hasil regenerasi & menyatakan rapi/akurat —
   cek visual adalah bagian dari tahap akhir sebelum skill dianggap siap dipakai tim.

## 6. Yang tersisa untuk builder

- Implementasi detail algoritma routing orthogonal (pemilihan sisi keluar/masuk saat
  node bertetangka vertikal, penanganan edge lintas-lane naik/turun).
- Pemilihan toleransi angka validator (margin overlap, faktor estimasi lebar teks, dlsb.).
- Penataan viewer HTML bundel (layout halaman untuk 1+ diagram, tab bila banyak) +
  langkah vendor bpmn-js dist ke skill.
- Skenario split gateway (bukan cuma converging) di uji positif 5.6.1.
- Menulis laporan uji (test report singkat) di `docs/nano/contoh/` atau lokasi serupa.

## 7. Approval

Dokumen ini **disetujui oleh user** pada 2026-12-07 dengan keputusan di bagian 6 seri
"Keputusan yang dikonfirmasi user" (auto-size label, berhenti-di-outline, merger,
vendor viewer, render lama tak disentuh, versi berpasangan). Selanjutnya: buat rencana
implementasi via superpowers:writing-plans, lalu eksekusi per plan; akhir tahap selalu
konfirmasi + perbarui `docs/nano/state.md`.
