# Format Outline BPMN nano (source of truth diagram)

> Outline Markdown ini adalah **satu-satunya input generator** (`generate-bpmn.mjs`).
> Nano **wajib** menyusun outline dulu, **menampilkannya ke user untuk konfirmasi**
> (khususnya mapping lane & cabang gateway), dan **baru** menjalankan pipeline.
> Simulator kejadian "aktor salah lane / percabangan meleset" tertangkap di sini —
> saat masih teks, murah diperbaiki.

## 1. Struktur file — `<nama>.outline.md`

```markdown
# BPMN Outline — [Nama Produk]: [Nama Alur]
> Disetujui user: YYYY-MM-DD, oleh: (nama)

## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Penilai |
| L2 | Sistem |

## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| Start_Mulai | L1 | start | Mulai |
| T_Login | L1 | userTask | Login aplikasi |
| G_Aksi | L1 | gateway | Draf atau kirim? |
| S_Simpan | L2 | serviceTask | Simpan penilaian & hitung skor |
| End_Tersimpan | L2 | end | Penilaian terkirim |

## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| Start_Mulai | T_Login | |
| G_Aksi | S_Simpan | Kirim |
```

Aturan:
- Kolom **diidentifikasi by nama header** (bukan posisi) — `Dari/Ke/Label`,
  `Lane/Aktor`, `ID/Lane/Tipe/Nama`.
- Sel kosong = tanpa label (untuk flow non-gateway memang kosong).
- `Lane` di tabel Steps **wajib** merujuk id yang ada di tabel Lanes (validator/parser
  menolak bila tidak) — inilah penangkal "aktor salah lane".
- Setiap cabang gateway **wajib berlabel** (bpmn: `name` pada sequenceFlow keluar
  gateway split). Gateway *converging* (≥2 masuk, 1 keluar) boleh tanpa label.
- Satu alur = satu file outline; outline + `.bpmn` + `.png` **diversi bersama**
  (`-v2`, `-v3` …); artefak lama tidak pernah ditimpa.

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
"di luar auto-layout — serahkan outline yang disetujui sebagai acuan **edit manual di
Camunda**". Loop spin-back sederhana (kembali ke gateway sebelumnya) **masuk** scope.

## 6. Pipeline wajib (setelah outline disetujui)

```bash
# 1) generate (Node) — exit 2 bila out-of-scope
node ~/.claude/skills/nano/scripts/generate-bpmn.mjs <outline.md> -o <nama>.bpmn
# 2) validasi (Python stdlib) — WAJIB semua PASS, exit 0
python3 ~/.claude/skills/nano/scripts/validate-bpmn.py <outline.md> <nama>.bpmn
# 3) render PNG (untuk cek visual user; viewer di-vendor, offline)
node ~/.claude/skills/nano/scripts/render-bpmn.mjs --files <nama>.bpmn --out docs/bpmn/
```

10 aturan validator: 1 kelengkapan DI · 2 gateway split berlabel (converging bebas) ·
3 reachability start→end · 4 tanpa node menggantung · 5 setia pada outline (node, lane,
flow) · 6 tanpa overlap · 7 edge ortogonal · 8 edge tak menembus shape · 9 node dalam
lane-nya · 10 label muat di kotak. **Kebijakan: wajib PASS sebelum diserahkan/publish.**

## 7. Keterbatasan yang jujur

- nano berjalan di gateway **text-only** — tidak bisa melihat PNG. Cek visual akhir
  selalu milik **user**; kerapian dijamin oleh layout deterministik + validator.
- Layout menghasilkan alur kiri→kanan, lane = baris horizontal, cabang paralel vertikal.
  Penataan artistik di luar itu = edit manual di Camunda di atas hasil generator.
