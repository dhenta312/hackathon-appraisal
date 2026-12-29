# BPMN Outline — Validasi Level 1 (PAKX): Detail Verifikasi Data Diri & Kegiatan
> Alur: Operator membuka tab Data Diri lalu memilih bidang ilmu (Sesuai atau Disesuaikan) dan verdict data diri. Bila verdict tidak sesuai, operator mengisi catatan yang wajib. Operator melanjutkan ke tab Validasi Kegiatan dan menilai setiap kegiatan sampai semuanya selesai. Validasi disimpan melalui modal konfirmasi, lalu sistem menyimpan seluruh verdict dan mengubah status usulan menjadi prodi selesai.
> Disetujui user: 2026-12-29, oleh: Dosen A

## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Operator Prodi |
| L2 | Sistem PAK |

## Steps
| ID | Lane | Tipe | Nama | Sumber |
|----|------|------|------|--------|
| Start_Detail | L1 | start | Mulai | |
| T_BukaDataDiri | L1 | userTask | Buka tab Data Diri | PRD §6-4, FR-5 |
| T_DataDiri | L1 | userTask | Pilih bidang ilmu (Sesuai / Disesuaikan) dan verdict (Sesuai / Tidak sesuai) | PRD §6-4, FR-6, FR-7 |
| G_Verdict | L1 | gateway | Sudah sesuai? | BR-3 |
| T_Catatan | L1 | userTask | Isi catatan (wajib bila tidak sesuai) | BR-3 |
| T_BukaKegiatan | L1 | userTask | Buka tab Validasi Kegiatan | PRD §6-4, FR-5 |
| T_Kegiatan | L1 | userTask | Nilai tiap kegiatan (Layak / Tidak layak + catatan, bisa massal) | PRD §6-4, FR-8 |
| G_Tuntas | L1 | gateway | Data diri dan semua kegiatan sudah selesai? | FR-9, BR-2 |
| T_Simpan | L1 | userTask | Klik Simpan validasi — modal «Apakah Anda yakin?» lalu Ya | PRD §6-5, FR-9 |
| S_SimpanVerdict | L2 | serviceTask | Simpan verdict dosen dan seluruh verdict kegiatan | PRD §6-6 |
| S_Status | L2 | serviceTask | Ubah status usulan menjadi prodi selesai | PRD §6-6, BR-4 |
| End_Selesai | L2 | end | Detail verifikasi selesai | |

## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| Start_Detail | T_BukaDataDiri | |
| T_BukaDataDiri | T_DataDiri | |
| T_DataDiri | G_Verdict | |
| G_Verdict | T_Catatan | Tidak |
| T_Catatan | T_BukaKegiatan | |
| G_Verdict | T_BukaKegiatan | Ya |
| T_BukaKegiatan | T_Kegiatan | |
| T_Kegiatan | G_Tuntas | |
| G_Tuntas | T_Kegiatan | Belum lengkap |
| G_Tuntas | T_Simpan | Ya |
| T_Simpan | S_SimpanVerdict | |
| S_SimpanVerdict | S_Status | |
| S_Status | End_Selesai | |
