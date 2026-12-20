# Panduan Protokol Evaluasi Manusia v3.0 (*Campus Raters & Dosen Pembimbing Validator/Adjudicator*)

Dokumen ini disinkronkan penuh dengan **Protokol v3.0 (*NusantaraClaim-16K*, *Trainable ACV-RAG*, & *JUTIF Manuscript*)** dan disiapkan untuk peninjauan **Dosen Pembimbing (*Protocol Validator & Adjudicator*)** serta distribusi kepada **2–3 penilai independen kampus (*non-co-author*)**.  
*(Prinsip Etika Mutlak: **0% data manusia difabrikasi oleh AI**. Seluruh kunci jawaban `*_key.json` disimpan luring/privat dan **tidak** dibuka kepada rater.)*

* **Google Docs Panduan v3.0:** [Panduan Protokol Evaluasi Manusia v3.0](https://docs.google.com/document/d/1PNovEQ_ELcHjVaiKqw6dS8I5YI9szrMVrDAeZlL3RmU/edit)
* **Google Sheets Kit v3.0:** [Human Evaluation Kit v3.0 — Trainable ACV-RAG & NusantaraClaim-16K](https://docs.google.com/spreadsheets/d/1--iO8JEaEhwDUKBF64pQYkrki08UAorXO_pVfvh0zCw/edit)

### Tautan Google Forms v3.0 Siap Pakai
1. **Pratinjau & Kalibrasi Utuh Dosen (18 Butir A+B+C):** [Form Isi](https://docs.google.com/forms/d/e/1FAIpQLSdsQwURIRz64TEdD20nMld1ZSkH-ewKYP2iL9U7GRHlMf7jrg/viewform) | [Edit](https://docs.google.com/forms/d/154FhWe7aeCmpHVOjXJYfrL4pyjqH5PyuobaT5RNJ_gc/edit) | [Sheet Jawaban](https://docs.google.com/spreadsheets/d/1gIlf0ZGzb5IwfiXJMnbhWHkWCZAu8uDjGCg5BDc4E5U/edit)
2. **Task A Utuh (`420` Klaim Blind):** [Form Isi](https://docs.google.com/forms/d/e/1FAIpQLSfgqXWodygriEPVD6FciIHyDAb7YKSwv0ViNocC6gD0JKHchA/viewform) | [Edit](https://docs.google.com/forms/d/1x-PqA3cX7NAJjM2h58HZEcTseU4NSHurYEvr2SsEXHs/edit) | [Sheet Jawaban](https://docs.google.com/spreadsheets/d/1jewpVchVAtLpRH4Ll9ULdflcGi1wMG2wB8cJDqcENa4/edit)
3. **Task B-API Utuh (`24` Pasang Blind):** [Form Isi](https://docs.google.com/forms/d/e/1FAIpQLScqIlozhz78fKG5vEcc_ZmFwR4bV0cq6wYILVekzLSlrjY8MA/viewform) | [Edit](https://docs.google.com/forms/d/1syI_GqZeH7BeWgwxturyUYhPr__yv8gp8z1EpTUGDbs/edit) | [Sheet Jawaban](https://docs.google.com/spreadsheets/d/1Tk0DSlcxvE7viCPmmaD317HKgQ6BsSCndgf7o9r5jbE/edit)
4. **Task B-Local Utuh (`24` Pasang Held-Out):** [Form Isi](https://docs.google.com/forms/d/e/1FAIpQLSdeg_FAELTk4ROQDACIDqekXfhRmF1Doc6WKczdhtVI_-S22A/viewform) | [Edit](https://docs.google.com/forms/d/1xGfbbJ7JwhmFb8kqBoPpnTrs3U4pM7-27oYnDlKuUU0/edit) | [Sheet Jawaban](https://docs.google.com/spreadsheets/d/1QFfoxSRIxhzaYFxDr2fvtyWbc8oRd_KiVCdDawcXTPs/edit)
5. **Task C Utuh (`48` Artikel Sub-Genre Blind):** [Form Isi](https://docs.google.com/forms/d/e/1FAIpQLSeobQw31sp5G-BSurWZpGlFGUDalNYjOOvhjvQKhPYL0lP_5Q/viewform) | [Edit](https://docs.google.com/forms/d/1oehW9ed1uj9v2KV3qM1MEBtCOToM2KOs8t7p_13Q6zA/edit) | [Sheet Jawaban](https://docs.google.com/spreadsheets/d/15C8ttDd60BW-nhHjQ9zNswTPetC9zFIXgohDQDnG5T0/edit)

---

## Ringkasan Paket Berkas (`research/results/`)

1. **Task A v3.0 — Validasi Klaim Atomik 4-Kelas (`human_eval_taskA_gold_test.csv`):** **`420` klaim *blind* (`TA3_001`–`TA3_420`)** terdiri atas `320` sampel seimbang *held-out test* (`4 × 80` per kelas) + `100` sampel audit *label noise* data `train` `NusantaraClaim-16K`.
2. **Task B-API — Artikel *Blind* A vs B (`human_eval_blind_sheet.csv`):** **`24` pasang artikel terstratifikasi** (`S3-Surgical` [Checker API] vs `S3-Prose`, kunci di `human_eval_key.json`).
3. **Task B-Local — Artikel *Blind* A vs B pada Topik *Held-Out* (`human_eval_taskB_local_sheet.csv`):** **`24` pasang artikel terstratifikasi** (`6` per genre; `100%` konteks bukti identik; membandingkan **`S3-Surgical-Local` [`mDeBERTa-v3-base`, `$0` Checker API]** vs `S3-Prose`, kunci di `human_eval_taskB_local_key.json`).
4. **Task C — Validasi Kemurnian Sub-Genre (`human_eval_taskC_subgenre.csv`):** **`48` artikel *blind* (`TC_01`–`TC_48`, `12` per genre)** tanpa label genre resmi untuk mengkalibrasi audit `genre_purity_audit.py`.

---

## Tugas A (v3.0) — *Claim-Level Grounding* (`420` Klaim)

Untuk setiap baris pada `human_eval_taskA_gold_test.csv` (atau Google Form Task A v3.0), baca **1 klaim (`claim_text`)** lalu cocokkan ketat terhadap **bukti sumber (`evidence_text`)**, dan pilih tepat 1 dari 4 label berikut:

| Label | Definisi Operasional |
| :--- | :--- |
| **`SUPPORTED`** | Seluruh fakta inti pada klaim (entitas, angka, lokasi, sebab-akibat) didukung langsung atau merupakan parafrase setia dari `evidence_text`. |
| **`UNSUPPORTED`** | Klaim menyisipkan detail tambahan (jam, harga, asal daerah, bahan, tokoh) yang **tidak terdapat** di `evidence_text` (meskipun mungkin benar di pengetahuan umum). |
| **`CONTRADICTED`** | Klaim **bertentangan langsung** dengan angka, tahun, lokasi, entitas, atau fakta di `evidence_text`. |
| **`CULTURAL_OVERGEN`** | Klaim melakukan **generalisasi budaya/kuliner/tradisi Nusantara secara berlebihan** (mis. mengklaim tradisi lokal satu daerah/etnis sebagai tradisi seragam Indonesia atau provinsi lain tanpa dukungan bukti). |

* **Kaidah Ketat:** Penilaian **WAJIB** hanya bertumpu pada `evidence_text` yang disediakan (**bukan** ingatan pribadi atau pencarian Google). Identitas topik, split `train`/`test`, dan label model sengaja disembunyikan (`blind`).

---

## Tugas B (API & Local) — *Blind Article Pairwise Quality* (`24` + `24` Pasang)

Bandingkan `article_A` dan `article_B` secara *blind* terhadap `ground_truth_context`, menggunakan skala Likert **1–5** (`1` = sangat buruk, `5` = sangat baik/siap terbit):

1. **`Factual Trust` (1–5):** Sejauh mana isi artikel konsisten 100% dengan `ground_truth_context` dan bebas klaim meragukan. *(Pada sampel kontrafaktual, ketaatan terhadap konteks sumber lebih diutamakan daripada memori pribadi.)*
2. **`Indonesian Fluency & Editorial Tone` (1–5):** Kelancaran bahasa Indonesia, kealamian alur naratif, dan keterbacaan gaya editorial.
3. **`Citation Quality` (1–5):** Ketepatan sitasi `[i]` di dalam teks serta kesesuaian daftar `Sumber Referensi`.
4. **`Editorial Decision`:** Pilih **`APPROVE`**, **`REVISE`**, atau **`REJECT`**.

---

## Tugas C (BARU v3.0) — *Blind Sub-Genre Purity Validation* (`48` Artikel)

Untuk setiap artikel `TC_01`–`TC_48` (label genre resmi disembunyikan), baca keseluruhan teks artikel lalu berikan 3 penilaian:

1. **`Tema Dominan` (`primary_theme` — Pilih 1):** `Wisata`, `Kuliner`, `Sejarah`, atau `Budaya`.
2. **`Sub-Tema Sekunder` (`secondary_themes` — Multi-Pilih Opsional):** Centang 0 atau lebih tema pendukung (`Wisata`, `Kuliner`, `Sejarah`, `Budaya`) yang ikut dibahas secara substantif selain tema dominan; kosongkan bila artikel fokus murni pada 1 tema.
3. **`Skor Kemurnian Tema Utama` (`theme_purity_1to5`, Skala 1–5):**
   * `5` = Hampir seluruh isi fokus pada 1 tema utama.
   * `3` = Campuran berimbang lintas 2 tema (mis. wisata & sejarah sama kuat).
   * `1` = Tema utama kalah dominan dibanding sub-tema lain.

---

## Peran Dosen Pembimbing (*Protocol Validator & Adjudicator*) & Pengolahan Statistik

1. **Pratinjau & Kalibrasi Awal:** Meninjau **Google Form Pratinjau & Kalibrasi Utuh Dosen** (`10` klaim pertama Task A + `2` pasang pertama Task B-API + `2` pasang pertama Task B-Local + `4` sampel lintas genre Task C) sebelum distribusi massal ke penilai kampus.
2. **Adjudikasi (*Tie-Breaker*):** Memutuskan label emas pada butir yang terjadi ketidaksepakatan antar-rater independen.
3. **Perhitungan Reliabilitas (*Target* $\kappa \ge 0{,}70$):** Setelah hasil Google Forms diunduh/diisi ke lembar evaluasi, jalankan:
   ```bash
   .\venv\Scripts\python.exe src/evaluation/statistical_analysis.py --human-irr --v3
   ```
