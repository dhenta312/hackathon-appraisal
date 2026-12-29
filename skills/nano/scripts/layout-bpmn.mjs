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

  // Estimasi lebar teks label (dipakai di sini & routing).
  const lw = (w) => Math.min(110, Math.max(30, (w || '').length * P.CHAR_W));

  // Gap ekstra untuk edge adjacent berlabel yang labelnya lebih lebar dari GAP_X —
  // label muat di antara dua kotak tanpa menimpa shape (temuan fixture jog-channel).
  const gapBoost = new Map();   // col sumber -> px ekstra
  for (const f of flows) {
    if (!f.label) continue;
    const cs = col.get(f.from), ct = col.get(f.to);
    if (ct - cs !== 1) continue;
    const need = lw(f.label) * 2 + 56 - P.GAP_X;   // ruang utk label dua sisi drop vertikal
    if (need > 0) gapBoost.set(cs, Math.max(gapBoost.get(cs) || 0, need));
  }

  const colX = [];
  let x = MARGIN + P.LANE_HEADER_W;
  for (let c = 0; c < nCols; c++) {
    colX.push(x);
    x += maxW[c] + P.GAP_X + (gapBoost.get(c) || 0);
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

  // ---------- routing (spec anti-halu 2026-12-28: vonis user "tidak lolos" — kerapian) ----------
  // Porta keluar/masuk CABANG DISEBAR (batang cabang tidak lagi identik & saling menumpuk),
  // koridor bawah UNIK per edge (garis tidak berbagi jalur), label dianchor di layout
  // (labelRect) agar tidak menimpa kotak/garis flow lain. Validator rule 11-12 menjaga.
  const outTotal = new Map(), inTotal = new Map();
  for (const f of flows) {
    outTotal.set(f.from, (outTotal.get(f.from) || 0) + 1);
    inTotal.set(f.to, (inTotal.get(f.to) || 0) + 1);
  }
  const outSeen = new Map(), inSeen = new Map();
  const maxY = Math.max(...shapes.map((sh) => sh.y + sh.h));
  const plan = flows.map((f, i) => {
    const s = posOf.get(f.from), t = posOf.get(f.to);
    const cs = col.get(f.from), ct = col.get(f.to);
    const sx2 = s.x + s.w, tx1 = t.x;
    const io = outSeen.get(f.from) || 0; outSeen.set(f.from, io + 1);
    const ii = inSeen.get(f.to) || 0; inSeen.set(f.to, ii + 1);
    const spread = (n, k) => (n > 1 ? Math.max(-24, Math.min(24, (k - (n - 1) / 2) * 30)) : 0);
    const exit = s.cy + spread(outTotal.get(f.from), io);
    const entry = t.cy + spread(inTotal.get(f.to), ii);
    let kind;
    if (tx1 > sx2 && Math.abs(exit - entry) < 0.5) kind = 'straight';
    else if (tx1 > sx2 && ct - cs === 1 && Math.abs(exit - entry) <= 30) kind = 'jog';   // se-band: L kecil hampir lurus
    else if (tx1 > sx2 && ct - cs === 1) kind = 'branch';
    else kind = 'bottom';
    return { i, f, s, t, sx2, tx1, io, ii, exit, entry, kind };
  });

  // Pass 1 — straight/jog/branch; semua vertikal dicatat agar pass 2 bisa menghindar.
  const usedX = [];
  const nearUsed = (x) => usedX.some((u) => Math.abs(u - x) < 14);
  // Alokasi x vertikal L-shape: hindari vertikal terpakai (nudge 14px) lalu daftarkan.
  const allocMid = (lo, hi) => {
    let x = (lo + hi) / 2;
    while (nearUsed(x)) x += 14;
    usedX.push(x);
    return x;
  };
  const allocAt = (x0) => {
    let x = x0;
    while (nearUsed(x)) x += 14;
    usedX.push(x);
    return x;
  };
  const built = new Array(flows.length);
  // Alokasi rentang horizontal (label): geser ke kanan melewati vertikal terpakai.
  const allocSpan = (x0, w) => {
    let x = x0;
    let moved = true;
    while (moved) {
      moved = false;
      for (const u of usedX) {
        if (u + 4 > x && u - 4 < x + w) { x = u + 6; moved = true; break; }
      }
    }
    return x;
  };
  for (const r of plan) {
    if (r.kind === 'bottom') continue;
    const { f, s, sx2, tx1, io, exit, entry, i } = r;
    let waypoints;
    let labelRect = null;
    if (r.kind === 'straight' || r.kind === 'jog') {
      const mx = r.kind === 'straight' ? null : allocMid(sx2, tx1);
      waypoints = mx === null
        ? [[sx2, exit], [tx1, entry]]
        : [[sx2, exit], [mx, exit], [mx, entry], [tx1, entry]];         // L kecil hampir lurus (se-band)
      if (f.label) {
        const w = lw(f.label);
        const gapW = tx1 - sx2;
        if (w <= gapW - 8) {
          // muat di antara dua kotak: label di atas garis, menghindari vertikal sibling
          const x = Math.min(allocSpan(sx2 + 2, w), tx1 - 4 - w);
          const y = mx === null ? exit - 25 : Math.min(exit, entry) - 25;
          labelRect = { x, y, w, h: 14 };
        } else {
          // label lebih lebar dari gap — naik ke strip di atas kotak (y bebas shape)
          const mxUsed = mx === null ? (sx2 + tx1) / 2 : mx;
          labelRect = { x: mxUsed - w / 2, y: Math.min(exit, entry) - 60, w, h: 14 };
        }
      }
    } else {
      const n = outTotal.get(f.from);
      const top = s.y, bottom = s.y + s.h, cx = s.x + s.w / 2;
      if (n === 1) {
        const mx = allocMid(sx2, tx1);
        waypoints = [[sx2, exit], [mx, exit], [mx, entry], [tx1, entry]];
        if (f.label) {
          const w = lw(f.label);
          const base = Math.min(exit, entry);
          labelRect = w <= tx1 - sx2 - 8
            ? { x: mx - w / 2, y: base - 25, w, h: 14 }
            : { x: mx - w / 2, y: base - 60, w, h: 14 };                // lebar > gap — naik di atas kotak
        }
      } else if (io === 0) {                          // cabang pertama — LEWAT ATAS kotak
        const ty = top - 18;
        const mx = allocAt(sx2 + 40);
        waypoints = [[cx, top], [cx, ty], [mx, ty], [mx, entry], [tx1, entry]];
        if (f.label) labelRect = { x: sx2 + 2, y: ty - 18, w: lw(f.label), h: 14 };
        usedX.push(cx);
      } else if (io === n - 1) {                      // cabang terakhir — LEWAT BAWAH kotak
        const byy = bottom + 18;
        const mx = allocAt(sx2 + 40 + io * 18);
        waypoints = [[cx, bottom], [cx, byy], [mx, byy], [mx, entry], [tx1, entry]];
        if (f.label) labelRect = { x: sx2 + 2, y: byy + 4, w: lw(f.label), h: 14 };
        usedX.push(cx);
      } else {                                        // cabang tengah — sisi kanan, exit sebar
        const mx = allocAt(sx2 + 40 + io * 18);
        waypoints = [[sx2, exit], [mx, exit], [mx, entry], [tx1, entry]];
        if (f.label) labelRect = { x: sx2 + 2, y: exit - 25, w: lw(f.label), h: 14 };
      }
    }
    built[i] = { id: `Flow_${i + 1}`, source: f.from, target: f.to, label: f.label || null, labelRect, waypoints };
  }

  // Pass 2 — bottom (spin-back / lompat kolom): keluar BAWAH source lalu gutter kiri.
  // Gutter menghindari vertikal terpakai (nudge 14px) — tanpa batang pada garis baris
  // (rule 11) dan tanpa menembus kotak satu-kolom di bawahnya (rule 8; pilot v3).
  let bottomK = 0;
  let bottomMax = 0;
  for (const r of plan) {
    if (r.kind !== 'bottom') continue;
    const { f, s, tx1, entry, i } = r;
    const k = bottomK++;
    const by = maxY + 36 + k * 30;                                      // koridor unik per edge
    const kx = Math.max(tx1 - 30 - k * 14, MARGIN / 2);
    let gx = s.x - 40;                                                  // gutter antar-kolom — bebas kotak
    while (nearUsed(gx)) gx -= 14;
    usedX.push(gx, kx);
    const ey = s.y + s.h + 14;                                          // horizontal exit bawah kotak
    const waypoints = [[s.x + 20, s.y + s.h], [s.x + 20, ey], [gx, ey], [gx, by], [kx, by], [kx, entry], [tx1, entry]];
    const labelRect = f.label
      ? { x: (gx + kx) / 2 - lw(f.label) / 2, y: by - 25, w: lw(f.label), h: 14 }
      : null;
    bottomMax = Math.max(bottomMax, by);
    built[i] = { id: `Flow_${i + 1}`, source: f.from, target: f.to, label: f.label || null, labelRect, waypoints };
  }

  const edges = built;

  return {
    canvas: { w: laneW, h: Math.max(y + MARGIN, bottomMax + 40) },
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
