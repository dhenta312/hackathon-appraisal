// layout-bpmn.test.mjs — auto-size, penempatan grid, routing orthogonal (T6).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { parseOutline } from '../scripts/bpmn-lib.mjs';
import { autoSizeTask, buildLayout, detectOutOfScope } from '../scripts/layout-bpmn.mjs';

const fixture = (n) => readFileSync(`skills/nano/test/fixtures/${n}.outline.md`, 'utf8');
const branchParsed = () => parseOutline(fixture('branch-cross-lane'));
const nestedParsed = () => parseOutline(fixture('nested-gateway'));

const overlaps = (a, b, m) =>
  a.x + a.w > b.x + m && b.x + b.w > a.x + m &&
  a.y + a.h > b.y + m && b.y + b.h > a.y + m;

const noDiagonal = (L) => {
  for (const e of L.edges) {
    for (let i = 1; i < e.waypoints.length; i++) {
      const [x0, y0] = e.waypoints[i - 1], [x1, y1] = e.waypoints[i];
      assert.ok(x0 === x1 || y0 === y1, `diagonal di ${e.id} seg ${i}`);
    }
  }
};

test('autoSizeTask grows for long name', () => {
  const s = autoSizeTask('Isi skor 0–5 + alasan per pertanyaan', 'userTask');
  assert.ok(s.w > 100, `w=${s.w} harus > TASK_MIN_W (kotak menyesuaikan nama)`);
  assert.ok(s.w <= 240, `w=${s.w} harus ≤ TASK_MAX_W`);
  assert.ok(s.h >= 80 && Number.isInteger(s.h));
});

test('autoSizeTask stays min for short userTask', () => {
  const s = autoSizeTask('Login', 'userTask');
  assert.equal(s.w, 100);                      // TASK_MIN_W
  assert.equal(s.h, 80);                       // TASK_MIN_H
});

test('autoSizeTask capped di TASK_MAX_W utk nama sangat panjang', () => {
  const s = autoSizeTask('x'.repeat(120), 'userTask');
  assert.equal(s.w, 240, `w=${s.w} harus tepat TASK_MAX_W (tidak 250)`);
  assert.ok(s.h >= 80, 'tinggi tetap valid');
});

test('buildLayout: semua edge orthogonal', () => {
  noDiagonal(buildLayout(branchParsed()));
});

test('buildLayout: shape dalam lane-nya & tanpa overlap (margin 10)', () => {
  for (const p of [branchParsed(), nestedParsed()]) {
    const L = buildLayout(p);
    for (const sh of L.shapes) {
      const lane = L.lanes.find(l => sh.y >= l.y && sh.y + sh.h <= l.y + l.h);
      assert.ok(lane, `shape ${sh.id} di luar semua lane`);
    }
    for (let i = 0; i < L.shapes.length; i++)
      for (let j = i + 1; j < L.shapes.length; j++)
        assert.ok(!overlaps(L.shapes[i], L.shapes[j], 10),
          `${L.shapes[i].id} overlap ${L.shapes[j].id}`);
  }
});

test('nested gateway (5.6.1c) ter-layout tanpa diagonal', () => {
  const L = buildLayout(nestedParsed());
  assert.ok(L.edges.length >= 4);
  noDiagonal(L);
  // setiap shape terpetakan ke lane L1
  assert.equal(L.shapes.length, 8);
});

test('branch-cross-lane: cabang lintas-lane tetap orthogonal & berlabel', () => {
  const L = buildLayout(branchParsed());
  assert.equal(L.edges.length, 6);
  const cross = L.edges.find(e => e.label === 'Kirim');
  assert.ok(cross, 'edge "Kirim" ada');
  noDiagonal(L);
});

test('detectOutOfScope flags parallel/subprocess; valid → kosong', () => {
  const bad = branchParsed();
  bad.steps.push({ id: 'P_1', lane: 'L1', type: 'parallelGateway', name: 'Paralel' });
  assert.ok(detectOutOfScope(bad).length > 0);
  assert.deepEqual(detectOutOfScope(branchParsed()), []);
  assert.deepEqual(detectOutOfScope(nestedParsed()), []);
  assert.deepEqual(detectOutOfScope(parseOutline(fixture('spin-back'))), [],
    'spin-back sederhana (1 back-edge) MASUK scope (SKILL.md & keputusan desain)');
});

test('detectOutOfScope blocks siklus kompleks (≥2 back-edge) & lapor hanya node siklus', () => {
  const o = parseOutline(`# BPMN Outline — Uji: multi-loop
## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Tim |
## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| S | L1 | start | Mulai |
| G1 | L1 | gateway | G1 |
| A | L1 | task | A |
| G2 | L1 | gateway | G2 |
| B | L1 | task | B |
| E | L1 | end | Selesai |
## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| S | G1 | |
| G1 | A | Ya |
| A | G1 | |
| G1 | G2 | Ulang |
| G2 | B | Ya |
| B | G2 | |
| G2 | E | Tidak |
`);
  const problems = detectOutOfScope(o);
  assert.ok(problems.length > 0, 'dua back-edge = siklus kompleks → harus diblok');
  assert.ok(problems.join(' ').includes('G1'), 'pesan menyebut node siklus');
  assert.ok(!problems.join(' ').includes('| E'), 'node downstream E bukan anggota siklus');
});

test('branch beda panjang: edge lintas-kolom di-route koridor bawah (orthogonal)', () => {
  const L = buildLayout(parseOutline(fixture('branch-uneven')));
  // B (col 2) → M (col 4) melompati kolom C — harus lewat koridor bawah, bukan mx tengah
  const cross = L.edges.find((e) => e.source === 'B' && e.target === 'M');
  assert.ok(cross, 'edge B→M ada');
  assert.ok(cross.waypoints.length >= 4, 'lintas-kolom minimal 4 waypoint (koridor)');
  const maxY = Math.max(...L.shapes.map((sh) => sh.y + sh.h));
  const corridorY = cross.waypoints.find(([x, y]) => y > maxY);
  assert.ok(corridorY, `segmen koridor harus di bawah semua node (maxY=${maxY})`);
});

// ---------- geometri bersih (spec anti-halu 2026-12-28: vonis user "tidak lolos") ----------

const segsOf = (L) => {
  const out = [];
  for (const e of L.edges)
    for (let i = 1; i < e.waypoints.length; i++)
      out.push({ id: e.id, a: e.waypoints[i - 1], b: e.waypoints[i] });
  return out;
};

const colinearOverlap = (s1, s2) => {
  const [[x1, y1], [x2, y2]] = [s1.a, s1.b];
  const [[x3, y3], [x4, y4]] = [s2.a, s2.b];
  if (x1 === x2 && x3 === x4 && x1 === x3) {
    const lo = Math.max(Math.min(y1, y2), Math.min(y3, y4));
    const hi = Math.min(Math.max(y1, y2), Math.max(y3, y4));
    return hi - lo > 0.5 ? `V@x=${x1} y[${lo}..${hi}]` : null;
  }
  if (y1 === y2 && y3 === y4 && y1 === y3) {
    const lo = Math.max(Math.min(x1, x2), Math.min(x3, x4));
    const hi = Math.min(Math.max(x1, x2), Math.max(x3, x4));
    return hi - lo > 0.5 ? `H@y=${y1} x[${lo}..${hi}]` : null;
  }
  return null;
};

const segHitsRect = (p, q, r) => {
  const [x1, y1] = p, [x2, y2] = q;
  if (x1 === x2)
    return r.x < x1 && x1 < r.x + r.w && Math.max(Math.min(y1, y2), r.y) < Math.min(Math.max(y1, y2), r.y + r.h);
  if (y1 === y2)
    return r.y < y1 && y1 < r.y + r.h && Math.max(Math.min(x1, x2), r.x) < Math.min(Math.max(x1, x2), r.x + r.w);
  return false;
};

const GEOM_FIXTURES = ['branch-cross-lane', 'spin-back', 'nested-gateway', 'jog-channel'];

test('geometri bersih: tidak ada dua segmen edge yang tumpang tindih', () => {
  for (const name of GEOM_FIXTURES) {
    const L = buildLayout(parseOutline(fixture(name)));
    const ss = segsOf(L);
    for (let i = 0; i < ss.length; i++)
      for (let j = i + 1; j < ss.length; j++) {
        const o = colinearOverlap(ss[i], ss[j]);
        assert.ok(!o, `${name}: ${ss[i].id} × ${ss[j].id} tumpang tindih ${o}`);
      }
  }
});

test('geometri bersih: labelRect ada & tidak menimpa shape/edge flow lain', () => {
  for (const name of GEOM_FIXTURES) {
    const L = buildLayout(parseOutline(fixture(name)));
    for (const e of L.edges) {
      if (!e.label) continue;
      assert.ok(e.labelRect, `${name}: labelRect wajib ada untuk edge berlabel ${e.id}`);
      const r = e.labelRect;
      for (const sh of L.shapes) {
        const hit = !(r.x + r.w <= sh.x || sh.x + sh.w <= r.x || r.y + r.h <= sh.y || sh.y + sh.h <= r.y);
        assert.ok(!hit, `${name}: label ${e.id} menimpa shape ${sh.id}`);
      }
      for (const e2 of L.edges) {
        if (e2.id === e.id) continue;
        for (let i = 1; i < e2.waypoints.length; i++)
          assert.ok(!segHitsRect(e2.waypoints[i - 1], e2.waypoints[i], r),
            `${name}: label ${e.id} tertimpa garis ${e2.id}`);
      }
    }
  }
});
