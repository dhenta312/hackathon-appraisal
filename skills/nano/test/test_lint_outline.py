# test_lint_outline.py — lint anti-halu outline BPMN (L1–L7). Lihat
# references/bpmn-outline-format.md §lint & spec 2026-12-28-nano-bpmn-antihalu.
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts', 'lint-outline-bpmn.py')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
from bpmn_lib import TECH_TERMS  # noqa: E402

OUT_OK = textwrap.dedent('''\
    # BPMN Outline — Uji: lint
    > Alur: Operator memilih bidang ilmu dan verdict. Setelah lengkap, sistem menyimpan verdict dosen.
    > Disetujui user: 2026-12-07, oleh: fixture lint
    ## Lanes
    | Lane | Aktor |
    |------|-------|
    | L1 | Operator |
    | L2 | Sistem |
    ## Steps
    | ID | Lane | Tipe | Nama | Sumber |
    |----|------|------|------|--------|
    | S | L1 | start | Mulai | |
    | T_Pilih | L1 | userTask | Pilih bidang ilmu dan verdict | PRD §6-4 |
    | G_Sesuai | L1 | gateway | Sudah sesuai? | BR-3 |
    | S_Simpan | L2 | serviceTask | Simpan verdict dosen | FR-6 |
    | E | L2 | end | Selesai | |
    ## Flows
    | Dari | Ke | Label (untuk gateway) |
    |------|----|------------------------|
    | S | T_Pilih | |
    | T_Pilih | G_Sesuai | |
    | G_Sesuai | S_Simpan | Ya |
    | G_Sesuai | E | Tidak |
    | S_Simpan | E | |
''')

OUT_TANPA_SUMBER = OUT_OK.replace('| ID | Lane | Tipe | Nama | Sumber |', '| ID | Lane | Tipe | Nama |') \
    .replace('|----|------|------|------|--------|', '|----|------|------|------|') \
    .replace('| T_Pilih | L1 | userTask | Pilih bidang ilmu dan verdict | PRD §6-4 |',
             '| T_Pilih | L1 | userTask | Pilih bidang ilmu dan verdict |') \
    .replace('| G_Sesuai | L1 | gateway | Sudah sesuai? | BR-3 |',
             '| G_Sesuai | L1 | gateway | Sudah sesuai? |') \
    .replace('| S_Simpan | L2 | serviceTask | Simpan verdict dosen | FR-6 |',
             '| S_Simpan | L2 | serviceTask | Simpan verdict dosen |')

TANPA_ALUR = OUT_OK.replace('> Alur: Operator memilih bidang ilmu dan verdict. '
                            'Setelah lengkap, sistem menyimpan verdict dosen.\n', '')


def run_lint(text):
    fd, path = tempfile.mkstemp(suffix='.outline.md')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(text)
    try:
        p = subprocess.run([sys.executable, SCRIPT, path], capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr
    finally:
        os.unlink(path)


class TestLintOutline(unittest.TestCase):
    def test_bersih_exit_0(self):
        rc, out = run_lint(OUT_OK)
        self.assertEqual(rc, 0, out)
        self.assertNotIn('[FAIL]', out)
        self.assertNotIn('[TANYA-USER]', out)

    def test_start_end_tanpa_sumber_tidak_ditanyakan(self):
        # S & E memang tanpa Sumber di OUT_OK — tetap exit 0 (bukan task/gateway).
        rc, out = run_lint(OUT_OK)
        self.assertEqual(rc, 0, out)
        self.assertNotIn('S:', out.replace('S_Simpan', ''))

    def test_alur_hilang_exit_1(self):
        rc, out = run_lint(TANPA_ALUR)
        self.assertEqual(rc, 1, out)
        self.assertIn('alur', out)

    def test_kolom_sumber_hilang_exit_1(self):
        rc, out = run_lint(OUT_TANPA_SUMBER)
        self.assertEqual(rc, 1, out)
        self.assertIn('Sumber', out)

    def test_sumber_kosong_exit_2_dengan_id(self):
        rc, out = run_lint(OUT_OK.replace('Pilih bidang ilmu dan verdict | PRD §6-4',
                                          'Pilih bidang ilmu dan verdict |'))
        self.assertEqual(rc, 2, out)
        self.assertIn('T_Pilih', out)

    def test_perlu_konfirmasi_exit_2(self):
        rc, out = run_lint(OUT_OK.replace('Pilih bidang ilmu dan verdict | PRD §6-4',
                                          'Pilih bidang ilmu dan verdict | PERLU-KONFIRMASI'))
        self.assertEqual(rc, 2, out)
        self.assertIn('T_Pilih', out)

    def test_campuran_exit_2_semua_temuan_tampil(self):
        rc, out = run_lint(TANPA_ALUR.replace('Pilih bidang ilmu dan verdict | PRD §6-4',
                                              'Pilih bidang ilmu dan verdict |'))
        self.assertEqual(rc, 2, out)          # need-user menang atas fail
        self.assertIn('alur', out)            # temuan fail tetap dicetak
        self.assertIn('T_Pilih', out)         # temuan need-user juga

    # ---- L5–L7 (anti-halu) ----

    def test_tech_terms_memuat_kasus_nyata(self):
        nama = [lbl for lbl, _ in TECH_TERMS]
        for wajib in ('updateOrCreate', 'polimorfik', 'read-only', 'guard', 'API',
                      'snake_case', 'camelCase'):
            self.assertIn(wajib, nama)

    def test_istilah_teknis_exit_1(self):
        rc, out = run_lint(OUT_OK.replace('Pilih bidang ilmu dan verdict | PRD §6-4',
                                          'Pilih bidang ilmu (updateOrCreate) | PRD §6-4'))
        self.assertEqual(rc, 1, out)
        self.assertIn('updateOrCreate', out)
        self.assertIn('T_Pilih', out)

    def test_snake_case_status_internal_exit_1(self):
        rc, out = run_lint(OUT_OK.replace('Simpan verdict dosen', 'Ubah status ke prodi_selesai'))
        self.assertEqual(rc, 1, out)
        self.assertIn('snake_case', out)

    def test_gateway_dobel_negasi_exit_1(self):
        rc, out = run_lint(OUT_OK.replace('Sudah sesuai?', 'Tidak sesuai?')
                           .replace('| G_Sesuai | S_Simpan | Ya |', '| G_Sesuai | S_Simpan | tidak (sesuai) |'))
        self.assertEqual(rc, 1, out)
        self.assertIn('dobel-negasi', out)

    def test_gateway_negasi_tunggal_warn_exit_0(self):
        rc, out = run_lint(OUT_OK.replace('Sudah sesuai?', 'Tidak sesuai?')
                           .replace('| G_Sesuai | E | Tidak |', '| G_Sesuai | E | Lewati |'))
        self.assertEqual(rc, 0, out)
        self.assertIn('[WARN] negasi-tunggal', out)

    def test_gateway_positif_label_tidak_aman_exit_0(self):
        # Pertanyaan positif + label "Tidak" = penggunaan sah — TANPA warn negasi.
        rc, out = run_lint(OUT_OK)
        self.assertEqual(rc, 0, out)
        self.assertNotIn('negasi', out)

    def test_lane_tunggal_dengan_sistem_warn_exit_0(self):
        satu_lane = OUT_OK.replace('| L2 | Sistem |\n', '') \
            .replace('| S_Simpan | L2 |', '| S_Simpan | L1 |') \
            .replace('| E | L2 |', '| E | L1 |')
        rc, out = run_lint(satu_lane)
        self.assertEqual(rc, 0, out)
        self.assertIn('[WARN] lane-tunggal', out)


if __name__ == '__main__':
    unittest.main()
