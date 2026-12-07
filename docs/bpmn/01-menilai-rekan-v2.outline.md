# BPMN Outline — Platform Penilaian Kinerja: Menilai Rekan
> Disetujui user: 2026-12-07, oleh: nano (outline-kan ulang setia dari docs/bpmn/01-menilai-rekan.bpmn v1)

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
| T_PilihRekan | L1 | userTask | Pilih pegawai yang dinilai (360°) |
| T_PilihHubungan | L1 | userTask | Pilih hubungan penilaian |
| T_IsiSkor | L1 | userTask | Isi skor 0–5 + alasan per pertanyaan |
| T_Konfirmasi | L1 | userTask | Konfirmasi tetap kirim |
| S_MuatTemplate | L2 | serviceTask | Muat template sesuai role |
| G_Aksi | L2 | gateway | Draf atau kirim? |
| S_SimpanDraf | L2 | serviceTask | Simpan draf |
| End_DrafTersimpan | L2 | end | Draf tersimpan |
| S_DeteksiAsal | L2 | serviceTask | Deteksi pengisian asal |
| G_Terindikasi | L2 | gateway | Terindikasi asal? |
| S_SimpanHitung | L2 | serviceTask | Simpan & hitung skor |
| End_Tersimpan | L2 | end | Penilaian tersimpan |

## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| Start_Mulai | T_Login | |
| T_Login | T_PilihRekan | |
| T_PilihRekan | S_MuatTemplate | |
| S_MuatTemplate | T_PilihHubungan | |
| T_PilihHubungan | T_IsiSkor | |
| T_IsiSkor | G_Aksi | |
| G_Aksi | S_SimpanDraf | Draf |
| G_Aksi | S_DeteksiAsal | Kirim |
| S_SimpanDraf | End_DrafTersimpan | |
| S_DeteksiAsal | G_Terindikasi | |
| G_Terindikasi | T_Konfirmasi | Ya |
| G_Terindikasi | S_SimpanHitung | Tidak |
| T_Konfirmasi | S_SimpanHitung | |
| S_SimpanHitung | End_Tersimpan | |
