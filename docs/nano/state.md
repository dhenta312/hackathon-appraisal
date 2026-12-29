# nano — Catatan Kerja

> Diperbarui otomatis oleh nano di akhir tiap sesi. Jangan dihapus — ini "memori"
> antar-sesi yang membuat nano tahu "kita lanjut dari mana".

## Status saat ini

- **Fase:** fitur baru skill nano — **pengujian berbasis skenario (pre-release)** —
  **selesai & sudah ter-merge ke `main` + ter-push ke origin** (merge commit `75aac7c`,
  2026-12-15; branch `feat/nano-scenario-test` & worktree sudah dihapus). Toolchain
  (parser/driver/generator) + 68 test Python & 27 Node hijau + pilot end-to-end app
  penilaian (vonis **NO-GO**: 2 temuan app nyata — lihat arsip 2026-12-15).
  Tidak ada pekerjaan menggantung.
- **Terakhir diperbarui:** 2026-12-29

## Yang sudah selesai

- **2026-12-29** — **Anti-halu BPMN nano: gerbang persetujuan + lint outline (selesai,
  pilot LOLOS, branch `worktree-feat+nano-bpmn-antihalu`)** — laporan user: generate BPMN
  sering "halu". Bukti: bedah Confluence "BPMN — Validasi Level 1" (nano vs revisi user
  vs PRD) → 5 pola kesalahan. Spec: `docs/superpowers/specs/2026-12-28-nano-bpmn-antihalu-design.md`
  (user pilih C = gerbang keras + outline anti-halu) → plan
  `docs/superpowers/plans/2026-12-28-nano-bpmn-antihalu.md` (9 task TDD, eksekusi native).
  - **Gerbang**: generator exit 3 tanpa baris `> Disetujui user:` valid; tolak `oleh: nano`
    (self-approval) & tanggal invalid/masa depan. Keputusan user: langkah inti tanpa
    sumber → **berhenti & bertanya**; `Sumber` boleh dari PRD/FSD atau langsung user.
  - **Lint** `lint-outline-bpmn.py` (exit 0/1/2; 2 = tanya user): blok `> Alur:` wajib,
    kolom `Sumber` wajib, istilah teknis (`TECH_TERMS`) & gateway dobel negasi ditolak,
    negasi tunggal & lane-tunggal = peringatan.
  - **Layout engine baru**: porta cabang tersebar (pertama atas, terakhir bawah), koridor
    bawah unik, gutter antar-kolom dua-pass, `labelRect` dari layout, gap otomatis melebar
    untuk label lebar (`gapBoost`), semua vertikal via allocator (`allocMid`/`allocAt`/
    `allocSpan`). Validator kini **12 aturan** (+11 garis tumpang tindih, +12 label
    menabrak shape/garis flow lain).
  - **Pilot Validasi Level 1** (`docs/bpmn/validasi-level-1/`): outline -v2 disetujui
    user (nama persetujuan "Dosen A" atas pilihan user); vonis v2 & v3 TIDAK LOLOS
    (garis/label timpa — perbaikan engine 2 putaran); **v4 LOLOS**; v5 = regenerate
    engine final (perbaikan regresi kanal jog hasil review akhir). Bukti: `pilot-bukti.md`
    (termasuk kutipan verbatim jawaban user).
  - **Deferred (dari review akhir)**: rule 12 belum cek label-vs-label & label-vs-header
    lane; `has_sumber` diset saat baris data (tabel kosong → pesan kurang tepat);
    `checkApproval` ambil baris persetujuan pertama; test overlap menulis tmp di root;
    dukungan 2-loop dalam satu diagram (penyebab pilot dipecah 2 diagram).
  - Suite akhir: Python 90/90 · Node 37/37. Review akhir (reviewer segar): "With fixes"
    → 2 Important diperbaiki (regresi kanal jog + state.md), minor di-ledger.

- **2026-12-20** — 🏆 **Tim "Avenger" juara 3 Hackathon BSI UII 2026** — project yang
  dilombakan: **nano** (repo ini). Kronologi: pengerjaan 9–15 Nov 2026 · presentasi
  16 Nov 2026 · pengumuman di BSI Day, 17 Des 2026. Tagline lomba: "faster, smarter,
  safer, governed" — selaras dengan nilai nano. Website: https://bsi.uii.ac.id/hackathon26
  · Konsep nano dipublikasikan di Confluence AT halaman `1390477313`.

- **2026-12-15** — **Pengujian berbasis skenario (release gate) di skill nano** —
  brainstorming → desain (`docs/superpowers/specs/2026-12-15-nano-scenario-test-design.md`)
  → plan (`docs/superpowers/plans/2026-12-15-nano-scenario-test.md`) → eksekusi native
  6 task di worktree `feat/nano-scenario-test`:
  - **Toolchain** (`skills/nano/`): `references/test-scenario-outline-format.md` +
    `scripts/test_lib.py` (parser/validator outline + CLI) + `scripts/test-driver.mjs`
    (browser driver teks-only via Chrome CDP persisten; goto/click/fill/select/dump/
    probe/press/snapshot/shot/storage/wait/url/console/close) + `scripts/generate_test_report.py`
    (QA TEST docx+html+pdf, vonis GO/NO-GO deterministik). Semua tersinkron `~/.claude`
    via `./setup.sh`.
  - **Pilot app penilaian** (`docs/testing/penilaian/v1/`): 8 skenario disetujui user →
    eksekusi → **5 PASS, S07 FAIL major (API 500 alih-alih 401 + bocor stack trace saat
    APP_DEBUG=true), S08 FAIL critical (seluruh klik di /settings mati — terverifikasi
    2 browser)** → report QA TEST vonis **NO-GO** (docx/html/pdf + 19 screenshot).
    Temuan untuk developer app: (a) middleware Authenticate memanggil route('login') yang
    tidak ada; (b) /settings tidak responsif klik (dugaan binding/elemen penutup event).
  - **Pelajaran toolchain:** Chrome yang diluncurkan shell dengan jendela tak fokus →
    tab oklusi membuang input CDP diam-diam (false positive "tombol mati") — driver kini
    `bringToFront()` saat koneksi; `has-text` gagal pada teks gabungan tanpa spasi
    ("2Soft Skill") — pakai fragmen unik + `>> nth=`; `has-text("Simpan")` juga cocok
    "Simpan draf" — cakupkan selector ke `app-stepper-button-set`.

## Yang sudah selesai (arsip)

- **2026-12-12** — **Perbaikan skill nano (BPMN) selesai & ter-merge ke `main`**
  (commit `2cd9c1c`; branch `feat/nano-bpmn-quality` & `fix/nano-bpmn-minors` dihapus).

- **2026-12-12** — **Eksplorasi Camunda (informasional — tanpa deliverable)**: user
  paham-kenal Camunda; eksplisit bilang "cuma mau cari tahu dulu". Fakta yang
  terverifikasi (WebFetch docs resmi + GitHub):
  - Camunda = platform **eksekusi** proses BPMN (bukan AI, bukan alat membuat BPMN).
    Camunda 7 nearing EOL; Camunda 8 = Zeebe + Operate/Tasklist/Modeler +
    agentic orchestration (Camunda mengorkestrasi AI agent DI DALAM proses — arah
    kebalikan dari "AI membuat BPMN").
  - MCP: **resmi hanya Docs MCP server** (`https://camunda-docs.mcp.kapa.ai`, tool
    `search_camunda_knowledge_sources`, add: `claude mcp add --transport http camunda-docs https://camunda-docs.mcp.kapa.ai`).
    **Tidak ada MCP resmi untuk operasi platform** (deploy/query) — yang ada komunitas
    (mis. `lepoco/mcp-camunda` ⭐16, untuk Camunda 7 CE). Tandai "tidak ada MCP resmi
    platform" sebagai *perlu konfirmasi ulang* (ekosistem bergerak cepat).
  - Konsep kolaborasi nano+Camunda (belum dibangun): nano desain/generate/validasi
    BPMN → deploy via REST/Zeebe API → Camunda validasi eksekusi + jalankan →
    iterasi baca model+data dari Camunda. Gap: pola out-of-scope nano tetap edit
    manual di Modeler; validasi nano (struktur) ≠ validasi Camunda (executability).
- **2026-12-07** — **Perbaikan menyeluruh kualitas BPMN nano** (sasaran: skill itu
  sendiri, feedback reviewer "tidak rapi & tidak akurat"):
  - **Akar masalah diverifikasi:** koordinat DI ditulis manual oleh model (diagonal,
    overlap, label meluber) + pembuatan satu lempar tanpa konfirmasi alur.
  - **Toolchain baru self-contained** di `skills/nano/` (repo = sumber resmi; disalin
    ke `~/.claude/skills/` via `./setup.sh`): parser outline (Node+Python), layout
    engine deterministik (grid, lane baris, routing ortogonal, auto-size kotak),
    generator XML BPMN, validator 10 aturan (Python stdlib), renderer PNG (bpmn-js
    18.33.1 di-vendor + Playwright).
  - **Alur wajib dua tahap** di SKILL.md: outline (`.outline.md` tabel Lanes/Steps/
    Flows) → **konfirmasi user** → generate → validate (WAJIB 10/10 PASS) → render
    → cek visual user. Out-of-scope (parallel/subprocess/callActivity/siklus kompleks)
    → generator exit 2 tanpa file, berhenti di outline + arahan edit manual Camunda.
  - **Test:** Python 27/27 OK · Node 15/15 OK · pipeline cross-bahasa (generate Node →
    validate Python) 10/10 PASS.
  - **Regenerasi kasus nyata `-v2`** (artefak v1 tidak ditimpa): `01-menilai-rekan-v2`
    & `02-melihat-hasil-v2` (outline setia dari XML asli → validator 10/10 PASS → PNG
    3120×2200). Test report: `docs/nano/contoh/BPMN-Quality-TestReport.md`.
  - **UAT user 2026-12-07:** hasil visual diterima ("sudah lumayan rapi").
  - Desain: `docs/superpowers/specs/2026-12-07-nano-bpmn-quality-design.md` · Plan:
    `docs/superpowers/plans/2026-12-07-nano-bpmn-quality.md`.

- **2026-11-23** — **Panduan integrasi tim dipublish ke Confluence** (permintaan user untuk
  onboarding anggota tim): *"Panduan Penggunaan Claude Code & Skill nano"* di space **AT
  (Avengers Team)**, di bawah parent **Project** (`1079738369`).
  Halaman: `https://bsi-uii.atlassian.net/wiki/spaces/AT/pages/1424097282`.
  Isi: apa itu Claude Code & nano · pasang Claude Code & login · prasyarat (wajib/opsional
  tabel) · pasang nano (clone → `./setup.sh` → restart → verifikasi → `hai nano`) · mulai
  proyek baru (salin `state.md`) · tiga pekerjaan nano + contoh percakapan · fitur penting ·
  update · troubleshooting · tips. Format `atlas_doc_format`, full-width. Terverifikasi:
  9×H2, 11×H3, 4 tabel, ter-render normal (bukan JSON).

- **2026-11-23** — **Panduan integrasi tim dipublish ke Confluence** (permintaan user untuk
  onboarding anggota tim): *"Panduan Penggunaan Claude Code & Skill nano"* di space **AT
  (Avengers Team)**, di bawah parent **Project** (`1079738369`).
  Halaman: `https://bsi-uii.atlassian.net/wiki/spaces/AT/pages/1424097282`.
  Isi: apa itu Claude Code & nano · pasang Claude Code & login · prasyarat (wajib/opsional
  tabel) · pasang nano (clone → `./setup.sh` → restart → verifikasi → `hai nano`) · mulai
  proyek baru (salin `state.md`) · tiga pekerjaan nano + contoh percakapan · fitur penting ·
  update · troubleshooting · tips. Format `atlas_doc_format`, full-width. Terverifikasi:
  9×H2, 11×H3, 4 tabel, ter-render normal (bukan JSON).

- **2026-11-23** — **Contoh user manual dari template** dibuat:
  `docs/nano/contoh/Manual-Penilaian-Kinerja-Penilai-v1.0.docx` (1.9 MB, 4 screenshot asli,
  84 paragraf). Sistem: Platform Penilaian Kinerja (repo demo ini), user: **Penilai / Rekan Sejawat**.
  - Mengikuti template: cover biru `#093697` + alamat/IT support + salam; Overview + garis besar
    alur; 3 Heading 1 (Masuk · Membuka Form · Mengisi dan Mengirim) + H2 Penutup; tiap bagian
    diawali "Berikut langkah-langkah…", langkah bernomor, catatan *italic*, diakhiri
    "… telah selesai."; screenshot + caption; penutup + salam.
  - Heading terverifikasi: H1 24pt bold `#093697` highlight kuning · H2 18pt bold `#093697`.
  - Screenshot diambil dari app asli (Chrome CDP, backend port 8002 + frontend port 4300 —
    port 4200 milik proyek lain `App_Purnatugas`, tidak disentuh). Server uji sudah dimatikan.
  - Catatan: `soffice` tidak ada → render visual hanya via Quick Look (`qlmanage`); kotak kecil
    `□` di preview Quick Look adalah artefak render paragraf kosong, **bukan** isi dokumen.
  - **PDF versi kirim** dibuat 2026-11-23: `Manual-Penilaian-Kinerja-Penilai-v1.0.pdf` (6 halaman,
    ~2,4 MB). Karena LibreOffice/Word/pandoc tidak ada, PDF di-render via **docx → HTML → Chrome
    headless `--print-to-pdf`** (bukan engine Word). `.docx` tetap sumber utama; PDF meniru
    struktur/warna/style template. Diverifikasi via pypdf + `pdftoppm` (6 halaman, 4 screenshot,
    tanpa tanda `*` literal). Jika butuh PDF persis hasil Word → pasang LibreOffice.
  - Perbaikan 2026-11-23: penanda `**bold**`/`*italic*` diproses (tidak tampil literal); langkah
    alur Overview di-bold; screenshot 6in proporsional.
  - **Perbaikan cover 2026-11-23 (permintaan user):** cover kini punya **logo UII** (inline 3.0in,
    atas, tengah) + **grafik latar dekoratif** biru-kuning **melayang di belakang teks** (anchor
    `behindDoc`, 8.51×4.73in, dari halaman V≈6.3in) — sesuai template. Asset disimpan di skill:
    `templates/cover-logo.png` & `templates/cover-bg.png`, terdokumentasi di
    `references/user-manual-guidance.md` bagian A.
    Generator PDF diperbarui: pisahkan gambar inline vs anchor, tata per halaman, hormati
    perataan paragraf (center), dan render background sebagai `cover-bg` absolut di bawah.


## Yang sedang berjalan

- (kosong)

## Pertanyaan terbuka (perlu konfirmasi)

- (kosong)

## Keputusan yang sudah disepakati

- **2026-12-07** — **Keputusan kualitas BPMN (disetujui user + ruling eksekusi):**
  - Sasaran perbaikan = **skill nano itu sendiri**; pekerjaan di **repo `skills/nano/`**
    (bukan salinan `~/.claude` langsung), sinkron via `./setup.sh`.
  - Pendekatan: **layout engine deterministik + alur dua tahap + validator otomatis**
    (A1+B1+C1); koordinat bukan lagi tebakan model.
  - **Label panjang → kotak menyesuaikan nama** (auto-size, target ≤ 2 baris); nama
    tidak perlu dipendekkan.
  - **Gateway merger (converging) didukung** — validator membedakan split (≥2 keluar,
    wajib berlabel) vs converging (≥2 masuk, bebas label).
  - **Pola out-of-scope → berhenti di outline** (parallel/inclusive gateway,
    subprocess/callActivity, siklus kompleks): tidak digenerate setengah jadi; loop
    spin-back sederhana tetap didukung.
  - **Viewer bpmn-js di-vendor** ke `scripts/bpmn-viewer/` (offline); fallback CDN.
  - **`render-bpmn.mjs` lama di skill `generating-confluence-docs` tidak disentuh**.
  - **Versi berpasangan** outline+bpmn+png (`-v2`, `-v3`…), artefak lama tak ditimpa.
  - Ruling eksekusi: `LAYOUT` tinggal di `bpmn-lib.mjs` (layout-bpmn re-export);
    baseline geometri test = fixture `geometry-ok` (linear = salinan diagram lama yang
    memang cacat, dipakai test struktur); rule 8 hanya cek node pihak ketiga (bukan
    bounds lane); rule 10 hanya tipe task (label gateway/event dirender di luar kotak);
    `detectOutOfScope` hanya pola blocking.

- **2026-11-23** — **Skill nano (fase Dokumentasi / user manual) diperbarui menyeluruh** dengan
  pelajaran sesi ini. SKILL.md kini punya sub-bagian: **"Cover: logo + grafik latar"**,
  **"Render PDF (bila LibreOffice/Word tidak ada)"**, dan **"Verifikasi"**. Ditambahkan pula
  **contoh kerja self-contained** di skill: `references/user-manual-example/`
  (`scripts/build-user-manual.py` + `docx2html.py` + `render-pdf.sh` + `assets/` docx&pdf +
  `README.md`, skrip sudah ber-argumen `--out`/`--shots`/`--logo`/`--bg`). Aset cover
  `templates/cover-logo.png` & `cover-bg.png`. Diuji end-to-end: hasil docx 2,0 MB, PDF 6 hal,
  cover ber-logo+latar identik. Semua terdokumentasi di daftar **Knowledge bawaan** SKILL.md.

- **2026-11-23** — **User manual WAJIB pakai template `.docx` resmi BSI UII**, bukan buat baru.
  - Sumber: Confluence UX *User Manual Guidance* (page `150405155`). Token Confluence
    diperbarui 2026-11-23 (token lama ditolak 403).
  - Halaman guidance **tidak punya lampiran `.docx`** — template aslinya **Google Doc**
    (`12aduIlpSj0sFMo9QDvmjMH9R2HcWYAwi-NEY-wlR7EU`). Sudah di-export ke `.docx` dan disimpan
    di skill: `~/.claude/skills/nano/templates/user-manual-template.docx` (12.9 MB, 31 gambar,
    106 paragraf, style Heading 1–4).
  - Instruksi detail diekstrak dari **komentar** Google Doc → ditulis ke
    `~/.claude/skills/nano/references/user-manual-guidance.md`.
  - **SKILL.md diperbarui:** sub-bagian "User manual — WAJIB pakai template BSI UII" di fase
    Dokumentasi (prosedur + aturan heading/screenshot/penutup), tabel skill, dan daftar
    Knowledge bawaan.
  - Ringkasan aturan: satu manual per user; bahasa jelas & formal (`di tempat`, `silakan`);
    numbering heading **manual** (H1 24pt highlight kuning, H2/H3 biru `#093697` bold, H4 hitam
    bold); tiap step diakhiri kalimat "… telah selesai."; screenshot width 7.4 in + anotasi;
    format nama file `Manual [sistem]: [fitur dan versi] - [user: fitur utama]`.


- **2026-11-20** — Skill komunitas **Karpathy rules** (`forrestchang/andrej-karpathy-skills`)
  **tidak dipasang**: rule-nya tumpang-tindih dengan superpowers + system prompt, dan
  berpotensi bentrok dengan alur wajib nano (Simplicity First vs menu/tawaran fase nano).
- **2026-11-20** — **Document Skills resmi Anthropic dipasang** via plugin
  (`anthropics/skills` → `document-skills@anthropic-agent-skills`, scope user).
  Skill tersedia: `docx`, `xlsx`, `pptx`, `pdf` (+ bonus: `doc-coauthoring`,
  `frontend-design`, `theme-factory`, `webapp-testing`, dll.).
  Dependensi Python terpasang di `~/.local`: `python-docx`, `openpyxl`, `python-pptx`,
  `pypdf`, `pdfplumber`, `reportlab`.
  - **Rencana:** dipakai di fase **Dokumentasi** nano (test report + user manual dalam
    Word/Excel/PDF); opsional ekspor PRD/FSD ke Word.
  - **Sudah diuji 2026-11-20** — 4/4 format lolos:
    - `docx`: 10.9 KB, 3 tabel, pill warna (fill `E6F4EA`/teks `1E7B34`) terverifikasi via python-docx.
    - `xlsx`: openpyxl, header styled + freeze panes OK.
    - `pptx`: 1 slide 13.33×7.5 in, 10 shape OK.
    - `pdf`: reportlab → pypdf/pdfplumber baca balik OK; render visual via pdftoppm terverifikasi.
    - **Best practice terkonfirmasi:** docx butuh `columnWidths` tabel + `width` per cell (DXA), shading `CLEAR`; pptx pakai `slide_layouts[6]` blank. Prefix `pdf2image` output dir harus dibuat dulu.
  - **Keterbatasan lingkungan (bukan bug skill):** `soffice` tidak terpasang → render visual docx/pptx via PDF tidak bisa; npm `docx` tidak ter-bundle → install manual di dir kerja; `pandoc` tidak ada (dipakai untuk baca docx, jarang perlu).
  - Overlap yang perlu diatur: `pptx` (Anthropic) vs `editing-powerpoint-with-python` (lokal).
  - Bukti uji: `docs/nano/contoh/` (QA-Test-Report.docx, Lampiran-Test-Cases.xlsx, Slide-Uji-Coba.pptx, Ringkasan-Uji.pdf, page-1.jpg).
  - **Skill nano diperbarui** (`~/.claude/skills/nano/SKILL.md`): tawarkan format dokumen
    (Word/Excel/PowerPoint/PDF/Markdown) di fase **Dokumentasi**, pada **sesi terkait
    dokumen**, dan opsi ekspor PRD/FSD ke Word/PDF; tabel skill + catatan dependensi
    document-skills ditambahkan.
  - **Tawaran Confluence tetap wajib** — format dokumen (Word/Excel/PPT/PDF) dan publish
    Confluence adalah dua tawaran terpisah; tawaran document-skills tidak boleh
    menggantikan/menggeser tawaran Confluence (ditegaskan di checklist #4 & fase Dokumentasi).

- **2026-12-07 (lanjutan)** — **11 deferred minors dari final review dirapikan semua**
  (branch `fix/nano-bpmn-minors`): cap auto-size tepat 240 · dead-code rule-2 dihapus
  (split tanpa label sisi outline tetap tertangkap) · rule 5 kini cek nama & tipe node
  + tolak flow duplikat · participant (pool) kini punya DI shape — frame pool dirender &
  siap edit lanjutan Camunda · `bpmn.css` duplikat dihapus · renderer memberi pesan
  RENDER GAGAL terbaca (tanpa timeout mentah) · generator tipe tak dikenal & id prefiks
  internal → pesan satu baris · `fileURLToPath` · test negatif rule 4 & auto-size ekstrem ·
  CDN fallback di-pin 18.33.1 (sinkron dist) · parser (py+js) dukung escape `\|`.
  Suite: Python 35/35 · Node 25/25. Kedua `-v2` di-regenerate (frame pool ikut) →
  10/10 PASS. Deferred minors: habis.
