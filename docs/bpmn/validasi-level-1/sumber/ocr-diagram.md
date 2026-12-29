# Bahan pilot — OCR & perbandingan diagram (arsip bukti)

Sumber: halaman Confluence AT "BPMN — Validasi Level 1" (page `1443725315`, v3 2026-12-16)
· lampiran diunduh 2026-12-28 · OCR tesseract `ind+eng` (nano text-only — tidak melihat PNG).
Isi: (1) teks OCR 4 diagram (2 buatan nano dari PRD v1.0 §6, 2 revisi manual user),
(2) tabel perbandingan 5 pola kesalahan (spec `2026-12-28-nano-bpmn-antihalu-design.md` §1).

## 1. Teks OCR diagram

### 1a. `bpmn-03-alur-validasi-level-1.png` — diagram NANO "Alur Validasi Level 1 (end-to-end)"
```
— Altr oat

See BAK

Werifikapi pro

5

Nilai PIA dosen
(prasyarat)

fo) Tampilkan di
dashboard Validasi
Level 1 (urut PIA

selesai paling atas)
PIA sudah dinilai?

Gi

Buka halaman
Verifikasi usulan

fs!

(ab Data Diri: pilih
bidang ilmu + verdict
(Sesuai/Tidak sesuai)

impan bidang ilmu

(Sesuai /
Disesuaikan # daftar
& catatan)

tidak — lengkapi

dp Validasi Kegiatan:
Layak/Tidak layak per
kegiatan (+catatan)

Data diri semua
kegiatan tuntas?

R
tampan validasi —

modal «Apakah
Anda yakin?»

Span verdict dosen +
seluruh verdict
kegiatan
(updateOrCreate)

Masuk antrian
'alidasi Level 2
(fakultas)

Ge
aus usulan —

prodi selesai
(guard non-regresi)

```

### 1b. `bpmn-04-verifikasi-data-diri-kegiatan.png` — diagram NANO "Detail Verifikasi: Data Diri & Kegiatan"
```
a

tab Data Diri

R
fan
UFillih bidang ilmu: Sesuai
/ Disesuaikan (+ daftar &
catatan)

5 pan bidang ilmu

pada baris validasi
prodi

A.
&
Verdict data diri:
Sesuai / Tidak sesuai

Tidak sesuai?

tidak (sesuai)

‘a

Isi catatan (wajib)

&

Buka tab Validasi
Kegiatan

A.
tai tiap kegiatan: Layak
/ Tidak layak (+catatan;
bisa massal)

tidak — lengkapi

Simpan verdict per
kegiatan (baris
validasis polimorfik)

(Trik Simpan validasi
— modal «Apakah
Anda yakin?»

Data diri + semua
kegiatan tuntas?

Isulan ke antrian
fakultas (dibaca
rdad-only Level 2)

Verdict dosen
tersimpan — status
prodi selesai

```

### 1c. `image-20261216-033010.png` — REVISI USER "Revisi Validasi level 1" (ground truth)
```
Beserta

memberikan
: 2 & 2 & 2 Ga a oe &
2 enilai PIA Membuka wep pe embuka tab emilih layak .
o Mengusulkan Membuka tab Memilih bidang are . Menyimpan
— . dosen (pra halaman - . . validasi atau tidak layak we
te) ajuan sey os data diri ilmu dan verdict . . validasi
v syarat) verifikasi usulan kegiatan per kegiatan
® Mulai
6 Ya
ha Tidak
>
®
H
8
2
s Ka
Menampilkan &
validasi level 1 kt Ke enyimpan Ke engubah
” Menyimpan Ya verdict dosen status usulan @
< Apakah PIA bidang ilmu dan seluruh menjadi prodi
= ae Daftar dan verdict kegiatan selesai .
sudah dinilai? Selesai
Oo
3 . catatan Apakah data
wn a diri dan semua
Urutan PIA aw kegiatan sudah
paling atas a selesai?
Sesuai /

disesuaikan

```

### 1d. `image-20261216-033119.png` — REVISI USER "Revisi Detail Verifikasi: Data Diri & Kegiatan" (ground truth)
```
Cc
iS}
s
&
m
®
x
c
c
5
=
3
&
s
©
a)
o
x<
=
—
0
S
Ki
s
v
a)

Operator Prodi

Sistem PAK

Sesuai atau
disesuaikan

&

Memilih bidang
ilmu

Jika
Disesuaikan,
maka
tambahkan
bidang ilmu
beserta catatan

&

Verdict Data
Diri

Ke enyimpan
bidang ilmu
pada baris

validasi prodi

Sesuai atau
tidak sesuai

Apakah sudah
sesuai?

&

Mengisi catatan

we di isi

vembuka tab

validasi
kegiatan

Layak atau tidak
layak

Menilai setiap
kegiatan

Jika tidak

layak maka
harus
memberikan
catatan, catatan
bisa masal

X renyimpan

verdict per
kegiatan

Apakah data
diri dan semua
kegiatan sudah

selesai?

&

Menyimpan
validasi

©

Menyimpan
Verdict dosen

ongusukan

keantrian
fakultas

Read only level
2

Selesai

```

## 2. Perbandingan — 5 pola kesalahan nano (pembanding revisi user)

| # | Pola | Bukti di diagram nano | Di revisi user |
|---|------|----------------------|----------------|
| 1 | Istilah teknis bocor ke label | `updateOrCreate` (BR-7), `guard non-regresi` (BR-4), `baris validasis polimorfik` (FR-8), `dibaca read-only Level 2` (BR-8) | Dihapus semua — label bahasa proses bisnis |
| 2 | Urutan simpan meleset | "Simpan bidang ilmu" langkah tersendiri di TENGAH tab Data Diri (sebelum verdict & gateway) | Simpan sekali di ujung tahap, setelah verdict+gateway (sesuai FR-6) |
| 3 | Gateway dobel negasi | "Tidak sesuai?" → cabang "tidak (sesuai)" → "Isi catatan (wajib)" — terbaca terbalik vs BR-3 | "Apakah sudah sesuai?" → tidak → mengisi catatan |
| 4 | Lane aktor diratakan | 1 lane "Verifikasi prodi" (operator+sistem campur) | 2 lane "Operator Prodi" vs "Sistem PAK" |
| 5 | Titik mulai proses dilewatkan | Mulai langsung di menu Validasi Level 1 (ikuti §6 secara literal) | Mulai dari "Mengusulkan ajuan" (proses bisnis utuh) |
