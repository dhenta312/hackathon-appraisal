# Format Outline Skenario Uji nano (source of truth pengujian)

> Outline Markdown ini adalah **input resmi toolchain pengujian**: disusun AI (bahan:
> dokumen PRD/FSD/BPMN + eksplorasi app), **ditampilkan ke user untuk persetujuan**,
> lalu dieksekusi. Parser: `scripts/test_lib.py` (`parse_outline`, `validate_outline`).
> Pengganti "outline BPMN" untuk konteks pengujian — pola yang sama: konfirmasi dulu,
> baru kerja.

## 1. Struktur file — `<nama>.outline.md`

```markdown
# Test Outline — [Nama Sistem] v[versi]
> Disetujui user: YYYY-MM-DD, oleh: (nama)
> Profil environment: local — frontend http://localhost:4300, api http://127.0.0.1:8002/api

## Skenario
| ID | Nama | Tipe | Prioritas | Sumber |
|----|------|------|-----------|--------|
| S01 | Login dengan password salah | UI | kritis | doc |
| S02 | Simpan draf penilaian | UI | normal | eksplorasi |

## Langkah — S01: Login dengan password salah
| No | Langkah | Expected |
|----|---------|----------|
| 1 | Buka halaman /login | Form login tampil |
| 2 | Isi email valid + password salah, klik Masuk | Muncul pesan kredensial salah |

## DataChecks — S01
| Verifikasi | Via | Expected |
|------------|-----|----------|
| Attempt login tercatat | api: GET /api/login-attempts | status 200, data berisi |

## DocGaps
| Dokumen bilang | Kenyataan saat eksplorasi | Dampak |
|----------------|---------------------------|--------|
| Fitur ekspor PDF | Tidak ditemukan di app | Temuan awal |
```

Aturan:

- Kolom tabel **diidentifikasi by nama header** (bukan posisi): `ID/Nama/Tipe/Prioritas/Sumber`,
  `No/Langkah/Expected`, `Verifikasi/Via/Expected`, `Dokumen bilang/Kenyataan saat eksplorasi/Dampak`.
- `## Langkah — <ID>: <nama>` wajib ada **untuk tiap baris** di tabel Skenario
  (parser/validator menolak bila tidak) — inilah penangkal "AI menguji skenario tanpa
  kriteria lolos". Tabel `Langkah` tanpa baris sama saja tanpa tabel.
- Kolom `Expected` **tidak boleh kosong** — kriteria lolos eksplisit, direview user.
- `Tipe` ∈ `UI | API | DATA` (mode utama eksekusi: browser / HTTP / DB-API).
  Skenario UI boleh punya `DataChecks` (verifikasi efek data setelah alur browser).
- `Prioritas` ∈ `kritis | normal` · `Sumber` ∈ `doc | eksplorasi`.
- `## DataChecks — <ID>` dan `## DocGaps` **opsional**; tabel `DocGaps` global (bukan per skenario).
- `Via` DataChecks pakai prefiks: `api: <METHOD> <path>` atau `db: <tabel/kueri>` —
  penanda cara verifikasi saat eksekusi (lokal: DB dibaca langsung; staging: API baca-saja).
- Pipe di dalam sel **wajib di-escape** `\|` (parser mengembalikan `|`).
- `Header H1` = judul; baris `> Disetujui user:` wajib terisi sebelum eksekusi; baris
  `> Profil environment:` menjelaskan target run (teks bebas, kredensial tidak pernah
  ditulis di outline).
- **Status SKIPPED bukan bagian outline** — skenario yang tak jadi diuji ditandai di
  file results (status `SKIPPED` + alasan), tidak dihapus dari outline.
- Satu sesi uji = satu file outline; outline + results + report **diversi bersama**
  (`-v2`, `-v3` …); artefak lama tidak pernah ditimpa.

## 2. Pasangan file & alur

```
<nama>.outline.md   ← dokumen ini (disetujui user)
<nama>.results.json ← ditulis AI inkremental saat eksekusi (skema: SKILL.md / generator)
<nama>/screenshots/ ← bukti PNG per langkah kunci
<QA-Test-Report>.docx|.pdf ← dirakit generator dari outline + results
```

Pipeline: outline disusun → `python3 scripts/test_lib.py <outline.md>` (OK) →
**persetujuan user** → eksekusi → generator `scripts/generate_test_report.py`.
