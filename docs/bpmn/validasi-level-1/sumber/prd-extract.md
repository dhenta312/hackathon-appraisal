# PRD — Validasi Level 1 (Verifikasi Prodi)
Proyek: Admin Prodi — Sistem PAK (Penetapan Angka Kredit) Dosen Dokumen: Product Requirements Document — Menu Validasi Level 1 Versi: 1.0 (dibalikkan dari implementasi yang sudah berjalan) Tanggal: 2026-12-04 Sumber: kode implementasi (frontend/src/app/pages/{dashboard,verifikasi,penyusunan-pak}, backend/app/Http/Controllers/{ValidasiController,DosenController,PiaController}) + memori proyek docs/nano/state.md. Tanpa dokumen/notulensi acuan.
Menu ini adalah tahap pertama dari validasi berjenjang: memverifikasi usulan PAK yang berstatus diajukan di tingkat prodi, mencakup data diri (termasuk bidang ilmu) dan seluruh kegiatan angka kredit. Level 2 (fakultas) & Level 3 (SDM universitas) didokumentasikan terpisah; PRD alur lain: docs/PRD-Pengajuan-AK.md (dosen), docs/PRD.md (reviewer).
## 1. Ringkasan Eksekutif
Setelah dosen mengajukan usulan (status diajukan), operator prodi memverifikasinya lewat menu Validasi Level 1: memastikan PIA dosen sudah dinilai (prasyarat — lihat §13), memeriksa & menyesuaikan bidang ilmu, menilai setiap kegiatan angka kredit (Layak / Tidak layak + catatan), memberi verdict data diri (Sesuai / Tidak sesuai), lalu menyimpan validasi secara sekali simpul (satu tombol, satu konfirmasi).
Simpanan verdict prodi memindahkan usulan ke status prodi_selesai — masuk antrian Level 2 (fakultas). Seluruh alur sudah dibangun dan teruji (suite backend 94/94).
## 2. Latar Belakang & Masalah
Usulan yang diajukan dosen tidak bisa langsung dinaikkan ke fakultas: butuh pemeriksaan di tingkat prodi yang paling paham konteks dosen —
1. 
2. 
3. 
4. 
PIA belum tentu selesai — usulan baru boleh divalidasi bila PIA dosen sudah dinilai.
Bidang ilmu perlu diverifikasi — data profil bisa perlu penyesuaian (daftar bidang + catatan) sebelum naik tingkat.
Butir kegiatan perlu dinilai satu per satu — AK yang diusulkan harus diperiksa kelayakannya per kegiatan, dengan catatan bila tidak layak.
Tanpa jejak status, fakultas tidak tahu usulan mana yang sudah selesai divalidasi prodi.
## 3. Tujuan & Ukuran Keberhasilan
Tujuan:
- 
- 
- 
Operator prodi memverifikasi usulan diajukan secara menyeluruh (data diri + semua kegiatan) dalam satu alur terpandu.
Usulan tervalidasi prodi otomatis berpindah status & muncul di antrian Level 2.
Keputusan dan catatan per kegiatan tersimpan dan terbaca oleh level di atasnya.
Ukuran keberhasilan (usulan kriteria — perlu konfirmasi stakeholder):
- 
- 
- 
Tidak ada usulan yang bisa divalidasi prodi sebelum PIA selesai dinilai.
Tombol «Simpan validasi» tidak bisa aktif sebelum data diri lengkap DAN seluruh kegiatan dinilai.
Setelah simpan, status usulan menjadi prodi_selesai dan barisnya tetap terlihat di dashboard dengan keterangan «Proses validasi oleh fakultas».
## 4. Pengguna & Peran
|  |  |
|  |  |
|  |  |
|  |  |
Peran
Keterangan
Operator prodi (validator Level 1)
Menilai PIA (menu terpisah), memverifikasi bidang ilmu & kegiatan, menyimpan verdict. Sistem versi ini tanpa login — menu ditampilkan langsung di sidebar.
Dosen
Subyek usulan; tidak berinteraksi dengan menu ini.
Fakultas / SDM Univ
Penerima hasil (Level 2/3 — dokumen terpisah); membaca hasil prodi secara read-only.
## 5. Ruang Lingkup
Di dalam scope (in-scope, sudah dibangun):
- 
- 
- 
- 
- 
Dashboard Validasi Level 1 (/prodi): kartu statistik, filter status/kelompok, pencarian, paginasi standar PILAR, pengurutan khusus, aksi ke halaman verifikasi.
Prasyarat PIA: penilaian PIA per dosen (CRUD, status diajukan/selesai + hasil + tanggal + catatan) yang menjadi penentu kesiapan usulan.
Halaman Verifikasi (/detail/:id/verifikasi) dengan 2 tab:
- 
- 
Data Diri: verifikasi & penyesuaian bidang ilmu + verdict hasil validasi.
Validasi Kegiatan: penilaian per kegiatan (Layak/Tidak layak + catatan), termasuk aksi massal, ditampilkan dalam komponen penyusunan PAK (AK Konversi/Integrasi).
Simpan validasi dosen (modal konfirmasi) + transisi status diajukan → prodi_selesai.
Simpan validasi per kegiatan (baris validasis polimorfik).
Di luar scope (out-of-scope):
- 
- 
- 
- 
Validasi Level 2 (fakultas: konfirmasi + pernyataan + surat pengantar) & Level 3 (SDM univ) — dokumen terpisah.
Plotting & penilaian reviewer (docs/PRD.md).
Login/otorisasi peran sungguhan.
Penurunan status (validasi tidak pernah memundurkan status — does not regress).
## 6. Alur Pengguna
1. 
2. 
3. 
4. 
5. 
6. 
Operator membuka menu Validasi Level 1 (/prodi).
Dashboard menampilkan daftar usulan. Baris teratas: diajukan dengan keterangan «PIA sudah dinilai» — siap divalidasi. diajukan dengan «PIA dalam penilaian»/«PIA belum dinilai» menyusul di bawahnya, lalu yang sudah prodi_selesai («Proses validasi oleh fakultas»).
Bila PIA belum selesai: operator menilai PIA dosen terlebih dahulu (fitur PIA).
Operator membuka Verifikasi usulan:
- 
- 
Tab Data Diri: pilih status bidang ilmu — Sesuai (tersimpan langsung) atau Disesuaikan (edit daftar bidang ilmu + catatan, lalu simpan); pilih hasil validasi Sesuai / Tidak sesuai (catatan wajib bila Tidak).
Tab Validasi Kegiatan: nilai setiap kegiatan Layak / Tidak layak (catatan wajib bila Tidak layak); tersedia penilaian massal; indikator kelengkapan menyala saat semua kegiatan dinilai.
Klik Simpan validasi (aktif hanya bila Data Diri lengkap + semua kegiatan dinilai) → modal konfirmasi «Apakah Anda yakin?» → Ya, simpan.
Sistem menyimpan verdict dosen + seluruh verdict kegiatan → status usulan menjadi prodi_selesai → toast sukses → kembali ke dashboard.
## 7. Kebutuhan Fungsional
Semua butir sudah diimplementasi (✅) kecuali yang ditandai ⏳.
- 
- 
- 
- 
- 
- 
- 
- 
- 
- 
- 
- 
- 
- 
FR-1 ✅ — Dashboard Level 1: statistik (Semua / Diajukan / Selesai), filter status & kelompok, pencarian klien, paginasi standar (dropdown 10/25/50/100 + navigasi halaman).
FR-2 ✅ — Pengurutan baris (keputusan user 2026-12-02): (1) diajukan + «PIA sudah dinilai» — aksi Level 1 tersedia; (2) diajukan PIA belum/dalam penilaian; (3) prodi_selesai; (4) sisanya mengikuti urutan API. Grup dijaga stabil.
FR-3 ✅ — Label keterangan status per baris: «PIA sudah dinilai» / «PIA dalam penilaian» / «PIA belum dinilai» / «Proses validasi oleh fakultas» / «Menunggu surat pengantar fakultas» / «Proses validasi oleh SDM universitas» / «Proses Plotting reviewer».
FR-4 ✅ — PIA per dosen: daftar + simpan (status diajukan/selesai, hasil, tanggal, catatan) sebagai prasyarat validasi Level 1.
FR-5 ✅ — Halaman Verifikasi 2 tab (Data Diri · Validasi Kegiatan) dalam satu alur; draf isian bertahan saat pindah tab (draft service per dosen+level).
FR-6 ✅ — Bidang ilmu: radio Sesuai (tersimpan langsung, membersihkan penyesuaian lama) / Disesuaikan (edit daftar bidang + catatan → simpan); hasil tersimpan pada baris validasi prodi (bidang_ilmu_status/list/catatan).
FR-7 ✅ — Verdict data diri: Sesuai / Tidak sesuai; catatan wajib bila Tidak.
FR-8 ✅ — Validasi kegiatan: per kegiatan Layak / Tidak layak (+ catatan wajib bila Tidak layak), penilaian massal, hasil prodi tersimpan per kegiatan (polimorfik) dan ditampilkan read-only di level 2/3.
FR-9 ✅ — Gerbang simpan: Data Diri lengkap DAN semua kegiatan dinilai; petunjuk alasan tombol mati (incompleteHint); modal konfirmasi «Apakah Anda yakin?» sebelum simpan.
FR-10 ✅ — Simpan verdict dosen (tingkat=prodi) memindahkan status diajukan → prodi_selesai; tidak pernah memundurkan status yang lebih maju.
FR-11 ✅ — Validasi kegiatan tidak mengubah status dosen (hanya verdict dosen yang memindahkan).
FR-12 ✅ — Hasil validasi & bidang ilmu prodi terbaca read-only oleh Level 2/3.
FR-13 ⏳ — Login/otorisasi peran validator sungguhan.
FR-14 ⏳ — Notifikasi ke dosen/fakultas saat verdict prodi tersimpan.
## 8. Model Data (ringkas)
|  |  |
|  |  |
|  |  |
|  |  |
|  |  |
|  |  |
Tabel/kolom
Peran
dosens.status
Fase alur usulan: draf → diajukan → prodi_selesai → siap_surat → fakultas_selesai → sdm_selesai.
validasis (polimorfik)
tingkat (prodi/fakultas/sdm_univ) × validatable (Dosen/Kegiatan): hasil (sesuai/tidak untuk dosen; layak/tidak_layak untuk kegiatan), catatan (default «Tidak ada catatan»; wajib pada hasil negatif — digate frontend).
validasis.bidang_ilmu_*
status (sesuai/disesuaikan), list (JSON daftar bidang hasil penyesuaian), catatan — pada baris tingkat prodi.
pias
dosen_id, status (diajukan/selesai), hasil, tanggal, catatan — prasyarat validasi.
kegiatans
Butir usulan (hasil materialisasi ajukan) yang dinilai per baris.
## 9. Aturan Bisnis
- 
- 
- 
- 
- 
- 
- 
- 
BR-1 — Prasyarat PIA: usulan diajukan baru siap divalidasi Level 1 bila PIA dosen berstatus selesai («PIA sudah dinilai»); dashboard mengurutkannya paling atas.
BR-2 — Satu simpul simpan: verdict dosen + seluruh verdict kegiatan divalidasi kelengkapannya di frontend; tombol simpan hanya aktif saat semua tuntas (Data Diri + semua kegiatan).
BR-3 — Catatan wajib pada hasil negatif: Tidak sesuai (data diri) dan Tidak layak (kegiatan) menuntut catatan; bila kosong, sistem menyimpan default «Tidak ada catatan» hanya untuk hasil positif.
BR-4 — Transisi satu arah & terjaga: simpan tingkat=prodi pada dosen hanya berlaku bila status masih diajukan → prodi_selesai; validasi tidak pernah memundurkan status (does not regress — teruji).
BR-5 — Validasi kegiatan tidak memindahkan status: baris kegiatan hanya menyimpan verdict; hanya verdict dosen yang menggerakkan alur.
BR-6 — Bidang ilmu wajib di Level 1: operator harus memilih Sesuai atau Disesuaikan sebelum Data Diri dianggap lengkap (Level 2 tidak mensyaratkan — membaca hasil Level 1).
BR-7 — Kebenaran tunggal per (tingkat, objek): simpan ulang memakai updateOrCreate — satu baris validasi per kombinasi tingkat+objek, idempoten.
BR-8 — Hasil prodi bersifat sumber untuk level atas: fakultas/SDM membaca verdict & bidang ilmu prodi secara read-only.
## 10. API (REST, prefix /api/v1)
|  |  |
|  |  |
|  |  |
|  |  |
|  |  |
|  |  |
|  |  |
Endpoint
Fungsi
GET /dosens
Daftar dosen + keterangan (label status/PIA) — bahan dashboard.
GET/POST/PUT/DELETE /dosens/{dosen}/pia
CRUD PIA (prasyarat).
POST /dosens/{dosen}/bidang-ilmu
Simpan status/daftar/catatan bidang ilmu.
GET /validasis?tingkat=&validatable_type=&validatable_id=
Baca hasil validasi tersimpan.
POST /validasis
Simpan verdict (dosen → transisi status; kegiatan → verdict baris).
PUT /validasis/{id} · DELETE /validasis/{id}
Koreksi / hapus validasi.
(Detail payload/respons pada FSD/SPEC.)
## 11. Validasi Input
- 
- 
- 
- 
hasil dosen: sesuai | tidak; hasil kegiatan: layak | tidak_layak.
Catatan: opsional untuk hasil positif (auto «Tidak ada catatan»); di-gate wajib di frontend untuk hasil negatif.
tingkat ∈ {prodi, fakultas, sdm_univ}; validatable_type ∈ {dosen, kegiatan}.
Bidang ilmu: status sesuai/disesuaikan; bila disesuaikan, daftar + catatan ikut tersimpan.
## 12. Kebutuhan Non-Fungsional
- 
- 
- 
- 
UI memakai PILAR Design System UII (dropdown/dialog/toast PILAR; tanpa confirm() native; modal konfirmasi khusus «Apakah Anda yakin?»).
Draf isian verifikasi bertahan saat pindah tab (draft service per dosen+level).
Bfcache: dashboard me-refetch saat halaman dipulihkan (pageshow) agar status tidak basi.
SQLite (dev); suite backend 94/94 termasuk kasus transisi status & non-regresi.
## 13. Asumsi
- 
- 
- 
PIA adalah penilaian internal prodi terhadap dosen yang menjadi prasyarat — istilah & prosesnya mengikuti implementasi yang ada; dokumen resmi belum ada (perlu konfirmasi kepanjangan & proses resminya — PRD menandai sebagai pertanyaan terbuka).
Urutan baris dashboard (PIA selesai dulu atas) adalah keputusan user 2026-12-02.
Satu validator prodi tanpa pembagian hak akses (versi tanpa login).
## 14. Kriteria Penerimaan (status uji)
- 
- 
- 
ValidasiTest: simpan validasi dosen prodi memajukan status; tidak memundurkan status lebih maju; validasi kegiatan tidak memindahkan status.
Dashboard mengurutkan «PIA sudah dinilai» paling atas (uji visual CDP 2026-12-02).
Verifikasi visual Level 1 (/detail/21/verifikasi): pendidikan 1, prestasi 7, dakwah 7 kegiatan tampil dari data asli.
## 15. Roadmap Tersisa (menu ini)
1. 
2. 
3. 
Login & otorisasi peran validator (FR-13).
Notifikasi hasil validasi ke dosen/fakultas (FR-14).
Aksi koreksi/undo verdict prodi yang sudah tersimpan (kini lewat PUT/DELETE API saja).
## 16. Pertanyaan Terbuka
1. 
2. 
3. 
Kepanjangan & proses resmi PIA — perlu dikonfirmasi (asumsi: prasyarat penilaian prodi).
Apakah verdict Tidak sesuai/Tidak layak perlu alur perbaikan dosen (revisi usulan) — saat ini tidak ada alur revisi.
Batas kewenangan prodi vs fakultas terhadap catatan kegiatan (fakultas hanya membaca?).
## 17. Glosarium
- 
- 
- 
- 
- 
PIA — penilaian prodi atas dosen (prasyarat validasi; istilah sistem).
Verdict dosen — baris validasis tingkat prodi untuk objek dosen (Sesuai/Tidak sesuai).
Verdict kegiatan — baris validasis tingkat prodi untuk objek kegiatan (Layak/Tidak layak).
Bidang ilmu — daftar bidang keilmuan dosen pada profil; dapat disesuaikan validator.
prodi_selesai — status «verifikasi prodi tuntas; menunggu fakultas».
## 18. Lampiran
- 
- 
Dokumen terkait: docs/PRD-Pengajuan-AK.md · docs/PRD.md (reviewer) · docs/nano/state.md.
Status alur lengkap: dosens.status — draf → diajukan → prodi_selesai → siap_surat → fakultas_selesai → sdm_selesai.
