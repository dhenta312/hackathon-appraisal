# nano BPMN Quality (Layout Deterministik + Outline Dua Tahap + Validator) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rombak pembuatan BPMN di skill nano sehingga outputnya **rapi secara konstruksi** (grid, orthogonal, no-overlap, auto-size) dan **setia pada outline yang disetujui user** (lane & cabang gateway ter-cross-check otomatis), dibungkus alur kerja dua-tahap (outline → konfirmasi → generate+validasi+render).

**Architecture:** Satu **outline Markdown terstruktur** sebagai source of truth. **Generator Node** (`generate-bpmn.mjs`) mengubah outline → XML BPMN lengkap (semantic + DI) dengan layout deterministik (grid + routing orthogonal + auto-size). **Validator Python** (`validate-bpmn.py`, stdlib) memeriksa struktur, geometri, dan cross-check terhadap outline. **Renderer Node** (`render-bpmn.mjs`) menghasilkan PNG via bpmn-js (viewer di-vendor, Playwright). Ketiganya self-contained di `skills/nano/scripts/`; aturan & format dicatat di SKILL.md + `references/bpmn-outline-format.md`.

**Tech Stack:** Node ≥ 20 (stdlib: `node:test`, `fs`, `path`), Python 3 stdlib (`xml.etree`, `unittest`), bpmn-js viewer (di-vendor), Playwright (lokal, deteksi path). Tanpa dependency runtime baru.

**Spec:** `docs/superpowers/specs/2026-12-07-nano-bpmn-quality-design.md` (argumen plan berasal dari sini; executor membaca keduanya)

## Global Constraints

- **Target edit:** `skills/nano/` di repo (sumber resmi) — **JANGAN edit `~/.claude/skills/nano/` langsung**. Sinkronisasi install copy hanya lewat `./setup.sh` (menyalin `$REPO_DIR/skills/*/` → `~/.claude/skills/`).
- **Format outline (source of truth):** Markdown dengan 3 tabel — `## Lanes` (`Lane | Aktor`), `## Steps` (`ID | Lane | Tipe | Nama`), `## Flows` (`Dari | Ke | Label (untuk gateway)`). Kolom diidentifikasi **oleh nama header**, bukan posisi. Sel kosong → `None`.
- **Tipe node didukung:** `start`, `end`, `task`, `userTask`, `serviceTask`, `manualTask`, `businessRuleTask`, `sendTask`, `receiveTask`, `callActivity`, `gateway` (→ `bpmn:exclusiveGateway`). Tipe lain → error terbaca.
- **Python stdlib ONLY** (no third-party): validasi & parsing pakai `xml.etree.ElementTree`, `re`, `unittest`. Node stdlib only untuk generator/layout/render logic.
- **Nilai geometri tetap (WAJIB sinkron di 3 tempat):** `layout-bpmn.mjs LAYOUT` · `bpmn_lib.py TEXT_PARAMS` · `references/bpmn-outline-format.md` tabel "Parameter layout":
  `CHAR_W=7.0`, `LINE_H=15`, `PAD_X=14`, `PAD_Y=8`, `TASK_MIN_W=100`, `TASK_MIN_H=80`, `TASK_MAX_W=240`, `GATEWAY=50×50`, `EVENT=36×36`, `GAP_X=80`, `GAP_Y=60`, `LANE_HEADER_W=140`, `OVERLAP_MARGIN=10`.
- **Edge orthogonal SAJA** — setiap pasangan waypoint berurutan berbagi `x` atau `y` (aturan validator #7); **tidak ada diagonal**.
- **Kebijakan pipeline:** output generator **WAJIB lolos validator** sebelum diserahkan/dipublish (Spec §5.3 "Kebijakan nano"). Kegagalan validator bentuknya laporan per-rule, exit code ≠ 0.
- **Jangan sentuh `skills/generating-confluence-docs/`** (keputusan user #5 — script `render-bpmn.mjs` lama di sana tetap utuh).
- **Versi berpasangan:** outline + bpmn + png berbagi stem sama; versi baru bersuffix `-v2` dst; **tidak pernah menimpa artefak lama** (C4).
- **Semua commit** di akhir tiap task; gaya pesan `feat(nano-bpmn): <ringkas>`.
- Jalankan perintah dari **repo root** (`/Users/nukiarii/Documents/Belajar_VS_Code/Hackathon`).

## Review Focus

Input/failure mode paling mungkin menggigit yang tidak ditest oleh satu aturan saja — tiap baris diberi test di task pemiliknya:

1. **Outline hasil edit tangan tidak konsisten** (header tabel typo, `Lane` mengenllan id yang tak ada, sel kosong di tengah) → parser harus **error jelas** (pesan + baris), bukan silent drop. → Task 1 (Python) & Task 5 (Node).
2. **Edge lintas-lane** (dari lane atas ke bawah, naik/turun) → routing tetap ortogonal & tidak menabrak shape pihak ketiga. → Task 6.
3. **Gateway split tanpa label / hanya 1 outgoing** → validator FAIL (aturan #2). Sebaliknya **gateway converging tanpa label** → tidak FAIL (keputusan #3). → Task 3.
4. **Nama ekstrem panjdang/panjang** (1 char, 80 char) → auto-size menghasilkan bounds valid (bukan negatif), label fit (aturan #10). → Task 4 & 6.
5. **BPMN bukan buatan generator** (valid semantik, DI minim/missing) → laporan "missing shape/edge" yang terbaca, bukan crash parser. → Task 2 & 3.

---

### Task 1: Parser outline — Python (`parse_outline`)

**Files:**
- Create: `skills/nano/scripts/bpmn_lib.py`
- Test: `skills/nano/test/test_outline_parser.py`

**Interfaces:**
- Produces: `parse_outline(text: str) -> dict` dengan bentuk:
  `{'title': str, 'lanes': [{'id','name'}], 'steps': [{'id','lane','type','name'}], 'flows': [{'from','to','label'}]}`
  dan `class OutlineError(Exception)` (pesan menyertakan nomor baris). Kolom dipetakan by header name; sel kosong → `None`.

- [ ] **Step 1: Tulis test yang gagal**

```python
# skills/nano/test/test_outline_parser.py (unittest)
import os, sys, textwrap, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from bpmn_lib import parse_outline, OutlineError

SRC = textwrap.dedent('''\
    # BPMN Outline — X: Y
    ## Lanes
    | Lane | Aktor |
    |------|-------|
    | L1 | Penilai |
    ## Steps
    | ID | Lane | Tipe | Nama |
    |----|------|------|------|
    | Start_1 | L1 | start | Mulai |
    | T_Login | L1 | userTask | Login aplikasi |
    ## Flows
    | Dari | Ke | Label |
    |------|----|-------|
    | Start_1 | T_Login | |
''')

class TestOutlineParser(unittest.TestCase):
    def test_parse_ok(self):
        o = parse_outline(SRC)
        self.assertEqual(o['lanes'][0], {'id': 'L1', 'name': 'Penilai'})
        self.assertEqual(o['steps'][1], {'id': 'T_Login', 'lane': 'L1', 'type': 'userTask', 'name': 'Login aplikasi'})
        self.assertEqual(o['flows'][0], {'from': 'Start_1', 'to': 'T_Login', 'label': None})

    def test_empty_label_is_none(self):
        o = parse_outline(SRC)                      # sel Label kosong
        self.assertIsNone(o['flows'][0]['label'])   # → None, bukan ''

    def test_unknown_lane_reference_raises(self):
        bad = SRC.replace('| T_Login | L1 |', '| T_Login | L9 |')  # L9 tak ada
        with self.assertRaises(OutlineError) as cm:
            parse_outline(bad)
        self.assertIn('L9', str(cm.exception))
```

- [ ] **Step 2: Jalankan & pastikan gagal**

Run: `python3 -m unittest discover -s skills/nano/test -v`
Expected: FAIL (`bpmn_lib` / `parse_outline` tidak ada — ImportError).

- [ ] **Step 3: Implement `parse_outline` + `OutlineError` di `skills/nano/scripts/bpmn_lib.py`**

Regex `<h1>` untuk `# BPMN Outline — …`; pindai per baris untuk `## <Section>`; untuk tiap bagian, baca header tabel (baris dimulai `|`), ambil nama kolom, abaikan separator `|---|`, parse sel ke index berdasarkan header; untuk `Lanes`/completeness cukup baca id+nama. Validasi: setiap `step.lane` ∈ id lanes, flow `from`/`to` ∈ ids, `steps` tetap urutan. Lepas whitespace; label kosong → `None`. Buang bagian `> Disetujui …` sebagai komentar. Tidak perlu regex mutakhir — baris `|` sederhana.

- [ ] **Step 4: Jalankan & pastikan lolos**

Run: `python3 -m unittest discover -s skills/nano/test -v`
Expected: 3+ test PASS.

- [ ] **Step 5: Commit**

```bash
git add skills/nano/scripts/bpmn_lib.py skills/nano/test/test_outline_parser.py
git commit -m "feat(nano-bpmn): parser outline Python untuk validator"
```

---

### Task 2: Parser BPMN XML — Python (`parse_bpmn`)

**Files:**
- Modify: `skills/nano/scripts/bpmn_lib.py`
- Test: `skills/nano/test/test_bpmn_parser.py`
- Fixture: `skills/nano/test/fixtures/linear.bpmn` (salin dari `docs/bpmn/02-melihat-hasil.bpmn` sebagai contoh valid sederhana)

**Interfaces:**
- Produces: `parse_bpmn(xml_text: str) -> dict`:
  ```
  {'process_id': str,
   'flow_nodes': {id: {'type': str, 'name': str}},       # type dinormalisasi ke bentuk ini; 'start'/'end' dst
   'lane_of': {node_id: lane_id},                        # dari flowNodeRef; node luar lane tidak ada di sini
   'lanes': {lane_id: {'name': str}},
   'flows': [{'id': str, 'source': str, 'target': str, 'name': str|None}],
   'shape_of': {node_id: {'x','y','w','h'}},
   'edges': [{'flow': str, 'waypoints': [(x,y), ...]}]}
  ```
  Prefix namespace diabaikan; node BPMN diidentifikasi via local tag (`process`, `lane`, `sequenceFlow`, dll).
- Consumes: — (standalone). `linear.bpmn` fixture dihasilkan di step 1.

- [ ] **Step 1: Tulis fixture valid** — salin `docs/bpmn/02-melihat-hasil.bpmn` → `skills/nano/test/fixtures/linear.bpmn` (fixture ini dipakai test parse; pastikan punya 1 lane, ≥3 node, 1 edge tanpa label untuk tes.)

- [ ] **Step 2: Tulis test yang gagal**

```python
def test_parse_bpmn_basic():
    xml = open('skills/nano/test/fixtures/linear.bpmn').read()
    d = parse_bpmn(xml)
    assert d['process_id']
    assert 'lane_of' in d and len(d['lane_of']) >= 1
    # tiap flow punya shape_of untuk source & target; tiap flow punya 1 edge dgn >=2 waypoints
    for f in d['flows']:
        assert f['source'] in d['shape_of'] and f['target'] in d['shape_of']
        e = next(e for e in d['edges'] if e['flow'] == f['id'])
        assert len(e['waypoints']) >= 2

def test_parse_bpmn_missing_di_no_crash():
    # XML valid semantic TANPA BPMNDI → ok ge empty shape/edges, tidak exception
    xml = minimal_semantic()
    d = parse_bpmn(xml)
    assert d['shape_of'] == {}
```

- [ ] **Step 3: Implement `parse_bpmn`**

`ET.fromstring`, strip `{ns}` prefix ke local tag. Kumpulkan `process/startEvent|endEvent|userTask|serviceTask|…` → `flow_nodes`; `sequenceFlow` → `flows`; `collaboration/process` + `laneSet/lane` + `flowNodeRef` → `lane_of`/`lanes`; `BPMNDI/BPMNShape[@bpmnElement]` → `shape_of`, `BPMNEdge[@bpmnElement]` → edges (`waypoints` dari `di:waypoint`). Node tanpa DI → tetap terdaftar di `flow_nodes` (validasi #3 nanti menangani).

- [ ] **Step 4: Jalankan & pastikan lolos**

Run: `python3 -m unittest discover -s skills/nano/test -v`
Expected: 2+ test PASS.

- [ ] **Step 5: Commit**

```bash
git add skills/nano/scripts/bpmn_lib.py skills/nano/test/test_bpmn_parser.py skills/nano/test/fixtures/linear.bpmn
git commit -m "feat(nano-bpmn): parser BPMN XML Python"
```

---

### Task 3: Validator struktur + cross-check outline (aturan 1–5)

**Files:**
- Create: `skills/nano/scripts/validate-bpmn.py`
- Test: `skills/nano/test/test_validate_structure.py`
- Fixture: `skills/nano/test/fixtures/linear.outline.md` (pasangan `linear.bpmn`)

**Interfaces:**
- Consumes: `parse_outline`, `parse_bpmn` (Task 1–2).
- Produces: `run_checks(outline_text: str, bpmn_text: str) -> list[dict]`; tiap item `{'rule': int, 'ok': bool, 'msg': str}`. CLI `python3 scripts/validate-bpmn.py <outline.md> <bpmn>` → print per-rule, exit 0 bila semua ok else 1. Aturan 1–5 di task ini; aturan 6–10 di task berikut (fungsi terpisah dipanggil `run_checks`).

- [ ] **Step 1: Tulis fixture outline pasangan** `skills/nano/test/fixtures/linear.outline.md` yang mereproduksi isi semantik `linear.bpmn` (lanes/steps/flows) dengan setia.

- [ ] **Step 2: Tulis test yang gagal**

```python
# helper memuat fixture & memanggil run_checks; rule=1..5
def errors(o, b): return [c for c in run_checks(o, b) if not c['ok']]

def test_valid_pair_passes_rules_1_5():
    o = open('skills/nano/test/fixtures/linear.outline.md').read()
    b = open('skills/nano/test/fixtures/linear.bpmn').read()
    assert errors(o, b) == []          # semua aturan 1-5 ok

def test_missing_edge_di_fails_rule1():
    xml = strip_one_edge_di(open('.../linear.bpmn').read())
    assert any(e['rule'] == 1 for e in run_checks(o, xml) if not e['ok'])

def test_unlabelled_split_gateway_fails_rule2_and_merge_ok():
    # (a) BPMN dgn exclusiveGateway 2 outgoing tanpa nama flow → rule 2 FAIL
    # (b) gateway converging (2 incoming, 1 outgoing, tanpa name) → rule 2 OK
    ...

def test_node_not_reachable_fails_rule3(): ...      # island node
def test_flow_not_in_outline_fails_rule5(): ...     # tambah flow asing di bpmn
```

- [ ] **Step 3: Implement `run_checks` aturan 1–5 di `validate-bpmn.py`**

- **#1** tiap `flow_node` punya `shape_of` (edge untuk flow) — lapor id hilang.
- **#2** gateway split (≥2 outgoing): semua nama flow non-empty; gateway converging (≥2 in, 1 out): label diizinkan kosong.
- **#3** BFS/DFS dari semua start event → semua node reachable; ≥1 start & ≥1 end.
- **#4** node tanpa incoming (kec. start/gateway converge) dan tanpa outgoing (kec. end).
- **#5** set node (id), `lane_of`, dan pasangan flow `(from,to,label)` **identik** outline↔bpmn (label None≈None). Bandingkan sebagai `frozenset`.

Build fixture invalid lewat fungsi pembantu di test (operasi string sederhana) — tidak perlu file terpisah.

- [ ] **Step 4: Jalankan & pastikan lolos**

Run: `python3 -m unittest discover -s skills/nano/test -v`
Expected: 4+ test PASS.

- [ ] **Step 5: Commit**

```bash
git add skills/nano/scripts/validate-bpmn.py skills/nano/test/test_validate_structure.py
git add skills/nano/test/fixtures/linear.outline.md
git commit -m "feat(nano-bpmn): aturan struktur 1-5 validator"
```

---

### Task 4: Validator geometri + label-fit + CLI akhir (aturan 6–10)

**Files:**
- Modify: `skills/nano/scripts/validate-bpmn.py`
- Test: `skills/nano/test/test_validate_geometry.py`

**Interfaces:**
- Produces (final): CLI lengkap `validate-bpmn.py <outline.md> <bpmn>`; `run_checks` kini mencakup aturan 6–10; `TEXT_PARAMS` dict (sinkron dgn `layout-bpmn.mjs LAYOUT`, lihat Global Constraints).
- Consumes: `parse_bpmn` (Task 2).

- [ ] **Step 1: Tulis test yang gagal**

```python
# gunakan fixture linear (valid) + 3 mutasi:
def p(b): return open('skills/nano/test/fixtures/linear.bpmn').read()
def o(): return open('skills/nano/test/fixtures/linear.outline.md').read()

def test_valid_passes_all_rules():
    assert errors(o(), p()) == []

def test_overlap_fails_rule6():      # geser satu shape hingga irisan ≥ margin
    xml = move_shape(p(), 'x', 5)    # bantu geser bounds
    assert any(e['rule'] == 6 for e in run_checks(o(), xml) if not e['ok'])

def test_diagonal_fails_rule7():     # ubah waypoint jadi diagonal (x&y berubah)
    assert any(e['rule'] == 7 ...)

def test_edge_crossing_shape_fails_rule8(): ...
def test_node_outside_lane_fails_rule9(): ...
def test_long_label_fails_rule10():  # node 'Panjang...' 80 char di kotak 100px
    assert any(e['rule'] == 10 ...)
```

- [ ] **Step 2: Jalankan & pastikan gagal**

Run: `python3 -m unittest discover -s skills/nano/test -v`
Expected: FAIL untuk aturan 6–10 (belum ada), aturan 1–5 tetap PASS.

- [ ] **Step 3: Implement aturan 6–10**

- **6** pasangan shape: overlap bila `ax2>bx1+M && bx2>ax1+M && ay2>by1+M && by2>ay1+M` untuk semua pasang (M=`OVERLAP_MARGIN`).
- **7** tiap edge: setiap 2 waypoint berturutan berbagi `x` ATAU `y` (dalam epsilon 1e-6); diagonal → lapor ids.
- **8** tiap edge: tak ada segmen ortogonal yang memotong `shape_of` pihak ketiga (segmen horizontal `y∈[y1,y2]` vs box, dst).
- **9** tiap shape node → berada dalam bounds lane-nya (`lane_of` → bounds lane = ukuran computed? Untuk validator: lane bounds diambil dari DI `BPMNShape` utk lane; node luar lane di-skip).
- **10** label-fit: utk tiap shape dengan name, `cols = floor((w-PAD_X)/CHAR_W)`; `lines = ceil(panjang-terpanjang-kata / cols)` (wrap spasi konservatif); FAIL bila `lines*LINE_H+PAD_Y > h`. `TEXT_PARAMS` didefinisikan di module ini (sinkron manual).
- CLI: print `Rule N: PASS/FAIL — msg`; exit `1` bila ada FAIL.

- [ ] **Step 4: Jalankan & pastikan lolos**

Run: `python3 -m unittest discover -s skills/nano/test -v` + jalankan CLI pada pasangan fixture: `python3 skills/nano/scripts/validate-bpmn.py skills/nano/test/fixtures/linear.outline.md skills/nano/test/fixtures/linear.bpmn; echo $?` → semua PASS, exit 0.

- [ ] **Step 5: Commit**

```bash
git add skills/nano/scripts/validate-bpmn.py skills/nano/test/test_validate_geometry.py
git commit -m "feat(nano-bpmn): aturan geometri 6-10 + CLI validator"
```

---

### Task 5: Parser outline — Node (`parseOutline`)

**Files:**
- Create: `skills/nano/scripts/bpmn-lib.mjs`
- Create: `skills/nano/scripts/layout-bpmn.mjs` (shell minimal: ekspor `LAYOUT` const dulu)
- Test: `skills/nano/test/bpmn-lib.test.mjs`

**Interfaces:**
- Produces: `parseOutline(text) -> {title, lanes, steps, flows}` (bentuk sama persis dgn Python Task 1; kolom by header), `class OutlineError` (`.message` sertakan baris). `LAYOUT` object berisi 13 nilai Geometry (Global Constraints) — nilai **persis sama** dengan `TEXT_PARAMS` Python, diberi komentar `// HARUS SINKRON dengan validate-bpmn.py TEXT_PARAMS & references/bpmn-outline-format.md`.

- [ ] **Step 1: Tulis test yang gagal** (Node `node:test`)

```javascript
// skills/nano/test/bpmn-lib.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseOutline, OutlineError, LAYOUT } from '../scripts/bpmn-lib.mjs';

test('parseOutline parses 3 tables by header', () => {
  const o = parseOutline(`# BPMN Outline — X: Y
## Lanes
| Lane | Aktor |
|------|-------|
| L1 | Penilai |
## Steps
| ID | Lane | Tipe | Nama |
|----|------|------|------|
| Start_1 | L1 | start | Mulai |
## Flows
| Dari | Ke | Label |
|------|----|-------|
| Start_1 | T_Login | |
`);
  assert.equal(o.lanes[0].id, 'L1');
  assert.equal(o.steps[0].type, 'start');
  assert.equal(o.flows[0].label, null);   // sel kosong → null
});

test('unknown lane ref raises OutlineError mentioning id', () => {
  assert.throws(() => parseOutline(srcWithBadLane()), OutlineError);
});

test('LAYOUT constants present & sane', () => {
  assert.equal(LAYOUT.TASK_MIN_W, 100);
  assert.equal(LAYOUT.GAP_X, 80);
});
```

- [ ] **Step 2: Jalankan & pastikan gagal**

Run: `node --test skills/nano/test/bpmn-lib.test.mjs`
Expected: FAIL (`parseOutline` undefined).

- [ ] **Step 3: Implement**

Mirror `parse_outline` Python baris-per-baris (regex sederhana + split `|`); `LAYOUT` object dengan 13 nilai persis (salut dari tabel Global Constraints). Parsing sama (skip separator, header sebagai key).

- [ ] **Step 4: Jalankan & pastikan lolos**

Run: `node --test skills/nano/test/bpmn-lib.test.mjs`
Expected: 3 test PASS.

- [ ] **Step 5: Commit**

```bash
git add skills/nano/scripts/bpmn-lib.mjs skills/nano/scripts/layout-bpmn.mjs skills/nano/test/bpmn-lib.test.mjs
git commit -m "feat(nano-bpmn): parser outline Node + konstanta layout"
```

---

### Task 6: Auto-size + layout engine (`buildLayout`)

**Files:**
- Modify: `skills/nano/scripts/layout-bpmn.mjs`
- Test: `skills/nano/test/layout-bpmn.test.mjs`
- Fixture: `skills/nano/test/fixtures/branch-cross-lane.outline.md` (2 lane; 1 gateway split 2 cabang, satu cabang lintas-lane — scenario spec 5.6.1b)
- Fixture: `skills/nano/test/fixtures/nested-gateway.outline.md` (1 lane; gateway → gateway — scenario spec 5.6.1c)

**Interfaces:**
- Consumes: `parseOutline`, `LAYOUT` (Task 5).
- Produces:
  - `autoSizeTask(name, type) -> {w, h}` — hitung wrap: coba lebar dari `TASK_MIN_W`, naik `+10` sampai semua baris muat atau `TASK_MAX_W`; `h = max(TASK_MIN_H, lines*LINE_H + 2*PAD_Y)`. (start/end/gateway TIDAK lewat fungsi ini — ukurannya tetap `EVENT`/`GATEWAY`.)
  - `buildLayout(parsed) -> {canvas: {w,h}, lanes: [{id, x,y,w,h}], shapes: [{id, x,y,w,h}], edges: [{id, source, target, label, waypoints:[[x,y],...]}]}`
  - `detectOutOfScope(parsed) -> [str]` — daftar masalah bila ada parallelGateway / subprocess / callActivity / siklus non-trivial → dipakai SKILL.md utk "berhenti di outline".

- [ ] **Step 1: Tulis test yang gagal**

```javascript
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { parseOutline } from '../scripts/bpmn-lib.mjs';
import { autoSizeTask, buildLayout, detectOutOfScope } from '../scripts/layout-bpmn.mjs';

const fixture = (n) => readFileSync(`skills/nano/test/fixtures/${n}.outline.md`, 'utf8');
const branchParsed = () => parseOutline(fixture('branch-cross-lane'));
const nestedParsed = () => parseOutline(fixture('nested-gateway'));

test('autoSizeTask grows for long name', () => {
  const s = autoSizeTask('Isi skor 0–5 + alasan per pertanyaan', 'userTask');
  assert.ok(s.w > 100);                        // melebihi TASK_MIN_W
  assert.ok(s.w <= 240);                       // ≤ TASK_MAX_W
  assert.ok(s.h >= 80 && Number.isInteger(s.h));
});

test('autoSizeTask stays min for short userTask', () => {
  const s = autoSizeTask('Login', 'userTask');
  assert.equal(s.w, 100);                      // TASK_MIN_W
  assert.equal(s.h, 80);                       // TASK_MIN_H
});

test('buildLayout: semua edge orthogonal', () => {
  const L = buildLayout(branchParsed());
  for (const e of L.edges) {
    for (let i = 1; i < e.waypoints.length; i++) {
      const [x0,y0] = e.waypoints[i-1], [x1,y1] = e.waypoints[i];
      assert.ok(x0 === x1 || y0 === y1, `diagonal di ${e.id} seg ${i}`);
    }
  }
});

test('buildLayout: shape dalam lane-nya & tanpa overlap (margin 10)', () => {
  for (const p of [branchParsed(), nestedParsed()]) {
    const L = buildLayout(p);
    for (const sh of L.shapes) {
      const lane = L.lanes.find(l => sh.y >= l.y && sh.y + sh.h <= l.y + l.h);
      assert.ok(lane, `shape ${sh.id} di luar lane`);
    }
    for (let i = 0; i < L.shapes.length; i++)
      for (let j = i+1; j < L.shapes.length; j++)
        assert.ok(!overlaps(L.shapes[i], L.shapes[j], 10), `${i} overlap ${j}`);
  }
});

test('nested gateway (5.6.1c) ter-layout tanpa diagonal', () => {
  const L = buildLayout(nestedParsed());
  assert.ok(L.edges.length >= 4);
  for (const e of L.edges)
    for (let i = 1; i < e.waypoints.length; i++) {
      const [x0,y0] = e.waypoints[i-1], [x1,y1] = e.waypoints[i];
      assert.ok(x0 === x1 || y0 === y1);
    }
});

test('detectOutOfScope flags parallel/subprocess; valid → kosong', () => {
  const bad = branchParsed(); bad.steps.push({id:'P_1', lane:'L1', type:'parallelGateway', name:'Paralel'});
  assert.ok(detectOutOfScope(bad).length > 0);
  assert.deepEqual(detectOutOfScope(branchParsed()), []);
});
```

(`overlaps(a, b, m)` = helper kecil di file test.)

- [ ] **Step 2: Jalankan & pastikan gagal**

Run: `node --test skills/nano/test/layout-bpmn.test.mjs`
Expected: FAIL (fungsi belum ada).

- [ ] **Step 3: Implement**

1. **Auto-size:** kata terpanjang harus muat satu baris (≤ `TASK_MAX_W-PAD_X`); baris di-wrap di spasi konservatif.
2. **Penempatan:** kolom mengikuti urutan langkah dalam outline sepanjang jalur utama (topological guard: bila flow kembali ke node yg blm selesai → gunakan posisi node tsb, tandai bila ada siklus non-sepele di `detectOutOfScope`). Lane = baris; `laneBounds.h` dari konten tertinggi. Node satu kolom berbagi `x = LANE_HEADER_W + col*(w+GAP_X)`; offset kolom mengikuti node terpanjang agar baris sejajar. Cabang gateway → paralel vertikal di bawah (*branch lanes*), dalam lane target; `GAP_Y` antar baris cabang.
3. **Routing orthogonal** (algoritma "America"): keluar sisi kanan source `(sx2, scy)`, masuk sisi kiri target `(tx1, tcy)`; kasus umum → `[(sx2,scy), (mx,scy), (mx,tcy), (tx1,tcy)]` dgn `mx=(sx2+tx1)/2`. Bila source & target sebaris dan bersebelahan → 2 waypoint lurus. Bila edge lintas-lane (naik/turun) atau kembali ke kiri → L-shape 5-6 waypoint lewat koridor antar-lane agar tak menembus shape pihak ketiga. Label edge disimpan di `label` (posisi label DI ditangani Task 7).
4. **detectOutOfScope:** tipe `parallelGateway`/`parallel`, `callActivity`, `subprocess`, siklus non-trivial (>2 node kunjungan ulang; loop spin-back sederhana → tandai "loop" saja).

- [ ] **Step 4: Jalankan & pastikan lolos**

Run: `node --test skills/nano/test/layout-bpmn.test.mjs`
Expected: 6 test PASS.

- [ ] **Step 5: Commit**

```bash
git add skills/nano/scripts/layout-bpmn.mjs skills/nano/test/layout-bpmn.test.mjs skills/nano/test/fixtures/branch-cross-lane.outline.md skills/nano/test/fixtures/nested-gateway.outline.md
git commit -m "feat(nano-bpmn): layout engine auto-size + routing orthogonal"
```

---

### Task 7: Generator XML BPMN (`generate-bpmn.mjs`)

**Files:**
- Create: `skills/nano/scripts/generate-bpmn.mjs`
- Test: `skills/nano/test/generate-bpmn.test.mjs`

**Interfaces:**
- Consumes: `parseOutline`, `buildLayout`, `detectOutOfScope`, `LAYOUT` (Task 5–6).
- Produces: CLI `node scripts/generate-bpmn.mjs <outline.md> -o <out.bpmn>`. Bila `detectOutOfScope` non-kosong → tulis ke stderr & **exit 2 tanpa file** (keputusan #2: berhenti di outline). Output XML: `bpmn:definitions` (+collaboration/participant per lane, process+laneSet+lane, node bertipe `startEvent/endEvent/…/exclusiveGateway`, `sequenceFlow`), `BPMNDI` (`BPMNShape` utk tiap shape + lane; `BPMNEdge` utk tiap edge dengan label `name` + **`BPMNLabel` bounds berpusat di segmen horizontal pertama**). Nama pool participants `Process_<X>`/`Lane_<X>`/`Flow_<X>` diturunkan deterministik dari id.

- [ ] **Step 1: Tulis test yang gagal**

```javascript
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, existsSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const GEN = ['node', 'skills/nano/scripts/generate-bpmn.mjs'];

test('cli generates valid structure', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-'));
  const out = join(dir, 'o.bpmn');
  execFileSync(GEN[0], [...GEN.slice(1), 'skills/nano/test/fixtures/branch-cross-lane.outline.md', '-o', out]);
  const xml = readFileSync(out, 'utf8');
  assert.ok(xml.includes('<bpmn:definitions'));
  assert.ok(xml.includes('collaboration'));
  assert.ok(xml.includes('laneSet'));
  assert.ok(xml.includes('exclusiveGateway'));
  assert.ok(xml.includes('BPMNEdge'));
});

test('out-of-scope stops without output (exit 2)', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-'));
  const out = join(dir, 'x.bpmn');
  const bad = 'skills/nano/test/fixtures/_parallel-scope.outline.md';
  writeFileSync(bad, parseOutlineLikeWithParallel());   // helper di file test: outline valid + 1 step 'parallelGateway'
  assert.throws(() => execFileSync(GEN[0], [...GEN.slice(1), bad, '-o', out]));
  assert.ok(!existsSync(out));
});
```

- [ ] **Step 2: Jalankan & pastikan gagal**

Run: `node --test skills/nano/test/generate-bpmn.test.mjs`
Expected: FAIL.

- [ ] **Step 3: Implement**

Bangun string XML (seperti contoh `docs/bpmn/*.bpmn` — ikuti namespace & struktur di sana). Urutan elemen semantic mengikuti contoh (collaboration → process → laneSet → nodes → flows → DI). `BPMNLabel` hanya untuk edge ber-label; bounds dihitung center segmen horizontal pertama waypoint (`w=FIX 110, h=14`). Eskapasi XML pada nama node/flow.

- [ ] **Step 4: Verifikasi pipeline cross-bahasa (inti)**

Run: buat `docs/bpmn/_cv.outline.md` (isi dari `branch-cross-lane`), `node skills/nano/scripts/generate-bpmn.mjs _cv.outline.md -o docs/bpmn/_cv.bpmn`, lalu `python3 skills/nano/scripts/validate-bpmn.py docs/bpmn/_cv.outline.md docs/bpmn/_cv.bpmn; echo $?`.
Expected: validator semua PASS, exit 0 — ini membuktikan nilai geometri generator (Node) sinkron dengan validator (Python). Hapus 2 file `_cv.*` sesudahnya.

- [ ] **Step 5: Jalankan test & commit**

Run: `node --test skills/nano/test/generate-bpmn.test.mjs` → PASS.
```bash
git add skills/nano/scripts/generate-bpmn.mjs skills/nano/test/generate-bpmn.test.mjs
git commit -m "feat(nano-bpmn): generator XML BPMN + stop di out-of-scope"
```

---

### Task 8: Renderer PNG (`render-bpmn.mjs`) + viewer di-vendor

**Files:**
- Create: `skills/nano/scripts/render-bpmn.mjs`
- Create: `skills/nano/scripts/bpmn-viewer/viewer.html`
- Add (vendor, hasil unduh): `skills/nano/scripts/bpmn-viewer/bpmn-viewer.production.min.js` (+ `bpmn-js.css`)
- Test: `skills/nano/test/render-bpmn.test.mjs`

**Interfaces:**
- Produces: CLI `node scripts/render-bpmn.mjs --files <a.bpmn> [<b.bpmn>...] --out <dir>` → menulis `<dir>/viewer-input.js` (`window.BPMN_FILES = [{name, content}]`, konten via `JSON.stringify`) + membuka `file://…/bpmn-viewer/viewer.html` (playwright), screenshot tiap `.canvas-host` → `<dir>/<stem>.png`, print path. Deteksi playwright: (1) `node_modules/playwright` di cwd, (2) `~/…/App_Purnatugas/frontend/node_modules/playwright`, (3) env `PLAYWRIGHT`, (4) `npx playwright`. Bila tak ditemukan → error jelas "install playwright".
- Consumes: — (input `.bpmn` apa pun).

- [ ] **Step 1: Vendor bpmn-js dist**

Run: `mkdir -p skills/nano/scripts/bpmn-viewer && cd skills/nano/scripts/bpmn-viewer && npm pack bpmn-js --silent && tar -xzf bpmn-js-*.tgz package/dist/bpmn-viewer.production.min.js package/dist/bpmn-js.css && rm -rf bpmn-js-*.tgz package`
Verify: `ls -lh skills/nano/scripts/bpmn-viewer/bpmn-viewer.production.min.js` (≈ >1 MB).
*(Bila jaringan mati: salin dari `node_modules/bpmn-js/dist` bila ada; jika tak ada, tulis placeholder `path` kosong + viewer fallback CDN — catat di commit.)*

- [ ] **Step 2: Tulis viewer.html** — `<style>` latar putih (`#page{background:#fff} .hint{display:none}`), tiap diagram di `<div data-name=… class=canvas-host>`; `<script src="./bpmn-viewer.production.min.js">` lalu `<script src="viewer-input.js">`; utk tiap `BPMN_FILES` `new BpmnJS({container})` → `importXML(content)` → `canvas.zoom('fit-viewport')`. `onerror` pada script lokal → replace dgn CDN `https://unpkg.com/bpmn-js@latest/dist/bpmn-viewer.production.min.js` (fallback).

- [ ] **Step 3: Tulis test yang gagal**

```javascript
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

test('render-bpmn produces PNG for valid bpmn', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bpmn-render-'));
  const bpmnPath = 'skills/nano/test/fixtures/linear.bpmn';   // fixture Task 2 (DI valid)
  execFileSync('node', ['skills/nano/scripts/render-bpmn.mjs', '--files', bpmnPath, '--out', dir]);
  const png = join(dir, 'linear.png');                        // <stem>.png
  assert.ok(existsSync(png));
  assert.ok(readFileSync(png).length > 1000);
});
```

- [ ] **Step 4: Implement `render-bpmn.mjs`**

Tulis `viewer-input.js`, resolve playwright path (coba `createRequire` dari tiap lokasi; terakhir `child_process` `npx`), lauch chromium headless, buka viewer via `file://`, tunggu `.canvas-host` terisi (`waitForSelector('svg')` + timeout), screenshot tiap host → png `--out/<name>.png` (pad `deviceScaleFactor: 2` agar tajam).

- [ ] **Step 5: Jalankan & pastikan lolos**

Run: `node --test skills/nano/test/render-bpmn.test.mjs`
Expected: PASS (PNG terlahir, ukuran > 1 KB). Cek manual: buka salah satu PNG (`open`).

- [ ] **Step 6: Commit**

```bash
git add skills/nano/scripts/render-bpmn.mjs skills/nano/scripts/bpmn-viewer/
git commit -m "feat(nano-bpmn): render PNG via bpmn-js + viewer di-vendor"
```

---

### Task 9: SKILL.md + referensi format + sinkronisasi install

**Files:**
- Modify: `skills/nano/SKILL.md` (bagian BPMN di fase "Diskusi & Analisis"; tabel "Skill yang dipanggil"; daftar "Knowledge bawaan")
- Create: `skills/nano/references/bpmn-outline-format.md`
- (Tidak commit `~/.claude/skills/` — hanya `./setup.sh` menyalin)

**Interfaces:**
- Produces (dokumen): alur wajib dua tahap + deteksi scope + perintah pipeline + tabel parameter layout (sinkron dgn kode). `./setup.sh` untuk sinkron copy.

- [ ] **Step 1: Tulis `references/bpmn-outline-format.md`** — format 3 tabel (`Lanes/Steps/Flows`) + contoh lengkap `branch-cross-lane`; daftar tipe; **tabel "Parameter layout"** (13 nilai persis Global Constraints + komentar "HARUS SINKRON dgn `layout-bpmn.mjs LAYOUT` & `bpmn_lib.py TEXT_PARAMS`"); aturan auto-size & wrap; tipe "di luar auto-layout" (`parallel`, `subprocess`, `callActivity`, loop ≠ sepele) → berhenti di outline + serah manual edit Camunda; verifikasi (wajib validator PASS, cek visual user).

- [ ] **Step 2: Tulis ulang bagian BPMN di `SKILL.md`** menjadi sub-bagian baru berjudul **"BPMN — alur dua tahap (outline → generate → validasi→render)"**:
  1. **Tahap 1 — outline:** susun `.outline.md` dari bahan mentah (tabel Lanes/Steps/Flows) → tampilkan & minta konfirmasi (sekali lagi tegas: mapping lane & cabang gateway). Jangan generate sebelum disetujui.
  2. **Deteksi scope:** `node scripts/generate-bpmn.mjs` akan exit 2 bila di luar auto-layout → serahkan outline + catatan "perlu edit manual di Camunda".
  3. **Tahap 2 — pipeline:** `generate-bpmn.mjs <o> -o <b>` → `validate-bpmn.py <o> <b>` (WAJIB PASS, exit 0) → `render-bpmn.mjs --files <b> --out <dir>` → serahkan PNG.
  4. **Keterbatasan:** nano tak bisa lihat PNG (gateway text-only) → cek visual akhir milik user; kotak otomatis menyesuaikan nama (auto-size). Referensi format: `references/bpmn-outline-format.md`.
- Perbarui: hasil `docs/bpmn/*.bpmn` (+ `.png` + `.outline.md`); baris "BPMN dipublish terpisah" tetap.

- [ ] **Step 3: Update tabel skill & Knowledge bawaan** — baris BPMN di "Skill yang dipanggil nano" memperlihatkan 3 skrip; Knowledge bawaan tambah entry `references/bpmn-outline-format.md`.

- [ ] **Step 4: Sinkronkan install copy (verifikasi)**

Run: `./setup.sh` lalu `diff -q skills/nano/scripts/validate-bpmn.py ~/.claude/skills/nano/scripts/validate-bpmn.py && echo SAMA`
Expected: SAMA (dan SKILL.md ikut tersalin).

- [ ] **Step 5: Commit**

```bash
git add skills/nano/SKILL.md skills/nano/references/bpmn-outline-format.md
git commit -m "docs(nano-bpmn): alur dua tahap + format outline di SKILL & referensi"
```

---

### Task 10: Regenerasi kasus nyata + test report + handoff UAT

**Files:**
- Create: `docs/bpmn/01-menilai-rekan-v2.outline.md` · `…-v2.bpmn` · `…-v2.png`
- Create: `docs/bpmn/02-melihat-hasil-v2.outline.md` · `…-v2.bpmn` · `…-v2.png`
- Create: `docs/nano/contoh/BPMN-Quality-TestReport.md` (+ opsional `.docx` via document-skills)
- (Artefak lama `01-menilai-rekan.bpmn/png` **tidak ditimpa** — C4)

**Interfaces:**
- Consumes: pipeline 3 skrip (Task 7–8) + validator (Task 3–4) + kode `branch-cross-lane` fixture sbg referensi format.

- [ ] **Step 1: Outline-kan ulang 2 diagram lama**

Baca `docs/bpmn/01-menilai-rekan.bpmn` & `02-melihat-hasil.bpmn`; tulis `-v2.outline.md` yang **setia** menangkap lanes/steps/flows dari XML asli (bukan mengarang). Untuk 01 (<2 lane, 1 split + merge convere) pastikan format jenis gateway sesuai keputusan #3.

- [ ] **Step 2: Generate + validate + render**

Run (per diagram):
```
node skills/nano/scripts/generate-bpmn.mjs docs/bpmn/01-menilai-rekan-v2.outline.md -o docs/bpmn/01-menilai-rekan-v2.bpmn
python3 skills/nano/scripts/validate-bpmn.py docs/bpmn/01-menilai-rekan-v2.outline.md docs/bpmn/01-menilai-rekan-v2.bpmn   # → exit 0, semua PASS
node skills/nano/scripts/render-bpmn.mjs --files docs/bpmn/01-menilai-rekan-v2.bpmn --out docs/bpmn/
```
Expected: validator PASS; PNG terlahir.

- [ ] **Step 3: Tulis test report**

`docs/nano/contoh/BPMN-Quality-TestReport.md`: hasil per-rule (1–10) untuk kedua diagram + hasil render + perbandingan ringkas vs lama (tanpa diagonal, kotak tak overlap, label fit). Beri catatan "cek visual akhir oleh human — nano text-only". *(Opsional: ekspor ke .docx via document-skills bila user minta.)*

- [ ] **Step 4: Handoff UAT ke user**

Tampilkan path 2 PNG baru kepada user; **minta konfirmasi visual** (rapi & akurat vs rancangan). Bila ada koreksi alur → ubah outline, ulangi step 2 (versi baru `-v3` bila perlu), minta konfirmasi lagi. Setelah OK:

- [ ] **Step 5: Perbarui `docs/nano/state.md`** — fase, keputusan (auto-size, merger, berhenti-di-outline, vendor viewer, dst.), artefak `-v2`, hasil UAT. Lalu commit:

```bash
git add docs/bpmn/ docs/nano/contoh/BPMN-Quality-TestReport.md docs/nano/state.md
git commit -m "docs(nano-bpmn): regenerasi kasus nyata v2 + test report + state"
```
