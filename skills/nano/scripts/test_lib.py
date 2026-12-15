# test-lib.py — pustaka inti pengujian skenario nano: parser outline Markdown
# skenario uji + validator aturannya. Stdlib saja.
# Format outline: skills/nano/references/test-scenario-outline-format.md
# Konvensi parsing mengikuti bpmn_lib.py (split '|', strip, '\|' = pipe literal).

import re


class OutlineError(Exception):
    """Outline tidak valid — pesan menyertakan nomor baris & id bermasalah."""


TIPE = ('UI', 'API', 'DATA')
PRIORITAS = ('kritis', 'normal')
SUMBER = ('doc', 'eksplorasi')


def _cells(line):
    """Baris '| a | b |' → ['a', 'b'] (strip tiap sel; '\\|' = pipe literal)."""
    protected = line.strip().replace('\\|', '\x00')      # lindungi pipe escaped dari split/strip
    return [c.strip().replace('\x00', '|') for c in protected.strip('|').split('|')]


def _is_separator(cells):
    return bool(cells) and all(re.fullmatch(r':?-+:?', c) for c in cells if c != '') and any('-' in c for c in cells)


def _section_of(line):
    """'## Langkah — S01: Login' → ('langkah', 'S01'); '## Skenario' → ('skenario', None)."""
    name = line[3:].strip()
    low = name.lower().replace('—', '-')                # pencocokan prefix tak peduli case
    if low == 'skenario':
        return 'skenario', None
    if low == 'docgaps':
        return 'docgaps', None
    for prefix in ('langkah -', 'datachecks -'):
        if low.startswith(prefix):
            rest = name[len(prefix):].strip()           # ID dari teks asli (case dipertahankan)
            sid = rest.split(':', 1)[0].strip()
            if not sid:
                raise OutlineError(f"header '## {name}' tanpa ID skenario")
            return prefix.split(' ')[0], sid
    return None, None


class _TableReader:
    """Baca satu tabel Markdown; kolom dipetakan by nama header (lowercase)."""

    def __init__(self, lineno, header_cells):
        self.lineno = lineno
        self.cols = {}
        for i, name in enumerate(header_cells):
            if name:
                self.cols[name.lower()] = i

    def row(self, lineno, cells):
        if len(cells) < len(self.cols):
            raise OutlineError(
                f"baris {lineno}: jumlah kolom ({len(cells)}) kurang dari header "
                f"({len(self.cols)} kolom)")
        return {k: (cells[i] if cells[i] != '' else None) for k, i in self.cols.items()}


def parse_outline(path):
    """Parse file outline Markdown → dict (lihat format doc §1 untuk bentuknya).

    Kolom diidentifikasi by nama header. Sel kosong → None.
    Melempar OutlineError (dengan nomor baris) bila struktur tak valid.
    """
    with open(path, encoding='utf-8') as f:
        text = f.read()

    title, approved, env = '', None, None
    scenarios, docgaps = [], []
    by_id = {}
    section, sid = None, None
    table = None

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith('>'):                        # catatan metadata
            note = line[1:].strip()
            low = note.lower()
            if low.startswith('disetujui user:'):
                approved = note.split(':', 1)[1].strip()
            elif low.startswith('profil environment:'):
                env = note.split(':', 1)[1].strip()
            continue
        if line.startswith('# ') and not title:         # H1 judul (sekali)
            title = line[2:].strip()
            continue
        if line.startswith('## '):
            section, sid = _section_of(line)
            table = None
            continue
        if not line.startswith('|'):
            continue
        cells = _cells(line)
        if _is_separator(cells):
            continue
        if table is None:
            table = _TableReader(lineno, cells)         # baris pertama tabel = header
            continue
        row = table.row(lineno, cells)

        if section == 'skenario':
            sc_id = row.get('id')
            if not sc_id:
                raise OutlineError(f"baris {lineno}: kolom ID kosong")
            if sc_id in by_id:
                raise OutlineError(f"baris {lineno}: ID skenario duplikat '{sc_id}'")
            sc = {'id': sc_id,
                  'nama': row.get('nama'),
                  'tipe': row.get('tipe'),
                  'prioritas': row.get('prioritas'),
                  'sumber': row.get('sumber'),
                  'langkah': [], 'datachecks': []}
            scenarios.append(sc)
            by_id[sc_id] = sc
        elif section == 'langkah':
            sc = by_id.get(sid)
            if sc is None:
                raise OutlineError(
                    f"baris {lineno}: tabel 'Langkah — {sid}' tidak punya baris di tabel Skenario")
            sc['langkah'].append({'no': row.get('no'), 'langkah': row.get('langkah'),
                                  'expected': row.get('expected')})
        elif section == 'datachecks':
            sc = by_id.get(sid)
            if sc is None:
                raise OutlineError(
                    f"baris {lineno}: tabel 'DataChecks — {sid}' tidak punya baris di tabel Skenario")
            sc['datachecks'].append({'verifikasi': row.get('verifikasi'),
                                     'via': row.get('via'), 'expected': row.get('expected')})
        elif section == 'docgaps':
            docgaps.append({'dokumen': row.get('dokumen bilang'),
                            'kenyataan': row.get('kenyataan saat eksplorasi'),
                            'dampak': row.get('dampak')})

    return {'title': title, 'approved': approved, 'env': env,
            'scenarios': scenarios, 'docgaps': docgaps}


def validate_outline(parsed):
    """Validasi aturan format (dokumen format §1) → daftar pesan; kosong = valid."""
    msgs = []
    if not (parsed.get('approved') or '').strip():
        msgs.append("outline belum disetujui user — isi baris '> Disetujui user: TANGGAL, oleh: NAMA' "
                    "sebelum eksekusi")
    for sc in parsed['scenarios']:
        sid = sc['id']
        if sc['tipe'] not in TIPE:
            msgs.append(f"{sid}: Tipe '{sc['tipe']}' tidak dikenal — gunakan {'|'.join(TIPE)}")
        if sc['prioritas'] not in PRIORITAS:
            msgs.append(f"{sid}: Prioritas '{sc['prioritas']}' tidak dikenal — gunakan {'|'.join(PRIORITAS)}")
        if sc['sumber'] not in SUMBER:
            msgs.append(f"{sid}: Sumber '{sc['sumber']}' tidak dikenal — gunakan {'|'.join(SUMBER)}")
        if not sc['langkah']:
            msgs.append(f"{sid}: tidak ada tabel 'Langkah — {sid}' (atau kosong) — "
                        f"tiap skenario wajib punya langkah & expected")
        for st in sc['langkah']:
            if st['expected'] is None:
                msgs.append(f"{sid}: kolom Expected kosong (langkah {st['no']})")
        for dc in sc['datachecks']:
            if dc['expected'] is None:
                msgs.append(f"{sid}: kolom Expected DataChecks kosong ('{dc['verifikasi']}')")
    return msgs


if __name__ == '__main__':
    # Mode CLI: python3 test_lib.py <outline.md> → 'OK: N skenario, M docgap' / error exit 1
    import sys

    if len(sys.argv) != 2:
        print('Pemakaian: python3 test_lib.py <outline.md>', file=sys.stderr)
        sys.exit(1)
    try:
        parsed = parse_outline(sys.argv[1])
    except OutlineError as e:
        print(f"outline tidak valid: {e}", file=sys.stderr)
        sys.exit(1)
    except OSError as e:
        print(f"outline tidak bisa dibaca: {e.strerror or e}", file=sys.stderr)
        sys.exit(1)
    msgs = validate_outline(parsed)
    if msgs:
        print('outline ditolak:')
        for m in msgs:
            print(f'- {m}')
        sys.exit(1)
    print(f"OK: {len(parsed['scenarios'])} skenario, {len(parsed['docgaps'])} docgap — siap dieksekusi "
          f"(setelah persetujuan user)")
