// bpmn-lib.mjs — pustaka inti BPMN nano (Node): parser outline Markdown + konstanta layout.
// Mirror dari skills/nano/scripts/bpmn_lib.py (parse_outline) — bentuk data sama.
// Format outline: references/bpmn-outline-format.md (saat dibuat).

// HARUS SINKRON dengan validate-bpmn.py (TEXT_PARAMS) & tabel "Parameter layout"
// di references/bpmn-outline-format.md.
export const LAYOUT = {
  CHAR_W: 7.0,        // estimasi lebar 1 karakter (px)
  LINE_H: 15,         // tinggi 1 baris label (px)
  PAD_X: 14,          // padding horizontal dalam kotak
  PAD_Y: 8,           // padding vertikal dalam kotak
  TASK_MIN_W: 100,
  TASK_MIN_H: 80,
  TASK_MAX_W: 240,
  GATEWAY: 50,        // sisi gateway
  EVENT: 36,          // sisi start/end event
  GAP_X: 80,          // jarak horizontal antar langkah
  GAP_Y: 60,          // jarak vertikal antar baris cabang
  LANE_HEADER_W: 140, // lebar header swimlane (nama aktor)
  OVERLAP_MARGIN: 10, // margin minimum antar shape (validator rule 6)
};

export class OutlineError extends Error {
  constructor(message) {
    super(message);
    this.name = 'OutlineError';
  }
}

const cells = (line) => {
  const protectedLine = line.trim().replace(/\\\|/g, '\x00');   // '\|' = pipe literal
  return protectedLine.replace(/^\|/, '').replace(/\|$/, '').split('|')
    .map((c) => c.trim().replace(/\x00/g, '|'));
};

const isSeparator = (cs) =>
  cs.length > 0 && cs.every((c) => c === '' || /^:?-+:?$/.test(c)) && cs.some((c) => c.includes('-'));

class TableReader {
  constructor(lineno, headerCells) {
    this.lineno = lineno;
    this.cols = {};
    headerCells.forEach((name, i) => {
      let key = name.toLowerCase();
      if (key.startsWith('label')) key = 'label';   // 'Label' / 'Label (untuk gateway)'
      this.cols[key] = i;
    });
  }

  row(lineno, cs) {
    // Sel kurang dari header (hanya mungkin di ekor) → kolom hilang = null
    // (kontrak format v2 — kolom opsional `Sumber` berada di ujung tabel).
    const row = {};
    for (const k of Object.keys(this.cols)) {
      const v = cs[this.cols[k]];
      row[k] = v === undefined || v === '' ? null : v;
    }
    return row;
  }
}

export function parseOutline(text) {
  const lines = text.split('\n');
  let title = '';
  const lanes = [], steps = [], flows = [];
  const laneIds = new Set(), stepIds = new Set();
  let hasSumber = false;
  let section = null, table = null;

  for (let i = 0; i < lines.length; i++) {
    const lineno = i + 1;
    const line = lines[i].trim();
    if (!line || line.startsWith('>')) continue;               // kosong / catatan persetujuan
    if (line.startsWith('# ') && !line.startsWith('## ') && !title) {
      title = line.slice(2).trim();                            // H1 judul (sekali)
      continue;
    }
    if (line.startsWith('## ')) {
      const name = line.slice(3).trim().toLowerCase();
      if (name === 'lanes' || name === 'steps' || name === 'flows') {
        section = name;
        table = null;
      } else {
        section = null;
      }
      continue;
    }
    if (!line.startsWith('|')) continue;
    const cs = cells(line);
    if (isSeparator(cs)) continue;
    if (table === null) {
      table = new TableReader(lineno, cs);                     // baris pertama = header
      continue;
    }
    const row = table.row(lineno, cs);
    if (section === 'lanes') {
      const laneId = row.lane;
      if (!laneId) throw new OutlineError(`baris ${lineno}: kolom Lane kosong`);
      lanes.push({ id: laneId, name: row.aktor || row.actor || row.name || null });
      laneIds.add(laneId);
    } else if (section === 'steps') {
      const id = row.id;
      if (!id) throw new OutlineError(`baris ${lineno}: kolom ID kosong`);
      if ('sumber' in table.cols) hasSumber = true;
      steps.push({ id, lane: row.lane, type: row.tipe || row.type, name: row.nama || row.name, sumber: row.sumber ?? null });
      stepIds.add(id);
    } else if (section === 'flows') {
      flows.push({ from: row.dari || row.from, to: row.ke || row.to, label: row.label });
    }
  }

  // Validasi silang: lane & node yang dirujuk harus terdaftar (mirror Python).
  steps.forEach((s, i) => {
    if (!laneIds.has(s.lane)) {
      throw new OutlineError(`baris (Steps #${i + 1}): lane '${s.lane}' tidak ada di tabel Lanes`);
    }
  });
  flows.forEach((f, i) => {
    for (const side of ['from', 'to']) {
      if (!stepIds.has(f[side])) {
        throw new OutlineError(`baris (Flows #${i + 1}): node '${f[side]}' tidak ada di tabel Steps`);
      }
    }
  });

  return { title, lanes, steps, flows, hasSumber };
}
