# bpmn_lib.py — pustaka inti BPMN nano: parser outline Markdown & XML BPMN,
# dipakai validator (validate-bpmn.py). Stdlib saja.
# Format outline: skills/nano/references/bpmn-outline-format.md (saat dibuat).

import re


class OutlineError(Exception):
    """Outline tidak valid — pesan menyertakan nomor baris & id bermasalah."""


def _cells(line):
    """Baris '| a | b |' → ['a', 'b'] (strip tiap sel)."""
    return [c.strip() for c in line.strip().strip('|').split('|')]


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
        if len(cells) < len(self.cols):
            raise OutlineError(
                f"baris {lineno}: jumlah kolom ({len(cells)}) kurang dari header "
                f"({len(self.cols)} kolom)")
        return {k: (cells[i] if cells[i] != '' else None) for k, i in self.cols.items()}


def parse_outline(text):
    """Parse outline Markdown → {'title', 'lanes', 'steps', 'flows'}.

    Kolom diidentifikasi by nama header. Sel kosong → None.
    Melempar OutlineError (dengan nomor baris) bila struktur tak valid.
    """
    title = ''
    lanes, steps, flows = [], [], []
    lane_ids, step_ids = set(), set()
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
            steps.append({'id': step_id, 'lane': row.get('lane'), 'type': row.get('tipe') or row.get('type'),
                          'name': row.get('nama') or row.get('name')})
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

    return {'title': title, 'lanes': lanes, 'steps': steps, 'flows': flows}
