# test_layout_sync.py — guard sinkronisasi LAYOUT (bpmn-lib.mjs) ↔ TEXT_PARAMS
# (validate-bpmn.py) ↔ tabel "Parameter layout" (bpmn-outline-format.md).
# Drift satu nilai = rule 10 melemah diam-diam / generator false-FAIL.
import importlib.util, os, re, sys, unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    'validate_bpmn', os.path.join(_HERE, '..', 'scripts', 'validate-bpmn.py'))
validate_bpmn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(validate_bpmn)

LIB_MJS = os.path.join(_HERE, '..', 'scripts', 'bpmn-lib.mjs')


def extract_layout_from_mjs():
    src = open(LIB_MJS, encoding='utf-8').read()
    m = re.search(r'export const LAYOUT = \{(.*?)\};', src, re.S)
    assert m, 'blok LAYOUT tidak ketemu di bpmn-lib.mjs'
    body = m.group(1)
    values = {}
    for key, num in re.findall(r'([A-Z_]+):\s*([0-9.]+)', body):
        values[key] = float(num) if '.' in num else int(num)
    return values


class TestLayoutSync(unittest.TestCase):
    def test_mjs_layout_matches_python_text_params(self):
        js = extract_layout_from_mjs()
        py = validate_bpmn.TEXT_PARAMS
        self.assertEqual(set(js), set(py),
                         'kunci LAYOUT (mjs) ≠ TEXT_PARAMS (py): %s vs %s' % (sorted(js), sorted(py)))
        for key in py:
            self.assertEqual(js[key], py[key],
                             'nilai %s beda: mjs=%s py=%s — ubah ketiga tempat (mjs, py, referensi)' % (key, js[key], py[key]))


if __name__ == '__main__':
    unittest.main()
