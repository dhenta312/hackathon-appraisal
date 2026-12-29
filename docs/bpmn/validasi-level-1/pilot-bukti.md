# Pilot anti-halu BPMN — bukti per pola (Validasi Level 1, `-v2`)

**Tanggal:** 2026-12-29 · **Disetujui outline oleh:** Dosen A (2026-12-29)
**Sumber:** PRD v1.0 (ekstrak: `sumber/prd-extract.md`) · pembanding: OCR diagram revisi user
(`sumber/ocr-diagram.md`) · spec: `docs/superpowers/specs/2026-12-28-nano-bpmn-antihalu-design.md`

**Artefak:**
- `03-alur-validasi-level-1-v2` — outline → `.bpmn` → `.png` (3120×2200) — lint 0 · generate 0 · validate 10/10 PASS
- `04-detail-verifikasi-v2` — outline → `.bpmn` → `.png` (3120×2200) — lint 0 · generate 0 · validate 10/10 PASS

**Catatan proses (gerbang yang bekerja selama pilot):**
1. Outline awal memuat langkah `T_Usul` tanpa sumber → lint **exit 2** → nano berhenti & bertanya → dijawab user ("Dosen; dari menu Pengajuan PAK") → diisi → lint 0.
2. Outline end-to-end pertama memuat **2 loop balik** → generator **exit 2** (out-of-scope, keputusan user 2026-12-07) → dipecah 2 diagram (03 loop PIA saja; 04 loop kelengkapan) → konfirmasi ulang user → generate sukses.
3. Gerbang persetujuan: outline tanpa baris `Disetujui user` ditolak generator (exit 3 — teruji di test suite); `oleh: nano` ditolak; pilot memakai `oleh: Dosen A` atas pilihan user.

## Bukti per pola (teks — verifikasi visual akhir milik user)

| # | Pola kesalahan lama | Bukti di outline `-v2` | Pembanding revisi user | Status |
|---|---------------------|------------------------|------------------------|--------|
| 1 | Istilah teknis di label | Lint `TECH_TERMS` 0 temuan: tidak ada `updateOrCreate`/`guard`/`polimorfik`/`read-only`/camelCase/snake_case di nama langkah & label flow (nano lama: 4 label tercemar) | Semua dihapus reviser | ✅ hilang |
| 2 | Urutan simpan meleset | "Simpan bidang ilmu" sebagai langkah tersendiri **tidak ada**; simpan muncul sekali di ujung tahap (`T_Simpan` setelah gateway kelengkapan; `S_SimpanVerdict` di lane Sistem) — sesuai FR-6 | "Menyimpan validasi" di ujung | ✅ hilang |
| 3 | Gateway dobel negasi | Ketiga pertanyaan positif — `PIA sudah dinilai?` · `Sudah sesuai?` · `Data diri dan semua kegiatan sudah selesai?` — cabang `Ya`/`Tidak`/`Belum lengkap` konsisten; catatan hanya di cabang **Tidak** (BR-3) | `Apakah sudah sesuai?` → tidak → mengisi catatan | ✅ hilang |
| 4 | Lane aktor diratakan | 03: 3 lane (`Dosen` · `Operator Prodi` · `Sistem PAK`); 04: 2 lane (`Operator Prodi` · `Sistem PAK`) — langkah sistem semua di lane Sistem | `Operator Prodi` vs `Sistem PAK` | ✅ hilang |
| 5 | Titik mulai proses dilewatkan | Langkah pertama setelah start = `T_Usul — Mengusulkan ajuan PAK` (Dosen), sumber: PRD-Pengajuan-AK (dikonfirmasi user) | `Mengusulkan ajuan` sebagai langkah pertama | ✅ hilang |

**Kondisi struktur:** validator 10/10 PASS ×2 (setia outline, tanpa overlap, ortogonal,
label muat). Urutan langkah mengikuti narasi PRD §6 langkah demi langkah (§6-1 buka menu →
§6-2 dashboard/urutan PIA → §6-3 PIA kondisional → §6-4 dua tab → §6-5 simpan+modal →
§6-6 sistem simpan & ubah status).

**Vonis:** menunggu cek visual & vonis user (nano text-only — tidak menvonis gambar).
