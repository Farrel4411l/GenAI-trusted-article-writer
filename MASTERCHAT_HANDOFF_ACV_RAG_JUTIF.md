# MASTERCHAT HANDOFF — Trainable ACV-RAG, `NusantaraClaim-16K`, & JUTIF Manuscript (`cobapenelitianpart3`)

> **Tanggal Handoff:** 20 Desember 2026  
> **Branch Terkait:** `research` di repositori `C:\Users\Farrel\Documents\cobapenelitianpart3`  
> **Tujuan Dokumen:** Menjadi *single source of truth* agar AI agent yang menangani riset **ACV-RAG / `NusantaraClaim-16K` / JUTIF** (`cobapenelitianpart3`) tetap sinkron 100% atas seluruh perubahan, tautan Google Workspace *live*, revisi manuskrip, serta temuan audit integritas dataset yang sebelumnya sempat dikerjakan dari sesi chat `cobapenelitianpart4` (17–20 Desember 2026).

### Prompt Singkat untuk Ditempel ke Agent `cobapenelitianpart3`
```text
Baca file C:\Users\Farrel\Documents\cobapenelitianpart3\MASTERCHAT_HANDOFF_ACV_RAG_JUTIF.md secara penuh sebelum melakukan perubahan apa pun. Seluruh Google Forms v3.0, pembaruan manuskrip JUTIF (50 referensi IEEE + Figure 1–3 + layout Section 2), serta hasil audit integritas NusantaraClaim-16K sudah dirangkum di sana. Prioritaskan memeriksa 4 temuan audit dataset pada Bagian 3 dan tunggu hasil pengisian Google Form pengecek eksternal sebelum menambahkan klaim validasi eksternal ke Introduction.
```

---

## Bagian 1 — Google Workspace Human Evaluation Kit v3.0 (Sudah *Live* & Terverifikasi `0` `#ERROR!`)

Seluruh instrumen evaluasi manusia v3.0 sudah aktif, sinkron dengan `research/HUMAN_EVALUATION_RUBRIC.md`, dan telah dibersihkan dari bug formula Google Sheets (`0` `#ERROR!`):

- **Google Docs Panduan v3.0:** https://docs.google.com/document/d/1PNovEQ_ELcHjVaiKqw6dS8I5YI9szrMVrDAeZlL3RmU/edit
- **Google Sheets Kit v3.0:** https://docs.google.com/spreadsheets/d/1--iO8JEaEhwDUKBF64pQYkrki08UAorXO_pVfvh0zCw/edit (6 tab, `0` `#ERROR!`, `0/420` ketidakcocokan paritas terhadap `research/results/human_eval_taskA_gold_test.csv`)
- **Google Apps Script Project ID:** `16UG8EUfecNfOxr8irf50nCDl21rRZKK5U-aj5zidxUeXkEXRE2bH5tPS` (kode sumber tersinkron di `research/results/generate_google_forms.gs`, termasuk helper patch `perbaikiBuktiErrorDiFormExisting()`)

### Daftar Lengkap 5 Google Forms v3.0 (*Live*)

| No. | Nama Form | Link Isi Rater (`/viewform`) | Link Edit Admin | Link Spreadsheet Jawaban |
|---:|---|---|---|---|
| 1 | **Pratinjau & Kalibrasi Utuh Dosen (18 Butir A+B+C)** | https://docs.google.com/forms/d/e/1FAIpQLSdsQwURIRz64TEdD20nMld1ZSkH-ewKYP2iL9U7GRHlMf7jrg/viewform | https://docs.google.com/forms/d/154FhWe7aeCmpHVOjXJYfrL4pyjqH5PyuobaT5RNJ_gc/edit | https://docs.google.com/spreadsheets/d/1gIlf0ZGzb5IwfiXJMnbhWHkWCZAu8uDjGCg5BDc4E5U/edit |
| 2 | **Task A Utuh (`420` Klaim Blind)** | https://docs.google.com/forms/d/e/1FAIpQLSfgqXWodygriEPVD6FciIHyDAb7YKSwv0ViNocC6gD0JKHchA/viewform | https://docs.google.com/forms/d/1x-PqA3cX7NAJjM2h58HZEcTseU4NSHurYEvr2SsEXHs/edit | https://docs.google.com/spreadsheets/d/1jewpVchVAtLpRH4Ll9ULdflcGi1wMG2wB8cJDqcENa4/edit |
| 3 | **Task B-API Utuh (`24` Pasang Blind)** | https://docs.google.com/forms/d/e/1FAIpQLScqIlozhz78fKG5vEcc_ZmFwR4bV0cq6wYILVekzLSlrjY8MA/viewform | https://docs.google.com/forms/d/1syI_GqZeH7BeWgwxturyUYhPr__yv8gp8z1EpTUGDbs/edit | https://docs.google.com/spreadsheets/d/1Tk0DSlcxvE7viCPmmaD317HKgQ6BsSCndgf7o9r5jbE/edit |
| 4 | **Task B-Local Utuh (`24` Pasang Held-Out)** | https://docs.google.com/forms/d/e/1FAIpQLSdeg_FAELTk4ROQDACIDqekXfhRmF1Doc6WKczdhtVI_-S22A/viewform | https://docs.google.com/forms/d/1xGfbbJ7JwhmFb8kqBoPpnTrs3U4pM7-27oYnDlKuUU0/edit | https://docs.google.com/spreadsheets/d/1QFfoxSRIxhzaYFxDr2fvtyWbc8oRd_KiVCdDawcXTPs/edit |
| 5 | **Task C Utuh (`48` Artikel Sub-Genre Blind)** | https://docs.google.com/forms/d/e/1FAIpQLSeobQw31sp5G-BSurWZpGlFGUDalNYjOOvhjvQKhPYL0lP_5Q/viewform | https://docs.google.com/forms/d/1oehW9ed1uj9v2KV3qM1MEBtCOToM2KOs8t7p_13Q6zA/edit | https://docs.google.com/spreadsheets/d/15C8ttDd60BW-nhHjQ9zNswTPetC9zFIXgohDQDnG5T0/edit |

### Akar Masalah & Perbaikan Bug `#ERROR!` Sebelumnya
- **Penyebab:** `128` dari `420` baris `evidence_text` pada `research/results/human_eval_taskA_gold_test.csv` diawali heading Wikipedia `== ... ==`. Ketika data masuk ke Google Sheets tanpa mode `RAW`, Google Sheets menafsirkannya sebagai rumus rusak dan mengubah teks menjadi `#ERROR!`, lalu Apps Script membaca `#ERROR!` tersebut ke deskripsi soal Google Form.
- **Perbaikan yang Sudah Dilakukan:** Data diunggah ulang dengan mode teks mentah (`RAW`), lalu `perbaikiBuktiErrorDiFormExisting()` dijalankan di Apps Script untuk menambal `4` butir pada form Kalibrasi dan `128` butir pada form Task A Utuh. Hasil verifikasi akhir menunjukkan `0` `#ERROR!` di Google Sheets maupun di tampilan `/viewform`.
- **Catatan Penting:** File dataset mentah (`JSONL`/`CSV`) lokal sejak awal memiliki **`0` `#ERROR!`** dan **`0` nilai kosong** pada kolom soal.

### File Lokal Human Evaluation v3.0 yang Sudah Diperbarui
- `research/HUMAN_EVALUATION_RUBRIC.md`
- `research/results/HUMAN_EVAL_PROTOCOL_GUIDE.md`
- `research/results/generate_google_forms.gs`
- `research/results/human_eval_taskB_local_sheet.csv` *(pasangan kunci privat gitignored: `research/results/human_eval_taskB_local_key.json`)*
- `src/evaluation/statistical_analysis.py` — jalankan perintah berikut **setelah** respons pengecek eksternal selesai dikumpulkan:
  ```powershell
  .\venv\Scripts\python.exe src/evaluation/statistical_analysis.py --human-irr --v3
  ```

*(Catatan: Prinsip etika mutlak — `0%` data manusia difabrikasi oleh AI; seluruh file `*_key.json` disimpan luring/privat dan tidak dibagikan ke rater.)*

---

## Bagian 2 — Pembaruan Manuskrip JUTIF & Diagram Alur (Pasca-Review Dosen)

### 1. Ekspansi Referensi IEEE (`src/evaluation/jutif_references.py`)
- Bertambah dari `45` menjadi **`50/50`** referensi bijektif terurut `[1]..[50]` (**10 jurnal, 40 prosiding; `43/50 = 86.0%` terbit tahun 2022–2026**).
- 5 referensi fondasi/metodologi baru yang telah diverifikasi via CrossRef/DataCite:
  - `peffers2007dsrm` — DOI: `10.2753/MIS0742-1222240302` (*Journal of Management Information Systems*, vol. 24, no. 3, pp. 45–77, 2007) — kerangka DSRM untuk 6 tahap metodologi.
  - `lewis2020rag` — DOI: `10.48550/arXiv.2005.11401` (*NeurIPS*, vol. 33, pp. 9459–9474, 2020) — RAG fondasional.
  - `cormack2009rrf` — DOI: `10.1145/1571941.1572114` (*ACM SIGIR*, pp. 758–759, 2009) — Reciprocal Rank Fusion (RRF).
  - `guo2017calibration` — DOI: `10.48550/arXiv.1706.04599` (*ICML PMLR 70*, pp. 1321–1330, 2017) — post-hoc Temperature Scaling.
  - `conneau2020xlmr` — DOI: `10.18653/v1/2020.acl-main.747` (*ACL*, pp. 8440–8451, 2020) — `XLM-RoBERTa-base`.

### 2. Regenerasi Diagram Alur 300 DPI (`src/evaluation/generate_jutif_figures.py`)
- `research/results/figures_jutif/jfig01_rag_and_acv_conceptual_flow.png` (**Figure 1**): Menambahkan label rujukan literatur per *lane* (`Lewis et al., 2020; Wang et al., 2024`, `Asai et al., 2024; Cemri et al., 2025`, `Min et al., 2023; Tang et al., 2024`), kotak `Literature Grounding` di bawah, serta penanda rumus `(Eq. 5–6)`, `(Eq. 7)`, dan `(T*, Eq. 4, 8)` langsung pada kotak diagram.
- `research/results/figures_jutif/jfig02_master_methodology_flowchart.png` (**Figure 2**): Memetakan `Stage 1–6` ke adaptasi **Design Science Research Methodology (DSRM; Peffers et al., JMIS 2007)** beserta rujukan literatur tiap tahap.
- `research/results/figures_jutif/jfig03_dataset_construction_pipeline.png` (**Figure 3**): Menambahkan baris `Pipeline Provenance` (`FActScore`, `VeriScore`, `RAGTruth`, `MiniCheck`, `IndoNLI`, `IndoCulture`). *(Lihat Bagian 3 temuan #1 mengenai koreksi label 3-kelas NLI pada banner Figure 3 ini!)*

### 3. Pembaruan Narasi & Tata Letak (`src/evaluation/generate_jutif_manuscript.py`)
- **Section 1.1 & 1.2 (Figure 1):** Menambahkan sitasi `lewis2020rag`, sitasi literatur pada *caption* dan narasi Figure 1, serta menautkan kelima tahap ACV-RAG ke **Equations (5)–(8)** yang sebelumnya sudah ada sebagai OMML native di **Section 2.5**.
- **Section 2 (`2. METHOD` + Figure 2):** Menghapus paragraf pengantar sebelum Figure 2 sehingga **gambar tampil dulu tepat di bawah judul `2. METHOD`, baru diikuti paragraf penjelasan**. Menghapus kata *"reproducibility"* dan frasa *"map 1-to-1 onto Sub-sections 2.1 through 2.6"* / *"Sections 2.1–2.6"* sesuai catatan dosen.
- **Section 2.3 (Figure 3):** Menambahkan sitasi asal pipeline (`FActScore`, `VeriScore`, `RAGTruth`, `MiniCheck`, `IndoNLI`, `IndoCulture`).
- **Section 2.4 & 2.5:** Menambahkan sitasi `conneau2020xlmr`, `guo2017calibration`, `cormack2009rrf`, dan `lewis2020rag`.

### 4. Status Build DOCX & Ekspor PDF Terbaru
- **Preflight Assertions:** `JUTIF_MANUSCRIPT_GENERATED_AND_VERIFIED_OK` — `210` kata abstrak, `8.954` kata badan utama, `50` objek OMML `<m:oMath>`, `50/50` referensi IEEE bijektif `[1]..[50]`.
- **Ekspor & Audit PDF (Microsoft Word COM + PyMuPDF):** `35` halaman, `FORBIDDEN_TOKEN_HITS=[]`, `MISSING_BIB_NUMBERS_1_50=[]`, dan halaman kunci (hal. 3–10, 29, 32–33) telah diperiksa visual.
- **Berkas Tersinkronisasi:**
  - `C:\Users\Farrel\Documents\cobapenelitianpart3\research\manuscript\Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.docx`
  - `C:\Users\Farrel\Documents\cobapenelitianpart3\research\manuscript\Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.pdf`
  - `C:\Users\Farrel\Documents\everythingaboutdocs\Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.docx`
  - `C:\Users\Farrel\Documents\everythingaboutdocs\Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.pdf`

### 5. Tugas Tertunda (*Deferred* — Jangan Ditambahkan Dulu!)
- Dosen pembimbing menyetujui penggunaan pihak pengecek eksternal dan meminta penyebutan validasi eksternal di `Introduction` (dan bagian hasil terkait) **HANYA SETELAH** proses pengisian Google Forms eksternal selesai dan statistik IRR dihitung. **Jangan** menuliskan klaim validasi eksternal yang sudah selesai sebelum datanya masuk.

---

## Bagian 3 — Hasil Audit Integritas Dataset (`cobapenelitianpart3`) & 4 Action Items

### Baseline Integritas yang Terverifikasi Bersih (`0` Null / Kosong / `#ERROR!`)
| File / Dataset | Ukuran | Kosong / Null / `#ERROR!` / Mojibake | Catatan Penting |
|---|---:|---:|---|
| `research/frozen_corpus_250.jsonl` | `250` topik / `5.403` chunk (`20` OOC) | `0` | `0` topik in-domain `<2` sumber, `0` URL kosong, `0` chunk `<30` karakter. `1.838` chunk diawali `==`. |
| `research/benchmark_250.json` & `research/retrieval_gold_40.json` | `250` / `40` | `0` | Utuh tanpa field kosong. |
| `research/dataset_16k/{train,val,test}.jsonl` (`NusantaraClaim-16K`) | `12.000` / `2.000` / `2.000` (`16.000`) | `0` | Klaim `20–278` ch, bukti `307–1.650` ch; `topic_id` `0` overlap (`166`/`28`/`36`); biner tepat 50:50. `5.422` baris `evidence_text` diawali `==` (distribusi label seimbang antara berawalan `=` dan non-`=`, sehingga bukan *shortcut*). |
| `research/external_indonli/{test_expert,test_lay}.jsonl` | `2.984` / `2.201` | `0` | `0` JSON rusak, `0` core field kosong. |
| 5 file `research/results/human_eval_*.csv` | `420` / `240` / `24` / `24` / `48` | `0` di kolom soal | Hanya kolom jawaban rater yang memang kosong. `128/420` baris `evidence_text` di `human_eval_taskA_gold_test.csv` diawali `=`. |

### 4 Temuan Halus (*Silent Issues*) & Action Items untuk Agent `cobapenelitianpart3`

1. **Sinkronisasi Dokumentasi Mapping 3-Kelas NLI (*Quick Fix*):**
   - **Temuan:** `src/evaluation/build_training_dataset.py` (baris 45) dan seluruh file `dataset_16k/*.jsonl` memetakan `CULTURAL_OVERGEN -> contradiction` (`892` baris: `SUPPORTED -> entailment` `8.000`, `UNSUPPORTED -> neutral` `5.379`, `CONTRADICTED -> contradiction` `1.729`, `CULTURAL_OVERGEN -> contradiction` `892`), sedangkan keterangan di banner **Figure 3** (`jfig03_dataset_construction_pipeline.png`) saat ini masih tertulis `UNSUP / CULT_OVER -> Neutral`.
   - **Tindakan:** Sesuaikan teks banner Figure 3 (dan narasi manuskrip jika terkait) agar konsisten dengan data JSONL & `build_training_dataset.py`.

2. **Kebocoran Bukti & Duplikat Lintas-Split (*Entity / Evidence-Level Cross-Split Overlap*):**
   - **Temuan:** Walaupun `topic_id` sudah `0` irisan (`166`/`28`/`36`), topik lintas strata (`Head`, `Multi-Hop`, `Counterfactual`) ternyata berbagi artikel/potongan Wikipedia induk yang sama (contoh: `H_K05`, `MH_12`, `CF_09` pada *Coto Makassar*; `H_S03` dan `CF_12` pada *Lawang Sewu*). Dampaknya:
     - `207` teks `evidence_text` unik muncul di `train` sekaligus `test` (**`525/2.000 = 26.25%` baris `test`**); `172` di `train ∩ val`; `48` di `val ∩ test`.
     - `31` pasangan persis `(evidence_text, claim_text)` tersebar di >1 split (**`16`** `train ∩ test`, **`9`** `train ∩ val`, **`6`** `val ∩ test`).
     - Duplikat persis dalam satu split: `42` baris di `train`, `0` di `val`, `1` di `test`.
   - **Tindakan:** Jalankan evaluasi sensitivitas terpisah pada subset `100% unseen evidence_text` (dan subset bebas duplikat) untuk melaporkan angka evaluasi tanpa bias optimistis; jika akan melatih ulang dataset v2, lakukan deduplikasi global dan *group split* berdasarkan URL sumber / entitas induk sebelum pemecahan split.

3. **Konflik Label pada Pasangan Identik (`3` Pasang *Label Noise*):**
   - **Temuan:** Terdapat `3` pasangan `(evidence_text, claim_text)` yang 100% identik tetapi memiliki label berbeda:
     - `train` `NC16K_01393` (`CONTRADICTED`) vs `train` `NC16K_09468` (`UNSUPPORTED`) — *"Pulau Samosir terletak di tengah Danau Toba."*
     - `train` `NC16K_07145` (`CONTRADICTED`) vs `train` `NC16K_11667` (`UNSUPPORTED`) — *"Sebagian besar atap Rumah Gadang kini telah berganti menjadi seng."*
     - **`train` `NC16K_10183` (`CONTRADICTED`) vs `test` `NC16K_14426` (`SUPPORTED`)** — *"Gunung Bromo berada di Jawa Timur."*
   - **Tindakan:** Audit dan resolusi ketiga konflik label ini (khususnya kasus lintas `train`–`test` Gunung Bromo) sebelum revisi final/v2.

4. **Dominasi Data Sintetis pada Kelas `CULTURAL_OVERGEN` (*Shortcut / Spurious Style Risk*):**
   - **Temuan:** Pada `train`, `560/634` (**`88.3%`**) dan pada `test`, `140/151` (**`92.7%`**) sampel `CULTURAL_OVERGEN` berasal dari `hard_negative_cultural_overgen` (`gpt-6-luna_synthetic`), sedangkan sampel `natural_llm` hanya `74` (`train`) dan `11` (`test`).
   - **Tindakan:** Lakukan uji ***Claim-Only / Hypothesis-Only Shortcut Probe*** (melatih/mengevaluasi verifier tanpa `evidence_text`) serta laporkan metrik terpisah untuk slice **natural-only vs synthetic hard negatives** agar klaim performa kelas `CULTURAL_OVERGEN` tahan banting saat *peer-review*.

---

## Bagian 4 — File yang Dimodifikasi / Ditambahkan di `cobapenelitianpart3` (Branch `research`)

Berdasarkan `git status -sb` per 20 Desember 2026 (di luar file aset web tidak terkait seperti `static/covers/*` dan `docs_magang/`):

**Modified (`M`):**
- `research/HUMAN_EVALUATION_RUBRIC.md`
- `research/manuscript/Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.docx`
- `research/manuscript/Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.pdf`
- `research/manuscript/Trainable_ACV_RAG_NusantaraClaim16K_Q1_Manuscript.docx`
- `research/results/HUMAN_EVAL_PROTOCOL_GUIDE.md`
- `research/results/figures_jutif/jfig01_rag_and_acv_conceptual_flow.png`
- `research/results/figures_jutif/jfig02_master_methodology_flowchart.png`
- `research/results/figures_jutif/jfig03_dataset_construction_pipeline.png`
- `research/results/generate_google_forms.gs`
- `src/evaluation/generate_jutif_figures.py`
- `src/evaluation/generate_jutif_manuscript.py`
- `src/evaluation/generate_q1_manuscript_docx.py`
- `src/evaluation/jutif_references.py`
- `src/evaluation/statistical_analysis.py`

**Untracked (`??`) terkait riset ini:**
- `research/results/human_eval_taskB_local_sheet.csv` *(pasangan gitignored: `research/results/human_eval_taskB_local_key.json`)*
- `MASTERCHAT_HANDOFF_ACV_RAG_JUTIF.md` *(file handoff ini)*

---

## Bagian 5 — Hasil Verifikasi Empiris 4 Temuan Audit & Keputusan Opsi 2 (20 Desember 2026)

Seluruh 4 temuan audit pada Bagian 3 telah diverifikasi ulang secara empiris (*read-only*) pada data mentah dan keempat *checkpoint* lokal di GPU **NVIDIA GeForce RTX 4070 Laptop GPU** (`branch research`, HEAD `4db99d2`):

- **Temuan #1 (3-Class NLI Map):** Dikonfirmasi `build_training_dataset.py` (L45), `evaluate_verifiers.py` (L160–180), dan `dataset_16k/*.jsonl` memetakan `CULTURAL_OVERGEN -> contradiction` (`8.000` Entailment, `5.379` Neutral, `2.621` Contradiction), sedangkan banner Figure 3 (`generate_jutif_figures.py` L351) dan draf Q1 (`generate_q1_manuscript_docx.py` L1279) masih menulis `Neutral`.
- **Temuan #2 (Overlap Bukti/URL):** Tidak menimbulkan inflasi optimistis pada v1 — `mDeBERTa-v3-base` mencatat 4c Macro-F1 `0.8070` (`all_test`, `n=2.000`), `0.8080` (`unseen_ev_vs_train_val`, `n=1.385`), dan **`0.8128`** pada `13` topik 100% URL-disjoint (`n=670`). Pada *end-to-end* Table 8 (`13` topik 100% URL-disjoint), `S3-Surgical-Local` meraih Faithfulness **`0.9487`** / NLI **`0.6346`** vs `S3-Surgical (API)` `0.8499` (`+9.89 pp`, `p = 0.009766`). Di Google Form Task A (`420` baris), `0` dari 6 ID konflik ikut masuk (`189` `in_train_ev`, `105` exact pair di `train`, mencakup `100` baris audit `train`).
- **Temuan #3 (3 Pasang Konflik):** `NC16K_01393/09468` (Samosir → `UNSUPPORTED`), `NC16K_07145/11667` (Rumah Gadang → `UNSUPPORTED`), dan `NC16K_10183/14426` (Gunung Bromo → `SUPPORTED`; `3/4` model tetap benar memprediksi `SUPPORTED` pada `NC16K_14426`, kecuali `IndoBERT-base` ke `CONTRADICTED` `0.5170`).
- **Temuan #4 (`CULTURAL_OVERGEN` Shortcut Probe):** Bias *universal quantifier* terkonfirmasi (`99,6%` train & `98,6%` test sintetis vs `14,9%` train & `0,0%` test natural). TF-IDF Claim-Only meraih `0.9150` F1 pada `CULTURAL_OVERGEN`; Zero-Evidence Neural Probe (`evidence=""`) meruntuhkan grounding inti `mDeBERTa-v3` (`SUPPORTED` recall `87,9% -> 8,4%`, 4c Macro-F1 `0.8070 -> 0.3698`), tetapi menyisakan recall `95,0%–100,0%` pada `CULTURAL_OVERGEN` sintetis. Pada `Natural-Only` (`n=1.664`), Binary Macro-F1 `mDeBERTa-v3` tetap kuat (`0.8303` vs Zero-Shot `0.6515`, `11/11` natural `CULTURAL_OVERGEN` tertangkap sebagai halusinasi), namun 4c Macro-F1 natural turun ke `0.5435` (recall `CONTRADICTED` natural `12,9%`, `CULTURAL_OVERGEN` natural `36,4%`).

### Keputusan & Status Eksekusi
- **Google Forms v3.0:** Dikonfirmasi **belum mulai diisi**, aman disinkronkan ulang (**Task A**, **Task B-Local**, **Kalibrasi 18 butir**) setelah v2 selesai.
- **Keputusan Peneliti:** Menyetujui **Opsi 2 (`NusantaraClaim-16K v2`)** dengan batas biaya OpenAI **`<= USD 1.00`** (estimasi proyeksi `~$0.25–$0.50` dari sisa saldo eksisting `~$2.01`; `$0` OpenRouter; `$0` Gemini Free Tier) dan durasi GPU `~2,5–3 jam`.
- **Status Saat Ini:** **`BELUM DIJALANKAN` — dijadwalkan mulai besok pagi** sesuai permintaan peneliti. Seluruh rencana teknis dan *Quality Gates* Fase V2-0 s.d. V2-6 tersimpan lengkap di [`research/DATASET_V2_OPSI2_PLAN.md`](./research/DATASET_V2_OPSI2_PLAN.md) dan [`research/logs.md`](./research/logs.md) (Entry #08).
- **Klaim Validasi Eksternal:** Tetap **ditahan** dari `Introduction` hingga respons pengecek eksternal Google Form v3.0 masuk dan diolah via `statistical_analysis.py --human-irr --v3`.


---

## Bagian 6 — Penyelesaian Penuh Opsi 2 (`NusantaraClaim-16K v2`, 20 Desember 2026)

Seluruh fase **V2-0 s.d. V2-6** telah **SELESAI** dieksekusi di branch lokal `research` (`0` sentuhan ke `main`, produksi, `docs_magang/`, `static/covers/`, atau remote `origin`).

### Ringkasan Biaya & Verifikasi Dataset v2
- **Total Biaya OpenAI Aktual:** **`$0.3228`** (`$0.1742` `synth-v2` + `$0.0566` `synth-v2-minpair` + `$0.0920` Judge 1 `N=37`; batas disetujui `<= USD 1.00`; OpenRouter `$0.00`; Gemini Free Tier `$0.00`).
- **Integritas `NusantaraClaim-16K v2` (`ALL GATE ASSERTIONS PASSED`):** `16.000` baris (`Train 12.000 / 165 topik`, `Val 2.000 / 28 topik`, `Test 2.000 / 37 topik` dari `106` klaster URL+chunk-hash), **`0` topic/URL/evidence overlap, `0` duplikat persis, `0` konflik label**, biner `50:50`, `13.357` natural (`83,5%`) / `2.643` sintetis terdebias (`16,5%`: `2.060` HN + `583` CS Pos).
- **Perbaikan Temuan #1:** Mapping 3-kelas NLI (`SUPPORTED -> Entailment`, `UNSUPPORTED -> Neutral`, `CONTRADICTED ∪ CULTURAL_OVERGEN -> Contradiction`) kini 100% sinkron di `jfig03_dataset_construction_pipeline.png`, `generate_q1_manuscript_docx.py` (L1279), dan `generate_jutif_manuscript.py`.
- **Hasil Debiasing (Temuan #4):** Penanda *universal quantifier* `CULTURAL_OVERGEN` turun `99,6%/98,6%` → **`3,34%` train / `0,74%` test (`0,0%` sintetis test)**; TF-IDF Claim-Only `CULTURAL_OVERGEN` F1 turun **`0.9150 -> 0.4661` (`−44,89 pp`)**; Zero-Evidence recall sintetis `mDeBERTa-v3` turun **`100,0% -> 27,34%` (`−72,66 pp`)**.

### Ringkasan Metrik v2 Terbaru (Tercatat di Manuskrip JUTIF)
- **4 Backbone RTX 4070 (`2j 0m 37d`, Best Epoch 4 semua model):** `mdeberta_v3_base` terbaik — Held-Out Test (`N=2.000`): 4c Acc **`0.7515`**, 4c Macro-F1 **`0.6718`**, Binary Macro-F1 **`0.8286`** (McNemar vs ZS `0.6895`, `p=0.0`), 3c NLI **`0.7317`** (`+14,54 pp`), `CULTURAL_OVERGEN` F1 **`0.6484`**, Natural-Only Bin F1 **`0.8120`**, Stress Suite `seed=42` (`N=200`) F1 **`0.8808`**.
- **Transfer `IndoNLI` (v1 → v2):** `mdeberta_v3_base` meningkat **`0.4617 -> 0.5947` (`+13,30 pp`)** (`test_lay`) dan **`0.4417 -> 0.5320` (`+9,03 pp`)** (`test_expert`).
- **End-to-End `S3-Surgical-Local` (`N=37` topik 100% URL-disjoint):** Faithfulness v1 `0.8903` → final **`0.9164`** (vs API `S3-Surgical` `0.8502`, **`+6,62 pp`**, Wilcoxon `p = 0.000254`; vs `S3-Prose` `0.7963`, **`+12,01 pp`**, `p = 4.07e-10`; vs `B1` `0.8244`, `p = 0.000444`; vs `B2` `0.7858`, `p = 1.83e-8`), Local NLI **`0.5676`**, CAR **`100.0%`**, Verif/Decomp Tok **`7,825.2`** (`−21,5%` vs API), USD 0 checker API. Trade-off transparan: Pres `0.1874`, Reg `0.2495`, Total Tok `22,737.6`, Lat `26.27 s`, VAP `0.5700 -> 0.6736`.
- **Manuskrip JUTIF DOCX & PDF:** `JUTIF_MANUSCRIPT_GENERATED_AND_VERIFIED_OK` — `214` kata abstrak, `9.489` kata badan utama, `49` OMML `<oMath>`, `50/50` IEEE `[1]..[50]`, **`36` halaman PDF** (`3.141.915` byte, `FORBIDDEN_TOKEN_HITS=[]`, `MISSING_BIB_NUMBERS_1_50=[]`), `SHA-256` identik antara `research/manuscript/` dan `C:\Users\Farrel\Documents\everythingaboutdocs\`. (Catatan jujur *minor LLM edit noise* pada ~1–2 contoh *minimal-pair* sintetis ditambahkan di Section 4.3.)

### Langkah Sinkronisasi Google Workspace v3.0 (Manual oleh Peneliti — Plugin Tidak Tersambung)
Plugin `gsheets`/`gdocs`/`gdrive` saat ini berstatus `not connected` pada sesi ini, sehingga dua CSV v2 lokal sudah diverifikasi bersih dan siap diunggah manual:
1. **`research/results/human_eval_taskA_gold_test.csv`:** `420` baris, `0` `#ERROR!`, `0` sel wajib kosong, **`136` baris `evidence_text` diawali `=`** (`== ... ==` heading Wikipedia).
   - **WAJIB mode teks mentah (`RAW`):** pada Google Sheets Kit v3.0 (`1--iO8JEaEhwDUKBF64pQYkrki08UAorXO_pVfvh0zCw`), saat mengimpor CSV pilih **`Convert text to numbers, dates, and formulas = No` / nonaktif** (atau tempel sebagai `plain text` / jalankan impor via Apps Script `RAW`), lalu verifikasi `0` `#ERROR!` sebelum menyegarkan form **Task A Utuh (`420` klaim)** dan **Kalibrasi Dosen (`18` butir)**.
2. **`research/results/human_eval_taskB_local_sheet.csv`:** `24` pasang, `0` `#ERROR!`, `0` sel wajib kosong, **`0` sel diawali `=`** — aman diimpor ke tab Task B-Local lalu segarkan form **Task B-Local Utuh (`24` pasang)**.
3. **Tidak perlu diubah:** **Task B-API (`24` pasang)** dan **Task C (`48` artikel)**.
4. **Kunci privat offline (JANGAN dibagikan/di-commit):** `research/results/human_eval_taskA_v3_key.json` & `research/results/human_eval_taskB_local_key.json`.
5. **Validasi eksternal di `Introduction`:** Tetap **ditahan** sampai respons pengecek eksternal Google Forms v3.0 masuk dan dihitung lewat `.\venv\Scripts\python.exe src/evaluation/statistical_analysis.py --human-irr --v3`.


---

## Bagian 7 — Hasil Audit Peer-Review Kritis & Rencana Perbaikan Tuntas (`v2.1`, 20 Desember 2026 — Status: `TERENCANA`)

Menindaklanjuti telaah *peer-review* mendalam atas PDF `c9befa8`, seluruh verifikasi forensik *read-only* dan rencana perbaikan **Blok R1 s.d. R6** telah didokumentasikan di [`research/REMEDIATION_AUDIT_AND_PLAN.md`](./research/REMEDIATION_AUDIT_AND_PLAN.md) dan [`research/logs.md`](./research/logs.md) (Entry #10), dengan **`0` perubahan kode/data/manuskrip** sampai peneliti memutuskan opsi eksekusi:

1. **Dataset `NusantaraClaim-16K v2` & 4 Checkpoint Verifier Lokal Tetap Sahih (Tidak Perlu Retrain GPU 2 Jam):** Seluruh 50/50 DOI juga terverifikasi nyata via CrossRef/arXiv (hanya perlu perapian venue `[7]` CRAG *arXiv 2024*, tahun edisi CrossRef `[34]`/`[38]`/`[39]`, sub-judul `[24]`, dan posisi sitasi `[33]`).
2. **Keputusan Peneliti Terkunci & 4 Quality Gates Pra-Eksekusi (Siap Jalankan):**
   - **Pilihan Terkunci:** **Opsi A** untuk Blok R1–R2 + **Judge 2 Frontier (`gpt-6.2-sol`)** pada seluruh 5 *arm* Tabel 8 (`N=37`, Batch `~$0.81`, total OpenAI `~$0.87–$1.03` di dalam sisa saldo `~$1.68`) + **pertahankan *header* asli `JUTIF-Template.docx`**.
   - **Blok R1–R2 (Gates 1–3):** *Controlled Paired Branching* dari `Draft v1` identik (`0,00 pp` bias antara API vs Local) + dekomposisi kausal 3-tangga (`B2 → S3-Prose v1 → ACV Draft v1 → Final`); pemilihan *single-shot zero-leakage* $\tau_{\text{patch}}^*$ via maksimum $F_{0.5}$ hanya di `val.jsonl` (`N=2.000`, syarat $\text{Spec} \ge 0.85$); penguncian paragraf bersih *byte-for-byte* (`0%` bypass) + *monotonic VAP rollback* sesuai Algoritma 1 Baris 16–18; evaluasi Judge 1 default reasoning (`295/295` seragam + *10-anchor temporal drift check*) + Judge 2 `gpt-6.2-sol` 5-arm + Judge 3 NLI; serta pencatatan wajib panjang kata, jumlah klaim, Total Token, dan Total USD/100 Artikel di Tabel 8 & Gambar 14(b).
   - **Blok R3–R6 (Gate 4):** Urutan simbol `[CLS] c_i [SEP] E_i [SEP]`, `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` & Persamaan (6) *LLM Context Grader*, ambang `>= 0.15` & pelaporan jujur `Spearman rho = -0.0493 (p = 0.4588)` RQ2, perapian Gambar 3/7/9b/11/12a (`pad_inches=0.14`)/14b/15 + Zero-Shot Stress Suite Tabel 7 + Tabel 9 Contoh Kualitatif + pembersihan metadata `[7], [24], [33], [34], [38], [39]`.
3. **Catatan Sinkronisasi Google Forms v3.0:** **Tahan unggah/distribusi Task B-Local (`24` pasang)** sampai Blok R1–R2 diputuskan dan selesai (agar ke-24 artikel `S3-Surgical-Local` menggunakan hasil bebas-*confounder* terbaru); **Task A (`420` klaim)** dan **Task C (`48` artikel)** tidak berubah.

---

## 8. Penyelesaian Tuntas Perbaikan `v2.1` (Blok R1–R6, 20 Desember 2026)

Seluruh **Blok R1–R6** telah selesai dieksekusi, diaudit penuh lintas 3 Judge independen, dipoles (`v2.1-polish`), dan dirapikan tata letak anti-split (`v2.1-layout`) ke dalam DOCX + PDF final pada branch `research` (di-*push* ke `origin/research` atas izin eksplisit peneliti; `main` dan berkas privat tetap tidak disentuh).

### 8.1 Ringkasan Hasil `v2.1` yang Telah Diverifikasi (`N=37` Topik Held-Out URL-Disjoint)
* **Gate 3A (`tau_patch*` *zero-leakage* di `val.jsonl` saja):** `tau_patch = 0.75`, `T* = 1.3141` (`Val F0.5 = 0.8754`, `P = 0.8998`, `R = 0.7900`, `Spec = 0.9120`).
* **Gate 4A (Zero-Shot Stress Suite `N=200` `seed=42`):** `zeroshot_mdeberta_xnli F1 = 0.6961` vs `mdeberta_v3_base F1 = 0.8808` (**`+18.47 pp`**).
* **Gate 1 & Gate 2 (Paired Branching `Draft v1` *byte-identical* `0.8452` + 3 Judge):**
  * Judge 1 (`gpt-6-luna` *default reasoning*, `84/84` `reasoning_tokens > 0`, 10-Anchor drift **`-0.0021` <= `0.01`**): **`0.8970`** vs `S3-Surgical API 0.8502` (`+4.68 pp`, `p = 0.00198`), `B1 0.8244` (`p = 0.0093`), `S3-Prose 0.7963` (`p = 8.35e-8`), `B2 0.7858` (`p = 4.97e-7`).
  * Judge 2 (Frontier `gpt-6.2-sol`, seluruh 5 *arm* `N=37 × 5 = 185`, `0` error): **`0.9305`** vs `S3-Surgical API 0.9054` (`+2.51 pp`, `p = 0.00289`), `B1 0.8911` (`p = 0.0143`), `B2 0.8664` (`p = 2.44e-7`), `S3-Prose 0.8509` (`p = 9.61e-8`).
  * Judge 3 (Non-LLM `mDeBERTa-v3-xnli`, `$0`): **`0.5608`** vs `B1 0.4703` (`p = 0.0866`), `S3-Surgical API 0.4649` (`+9.60 pp`, `p = 0.0181`), `B2 0.3838` (`p = 0.000545`), `S3-Prose 0.3297` (`p = 6.58e-6`).
* **Guard, Anti-Pemangkasan, & Biaya Transparan:** `0/37` penurunan VAP (`VAP: 0.6545 -> 0.7936`, rollback aktif `28/37`), preservasi paragraf **`48.59%`**, kata **`526.4 -> 506.1` (`-3.86%`)**, paragraf `5.43 -> 5.43`, Answer Relevance `0.8108`, CAR `50.0% (3/6)`, total token **`18,393.6`** (`decomposer 6,528.2`, `checker 0.0`), latensi `22.54 s`, Checker API **`USD 0.00`**, total komersial **`USD 1.56 / 100 artikel`** (vs API `USD 0.97`).
* **Biaya OpenAI `v2.1` Riil:** **`$1.5294`** (`$1.4214` Batch #2 `gpt-6.2-sol` + `$0.1081` Sync fallback Judge 1 setelah Batch #1 `0/84` dibatalkan aman tanpa *double-billing*).

### 8.2 Berkas Manuskrip Final (Identik Bit-for-Bit / SHA-256 — Pasca `v2.1-layout` Anti-Split)
* **DOCX (`SHA-256: 7166321E910AB608100953D02E09446EC641B224E367D16A4939642C66C0EBFF`):** `research/manuscript/Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.docx` & `C:\Users\Farrel\Documents\everythingaboutdocs\Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.docx`.
* **PDF (`38` hal., `3.163.426` byte, `SHA-256: 5D2AB34CFE4854A06E567B058FC81FDFB8872E8FBD520711087100E5957A4983`):** `research/manuscript/Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.pdf` & `C:\Users\Farrel\Documents\everythingaboutdocs\Trainable_ACV_RAG_NusantaraClaim16K_JUTIF_Manuscript.pdf`.
* **Statistik & Audit Pagination:** Abstract `224` kata, badan utama `10.773` kata, `59` OMML `<oMath>` (`Eq. 3` & `Eq. 8` seragam `(c_i, E_i)` dan `1 − p_SUP < τ_patch`; `ci_Ei`, `f_theta_ci_Ei`, `k_classes`, `y_seq` atomik), `9` tabel akademik (+ **Tabel 9** contoh kualitatif Indonesia & patch `H_B15`), `Algoritma 1`, `15` grafik 300 DPI (`Figure 1` `5.80 in`), `50/50` referensi IEEE bijektif `[1]..[50]`, `0` token terlarang / `0` `dospem`, serta **`0` caption/tabel/catatan kaki/referensi/*lead-in* persamaan/rumus terpotong lintas halaman** (`p3` Fig. 1, `p9` Eq. 3, `p10` Eq. 6 utuh & Eq. 7 pindah utuh ke `p11`).

### 8.3 Panduan Unggah Manual Google Sheets Kit v3.0 (WAJIB Mode `RAW`!)
1. **`research/results/human_eval_taskA_gold_test.csv` (`420` baris):** Terdapat **`136` baris `evidence_text` yang diawali tanda `=`** (markup Wikipedia) — **WAJIB** impor/tempel dalam mode **`RAW` / Teks Biasa** ke Google Sheets Kit v3.0 (`1--iO8JEaEhwDUKBF64pQYkrki08UAorXO_pVfvh0zCw`) agar tidak berubah menjadi `#ERROR!`.
2. **`research/results/human_eval_taskB_local_sheet.csv` (`24` pasang *blind*):** **Telah diregenerasi dari output `v2.1` terbaru** (`0` `#ERROR!`, `0` sel kosong, `0` sel diawali `=`). Silakan perbarui tab Task B-Local pada Google Sheets sebelum menyebarkan form ke rater kampus/Dosen.
3. **Pengingat Validasi Eksternal:** **Jangan** tambahkan klaim validasi eksternal ke `Introduction` sebelum pengisian Google Forms v3.0 selesai dan dianalisis lewat `.\venv\Scripts\python.exe src\evaluation\statistical_analysis.py --human-irr --v3`.
