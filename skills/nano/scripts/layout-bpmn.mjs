// layout-bpmn.mjs — layout engine BPMN nano: auto-size, penempatan grid,
// routing orthogonal. Konsumsi parseOutline & LAYOUT (bpmn-lib.mjs).

// Konstanta layout tinggal di bpmn-lib.mjs (sumber tunggal); pintu ekspor dari sini
// agar pemakai layout engine tidak perlu import dua modul.
export { LAYOUT, parseOutline, OutlineError } from './bpmn-lib.mjs';
