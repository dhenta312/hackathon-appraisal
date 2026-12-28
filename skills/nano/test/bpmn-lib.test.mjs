// bpmn-lib.test.mjs — parser outline Node (mirror parse_outline Python, T1).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseOutline, OutlineError, LAYOUT } from '../scripts/bpmn-lib.mjs';

const SRC = `# BPMN Outline — X: Y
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
`;

test('parseOutline parses 3 tables by header', () => {
  const o = parseOutline(SRC);
  assert.equal(o.title, 'BPMN Outline — X: Y');
  assert.deepEqual(o.lanes[0], { id: 'L1', name: 'Penilai' });
  assert.deepEqual(o.steps[1], { id: 'T_Login', lane: 'L1', type: 'userTask', name: 'Login aplikasi', sumber: null });
  assert.deepEqual(o.flows[0], { from: 'Start_1', to: 'T_Login', label: null });
});

const SRC_SUMBER = SRC
  .replace('| ID | Lane | Tipe | Nama |', '| ID | Lane | Tipe | Nama | Sumber |')
  .replace('|----|------|------|------|', '|----|------|------|------|--------|')
  .replace('| T_Login | L1 | userTask | Login aplikasi |', '| T_Login | L1 | userTask | Login aplikasi | PRD §6-2 |');

test('sumber column parsed & hasSumber flag', () => {
  const o = parseOutline(SRC_SUMBER);
  assert.equal(o.hasSumber, true);
  assert.equal(o.steps[0].sumber, null);
  assert.equal(o.steps[1].sumber, 'PRD §6-2');
});

test('legacy outline without sumber still parses', () => {
  const o = parseOutline(SRC);
  assert.equal(o.hasSumber, false);
  assert.equal(o.steps[1].sumber, null);
});

test('trailing short row tolerated (missing tail cell → null)', () => {
  const short = SRC_SUMBER.replace('| T_Login | L1 | userTask | Login aplikasi | PRD §6-2 |',
    '| T_Login | L1 | userTask | Login aplikasi |');
  const o = parseOutline(short);
  assert.equal(o.steps[1].sumber, null);
});

test('unknown lane ref raises OutlineError mentioning id', () => {
  const bad = SRC.replace('| T_Login | L1 |', '| T_Login | L9 |');
  assert.throws(() => parseOutline(bad), (e) => e instanceof OutlineError && e.message.includes('L9'));
});

test('LAYOUT constants present & sane (sinkron TEXT_PARAMS python)', () => {
  assert.equal(LAYOUT.CHAR_W, 7.0);
  assert.equal(LAYOUT.LINE_H, 15);
  assert.equal(LAYOUT.PAD_X, 14);
  assert.equal(LAYOUT.PAD_Y, 8);
  assert.equal(LAYOUT.TASK_MIN_W, 100);
  assert.equal(LAYOUT.TASK_MIN_H, 80);
  assert.equal(LAYOUT.TASK_MAX_W, 240);
  assert.equal(LAYOUT.GATEWAY, 50);
  assert.equal(LAYOUT.EVENT, 36);
  assert.equal(LAYOUT.GAP_X, 80);
  assert.equal(LAYOUT.GAP_Y, 60);
  assert.equal(LAYOUT.LANE_HEADER_W, 140);
  assert.equal(LAYOUT.OVERLAP_MARGIN, 10);
});
