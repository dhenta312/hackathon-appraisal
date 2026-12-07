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
});
