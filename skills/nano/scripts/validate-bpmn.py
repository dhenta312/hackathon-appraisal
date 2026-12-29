#!/usr/bin/env python3
# validate-bpmn.py — validator BPMN nano (aturan 1-10, Spec §5.3).
# Pemakaian: python3 validate-bpmn.py <outline.md> <diagram.bpmn>
# Keluaran: laporan per-aturan; exit 0 bila semua PASS, 1 bila ada FAIL.
# Kebijakan nano: WAJIB PASS sebelum diagram diserahkan/dipublish.

import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bpmn_lib import OutlineError, parse_outline, parse_bpmn  # noqa: E402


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
    problems = []
    for g in gateways:
        outs = out_by.get(g, [])
        ins = in_by.get(g, [])
        if len(outs) >= 2:                       # split — cek BPMN & outline sekaligus
            unlabeled = [f['id'] for f in outs if not _norm(f['name'])]
            o_unlabeled = [f2['to'] for f2 in outline['flows'] if f2['from'] == g and not _norm(f2['label'])]
            if unlabeled or o_unlabeled:
                problems.append('%s (split) cabang tanpa label: bpmn=%s outline→%s' %
                                (g, unlabeled or '-', o_unlabeled or '-'))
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
            bn = bpmn['flow_nodes'].get(s['id'])
            if bn is not None:
                if (bn.get('name') or '') != (s.get('name') or ''):
                    problems.append('%s: nama outline %r ≠ bpmn %r' % (s['id'], s.get('name'), bn.get('name')))
                if (bn.get('type') or '').lower() != (s.get('type') or '').lower():
                    problems.append('%s: tipe outline %r ≠ bpmn %r' % (s['id'], s.get('type'), bn.get('type')))
    # dua sequenceFlow source→target sama = duplikat (set tidak boleh melipatnya)
    pairs = [(f['source'], f['target']) for f in bpmn['flows']]
    if len(set(pairs)) != len(pairs):
        dup = sorted({p for p in pairs if pairs.count(p) > 1})
        problems.append('flow duplikat (source→target sama): %s' %
                        ['%s→%s' % p for p in dup])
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


# Parameter estimasi teks/ukuran — HARUS SINKRON dengan layout-bpmn.mjs (LAYOUT)
# dan tabel "Parameter layout" di references/bpmn-outline-format.md.
TEXT_PARAMS = {
    'CHAR_W': 7.0, 'LINE_H': 15, 'PAD_X': 14, 'PAD_Y': 8,
    'TASK_MIN_W': 100, 'TASK_MIN_H': 80, 'TASK_MAX_W': 240,
    'GATEWAY': 50, 'EVENT': 36, 'GAP_X': 80, 'GAP_Y': 60,
    'LANE_HEADER_W': 140, 'OVERLAP_MARGIN': 10,
}

# Tipe yang labelnya dirender DI DALAM kotak (bpmn-js) → rule 10 berlaku.
TASK_TYPES = {'task', 'userTask', 'serviceTask', 'manualTask', 'businessRuleTask',
              'sendTask', 'receiveTask', 'callActivity'}


def _rect_intersects(a, b, margin=0.0):
    """True bila rect a & b beririsan (strict, dengan margin pengikisan)."""
    ax1, ay1, ax2, ay2 = a['x'], a['y'], a['x'] + a['w'], a['y'] + a['h']
    bx1, by1, bx2, by2 = b['x'], b['y'], b['x'] + b['w'], b['y'] + b['h']
    return ax2 > bx1 + margin and bx2 > ax1 + margin and ay2 > by1 + margin and by2 > ay1 + margin


def _seg_crosses_rect(p1, p2, r):
    """Segmen ortogonal (p1→p2) memotong interior rect r?"""
    (x1, y1), (x2, y2) = p1, p2
    rx1, ry1, rx2, ry2 = r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h']
    if x1 == x2:                                   # vertikal
        return (rx1 < x1 < rx2) and (min(y1, y2) < ry2 and max(y1, y2) > ry1)
    if y1 == y2:                                   # horizontal
        return (ry1 < y1 < ry2) and (min(x1, x2) < rx2 and max(x1, x2) > rx1)
    return False                                   # diagonal ditangani rule 7


def check_geometry(outline, bpmn):
    """Aturan 6-10 (geometri DI). Lane tanpa DI di-skip di rule 9 (Ruling T4)."""
    checks = []
    p = TEXT_PARAMS
    eps = 1e-6
    shapes = bpmn['shape_of']
    node_ids = set(bpmn['flow_nodes'])
    participant_ids = bpmn.get('participant_ids', set())
    node_shapes = {i: shapes[i] for i in node_ids if i in shapes}
    # lane shapes (DI non-node, bukan participant — pool memang MEMUAT lane, bukan "overlap")
    lane_shapes = {i: shapes[i] for i in shapes if i not in node_ids and i not in participant_ids}
    flow_src_tgt = {f['id']: (f['source'], f['target']) for f in bpmn['flows']}

    # 6 — tidak ada dua shape node beririsan; sesama lane juga tidak boleh.
    M = p['OVERLAP_MARGIN']
    overlaps = []
    items = sorted(node_shapes.items())
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if _rect_intersects(a[1], b[1], M):
                overlaps.append('%s ↔ %s' % (a[0], b[0]))
    litems = sorted(lane_shapes.items())
    for i in range(len(litems)):
        for j in range(i + 1, len(litems)):
            if _rect_intersects(litems[i][1], litems[j][1], M):
                overlaps.append('lane %s ↔ %s' % (litems[i][0], litems[j][0]))
    if overlaps:
        checks.append({'rule': 6, 'ok': False, 'msg': 'shape beririsan (margin %g): %s' % (M, '; '.join(overlaps))})
    else:
        checks.append({'rule': 6, 'ok': True, 'msg': 'tidak ada shape beririsan'})

    # 7 — semua edge ortogonal (tiap pasangan waypoint berbagi x atau y).
    diag = []
    for e in bpmn['edges']:
        wps = e['waypoints']
        for i in range(1, len(wps)):
            (x1, y1), (x2, y2) = wps[i - 1], wps[i]
            if abs(x1 - x2) > eps and abs(y1 - y2) > eps:
                diag.append('%s (seg %d)' % (e['flow'], i))
                break
    if diag:
        checks.append({'rule': 7, 'ok': False, 'msg': 'edge diagonal — hanya H/V diizinkan: %s' % ', '.join(diag)})
    else:
        checks.append({'rule': 7, 'ok': True, 'msg': 'semua edge ortogonal'})

    # 8 — segmen edge tidak menembus node-shape pihak ketiga (bukan source/target-nya).
    crossings = []
    for e in bpmn['edges']:
        st = flow_src_tgt.get(e['flow'], ())
        wps = e['waypoints']
        for i in range(1, len(wps)):
            for nid, r in node_shapes.items():
                if nid in st:
                    continue
                if _seg_crosses_rect(wps[i - 1], wps[i], r):
                    crossings.append('%s menembus %s' % (e['flow'], nid))
    if crossings:
        checks.append({'rule': 8, 'ok': False, 'msg': 'edge melintasi shape: %s' % '; '.join(sorted(set(crossings)))})
    else:
        checks.append({'rule': 8, 'ok': True, 'msg': 'tidak ada edge menembus shape'})

    # 9 — node berada dalam bounds lane-nya (lane tanpa DI di-skip).
    outside = []
    for nid, lane_id in bpmn['lane_of'].items():
        lane_r = lane_shapes.get(lane_id)
        node_r = node_shapes.get(nid)
        if lane_r is None or node_r is None:
            continue
        inside = (node_r['x'] >= lane_r['x'] - eps and node_r['y'] >= lane_r['y'] - eps and
                  node_r['x'] + node_r['w'] <= lane_r['x'] + lane_r['w'] + eps and
                  node_r['y'] + node_r['h'] <= lane_r['y'] + lane_r['h'] + eps)
        if not inside:
            outside.append(nid)
    if outside:
        checks.append({'rule': 9, 'ok': False, 'msg': 'node di luar lane-nya: %s' % ', '.join(sorted(outside))})
    else:
        checks.append({'rule': 9, 'ok': True, 'msg': 'semua node di dalam lane-nya'})

    # 10 — label task muat di kotak (estimasi; gateway/event dirender di luar kotak).
    cols_of = lambda w: max(1, int((w - p['PAD_X']) // p['CHAR_W']))
    overflow = []
    for nid, node in bpmn['flow_nodes'].items():
        if node['type'] not in TASK_TYPES or not (node.get('name') or ''):
            continue
        r = node_shapes.get(nid)
        if r is None:
            continue
        name = node['name']
        cols = cols_of(r['w'])
        lines = max(1, -(-len(name) // cols))          # ceil
        if lines * p['LINE_H'] + p['PAD_Y'] > r['h']:
            overflow.append('%s (%d char, %d×%g)' % (nid, len(name), r['w'], r['h']))
    if overflow:
        checks.append({'rule': 10, 'ok': False, 'msg': 'label tidak muat: %s' % '; '.join(overflow)})
    else:
        checks.append({'rule': 10, 'ok': True, 'msg': 'semua label task muat di kotak'})

    return checks


def check_overlap(bpmn):
    """Aturan 11-12 (spec anti-halu 2026-12-28 — vonis user 'tidak lolos' pilot v2):
    11 — tidak ada dua segmen edge colinear yang tumpang tindih;
    12 — label flow tidak menimpa shape node maupun segmen garis flow LAIN."""
    checks = []
    eps = 0.5
    seg_list = []
    for e in bpmn['edges']:
        wps = e['waypoints']
        for i in range(1, len(wps)):
            seg_list.append((e['flow'], (wps[i - 1], wps[i])))

    # 11 — colinear overlap: dua segmen sejajar pada x/y sama dengan interval beririsan.
    def _colinear_overlap(s1, s2):
        (x1, y1), (x2, y2) = s1
        (x3, y3), (x4, y4) = s2
        if x1 == x2 and x3 == x4 and x1 == x3:
            lo = max(min(y1, y2), min(y3, y4))
            hi = min(max(y1, y2), max(y3, y4))
            return ('V@x=%g y[%g..%g]' % (x1, lo, hi)) if hi - lo > eps else None
        if y1 == y2 and y3 == y4 and y1 == y3:
            lo = max(min(x1, x2), min(x3, x4))
            hi = min(max(x1, x2), max(x3, x4))
            return ('H@y=%g x[%g..%g]' % (y1, lo, hi)) if hi - lo > eps else None
        return None

    ov = []
    for i in range(len(seg_list)):
        for j in range(i + 1, len(seg_list)):
            o = _colinear_overlap(seg_list[i][1], seg_list[j][1])
            if o:
                ov.append('%s × %s %s' % (seg_list[i][0], seg_list[j][0], o))
    if ov:
        checks.append({'rule': 11, 'ok': False, 'msg': 'garis tumpang tindih: ' + '; '.join(ov)})
    else:
        checks.append({'rule': 11, 'ok': True, 'msg': 'tidak ada segmen garis yang tumpang tindih'})

    # 12 — label flow vs shape node & vs segmen garis flow lain (label atas garis sendiri sah).
    node_ids = set(bpmn['flow_nodes'])
    node_shapes = {i: bpmn['shape_of'][i] for i in node_ids if i in bpmn['shape_of']}
    problems = []
    for fid, r in (bpmn.get('labels') or {}).items():
        rect = (r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])
        for nid, sh in node_shapes.items():
            srect = (sh['x'], sh['y'], sh['x'] + sh['w'], sh['y'] + sh['h'])
            if not (rect[2] <= srect[0] or rect[0] >= srect[2] or rect[3] <= srect[1] or rect[1] >= srect[3]):
                problems.append('label %s menimpa shape %s' % (fid, nid))
        for (eflow, (p, q)) in seg_list:
            if eflow == fid:
                continue
            (x1, y1), (x2, y2) = p, q
            if x1 == x2:
                hit = rect[0] < x1 < rect[2] and max(min(y1, y2), rect[1]) < min(max(y1, y2), rect[3])
            elif y1 == y2:
                hit = rect[1] < y1 < rect[3] and max(min(x1, x2), rect[0]) < min(max(x1, x2), rect[2])
            else:
                hit = False
            if hit:
                problems.append('label %s tertimpa garis %s' % (fid, eflow))
    if problems:
        checks.append({'rule': 12, 'ok': False, 'msg': 'label menabrak: ' + '; '.join(sorted(set(problems)))})
    else:
        checks.append({'rule': 12, 'ok': True, 'msg': 'semua label bebas dari shape & garis flow lain'})

    return checks


def run_checks(outline_text, bpmn_text):
    """Parse kedua berkas lalu jalankan semua aturan → list {'rule','ok','msg'}."""
    outline = parse_outline(outline_text)
    bpmn = parse_bpmn(bpmn_text)
    return check_structure(outline, bpmn) + check_geometry(outline, bpmn) + check_overlap(bpmn)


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
    try:
        checks = run_checks(outline_text, bpmn_text)
    except OutlineError as e:          # pesan satu baris — bukan traceback (review #7)
        print('Outline tidak valid: %s' % e, file=sys.stderr)
        return 1
    except ET.ParseError as e:
        print('XML BPMN tidak valid: %s' % e, file=sys.stderr)
        return 1
    all_ok = True
    for c in sorted(checks, key=lambda c: c['rule']):
        mark = 'PASS' if c['ok'] else 'FAIL'
        all_ok &= c['ok']
        print('Rule %2d: %s — %s' % (c['rule'], mark, c['msg']))
    return 0 if all_ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
