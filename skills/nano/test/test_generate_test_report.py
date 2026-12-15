# test_generate_test_report.py — generator QA TEST docx + validasi results + vonis.
# Kontrak interface: brief Task 3 (compute_verdict, validate_results, CLI --out <base>).
import base64, json, os, struct, subprocess, sys, tempfile, textwrap, unittest, zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from test_lib import parse_outline
from generate_test_report import compute_verdict, validate_results

GEN = os.path.join(os.path.dirname(__file__), '..', 'scripts', 'generate_test_report.py')


def make_png(w, h):
    """PNG valid (RGB putih) ukuran w×h — stdlib saja, untuk membedakan gambar tanam."""
    def chunk(typ, data):
        return (struct.pack('>I', len(data)) + typ + data
                + struct.pack('>I', zlib.crc32(typ + data) & 0xffffffff))
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
    raw = b''.join(b'\x00' + b'\xff\xff\xff' * w for _ in range(h))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


OUTLINE = textwrap.dedent('''\
    # Test Outline — Sistem Uji v1.0
    > Disetujui user: 2026-12-15, oleh: Nuki
    > Profil environment: local — frontend http://localhost:4300

    ## Skenario
    | ID | Nama | Tipe | Prioritas | Sumber |
    |----|------|------|-----------|--------|
    | S01 | Login dengan password salah | UI | kritis | doc |
    | S02 | Simpan draf penilaian | UI | kritis | doc |
    | S03 | Daftar penilaian via API | API | normal | eksplorasi |

    ## Langkah — S01: Login dengan password salah
    | No | Langkah | Expected |
    |----|---------|----------|
    | 1 | Isi email valid + password salah | Pesan kredensial salah |

    ## Langkah — S02: Simpan draf penilaian
    | No | Langkah | Expected |
    |----|---------|----------|
    | 1 | Isi form lalu klik Simpan draf | Draf tersimpan, pesan sukses |

    ## Langkah — S03: Daftar penilaian via API
    | No | Langkah | Expected |
    |----|---------|----------|
    | 1 | GET /api/penilaian dengan token | Respons 200, daftar terurut |

    ## DocGaps
    | Dokumen bilang | Kenyataan saat eksplorasi | Dampak |
    |----------------|---------------------------|--------|
    | Ekspor PDF | Tidak ditemukan di app | Temuan awal |
''')


def results_ok():
    return {
        "sistem": "Sistem Uji", "versi": "v1.0",
        "scenarios": [
            {"id": "S01", "nama": "Login dengan password salah", "tipe": "UI", "status": "PASS",
             "langkah_dijalankan": ["buka /login", "isi form"], "hasil_aktual": "pesan kredensial salah muncul",
             "langkah_reproduksi": [], "screenshots": ["shots/s01-first.png", "shots/s01-final.png"],
             "bukti_api": "", "bukti_data": "", "catatan": ""},
            {"id": "S02", "nama": "Simpan draf penilaian", "tipe": "UI", "status": "FAIL", "severity": "critical",
             "langkah_dijalankan": ["buka form", "klik simpan"], "hasil_aktual": "error 500, draf hilang",
             "langkah_reproduksi": ["buka form", "klik simpan"],
             "screenshots": ["shots/s02-gagal.png", "shots/s02-after.png"],
             "bukti_api": "POST /api/penilaian → 500", "bukti_data": "", "catatan": ""},
            {"id": "S03", "nama": "Daftar penilaian via API", "tipe": "API", "status": "PASS",
             "langkah_dijalankan": ["GET /api/penilaian"], "hasil_aktual": "200, 3 item terurut",
             "langkah_reproduksi": [], "screenshots": ["shots/s03-daftar.png"],
             "bukti_api": "GET /api/penilaian → 200", "bukti_data": "", "catatan": ""},
        ],
    }


class EnvBase(unittest.TestCase):
    """Tmp dir: outline.md + results.json + shots/ (PNG berbagai rasio utk membedakan gambar)."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='nano-gen-')
        self.outline_path = os.path.join(self.dir, 'uji.outline.md')
        with open(self.outline_path, 'w') as f:
            f.write(OUTLINE)
        self.results = results_ok()
        self.shots = os.path.join(self.dir, 'shots')
        os.mkdir(self.shots)
        # rasio beda → tinggi gambar tanam beda → bisa assert representatif mana yang dipakai
        shots = {'s01-first.png': (1, 1), 's01-final.png': (3, 2),          # PASS rep = TERAKHIR (3x2)
                 's02-gagal.png': (2, 1), 's02-after.png': (1, 1),          # FAIL rep = PERTAMA (2x1)
                 's03-daftar.png': (1, 1)}
        for name, (w, h) in shots.items():
            with open(os.path.join(self.shots, name), 'wb') as f:
                f.write(make_png(w, h))

    def write_results(self, results=None):
        path = os.path.join(self.dir, 'uji.results.json')
        with open(path, 'w') as f:
            json.dump(results if results is not None else self.results, f)
        return path

    def gen_docx(self, results=None):
        out = os.path.join(self.dir, 'QA-Test-Report')
        r = subprocess.run([sys.executable, GEN, '--outline', self.outline_path,
                            '--results', self.write_results(results),
                            '--tester', 'nano (Claude Code)', '--date', '2026-12-15',
                            '--env-label', 'local (frontend :4300)', '--out', out],
                           capture_output=True, text=True)
        return out, r

    def parsed(self):
        return parse_outline(self.outline_path)


class TestCliDocx(EnvBase):
    def test_verdict_no_go_karena_critical(self):
        out, r = self.gen_docx()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(out + '.docx'))
        from docx import Document
        d = Document(out + '.docx')
        alltext = '\n'.join(p.text for p in d.paragraphs)
        self.assertIn('NO-GO', alltext)
        self.assertIn('S02', alltext)                     # alasan menyebut skenario bermasalah

    def test_tabel_metadata_lengkap(self):
        out, r = self.gen_docx()
        self.assertEqual(r.returncode, 0, r.stderr)
        from docx import Document
        d = Document(out + '.docx')
        t = d.tables[0]                                   # tabel pertama = metadata (vonis = paragraf)
        text = '\n'.join(c.text for row in t.rows for c in row.cells)
        for label in ('Tester', 'Testing Date', 'Environment', 'Scenario', 'Description'):
            self.assertIn(label, text)
        for val in ('nano (Claude Code)', '2026-12-15', 'local (frontend :4300)', 'Sistem Uji v1.0'):
            self.assertIn(val, text)

    def test_success_error_skipped_tables(self):
        out, r = self.gen_docx()
        self.assertEqual(r.returncode, 0, r.stderr)
        from docx import Document
        from docx.oxml.ns import qn
        d = Document(out + '.docx')
        tables = [(' | '.join(c.text for c in t.rows[0].cells),
                   '\n'.join(c.text for row in t.rows for c in row.cells), t) for t in d.tables]
        succ = next(t for h, body, t in tables if 'Test Case' in h and 'S01' in body)
        err = next(t for h, body, t in tables if 'Test Case' in h and 'S02' in body)
        succ_text = '\n'.join(c.text for row in succ.rows for c in row.cells)
        self.assertIn('S01', succ_text)
        self.assertIn('S03', succ_text)
        self.assertNotIn('S02', succ_text)                # gagal tidak boleh di Success
        err_text = '\n'.join(c.text for row in err.rows for c in row.cells)
        self.assertIn('critical', err_text)               # severity tampil
        self.assertIn('buka form', err_text)              # langkah reproduksi tampil
        self.assertIn('Ekspor PDF', err_text)             # DocGaps masuk Error Scenario
        self.assertIn('Tidak ditemukan di app', err_text)
        # pill: PASS hijau di Success, temuan kuning utk DocGaps
        for row in succ.rows[1:]:
            cell = row.cells[5]
            if cell.text.strip() == 'PASS':
                shd = cell._tc.get_or_add_tcPr().find(qn('w:shd'))
                self.assertEqual(shd.get(qn('w:fill')), 'E6F4EA')
                self.assertEqual(str(cell.paragraphs[0].runs[0].font.color.rgb), '1E7B34')
                break
        else:
            self.fail('tidak ada sel PASS di tabel Success')
        gap_cell = next(c for row in err.rows for c in row.cells if c.text.strip() == 'TEMUAN')
        shd = gap_cell._tc.get_or_add_tcPr().find(qn('w:shd'))
        self.assertEqual(shd.get(qn('w:fill')), 'FEF7E0')

    def test_screenshot_tanam_per_skenario(self):
        out, r = self.gen_docx()
        self.assertEqual(r.returncode, 0, r.stderr)
        from docx import Document
        d = Document(out + '.docx')
        self.assertEqual(len(d.inline_shapes), 3)         # 1 representatif per skenario ber-bukti
        h = [s.height for s in d.inline_shapes]           # urutan tanam: Success (S01, S03) lalu Error (S02)
        emu = lambda inch: int(inch * 914400)
        self.assertAlmostEqual(h[0], emu(2.4 * (2 / 3)), delta=emu(0.05))   # S01 rep = final 3x2 (bukan first 1x1)
        self.assertAlmostEqual(h[2], emu(2.4 * (1 / 2)), delta=emu(0.05))   # S02 rep = gagal 2x1 (bukan after 1x1)
        self.assertAlmostEqual(h[1], emu(2.4), delta=emu(0.05))             # S03 rep 1x1

    def test_cli_menolak_results_tak_lengkap(self):
        res = self.results
        res['scenarios'] = res['scenarios'][:2]           # S03 hilang (simulasi run terputus)
        out, r = self.gen_docx(res)
        self.assertEqual(r.returncode, 1)
        self.assertIn('S03', r.stdout + r.stderr)


class TestCliExitCodes(unittest.TestCase):
    """Kontrak exit code CLI (review #2/#3): PDF gagal → exit 1 (docx+html tetap ada)."""

    def test_pdf_gagal_chrome_absen_exit_1(self):
        import generate_test_report as gen
        d = tempfile.mkdtemp(prefix='nano-exit-')
        outline_path = os.path.join(d, 'u.outline.md')
        with open(outline_path, 'w') as f:
            f.write(OUTLINE)
        os.mkdir(os.path.join(d, 'shots'))
        for name, (w, h) in {'s01-first.png': (1, 1), 's01-final.png': (1, 1),
                             's02-gagal.png': (1, 1), 's02-after.png': (1, 1),
                             's03-daftar.png': (1, 1)}.items():
            with open(os.path.join(d, 'shots', name), 'wb') as f:
                f.write(make_png(w, h))
        results_path = os.path.join(d, 'u.results.json')
        with open(results_path, 'w') as f:
            json.dump(results_ok(), f)
        gen.CHROME = '/tidak/ada/chrome'                      # paksa jalur Chrome absen
        sys.argv = ['gen', '--outline', outline_path, '--results', results_path,
                    '--tester', 't', '--date', '2026-12-15', '--env-label', 'e',
                    '--out', os.path.join(d, 'R'), '--pdf']
        code = gen.main()
        self.assertEqual(code, 1, 'PDF gagal harus exit 1')
        self.assertTrue(os.path.exists(os.path.join(d, 'R.docx')), 'docx tetap tertulis')
        self.assertTrue(os.path.exists(os.path.join(d, 'R.html')), 'html tetap tertulis')
        self.assertFalse(os.path.exists(os.path.join(d, 'R.pdf')))


class TestHtmlPdf(EnvBase):
    def _gen_pdf(self, results=None):
        out = os.path.join(self.dir, 'QA-Test-Report')
        r = subprocess.run([sys.executable, GEN, '--outline', self.outline_path,
                            '--results', self.write_results(results),
                            '--tester', 'nano (Claude Code)', '--date', '2026-12-15',
                            '--env-label', 'local (frontend :4300)', '--out', out, '--pdf'],
                           capture_output=True, text=True)
        return out, r

    def test_html_dan_pdf(self):
        out, r = self._gen_pdf()
        self.assertEqual(r.returncode, 0, r.stderr)
        html = out + '.html'
        self.assertTrue(os.path.exists(html), 'HTML self-contained harus ditulis')
        h = open(html, encoding='utf-8').read()
        self.assertIn('NO-GO', h)
        self.assertIn('data:image/png;base64,', h)        # gambar inline, bukan path relatif
        pdf = out + '.pdf'
        self.assertTrue(os.path.exists(pdf), r.stdout)
        from pypdf import PdfReader
        reader = PdfReader(pdf)
        self.assertGreaterEqual(len(reader.pages), 1)
        self.assertIn('Sistem Uji', reader.pages[0].extract_text())
        self.assertNotIn('**', reader.pages[0].extract_text())   # tanpa markdown literal

    def test_render_pdf_tanpa_chrome_gagal_jelas(self):
        from generate_test_report import render_pdf
        html = os.path.join(self.dir, 'x.html')
        open(html, 'w').write('<html><body>ok</body></html>')
        ok, msg = render_pdf(html, os.path.join(self.dir, 'x.pdf'), chrome='/tidak/ada/chrome')
        self.assertFalse(ok)
        self.assertIn('Chrome', msg)
        self.assertTrue(os.path.exists(html))             # html tetap ada


class TestValidateResults(EnvBase):
    def test_fail_tanpa_severity(self):
        res = self.results
        del res['scenarios'][1]['severity']
        msgs = validate_results(self.parsed(), res, self.dir)
        self.assertTrue(any('S02' in m and 'severity' in m for m in msgs), msgs)

    def test_pass_tanpa_screenshots(self):
        res = self.results
        res['scenarios'][0]['screenshots'] = []
        msgs = validate_results(self.parsed(), res, self.dir)
        self.assertTrue(any('S01' in m for m in msgs), msgs)

    def test_id_outline_tak_ada_di_results(self):
        res = self.results
        res['scenarios'] = res['scenarios'][:1]
        msgs = validate_results(self.parsed(), res, self.dir)
        self.assertTrue(any('S02' in m and 'S03' in m for m in msgs), msgs)

    def test_path_screenshot_tak_ada_di_disk(self):
        res = self.results
        res['scenarios'][2]['screenshots'] = ['shots/hilang.png']
        msgs = validate_results(self.parsed(), res, self.dir)
        self.assertTrue(any('hilang.png' in m for m in msgs), msgs)

    def test_blocked_tanpa_alasan(self):
        res = self.results
        s2 = res['scenarios'][1]
        s2.update(status='BLOCKED', severity=None)
        msgs = validate_results(self.parsed(), res, self.dir)
        self.assertTrue(any('S02' in m and 'alasan' in m for m in msgs), msgs)

    def test_skipped_tanpa_alasan(self):
        res = self.results
        s3 = res['scenarios'][2]
        s3.update(status='SKIPPED', screenshots=[])
        msgs = validate_results(self.parsed(), res, self.dir)
        self.assertTrue(any('S03' in m and 'alasan' in m for m in msgs), msgs)

    def test_severity_tak_dikenal(self):
        res = self.results
        res['scenarios'][1]['severity'] = 'fatal'
        msgs = validate_results(self.parsed(), res, self.dir)
        self.assertTrue(any('S02' in m and 'blocker' in m for m in msgs), msgs)

    def test_valid_tanpa_pesan(self):
        self.assertEqual(validate_results(self.parsed(), self.results, self.dir), [])


class TestVerdictRules(unittest.TestCase):
    def _res(self, *scenarios):
        return {'scenarios': [dict(id=f'S{i:02d}', status=s, severity=sev)
                              for i, (s, sev) in enumerate(scenarios, 1)]}

    def test_fail_major_saja_go_dengan_catatan(self):
        vonis, alasan = compute_verdict(self._res(('FAIL', 'major'), ('PASS', None)))
        self.assertEqual(vonis, 'GO dengan catatan')
        self.assertIn('S01', alasan)

    def test_blocked_no_go(self):
        vonis, _ = compute_verdict(self._res(('PASS', None), ('BLOCKED', None)))
        self.assertEqual(vonis, 'NO-GO')

    def test_semua_pass_go(self):
        vonis, alasan = compute_verdict(self._res(('PASS', None), ('PASS', None)))
        self.assertEqual(vonis, 'GO')

    def test_fail_critical_no_go(self):
        vonis, alasan = compute_verdict(self._res(('PASS', None), ('FAIL', 'critical')))
        self.assertEqual(vonis, 'NO-GO')
        self.assertIn('S02', alasan)


if __name__ == '__main__':
    unittest.main()
