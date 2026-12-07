# test_validate_cli.py — CLI validator harus memberi pesan SATU BARIS yang terbaca
# pada outline/XML invalid (bukan traceback Python) — Review Focus #1 & #5.
import importlib.util, os, subprocess, sys, unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(_HERE, '..'))
VALIDATOR = os.path.join(REPO, 'scripts', 'validate-bpmn.py')

BAD_OUTLINE = """# BPMN Outline — Uji: lane hilang
## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Orang |
## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| S | L9 | start | Mulai |
## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| S | S | |
"""

BAD_XML = 'ini bukan XML sama sekali {{{'


class TestValidateCli(unittest.TestCase):
    def _run(self, outline_text, xml_text):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            o = os.path.join(d, 'o.outline.md')
            b = os.path.join(d, 'o.bpmn')
            open(o, 'w').write(outline_text)
            open(b, 'w').write(xml_text)
            return subprocess.run([sys.executable, VALIDATOR, o, b], capture_output=True, text=True)

    def test_invalid_outline_single_line_error_no_traceback(self):
        r = self._run(BAD_OUTLINE, '<definitions/>')
        self.assertEqual(r.returncode, 1)
        self.assertNotIn('Traceback', r.stderr, 'CLI tidak boleh memuntahkan traceback')
        self.assertIn('L9', r.stderr)

    def test_invalid_xml_single_line_error_no_traceback(self):
        r = self._run('# BPMN Outline — X\n', BAD_XML)
        self.assertEqual(r.returncode, 1)
        self.assertNotIn('Traceback', r.stderr, 'CLI tidak boleh memuntahkan traceback')
        self.assertIn('XML', r.stderr)


if __name__ == '__main__':
    unittest.main()
