# test_validate_overlap.py — rule 11 (edge×edge colinear overlap) & rule 12
# (label menimpa shape/garis flow lain) — spec anti-halu 2026-12-28, vonis user
# "tidak lolos" pada pilot v2: kerapian garis/label harus dijaga validator.
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    'validate_bpmn', os.path.join(HERE, '..', 'scripts', 'validate-bpmn.py'))
validate_bpmn = importlib.util.module_from_spec(_spec)
sys.modules['validate_bpmn'] = validate_bpmn
_spec.loader.exec_module(validate_bpmn)
from bpmn_lib import parse_bpmn  # noqa: E402

GEN = ['skills/nano/scripts/generate-bpmn.mjs']
FIXTURE = os.path.join(HERE, 'fixtures', 'branch-cross-lane.outline.md')


def gen_xml(outline_path):
    out = os.path.join(HERE, '..', '..', '..', 'tmp-validate-overlap.bpmn')
    subprocess.run(['node', GEN[0], outline_path, '-o', out], check=True, capture_output=True)
    with open(out, encoding='utf-8') as f:
        xml = f.read()
    os.unlink(out)
    return xml


def nth_waypoint_y(xml, flow_id, n):
    """Y waypoint ke-n (0-based) milik flow tertentu dari DI."""
    m = re.search(r'<bpmndi:BPMNEdge id="%s_di"[^>]*>(.*?)</bpmndi:BPMNEdge>' % flow_id, xml, re.S)
    ys = re.findall(r'<di:waypoint x="[-\d.]+" y="([-\d.]+)" />', m.group(1))
    return ys[n]


def set_waypoint_xy(xml, flow_id, n, new_x, new_y):
    m = re.search(r'(<bpmndi:BPMNEdge id="%s_di"[^>]*>)(.*?)(</bpmndi:BPMNEdge>)' % flow_id, xml, re.S)
    block = m.group(2)
    idx = -1

    def repl(mo):
        nonlocal idx
        idx += 1
        if idx == n:
            return '<di:waypoint x="%s" y="%s" />' % (new_x, new_y)
        return mo.group(0)

    block2 = re.sub(r'<di:waypoint x="([-\d.]+)" y="([-\d.]+)" />', repl, block)
    return xml[:m.start(2)] + block2 + xml[m.end(2):]


class TestRuleOverlap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clean_xml = gen_xml(FIXTURE)

    def test_diagram_fixture_bersih_12_aturan_pass(self):
        checks = validate_bpmn.run_checks(open(FIXTURE, encoding='utf-8').read(), self.clean_xml)
        fails = [c for c in checks if not c['ok']]
        self.assertEqual(fails, [], 'fixture generator harus lolos semua aturan: %s' % fails)
        self.assertEqual(max(c['rule'] for c in checks), 12, 'aturan terakhir = 12')

    def test_parse_bpmn_membaca_label(self):
        b = parse_bpmn(self.clean_xml)
        labeled = [fid for fid, r in b['labels'].items() if r.get('w')]
        self.assertTrue(labeled, 'ada BPMNLabel yang terbaca dari DI')

    def _labeled_flow(self):
        b = parse_bpmn(self.clean_xml)
        return next(fid for fid, r in b['labels'].items() if r.get('w'))

    def test_rule11_fail_bila_dua_segmen_colinear_tumpang_tindih(self):
        # Flow_1 segmen terakhir (y=120, x[..296]) direntangkan sampai x=420 —
        # melintasi span Flow_2 (y=120, x[396..476]) → colinear overlap
        bad = set_waypoint_xy(self.clean_xml, 'Flow_1', 3, 420.0, 120.0)
        checks = validate_bpmn.run_checks(open(FIXTURE, encoding='utf-8').read(), bad)
        r11 = next(c for c in checks if c['rule'] == 11)
        self.assertFalse(r11['ok'], 'rule 11 harus FAIL: %s' % r11['msg'])
        self.assertIn('tumpang tindih', r11['msg'])

    def test_rule12_fail_bila_label_menimpa_shape(self):
        fid = self._labeled_flow()
        m = re.search(r'<bpmndi:BPMNShape id="(T_Login)_di"[^>]*>\s*<dc:Bounds x="([-\d.]+)" y="([-\d.]+)"',
                      self.clean_xml)
        self.assertTrue(m, 'shape T_Login ada di DI fixture')
        bad = re.sub(r'(<bpmndi:BPMNEdge id="%s_di"[^>]*>.*?<dc:Bounds x=")([-\d.]+)(" y=")([-\d.]+)(")' % fid,
                     lambda mo: mo.group(1) + m.group(2) + mo.group(3) + m.group(3) + mo.group(5),
                     self.clean_xml, count=1, flags=re.S)
        checks = validate_bpmn.run_checks(open(FIXTURE, encoding='utf-8').read(), bad)
        r12 = next(c for c in checks if c['rule'] == 12)
        self.assertFalse(r12['ok'], 'rule 12 harus FAIL: %s' % r12['msg'])

    def test_rule12_fail_bila_label_ditimpa_garis_flow_lain(self):
        fid = self._labeled_flow()
        # pindahkan label ke JALUR flow lain (bukan miliknya): pusat label tepat di garis
        b = parse_bpmn(self.clean_xml)
        other = next(f['id'] for f in b['flows'] if f['id'] != fid)
        m_o = re.search(r'<bpmndi:BPMNEdge id="%s_di"[^>]*>(.*?)</bpmndi:BPMNEdge>' % other, self.clean_xml, re.S)
        pts = re.findall(r'<di:waypoint x="([-\d.]+)" y="([-\d.]+)" />', m_o.group(1))
        y_o = float(pts[len(pts) // 2][1])
        x_o = (float(pts[0][0]) + float(pts[-1][0])) / 2
        w = b['labels'][fid]['w']
        m = re.search(r'(<bpmndi:BPMNEdge id="%s_di"[^>]*>.*?<bpmndi:BPMNLabel><dc:Bounds x=")([-\d.]+)(" y=")([-\d.]+)(")' % fid,
                      self.clean_xml, flags=re.S)
        self.assertTrue(m, '%s berlabel di fixture' % fid)
        bad = self.clean_xml[:m.start(2)] + ('%g' % (x_o - w / 2)) + self.clean_xml[m.end(2):m.start(4)] + ('%g' % (y_o - 7)) + self.clean_xml[m.end(4):]
        checks = validate_bpmn.run_checks(open(FIXTURE, encoding='utf-8').read(), bad)
        r12 = next(c for c in checks if c['rule'] == 12)
        self.assertFalse(r12['ok'], 'rule 12 harus FAIL (label × garis): %s' % r12['msg'])


if __name__ == '__main__':
    unittest.main()
