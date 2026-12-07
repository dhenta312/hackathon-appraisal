# test_bpmn_parser.py — parse_bpmn: XML BPMN → struktur data validator.
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from bpmn_lib import parse_bpmn

FIXTURE = os.path.join(os.path.dirname(__file__), 'fixtures', 'linear.bpmn')

# XML semantic minimal TANPA BPMNDI (DI) — untuk test "missing DI tidak crash".
MINIMAL_SEMANTIC = '''<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"
                  xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"
                  id="Defs" targetNamespace="http://bpmn.io/schema/bpmn">
  <bpmn:process id="P_1" isExecutable="false">
    <bpmn:startEvent id="S_1" name="Mulai"><bpmn:outgoing>F_1</bpmn:outgoing></bpmn:startEvent>
    <bpmn:endEvent id="E_1" name="Selesai"><bpmn:incoming>F_1</bpmn:incoming></bpmn:endEvent>
    <bpmn:sequenceFlow id="F_1" sourceRef="S_1" targetRef="E_1" />
  </bpmn:process>
</bpmn:definitions>'''


class TestBpmnParser(unittest.TestCase):
    def setUp(self):
        self.xml = open(FIXTURE).read()

    def test_parse_bpmn_basic(self):
        d = parse_bpmn(self.xml)
        self.assertTrue(d['process_id'])
        self.assertGreaterEqual(len(d['lane_of']), 1)
        # tiap flow punya shape_of utk source & target; tiap flow punya 1 edge dgn >=2 waypoints
        for f in d['flows']:
            self.assertIn(f['source'], d['shape_of'])
            self.assertIn(f['target'], d['shape_of'])
            e = next(e for e in d['edges'] if e['flow'] == f['id'])
            self.assertGreaterEqual(len(e['waypoints']), 2)

    def test_parse_bpmn_missing_di_no_crash(self):
        d = parse_bpmn(MINIMAL_SEMANTIC)
        self.assertEqual(d['shape_of'], {})
        self.assertEqual(d['edges'], [])
        self.assertEqual(set(d['flow_nodes']), {'S_1', 'E_1'})

    def test_flows_have_normalized_fields(self):
        d = parse_bpmn(self.xml)
        for f in d['flows']:
            self.assertIn('id', f)
            self.assertIn('source', f)
            self.assertIn('target', f)
            self.assertIn('name', f)   # str | None

    def test_lane_membership_from_flownoderef(self):
        d = parse_bpmn(self.xml)
        self.assertTrue(d['lanes'])
        for lane_id, info in d['lanes'].items():
            self.assertIn('name', info)
        # node yang terdaftar di lane memang ada di flow_nodes
        for node_id in d['lane_of']:
            self.assertIn(node_id, d['flow_nodes'])


if __name__ == '__main__':
    unittest.main()
