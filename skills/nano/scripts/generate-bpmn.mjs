#!/usr/bin/env node
// generate-bpmn.mjs — outline Markdown → BPMN XML lengkap (semantic + BPMNDI).
// Pemakaian: node generate-bpmn.mjs <outline.md> -o <out.bpmn>
//   exit 0 = sukses; 1 = outline error; 2 = di luar auto-layout (berhenti di outline,
//   keputusan user #2); 3 = outline belum disetujui user (gerbang, TIDAK menulis file).
// Semua koordinat dari layout-bpmn.mjs (deterministik) — bukan tebakan model.
import { readFileSync, writeFileSync } from 'node:fs';
import { parseOutline, OutlineError } from './bpmn-lib.mjs';
import { buildLayout, detectOutOfScope } from './layout-bpmn.mjs';

const esc = (s) => String(s ?? '')
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;').replace(/'/g, '&apos;');

const NODE_TAG = {
  start: 'startEvent', end: 'endEvent', gateway: 'exclusiveGateway',
  task: 'task', usertask: 'userTask', servicetask: 'serviceTask',
  manualtask: 'manualTask', businessruletask: 'businessRuleTask',
  sendtask: 'sendTask', receivetask: 'receiveTask', callactivity: 'callActivity',
};

// Prefiks id yang dipakai generator — step outline dgn id ini akan bentrok (XML id duplikat).
const RESERVED_ID = /^(Lane_|Flow_|Participant_|Process_|Collaboration_|LaneSet_|Definitions_|BPMN)/;

function generateXml(parsed) {
  for (const s of parsed.steps) {
    if (RESERVED_ID.test(s.id)) {
      throw new OutlineError(`ID '${s.id}' memakai prefiks internal generator — ganti id langkah ini di outline`);
    }
  }
  const L = buildLayout(parsed);
  const slug = (parsed.title || 'Proses').replace(/[^A-Za-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40) || 'Proses';
  const defsId = `Definitions_${slug}`;
  const collabId = `Collaboration_${slug}`;
  const procId = `Process_${slug}`;
  const laneSetId = `LaneSet_${slug}`;

  const out = [];
  out.push('<?xml version="1.0" encoding="UTF-8"?>');
  out.push('<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"');
  out.push('                  xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"');
  out.push('                  xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"');
  out.push('                  xmlns:di="http://www.omg.org/spec/DD/20100524/DI"');
  out.push(`                  id="${defsId}"`);
  out.push('                  targetNamespace="http://bpmn.io/schema/bpmn">');
  out.push('');
  out.push(`  <bpmn:collaboration id="${collabId}">`);
  out.push(`    <bpmn:participant id="Participant_${slug}" name="${esc(parsed.title)}" processRef="${procId}" />`);
  out.push('  </bpmn:collaboration>');
  out.push('');
  out.push(`  <bpmn:process id="${procId}" isExecutable="false">`);

  // laneSet + lane (flowNodeRef per lane, urutan layout)
  out.push(`    <bpmn:laneSet id="${laneSetId}">`);
  for (const lane of L.lanes) {
    const nodes = L.shapes.filter((sh) => sh.lane === lane.id);
    out.push(`      <bpmn:lane id="Lane_${esc(lane.id)}" name="${esc(lane.name)}">`);
    for (const n of nodes) out.push(`        <bpmn:flowNodeRef>${esc(n.id)}</bpmn:flowNodeRef>`);
    out.push('      </bpmn:lane>');
  }
  out.push('    </bpmn:laneSet>');
  out.push('');

  // flow nodes (urutan outline) + incoming/outgoing
  for (const sh of L.shapes) {
    const tag = NODE_TAG[(sh.type || '').toLowerCase()];
    if (!tag) throw new OutlineError(`tipe tidak didukung: '${sh.type}' (${sh.id})`);
    const incoming = L.edges.filter((e) => e.target === sh.id).map((e) => e.id);
    const outgoing = L.edges.filter((e) => e.source === sh.id).map((e) => e.id);
    out.push(`    <bpmn:${tag} id="${esc(sh.id)}" name="${esc(sh.name)}">`);
    for (const i of incoming) out.push(`      <bpmn:incoming>${esc(i)}</bpmn:incoming>`);
    for (const o of outgoing) out.push(`      <bpmn:outgoing>${esc(o)}</bpmn:outgoing>`);
    out.push(`    </bpmn:${tag}>`);
    out.push('');
  }

  // sequence flows
  for (const e of L.edges) {
    const nameAttr = e.label ? ` name="${esc(e.label)}"` : '';
    out.push(`    <bpmn:sequenceFlow id="${esc(e.id)}"${nameAttr} sourceRef="${esc(e.source)}" targetRef="${esc(e.target)}" />`);
  }
  out.push('  </bpmn:process>');
  out.push('');
  out.push(`  <bpmndi:BPMNDiagram id="BPMNDiagram_${slug}">`);
  out.push(`    <bpmndi:BPMNPlane id="BPMNPlane_${slug}" bpmnElement="${collabId}">`);

  // DI: pool (participant) mencakup semua lane — penting saat diagram lanjut diedit di Camunda
  {
    const px = Math.min(...L.lanes.map((l) => l.x));
    const py = Math.min(...L.lanes.map((l) => l.y));
    const pw = Math.max(...L.lanes.map((l) => l.x + l.w)) - px;
    const ph = Math.max(...L.lanes.map((l) => l.y + l.h)) - py;
    out.push(`      <bpmndi:BPMNShape id="Participant_${slug}_di" bpmnElement="Participant_${slug}">`);
    out.push(`        <dc:Bounds x="${px}" y="${py}" width="${pw}" height="${ph}" />`);
    out.push('      </bpmndi:BPMNShape>');
  }

  // DI: lane shapes + node shapes
  for (const lane of L.lanes) {
    out.push(`      <bpmndi:BPMNShape id="Lane_${esc(lane.id)}_di" bpmnElement="Lane_${esc(lane.id)}">`);
    out.push(`        <dc:Bounds x="${lane.x}" y="${lane.y}" width="${lane.w}" height="${lane.h}" />`);
    out.push('      </bpmndi:BPMNShape>');
  }
  for (const sh of L.shapes) {
    out.push(`      <bpmndi:BPMNShape id="${esc(sh.id)}_di" bpmnElement="${esc(sh.id)}">`);
    out.push(`        <dc:Bounds x="${sh.x}" y="${sh.y}" width="${sh.w}" height="${sh.h}" />`);
    out.push('      </bpmndi:BPMNShape>');
  }

  // DI edges — BPMNLabel sebagai ANAK BPMNEdge (schema-valid, dihormati bpmn-js;
  // review Important #2). Dua flow yang segmen pertamanya sama (cabang split) →
  // bounds label digeser vertikal agar tidak bertumpuk.
  const labelSeen = new Map();
  for (const e of L.edges) {
    const wps = e.waypoints.map(([x, y]) => `<di:waypoint x="${x}" y="${y}" />`).join('');
    let inner = wps;
    if (e.label) {
      const [p1, p2] = e.waypoints;
      const cx = Math.round((p1[0] + p2[0]) / 2);
      const cyBase = Math.round((p1[1] + p2[1]) / 2);
      const key = `${cx},${cyBase}`;
      const nth = labelSeen.get(key) || 0;
      labelSeen.set(key, nth + 1);
      const cy = cyBase + nth * 18;
      inner += `<bpmndi:BPMNLabel><dc:Bounds x="${cx - 55}" y="${cy - 7}" width="110" height="14" /></bpmndi:BPMNLabel>`;
    }
    out.push(`      <bpmndi:BPMNEdge id="${esc(e.id)}_di" bpmnElement="${esc(e.id)}">${inner}</bpmndi:BPMNEdge>`);
  }
  out.push('    </bpmndi:BPMNPlane>');
  out.push('  </bpmndi:BPMNDiagram>');
  out.push('</bpmn:definitions>');
  return out.join('\n');
}

// Gerbang persetujuan (spec anti-halu 2026-12-28 §5.2) — dijalankan PALING AWAL,
// sebelum parse & sebelum cek out-of-scope: outline tanpa persetujuan selalu exit 3.
// Batas jujur: gerbang memaksa KEBERADAAN baris persetujuan, bukan kejujuran isinya —
// baris ini hanya boleh ditulis SETELAH user menjawab setuju di percakapan (SKILL.md).
const RE_APPROVAL = /^>\s*Disetujui user:\s*(\d{4})-(\d{2})-(\d{2})\s*,\s*oleh:\s*(\S.*)$/im;

function checkApproval(raw) {
  const m = raw.match(RE_APPROVAL);
  if (!m) {
    return 'outline belum disetujui — tampilkan outline + ringkasan Alur ke user, minta konfirmasi, '
      + 'baru isi baris "> Disetujui user: YYYY-MM-DD, oleh: <nama>"';
  }
  const yy = +m[1], mm = +m[2], dd = +m[3];
  const dt = new Date(yy, mm - 1, dd);
  const now = new Date();
  const hariIni = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  if (dt.getFullYear() !== yy || dt.getMonth() !== mm - 1 || dt.getDate() !== dd || dt > hariIni) {
    return 'tanggal persetujuan tidak valid atau di masa depan — isi tanggal hari ini (YYYY-MM-DD)';
  }
  if (/nano/i.test(m[4])) {
    return 'persetujuan harus atas nama manusia, bukan nano — minta konfirmasi user lalu isi namanya';
  }
  return null;
}

function main(argv) {
  const args = argv.slice(2);
  const iO = args.indexOf('-o');
  const input = args.find((a, i) => i !== iO && args[i - 1] !== '-o' && !a.startsWith('-') && (iO === -1 || i !== iO + 1));
  const output = iO !== -1 ? args[iO + 1] : null;
  if (!input || !output) {
    console.error('Pemakaian: generate-bpmn.mjs <outline.md> -o <out.bpmn>');
    return 1;
  }
  let parsed;
  let raw;
  try {
    raw = readFileSync(input, 'utf8');
  } catch (e) {
    console.error(`Gagal membaca berkas: ${e.message}`);
    return 1;
  }
  const gateErr = checkApproval(raw);                 // gerbang PALING AWAL (exit 3)
  if (gateErr) {
    console.error(gateErr);
    return 3;
  }
  try {
    parsed = parseOutline(raw);
  } catch (e) {
    if (e instanceof OutlineError) {
      console.error(`Outline tidak valid: ${e.message}`);
      return 1;
    }
    throw e;
  }

  // Keputusan user #2: pola di luar auto-layout → BERHENTI DI OUTLINE, tanpa file.
  const oos = detectOutOfScope(parsed);
  if (oos.length) {
    console.error('Berhenti di outline — pola di luar auto-layout (keputusan user #2):');
    for (const p of oos) console.error(`  - ${p}`);
    console.error('Serahkan outline yang disetujui ini sebagai acuan edit manual di Camunda.');
    return 2;
  }

  let xml;
  try {
    xml = generateXml(parsed);
  } catch (e) {
    if (e instanceof OutlineError) {
      console.error(`Gagal generate: ${e.message}`);     // satu baris — tanpa stack trace
      return 1;
    }
    throw e;
  }
  writeFileSync(output, xml + '\n', 'utf8');
  console.log(`OK → ${output}`);
  return 0;
}

process.exit(main(process.argv));
