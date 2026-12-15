#!/usr/bin/env python3
# generate-test-report.py — outline + results → QA TEST report (.docx).
# Deterministik: data results sama → dokumen sama. Vonis GO/NO-GO dihitung dari
# aturan severity (bukan opini): FAIL blocker/critical atau ada BLOCKED → NO-GO;
# hanya FAIL major/minor → GO dengan catatan; selainnya → GO.
# Pemakaian:
#   python3 generate-test-report.py --outline <f> --results <f> --tester "<nama>" \
#     --date YYYY-MM-DD --env-label "<teks>" --out <base>
# exit 0 sukses · 1 error input (pesan satu baris, bahasa Indonesia).
# Path screenshot di results relatif terhadap direktori file results.
import argparse
import base64
import html as html_mod
import json
import os
import subprocess
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_lib import parse_outline, OutlineError   # noqa: E402

CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

STATUS = ('PASS', 'FAIL', 'BLOCKED', 'SKIPPED')
SEVERITY = ('blocker', 'critical', 'major', 'minor')

# pill (shading fill, warna teks) — pola QA-Test-Report.docx (fill E6F4EA / teks 1E7B34)
PILL = {
    'PASS': ('E6F4EA', '1E7B34'),
    'FAIL': ('FCE8E6', 'C5221F'),
    'BLOCKED': ('FEF7E0', 'B06000'),
    'SKIPPED': ('F1F3F4', '5F6368'),
    'TEMUAN': ('FEF7E0', 'B06000'),   # DocGaps di tabel Error Scenario (pill kuning)
}
VONIS_COLOR = {'NO-GO': 'C5221F', 'GO dengan catatan': 'B06000', 'GO': '1E7B34'}
COL_W = [0.3, 1.1, 1.0, 1.0, 1.0, 0.55, 2.4]          # No|Test Case|Steps|Expected|Actual|Status|Screenshot (in)


def validate_results(parsed_outline, results, base_dir='.'):
    """Validasi results terhadap outline & skema → daftar pesan; kosong = valid."""
    msgs = []
    outline_ids = [sc['id'] for sc in parsed_outline['scenarios']]
    entries = {s.get('id'): s for s in results.get('scenarios', []) if s.get('id')}

    missing = [i for i in outline_ids if i not in entries]
    if missing:
        msgs.append(f"skenario outline tidak ada di results (run terputus?): {', '.join(missing)}")
    extra = [i for i in entries if i not in outline_ids]
    if extra:
        msgs.append(f"results berisi id yang tidak ada di outline: {', '.join(extra)}")

    for sid, s in entries.items():
        status = s.get('status')
        if status not in STATUS:
            msgs.append(f"{sid}: status '{status}' tidak dikenal — gunakan {'|'.join(STATUS)}")
            continue
        if status == 'FAIL':
            if not s.get('severity'):
                msgs.append(f"{sid}: FAIL wajib punya severity (blocker|critical|major|minor)")
            elif s['severity'] not in SEVERITY:
                msgs.append(f"{sid}: severity '{s['severity']}' tidak dikenal — gunakan {'|'.join(SEVERITY)}")
            if not s.get('langkah_reproduksi'):
                msgs.append(f"{sid}: FAIL wajib punya langkah_reproduksi")
        if status in ('BLOCKED', 'SKIPPED') and not (s.get('catatan') or '').strip():
            msgs.append(f"{sid}: status {status} wajib punya catatan (alasan)")
        if status in ('PASS', 'FAIL') and not s.get('screenshots'):
            msgs.append(f"{sid}: status {status} wajib punya minimal 1 screenshot (bukti)")
        for shot in s.get('screenshots', []):
            if not os.path.exists(os.path.join(base_dir, shot)):
                msgs.append(f"{sid}: file screenshot tidak ditemukan: {shot}")
    return msgs


def compute_verdict(results):
    """(vonis, alasan) — aturan deterministik; alasan menyebut id skenario."""
    scenarios = results.get('scenarios', [])
    fails = [s for s in scenarios if s.get('status') == 'FAIL']
    blocked = [s for s in scenarios if s.get('status') == 'BLOCKED']
    hard = [s['id'] for s in fails if s.get('severity') in ('blocker', 'critical')]
    soft = [s['id'] for s in fails if s.get('severity') in ('major', 'minor')]
    if hard:
        return 'NO-GO', f"temuan blocker/critical: {', '.join(hard)}"
    if blocked:
        return 'NO-GO', f"ada skenario diblokir: {', '.join(s['id'] for s in blocked)}"
    if soft:
        return 'GO dengan catatan', f"temuan major/minor: {', '.join(soft)}"
    return 'GO', 'semua skenario PASS'


def representative_shot(s):
    """Screenshot representatif: PASS → terakhir (kondisi akhir); FAIL → pertama (momen gagal)."""
    return s['screenshots'][-1] if s['status'] == 'PASS' else s['screenshots'][0]


def _shade(cell, fill):
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:fill'), fill)
    cell._tc.get_or_add_tcPr().append(shd)


def _pill(cell, label):
    fill, color = PILL[label]
    _shade(cell, fill)
    para = cell.paragraphs[0]
    run = para.add_run(label)
    run.font.bold = True
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor.from_string(color)


def _table(doc, headers, widths_in):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.autofit = False
    layout = OxmlElement('w:tblLayout')
    layout.set(qn('w:type'), 'fixed')
    t._tbl.tblPr.append(layout)
    for i, (h, w) in enumerate(zip(headers, widths_in)):
        for row in t.rows:
            row.cells[i].width = Inches(w)
        cell = t.rows[0].cells[i]
        run = cell.paragraphs[0].add_run(h)
        run.font.bold = True
        run.font.size = Pt(10)
    return t


def _fill_row(t, values):
    row = t.add_row()
    for i, w in enumerate(COL_W[:len(values)] if len(values) == len(COL_W) else [Inches(0).inches] * len(values)):
        row.cells[i].width = Inches(COL_W[i])
    for i, v in enumerate(values):
        if v != '':                                   # sel kosong (mis. status utk pill) tanpa run
            row.cells[i].paragraphs[0].add_run(str(v)).font.size = Pt(9)
    return row


def build_docx(outline, results, tester, date, env_label, results_dir, out_base):
    scenarios = results.get('scenarios', [])
    vonis, alasan = compute_verdict(results)
    n = lambda st: sum(1 for s in scenarios if s.get('status') == st)

    doc = Document()
    doc.sections[0].left_margin = doc.sections[0].right_margin = Inches(0.5)

    title = doc.add_paragraph()
    run = title.add_run(f"QA TEST — {results.get('sistem', '')} {results.get('versi', '')}".strip())
    run.font.bold = True
    run.font.size = Pt(16)

    v = doc.add_paragraph()
    vr = v.add_run(f"VONIS: {vonis} — {alasan}")
    vr.font.bold = True
    vr.font.size = Pt(12)
    vr.font.color.rgb = RGBColor.from_string(VONIS_COLOR[vonis])

    meta = doc.add_table(rows=5, cols=2)
    meta.style = 'Table Grid'
    for i, (label, value) in enumerate([
        ('Tester', tester), ('Testing Date', date), ('Environment', env_label),
        ('Scenario', f"{results.get('sistem', '')} {results.get('versi', '')}".strip()),
        ('Description', f"{len(scenarios)} skenario: {n('PASS')} PASS, {n('FAIL')} FAIL, "
                        f"{n('BLOCKED')} BLOCKED, {n('SKIPPED')} SKIPPED"),
    ]):
        meta.rows[i].cells[0].width = Inches(1.3)
        meta.rows[i].cells[1].width = Inches(6.0)
        r = meta.rows[i].cells[0].paragraphs[0].add_run(label)
        r.font.bold = True
        meta.rows[i].cells[1].paragraphs[0].add_run(value).font.size = Pt(10)
    meta.rows[0].cells  # (no-op: jaga struktur meta tetap tabel pertama)

    # Expected per skenario dari outline (hasil bersama outline & results)
    expected_of = {}
    for sc in outline['scenarios']:
        expected_of[sc['id']] = ' | '.join(st['expected'] for st in sc['langkah'] if st['expected'])

    header = ['No', 'Test Case', 'Steps', 'Expected Result', 'Actual Result', 'Status', 'Screenshot']

    doc.add_paragraph().add_run('Success Scenario').bold = True
    succ = _table(doc, header, COL_W)
    no = 0
    for s in scenarios:
        if s.get('status') != 'PASS':
            continue
        no += 1
        row = _fill_row(succ, [no, f"{s['id']} — {s.get('nama', '')}",
                               ' → '.join(s.get('langkah_dijalankan', [])),
                               expected_of.get(s['id'], ''), s.get('hasil_aktual', ''), '', ''])
        _pill(row.cells[5], 'PASS')
        row.cells[6].paragraphs[0].add_run().add_picture(
            os.path.join(results_dir, representative_shot(s)), width=Inches(2.4))

    doc.add_paragraph().add_run('Error Scenario').bold = True
    err = _table(doc, header, COL_W)
    no = 0
    for s in scenarios:
        if s.get('status') not in ('FAIL', 'BLOCKED'):
            continue
        no += 1
        steps = ' → '.join(s.get('langkah_reproduksi', [])) or (s.get('catatan') or '')
        status = 'FAIL' if s.get('status') == 'FAIL' else 'BLOCKED'
        sev = f" [{s.get('severity')}]" if s.get('severity') else ''
        row = _fill_row(err, [no, f"{s['id']}{sev} — {s.get('nama', '')}", steps,
                              expected_of.get(s['id'], ''), s.get('hasil_aktual', ''), '', ''])
        _pill(row.cells[5], status)
        if s.get('screenshots'):
            row.cells[6].paragraphs[0].add_run().add_picture(
                os.path.join(results_dir, representative_shot(s)), width=Inches(2.4))
        else:
            row.cells[6].paragraphs[0].add_run('—').font.size = Pt(9)
    for gap in outline.get('docgaps', []):
        no += 1
        row = _fill_row(err, [no, f"DocGap — {gap.get('dampak', '')}", '—',
                              gap.get('dokumen', ''), gap.get('kenyataan', ''), '', '—'])
        _pill(row.cells[5], 'TEMUAN')

    skipped = [s for s in scenarios if s.get('status') == 'SKIPPED']
    if skipped:
        doc.add_paragraph().add_run('Tidak Diuji (SKIPPED)').bold = True
        sk = _table(doc, ['No', 'Test Case', 'Alasan'], [0.4, 3.0, 4.3])
        for i, s in enumerate(skipped, 1):
            row = sk.add_row()
            for c, w in zip(row.cells, (0.4, 3.0, 4.3)):
                c.width = Inches(w)
            for j, v in enumerate([i, f"{s['id']} — {s.get('nama', '')}", s.get('catatan', '')]):
                row.cells[j].paragraphs[0].add_run(str(v)).font.size = Pt(9)

    out = f"{out_base}.docx"
    doc.save(out)
    return out, vonis, alasan


def _img_b64(path):
    with open(path, 'rb') as f:
        return 'data:image/png;base64,' + base64.b64encode(f.read()).decode()


def build_html(outline, results, tester, date, env_label, results_dir):
    """HTML self-contained (CSS print + gambar base64) — sumber PDF via Chrome headless."""
    esc = lambda s: html_mod.escape(str(s))
    scenarios = results.get('scenarios', [])
    vonis, alasan = compute_verdict(results)
    n = lambda st: sum(1 for s in scenarios if s.get('status') == st)
    expected_of = {sc['id']: ' | '.join(st['expected'] for st in sc['langkah'] if st['expected'])
                   for sc in outline['scenarios']}

    def pill(label):
        fill, color = PILL[label]
        return (f'<span class="pill" style="background:#{fill};color:#{color}">{esc(label)}</span>')

    def img(path):
        if not path:
            return '—'
        return f'<img src="{_img_b64(os.path.join(results_dir, path))}" width="220">'

    def rows(items):
        out = []
        for i, s in enumerate(items, 1):
            rep = representative_shot(s) if s.get('screenshots') else None
            out.append(
                f'<tr><td>{i}</td><td>{esc(f"{s["id"]} — {s.get("nama", "")}")}</td>'
                f'<td>{esc(" → ".join(s.get("langkah_dijalankan", [])))}</td>'
                f'<td>{esc(expected_of.get(s["id"], ""))}</td>'
                f'<td>{esc(s.get("hasil_aktual", ""))}</td>'
                f'<td>{pill(s["status"])}</td><td>{img(rep)}</td></tr>')
        return ''.join(out)

    err_rows = []
    no = 0
    for s in scenarios:
        if s.get('status') not in ('FAIL', 'BLOCKED'):
            continue
        no += 1
        sev = f" [{s.get('severity')}]" if s.get('severity') else ''
        rep = representative_shot(s) if s.get('screenshots') else None
        err_rows.append(
            f'<tr><td>{no}</td><td>{esc(f"{s["id"]}{sev} — {s.get("nama", "")}")}</td>'
            f'<td>{esc(" → ".join(s.get("langkah_reproduksi", [])) or s.get("catatan") or "")}</td>'
            f'<td>{esc(expected_of.get(s["id"], ""))}</td>'
            f'<td>{esc(s.get("hasil_aktual", ""))}</td>'
            f'<td>{pill(s["status"])}</td><td>{img(rep)}</td></tr>')
    for gap in outline.get('docgaps', []):
        no += 1
        err_rows.append(
            f'<tr><td>{no}</td><td>{esc(f"DocGap — {gap.get("dampak", "")}")}</td><td>—</td>'
            f'<td>{esc(gap.get("dokumen", ""))}</td><td>{esc(gap.get("kenyataan", ""))}</td>'
            f'<td>{pill("TEMUAN")}</td><td>—</td></tr>')

    skipped = [s for s in scenarios if s.get('status') == 'SKIPPED']
    sk_html = ''
    if skipped:
        rows_sk = ''.join(
            f'<tr><td>{i}</td><td>{esc(f"{s["id"]} — {s.get("nama", "")}")}</td>'
            f'<td>{esc(s.get("catatan", ""))}</td></tr>'
            for i, s in enumerate(skipped, 1))
        sk_html = (f'<h2>Tidak Diuji (SKIPPED)</h2><table><tr><th>No</th><th>Test Case</th>'
                   f'<th>Alasan</th></tr>{rows_sk}</table>')

    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 12mm }}
body {{ font-family: -apple-system, 'Segoe UI', sans-serif; font-size: 11px; color: #202124 }}
h1 {{ font-size: 18px; margin: 0 0 4px }} h2 {{ font-size: 13px; margin: 14px 0 4px }}
.verdict {{ font-size: 13px; font-weight: 700; color: #{VONIS_COLOR[vonis]} }}
table {{ border-collapse: collapse; width: 100%; margin: 4px 0 }}
th, td {{ border: 1px solid #dadce0; padding: 4px 6px; text-align: left; vertical-align: top }}
th {{ background: #e8f0fe }}
.pill {{ padding: 1px 8px; border-radius: 8px; font-weight: 700; white-space: nowrap }}
img {{ display: block }}
</style></head><body>
<h1>QA TEST — {esc(results.get('sistem', ''))} {esc(results.get('versi', ''))}</h1>
<p class="verdict">VONIS: {esc(vonis)} — {esc(alasan)}</p>
<table>
<tr><th>Tester</th><td>{esc(tester)}</td></tr>
<tr><th>Testing Date</th><td>{esc(date)}</td></tr>
<tr><th>Environment</th><td>{esc(env_label)}</td></tr>
<tr><th>Scenario</th><td>{esc(f"{results.get('sistem', '')} {results.get('versi', '')}".strip())}</td></tr>
<tr><th>Description</th><td>{esc(f"{len(scenarios)} skenario: {n('PASS')} PASS, {n('FAIL')} FAIL, {n('BLOCKED')} BLOCKED, {n('SKIPPED')} SKIPPED")}</td></tr>
</table>
<h2>Success Scenario</h2>
<table><tr><th>No</th><th>Test Case</th><th>Steps</th><th>Expected Result</th><th>Actual Result</th><th>Status</th><th>Screenshot</th></tr>
{rows([s for s in scenarios if s.get('status') == 'PASS'])}</table>
<h2>Error Scenario</h2>
<table><tr><th>No</th><th>Test Case</th><th>Steps</th><th>Expected Result</th><th>Actual Result</th><th>Status</th><th>Screenshot</th></tr>
{''.join(err_rows)}</table>
{sk_html}
</body></html>"""


def render_pdf(html_path, pdf_path, chrome=None):
    """Render HTML → PDF via Chrome headless. (ok, pesan) — pesan satu baris bila gagal."""
    chrome = chrome or CHROME                             # baca attr modul saat panggil (dapat di-patch)
    if not os.path.exists(chrome):
        return False, f"Chrome tidak ditemukan di {chrome} — pasang Chrome atau pakai .docx/.html"
    try:
        r = subprocess.run(
            [chrome, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
             '--virtual-time-budget=5000', f'--print-to-pdf={pdf_path}',
             'file://' + os.path.abspath(html_path)],
            capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return False, 'render PDF timeout (Chrome tidak merespons 120s)'
    if not os.path.exists(pdf_path):
        line = (r.stderr or r.stdout or 'tanpa keluaran').strip().splitlines()
        return False, f"render PDF gagal: {line[-1] if line else 'tanpa pesan Chrome'}"
    return True, ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--outline', required=True)
    ap.add_argument('--results', required=True)
    ap.add_argument('--tester', required=True)
    ap.add_argument('--date', required=True)
    ap.add_argument('--env-label', required=True)
    ap.add_argument('--out', required=True, help='nama dasar output (tanpa ekstensi)')
    ap.add_argument('--pdf', action='store_true', help='juga tulis .html + render .pdf via Chrome headless')
    args = ap.parse_args()

    try:
        outline = parse_outline(args.outline)
    except OutlineError as e:
        print(f"outline tidak valid: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"outline tidak bisa dibaca: {e.strerror or e}", file=sys.stderr)
        return 1

    try:
        with open(args.results, encoding='utf-8') as f:
            results = json.load(f)
    except OSError as e:
        print(f"results tidak bisa dibaca: {e.strerror or e}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as e:
        print(f"results bukan JSON valid: {e}", file=sys.stderr)
        return 1

    msgs = validate_results(outline, results, os.path.dirname(os.path.abspath(args.results)))
    if msgs:
        print('results ditolak:')
        for m in msgs:
            print(f'- {m}')
        return 1

    out, vonis, alasan = build_docx(outline, results, args.tester, args.date, args.env_label,
                                    os.path.dirname(os.path.abspath(args.results)), args.out)
    extras = ''
    if args.pdf:
        results_dir = os.path.dirname(os.path.abspath(args.results))
        html_path = f"{args.out}.html"
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(build_html(outline, results, args.tester, args.date, args.env_label, results_dir))
        extras += f" + {html_path}"
        ok, msg = render_pdf(html_path, f"{args.out}.pdf")
        if ok:
            extras += f" + {args.out}.pdf"
        else:
            print(f"render PDF gagal: {msg} (docx & html tetap tertulis)", file=sys.stderr)
            return 1
    print(f"OK {out}{extras} — vonis: {vonis} ({alasan})")
    return 0


if __name__ == '__main__':
    sys.exit(main())
