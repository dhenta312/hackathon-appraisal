# test_outline_parser.py — parser outline (tahap 1 alur BPMN nano). Lihat
# references/bpmn-outline-format.md untuk spesifikasi format.
import os, sys, textwrap, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from bpmn_lib import parse_outline, OutlineError

SRC = textwrap.dedent('''\
    # BPMN Outline — X: Y
    ## Lanes
    | Lane | Aktor |
    |------|-------|
    | L1 | Penilai |
    ## Steps
    | ID | Lane | Tipe | Nama |
    |----|------|------|------|
    | Start_1 | L1 | start | Mulai |
    | T_Login | L1 | userTask | Login aplikasi |
    ## Flows
    | Dari | Ke | Label |
    |------|----|-------|
    | Start_1 | T_Login | |
''')

SRC_SUMBER = textwrap.dedent('''\
    # BPMN Outline — X: Y
    > Alur: Operator memverifikasi usulan lalu menyimpan verdict.
    > Disetujui user: 2026-12-07, oleh: fixture parser
    ## Lanes
    | Lane | Aktor |
    |------|-------|
    | L1 | Penilai |
    ## Steps
    | ID | Lane | Tipe | Nama | Sumber |
    |----|------|------|------|--------|
    | Start_1 | L1 | start | Mulai | |
    | T_Login | L1 | userTask | Login aplikasi | PRD §6-2 |
    ## Flows
    | Dari | Ke | Label |
    |------|----|-------|
    | Start_1 | T_Login | |
''')


class TestOutlineParser(unittest.TestCase):
    def test_parse_ok(self):
        o = parse_outline(SRC)
        self.assertEqual(o['lanes'][0], {'id': 'L1', 'name': 'Penilai'})
        self.assertEqual(o['steps'][1], {'id': 'T_Login', 'lane': 'L1', 'type': 'userTask',
                                         'name': 'Login aplikasi', 'sumber': None})
        self.assertEqual(o['flows'][0], {'from': 'Start_1', 'to': 'T_Login', 'label': None})

    def test_sumber_column_parsed(self):
        o = parse_outline(SRC_SUMBER)
        self.assertIs(o['has_sumber'], True)
        self.assertIsNone(o['steps'][0]['sumber'])           # start tanpa sumber
        self.assertEqual(o['steps'][1]['sumber'], 'PRD §6-2')

    def test_legacy_outline_without_sumber_still_parses(self):
        o = parse_outline(SRC)                                # SRC lama 4-kolom
        self.assertIs(o['has_sumber'], False)
        self.assertIsNone(o['steps'][1]['sumber'])            # key tetap ada

    def test_trailing_short_row_tolerated(self):
        short = SRC_SUMBER.replace('| T_Login | L1 | userTask | Login aplikasi | PRD §6-2 |',
                                   '| T_Login | L1 | userTask | Login aplikasi |')
        o = parse_outline(short)                              # tidak raise
        self.assertIsNone(o['steps'][1]['sumber'])

    def test_empty_label_is_none(self):
        o = parse_outline(SRC)                      # sel Label kosong
        self.assertIsNone(o['flows'][0]['label'])   # → None, bukan ''

    def test_unknown_lane_reference_raises(self):
        bad = SRC.replace('| T_Login | L1 |', '| T_Login | L9 |')  # L9 tak ada
        with self.assertRaises(OutlineError) as cm:
            parse_outline(bad)
        self.assertIn('L9', str(cm.exception))


if __name__ == '__main__':
    unittest.main()
