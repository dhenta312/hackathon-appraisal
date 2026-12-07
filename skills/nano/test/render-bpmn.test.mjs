// render-bpmn.test.mjs — renderer BPMN → PNG via bpmn-js viewer (T8).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

test('render-bpmn produces PNG for valid bpmn', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-render-'));
  const bpmnPath = 'skills/nano/test/fixtures/linear.bpmn';   // fixture T2 (DI valid)
  execFileSync('node', ['skills/nano/scripts/render-bpmn.mjs', '--files', bpmnPath, '--out', dir], { stdio: 'pipe' });
  const png = join(dir, 'linear.png');                        // <stem>.png
  assert.ok(existsSync(png), 'PNG terlahir');
  assert.ok(readFileSync(png).length > 1000, 'PNG tidak kosong (>1 KB)');
});

test('render-bpmn renders multiple files with paired names', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-render-'));
  execFileSync('node', ['skills/nano/scripts/render-bpmn.mjs',
    '--files', 'skills/nano/test/fixtures/geometry-ok.bpmn', 'skills/nano/test/fixtures/linear.bpmn',
    '--out', dir], { stdio: 'pipe' });
  assert.ok(existsSync(join(dir, 'geometry-ok.png')));
  assert.ok(existsSync(join(dir, 'linear.png')));
});

test('viewer-input.js ditulis ke --out, BUKAN ke folder skill (tidak mengotori repo)', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-render-'));
  execFileSync('node', ['skills/nano/scripts/render-bpmn.mjs',
    '--files', 'skills/nano/test/fixtures/geometry-ok.bpmn', '--out', dir], { stdio: 'pipe' });
  assert.ok(existsSync(join(dir, 'viewer-input.js')), 'viewer-input.js ada di --out');
  const inSkill = 'skills/nano/scripts/bpmn-viewer/viewer-input.js';
  assert.ok(!existsSync(inSkill), 'viewer-input.js TIDAK boleh ditulis ke folder skill');
});
