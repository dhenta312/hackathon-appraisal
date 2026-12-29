# test_validate_geometry.py — aturan geometri 6-10 validator BPMN nano.
# Baseline = fixture geometry-ok (trivially valid). linear.* dipakai test struktur (T3).
import importlib.util, os, re, sys, unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    'validate_bpmn', os.path.join(_HERE, '..', 'scripts', 'validate-bpmn.py'))
validate_bpmn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(validate_bpmn)
run_checks = validate_bpmn.run_checks

FIX = os.path.join(_HERE, 'fixtures')


def load(name):
    return open(os.path.join(FIX, name), encoding='utf-8').read()


def errors(o, b):
    return [c for c in run_checks(o, b) if not c['ok']]


def fails_rule(o, b, rule):
    return [c for c in run_checks(o, b) if not c['ok'] and c['rule'] == rule]


def set_bounds(xml, shape_elem, x, y, w=None, h=None):
    """Ganti dc:Bounds pada BPMNShape bpmnElement=<shape_elem> (tanpa DI suffix)."""
    pat = re.compile(
        r'(<bpmndi:BPMNShape id="%s_di" bpmnElement="%s">\s*<dc:Bounds )'
        r'x="[-0-9.]+" y="[-0-9.]+" width="[-0-9.]+" height="[-0-9.]+" ?/?>' % (shape_elem, shape_elem))

    def repl(m):
        old = re.search(r'width="([-0-9.]+)" height="([-0-9.]+)"', m.group(0))
        ow = old.group(1) if w is None else str(w)
        oh = old.group(2) if h is None else str(h)
        return '%sx="%s" y="%s" width="%s" height="%s" />' % (m.group(1), x, y, ow, oh)

    out, n = pat.subn(repl, xml)
    assert n == 1, 'bounds %s tidak ketemu' % shape_elem
    return out


class TestValidateGeometry(unittest.TestCase):
    def setUp(self):
        self.o = load('geometry-ok.outline.md')
        self.b = load('geometry-ok.bpmn')

    # --- baseline ---

    def test_valid_baseline_passes_all_rules(self):
        self.assertEqual(errors(self.o, self.b), [])
        rules = {c['rule'] for c in run_checks(self.o, self.b)}
        self.assertEqual(rules, set(range(1, 13)))   # aturan 1-12 semuanya dilaporkan (11-12: spec anti-halu)

    # --- rule 6: overlap ---

    def test_overlap_fails_rule6(self):
        b = set_bounds(self.b, 'T', 200, 70)          # irisan dengan S [180,216]x[80,116]
        r = fails_rule(self.o, b, 6)
        self.assertTrue(r, 'rule 6 harus FAIL')
        self.assertIn('T', r[0]['msg'])

    def test_overlap_lane_shapes_fails_rule6(self):
        lane2 = ('<bpmndi:BPMNShape id="Lane_Lain_di" bpmnElement="Lane_Lain">\n'
                 '        <dc:Bounds x="160" y="50" width="400" height="150" />\n'
                 '      </bpmndi:BPMNShape>')
        b = self.b.replace('<bpmndi:BPMNShape id="S_di"', lane2 + '\n      <bpmndi:BPMNShape id="S_di"')
        # lane Lain tak dikenal semantic; parser tetap membacanya sebagai shape lane
        self.assertTrue(fails_rule(self.o, b, 6))

    # --- rule 7: diagonal ---

    def test_diagonal_fails_rule7(self):
        b = self.b.replace(
            '<bpmndi:BPMNEdge id="F2_di" bpmnElement="F2"><di:waypoint x="380" y="98" /><di:waypoint x="450" y="98" /></bpmndi:BPMNEdge>',
            '<bpmndi:BPMNEdge id="F2_di" bpmnElement="F2"><di:waypoint x="380" y="98" /><di:waypoint x="450" y="120" /></bpmndi:BPMNEdge>')
        r = fails_rule(self.o, b, 7)
        self.assertTrue(r, 'rule 7 harus FAIL')
        self.assertIn('F2', r[0]['msg'])

    # --- rule 8: edge menembus shape pihak ketiga ---

    def test_edge_crossing_third_party_fails_rule8(self):
        # edge asing vertikal x=330 menembus T [280,380]x[70,150]
        foreign = ('<bpmndi:BPMNEdge id="FX_di" bpmnElement="FX">'
                   '<di:waypoint x="330" y="41" /><di:waypoint x="330" y="219" /></bpmndi:BPMNEdge>')
        b = self.b.replace('    </bpmndi:BPMNPlane>', '      ' + foreign + '\n    </bpmndi:BPMNPlane>')
        r = fails_rule(self.o, b, 8)
        self.assertTrue(r, 'rule 8 harus FAIL')
        self.assertIn('T', r[0]['msg'])

    def test_edge_touching_own_source_target_is_ok(self):
        # F1 keluar dari tepi kanan S — bukan pihak ketiga, tidak boleh dilaporkan
        self.assertFalse(fails_rule(self.o, self.b, 8))

    # --- rule 9: node dalam lane-nya ---

    def test_node_outside_lane_fails_rule9(self):
        b = set_bounds(self.b, 'T', 280, 300)         # keluar lane [40,220]
        r = fails_rule(self.o, b, 9)
        self.assertTrue(r, 'rule 9 harus FAIL')
        self.assertIn('T', r[0]['msg'])

    def test_lane_without_di_is_skipped_rule9(self):
        # linear.bpmn tidak punya DI shape lane → rule 9 tidak boleh meledak/lapor
        o2 = load('linear.outline.md')
        b2 = load('linear.bpmn')
        self.assertEqual([c for c in fails_rule(o2, b2, 9)], [])

    # --- rule 10: label muat di shape (task saja) ---

    def test_long_label_fails_rule10(self):
        long_name = 'Panjang sekali ' * 5 + 'x'      # 80 char
        b = self.b.replace('<bpmn:task id="T" name="Proses">', '<bpmn:task id="T" name="%s">' % long_name)
        o = self.o.replace('| T | L1 | task | Proses |', '| T | L1 | task | %s |' % long_name)
        r = fails_rule(o, b, 10)
        self.assertTrue(r, 'rule 10 harus FAIL')
        self.assertIn('T', r[0]['msg'])

    def test_short_label_passes_rule10(self):
        self.assertFalse(fails_rule(self.o, self.b, 10))

    def test_gateway_label_not_checked_rule10(self):
        # gateway bernama panjang TIDAK ditolak rule 10 (label dirender di luar kotak)
        r = fails_rule(self.o, self.b, 10)
        self.assertEqual(r, [])


if __name__ == '__main__':
    unittest.main()
