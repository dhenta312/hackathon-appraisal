# BPMN Outline — Platform Penilaian Kinerja: Melihat Hasil
> Disetujui user: 2026-12-07, oleh: nano (outline-kan ulang setia dari docs/bpmn/02-melihat-hasil.bpmn v1)

## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Pengguna (Pegawai / Admin) |
| L2 | Sistem |

## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| Start_Mulai | L1 | start | Mulai |
| T_BukaHasil | L1 | userTask | Buka halaman hasil (admin: pilih pegawai; pegawai: diri sendiri) |
| T_LihatHasil | L1 | userTask | Lihat dashboard hasil (total, grade, komponen, penilai anonim, kehadiran) |
| G_Banding | L1 | gateway | Ajukan banding? |
| T_AjukanBanding | L1 | userTask | Tulis alasan banding (pegawai, hasil sendiri) |
| End_Selesai | L1 | end | Selesai |
| S_AmbilHasil | L2 | serviceTask | Ambil hasil + cek otorisasi |
| G_Otorisasi | L2 | gateway | Diizinkan? |
| End_Ditolak | L2 | end | 403 Ditolak |
| S_SimpanBanding | L2 | serviceTask | Simpan banding (status pending) |
| End_Banding | L2 | end | Banding terkirim |

## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| Start_Mulai | T_BukaHasil | |
| T_BukaHasil | S_AmbilHasil | |
| S_AmbilHasil | G_Otorisasi | |
| G_Otorisasi | End_Ditolak | Tidak |
| G_Otorisasi | T_LihatHasil | Ya |
| T_LihatHasil | G_Banding | |
| G_Banding | T_AjukanBanding | Ya |
| G_Banding | End_Selesai | Tidak |
| T_AjukanBanding | S_SimpanBanding | |
| S_SimpanBanding | End_Banding | |
