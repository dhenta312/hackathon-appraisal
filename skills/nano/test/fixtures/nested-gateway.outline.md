# BPMN Outline — Platform Penilaian Kinerja: Verifikasi Kehadiran
> Disetujui user: 2026-12-07, oleh: fixture layout (spec 5.6.1c — gateway bertingkat)

## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Sistem |

## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| Start_Mulai | L1 | start | Mulai |
| T_Scan | L1 | serviceTask | Pindai kehadiran periode |
| G_Lulus | L1 | gateway | Kehadiran memenuhi syarat? |
| G_Grade | L1 | gateway | Grade A? |
| T_Bonus | L1 | serviceTask | Terbitkan surat apresiasi |
| End_Tolak | L1 | end | Perlu klarifikasi |
| End_Cukup | L1 | end | Tercatat tanpa apresiasi |
| End_Apresiasi | L1 | end | Apresiasi terbit |

## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| Start_Mulai | T_Scan | |
| T_Scan | G_Lulus | |
| G_Lulus | G_Grade | Ya |
| G_Lulus | End_Tolak | Tidak |
| G_Grade | T_Bonus | Ya |
| G_Grade | End_Cukup | Tidak |
| T_Bonus | End_Apresiasi | |
