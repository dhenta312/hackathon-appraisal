# Test Outline — Platform Penilaian Kinerja v1.0 (pilot)
> Disetujui user: 2026-12-15, oleh: Nuki
> Profil environment: local — frontend http://localhost:4300, api http://127.0.0.1:8002/api, db sqlite backend/database.sqlite (checkout utama)

## Skenario
| ID | Nama | Tipe | Prioritas | Sumber |
|----|------|------|-----------|--------|
| S01 | Login ditolak saat password salah | UI | kritis | doc |
| S02 | Login sukses sebagai pegawai | UI | kritis | doc |
| S03 | Alur menilai rekan end-to-end: klik Nilai di /team sampai kirim | UI | kritis | doc |
| S04 | Simpan draf, tutup, buka lagi — jawaban kembali | UI | normal | doc |
| S05 | Hasil diri sendiri tampil per komponen | UI | normal | doc |
| S06 | Ajukan banding hasil | UI | normal | doc |
| S07 | Endpoint terproteksi menolak akses tanpa token | API | kritis | eksplorasi |
| S08 | Admin membuka pengaturan periode & pertanyaan | UI | normal | doc |

## Langkah — S01: Login ditolak saat password salah
| No | Langkah | Expected |
|----|---------|----------|
| 1 | Buka /login | Form login tampil, tombol Masuk disabled sebelum form terisi |
| 2 | Isi andi@example.com + password salah, klik Masuk | Muncul pesan kredensial salah; tetap di /login |

## Langkah — S02: Login sukses sebagai pegawai
| No | Langkah | Expected |
|----|---------|----------|
| 1 | Buka /login, isi andi@example.com + password, klik Masuk | Diarahkan ke /welcome |
| 2 | Perhatikan header | Nama "Andi" tampil, ada tombol Keluar |

## Langkah — S03: Alur menilai rekan end-to-end: klik Nilai di /team sampai kirim
| No | Langkah | Expected |
|----|---------|----------|
| 1 | Login pegawai (andi), buka /team | Tabel 6 karyawan, teks "0 dari 6 dinilai" |
| 2 | Klik tombol "Nilai" pada baris Budi | Diarahkan ke /assess/2, heading "Menilai: Budi" |
| 3 | Pilih hubungan "Rekan sejawat", isi semua skor step 1–4 (14 pertanyaan) | Progres menjadi 14 dari 14 |
| 4 | Kirim penilaian (bukan draf) | Konfirmasi sukses; kembali ke /team |
| 5 | Periksa baris Budi di /team | Status Budi "Sudah", teks "1 dari 6 dinilai" |

## Langkah — S04: Simpan draf, tutup, buka lagi — jawaban kembali
| No | Langkah | Expected |
|----|---------|----------|
| 1 | Buka /assess/3 (Citra), pilih hubungan, isi sebagian skor step 1 | Skor terpilih tampak |
| 2 | Klik "Simpan draf" | Pesan draf tersimpan |
| 3 | Buka ulang /assess/3 dari awal | Jawaban yang disimpan kembali (progres sesuai) |

## Langkah — S05: Hasil diri sendiri tampil per komponen
| No | Langkah | Expected |
|----|---------|----------|
| 1 | Login pegawai, buka /results/1 | 5 komponen tampil: Core Value /10, Soft Skill /25, Hard Skill /30, Growth /15, Kehadiran 18/20 |

## Langkah — S06: Ajukan banding hasil
| No | Langkah | Expected |
|----|---------|----------|
| 1 | Buka /results/1, isi alasan banding di textbox | Tombol "Kirim banding" aktif setelah teks terisi |
| 2 | Klik "Kirim banding" | Konfirmasi banding terkirim |

## Langkah — S07: Endpoint terproteksi menolak akses tanpa token
| No | Langkah | Expected |
|----|---------|----------|
| 1 | GET /api/team tanpa Authorization | Respons 401, tanpa data |
| 2 | POST /api/appeals tanpa Authorization | Respons 401 |

## Langkah — S08: Admin membuka pengaturan periode & pertanyaan
| No | Langkah | Expected |
|----|---------|----------|
| 1 | Login fajar@example.com (admin), buka /settings | Halaman pengaturan tampil: daftar periode & pertanyaan |
| 2 | Bandingkan hak akses: buka /settings sebagai pegawai (andi) | Pegawai tidak melihat pengaturan (ditolak/diarahkan) |

## DataChecks — S03
| Verifikasi | Via | Expected |
|------------|-----|----------|
| Penilaian Budi tercatat | db: SELECT FROM assessments WHERE assessed_id = 2 | Ada baris final (bukan draft) milik andi |

## DataChecks — S04
| Verifikasi | Via | Expected |
|------------|-----|----------|
| Baris draf tersimpan | db: SELECT FROM assessments WHERE assessed_id = 3 | Ada baris draft milik andi dengan jawaban tersimpan |

## DataChecks — S06
| Verifikasi | Via | Expected |
|------------|-----|----------|
| Banding tercatat | db: SELECT FROM appeals | Ada baris banding milik andi dengan alasan terkirim |
