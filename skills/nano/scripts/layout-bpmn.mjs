// layout-bpmn.mjs — layout engine BPMN nano: auto-size, penempatan grid,
// routing orthogonal. Konsumsi parseOutline (bpmn-lib.mjs).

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
