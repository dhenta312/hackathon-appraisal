#!/usr/bin/env python3
# validate-bpmn.py — validator BPMN nano (aturan 1-10, Spec §5.3).
# Pemakaian: python3 validate-bpmn.py <outline.md> <diagram.bpmn>
# Keluaran: laporan per-aturan; exit 0 bila semua PASS, 1 bila ada FAIL.
# Kebijakan nano: WAJIB PASS sebelum diagram diserahkan/dipublish.

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bpmn_lib import parse_outline, parse_bpmn  # noqa: E402


def _norm(label):
    """Normalisasi label: '' / None → None (perbandingan konsisten)."""
    return None if label in (None, '') else label


def check_structure(outline, bpmn):
    """Aturan 1-5 (semantic). outline/bpmn = hasil parse_outline/parse_bpmn."""
    checks = []

    # 1 — kelengkapan DI: tiap flowNode punya shape, tiap flow punya edge.
    missing_shapes = [i for i in bpmn['flow_nodes'] if i not in bpmn['shape_of']]
    edge_flows = {e['flow'] for e in bpmn['edges']}
    missing_edges = [f['id'] for f in bpmn['flows'] if f['id'] not in edge_flows]
    if missing_shapes or missing_edges:
        checks.append({'rule': 1, 'ok': False,
                       'msg': ('DI kurang — shape hilang: %s' % ', '.join(missing_shapes) if missing_shapes else '') +
                              ('; edge hilang: %s' % ', '.join(missing_edges) if missing_edges else '')})
    else:
        checks.append({'rule': 1, 'ok': True, 'msg': 'semua flowNode punya shape & flow punya edge'})

    # 2 — gateway: split (≥2 outgoing) wajib semua berlabel (di BPMN & outline);
    #     converging (≥2 incoming, 1 outgoing) boleh tanpa label.
    out_by = {}
    in_by = {}
    flow_by_id = {f['id']: f for f in bpmn['flows']}
    for f in bpmn['flows']:
        out_by.setdefault(f['source'], []).append(f)
        in_by.setdefault(f['target'], []).append(f)
    gateways = [i for i, n in bpmn['flow_nodes'].items() if n['type'] == 'gateway']
    step_by_id = {s['id']: s for s in outline['steps']}
    problems = []
    for g in gateways:
        outs = out_by.get(g, [])
        ins = in_by.get(g, [])
        if len(outs) >= 2:                       # split
            unlabeled = [f['id'] for f in outs if not _norm(f['name'])]
            o_unlabeled = [f2['to'] for f2 in outline['flows'] if f2['from'] == g and not _norm(f2['label'])]
            if unlabeled or o_unlabeled:
                problems.append('%s (split) cabang tanpa label: bpmn=%s outline→%s' %
                                (g, unlabeled or '-', o_unlabeled or '-'))
    o_gateways = [s['id'] for s in outline['steps'] if s['type'] == 'gateway']
    for g in o_gateways:                          # outline-side: split tanpa label juga ditolak
        outs = [f2 for f2 in outline['flows'] if f2['from'] == g]
        if len(outs) >= 2:
            o_unlabeled = [f2['to'] for f2 in outs if not _norm(f2['label'])]
            if o_unlabeled and g not in step_by_id:
                problems.append('%s (split, hanya di outline) cabang tanpa label: %s' % (g, o_unlabeled))
    if problems:
        checks.append({'rule': 2, 'ok': False, 'msg': 'gateway split wajib berlabel — ' + '; '.join(problems)})
    else:
        checks.append({'rule': 2, 'ok': True, 'msg': 'gateway split semua berlabel; converging bebas label'})

    # 3 — reachability: ≥1 start, ≥1 end, semua node reachable dari start.
    starts = [i for i, n in bpmn['flow_nodes'].items() if n['type'] == 'start']
    ends = [i for i, n in bpmn['flow_nodes'].items() if n['type'] == 'end']
    reachable = set()
    frontier = list(starts)
    while frontier:
        cur = frontier.pop()
        if cur in reachable:
            continue
        reachable.add(cur)
        frontier.extend(f['target'] for f in out_by.get(cur, []))
    unreach = sorted(set(bpmn['flow_nodes']) - reachable)
    if not starts or not ends or unreach:
        msg = []
        if not starts:
            msg.append('tidak ada start event')
        if not ends:
            msg.append('tidak ada end event')
        if unreach:
            msg.append('tidak reachable dari start: %s' % ', '.join(unreach))
        checks.append({'rule': 3, 'ok': False, 'msg': '; '.join(msg)})
    else:
        checks.append({'rule': 3, 'ok': True, 'msg': '≥1 start & ≥1 end; semua node reachable'})

    # 4 — tiap node punya incoming (kec. start) & outgoing (kec. end).
    orphans = []
    for i, n in bpmn['flow_nodes'].items():
        if n['type'] != 'start' and not in_by.get(i):
            orphans.append('%s (tanpa incoming)' % i)
        if n['type'] != 'end' and not out_by.get(i):
            orphans.append('%s (tanpa outgoing)' % i)
    if orphans:
        checks.append({'rule': 4, 'ok': False, 'msg': 'node menggantung — ' + '; '.join(orphans)})
    else:
        checks.append({'rule': 4, 'ok': True, 'msg': 'tidak ada node menggantung'})

    # 5 — cross-check outline ↔ bpmn: node, lane (per nama), pasangan flow.
    problems = []
    o_nodes = {s['id'] for s in outline['steps']}
    b_nodes = set(bpmn['flow_nodes'])
    if o_nodes != b_nodes:
        problems.append('set node beda — hanya outline: %s; hanya bpmn: %s' %
                        (sorted(o_nodes - b_nodes) or '-', sorted(b_nodes - o_nodes) or '-'))
    # lane: bandingkan via NAMA lane (id outline & bpmn bebas beda konvensi)
    lane_name_by_id = {ln['id']: (ln['name'] or '').strip() for ln in outline['lanes']}
    b_lane_names = {(lid, (info.get('name') or '').strip()) for lid, info in bpmn['lanes'].items()}
    o_lane_names = {(name) for name in lane_name_by_id.values()}
    for lid, name in b_lane_names:
        if name not in o_lane_names:
            problems.append('lane bpmn "%s" tidak ada di outline' % name)
    if o_nodes == b_nodes:
        for s in outline['steps']:
            b_lane_id = bpmn['lane_of'].get(s['id'])
            b_name = next((n for (lid, n) in b_lane_names if lid == b_lane_id), None)
            o_name = lane_name_by_id.get(s['lane'])
            if b_name != o_name:
                problems.append('%s: lane outline "%s" ≠ bpmn "%s"' % (s['id'], o_name, b_name))
    o_flows = {(f['from'], f['to'], _norm(f['label'])) for f in outline['flows']}
    b_flow_list = [(f['id'], (f['source'], f['target'], _norm(f['name']))) for f in bpmn['flows']]
    b_tuples = {t for _, t in b_flow_list}
    if o_flows != b_tuples:
        only_o = sorted(o_flows - b_tuples)
        only_b = ['%s (%s→%s, label=%s)' % (fid, t[0], t[1], t[2]) for fid, t in b_flow_list if t not in o_flows]
        problems.append('set flow beda — hanya outline: %s; hanya bpmn: %s' %
                        (only_o or '-', only_b or '-'))
    if problems:
        checks.append({'rule': 5, 'ok': False, 'msg': ' | '.join(problems)})
    else:
        checks.append({'rule': 5, 'ok': True, 'msg': 'node, lane, & flow identik dengan outline'})

    return checks


def check_geometry(outline, bpmn):
    """Aturan 6-10 (geometri DI) — diisi Task 4."""
    return []


def run_checks(outline_text, bpmn_text):
    """Parse kedua berkas lalu jalankan semua aturan → list {'rule','ok','msg'}."""
    outline = parse_outline(outline_text)
    bpmn = parse_bpmn(bpmn_text)
    return check_structure(outline, bpmn) + check_geometry(outline, bpmn)


def main(argv):
    if len(argv) != 3:
        print('Pemakaian: validate-bpmn.py <outline.md> <diagram.bpmn>', file=sys.stderr)
        return 1
    try:
        with open(argv[1], encoding='utf-8') as f:
            outline_text = f.read()
        with open(argv[2], encoding='utf-8') as f:
            bpmn_text = f.read()
    except OSError as e:
        print('Gagal membaca berkas: %s' % e, file=sys.stderr)
        return 1
    checks = run_checks(outline_text, bpmn_text)
    all_ok = True
    for c in sorted(checks, key=lambda c: c['rule']):
        mark = 'PASS' if c['ok'] else 'FAIL'
        all_ok &= c['ok']
        print('Rule %2d: %s — %s' % (c['rule'], mark, c['msg']))
    return 0 if all_ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
