# BPMN Outline — Validasi Level 1 (PAKX): Alur Validasi Level 1 end-to-end
> Alur: Dosen mengusulkan ajuan PAK, lalu operator prodi membuka menu Validasi Level 1 dan memverifikasi usulan yang PIA-nya sudah dinilai. Operator memverifikasi data diri (bidang ilmu dan verdict) lalu menilai setiap kegiatan di tab Validasi Kegiatan. Setelah semuanya lengkap, operator menyimpan validasi melalui modal konfirmasi. Sistem menyimpan seluruh verdict dan mengubah status usulan menjadi prodi selesai; pengulangan bila belum lengkap diuraikan pada diagram Detail Verifikasi (04).
> Disetujui user: 2026-12-29, oleh: Dosen A

## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Dosen |
| L2 | Operator Prodi |
| L3 | Sistem PAK |

## Steps
| ID | Lane | Tipe | Nama | Sumber |
|----|------|------|------|--------|
| Start_Usul | L1 | start | Mulai | |
| T_Usul | L1 | userTask | Mengusulkan ajuan PAK | PRD-Pengajuan-AK (menu Pengajuan PAK; dikonfirmasi user 2026-12-28) |
| T_BukaMenu | L2 | userTask | Buka menu Validasi Level 1 | PRD §6-1 |
| S_Dashboard | L3 | serviceTask | Tampilkan daftar usulan — urut «PIA sudah dinilai» paling atas | PRD §6-2, FR-2 |
| G_Pia | L2 | gateway | PIA sudah dinilai? | BR-1, PRD §6-2 |
| T_NilaiPia | L2 | userTask | Nilai PIA dosen (bila belum selesai) | PRD §6-3, FR-4 |
| T_BukaVerif | L2 | userTask | Buka halaman Verifikasi usulan | PRD §6-4 |
| T_DataDiri | L2 | userTask | Tab Data Diri: pilih bidang ilmu (Sesuai / Disesuaikan) dan verdict (Sesuai / Tidak sesuai) | PRD §6-4, FR-6, FR-7 |
| G_Verdict | L2 | gateway | Sudah sesuai? | BR-3 |
| T_Catatan | L2 | userTask | Isi catatan (wajib bila tidak sesuai) | BR-3 |
| T_Kegiatan | L2 | userTask | Tab Validasi Kegiatan: nilai tiap kegiatan (Layak / Tidak layak, bisa massal) | PRD §6-4, FR-8 |
| G_Tuntas | L2 | gateway | Data diri dan semua kegiatan sudah selesai? | FR-9, BR-2 |
| T_Simpan | L2 | userTask | Klik Simpan validasi — modal «Apakah Anda yakin?» lalu Ya | PRD §6-5, FR-9 |
| S_SimpanVerdict | L3 | serviceTask | Simpan verdict dosen dan seluruh verdict kegiatan | PRD §6-6 |
| S_Status | L3 | serviceTask | Ubah status usulan menjadi prodi selesai | PRD §6-6, BR-4 |
| End_Selesai | L3 | end | Validasi Level 1 selesai — status prodi selesai | |

## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| Start_Usul | T_Usul | |
| T_Usul | T_BukaMenu | |
| T_BukaMenu | S_Dashboard | |
| S_Dashboard | G_Pia | |
| G_Pia | T_NilaiPia | Tidak |
| T_NilaiPia | G_Pia | |
| G_Pia | T_BukaVerif | Ya |
| T_BukaVerif | T_DataDiri | |
| T_DataDiri | G_Verdict | |
| G_Verdict | T_Catatan | Tidak |
| T_Catatan | T_Kegiatan | |
| G_Verdict | T_Kegiatan | Ya |
| T_Kegiatan | G_Tuntas | |
| G_Tuntas | T_Simpan | Ya |
| T_Simpan | S_SimpanVerdict | |
| S_SimpanVerdict | S_Status | |
| S_Status | End_Selesai | |
