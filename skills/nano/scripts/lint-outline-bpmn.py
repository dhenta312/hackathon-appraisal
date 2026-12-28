#!/usr/bin/env python3
# lint-outline-bpmn.py — lint anti-halu outline BPMN nano (spec 2026-12-28).
# Pemakaian: python3 lint-outline-bpmn.py <outline.md>
# Exit: 0 bersih (warn boleh ada) · 1 pelanggaran keras · 2 butuh jawaban user.
# Aturan anti-halu HANYA di sini (satu sumber kebenaran) — generator/validator
# tidak mengulanginya; penangkalnya urutan pipeline wajib di SKILL.md.
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bpmn_lib import OutlineError, TECH_TERMS, parse_outline  # noqa: E402

# Tipe langkah yang wajib bersumber (start/end dikecualikan — bukan langkah proses).
TASK_LIKE = {'task', 'usertask', 'servicetask', 'manualtask', 'businessruletask',
             'sendtask', 'receivetask', 'callactivity', 'gateway'}
# Tipe yang dieksekusi SISTEM — pemicu peringatan lane-tunggal (L7).
SYSTEM_TYPES = {'servicetask', 'sendtask', 'receivetask', 'businessruletask'}
# Kata negasi untuk pemeriksaan gateway (L6) — pertanyaan gateway idealnya positif.
NEGATIONS = ('tidak', 'belum', 'bukan', 'jangan', 'batal')


def _bernegasi(teks):
    t = (teks or '').lower()
    return any(n in t for n in NEGATIONS)


def lint(parsed, raw):
    """Kumpulkan temuan → list[(level, kode, pesan)]. level: fail|need-user|warn."""
    findings = []

    # L1 — blok "> Alur:" wajib, ringkasan naratif >= 2 kalimat.
    m = re.search(r'^>\s*Alur:\s*(\S.*)$', raw, re.MULTILINE)
    if not m:
        findings.append(('fail', 'alur-hilang',
                         'blok "> Alur: <ringkasan 2-4 kalimat>" wajib ada di atas outline'))
    else:
        kalimat = [s for s in re.split(r'[.!?]', m.group(1)) if s.strip()]
        if len(kalimat) < 2:
            findings.append(('fail', 'alur-kurang',
                             f'"Alur:" hanya {len(kalimat)} kalimat — minimal 2 kalimat naratif alur'))

    # L2 — kolom Sumber wajib ada di tabel Steps.
    if not parsed.get('has_sumber'):
        findings.append(('fail', 'kolom-sumber-hilang',
                         'tabel Steps wajib punya kolom "Sumber" — lihat references/bpmn-outline-format.md'))

    # L3/L4 — Sumber tiap langkah task/gateway.
    # Bila kolom Sumber absen (L2 sudah melapor), cek per-langkah tidak bermakna — skip.
    if parsed.get('has_sumber'):
        for s in parsed['steps']:
            tipe = (s.get('type') or '').lower()
            if tipe not in TASK_LIKE:
                continue
            sumber = (s.get('sumber') or '').strip()
            if not sumber:
                findings.append(('need-user', 'sumber-kosong',
                                 f"{s['id']}: langkah tanpa Sumber — tanyakan ke user "
                                 f"(rujukan dokumen / ASUMSI yang disetujui), jangan mengarang"))
            elif sumber.upper() == 'PERLU-KONFIRMASI':
                findings.append(('need-user', 'perlu-konfirmasi',
                                 f"{s['id']}: Sumber masih PERLU-KONFIRMASI — tanyakan ke user"))

    # L5 — istilah teknis di Nama langkah & label flow (fail).
    def _term_pertama(teks):
        for nama, pat in TECH_TERMS:
            if pat.search(teks):
                return nama
        return None

    for s in parsed['steps']:
        term = _term_pertama(s.get('name') or '')
        if term:
            findings.append(('fail', 'istilah-teknis',
                             f"{s['id']} memuat '{term}': '{s.get('name')}' — pakai bahasa proses bisnis"))
    for f in parsed['flows']:
        label = f.get('label') or ''
        term = _term_pertama(label)
        if term:
            findings.append(('fail', 'istilah-teknis',
                             f"flow {f['from']}→{f['to']} memuat '{term}': '{label}'"))

    # L6 — gateway: pertanyaan ber-negasi + cabang ber-negasi = dobel negasi (fail);
    #      negasi di pertanyaan saja = peringatan (pertanyaan idealnya positif).
    out_labels = {}
    for f in parsed['flows']:
        if f.get('label'):
            out_labels.setdefault(f['from'], []).append(f['label'])
    for g in (s for s in parsed['steps'] if (s.get('type') or '').lower() == 'gateway'):
        if not _bernegasi(g.get('name')):
            continue
        if any(_bernegasi(lbl) for lbl in out_labels.get(g['id'], [])):
            findings.append(('fail', 'dobel-negasi',
                             f"{g['id']} '{g.get('name')}': pertanyaan & cabang sama-sama ber-negasi — "
                             f"ubah pertanyaan ke bentuk positif"))
        else:
            findings.append(('warn', 'negasi-tunggal',
                             f"{g['id']} '{g.get('name')}': pertanyaan ber-negasi — "
                             f"pertimbangkan bentuk positif (mis. 'Sudah sesuai?')"))

    # L7 — langkah sistem dalam outline 1 lane (warn): aktor manusia vs sistem sebaiknya dipisah.
    ada_sistem = any((s.get('type') or '').lower() in SYSTEM_TYPES for s in parsed['steps'])
    if ada_sistem and len(parsed['lanes']) == 1:
        findings.append(('warn', 'lane-tunggal',
                         'ada langkah sistem dalam 1 lane — pertimbangkan lane terpisah '
                         'aktor manusia vs sistem'))

    return findings


def main(argv):
    if len(argv) != 2:
        print('Pemakaian: lint-outline-bpmn.py <outline.md>', file=sys.stderr)
        return 1
    try:
        with open(argv[1], encoding='utf-8') as f:
            raw = f.read()
    except OSError as e:
        print(f'Gagal membaca berkas: {e}', file=sys.stderr)
        return 1
    try:
        parsed = parse_outline(raw)
    except OutlineError as e:
        print(f'Outline tidak valid: {e}', file=sys.stderr)
        return 1

    findings = lint(parsed, raw)
    tag = {'fail': '[FAIL]', 'need-user': '[TANYA-USER]', 'warn': '[WARN]'}
    for level, kode, pesan in findings:
        print(f'{tag[level]} {kode}: {pesan}')

    need = any(f[0] == 'need-user' for f in findings)
    hard = any(f[0] == 'fail' for f in findings)
    if need:
        print('TANYA USER dulu — jangan generate sebelum semua Sumber terjawab.')
        return 2
    if hard:
        print('Perbaiki temuan di atas, lalu ulangi lint.')
        return 1
    print('OK: outline lolos lint')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
