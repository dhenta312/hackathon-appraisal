# test_validate_structure.py — aturan struktur 1-5 validator BPMN nano.
import importlib.util, os, re, sys, unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    'validate_bpmn', os.path.join(_HERE, '..', 'scripts', 'validate-bpmn.py'))
validate_bpmn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(validate_bpmn)
run_checks = validate_bpmn.run_checks

FIX = os.path.join(os.path.dirname(__file__), 'fixtures')


def errors(o, b):
    return [c for c in run_checks(o, b) if not c['ok']]


def load(name):
    return open(os.path.join(FIX, name), encoding='utf-8').read()


def ok_by_rule(o, b, rule):
    checks = run_checks(o, b)
    return next((c for c in checks if c['rule'] == rule), None)


# XML kecil utk kasus gateway: split tanpa label; converging tanpa label.
XML_SPLIT_NO_LABEL = '''<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"
                  xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"
                  xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"
                  xmlns:di="http://www.omg.org/spec/DD/20100524/DI"
                  id="D" targetNamespace="http://bpmn.io/schema/bpmn">
  <bpmn:process id="P" isExecutable="false">
    <bpmn:startEvent id="S" name="Mulai"><bpmn:outgoing>F1</bpmn:outgoing></bpmn:startEvent>
    <bpmn:exclusiveGateway id="G" name="Pilih?"><bpmn:incoming>F1</bpmn:incoming><bpmn:outgoing>F2</bpmn:outgoing><bpmn:outgoing>F3</bpmn:outgoing></bpmn:exclusiveGateway>
    <bpmn:task id="A" name="A"><bpmn:incoming>F2</bpmn:incoming><bpmn:outgoing>F4</bpmn:outgoing></bpmn:task>
    <bpmn:task id="B" name="B"><bpmn:incoming>F3</bpmn:incoming><bpmn:outgoing>F5</bpmn:outgoing></bpmn:task>
    <bpmn:endEvent id="E" name="Selesai"><bpmn:incoming>F4</bpmn:incoming><bpmn:incoming>F5</bpmn:incoming></bpmn:endEvent>
    <bpmn:sequenceFlow id="F1" sourceRef="S" targetRef="G" />
    <bpmn:sequenceFlow id="F2" sourceRef="G" targetRef="A" />
    <bpmn:sequenceFlow id="F3" sourceRef="G" targetRef="B" />
    <bpmn:sequenceFlow id="F4" sourceRef="A" targetRef="E" />
    <bpmn:sequenceFlow id="F5" sourceRef="B" targetRef="E" />
  </bpmn:process>
</bpmn:definitions>'''

OUTLINE_SPLIT_NO_LABEL = '''# BPMN Outline — Uji: split tanpa label
## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Orang |
## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| S | L1 | start | Mulai |
| G | L1 | gateway | Pilih? |
| A | L1 | task | A |
| B | L1 | task | B |
| E | L1 | end | Selesai |
## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| S | G | |
| G | A | Ya |
| G | B | Tidak |
| A | E | |
| B | E | |
'''

# gateway converging: split G BERLABEL (Ya/Tidak), converging M tanpa label → rule 2 OK
XML_CONVERGE = (XML_SPLIT_NO_LABEL
                .replace('<bpmn:sequenceFlow id="F2" sourceRef="G" targetRef="A" />',
                         '<bpmn:sequenceFlow id="F2" name="Ya" sourceRef="G" targetRef="A" />')
                .replace('<bpmn:sequenceFlow id="F3" sourceRef="G" targetRef="B" />',
                         '<bpmn:sequenceFlow id="F3" name="Tidak" sourceRef="G" targetRef="B" />')
                .replace('<bpmn:sequenceFlow id="F4" sourceRef="A" targetRef="E" />',
                         '<bpmn:sequenceFlow id="F4" sourceRef="A" targetRef="M" />')
                .replace('<bpmn:sequenceFlow id="F5" sourceRef="B" targetRef="E" />',
                         '<bpmn:sequenceFlow id="F5" sourceRef="B" targetRef="M" />')
                .replace('<bpmn:endEvent id="E" name="Selesai"><bpmn:incoming>F4</bpmn:incoming><bpmn:incoming>F5</bpmn:incoming></bpmn:endEvent>',
                         '<bpmn:exclusiveGateway id="M" name="Merge"><bpmn:incoming>F4</bpmn:incoming><bpmn:incoming>F5</bpmn:incoming><bpmn:outgoing>F6</bpmn:outgoing></bpmn:exclusiveGateway>\n'
                         '    <bpmn:endEvent id="E" name="Selesai"><bpmn:incoming>F6</bpmn:incoming></bpmn:endEvent>\n'
                         '    <bpmn:sequenceFlow id="F6" sourceRef="M" targetRef="E" />'))

OUTLINE_CONVERGE = (OUTLINE_SPLIT_NO_LABEL
                    .replace('| A | E | |', '| A | M | |')
                    .replace('| B | E | |', '| B | M | |')
                    .replace('| E | L1 | end | Selesai |',
                             '| M | L1 | gateway | Merge |\n| E | L1 | end | Selesai |')
                    .replace('| A | E | |\n', '| A | M | |\n')  # jaga bila format beda
                    )


def strip_edge(xml, edge_id):
    """Hapus satu <bpmndi:BPMNEdge> berdasar id DI-nya."""
    return re.sub(r'\s*<bpmndi:BPMNEdge id="%s_di".*?</bpmndi:BPMNEdge>' % edge_id, '', xml, flags=re.S)


def add_foreign_flow(xml):
    """Tambah sequenceFlow asing (tidak ada di outline) + tautkan di source/target ada."""
    return xml.replace(
        '<bpmn:sequenceFlow id="Flow_10" sourceRef="S_SimpanBanding" targetRef="End_Banding" />',
        '<bpmn:sequenceFlow id="Flow_10" sourceRef="S_SimpanBanding" targetRef="End_Banding" />\n'
        '    <bpmn:sequenceFlow id="Flow_99" sourceRef="T_BukaHasil" targetRef="End_Selesai" />')


class TestValidateStructure(unittest.TestCase):
    def setUp(self):
        self.o = load('linear.outline.md')
        self.b = load('linear.bpmn')

    def test_valid_pair_passes_rules_1_5(self):
        # scope test ini aturan struktur 1-5 saja — geometri linear (8/10) memang
        # jelek (salinan diagram lama) dan diuji test_validate_geometry.
        bad = [c for c in run_checks(self.o, self.b) if not c['ok'] and c['rule'] <= 5]
        self.assertEqual(bad, [])

    def test_missing_edge_di_fails_rule1(self):
        b = strip_edge(self.b, 'Flow_1')
        r = ok_by_rule(self.o, b, 1)
        self.assertIsNotNone(r)
        self.assertFalse(r['ok'])

    def test_missing_shape_di_fails_rule1(self):
        b = re.sub(r'\s*<bpmndi:BPMNShape id="T_BukaHasil_di".*?</bpmndi:BPMNShape>', '', self.b, flags=re.S)
        r = ok_by_rule(self.o, b, 1)
        self.assertFalse(r['ok'])
        self.assertIn('T_BukaHasil', r['msg'])

    def test_unlabelled_split_gateway_fails_rule2(self):
        r = ok_by_rule(OUTLINE_SPLIT_NO_LABEL, XML_SPLIT_NO_LABEL, 2)
        self.assertIsNotNone(r)
        self.assertFalse(r['ok'])

    def test_converging_gateway_without_label_is_ok(self):
        # split G berlabel (Ya/Tidak) + converging M tanpa label → rule 2 TIDAK fail
        r = ok_by_rule(OUTLINE_CONVERGE, XML_CONVERGE, 2)
        self.assertIsNotNone(r)
        self.assertTrue(r['ok'], r['msg'])

    def test_node_not_reachable_fails_rule3(self):
        island = ('<bpmn:endEvent id="End_Island" name="Terisolasi"><bpmn:incoming>Flow_99x</bpmn:incoming></bpmn:endEvent>\n'
                  '    <bpmn:serviceTask id="S_Island" name="Island"><bpmn:outgoing>Flow_99x</bpmn:outgoing></bpmn:serviceTask>')
        b = self.b.replace('  </bpmn:process>', island + '\n  </bpmn:process>')
        r = ok_by_rule(self.o, b, 3)
        self.assertFalse(r['ok'])

    def test_no_start_fails_rule3(self):
        b = re.sub(r'\s*<bpmn:startEvent id="Start_Mulai".*?</bpmn:startEvent>', '', self.b, flags=re.S)
        r = ok_by_rule(self.o, b, 3)
        self.assertFalse(r['ok'])

    def test_flow_not_in_outline_fails_rule5(self):
        r = ok_by_rule(self.o, add_foreign_flow(self.b), 5)
        self.assertFalse(r['ok'])
        self.assertIn('Flow_99', r['msg'])

    def test_lane_mismatch_fails_rule5(self):
        # pindahkan T_LihatHasil dari lane Sistem→ outline bilang L1 Pengguna; ubah BPMN-nya ke Lane_Sistem
        b = self.b.replace('<bpmn:flowNodeRef>T_LihatHasil</bpmn:flowNodeRef>', '')
        b = b.replace('<bpmn:flowNodeRef>End_Banding</bpmn:flowNodeRef>',
                      '<bpmn:flowNodeRef>End_Banding</bpmn:flowNodeRef>\n        <bpmn:flowNodeRef>T_LihatHasil</bpmn:flowNodeRef>')
        r = ok_by_rule(self.o, b, 5)
        self.assertFalse(r['ok'])

    def test_node_renamed_only_in_bpmn_fails_rule5(self):
        # review minor: rename task hanya di BPMN tidak boleh lolos
        b = self.b.replace('name="Buka halaman hasil (admin: pilih pegawai; pegawai: diri sendiri)"',
                           'name="Halaman hasil"')
        r = ok_by_rule(self.o, b, 5)
        self.assertFalse(r['ok'])
        self.assertIn('nama', r['msg'])

    def test_node_typed_only_in_bpmn_fails_rule5(self):
        # ubah tipe userTask→serviceTask hanya di BPMN → rule 5 FAIL (open+close tag)
        b = self.b.replace('<bpmn:userTask id="T_BukaHasil"', '<bpmn:serviceTask id="T_BukaHasil"')
        b = b.replace('</bpmn:userTask>', '</bpmn:serviceTask>', 1)
        r = ok_by_rule(self.o, b, 5)
        self.assertFalse(r['ok'])
        self.assertIn('tipe', r['msg'])

    def test_duplicate_flow_pair_fails_rule5(self):
        # dua sequenceFlow source-target sama → rule 5 FAIL (set tidak boleh melipat)
        b = self.b.replace(
            '<bpmn:sequenceFlow id="Flow_10" sourceRef="S_SimpanBanding" targetRef="End_Banding" />',
            '<bpmn:sequenceFlow id="Flow_10" sourceRef="S_SimpanBanding" targetRef="End_Banding" />\n'
            '    <bpmn:sequenceFlow id="Flow_11dup" sourceRef="S_SimpanBanding" targetRef="End_Banding" />')
        r = ok_by_rule(self.o, b, 5)
        self.assertFalse(r['ok'])
        self.assertIn('duplikat', r['msg'])

    def test_node_without_outgoing_fails_rule4(self):
        # review minor: rule 4 butuh test negatif khusus — putus outgoing T_BukaHasil
        b = self.b.replace('<bpmn:sequenceFlow id="Flow_2" sourceRef="T_BukaHasil" targetRef="S_AmbilHasil" />', '')
        r = ok_by_rule(self.o, b, 4)
        self.assertFalse(r['ok'])
        self.assertIn('T_BukaHasil', r['msg'])

    def test_outline_split_without_label_fails_rule2(self):
        # outline-side: split tanpa label harus tertangkap rule 2 (bukan cuma rule 5)
        o = self.o.replace('| G_Otorisasi | End_Ditolak | Tidak |', '| G_Otorisasi | End_Ditolak | |')
        b = self.b.replace('<bpmn:sequenceFlow id="Flow_4" name="Tidak" sourceRef="G_Otorisasi" targetRef="End_Ditolak" />',
                           '<bpmn:sequenceFlow id="Flow_4" sourceRef="G_Otorisasi" targetRef="End_Ditolak" />')
        r = ok_by_rule(o, b, 2)
        self.assertFalse(r['ok'])
        self.assertIn('outline', r['msg'])


if __name__ == '__main__':
    unittest.main()
