# test_lint_outline.py — lint anti-halu outline BPMN (L1–L7). Lihat
# references/bpmn-outline-format.md §lint & spec 2026-12-28-nano-bpmn-antihalu.
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts', 'lint-outline-bpmn.py')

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


if __name__ == '__main__':
    unittest.main()
