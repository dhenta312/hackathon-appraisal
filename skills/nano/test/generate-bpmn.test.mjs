// generate-bpmn.test.mjs — CLI generator outline → BPMN XML (T7).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, existsSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const GEN = ['skills/nano/scripts/generate-bpmn.mjs'];

const OUTLINE_PARALLEL = `# BPMN Outline — Uji: parallel gateway
## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Orang |
## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| S | L1 | start | Mulai |
| P_1 | L1 | parallelGateway | Paralel |
| E | L1 | end | Selesai |
## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| S | P_1 | |
| P_1 | E | |
`;

test('cli generates valid structure', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-'));
  const out = join(dir, 'o.bpmn');
  execFileSync('node', [...GEN, 'skills/nano/test/fixtures/branch-cross-lane.outline.md', '-o', out]);
  const xml = readFileSync(out, 'utf8');
  assert.ok(xml.includes('<bpmn:definitions'), 'definitions ada');
  assert.ok(xml.includes('collaboration'), 'collaboration ada');
  assert.ok(xml.includes('laneSet'), 'laneSet ada');
  assert.ok(xml.includes('exclusiveGateway'), 'gateway ada');
  assert.ok(xml.includes('BPMNEdge'), 'DI edge ada');
  assert.ok(xml.includes('userTask'), 'userTask ada');
  assert.ok(xml.includes('name="Kirim"'), 'label gateway "Kirim" ada');
  assert.ok(xml.includes('BPMNLabel'), 'BPMNLabel utk edge berlabel ada');
  // semantic node dari outline semua muncul sbg elemen (dengan name persis)
  assert.ok(xml.includes('id="G_Aksi"') && xml.includes('Draf atau kirim?'), 'node gateway outline ada');
});

test('out-of-scope stops without output (exit 2)', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-'));
  const out = join(dir, 'x.bpmn');
  const bad = join(dir, 'parallel-scope.outline.md');
  writeFileSync(bad, OUTLINE_PARALLEL);
  let exitCode = 0;
  try {
    execFileSync('node', [...GEN, bad, '-o', out], { stdio: 'pipe' });
  } catch (e) {
    exitCode = e.status;
  }
  assert.equal(exitCode, 2, 'exit code harus 2 (berhenti di outline)');
  assert.ok(!existsSync(out), 'file TIDAK boleh ditulis');
});

test('BPMNLabel ada DI DALAM BPMNEdge (anak edge, bukan sibling) & bounds tidak duplikat', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-'));
  const out = join(dir, 'o.bpmn');
  execFileSync('node', [...GEN, 'skills/nano/test/fixtures/branch-cross-lane.outline.md', '-o', out]);
  const xml = readFileSync(out, 'utf8');
  // label harus anak BPMNEdge: setiap BPMNLabel ada sebelum </bpmndi:BPMNEdge>
  const edgeBlocks = xml.match(/<bpmndi:BPMNEdge[^>]*>[\s\S]*?<\/bpmndi:BPMNEdge>/g) || [];
  const labelsInEdges = edgeBlocks.filter((b) => b.includes('BPMNLabel')).length;
  const labelsTotal = (xml.match(/<bpmndi:BPMNLabel/g) || []).length;
  assert.ok(labelsTotal > 0, 'ada label');
  assert.equal(labelsInEdges, labelsTotal, 'semua BPMNLabel harus di dalam BPMNEdge (schema-valid)');
  // dua cabang split yang segmen pertamanya sama → bounds label tidak identik (tidak bertumpuk)
  const bounds = [...xml.matchAll(/<bpmndi:BPMNLabel[^>]*>\s*<dc:Bounds x="([-\d.]+)" y="([-\d.]+)"/g)]
    .map((m) => `${m[1]},${m[2]}`);
  assert.equal(new Set(bounds).size, bounds.length, `bounds label duplikat: ${bounds.join(' | ')}`);
});

test('escaped names survive roundtrip', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-'));
  const out = join(dir, 'e.bpmn');
  const src = join(dir, 'esc.outline.md');
  writeFileSync(src, `# BPMN Outline — Uji: escape
## Lanes
| Lane | Aktor |
|------|-------|
| L1 | QA & Dev |
## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| S | L1 | start | Mulai <cepat> |
| T | L1 | task | Cek "kualitas" & kecepatan |
| E | L1 | end | Selesai |
## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| S | T | |
| T | E | |
`);
  execFileSync('node', [...GEN, src, '-o', out]);
  const xml = readFileSync(out, 'utf8');
  assert.ok(xml.includes('QA &amp; Dev'), 'ampersand ter-escape');
  assert.ok(xml.includes('Mulai &lt;cepat&gt;'), 'kurung sudut ter-escape');
  assert.ok(xml.includes('Cek &quot;kualitas&quot; &amp; kecepatan'), 'quote ter-escape');
  rmSync(src, { force: true });
});
