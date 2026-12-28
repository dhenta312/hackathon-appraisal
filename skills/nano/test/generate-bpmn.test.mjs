// generate-bpmn.test.mjs — CLI generator outline → BPMN XML (T7).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, existsSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const GEN = ['skills/nano/scripts/generate-bpmn.mjs'];

const APPROVE = '> Disetujui user: 2026-12-07, oleh: fixture uji otomatis';
const addApproval = (md) => md.replace('\n## Lanes', `\n${APPROVE}\n## Lanes`);

const BASE = `# BPMN Outline — Uji: gerbang
## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Orang |
## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| S | L1 | start | Mulai |
| T | L1 | task | Proses |
| E | L1 | end | Selesai |
## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| S | T | |
| T | E | |
`;

function runGen(outlinePath, outPath) {
  try {
    execFileSync('node', [...GEN, outlinePath, '-o', outPath], { stdio: 'pipe' });
    return { code: 0, stderr: '' };
  } catch (e) {
    return { code: e.status, stderr: e.stderr.toString() };
  }
}

test('outline tanpa persetujuan → exit 3, tanpa file', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-gate-'));
  const src = join(dir, 'gate.outline.md');
  const out = join(dir, 'x.bpmn');
  writeFileSync(src, BASE);                       // TANPA baris persetujuan
  const r = runGen(src, out);
  assert.equal(r.code, 3, 'exit code harus 3 (belum disetujui)');
  assert.ok(r.stderr.includes('Disetujui'), `pesan menyebut persetujuan: ${r.stderr}`);
  assert.ok(!existsSync(out), 'file TIDAK boleh ditulis');
});

test('oleh: nano ditolak (self-approval)', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-gate-'));
  const src = join(dir, 'gate.outline.md');
  writeFileSync(src, BASE.replace('\n## Lanes', '\n> Disetujui user: 2026-12-07, oleh: nano (cek sendiri)\n## Lanes'));
  const r = runGen(src, join(dir, 'x.bpmn'));
  assert.equal(r.code, 3);
  assert.ok(r.stderr.includes('nama manusia'), `pesan self-approval: ${r.stderr}`);
});

test('tanggal masa depan ditolak', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-gate-'));
  const src = join(dir, 'gate.outline.md');
  writeFileSync(src, BASE.replace('\n## Lanes', '\n> Disetujui user: 2099-01-01, oleh: Budi\n## Lanes'));
  const r = runGen(src, join(dir, 'x.bpmn'));
  assert.equal(r.code, 3);
  assert.ok(r.stderr.includes('tanggal'), `pesan tanggal: ${r.stderr}`);
});

test('tanggal rusak ditolak', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-gate-'));
  const src = join(dir, 'gate.outline.md');
  writeFileSync(src, BASE.replace('\n## Lanes', '\n> Disetujui user: 2026-13-99, oleh: Budi\n## Lanes'));
  const r = runGen(src, join(dir, 'x.bpmn'));
  assert.equal(r.code, 3);
});

test('oleh manusia dengan keterangan kurung lolos', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-gate-'));
  const src = join(dir, 'gate.outline.md');
  const out = join(dir, 'ok.bpmn');
  writeFileSync(src, BASE.replace('\n## Lanes', '\n> Disetujui user: 2026-12-07, oleh: Budi (pemilik proses)\n## Lanes'));
  const r = runGen(src, out);
  assert.equal(r.code, 0, `harus lolos: ${r.stderr}`);
  assert.ok(existsSync(out), 'file ditulis');
});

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
  writeFileSync(bad, addApproval(OUTLINE_PARALLEL));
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

test('participant (pool) punya BPMNShape mencakup semua lane', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-'));
  const out = join(dir, 'o.bpmn');
  execFileSync('node', [...GEN, 'skills/nano/test/fixtures/branch-cross-lane.outline.md', '-o', out]);
  const xml = readFileSync(out, 'utf8');
  const m = xml.match(/<bpmndi:BPMNShape id="Participant_[^"]*_di" bpmnElement="Participant_[^"]*">\s*<dc:Bounds x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)"/);
  assert.ok(m, 'BPMNShape participant ada');
  const [, x, y, w, h] = m.map(Number);
  assert.ok(w >= 800 && h >= 400, `bounds pool mencakup lanes (w=${w} h=${h})`);
});

test('tipe tak dikenal & id prefiks internal → pesan satu baris, tanpa stack trace', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-'));
  const bad = join(dir, 'bad.outline.md');
  writeFileSync(bad, addApproval(`# BPMN Outline — Uji: tipe asing
## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Orang |
## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| S | L1 | start | Mulai |
| X | L1 | scriptTask | Kerja skrip |
| E | L1 | end | Selesai |
## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| S | X | |
| X | E | |
`));
  let stderr = '';
  try {
    execFileSync('node', [...GEN, bad, '-o', join(dir, 'x.bpmn')], { stdio: 'pipe' });
    assert.fail('harus exit != 0');
  } catch (e) {
    stderr = e.stderr.toString();
  }
  assert.ok(!stderr.includes('    at '), 'tanpa stack trace');
  assert.ok(stderr.includes('tipe'), `pesan menyebut tipe: ${stderr}`);

  const reserved = join(dir, 'reserved.outline.md');
  writeFileSync(reserved, addApproval(`# BPMN Outline — Uji: id prefiks internal
## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Orang |
## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| S | L1 | start | Mulai |
| Flow_9 | L1 | task | Curang |
| E | L1 | end | Selesai |
## Flows
| Dari | Ke | Label (untuk gateway) |
|------|----|------------------------|
| S | Flow_9 | |
| Flow_9 | E | |
`));
  try {
    execFileSync('node', [...GEN, reserved, '-o', join(dir, 'y.bpmn')], { stdio: 'pipe' });
    assert.fail('harus exit != 0');
  } catch (e) {
    stderr = e.stderr.toString();
  }
  assert.ok(!stderr.includes('    at '), 'tanpa stack trace');
  assert.ok(stderr.includes('prefiks'), `pesan menyebut prefiks: ${stderr}`);
});

test('escaped names survive roundtrip', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-'));
  const out = join(dir, 'e.bpmn');
  const src = join(dir, 'esc.outline.md');
  writeFileSync(src, addApproval(`# BPMN Outline — Uji: escape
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
`));
  execFileSync('node', [...GEN, src, '-o', out]);
  const xml = readFileSync(out, 'utf8');
  assert.ok(xml.includes('QA &amp; Dev'), 'ampersand ter-escape');
  assert.ok(xml.includes('Mulai &lt;cepat&gt;'), 'kurung sudut ter-escape');
  assert.ok(xml.includes('Cek &quot;kualitas&quot; &amp; kecepatan'), 'quote ter-escape');
  rmSync(src, { force: true });
});

test('pipe literal di sel outline (escape \\|) lolos parser & generator', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-'));
  const out = join(dir, 'p.bpmn');
  const src = join(dir, 'pipe.outline.md');
  writeFileSync(src, addApproval([
    '# BPMN Outline — Uji: pipe escape',
    '## Lanes',
    '| Lane | Aktor |',
    '|------|-------|',
    '| L1 | Orang |',
    '## Steps',
    '| ID | Lane | Tipe | Nama |',
    '|----|------|------|------|',
    '| S | L1 | start | Mulai |',
    '| T | L1 | task | Pilih A \\| B |',
    '| E | L1 | end | Selesai |',
    '## Flows',
    '| Dari | Ke | Label (untuk gateway) |',
    '|------|----|------------------------|',
    '| S | T | |',
    '| T | E | |',
  ].join('\n')));
  execFileSync('node', [...GEN, src, '-o', out]);
  const xml = readFileSync(out, 'utf8');
  assert.ok(xml.includes('Pilih A | B'), 'pipe literal utuh di XML');
  rmSync(src, { force: true });
});
