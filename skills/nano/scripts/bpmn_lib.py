# bpmn_lib.py — pustaka inti BPMN nano: parser outline Markdown & XML BPMN,
# dipakai validator (validate-bpmn.py). Stdlib saja.
# Format outline: skills/nano/references/bpmn-outline-format.md (saat dibuat).

import re
import xml.etree.ElementTree as ET

# Daftar istilah teknis yang dilarang di label langkah/flow BPMN (spec anti-halu
# 2026-12-28 §5.3-L5) — SATU sumber kebenaran; lint-outline-bpmn.py memakai ini.
# API/SQL/CRUD case-sensitive: "api" = kata benda Indonesia ("api"), jangan false-positive.
TECH_TERMS = [
    ('updateOrCreate', re.compile(r'updateOrCreate', re.IGNORECASE)),
    ('camelCase', re.compile(r'\b[a-z]+[A-Z][A-Za-z]*\b')),
    ('snake_case', re.compile(r'\b[a-z0-9]+(?:_[a-z0-9]+)+\b')),
    ('polimorfik', re.compile(r'polimorf', re.IGNORECASE)),
    ('read-only', re.compile(r'read[\s-]?only', re.IGNORECASE)),
    ('guard', re.compile(r'\bguard\b', re.IGNORECASE)),
    ('idempoten', re.compile(r'idempoten', re.IGNORECASE)),
    ('nullable', re.compile(r'nullable', re.IGNORECASE)),
    ('foreign key', re.compile(r'foreign\s+key', re.IGNORECASE)),
    ('endpoint', re.compile(r'\bendpoint\b', re.IGNORECASE)),
    ('API', re.compile(r'\bAPI\b')),
    ('SQL', re.compile(r'\bSQL\b')),
    ('CRUD', re.compile(r'\bCRUD\b')),
    ('database', re.compile(r'\bdatabase\b|\bDB\b', re.IGNORECASE)),
    ('path', re.compile(r'(?:^|\s)/[A-Za-z0-9_\-./]+')),
]

# Tipe elemen flow-node di BPMN semantic (local tag).
FLOW_NODE_TAGS = {
    'startEvent': 'start', 'endEvent': 'end',
    'task': 'task', 'userTask': 'userTask', 'serviceTask': 'serviceTask',
    'manualTask': 'manualTask', 'businessRuleTask': 'businessRuleTask',
    'sendTask': 'sendTask', 'receiveTask': 'receiveTask',
    'callActivity': 'callActivity', 'exclusiveGateway': 'gateway',
}


class OutlineError(Exception):
    """Outline tidak valid — pesan menyertakan nomor baris & id bermasalah."""


def _cells(line):
    """Baris '| a | b |' → ['a', 'b'] (strip tiap sel; '\\|' = pipe literal)."""
    protected = line.strip().replace('\\|', '\x00')      # lindungi pipe escaped dari split/strip
    return [c.strip().replace('\x00', '|') for c in protected.strip('|').split('|')]


def _is_separator(cells):
    return bool(cells) and all(re.fullmatch(r':?-+:?', c) for c in cells if c != '') and any('-' in c for c in cells)


class _TableReader:
    """Baca satu tabel Markdown per section; kolom dipetakan by nama header."""

    def __init__(self, lineno, header_cells):
        self.lineno = lineno
        self.cols = {}
        for i, name in enumerate(header_cells):
            key = name.lower()
            if key.startswith('label'):        # 'Label' / 'Label (untuk gateway)'
                key = 'label'
            self.cols[key] = i

    def row(self, lineno, cells):
        # Sel kurang dari header (hanya mungkin di ekor) → kolom hilang = None
        # (kontrak format v2 — kolom opsional `Sumber` berada di ujung tabel).
        row = {}
        for k, i in self.cols.items():
            v = cells[i] if i < len(cells) else ''
            row[k] = None if v == '' else v
        return row


def parse_outline(text):
    """Parse outline Markdown → {'title', 'lanes', 'steps', 'flows'}.

    Kolom diidentifikasi by nama header. Sel kosong → None.
    Melempar OutlineError (dengan nomor baris) bila struktur tak valid.
    """
    title = ''
    lanes, steps, flows = [], [], []
    lane_ids, step_ids = set(), set()
    has_sumber = False
    section = None
    table = None

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith('>'):           # baris kosong / catatan persetujuan
            continue
        if line.startswith('# ') and not title:        # H1 judul (sekali)
            title = line[2:].strip()
            continue
        if line.startswith('## '):
            name = line[3:].strip().lower()
            if name in ('lanes', 'steps', 'flows'):
                section = name
                table = None
            else:
                section = None
            continue
        if not line.startswith('|'):
            continue
        cells = _cells(line)
        if _is_separator(cells):
            continue
        if table is None:
            table = _TableReader(lineno, cells)        # baris pertama tabel = header
            continue
        row = table.row(lineno, cells)
        if section == 'lanes':
            lane_id = row.get('lane')
            if not lane_id:
                raise OutlineError(f"baris {lineno}: kolom Lane kosong")
            lanes.append({'id': lane_id, 'name': row.get('actor') or row.get('aktor') or row.get('name')})
            lane_ids.add(lane_id)
        elif section == 'steps':
            step_id = row.get('id')
            if not step_id:
                raise OutlineError(f"baris {lineno}: kolom ID kosong")
            if 'sumber' in table.cols:
                has_sumber = True
            steps.append({'id': step_id, 'lane': row.get('lane'), 'type': row.get('tipe') or row.get('type'),
                          'name': row.get('nama') or row.get('name'), 'sumber': row.get('sumber')})
            step_ids.add(step_id)
        elif section == 'flows':
            flows.append({'from': row.get('dari') or row.get('from'), 'to': row.get('ke') or row.get('to'),
                          'label': row.get('label')})

    # Validasi silang: lane & node yang dirujuk harus terdaftar.
    for i, s in enumerate(steps, start=1):
        if s['lane'] not in lane_ids:
            raise OutlineError(f"baris (Steps #{i}): lane '{s['lane']}' tidak ada di tabel Lanes")
    for i, f in enumerate(flows, start=1):
        for side in ('from', 'to'):
            if f[side] not in step_ids:
                raise OutlineError(f"baris (Flows #{i}): node '{f[side]}' tidak ada di tabel Steps")

    return {'title': title, 'lanes': lanes, 'steps': steps, 'flows': flows, 'has_sumber': has_sumber}


def _local(tag):
    """'{ns}startEvent' → 'startEvent'."""
    return tag.rsplit('}', 1)[-1]


def parse_bpmn(xml_text):
    """Parse XML BPMN → dict semantic + DI (lihat brief Task 2 utk bentuknya).

    Node tanpa DI tetap terdaftar di flow_nodes; shape/edges kosong bila DI absen.
    """
    root = ET.fromstring(xml_text)

    process_id = ''
    flow_nodes = {}
    flows = []
    lane_of = {}
    lanes = {}
    shape_of = {}
    edges = []
    labels = {}
    participant_ids = set()

    for elem in root.iter():
        tag = _local(elem.tag)
        if tag == 'process':
            process_id = elem.get('id', '')
        elif tag == 'participant':
            if elem.get('id'):
                participant_ids.add(elem.get('id'))
        elif tag in FLOW_NODE_TAGS:
            flow_nodes[elem.get('id')] = {'type': FLOW_NODE_TAGS[tag], 'name': elem.get('name', '')}
        elif tag == 'sequenceFlow':
            flows.append({'id': elem.get('id'), 'source': elem.get('sourceRef'),
                          'target': elem.get('targetRef'), 'name': elem.get('name')})
        elif tag == 'lane':
            lanes[elem.get('id')] = {'name': elem.get('name', '')}
            for ref in elem:
                if _local(ref.tag) == 'flowNodeRef' and (ref.text or '').strip():
                    lane_of[ref.text.strip()] = elem.get('id')
        elif tag == 'BPMNShape':
            be = elem.get('bpmnElement')
            b = next((c for c in elem if _local(c.tag) == 'Bounds'), None)
            if be and b is not None:
                shape_of[be] = {'x': float(b.get('x')), 'y': float(b.get('y')),
                                'w': float(b.get('width')), 'h': float(b.get('height'))}
        elif tag == 'BPMNEdge':
            be = elem.get('bpmnElement')
            wps = [(float(w.get('x')), float(w.get('y')))
                   for w in elem if _local(w.tag) == 'waypoint']
            if be:
                edges.append({'flow': be, 'waypoints': wps})
            for c in elem:
                if _local(c.tag) == 'BPMNLabel' and be:
                    b = next((x for x in c if _local(x.tag) == 'Bounds'), None)
                    if b is not None:
                        labels[be] = {'x': float(b.get('x')), 'y': float(b.get('y')),
                                      'w': float(b.get('width')), 'h': float(b.get('height'))}

    return {'process_id': process_id, 'flow_nodes': flow_nodes, 'lane_of': lane_of,
            'lanes': lanes, 'flows': flows, 'shape_of': shape_of, 'edges': edges,
            'labels': labels, 'participant_ids': participant_ids}
