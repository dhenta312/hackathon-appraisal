# BPMN Outline — Uji: spin-back sederhana (back-edge satu kali)
> Disetujui user: 2026-12-07, oleh: fixture fix-pass review (didukung auto-layout)

## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Tim |

## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| S | L1 | start | Mulai |
| G | L1 | gateway | Diterima? |
| A | L1 | task | Perbaiki dokumen |
| E | L1 | end | Selesai |

## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| S | G | |
| G | E | Ya |
| G | A | Tidak |
| A | G | |
