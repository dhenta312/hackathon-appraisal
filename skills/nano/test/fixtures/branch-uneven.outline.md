# BPMN Outline — Uji: cabang beda panjang (split → merge lintas kolom)
> Disetujui user: 2026-12-07, oleh: fixture fix-pass review (pola lazim proses bisnis)

## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Tim |

## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| S | L1 | start | Mulai |
| G | L1 | gateway | Siap? |
| A | L1 | task | Kerja lengkap |
| C | L1 | task | Review hasil antara |
| B | L1 | task | Pekerjaan cepat |
| M | L1 | gateway | Semua selesai? |
| E | L1 | end | Selesai |

## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| S | G | |
| G | A | Ya |
| G | B | Tidak |
| A | C | |
| C | M | |
| B | M | |
| M | E | |
