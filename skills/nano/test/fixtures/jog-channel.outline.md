# BPMN Outline — Uji: kanal jog vs kanal cabang (gateway terlebar di kolomnya)
> Disetujui user: 2026-12-29, oleh: fixture uji otomatis

## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Operator |

## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| S | L1 | start | Mulai |
| G | L1 | gateway | Data valid? |
| T_Dekat | L1 | task | Perbaiki data (se-band) |
| T_Far | L1 | task | Eskalasi ke atasan |
| E | L1 | end | Selesai |

## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| S | G | |
| G | T_Far | Tidak |
| G | T_Dekat | Ya, perbaiki |
| T_Far | E | |
| T_Dekat | E | |
