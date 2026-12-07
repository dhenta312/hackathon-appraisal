// pipeline.test.mjs — guard integrasi generate (Node) → validate (Python):
// output generator WAJIB lolos validator utk SEMUA fixture outline (kontrak plan).
// Juga guard regresi sinkronisasi LAYOUT (Node) ↔ TEXT_PARAMS (Python).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const FIXTURES = ['geometry-ok', 'branch-cross-lane', 'nested-gateway', 'branch-uneven', 'spin-back'];

test('generate→validate PASS untuk semua fixture (termasuk cabang beda panjang & spin-back)', () => {
  for (const name of FIXTURES) {
    const outline = `skills/nano/test/fixtures/${name}.outline.md`;
    const dir = mkdtempSync(join(tmpdir(), `bpmn-pipe-${name}-`));
    const out = join(dir, `${name}.bpmn`);
    execFileSync('node', ['skills/nano/scripts/generate-bpmn.mjs', outline, '-o', out], { stdio: 'pipe' });
    assert.ok(existsSync(out), `${name}: file harus ditulis`);

    const v = spawnSync('python3', ['skills/nano/scripts/validate-bpmn.py', outline, out], { encoding: 'utf8' });
    assert.equal(v.status, 0, `${name}: validator harus PASS (exit 0)\n${v.stdout}\n${v.stderr}`);
    assert.ok(!v.stdout.includes('FAIL'), `${name}: tidak boleh ada rule FAIL\n${v.stdout}`);
  }
});
