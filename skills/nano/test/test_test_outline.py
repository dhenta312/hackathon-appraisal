# test_test_outline.py — parser outline skenario uji (tahap 1 alur pengujian nano).
# Lihat references/test-scenario-outline-format.md untuk spesifikasi format.
import os, sys, tempfile, textwrap, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from test_lib import parse_outline, OutlineError, validate_outline

SRC = textwrap.dedent('''\
    # Test Outline — Penilaian Kinerja v1.0
    > Disetujui user: 2026-12-15, oleh: Nuki
    > Profil environment: local — frontend http://localhost:4300, api http://127.0.0.1:8002/api

    ## Skenario
    | ID | Nama | Tipe | Prioritas | Sumber |
    |----|------|------|-----------|--------|
    | S01 | Login dengan password salah | UI | kritis | doc |
    | S02 | Cek daftar penilaian via API | API | normal | eksplorasi |

    ## Langkah — S01: Login dengan password salah
    | No | Langkah | Expected |
    |----|---------|----------|
    | 1 | Buka halaman /login | Form login tampil |
    | 2 | Isi email valid + password salah, klik Masuk | Muncul pesan kredensial salah |

    ## Langkah — S02: Cek daftar penilaian via API
    | No | Langkah | Expected |
    |----|---------|----------|
    | 1 | GET /api/penilaian tanpa token | Respons 401, tanpa data |
    | 2 | GET /api/penilaian dengan token valid | Respons 200, daftar terurut |

    ## DataChecks — S01
    | Verifikasi | Via | Expected |
    |------------|-----|----------|
    | Attempt login tercatat | api: GET /api/login-attempts | status 200, data berisi |

    ## DocGaps
    | Dokumen bilang | Kenyataan saat eksplorasi | Dampak |
    |----------------|---------------------------|--------|
    | Fitur ekspor PDF | Tidak ditemukan di app | Temuan awal |
''')


class OutlineTestBase(unittest.TestCase):
    def _write(self, text):
        f = tempfile.NamedTemporaryFile('w', suffix='.outline.md', delete=False)
        f.write(text)
        f.close()
        self.addCleanup(os.unlink, f.name)
        return f.name


class TestOutlineParser(OutlineTestBase):
    def test_parse_outline_valid(self):
        p = parse_outline(self._write(SRC))
        self.assertEqual(p['title'], 'Test Outline — Penilaian Kinerja v1.0')
        self.assertIn('2026-12-15', p['approved'])
        self.assertIn('local', p['env'])
        self.assertEqual(len(p['scenarios']), 2)
        s1 = p['scenarios'][0]
        self.assertEqual(s1['id'], 'S01')
        self.assertEqual(s1['tipe'], 'UI')
        self.assertEqual(s1['prioritas'], 'kritis')
        self.assertEqual(s1['sumber'], 'doc')
        self.assertEqual(s1['langkah'][1]['no'], '2')
        self.assertIn('kredensial salah', s1['langkah'][1]['expected'])
        self.assertEqual(s1['datachecks'][0]['via'], 'api: GET /api/login-attempts')
        self.assertEqual(p['scenarios'][1]['tipe'], 'API')
        self.assertEqual(p['docgaps'][0]['dampak'], 'Temuan awal')

    def test_pipe_dalam_sel_tidak_merusak_kolom(self):
        src = SRC.replace('Isi email valid + password salah',
                          'Isi email valid + password \\|password\\| salah')
        p = parse_outline(self._write(src))
        self.assertIn('|password|', p['scenarios'][0]['langkah'][1]['langkah'])
        self.assertEqual(p['scenarios'][0]['langkah'][1]['expected'],
                         'Muncul pesan kredensial salah')      # kolom tetap benar

    def test_valid_outline_tanpa_datachecks_dan_docgaps(self):
        minimal = SRC.split('## DataChecks')[0]                 # potong bagian opsional
        p = parse_outline(self._write(minimal))
        self.assertEqual(p['scenarios'][0]['datachecks'], [])
        self.assertEqual(p['docgaps'], [])
        self.assertEqual(validate_outline(p), [])

    def test_id_kosong_ditolak_saats_parse(self):
        src = SRC.replace('| S01 |', '|      |')                # kolom ID kosong
        with self.assertRaises(OutlineError) as cm:
            parse_outline(self._write(src))
        self.assertIn('ID', str(cm.exception))


class TestValidateOutline(OutlineTestBase):
    def test_expected_kosong_ditolak(self):
        src = SRC.replace('| 1 | Buka halaman /login | Form login tampil |',
                          '| 1 | Buka halaman /login | |')
        p = parse_outline(self._write(src))
        msgs = validate_outline(p)
        self.assertTrue(any('S01' in m and 'langkah 1' in m for m in msgs), msgs)

    def test_tipe_tak_dikenal_ditolak(self):
        src = SRC.replace('| S01 | Login dengan password salah | UI |',
                          '| S01 | Login dengan password salah | E2E |')
        p = parse_outline(self._write(src))
        msgs = validate_outline(p)
        self.assertTrue(any('S01' in m and 'UI' in m and 'API' in m for m in msgs), msgs)

    def test_skenario_tanpa_tabel_langkah_ditolak(self):
        src = SRC.replace('## Langkah — S01: Login dengan password salah\n'
                          '| No | Langkah | Expected |\n|----|---------|----------|\n'
                          '| 1 | Buka halaman /login | Form login tampil |\n'
                          '| 2 | Isi email valid + password salah, klik Masuk | Muncul pesan kredensial salah |\n',
                          '')                               # tabel Langkah S01 hilang seluruhnya
        p = parse_outline(self._write(src))
        msgs = validate_outline(p)
        self.assertTrue(any('S01' in m for m in msgs), msgs)

    def test_langkah_kosong_ditolak(self):
        src = SRC.replace('| 1 | Buka halaman /login | Form login tampil |\n'
                          '| 2 | Isi email valid + password salah, klik Masuk | Muncul pesan kredensial salah |\n',
                          '')                               # tabel Langkah ada tapi tanpa baris
        p = parse_outline(self._write(src))
        msgs = validate_outline(p)
        self.assertTrue(any('S01' in m for m in msgs), msgs)

    def test_prioritas_dan_sumber_ditolak(self):
        src = SRC.replace('| kritis | doc |', '| urgent | jira |')
        p = parse_outline(self._write(src))
        msgs = validate_outline(p)
        self.assertTrue(any('kritis' in m or 'normal' in m for m in msgs), msgs)
        self.assertTrue(any('doc' in m or 'eksplorasi' in m for m in msgs), msgs)

    def test_tabel_langkah_orphan_ditolak_saat_parse(self):
        src = SRC.replace('| S02 | Cek daftar penilaian via API | API | normal | eksplorasi |\n', '')
        with self.assertRaises(OutlineError) as cm:     # tabel 'Langkah — S02' jadi yatim
            parse_outline(self._write(src))
        self.assertIn('S02', str(cm.exception))

    def test_valid_mengembalikan_kosong_untuk_src(self):
        p = parse_outline(self._write(SRC))
        self.assertEqual(validate_outline(p), [])

    def test_tanpa_persetujuan_user_ditolak(self):
        src = SRC.replace('> Disetujui user: 2026-12-15, oleh: Nuki\n', '')
        p = parse_outline(self._write(src))
        msgs = validate_outline(p)
        self.assertTrue(any('Disetujui' in m or 'persetujuan' in m for m in msgs), msgs)


class TestCliMode(unittest.TestCase):
    """Mode CLI: python3 test_lib.py <outline.md> → 'OK: N skenario, M docgap' / exit 1."""

    def test_cli_ok_dan_gagal(self):
        import subprocess, sys
        lib = os.path.join(os.path.dirname(__file__), '..', 'scripts', 'test_lib.py')
        path = tempfile.NamedTemporaryFile('w', suffix='.md', delete=False)
        path.write(SRC)
        path.close()
        r = subprocess.run([sys.executable, lib, path.name], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('OK: 2 skenario', r.stdout)
        self.assertIn('1 docgap', r.stdout)
        bad = tempfile.NamedTemporaryFile('w', suffix='.md', delete=False)
        bad.write(SRC.replace('| 1 | Buka halaman /login | Form login tampil |',
                              '| 1 | Buka halaman /login | |'))
        bad.close()
        r2 = subprocess.run([sys.executable, lib, bad.name], capture_output=True, text=True)
        self.assertEqual(r2.returncode, 1)
        self.assertIn('S01', r2.stdout + r2.stderr)
        for f in (path.name, bad.name):
            os.unlink(f)


if __name__ == '__main__':
    unittest.main()
