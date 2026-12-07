# BPMN Outline — Platform Penilaian Kinerja: Mengirim Penilaian
> Disetujui user: 2026-12-07, oleh: fixture layout (spec 5.6.1b — cabang lintas-lane)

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
| T_IsiSkor | L1 | userTask | Isi skor & alasan |
| G_Aksi | L1 | gateway | Draf atau kirim? |
| S_Simpan | L2 | serviceTask | Simpan penilaian & hitung skor |
| End_Draf | L2 | end | Draf tersimpan |
| End_Tersimpan | L2 | end | Penilaian terkirim |

## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| Start_Mulai | T_Login | |
| T_Login | T_IsiSkor | |
| T_IsiSkor | G_Aksi | |
| G_Aksi | S_Simpan | Kirim |
| G_Aksi | End_Draf | Draf |
| S_Simpan | End_Tersimpan | |
