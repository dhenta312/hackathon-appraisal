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
