# Rencana Eksekusi & Runbook — Opsi 2: `NusantaraClaim-16K v2` (Zero-Leakage + Debiased)

> **Status:** **`SELESAI (Fase V2-0 s.d. V2-6 TUNTAS; Google Workspace v3.0 tinggal upload 2 CSV v2 mode RAW oleh peneliti)`**  
> **Tanggal Rencana / Selesai:** 20 Desember 2026  
> **Branch Riset:** `research` (`c:\Users\Farrel\Documents\cobapenelitianpart3`)  
> **Ringkasan Hasil Eksekusi:** Biaya OpenAI aktual **`$0.3228`** (`<= USD 1.00`; OpenRouter `$0.00`; Gemini `$0.00`), durasi pelatihan 4 backbone `2j 0m 37d` di RTX 4070, `0` kebocoran topik/URL/bukti, TF-IDF `CULTURAL_OVERGEN` F1 `0.9150 -> 0.4661`, `IndoNLI` `mDeBERTa-v3` `+13,30/+9,03 pp`, `S3-Surgical-Local` `N=37` Faithfulness **`0.9164`** (`+6,62 pp` vs API ACV, `p=0.000254`), serta DOCX/PDF JUTIF tersinkronisasi (`36` halaman, `SHA-256` identik). Lihat `research/logs.md` Entry #09 dan `MASTERCHAT_HANDOFF_ACV_RAG_JUTIF.md` Bagian 6.

---

## 1. Keputusan Peneliti yang Sudah Dikunci (20 Desember 2026)

- **Arah yang Dipilih:** **Opsi 2** — membangun ulang dataset **`NusantaraClaim-16K v2`** (*100% URL + Chunk-Hash Disjoint*, deduplikasi global, resolusi 3 konflik label, *debiasing* `CULTURAL_OVERGEN` + *counter-shortcut* `SUPPORTED`), melatih ulang 4 backbone lokal di RTX 4070, menjalankan ulang *end-to-end* `S3-Surgical-Local` pada topik *held-out* v2, menyinkronkan ulang Google Forms v3.0 yang terdampak, dan memperbarui grafik/manuskrip JUTIF.
- **Anggaran API yang Disetujui:** Batas atas OpenAI **`<= USD 1.00`** dari sisa saldo eksisting (`~$2.01` tersisa dari `$5.00`); estimasi proyeksi riil **`~$0.25–$0.50`**. Biaya **OpenRouter = `$0.00`**. Biaya **Gemini = `$0.00`** (`GEMINI_API_KEY` Free Tier `gemini-3.5-flash-lite`).
- **Durasi GPU Lokal (RTX 4070 8 GB VRAM):** **`~2,5–3 jam`** total (`$0.00`).
- **Status Google Forms v3.0:** Peneliti mengonfirmasi rater/Dosen **belum mulai mengisi**, sehingga aman untuk menyinkronkan ulang **Task A**, **Task B-Local**, dan **Form Kalibrasi 18 butir** setelah v2 selesai (**Task B-API** dan **Task C** tidak terdampak).
- **Aturan Wajib Manuskrip (*Deferred*):** **JANGAN** menambahkan klaim validasi eksternal ke `Introduction` (atau hasil validasi manusia) sebelum pengisian Google Form oleh pengecek eksternal benar-benar selesai dan diolah via `.\venv\Scripts\python.exe src/evaluation/statistical_analysis.py --human-irr --v3`.

---

## 2. Ringkasan Hasil Audit Empiris v1 (Baseline 20 Desember 2026 — Terverifikasi di RTX 4070)

Seluruh angka berikut merupakan hasil pemeriksaan *read-only* langsung atas data mentah, kode, dan keempat *checkpoint* lokal v1 di GPU `NVIDIA GeForce RTX 4070 Laptop GPU` pada 20 Desember 2026.

### Temuan #1 — Ketidaksinkronan Dokumentasi Mapping 3-Kelas NLI
- **Fakta aktual kode & data:** `src/evaluation/build_training_dataset.py` (baris 41–46), `src/evaluation/evaluate_verifiers.py` (baris 160–180), dan seluruh `research/dataset_16k/*.jsonl` memetakan **`CULTURAL_OVERGEN -> contradiction`**:
  - `SUPPORTED -> entailment` (`8.000` baris)
  - `UNSUPPORTED -> neutral` (`5.379` baris)
  - `CONTRADICTED -> contradiction` (`1.729` baris)
  - `CULTURAL_OVERGEN -> contradiction` (`892` baris; total `contradiction = 2.621`)
- **Lokasi teks yang masih keliru (`UNSUP / CULT_OVER -> Neutral`):**
  - Banner **Figure 3** di `src/evaluation/generate_jutif_figures.py` (baris 351).
  - Narasi draf Q1 lama di `src/evaluation/generate_q1_manuscript_docx.py` (baris 1279).
  - Narasi `src/evaluation/generate_jutif_manuscript.py` (baris 688) perlu menegaskan arah pemetaan secara eksplisit agar 100% sinkron dengan Figure 3 dan data JSONL.

### Temuan #2 — Kebocoran Bukti & URL Lintas-Split (Terverifikasi: 0 Inflasi Optimistis pada v1)
- **Overlap v1:** `207` `evidence_text` unik muncul di `train ∩ test` (`525/2.000 = 26,25%` baris `test`; `615/2.000 = 30,75%` terhadap `train ∪ val`), `16` pasangan identik `(evidence_text, claim_text)` di `train ∩ test` (`9` `train ∩ val`, `6` `val ∩ test`), `42` baris duplikat intra-`train` (`0` `val`, `1` `test`). Di level URL artikel Wikipedia induk, `23/36` topik *test* berbagi `>=1` URL dengan `train`, sedangkan **`13/36` topik (`670/2.000` baris)** adalah 100% URL-disjoint (`11/36` topik / `496` baris jika juga terhadap `val`).
- **Uji Sensitivitas GPU (`mDeBERTa-v3-base`, `T=1.3005` vs Zero-Shot `mDeBERTa-v3-xnli`):**

| Irisan Uji (`test.jsonl`) | N | `mDeBERTa-v3` Acc | `mDeBERTa-v3` 4c Macro-F1 | `mDeBERTa-v3` Bin Macro-F1 | Zero-Shot Bin Macro-F1 |
|---|---:|---:|---:|---:|---:|
| `all_test` | 2.000 | 0.8230 | **0.8070** | **0.8635** | 0.7217 |
| `unseen_ev_vs_train` | 1.475 | 0.8217 | 0.8036 | 0.8629 | — |
| `seen_ev_in_train` | 525 | 0.8267 | 0.8157 | 0.8646 | — |
| `unseen_ev_vs_train_val` | 1.385 | 0.8260 | **0.8080** | **0.8678** | 0.7282 |
| `url_disjoint_vs_train` (13 topik) | 670 | 0.8224 | **0.8128** | 0.8581 | 0.7100 |
| `url_shared_with_train` (23 topik) | 1.330 | 0.8233 | 0.8043 | 0.8661 | — |
| `dedup_conflict_free` | 1.977 | 0.8209 | 0.8018 | 0.8619 | 0.7200 |

- **Pola konsisten pada 3 backbone lain (`unseen_ev_vs_train_val` vs `all_test`):** `indobert_large` `0.7839` vs `0.7809`, `xlmr_base` `0.7787` vs `0.7794`, `indobert_base` `0.7746` vs `0.7732`.
- **End-to-End Table 8 (`13` topik 100% URL-disjoint vs `train`):**
  - `S3-Surgical-Local`: Faithfulness **`0.9487`** (v1 `0.8733`, rel `0.7600`), Local NLI **`0.6346`** (dibanding 23 topik *Shared-URL*: `0.9419` / `0.5906`).
  - vs `S3-Surgical (API)` (`0.8499`, NLI `0.4308`): delta `+0.0989`, `Wilcoxon p = 0.009766`.
  - vs `S3-Prose` (`0.7978`, NLI `0.4308`): delta `+0.1509`, `Wilcoxon p = 0.000488`.
  - vs `B2` (`0.7683`, NLI `0.3077`): delta `+0.1804`, `Wilcoxon p = 0.000244`.
  - vs `B1` (`0.8327`, NLI `0.5231`): delta `+0.1160`, `Wilcoxon p = 0.020996`.
- **Status Google Form Task A (`420` baris):** terdiri dari `320` baris `test` (`80`/kelas) + `100` baris audit `train` (`51` SUP, `31` UNSUP, `11` CONTRA, `7` CULT_OVER); total `189` baris memiliki `evidence_text` di `train` dan `105` pasangan persis ada di `train` (mayoritas dari 100 baris audit `train`).

### Temuan #3 — Audit Forensik 3 Pasang Konflik Label
1. `train` `NC16K_01393` (`CONTRADICTED`, `H_W04`) vs `train` `NC16K_09468` (`UNSUPPORTED`, `CF_01`) — *"Pulau Samosir terletak di tengah Danau Toba."* Bukti hanya membahas pemekaran Kabupaten Toba Samosir (UU No. 36/2003) → ground truth: **`UNSUPPORTED`**.
2. `train` `NC16K_07145` (`CONTRADICTED`, `H_B13`) vs `train` `NC16K_11667` (`UNSUPPORTED`, `MH_30`) — *"Sebagian besar atap Rumah Gadang kini telah berganti menjadi seng."* Bukti menyebut *"banyak berganti dengan atap seng"*, bukan *"sebagian besar"* → ground truth: **`UNSUPPORTED`**.
3. `train` `NC16K_10183` (`CONTRADICTED`, `L_B08`) vs `test` `NC16K_14426` (`SUPPORTED`, `H_W05`) — *"Gunung Bromo berada di Jawa Timur."* Kalimat pertama bukti eksplisit menyatakan gunung berapi aktif di Jawa Timur → ground truth: **`SUPPORTED`** (baris `train` salah label akibat re-alignment `_align_evidence_top_k()`). Saat diuji pada `NC16K_14426`: `mDeBERTa-v3` (`p=0.8400`), `IndoBERT-large` (`p=0.8220`), dan `XLM-R` (`p=0.8777`) tetap memprediksi `SUPPORTED` benar; hanya `IndoBERT-base` meleset ke `CONTRADICTED` (`p=0.5170`).
- **Status di Google Form Task A:** **`0`** dari keenam ID konflik tersebut masuk ke Task A.

### Temuan #4 — Dominasi Sintetis `CULTURAL_OVERGEN` & *Claim-Only Shortcut Probe* (Temuan Paling Krusial)
- **Proporsi sintetis:** `560/634` (`88,3%` train) dan `140/151` (`92,7%` test) adalah `hard_negative_cultural_overgen` (`gpt-6-luna_synthetic`), sedangkan `natural_llm` hanya `74` (train) dan `11` (test).
- **Bias penanda *universal quantifier* (`seluruh Indonesia`, `semua suku`, `secara seragam`, `di seluruh`, `selalu`, dll.):**
  - `CULTURAL_OVERGEN` sintetis: **`99,6%`** train (`558/560`) dan **`98,6%`** test (`138/140`).
  - `CULTURAL_OVERGEN` natural: **`14,9%`** train (`11/74`) dan **`0,0%`** test (`0/11`).
  - `SUPPORTED` natural: **`1,5%`** train (`88/6.000`) dan **`1,8%`** test (`18/1.000`).
- **TF-IDF Claim-Only Probe (`0%` bukti):** 4c Acc `0.6730`, 4c Macro-F1 `0.6802`, Bin Macro-F1 `0.7266`; kelas `CULTURAL_OVERGEN` meraih P=`0.9032`, R=`0.9272`, **F1=`0.9150`** (`synthetic` recall **`97,86%`** vs `natural` recall **`27,27%`**).
- **Zero-Evidence Neural Probe (`evidence_text = ""`):**
  - `mDeBERTa-v3-base`: 4c Acc `0.3940`, 4c Macro-F1 **`0.3698`** (turun `−43,72 pp` dari `0.8070`), Bin Macro-F1 `0.4183`; `SUPPORTED` recall jatuh **`87,9% -> 8,4%`** (F1 `0.8656 -> 0.1540`) — membuktikan grounding inti benar-benar membaca bukti. Namun `CULTURAL_OVERGEN` sintetis (`n=140`) dengan bukti kosong tetap **`100,0%`** recall (`natural` `n=11`: emptyR `0.727`, fullR `0.364`).
  - `indobert_large`: 4c Acc `0.4345`, 4c Macro-F1 `0.4866`, Bin Macro-F1 `0.4323`; `CULTURAL_OVERGEN` syn emptyR **`0.986`** (fullR `1.000`), nat emptyR `0.182` (fullR `0.273`).
  - `xlmr_base`: 4c Acc `0.3885`, 4c Macro-F1 `0.4102`, Bin Macro-F1 `0.3927`; `CULTURAL_OVERGEN` syn emptyR **`1.000`** (fullR `1.000`), nat emptyR `0.455` (fullR `0.364`).
  - `indobert_base`: 4c Acc `0.4400`, 4c Macro-F1 `0.4810`, Bin Macro-F1 `0.4884`; `CULTURAL_OVERGEN` syn emptyR **`0.950`** (fullR `0.986`), empty F1 **`0.9210`** vs full `0.9338`, nat emptyR `0.091` (fullR `0.273`).
- **Irisan `Natural-Only` (`n=1.664`) vs `Synthetic-Only` (`n=336`) pada `mDeBERTa-v3-base`:**
  - Deteksi biner `Natural-Only`: Binary Macro-F1 = **`0.8303`** vs Zero-Shot `0.6515` (**`+17.88 pp`**); `11/11` `CULTURAL_OVERGEN` natural tertangkap sebagai halusinasi (`4` `CULTURAL_OVERGEN`, `7` `UNSUPPORTED`, `0` `SUPPORTED`).
  - Klasifikasi halus 4-kelas `Natural-Only`: Macro-F1 turun ke **`0.5435`** (vs `0.9803` `Synthetic-Only`) karena *recall* minoritas natural rendah (`CONTRADICTED` natural **`12,9%`** vs sintetis `95,7%`; `CULTURAL_OVERGEN` natural **`36,4%`** vs sintetis `99,3%`).
- **Bias Stress Suite `evaluate_verifiers.py` baris 303–306:** memakai irisan berurutan `[:100]` / `[:25]` alih-alih sampling acak terstratifikasi.

---

## 3. Arsitektur & Tahapan Eksekusi Opsi 2 (Fase V2-0 s.d. V2-6)

### Fase V2-0 — Backup Artefak v1 & Pre-Flight Check (`$0.00`, ~2 menit)
1. Salin snapshot artefak v1 ke `research/results/archive_v1/`:
   - `research/dataset_16k/dataset_card_stats.json`, `train.jsonl`, `val.jsonl`, `test.jsonl`, `hard_neg_meta.json` (atau minimal ringkasan statistik + `test.jsonl` jika menghemat ruang).
   - `research/results/verifier_training_logs.json`, `verifier_benchmark_results.json`, `indonli_generalization.json`, `verifier_injection_results.json`.
   - `research/results/s3_local_end2end.jsonl`, `s3_local_judge_reqs.jsonl`, `s3_local_judge_outputs.jsonl`, `s3_local_evaluated_metrics.csv`, `s3_local_nli_scores.csv`, `s3_local_comparison_summary.json`.
   - `research/results/human_eval_taskA_gold_test.csv`, `human_eval_taskA_v3_key.json`, `human_eval_taskB_local_sheet.csv`, `human_eval_taskB_local_key.json`.
2. Pre-flight check: pastikan CUDA RTX 4070 aktif serta variabel `OPENAI_API_KEY` dan `GEMINI_API_KEY` tersedia di `.env` (tanpa mencetak isi key).

### Fase V2-1 — Upgrade `src/evaluation/build_training_dataset.py` ke v2 (`~$0.15–$0.35` OpenAI, ~6–10 menit)
1. **URL + Chunk-Hash Connected-Component Group Split:**
   - Ganti `_stratified_topic_split()` dengan *union-find* atas `source_urls` DAN MD5 hash teks chunk (`>=100` karakter) untuk seluruh `230` topik *in-domain* (`106` klaster independen).
   - Klaster besar (`>5` topik) dikunci di `train` agar `val` dan `test` mencakup entitas independen yang beragam.
   - Hasil uji *dry-run* 20 Desember 2026: **`Train 165 topik` (87 klaster, `12.840` pos, `5.839` neg)**, **`Val 28 topik` (9 klaster, `2.380` pos, `995` neg)**, **`Test 37 topik` (10 klaster, `3.694` pos, `1.534` neg)** — **`0` URL overlap & `0` `evidence_text` overlap** lintas ketiga split.
2. **Reuse Klasifikasi Negatif Natural (`$0.00`):**
   - Peta ulang label 3-kelas natural (`UNSUPPORTED / CONTRADICTED / CULTURAL_OVERGEN`) dari `research/dataset_16k/prep_pool_cache.json` + `research/dataset_16k/batch_prep_outputs.jsonl` (`neg_cls|*`) berdasarkan pasangan ter-normalisasi `(topic_id, claim_text.lower())`, tanpa memanggil ulang OpenAI untuk klasifikasi negatif natural.
3. **Global Deduplication & Conflict Purging:**
   - Buang seluruh duplikat persis `(evidence_text, claim_text)` secara global (intra- maupun lintas-split) serta seluruh pasangan yang memiliki `>1` label berbeda (termasuk 3 kasus konflik v1).
   - Tambahkan *hard assertions* wajib di `finalize_dataset()`:
     - `0` topic overlap lintas split
     - `0` Wikipedia URL overlap lintas split
     - `0` `evidence_text` overlap lintas split
     - `0` exact `(evidence_text, claim_text)` duplicate global
     - `0` label conflict global
4. **Debiased Hard-Negative & Counter-Shortcut Synthesis (`gpt-6-luna` Sync, `reasoning_effort="none"`, wajib `--dry-run` dulu, budget guard `<= USD 1.00`):**
   - **~`800` *debiased* `CULTURAL_OVERGEN` (`560` train / `100` val / `140` test):** larang frasa klise (*seluruh Indonesia*, *semua suku*, *secara seragam*, *di seluruh daerah*, *se-Indonesia*, *semua daerah*, *wajib*, *selalu*) pada system prompt + *post-filter* regex otomatis sehingga rasio *universal quantifier* `<25%` (sejajar natural `14,9%`). Diversifikasi ke 5 subtipe alami: (a) ekspansi makro-pulau/etnis, (b) salah atribusi provinsi tetangga, (c) klaim ikon nasional/Nusantara tanpa bukti, (d) frasa jamak generalis halus, (e) perluasan cakupan historis/praktik halus.
   - **~`350–450` *adversarial counter-shortcut* `SUPPORTED`:** ambil dari bukti Wikipedia yang memang secara sah memuat pernyataan cakupan luas (*umumnya*, *masyarakat*, *Nusantara*, *seluruh*, *Indonesia*), lalu verifikasi ketat agar 100% *entailed* oleh bukti — memaksa model membaca `evidence_text` alih-alih menebak dari kata kunci klaim.
   - **~`800` *natural-style subtle* `CONTRADICTED` & `UNSUPPORTED`:** gaya bahasa editorial alami setara keluaran LLM nyata tanpa pola template seragam.
5. **Quality Gate V2-1 (Wajib Lulus Sebelum Training):**
   - `total_rows = 16.000` (`12.000 / 2.000 / 2.000`), biner tepat `50:50`.
   - `0` topic overlap, `0` URL overlap, `0` `evidence_text` overlap, `0` exact duplicate, `0` label conflict.
   - Rasio *universal quantifier* pada `CULTURAL_OVERGEN` `< 25%` di `train` maupun `test`.
   - Uji awal TF-IDF Claim-Only `CULTURAL_OVERGEN` F1 turun tajam dari `0.9150`.

### Fase V2-2 — Retrain 4 Backbone Lokal di RTX 4070 (`$0.00`, ~1 jam 45 menit)
```powershell
$env:HF_HUB_DISABLE_XET="1"
.\venv\Scripts\python.exe src\evaluation\train_local_verifier.py --all-four
```
- Tetap gunakan safeguard terbukti: `dtype=torch.float32`, `use_kernels=False`, `torch.amp.autocast("cuda", dtype=torch.bfloat16)`, `truncation="only_second"`, `max_length=512`, seed `42`, dan *post-hoc Temperature Scaling*.
- 4 backbone terkunci: `indobert_base` (~11 mnt), `xlmr_base` (~13 mnt), `mdeberta_v3_base` (~36 mnt), `indobert_large` (~44 mnt).

### Fase V2-3 — Evaluasi Multi-Benchmark + Sensitivity & Shortcut Probe (`$0.00`, ~15 menit)
1. Perbarui `_eval_injection_5class()` di `src/evaluation/evaluate_verifiers.py` agar sampling `100` `SUPPORTED` dan `25` per kelas halusinasi menggunakan `random.Random(42)` terstratifikasi (bukan irisan berurutan `[:25]`).
2. Tambahkan fungsi audit *Natural-vs-Synthetic + Claim-Only TF-IDF + Zero-Evidence Neural Probe* ke `evaluate_verifiers.py` yang menyimpan hasil ke `research/results/dataset_v2_shortcut_and_integrity_audit.json`.
3. Jalankan:
```powershell
.\venv\Scripts\python.exe src\evaluation\evaluate_verifiers.py --eval-indonli --eval-injection
```

### Fase V2-4 — Re-Run End-to-End `S3-Surgical-Local` v2 + Judging (`~$0.08` OpenAI + `$0.00` Gemini Free Tier, ~25 menit)
1. Pastikan file `s3_local_*` v1 sudah diarsipkan di `research/results/archive_v1/`, lalu hapus/kosongkan target output baru.
2. Jalankan `S3-Surgical-Local` pada seluruh topik *held-out* v2 (`37` topik 100% URL-disjoint) memakai verifier lokal v2 terbaik (`<best_backbone>`):
```powershell
.\venv\Scripts\python.exe src\evaluation\experiment_runner.py `
  --arms S3-Surgical-Local `
  --writer-model gemini/gemini-3.5-flash-lite `
  --held-out-only `
  --verifier-checkpoint research/models/<best_backbone> `
  --output research/results/s3_local_end2end.jsonl `
  --cooldown 3.0
```
3. Jalankan Judge 1 (`src/evaluation/openai_sync_judge.py`, `gpt-6-luna`, `reasoning_effort="none"`, `~$0.08` untuk ~111 request) dan Judge 3 (`src/evaluation/nli_judge.py`, GPU lokal `$0.00`).
4. Bangun ulang `research/results/s3_local_comparison_summary.json` melawan `B1`, `B2`, `S3-Prose`, `S3-Surgical` dari `research/results/evaluated_metrics.csv` (`$0.00` karena 250 topik baseline sudah tuntas).

### Fase V2-5 — Regenerasi Sheet Human Eval & Sinkronisasi Google Workspace v3.0 (`$0.00`, ~10 menit)
1. Regenerasi `research/results/human_eval_taskA_gold_test.csv` + `human_eval_taskA_v3_key.json` (otomatis dari `finalize`) dan `research/results/human_eval_taskB_local_sheet.csv` + `human_eval_taskB_local_key.json` (`statistical_analysis.py`).
2. Perbarui tab **Task A** dan **Task B-Local** pada Google Sheets Kit v3.0 (`1--iO8JEaEhwDUKBF64pQYkrki08UAorXO_pVfvh0zCw`) dalam mode **`RAW`** (wajib agar heading Wikipedia `== ... ==` tidak berubah menjadi `#ERROR!`).
3. Sinkronkan ulang **3 Google Form yang terdampak**: Form Task A (`420` klaim), Form Task B-Local (`24` pasang), dan Form Kalibrasi Utuh Dosen (`18` butir). *(Form Task B-API dan Task C tidak berubah.)*
4. Verifikasi **`0` `#ERROR!`** di Google Sheets maupun seluruh tampilan `/viewform`.

### Fase V2-6 — Perbaikan NLI Map, Update Grafik & Manuskrip JUTIF, & Commit `research` (`$0.00`, ~15 menit)
1. **Fix Temuan #1:** Perbarui mapping 3-kelas NLI menjadi **`CONTRA / CULT_OVER -> Contradiction`** di `src/evaluation/generate_jutif_figures.py` (baris 351), `src/evaluation/generate_jutif_manuscript.py`, dan `src/evaluation/generate_q1_manuscript_docx.py` (baris 1279).
2. **Perbarui angka/grafik/narasi v2:** Regenerasi `jfig03`, `jfig13`, `jfig14`, `jfig15`; perbarui Abstract, Section 2.3–2.4, Table 2, Table 7, Table 8, Section 3.4–3.5, Section 4.3 (*Threats to Validity* + transparansi evolusi v1→v2 & hasil *Shortcut Probe*), dan Section 5 Conclusion.
3. **Aturan Tunda Validasi Eksternal:** Tetap **JANGAN** menambahkan klaim validasi eksternal ke `Introduction` sampai data respons Google Form v3.0 terkumpul dan diproses!
4. Ekspor PDF via Microsoft Word COM (`export_jutif_rev3.ps1` / *SaveAs* PDF), audit `0` kebocoran markup/LaTeX, inspeksi visual halaman PNG kunci, salin ke `C:\Users\Farrel\Documents\everythingaboutdocs\`.
5. Perbarui `research/logs.md` (Entry #09) dan `MASTERCHAT_HANDOFF_ACV_RAG_JUTIF.md`, lalu *commit* bersih di branch lokal `research` (tanpa menyentuh `main` / produksi / remote magang).

---

## 4. Ringkasan Estimasi Biaya & Waktu

| Fase | API yang Dipakai | Estimasi Biaya | Estimasi Waktu |
|---|---|---:|---:|
| V2-0 Backup & Pre-Flight | Lokal | `$0.00` | ~2 menit |
| V2-1 Dataset v2 (Cluster Split + Debias + Dedup) | OpenAI `gpt-6-luna` Sync (`--dry-run` dulu) | `~$0.15–$0.35` | ~6–10 menit |
| V2-2 Retrain 4 Backbone Lokal | GPU RTX 4070 | `$0.00` | ~1 jam 45 menit |
| V2-3 Evaluasi + IndoNLI + Stress + Shortcut Probe | GPU RTX 4070 | `$0.00` | ~15 menit |
| V2-4 Re-Run `S3-Surgical-Local` + Judging | Gemini Free Tier + OpenAI `gpt-6-luna` Sync + GPU | `~$0.08` | ~25 menit |
| V2-5 Sinkronisasi Google Sheets & 3 Form v3.0 | Google Workspace | `$0.00` | ~10 menit |
| V2-6 Update Grafik, DOCX/PDF JUTIF, Visual Audit & Commit | Lokal (Word COM) | `$0.00` | ~15 menit |
| **TOTAL** | **Sisa saldo OpenAI `~$2.01` (cap disetujui `<= USD 1.00`)** | **`~$0.25–$0.50`** | **`~2,5–3 jam`** |

---

## 5. Checklist Mulai Besok Pagi

- [ ] Pastikan laptop terhubung *charger* dan mode *sleep* dimatikan selama pelatihan ~2 jam.
- [ ] Jalankan **V2-0** (backup v1 ke `archive_v1/` + cek CUDA & env keys).
- [ ] Jalankan **V2-1** dengan `--dry-run` terlebih dahulu, verifikasi estimasi biaya `< USD 1.00`, lalu jalankan sintesis & *assertions* Gate V2-1.
- [ ] Jalankan **V2-2** (`--all-four`), **V2-3**, dan **V2-4**.
- [ ] Sinkronkan **V2-5** (3 Google Form terdampak, mode `RAW`, `0` `#ERROR!`) sebelum tautan dibagikan ke pengecek eksternal / Dosen.
- [ ] Selesaikan **V2-6** (fix mapping NLI, update angka/tabel/grafik, ekspor Word COM PDF, audit visual, commit di `research`).
- [ ] *(Terpisah, setelah rater eksternal mengisi Form v3.0):* jalankan `statistical_analysis.py --human-irr --v3`, baru tambahkan klaim validasi eksternal ke `Introduction` dan bagian hasil terkait.
