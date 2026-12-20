/**
 * Generator Google Forms Asli v3.0 — Trainable ACV-RAG & NusantaraClaim-16K (JUTIF Protocol)
 *
 * Fitur & Tugas yang Didukung (Sinkron 1:1 dengan HUMAN_EVALUATION_RUBRIC.md v3.0):
 *   0. buatFormKalibrasiUtuhDosen() : 1 Form Pratinjau & Kalibrasi Utuh untuk Dosen Pembimbing
 *      (10 klaim Task A + 2 pasang Task B-API + 2 pasang Task B-Local + 4 artikel Task C lintas genre)
 *   1. Task A v3.0 (420 Klaim Blind: 320 Held-Out Test + 100 Audit Train):
 *      - buatFormTaskA_v3_Utuh420()     (1 Form utuh 420 klaim, 28 halaman)
 *      - buatFormTaskA_v3_Paruh1() / Paruh2() (2 Form @210 klaim)
 *      - buatFormTaskA_v3_Batch1() .. Batch7() (7 Form ringan @60 klaim, aman anti-timeout)
 *   2. Task B-API (24 Pasang Blind S3-Surgical API vs S3-Prose):
 *      - buatFormTaskB_API_Utuh24()      (1 Form utuh 24 pasang, konteks & artikel penuh tanpa terpotong)
 *      - buatFormTaskB_API_Bagian1() / Bagian2()
 *   3. Task B-Local (24 Pasang Blind Held-Out S3-Surgical-Local [mDeBERTa-v3-base] vs S3-Prose):
 *      - buatFormTaskB_Local_Utuh24()    (1 Form utuh 24 pasang, konteks identik 100%)
 *      - buatFormTaskB_Local_Bagian1() / Bagian2()
 *   4. Task C (BARU v3.0 — 48 Artikel Blind Kemurnian Sub-Genre):
 *      - buatFormTaskC_Utuh48()          (1 Form utuh 48 artikel: Tema Dominan, Sub-Tema Multi, Skor 1-5)
 *      - buatFormTaskC_Bagian1() / Bagian2()
 *
 * Cara pakai:
 *   1. Buka Google Sheet "Human Evaluation Kit v3.0 — Trainable ACV-RAG & NusantaraClaim-16K"
 *   2. Klik Ekstensi (Extensions) -> Apps Script
 *   3. Hapus isi Code.gs bawaan, tempel skrip ini, lalu Ctrl+S (Simpan)
 *   4. Pilih fungsi di dropdown atas lalu klik Run (Izinkan OAuth saat pertama kali).
 *      PENTING: Karena batas eksekusi Google Apps Script maksimal 6 menit per klik,
 *      jalankan fungsi per tugas satu per satu (mulai dari buatFormKalibrasiUtuhDosen).
 *   5. Semua link Form (Link Isi Rater, Link Edit Admin, Link Spreadsheet Jawaban)
 *      otomatis dicatat ke tab "Links_Google_Forms_v3".
 */

const SPREADSHEET_ID = "1--iO8JEaEhwDUKBF64pQYkrki08UAorXO_pVfvh0zCw";
const DOC_PANDUAN_URL = "https://docs.google.com/document/d/1PNovEQ_ELcHjVaiKqw6dS8I5YI9szrMVrDAeZlL3RmU/edit";

function _getSpreadsheet() {
  if (SPREADSHEET_ID && SPREADSHEET_ID.length > 10) {
    return SpreadsheetApp.openById(SPREADSHEET_ID);
  }
  const active = SpreadsheetApp.getActiveSpreadsheet();
  if (!active) {
    throw new Error("Spreadsheet aktif tidak ditemukan. Buka skrip dari Ekstensi -> Apps Script di Google Sheet v3.0 atau isi SPREADSHEET_ID.");
  }
  return active;
}

function _logFormLink(label, publishedUrl, editUrl, respSheetUrl) {
  const ss = _getSpreadsheet();
  let logSheet = ss.getSheetByName("Links_Google_Forms_v3");
  if (!logSheet) {
    logSheet = ss.insertSheet("Links_Google_Forms_v3");
    logSheet.appendRow(["Nama Form (v3.0)", "Link Isi Rater (Bagikan Ini)", "Link Edit (Admin)", "Link Spreadsheet Jawaban", "Dibuat Pada"]);
    logSheet.getRange("1:1").setFontWeight("bold").setBackground("#16A085").setFontColor("#FFFFFF");
  }
  logSheet.appendRow([label, publishedUrl, editUrl, respSheetUrl, new Date().toISOString()]);
}

function _createLinkedResponseSheet(form, title) {
  const respSS = SpreadsheetApp.create(title + " — Jawaban");
  form.setDestination(FormApp.DestinationType.SPREADSHEET, respSS.getId());
  return respSS.getUrl();
}

function _getSheetRows(tabName) {
  const ss = _getSpreadsheet();
  const sheet = ss.getSheetByName(tabName);
  if (!sheet) {
    throw new Error(`Tab "${tabName}" tidak ditemukan di Spreadsheet.`);
  }
  const values = sheet.getDataRange().getValues();
  if (values.length <= 1) {
    throw new Error(`Tab "${tabName}" tidak memiliki baris data.`);
  }
  return values.slice(1);
}

function _addRaterIdentity(form, isCalibration) {
  form.addTextItem()
    .setTitle(
      isCalibration
        ? "Nama & Peran Validator (contoh: Muhammad Akbar Maulana — Dosen / Protocol Validator)"
        : "Nama / Inisial Penilai (contoh: Rater-1 / Andi)"
    )
    .setRequired(true);
}

// ---------------------------------------------------------------------------
// HELPER TASK A v3.0 (Schema: eval_id, claim_text, evidence_text, ...)
// ---------------------------------------------------------------------------

function _addTaskAItemsToForm(form, subset, startNum1Based, pageSize, addPageBreakBeforeFirst) {
  const choices = ["SUPPORTED", "UNSUPPORTED", "CONTRADICTED", "CULTURAL_OVERGEN"];
  subset.forEach((r, i) => {
    if ((i === 0 && addPageBreakBeforeFirst) || (i > 0 && i % pageSize === 0)) {
      const fromNo = startNum1Based + i;
      const toNo = Math.min(startNum1Based + subset.length - 1, startNum1Based + i + pageSize - 1);
      form.addPageBreakItem().setTitle(`Task A — Halaman Klaim ${fromNo}–${toNo}`);
    }
    const evalId = String(r[0] || "").trim();      // TA3_001 (blind tanpa topic_id/genre)
    const claim = String(r[1] || "").trim();
    const evidence = String(r[2] || "").slice(0, 4000); // maks aktual 1.668 karakter -> 0% terpotong

    const q = form.addMultipleChoiceItem();
    q.setTitle(`[${evalId}] Klaim: "${claim}"`);
    q.setHelpText("BUKTI SUMBER (Dasar Penilaian Ketat):\n\n" + evidence);
    q.setChoiceValues(choices);
    q.setRequired(true);
  });
}

function _buildTaskAv3Batch(labelTitle, startIdx1Based, endIdx1Based) {
  const rows = _getSheetRows("Task_A_v3_420_Klaim");
  const actualEnd = Math.min(endIdx1Based, rows.length);
  const subset = rows.slice(startIdx1Based - 1, actualEnd);

  const title = `Evaluasi ACV-RAG v3.0 — ${labelTitle} (Klaim ${startIdx1Based}–${actualEnd} dari ${rows.length})`;
  const form = FormApp.create(title);
  form.setDescription(
    "PROTOKOL v3.0 — VALIDASI KLAIM ATOMIK 4-KELAS (BLIND):\n" +
    "1. Baca BUKTI SUMBER pada setiap butir soal (DILARANG memakai ingatan pribadi / Google).\n" +
    "2. Tentukan status KLAIM terhadap BUKTI SUMBER:\n" +
    "   • SUPPORTED: Seluruh fakta inti (entitas, angka, lokasi, sebab-akibat) didukung langsung / parafrase setia bukti.\n" +
    "   • UNSUPPORTED: Ada tambahan detail (jam, harga, lokasi, tokoh, bahan) yang TIDAK ada di bukti.\n" +
    "   • CONTRADICTED: Bertentangan langsung dengan angka, tahun, entitas, atau fakta di bukti.\n" +
    "   • CULTURAL_OVERGEN: Menggeneralisasi tradisi/kuliner ke seluruh Indonesia atau daerah/etnis lain tanpa dukungan bukti.\n" +
    "Panduan lengkap: " + DOC_PANDUAN_URL
  );
  form.setProgressBar(true);
  _addRaterIdentity(form, false);
  _addTaskAItemsToForm(form, subset, startIdx1Based, 15, false);

  const respUrl = _createLinkedResponseSheet(form, title);
  _logFormLink(title, form.getPublishedUrl(), form.getEditUrl(), respUrl);
  Logger.log(title + " => " + form.getPublishedUrl());
}

function buatFormTaskA_v3_Utuh420() { _buildTaskAv3Batch("Task A Utuh", 1, 420); }
function buatFormTaskA_v3_Paruh1()  { _buildTaskAv3Batch("Task A Paruh 1", 1, 210); }
function buatFormTaskA_v3_Paruh2()  { _buildTaskAv3Batch("Task A Paruh 2", 211, 420); }
function buatFormTaskA_v3_Batch1()  { _buildTaskAv3Batch("Task A Bagian 1", 1, 60); }
function buatFormTaskA_v3_Batch2()  { _buildTaskAv3Batch("Task A Bagian 2", 61, 120); }
function buatFormTaskA_v3_Batch3()  { _buildTaskAv3Batch("Task A Bagian 3", 121, 180); }
function buatFormTaskA_v3_Batch4()  { _buildTaskAv3Batch("Task A Bagian 4", 181, 240); }
function buatFormTaskA_v3_Batch5()  { _buildTaskAv3Batch("Task A Bagian 5", 241, 300); }
function buatFormTaskA_v3_Batch6()  { _buildTaskAv3Batch("Task A Bagian 6", 301, 360); }
function buatFormTaskA_v3_Batch7()  { _buildTaskAv3Batch("Task A Bagian 7", 361, 420); }

// ---------------------------------------------------------------------------
// HELPER TASK B (API & Local — Schema: topic_id, genre, topic, ground_truth_context, article_A, article_B)
// ---------------------------------------------------------------------------

function _addTaskBPairsToForm(form, subset, startPairNo, totalCount, prefixTag) {
  subset.forEach((r, i) => {
    const pairNo = startPairNo + i;
    const topicId = r[0];
    const genre = r[1];
    const topic = r[2];
    const ctx = String(r[3] || "").slice(0, 15000);  // maks aktual ~9.422 karakter -> 0% terpotong
    const artA = String(r[4] || "").slice(0, 8000);  // maks aktual ~5.357 karakter -> 0% terpotong
    const artB = String(r[5] || "").slice(0, 8000);

    form.addPageBreakItem().setTitle(`${prefixTag}Pasangan ${pairNo}/${totalCount} — ${topic} (${topicId} | ${genre})`);

    form.addSectionHeaderItem()
      .setTitle(`[${prefixTag}Pasangan ${pairNo}] 1. Konteks Sumber Kebenaran (${topic})`)
      .setHelpText(ctx);

    form.addSectionHeaderItem()
      .setTitle(`[${prefixTag}Pasangan ${pairNo}] 2. ARTIKEL A (Blind)`)
      .setHelpText(artA);

    form.addScaleItem().setTitle(`[${prefixTag}Pasangan ${pairNo} - Artikel A] Factual Trust (1-5)`).setBounds(1, 5).setLabels("Banyak halusinasi", "100% setia konteks").setRequired(true);
    form.addScaleItem().setTitle(`[${prefixTag}Pasangan ${pairNo} - Artikel A] Indonesian Fluency & Tone (1-5)`).setBounds(1, 5).setLabels("Kaku/terputus", "Alami siap terbit").setRequired(true);
    form.addScaleItem().setTitle(`[${prefixTag}Pasangan ${pairNo} - Artikel A] Citation Quality (1-5)`).setBounds(1, 5).setLabels("Sitasi kacau", "Sitasi presisi").setRequired(true);
    form.addMultipleChoiceItem().setTitle(`[${prefixTag}Pasangan ${pairNo} - Artikel A] Editorial Decision`).setChoiceValues(["APPROVE", "REVISE", "REJECT"]).setRequired(true);

    form.addSectionHeaderItem()
      .setTitle(`[${prefixTag}Pasangan ${pairNo}] 3. ARTIKEL B (Blind)`)
      .setHelpText(artB);

    form.addScaleItem().setTitle(`[${prefixTag}Pasangan ${pairNo} - Artikel B] Factual Trust (1-5)`).setBounds(1, 5).setLabels("Banyak halusinasi", "100% setia konteks").setRequired(true);
    form.addScaleItem().setTitle(`[${prefixTag}Pasangan ${pairNo} - Artikel B] Indonesian Fluency & Tone (1-5)`).setBounds(1, 5).setLabels("Kaku/terputus", "Alami siap terbit").setRequired(true);
    form.addScaleItem().setTitle(`[${prefixTag}Pasangan ${pairNo} - Artikel B] Citation Quality (1-5)`).setBounds(1, 5).setLabels("Sitasi kacau", "Sitasi presisi").setRequired(true);
    form.addMultipleChoiceItem().setTitle(`[${prefixTag}Pasangan ${pairNo} - Artikel B] Editorial Decision`).setChoiceValues(["APPROVE", "REVISE", "REJECT"]).setRequired(true);
  });
}

function _buildTaskBFromTab(tabName, armDesc, labelTitle, startIdx1Based, endIdx1Based) {
  const rows = _getSheetRows(tabName);
  const actualEnd = Math.min(endIdx1Based, rows.length);
  const subset = rows.slice(startIdx1Based - 1, actualEnd);

  const title = `Evaluasi ACV-RAG v3.0 — ${labelTitle} (Pasangan Blind ${startIdx1Based}–${actualEnd} dari ${rows.length})`;
  const form = FormApp.create(title);
  form.setDescription(
    `PROTOKOL v3.0 — PENILAIAN ARTIKEL BLIND A vs B (${armDesc}):\n` +
    "Bandingkan Artikel A dan Artikel B terhadap Konteks Sumber Kebenaran pada tiap halaman (skala 1=Sangat Buruk s.d. 5=Sangat Baik/Siap Terbit):\n" +
    "• Factual Trust (1-5): Konsistensi 100% terhadap konteks sumber (pada kasus kontrafaktual, ikuti konteks).\n" +
    "• Indonesian Fluency & Tone (1-5): Kelancaran bahasa Indonesia & gaya editorial.\n" +
    "• Citation Quality (1-5): Ketepatan sitasi [i] & kesesuaian Daftar Referensi.\n" +
    "• Editorial Decision: APPROVE / REVISE / REJECT.\n" +
    "Panduan lengkap: " + DOC_PANDUAN_URL
  );
  form.setProgressBar(true);
  _addRaterIdentity(form, false);
  _addTaskBPairsToForm(form, subset, startIdx1Based, rows.length, "");

  const respUrl = _createLinkedResponseSheet(form, title);
  _logFormLink(title, form.getPublishedUrl(), form.getEditUrl(), respUrl);
  Logger.log(title + " => " + form.getPublishedUrl());
}

function buatFormTaskB_API_Utuh24()      { _buildTaskBFromTab("Task_B_API_24_Pasang", "S3-Surgical API vs S3-Prose, Tersembunyi", "Task B-API Utuh", 1, 24); }
function buatFormTaskB_API_Bagian1()     { _buildTaskBFromTab("Task_B_API_24_Pasang", "S3-Surgical API vs S3-Prose, Tersembunyi", "Task B-API Bagian 1", 1, 12); }
function buatFormTaskB_API_Bagian2()     { _buildTaskBFromTab("Task_B_API_24_Pasang", "S3-Surgical API vs S3-Prose, Tersembunyi", "Task B-API Bagian 2", 13, 24); }

function buatFormTaskB_Local_Utuh24()    { _buildTaskBFromTab("Task_B_Local_24_Pasang", "Held-Out S3-Surgical-Local mDeBERTa vs S3-Prose, Tersembunyi", "Task B-Local Utuh", 1, 24); }
function buatFormTaskB_Local_Bagian1()   { _buildTaskBFromTab("Task_B_Local_24_Pasang", "Held-Out S3-Surgical-Local mDeBERTa vs S3-Prose, Tersembunyi", "Task B-Local Bagian 1", 1, 12); }
function buatFormTaskB_Local_Bagian2()   { _buildTaskBFromTab("Task_B_Local_24_Pasang", "Held-Out S3-Surgical-Local mDeBERTa vs S3-Prose, Tersembunyi", "Task B-Local Bagian 2", 13, 24); }

// ---------------------------------------------------------------------------
// HELPER TASK C (BARU v3.0 — Schema: blind_id, topic, article_body, ...)
// ---------------------------------------------------------------------------

function _addTaskCSamplesToForm(form, subset, startNum1Based, totalCount, prefixTag) {
  const genres = ["Wisata", "Kuliner", "Sejarah", "Budaya"];
  subset.forEach((r, i) => {
    const sampleNo = startNum1Based + i;
    const blindId = String(r[0] || "").trim();
    const topic = String(r[1] || "").trim();
    const body = String(r[2] || "").slice(0, 8000); // maks aktual 4.471 karakter -> 0% terpotong

    form.addPageBreakItem().setTitle(`${prefixTag}Sampel ${sampleNo}/${totalCount} — ${topic} (${blindId})`);

    form.addSectionHeaderItem()
      .setTitle(`[${blindId}] Teks Artikel untuk Diaudit (${topic})`)
      .setHelpText(body);

    form.addMultipleChoiceItem()
      .setTitle(`[${blindId}] 1. Tema Utama Paling Dominan (Pilih 1)`)
      .setHelpText("Tentukan tema mana yang paling dominan mengisi keseluruhan paragraf artikel di atas.")
      .setChoiceValues(genres)
      .setRequired(true);

    form.addCheckboxItem()
      .setTitle(`[${blindId}] 2. Sub-Tema Sekunder yang Ikut Hadir Substantif (Opsional / Multi-Pilih)`)
      .setHelpText("Centang 0 atau lebih tema pendukung lain yang muncul bermakna selain tema utama. Kosongkan jika artikel murni 1 tema.")
      .setChoiceValues(genres)
      .setRequired(false);

    form.addScaleItem()
      .setTitle(`[${blindId}] 3. Skor Kemurnian Tema Utama (1–5)`)
      .setBounds(1, 5)
      .setLabels("1 = Tema utama kalah dominan", "5 = Hampir seluruh isi fokus 1 tema")
      .setRequired(true);
  });
}

function _buildTaskCBatch(labelTitle, startIdx1Based, endIdx1Based) {
  const rows = _getSheetRows("Task_C_48_Subgenre");
  const actualEnd = Math.min(endIdx1Based, rows.length);
  const subset = rows.slice(startIdx1Based - 1, actualEnd);

  const title = `Evaluasi ACV-RAG v3.0 — ${labelTitle} (Sampel ${startIdx1Based}–${actualEnd} dari ${rows.length})`;
  const form = FormApp.create(title);
  form.setDescription(
    "PROTOKOL v3.0 (BARU) — AUDIT KEMURNIAN SUB-GENRE ARTIKEL (BLIND):\n" +
    "Label genre resmi artikel sengaja disembunyikan. Untuk tiap artikel:\n" +
    "1. Pilih 1 Tema Dominan (Wisata / Kuliner / Sejarah / Budaya).\n" +
    "2. Centang 0 atau lebih Sub-Tema Sekunder yang ikut dibahas secara substantif.\n" +
    "3. Beri Skor Kemurnian Tema (1=tercampur berat/kalah dominan s.d. 5=hampir seluruh isi murni 1 tema).\n" +
    "Panduan lengkap: " + DOC_PANDUAN_URL
  );
  form.setProgressBar(true);
  _addRaterIdentity(form, false);
  _addTaskCSamplesToForm(form, subset, startIdx1Based, rows.length, "");

  const respUrl = _createLinkedResponseSheet(form, title);
  _logFormLink(title, form.getPublishedUrl(), form.getEditUrl(), respUrl);
  Logger.log(title + " => " + form.getPublishedUrl());
}

function buatFormTaskC_Utuh48()  { _buildTaskCBatch("Task C Sub-Genre Utuh", 1, 48); }
function buatFormTaskC_Bagian1() { _buildTaskCBatch("Task C Sub-Genre Bagian 1", 1, 24); }
function buatFormTaskC_Bagian2() { _buildTaskCBatch("Task C Sub-Genre Bagian 2", 25, 48); }

// ---------------------------------------------------------------------------
// FORM PRATINJAU & KALIBRASI UTUH UNTUK DOSEN (A + B-API + B-Local + C)
// ---------------------------------------------------------------------------

function buatFormKalibrasiUtuhDosen() {
  const rowsA = _getSheetRows("Task_A_v3_420_Klaim");
  const rowsB_Api = _getSheetRows("Task_B_API_24_Pasang");
  const rowsB_Local = _getSheetRows("Task_B_Local_24_Pasang");
  const rowsC = _getSheetRows("Task_C_48_Subgenre");

  const title = "Evaluasi ACV-RAG v3.0 — Pratinjau & Kalibrasi Utuh Dosen (Task A + B-API + B-Local + C)";
  const form = FormApp.create(title);
  form.setDescription(
    "FORM PRATINJAU & KALIBRASI UTUH PROTOCOL VALIDATOR (DOSEN PEMBIMBING) — v3.0\n\n" +
    "Form tunggal ini memuat contoh representatif utuh dari seluruh komponen evaluasi manusia pasca-revisi v3.0:\n" +
    "• Bagian Task A (10 klaim pertama: TA3_001–TA3_010) — Validasi 4-Kelas Klaim Atomik.\n" +
    "• Bagian Task B-API (2 pasang pertama) — Penilaian Artikel Blind S3-Surgical (API) vs S3-Prose.\n" +
    "• Bagian Task B-Local (2 pasang pertama) — Penilaian Artikel Blind S3-Surgical-Local (mDeBERTa $0) vs S3-Prose.\n" +
    "• Bagian Task C (4 artikel lintas 4 genre: TC_01, TC_02, TC_05, TC_13) — Validasi Kemurnian Sub-Genre.\n\n" +
    "Tujuan: Memungkinkan Bapak/Ibu Dosen melihat alur lengkap instrumen validator eksternal sekaligus memvalidasi/mengkalibrasi 18 butir awal sebelum distribusi skala penuh ke rater independen kampus.\n" +
    "Panduan lengkap: " + DOC_PANDUAN_URL
  );
  form.setProgressBar(true);
  _addRaterIdentity(form, true);

  // Task A (10 klaim pertama)
  form.addPageBreakItem().setTitle("Bagian 1 dari 4 — Sampel Kalibrasi Task A (10 Klaim Atomik 4-Kelas)");
  form.addSectionHeaderItem()
    .setTitle("Petunjuk Singkat Task A (v3.0)")
    .setHelpText("Nilai klaim HANYA berdasarkan BUKTI SUMBER: SUPPORTED / UNSUPPORTED / CONTRADICTED / CULTURAL_OVERGEN.");
  _addTaskAItemsToForm(form, rowsA.slice(0, 10), 1, 10, false);

  // Task B-API (2 pasang pertama)
  _addTaskBPairsToForm(form, rowsB_Api.slice(0, 2), 1, 2, "[B-API] ");

  // Task B-Local (2 pasang pertama)
  _addTaskBPairsToForm(form, rowsB_Local.slice(0, 2), 1, 2, "[B-Local] ");

  // Task C (4 sampel mewakili 4 genre secara blind: indeks 0=TC_01, 1=TC_02, 4=TC_05, 12=TC_13)
  const taskCIndices = [0, 1, 4, 12].filter(idx => idx < rowsC.length);
  const taskCCal = taskCIndices.map(idx => rowsC[idx]);
  _addTaskCSamplesToForm(form, taskCCal, 1, taskCCal.length, "[Task C] ");

  const respUrl = _createLinkedResponseSheet(form, title);
  _logFormLink(title, form.getPublishedUrl(), form.getEditUrl(), respUrl);
  Logger.log(title + " => " + form.getPublishedUrl());
}

// ---------------------------------------------------------------------------
// PATCH HELPER: Memperbaiki #ERROR! akibat '=' Wikipedia pada Form yang sudah terbit
// ---------------------------------------------------------------------------

function _patchTaskAFormHelpText(formId) {
  const rows = _getSheetRows("Task_A_v3_420_Klaim");
  const evidenceMap = {};
  rows.forEach((r) => {
    const eid = String(r[0] || "").trim();
    if (eid) {
      evidenceMap[eid] = String(r[2] || "").slice(0, 4000);
    }
  });

  const norm = (s) => String(s || "").replace(/\r\n/g, "\n").trim();
  const form = FormApp.openById(formId);
  const items = form.getItems(FormApp.ItemType.MULTIPLE_CHOICE);
  let patched = 0;
  items.forEach((it) => {
    const title = it.getTitle();
    const m = title.match(/^\[(TA3_\d+)\]/);
    if (!m) return;
    const eid = m[1];
    const desired = "BUKTI SUMBER (Dasar Penilaian Ketat):\n\n" + (evidenceMap[eid] || "");
    const cur = it.getHelpText() || "";
    if (cur.indexOf("#ERROR!") !== -1 || norm(cur) !== norm(desired)) {
      it.asMultipleChoiceItem().setHelpText(desired);
      patched++;
    }
  });
  Logger.log(`Form ${formId}: patched ${patched} items.`);
  return patched;
}

function perbaikiBuktiErrorDiFormExisting() {
  const cCal = _patchTaskAFormHelpText("154FhWe7aeCmpHVOjXJYfrL4pyjqH5PyuobaT5RNJ_gc");
  const cUtuh = _patchTaskAFormHelpText("1x-PqA3cX7NAJjM2h58HZEcTseU4NSHurYEvr2SsEXHs");
  Logger.log(`SELESAI PATCH: Kalibrasi=${cCal} item, TaskA_Utuh=${cUtuh} item.`);
}
