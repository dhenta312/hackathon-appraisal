# BPMN Quality — Test Report (skill nano, layout deterministik + validator)

**Tester:** nano (Claude Code, sesi 2026-12-07) · **Environment:** repo Hackathon,
branch `feat/nano-bpmn-quality` · **Scope:** Task 10 plan
`docs/superpowers/plans/2026-12-07-nano-bpmn-quality.md` — regenerasi 2 diagram nyata.

## Ringkasan

| Diagram | Generate | Validator (10 aturan) | Render PNG | Dimensi |
|---|---|---|---|---|
| 01-menilai-rekan **v2** | OK | **10/10 PASS** (exit 0) | OK (`01-menilai-rekan-v2.png`) | 3120×2200 (dsf 2) |
| 02-melihat-hasil **v2** | OK | **10/10 PASS** (exit 0) | OK (`02-melihat-hasil-v2.png`) | 3120×2200 (dsf 2) |

## Per-rule (kedua diagram)

| Rule | Aturan | 01 v2 | 02 v2 |
|---|---|---|---|
| 1 | Kelengkapan DI (shape/edge) | PASS | PASS |
| 2 | Gateway split berlabel; converging bebas | PASS | PASS |
| 3 | Reachable dari start; ≥1 start & end | PASS | PASS |
| 4 | Tanpa node menggantung | PASS | PASS |
| 5 | Setia pada outline (node, lane, flow) | PASS | PASS |
| 6 | Tanpa shape beririsan (margin 10px) | PASS | PASS |
| 7 | Semua edge ortogonal (tanpa diagonal) | PASS | PASS |
| 8 | Edge tidak menembus shape | PASS | PASS |
| 9 | Node di dalam lane-nya | PASS | PASS |
| 10 | Label muat di kotak (auto-size) | PASS | PASS |

## Perbandingan vs diagram lama (v1)

| Aspek | v1 (koordinat manual) | v2 (layout engine + validator) |
|---|---|---|
| Edge diagonal | Ada (`Flow_4`, `Flow_5`, `Flow_13` melintasi kotak) | **0** (rule 7 PASS) |
| Edge menembus shape | Ada (`Flow_8` v1 menembus node) | **0** (rule 8 PASS) |
| Label overflow | Ada (nama 64–74 char di kotak 100px) | **0** (rule 10 PASS; kotak auto-size) |
| Node dalam lane | Tidak terjamin | PASS (rule 9) |
| Kesetiaan alur | Tidak terverifikasi | Cross-check otomatis vs outline disetujui (rule 5) |
| Resolusi PNG | 1040×960 | 3120×2200 (deviceScaleFactor 2) |

## Unit test toolchain

- Python (`python3 -m unittest discover -s skills/nano/test`): **27/27 OK**
- Node (`node --test skills/nano/test/`): parser 3/3 · layout 7/7 · generator 3/3 ·
  render 2/2 → **15/15 OK**
- Pipeline cross-bahasa: generate (Node) → validate (Python) 10/10 PASS.

## Catatan penting

> **Cek visual akhir oleh human.** nano berjalan di gateway text-only dan tidak bisa
> melihat PNG. Verifikasi di atas bersifat struktural/numerik (validator) — kerapian
> visual akhir dikonfirmasi oleh user pada langkah UAT (lihat `docs/nano/state.md`).

**Regenerasi 2026-12-07 (pasca final review):** generator diperbaiki (label gateway kini
diposisikan oleh `BPMNLabel` yang dihormati bpmn-js — sebelumnya dirender di posisi
default; edge lintas-kolom kini diroute koridor bawah). Kedua `-v2` di-regenerate
in-place dengan generator terbaru → validator tetap **10/10 PASS**; versi lama tetap
terjaga di git history. Suite: Python 30/30 OK · Node 20/20 OK.

Artefak v1 (`01-menilai-rekan.bpmn/png`, `02-melihat-hasil.bpmn/png`) **tidak ditimpa** —
versi baru berpasangan `-v2` (outline + bpmn + png).
