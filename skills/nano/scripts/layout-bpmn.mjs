// layout-bpmn.mjs — layout engine BPMN nano: auto-size, penempatan grid per-lane,
// routing orthogonal (Spec §5.2). Semua koordinat DIHITUNG di sini — model tidak
// pernah menulis angka koordinat lagi.
import { LAYOUT, OutlineError, parseOutline } from './bpmn-lib.mjs';

// Pintu ekspor: konstanta & parser tinggal di bpmn-lib.mjs (sumber tunggal).
export { LAYOUT, parseOutline, OutlineError };

const P = LAYOUT;
const MARGIN = 40;        // margin kanvas & antar-tepi lane
const TOP_PAD = 40;       // padding atas dalam lane
const BOTTOM_PAD = 40;    // padding bawah dalam lane
const MAX_LABEL_LINES = 2; // target baris label task (Ruling T6: kotak menyesuaikan nama)

// ---------- auto-size ----------

const linesFor = (name, w) => {
  const cols = Math.max(1, Math.floor((w - P.PAD_X) / P.CHAR_W));
  return Math.max(1, Math.ceil(name.length / cols));
};

export function autoSizeTask(name, type) {
  // start/end/gateway TIDAK lewat sini — ukurannya tetap EVENT/GATEWAY (lihat nodeSize).
  const text = name || '';
  let w = P.TASK_MIN_W;
  let lines = linesFor(text, w);
  for (w = P.TASK_MIN_W; w <= P.TASK_MAX_W; w += 10) {
    lines = linesFor(text, w);
    if (lines <= MAX_LABEL_LINES) break;
  }
  const h = Math.max(P.TASK_MIN_H, lines * P.LINE_H + 2 * P.PAD_Y);
  return { w: Math.min(w, P.TASK_MAX_W), h };
}

function nodeSize(step) {
  const t = (step.type || '').toLowerCase();
  if (t === 'start' || t === 'end') return { w: P.EVENT, h: P.EVENT };
  if (t === 'gateway') return { w: P.GATEWAY, h: P.GATEWAY };
  return autoSizeTask(step.name, t);
}

// ---------- layering ----------

// Kolom = longest-path layering (Kahn). Node tanpa pred di kolom 0; cabang gateway
// turun ke kolom parent+1 sehingga cabang paralel se-kolom (di-stack vertikal).
function assignColumns(steps, flows) {
  const succs = new Map(steps.map((s) => [s.id, []]));
  const preds = new Map(steps.map((s) => [s.id, []]));
  const indeg = new Map(steps.map((s) => [s.id, 0]));
  for (const f of flows) {
    if (!succs.has(f.from) || !preds.has(f.to)) continue;   // parser sudah menjamin; aman saja
    succs.get(f.from).push(f.to);
    preds.get(f.to).push(f.from);
    indeg.set(f.to, indeg.get(f.to) + 1);
  }
  const col = new Map();
  const queue = steps.filter((s) => indeg.get(s.id) === 0).map((s) => s.id);
  queue.forEach((id) => col.set(id, 0));
  const leftover = [];
  while (queue.length) {
    const n = queue.shift();
    for (const m of succs.get(n)) {
      col.set(m, Math.max(col.get(m) ?? 0, col.get(n) + 1));
      indeg.set(m, indeg.get(m) - 1);
      if (indeg.get(m) === 0) queue.push(m);
    }
  }
  // Siklus (indeg tak pernah 0): putus di urutan outline — kolom = pred-max + 1.
  for (const s of steps) {
    if (!col.has(s.id)) {
      leftover.push(s.id);
      const pc = (preds.get(s.id) || []).map((p) => col.get(p) ?? -1);
      col.set(s.id, Math.max(0, ...pc) + 1);
      queue.push(s.id);
    }
  }
  return { col, leftover };
}

// ---------- penempatan ----------

export function buildLayout(parsed) {
  const { steps, flows, lanes: outlineLanes } = parsed;
  if (!steps.length) throw new OutlineError('outline tanpa langkah (Steps kosong)');

  const { col, leftover } = assignColumns(steps, flows);
  const nCols = Math.max(...steps.map((s) => col.get(s.id))) + 1;

  // Lebar tiap kolom GLOBAL (lintas lane) → kolom sejajar, garis alur lurus antar lane.
  const sizeOf = new Map(steps.map((s) => [s.id, nodeSize(s)]));
  const maxW = new Array(nCols).fill(P.EVENT);
  for (const s of steps) maxW[col.get(s.id)] = Math.max(maxW[col.get(s.id)], sizeOf.get(s.id).w);

  const colX = [];
  let x = MARGIN + P.LANE_HEADER_W;
  for (let c = 0; c < nCols; c++) {
    colX.push(x);
    x += maxW[c] + P.GAP_X;
  }
  const laneW = x - P.GAP_X + MARGIN;

  // Node per (lane, kolom) — urutan outline menentukan baris stack-nya.
  const laneIds = outlineLanes.map((l) => l.id);
  const laneById = new Map(outlineLanes.map((l) => [l.id, l]));
  const stacks = new Map(laneIds.map((id) => [id, new Map()]));   // lane -> col -> [nodeIds]
  for (const s of steps) {
    const m = stacks.get(s.lane) || new Map();                    // guard: lane sudah divalidasi parser
    if (!stacks.has(s.lane)) stacks.set(s.lane, m);
    const list = m.get(col.get(s.id)) || [];
    list.push(s.id);
    m.set(col.get(s.id), list);
  }

  // Tinggi baris per lane (konsisten antar kolom agar baris sejajar).
  const laneRects = [];
  const laneY = new Map();
  const rowHeightsByLane = new Map();
  let y = MARGIN;
  for (const lid of laneIds) {
    const st = stacks.get(lid);
    const nRows = Math.max(1, ...[...st.values()].map((list) => list.length));
    const rh = new Array(nRows).fill(P.EVENT);
    for (const [, list] of st) list.forEach((nid, r) => { rh[r] = Math.max(rh[r], sizeOf.get(nid).h); });
    const inner = rh.reduce((a, b) => a + b, 0) + (nRows - 1) * P.GAP_Y;
    const h = TOP_PAD + Math.max(inner, P.TASK_MIN_H - TOP_PAD) + BOTTOM_PAD;
    laneY.set(lid, y);
    rowHeightsByLane.set(lid, rh);
    laneRects.push({ id: lid, name: laneById.get(lid)?.name || lid, x: MARGIN, y, w: laneW, h });
    y += h;
  }

  // Posisi node.
  const shapes = [];
  const posOf = new Map();   // id -> {x,y,w,h,cy}
  const rowOff = (lid, r) => {
    const rh = rowHeightsByLane.get(lid);
    return TOP_PAD + rh.slice(0, r).reduce((a, b) => a + b, 0) + r * P.GAP_Y;
  };
  for (const s of steps) {
    const { w, h } = sizeOf.get(s.id);
    const r = (stacks.get(s.lane).get(col.get(s.id)) || []).indexOf(s.id);
    const sx = colX[col.get(s.id)];
    const sy = laneY.get(s.lane) + rowOff(s.lane, r);
    const shape = { id: s.id, x: sx, y: sy, w, h, type: s.type, name: s.name, lane: s.lane };
    shapes.push(shape);
    posOf.set(s.id, { ...shape, cy: sy + h / 2 });
  }

  // Routing orthogonal: keluar kanan source, masuk kiri target.
  // - lurus bila sejajar & bertetangga;
  // - L-shape di mx tengah gap utk kolom bertetangga (vertikal di koridor antar-kolom);
  // - KORIDOR BAWAH utk edge lintas-kolom (lompat ≥2 kolom — vertikal di mx tengah bisa
  //   menembus node kolom yang dilompati, temuan review Critical #1) dan utk spin-back.
  const edges = flows.map((f, i) => {
    const s = posOf.get(f.from), t = posOf.get(f.to);
    const sx2 = s.x + s.w, scy = s.cy;
    const tx1 = t.x, tcy = t.cy;
    const cs = col.get(f.from), ct = col.get(f.to);
    let waypoints;
    if (tx1 > sx2 && Math.abs(scy - tcy) < 0.5) {
      waypoints = [[sx2, scy], [tx1, tcy]];                             // lurus horizontal
    } else if (tx1 > sx2 && ct - cs === 1) {
      const mx = (sx2 + tx1) / 2;                                       // L-shape di tengah gap
      waypoints = [[sx2, scy], [mx, scy], [mx, tcy], [tx1, tcy]];
    } else {
      const bx = sx2 + 30;                                              // koridor bawah semua node
      const by = Math.max(...shapes.map((sh) => sh.y + sh.h)) + P.GAP_Y / 2;
      const kx = Math.max(tx1 - 30, MARGIN / 2);
      waypoints = [[sx2, scy], [bx, scy], [bx, by], [kx, by], [kx, tcy], [tx1, tcy]];
    }
    return { id: `Flow_${i + 1}`, source: f.from, target: f.to, label: f.label || null, waypoints };
  });

  return {
    canvas: { w: laneW, h: y + MARGIN },
    lanes: laneRects,
    shapes,
    edges,
    outOfScope: detectOutOfScope(parsed),
    leftoverNodes: leftover,
  };
}

// ---------- deteksi scope (Spec §5.5 langkah 2; keputusan user #2) ----------

export function detectOutOfScope(parsed) {
  const problems = [];
  for (const s of parsed.steps) {
    const t = (s.type || '').toLowerCase();
    if (t === 'parallelgateway' || t === 'parallel' || t === 'inclusivegateway') {
      problems.push(`'${s.id}': parallel/inclusive gateway tidak didukung auto-layout — edit manual di Camunda`);
    }
    if (t === 'callactivity' || t === 'subprocess' || t.startsWith('sub')) {
      problems.push(`'${s.id}': call activity/subprocess tidak didukung auto-layout — edit manual di Camunda`);
    }
  }
  // Siklus: DFS hitung back-edge. ≤1 back-edge = spin-back sederhana (didukung —
  // diroute koridor bawah); ≥2 = siklus kompleks → keluar scope (C5, keputusan #2).
  const succs = new Map(parsed.steps.map((s) => [s.id, []]));
  for (const f of parsed.flows) {
    if (succs.has(f.from)) succs.get(f.from).push(f.to);
  }
  const state = new Map();          // 1 = di stack, 2 = selesai
  const backEdges = [];
  const dfs = (u) => {
    state.set(u, 1);
    for (const v of succs.get(u) || []) {
      if (!state.has(v)) dfs(v);
      else if (state.get(v) === 1) backEdges.push([u, v]);
    }
    state.set(u, 2);
  };
  for (const s of parsed.steps) {
    if (!state.has(s.id)) dfs(s.id);
  }
  if (backEdges.length >= 2) {
    const nodes = [...new Set(backEdges.flat())];
    problems.push(`alur membentuk siklus kompleks (${backEdges.length} back-edge: ${nodes.join(', ')}) — edit manual di Camunda`);
  }
  return problems;
}
