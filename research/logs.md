# Research Lab Notebook & Decision Log (`logs.md`)

Dokumen ini mencatat secara kronologis seluruh proses berpikir ilmiah, perubahan perencanaan, hambatan teknis/kuota, keputusan metodologis, catatan bimbingan dosen, dan temuan sementara selama pelaksanaan penelitian.  
*(Catatan: Semua perubahan pada rencana wajib disinkronkan dengan [`RESEARCH_IMPLEMENTATION_PLAN.md`](./RESEARCH_IMPLEMENTATION_PLAN.md)).*

---

## [2026-11-26] Entry #01 — Audit Awal Repositori, Inventaris Data Produksi, & Isolasi Branch `research`

### Kondisi & Temuan Lapangan
* **Status Sistem Magang (`main`, commit `38d2599`):** Pipeline otomasi harian Travelista.id sudah berjalan stabil di produksi (GitHub Actions cron 21:15 WIB H-1, Supabase PostgreSQL + `pgvector`, Next.js CMS webhook, Streamlit dashboard).
* **Inventaris Data Produksi Riil di Supabase (Read-Only Check):**
  * Tabel `daily_auto_articles`: **60 artikel** (28 Okt – 25 Nov 2026) lintas 4 genre (*Kuliner*: 15, *Budaya*: 13, *Sejarah*: 17, *Wisata*: 15).
  * Tabel `langchain_pg_embedding`: **4.824 chunks** terindeks.
  * *Checker 1 Convergence Rate*: **54/60 (90,00%)** (30 lulus iterasi 1, 13 iterasi 2, 11 iterasi 3, 6 gagal).
  * *Checker 2 Pass Rate*: **58/60 (96,67%)**; rata-rata skor SEO **98,27/100** ($n=49$); skor Vision **90,33/100** ($n=60$, 100% `wikimedia_real`).
  * **Anomali Temuan Awal (Berharga untuk Error Analysis):** 5 dari 6 kegagalan Checker 1 terjadi pada pasangan `gemini/gemini-3.5-flash` $\rightarrow$ `cohere/command-a-plus-05-2026` (26/31 = 83,9%; rata-rata 245,8 dtk), sedangkan `gemini/gemini-3.5-flash` $\rightarrow$ `groq/openai/gpt-oss-120b` mencatat **12/12 (100%)** kelulusan dengan rata-rata 1,50 iterasi dan 144,9 dtk.
* **Hambatan / Gap Kritis yang Ditemukan:**
  1. `src/evaluation/ablation_study.py` rusak (signature `search_context` tidak cocok) dan `ablation_study_results.csv` hanya berisi 3 soal mainan dari Sep 2026 (`0.0` faithfulness).
  2. `src/evaluation/ragas_eval.py` masih mock 2 baris, dan paket `ragas` di Python 3.14 mengalami error impor `langchain_community.chat_models.vertexai`.
  3. Data produksi 60 artikel tidak menyimpan `retrieved_context` maupun `draft_v1`, sehingga *RAGAS Faithfulness* eksak dan *Correction Efficacy* ($\Delta$) tidak bisa dihitung mundur dari DB produksi.
  4. `ResilientChatModel` melakukan *silent failover* di produksi tanpa mengubah label model yang tercatat di DB (tidak boleh terjadi pada eksperimen riset).

### Keputusan & Aksi
* Membuat branch terpisah **`research`** (`126f61e`) agar eksperimen riset 100% terisolasi dari otomasi magang di `main`.
* Mengekspor ringkasan produksi secara *read-only* ke `research/results/production_longitudinal_summary.md` & `.csv`.
* Membangun fondasi awal modul evaluasi terisolasi (`src/evaluation/`).

---

## [2026-11-27] Entry #02 — Penetapan Strategi "Beyond SINTA 1 (Scopus Q1)", Skala 250 Topik, & Strategi Anggaran

### Analisis Literatur SOTA 2024–2026 & Proses Berpikir
* **Masalah Kritis di Standar Q1:** Penelusuran literatur terbaru menunjukkan bahwa *Full-Prose Writer–Reviewer Loop* biasa rentan terhadap:
  1. *Self-Preference & Perplexity Familiarity Bias* (Panickssery et al., NeurIPS 2024; Wataoka et al., 2025).
  2. *Rhetorical Confirmation Bias* ketika Reviewer melihat prosa utuh Writer (*MARCH*, 2025/2026 — solusinya: **Information Asymmetry**).
  3. *Multi-Agent Systemic Failures & Token Bloat* (*MAST*, Cemri et al., UC Berkeley 2025: 41%–86,7% tingkat kegagalan; *full rewrite* berisiko merusak klaim yang awalnya benar).
  4. *Data Contamination* pada benchmark Wikipedia populer dan penalti tidak adil terhadap prosa naratif (*VeriScore*, Song et al., 2024).

### Hambatan Nyata yang Diidentifikasi
1. **Tidak Ada Penilai dari Travelista:** Tim redaksi Travelista terlalu sibuk sehingga tidak bisa menjadi evaluator *human review*. Penilai tunggal dari dosen pembimbing saja tidak dapat dihitung Cohen's $\kappa$ dan berisiko *co-author bias*.
2. **Keterbatasan Dana Riset & Risiko Saldo OpenRouter Tercampur:** Tidak ada anggaran riset khusus, sementara akun OpenRouter dipakai di beberapa proyek lain (saldo wallet bersifat *account-wide* sehingga berisiko tersedot proyek lain jika tidak diatur *per-key limit*).
3. **Ketersediaan Saldo OpenAI Eksisting:** Pengecekan dashboard `platform.openai.com` menunjukkan saldo bersih **US\$5,00** (`US$0,00 / US$5,00` terpakai) dengan akses **Batch API (diskon 50%)** dan model efisien `gpt-6-luna` (\$0,05/1M in, \$0,25/1M out Batch) serta `gpt-4o-mini` (\$0,075/\$0,30 Batch).
4. **Tekanan Waktu vs Kualitas:** Keinginan selesai cepat (~1 bulan) berbenturan dengan batasan *free tier* generasi pada skala 250 topik dan koordinasi anotasi manusia.

### Keputusan Final yang Dikunci (Menunggu Persetujuan Dospem)
1. **Pemisahan 2 Paper:**
   * **Paper 1 (Sekarang):** Fokus *Textual Long-Form RAG* — **`ACV-RAG`** (*Information-Asymmetric Claim-Level Cross-Model Verification + Surgical Patching + Zero-Regression Guard + Inline Citation*) + Benchmark Publik **`NusantaraFact-250`** (5 strata termasuk *Long-Tail* & *Counterfactual Context-Conflict*) + *Longitudinal MAST Failure Study* ($N=60$).
   * **Paper 2 (Berikutnya):** Fokus *Multimodal Cultural & Visual Grounding* (`Image Hunter + Vision Reviewer`).
2. **Desain Eksperimen *Two-Tier* ($N=250$):** Tier 1 penuh ($N=250 \times 4$ arm inti: `B1`, `B2`, `S3-Prose`, `S3-Surgical`) + Tier 2 mendalam ($N=80$: `B0`, `B3` Best-of-N *iso-budget*, `S2` Same-Model, matriks $3 \times 3$, dan 200 kasus *Hallucination Injection*). Menggunakan *Frozen Corpus Snapshot* untuk reproduksibilitas penuh.
3. **Skema Biaya Optimal (\$0 Pengeluaran Baru di Awal):**
   * Generasi pakai *Free Tier* (`Gemini Flash`, `Groq`, `Cohere`) dengan *auto-resume* ter-pacing.
   * *Dual-Judge*: **Judge 1** pakai saldo OpenAI eksisting (\$5,00) via **OpenAI Project terpisah (cap \$4,00)** + **Batch API (`gpt-6-luna` / `gpt-4o-mini`)** (~estimasi < \$1,50 untuk seluruh 250 topik + kalibrasi subset model lebih besar ~\$2,00) + **Judge 2 lokal gratis** (`mDeBERTa-v3-base-xnli-multilingual`).
   * Tidak melakukan top-up OpenRouter di tahap awal agar tidak tercampur proyek lain.
4. **Solusi Human Evaluation:** Rekrut **2–3 penilai independen kampus (non-co-author)** untuk tugas ringan ~90 menit (240 *atomic claim micro-annotation* + 24 pasang artikel *blind*), dengan **Dosen Pembimbing sebagai *Protocol Validator & Adjudicator***.
5. **Timeline Quality-First:** Mengunci target **6–7 minggu** dengan 6 fase dan *Go/No-Go Quality Gates* (Pilot $N=12$ wajib lulus sebelum skala 250).
6. **Status Coding:** **BELUM mulai coding** di Fase 2 sampai dokumen perencanaan direview dan disetujui oleh pengguna & Dosen Pembimbing.

---

## [2026-11-27] Entry #03 — Eksekusi & Verifikasi Fase 1 (`NusantaraFact-250` + *Frozen Corpus*) dan Fase 2 (`ACV-RAG` + Baselines + Dual-Judge)

### Progres & Artefak yang Berhasil Dibangun (Branch `research`)
1. **Fase 1 — Kurasi Korpus Terbekukan (`NusantaraFact-250`):**
   * `research/benchmark_250.json`: **250 kasus uji terstratifikasi** (100 *Head*, 80 *Long-Tail Nusantara*, 30 *Multi-Hop*, 20 *Adversarial Out-of-Context*, 20 *Counterfactual Context-Conflict*).
   * `src/evaluation/build_frozen_corpus.py` & `research/frozen_corpus_250.jsonl`: Seluruh dokumen Wikipedia ID dibekukan sekali (memanfaatkan 182 artikel pre-cache *read-only* dari `pgvector` + API MediaWiki & HTML CDN fallback).
   * `research/retrieval_gold_40.json`: 40 *gold retrieval queries* (10 per genre).
   * **Gate 1 Audit (`gate1_corpus_audit.json`) LULUS (`gate1_passed: true`):** 230/230 topik *in-domain* & *counterfactual* memiliki $\ge 2$ sumber URL unik valid (`missing_sources_topics = []`).
2. **Fase 2 — Implementasi Terisolasi di `src/evaluation/`:**
   * `retrieval_baselines.py`: Indeks *in-memory* Dense (`paraphrase-multilingual-MiniLM-L12-v2`) + BM25 + Reciprocal Rank Fusion + opsi Cross-Encoder Reranker + evaluasi `Precision@k, Recall@k, MRR, NDCG@k`.
   * `surgical_verifier.py`: Implementasi **ACV-RAG (`S3-Surgical`)** — *Grounded Inline-Citation Writer*, *VeriScore-style Claim Decomposer*, *Information-Asymmetric Cross-Model Checker* (buta terhadap prosa utuh), *Localized Surgical Patcher*, dan *Zero-Regression Diff Guard* (`VAP`, `SEE`, `Regression Rate`).
   * `experiment_runner.py` & `ablation_study.py`: Mendukung 7 arm (`B0`, `B1`, `B2`, `B3` Best-of-3, `S2`, `S3-Prose`, `S3-Surgical`) di atas *Frozen Corpus* tanpa *silent failover*.
   * `openai_batch_judge.py`: Pipeline **OpenAI Batch API (diskon 50%)** untuk `gpt-6-luna` / `gpt-4o-mini` lengkap dengan proteksi *budget cap* \$4,00 dan evaluasi *Counterfactual Adherence Rate (CAR)*.
   * `nli_judge.py`: Judge 2 non-LLM lokal berbasis `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` (\$0).
   * `hallucination_injection.py`: Diperluas ke **5 kelas halusinasi** termasuk `cultural_overgeneralization`.
   * `statistical_analysis.py`: Ditambah koreksi *Holm-Bonferroni* untuk uji *Wilcoxon* ganda.

### Hambatan & Perbaikan Selama Fase 1–2
* **Hambatan 1 (Wikimedia Rate Limit Burst):** Pemanggilan 6 thread paralel memicu *throttling* Wikipedia dan sempat meng-cache hasil kosong (`urls=0`). **Solusi:** Menurunkan worker ke 2 dengan *HTTP Keep-Alive*, *429 exponential backoff*, dan menonaktifkan cache untuk hasil gagal $\rightarrow$ seluruh 230 topik tuntas dengan $\ge 2$ sumber.
* **Hambatan 2 (Bug `NDCG@k > 1.0` pada Chunk Retrieval):** Pada pengujian awal `retrieval_baselines.py`, `NDCG@10` sempat melebihi `1.0` (`1.17`–`1.63`) karena beberapa chunk berasal dari 1 URL *gold* yang sama sementara pembagi `IDCG` memakai jumlah URL unik. **Solusi:** Memisahkan *chunk-level* `Precision@k` dari *deduplicated URL-level* `Recall@k, MRR, NDCG@k` sehingga seluruh metrik terikat ketat di `[0.0, 1.0]`.

### Hasil Uji Awal ($0 API Cost) & Verifikasi Gate 2
* **Hasil Benchmark Retrieval Awal (`retrieval_gold_40.json`, $k=10$, mode `--no-cross-encoder`):**
  * `B1_Dense`: `Precision@10 = 0.5025`, `Recall@10 = 0.5667`, `MRR = 0.7750`, `NDCG@10 = 0.5960`.
  * `B2_Hybrid_Rerank` (BM25 + Dense RRF): `Precision@10 = 0.7325`, `Recall@10 = 0.7750`, `MRR = 0.9250`, `NDCG@10 = 0.7926`.
* **Gate 2 Verification:** `py_compile` (11 file) lulus (`exit=0`), seluruh unit test offline *ACV-RAG*, 5-class injection, counterfactual adherence, Holm-Bonferroni, dan Batch API JSONL builder lulus (`GATE_2_ALL_UNIT_TESTS_PASSED`), serta `git diff main` pada seluruh file produksi = **0 perubahan**.

### Langkah Berikutnya (Menunggu Izin User)
* Masuk ke **Fase 3 (Gate 3 Pilot Audit $N=12$)** dengan menjalankan 12 topik terstratifikasi + estimasi biaya OpenAI Batch API sebelum membuka eksekusi skala penuh 250 topik.

---

## [2026-11-27] Entry #04 — Gate 3 Pilot Audit ($N=12 \times 4 = 48$ Runs) + Dual-Judge (`OpenAI Batch` & `mDeBERTa NLI`)

### Kondisi & Progres Saat Ini
1. **Eksekusi Pilot Seragam (`48/48` run selesai, `0` error) ke `research/results/pilot_runs.jsonl`:**
   * Pasangan model eksperimen terkunci (`strict_model=True`, 0 failover): **Writer/Decomposer/Grader** = `gemini/gemini-3.5-flash-lite` (`5,5s`/call, terpisah dari kuota `gemini-3.5-flash` produksi magang), **Cross-Model Reviewer/Asymmetric Checker** = `groq/openai/gpt-oss-120b`.
2. **Evaluasi Dual-Judge:**
   * **Judge 1 (OpenAI Batch API, `gpt-6-luna`):** Batch `batch_6b098d165d34819087e54a001a6b30c2` tuntas **75/75 request sukses** (`0,00%` *JSON parse error*). Biaya aktual = **`$0,0447`** (`169.231` in + `144.892` out token); proyeksi penuh 250 topik $\times$ 4 arm = **~$0,93** (atau **~$1,63** untuk 7 arm) — sangat aman di bawah batas `$4,00`.
   * **Judge 2 (Local NLI, `mDeBERTa-v3-base-xnli`):** Mengoptimasi `nli_judge.py` dengan *batched CPU inference* & *focused 2-sentence evidence window* (`max_length=224`, 12 kalimat merata per artikel), memproses 48/48 artikel (\$0).
3. **Hasil Awal Pilot (`N=12` topik per arm):**
   * `B1` (Dense RAG): Faithfulness `0,8626`, NLI Entail `0,5486`, Relevance `0,8075`, CAR `100%`, OOC `100%`.
   * `B2` (Hybrid+Rerank): Faithfulness `0,8218`, NLI Entail `0,4375`, Relevance **`0,8708`**, CAR `100%`, OOC `100%`.
   * `S3-Prose` (Cross-Model Full Prose): Faithfulness `0,8228`, NLI Entail `0,4861`, Relevance `0,7825`, **CAR turun ke `50%` (1/2)**, OOC `100%`.
   * **`S3-Surgical` (ACV-RAG):** Faithfulness **`0,9448` (`+12,2 poin` vs `S3-Prose`/`B2`)**, NLI Entail **`0,7569` (`+27,1 poin` vs `S3-Prose`)**, `vap_final = 1,0000`, `cit_prec = 1,0000`, CAR **`100%`**, OOC **`100%`**, Relevance `0,7192`.
   * **Korelasi Cross-Judge ($N=40$ non-OOC):** Pearson $r = 0,7590$ ($p = 1,38 \times 10^{-8}$), Spearman $\rho = 0,7311$ ($p = 8,44 \times 10^{-8}$).
   * **Exploratory Paired Wilcoxon (`S3-Surgical` > Baseline, $N=12$):** vs `B1` $p = 0,0195$; vs `B2` $p = 0,00098$; vs `S3-Prose` $p = 0,00586$.

### Hambatan / Anomali yang Ditemukan & Solusi
1. **Kuota & Stabilitas Provider Free-Tier:** `gemini-3.5-flash` terkena kuota harian 429; `gemini-3-flash-preview` habis ~20 RPD; `gemini-3.1-flash-lite` lambat (60–190s); `cohere/command-a-plus-05-2026` mengalami putus soket `WinError 10054`. **Solusi:** Mengunci pasangan cepat & stabil **`gemini/gemini-3.5-flash-lite` + `groq/openai/gpt-oss-120b`** (dan `groq/qwen/qwen3.8-27b` sebagai cadangan).
2. **Parameter Model Baru OpenAI (`gpt-6-luna`):** Menolak `max_tokens` dan `temperature=0.0`. **Solusi:** Menyesuaikan `openai_batch_judge.py` dan `_eval_utils.py` agar hanya mengirim `temperature=0.0` pada model `gpt-4*`.
3. **3 Perbaikan Teknis Teridentifikasi Sebelum Fase 4 (lihat `research/results/pilot_audit.md`):**
   * *Trade-off Relevance (`0,7192`):* `ACV_WRITER_SYSTEM_PROMPT` terlalu ensiklopedis sehingga `gpt-6-luna` memberi skor relevansi wisata lebih rendah dibanding `B1/B2` (yang justru berhalusinasi tips wisata dari memori parametrik). Perlu penyesuaian prompt agar menyorot sudut pandang wisata/kuliner/budaya **yang ada di konteks**.
   * *Granularitas Decomposer (`10–14` vs `23–39` klaim Judge):* Naikkan target klaim Decomposer ke `16–22` klaim agar klaim halus yang belum didukung ikut terjaring di Iterasi 1.
   * *False Regression Jitter (`H_B01` `reg_rate=0,30` padahal 5/5 paragraf identik):* Akibat variasi parafrase LLM Decomposer di Iterasi 2 + pembatas `"***"` dianggap paragraf. Perlu filter pembatas pendek di `_split_body_and_refs` dan *paragraph-anchored regression check*.

### Keputusan & Langkah Berikutnya
* **Gate 3 Pilot Audit dinyatakan LULUS** (error parsing `0,00%`, 0 failover siluman, biaya `$0,0447`, sinyal statistik kuat di kedua Judge).
* **Menunggu persetujuan user** untuk menerapkan 3 perbaikan minor di `surgical_verifier.py` lalu langsung meluncurkan **Fase 4 (Eksekusi Penuh 250 Topik Tier 1 + Tier 2)** beserta *OpenAI Batch Judge*.

---

## Template Catatan Berikutnya (Salin untuk Setiap Sesi / Bimbingan)

```markdown
## [YYYY-MM-DD] Entry #XX — [Judul Singkat Aktivitas / Bimbingan]

### Kondisi & Progres Saat Ini
* ...

### Hambatan / Anomali yang Ditemukan
* ...

### Keputusan & Perubahan Rencana
* ... *(Catat jika ada pembaruan pada `RESEARCH_IMPLEMENTATION_PLAN.md`)*

### Langkah Berikutnya
* ...
```


---

## [2026-11-30] Entry #05 — Tuntas Fase 4 Penuh (`N=250` Tier 1 + `N=80×7` Tier 2 + `3×3` Cross-Model + `200` Injeksi Halusinasi) & Siap Bimbingan Dospem (`Gate 4 LULUS`)

### Kondisi & Progres Saat Ini
1. **Penyelesaian Seluruh Generasi Eksperimen Fase 4 (`1.600` Run Artikel Terisolasi di `research`):**
   * **Tier 1 Penuh (`ablation_runs.jsonl`):** **1.000/1.000 run tuntas** ($N=250 \times 4$: `B1`, `B2`, `S3-Prose`, `S3-Surgical`), tanpa *failover* siluman; konvergensi `S3-Surgical` mencapai **232/250 (92,8%)**, `vap_final = 0,9948`, `regression_rate = 0,93%`, `paragraph_preservation_rate = 93,87%`.
   * **Tier 2 (`tier2_ablation_80.jsonl`):** **240/240 run tuntas** ($N=80 \times 3$: `B0`, `B3` Self-RAG, `S2` Same-Model).
   * **Cross-Model `3×3` (`cross_model_all_360.jsonl`):** **360/360 run tuntas** lintas 9 pasangan (`gemini-3.5-flash-lite` $\times$ `gpt-oss-120b` $\times$ `qwen3.8-flash`); kandidat `cohere/command-a-plus-05-2026` didrop dari matriks karena kebocoran *CoT* Inggris dan `vap=0,0`, digantikan oleh `qwen3.8-flash`.
   * **Retrieval Gold (`retrieval_baseline_comparison.json`, $N=40, k=10$):** `B2 Hybrid+Reranker` mencetak `P@10 = 0,9100`, `R@10 = 0,7667`, `MRR = 0,9875`, `NDCG@10 = 0,9286` vs `B1 Dense` (`0,5025 / 0,5667 / 0,7750 / 0,5960`). Fix *RRF* pada `retrieve_corrective` berhasil menurunkan *false refusal* *in-domain* dari `24,78%` (`57/230` di `B1`) menjadi `0,43%–0,87%`.
2. **Evaluasi Triangulasi 3-Judge (`2.969` Request OpenAI `0,00%` Parse Error + `1.240` Local NLI):**
   * **Judge 1 (`gpt-6-luna`, `evaluated_metrics.csv` & `tier2_combined_7arms.csv`):**
     * Tier 1 ($N=250$): `S3-Surgical` **`0,8597`** vs `S3-Prose` `0,8074` (**$+5,23\text{ pp}$**, $p_{\text{holm}} < 10^{-10}$, $\delta = 0,3384$), `B2` `0,7941` (**$+6,56\text{ pp}$**, $p_{\text{holm}} < 10^{-10}$, $\delta = 0,4043$), `B1` `0,8196` (atau **`0,7393` vs `0,8467` = $+10,74\text{ pp}$** pada artikel non-refusal) — Friedman $\chi^2 = 88,18, p < 10^{-16}$.
     * 7-Arm Matched ($N=80 \times 7$): `S3-Surgical` **`0,8782`** vs `B3 Self-RAG` `0,8122` (**$+6,60\text{ pp}$**, $p = 10^{-6}$, $\delta = 0,4155$, **hemat token `13.779` vs `14.115`**) vs `S2` `0,8065` vs `B0` `0,0000` (Friedman $\chi^2 = 226,91, p < 10^{-16}$).
   * **Judge 2 Calibration (`gpt-6.2-sol` Batch, $N=60$):** `S3-Surgical` **`0,9263`** vs `S3-Prose` `0,8720` (`+5,43 pp`), `B2` `0,8625` (`+6,38 pp`); korelasi vs `gpt-6-luna` Pearson $r = 0,7188$ ($p = 1,0 \times 10^{-10}$), $\rho = 0,7294$, `MAE = 0,0534`.
   * **Judge 3 Local Non-LLM (`mDeBERTa-v3`, `1.000` Tier 1 + `240` Tier 2, `$0`):** Pada artikel substantif non-refusal Tier 1, `S3-Surgical` **`0,4842`** mengungguli `S3-Prose` (`0,3397`, **`+14,45 pp`**), `B2` (`0,3328`), dan `B1` (`0,3526`); $r = 0,5568$ ($p = 1,7 \times 10^{-82}$) vs `gpt-6-luna`.
   * **Cross-Model `3×3` ($N=360$):** Pair terbaik `gemini-3.5-flash-lite` $\times$ `gpt-oss-120b` (Faithfulness `0,9160`, Pass `92,5%`, `14.939` token); diagonal `gpt-oss × gpt-oss` membuktikan *self-preference leniency* (`47,5%` pass tertinggi di barisnya namun faithfulness terendah `0,6916`).
3. **5-Class Hallucination Injection (`200` Kasus) & MAST Taxonomy (`mast_taxonomy_summary.json`):**
   * *Body-only ACV* unggul di kelas semantik halus (`entity_swap 90% vs 65%`, `cultural_overgen 85% vs 70%`, 4-class recall `93,8% vs 83,8%`), namun sempat melewatkan `50%` `citation_tamper` karena footer dipisah. Penambahan guard `$0` `validate_footer_urls` di `surgical_verifier.py` dan `hallucination_injection.py` mengangkat deteksi `citation_tamper` menjadi **`100%` (`18/18` kasus teruji sebelum batas kunci OpenRouter)**.
   * Audit MAST mencatat `32,5%` regresi faithfulness di `B3 Self-RAG`, `31,1%` di `S3-Prose` terevisi, serta `10%` kegagalan/bypass pada `60` log produksi (`100%` melibatkan `cohere/command-a-plus-05-2026`).
4. **Deliverables Bimbingan Pagi & Paket Human Eval:**
   * 8 grafik 300 DPI (`research/results/figures/fig1...fig8`) seluruhnya ter-render dan terverifikasi visual bebas tumpang-tindih.
   * Paket *Human Evaluation* (`human_eval_taskA_claims.csv` 240 klaim, `human_eval_blind_sheet.csv` 24 pasang, `HUMAN_EVAL_PROTOCOL_GUIDE.md`) dan ringkasan eksekutif [`DOSPEM_BRIEF_SATSET.md`](./results/DOSPEM_BRIEF_SATSET.md) siap dipresentasikan (**0% data manusia difabrikasi**).

### Hambatan / Anomali Teknis & Mitigasi
1. **Stall Antrean OpenAI Batch (`623/625` Cross-Model):** `tier1_gpt6_luna` selesai penuh `1834/1834` setelah ~2,8 jam, sementara `crossmodel_gpt6_luna` terhenti >2 jam di `623/625`. **Mitigasi:** Membangun `src/evaluation/openai_sync_judge.py` (`gpt-6-luna`, `reasoning_effort=none`, parser teruji **100% exact match** terhadap CSV Batch Tier 2), menuntaskan `625/625` dalam ~2 menit (`$0,446`), terkalibrasi $r = 0,7017$ ($p = 4,5 \times 10^{-7}$) vs Batch standar. Total biaya OpenAI seluruh riset = **`$2,39`** dari saldo `$5,00`.
2. **Batas Kredit OpenRouter `$9,00`:** Tercapai pada sampel `88/100` saat verifikasi ulang *post-URL-guard* `hallucination_injection.py` (`task-1372`); tidak ada penambahan dana tanpa izin dan hasil lengkap $N=200$ (`task-1086`) tetap utuh sementara hasil `18/18` *citation_tamper* dicatat terpisah secara jujur di `hallucination_injection_acv_urlguard_88_log_summary.json`.

### Langkah Berikutnya (Fase 5 Human Eval & Fase 6 Penulisan)
* Minta persetujuan Dospem pagi ini atas `DOSPEM_BRIEF_SATSET.md` dan paket *Human Evaluation* (`Task A & B`), lalu distribusikan ke **2–3 penilai independen kampus** (~90 menit/penilai) dan jalankan `python src/evaluation/statistical_analysis.py --human-irr` setelah anotasi terkumpul.


---

## [2026-12-02] Entry #06 — Bimbingan Dospem & Pivot Strategis v3.0: Dari "Benchmark" ke Dataset Latih `NusantaraClaim-16K`, *Trainable ACV-RAG* (4 Backbone Lokal RTX 4070), Audit Sub-Genre, & Validasi Referensi

### Catatan Bimbingan Dosen Pembimbing
1. **Pergeseran Posisi Data (Benchmark $\rightarrow$ Dataset Latih):** Dospem menilai memposisikan `NusantaraFact-250` semata sebagai *"benchmark baru"* berisiko diragukan tingkat adopsinya di komunitas; Dospem menyarankan mengolahnya menjadi **dataset latih (*training corpus*)** agar dampak kontribusinya terukur langsung melalui pelatihan model nyata.
2. **Mandat Uji Kevalidasian Ulang (3 Lapis):**
   * Validasi ulang isi & label oleh pakar/rater manusia (**Cohen's $\kappa$ / Fleiss' $\kappa$**).
   * Validasi ulang metode & perhitungan statistik formal.
   * **Audit Kemurnian Sub-Genre (*Genre × Sub-Topic Purity*):** Memetakan apakah artikel dalam satu genre (misalnya *Wisata* / *Kuliner*) benar-benar dominan mengusung tema utamanya atau tercampur sub-tema lain (*Sejarah*, *Budaya*), untuk mencegah *confounding bias* sekaligus membuktikan secara empiris mengapa verifikasi harus bekerja pada level **klaim atomik**.
3. **Audit Kevalidan Jurnal Referensi:** Dilakukan verifikasi publikasi seluruh referensi utama:
   * **10 Referensi *Peer-Reviewed* Top-Tier Terverifikasi:** `IndoNLI` (Mahendra et al., **EMNLP 2021**), `FActScore` (Min et al., **EMNLP 2023**), `RAGAS` (Es et al., **EACL 2024**), `Self-RAG` (Asai et al., **ICLR 2024**), `RAGTruth` (Niu et al., **ACL 2024**), `MiniCheck` (Tang et al., **EMNLP 2024**), `VeriScore` (Song et al., **Findings of EMNLP 2024**), `SAFE` (Wei et al., **NeurIPS 2024**), `Self-Preference Bias` (Panickssery et al., **NeurIPS 2024**), dan `MARCH` (Qwen Team & CUHK-SZ, **ACL 2026**).
   * **3 Referensi Sekunder (Workshop/Preprint — Dibatasi Sebagai Pendukung):** `MAST` (`arXiv:2503.13657`, *ICLR 2025 Building Trust Workshop*), `Wataoka et al.` (`arXiv:2410.21819`, *NeurIPS 2024 Workshop*), `CRAG` (`arXiv:2401.15884`).

### Audit Inventaris Data & Hardware Eksisting (Read-Only Check)
* **Inventaris Klaim Atomik di Disk (Hasil Fase 4, `$0` biaya baru):** Ditemukan **`48.741` klaim mentah** di 5 file output judge; setelah deduplikasi ketat global pada 3 file utama (`batch_outputs.jsonl`, `tier2_batch_outputs.jsonl`, `cross_model_sync_outputs.jsonl`), tersedia **`39.432` klaim unik** (**`30.292` `True`** + **`9.140` `False`**, hanya `28` konflik) di atas **`5.403` chunks** korpus beku — sangat memadai untuk disaring menjadi **`~16.000` pasangan bersih & seimbang**.
* **Hardware Pelatihan Lokal:** Laptop peneliti memiliki **NVIDIA RTX 4070 (8GB VRAM)** yang mendukung `bf16` (*Ada Lovelace*) — kuat melatih model *encoder* `124M–335M` secara lokal dalam ~10–25 menit/model tanpa bergantung sesi Colab.
* **Sisa Anggaran OpenAI:** **`~$2,61`** dari `$5,00` (`$2,39` sudah terpakai di Fase 3–4). Wajib `--dry-run` estimasi biaya sebelum submit Batch API dan berhenti/melapor ke peneliti jika diproyeksikan kurang.

### Keputusan Final v3.0 yang Dikunci (Seluruh Dokumen Perencanaan Diperbarui Sebelum Coding!)
1. **Arah Riset:** **Opsi A — *Trainable ACV-RAG*** (Konstruksi Dataset Latih `NusantaraClaim-16K` $\rightarrow$ *Fine-Tuning* 4 Backbone Lokal $\rightarrow$ Uji Eksternal `IndoNLI` $\rightarrow$ Integrasi Verifier Terbaik `$0` API ke dalam `S3-Surgical-Local` + *Zero-Regression Diff Guard* + *Footer URL Guard*). Seluruh hasil Fase 1–4 tetap dipertahankan sebagai *Frozen Corpus*, sumber ekstraksi klaim, & *API Baseline*.
2. **Skema Label:** **Skema 2 (4-Kelas Granular)** — `0: SUPPORTED`, `1: UNSUPPORTED`, `2: CONTRADICTED`, `3: CULTURAL_OVERGEN` (dengan pemetaan deterministik ke 3-kelas `IndoNLI` & biner *grounding*), split wajib **100% *Topic-Disjoint*** (`assert len(train_topics & test_topics) == 0`).
3. **4 Backbone Lokal Terkunci (Wajib 4):**
   1. `indobenchmark/indobert-base-p1` (~124M)
   2. `indobenchmark/indobert-large-p1` (~335M)
   3. `FacebookAI/xlm-roberta-base` (~278M)
   4. `microsoft/mdeberta-v3-base` (~278M)
4. **Dokumen yang Telah Disinkronkan ke v3.0 (0 Baris Kode Baru Ditulis):**
   * `research/RESEARCH_BLUEPRINT_SINTA1.md` (v3.0 — RQ1–RQ5, Novelty, Audit 10 Referensi Top-Tier, IMRaD v3.0)
   * `research/RESEARCH_IMPLEMENTATION_PLAN.md` (v3.0 — Kontrak skema JSON `NusantaraClaim-16K`, spesifikasi 6 modul coding `src/evaluation/`, Roadmap Fase 5–9 & Gates 5A–9)
   * `research/EXPERIMENT_GUIDE.md` (v3.0 — Runbook pre-flight CUDA RTX 4070 & CLI Fase 5–8)
   * `research/HUMAN_EVALUATION_RUBRIC.md` (v3.0 — Protokol 3-Task: Task A Gold Test + Audit Train, Task B Blind Article, Task C Sub-Genre Purity)
   * `research/logs.md` (Entry #06 ini)

### Langkah Berikutnya (Menunggu Konfirmasi Mulai Coding dari Peneliti)
* Menunggu konfirmasi user atas seluruh dokumen v3.0 sebelum memulai **Fase 5A (`genre_purity_audit.py`)** dan **Fase 5B (`build_training_dataset.py --dry-run`)** serta pengecekan CUDA RTX 4070 lokal.

---

## [2026-12-02] Entry #07 — Tuntas Eksekusi Penuh v3.0: Audit Sub-Genre (`Fase 5A`), Dataset `NusantaraClaim-16K` (`Fase 5B`), Fine-Tuning 4 Backbone RTX 4070 (`Fase 6`), & End-to-End `S3-Surgical-Local` (`Fase 7`)

### Kondisi & Progres Saat Ini
1. **Audit Kemurnian Sub-Genre (`Fase 5A`, `src/evaluation/genre_purity_audit.py`, `$0` API):**
   * Mengevaluasi `228` artikel / `1.211` paragraf *in-domain* (`2` refusal dilewati) menggunakan LOOCV *cosine similarity* (`paraphrase-multilingual-MiniLM-L12-v2`).
   * **Hasil (`research/results/genre_purity_summary.json`):** `overall_primary_theme_match_rate = 0,9561`, `overall_mean_paragraph_purity = 0,8537`, `overall_multi_theme_overlap_rate = 0,4342`, `overall_mean_normalized_entropy = 0,2105`. Genre *Kuliner* (`100%` match, `88,04%` purity), *Sejarah* (`98,25%`, `90,76%`), *Wisata* (`94,83%`, `51,72%` overlap ke Sejarah `11,04%`), dan *Budaya* (`89,47%`, `56,14%` overlap ke Sejarah `16,39%`). Menghasilkan `human_eval_taskC_subgenre.csv` (`48` baris) + `human_eval_taskC_key.json` (private).
2. **Konstruksi Dataset Latih `NusantaraClaim-16K` (`Fase 5B`, `src/evaluation/build_training_dataset.py`):**
   * Dari `40.302` klaim unik bersih (`20` konflik dibuang), deduplikasi semantik (`<0,88`) menghasilkan `27.282` klaim (`18.914` positif + `8.368` negatif).
   * Split **100% *Topic-Disjoint*** (`research/dataset_16k/dataset_card_stats.json`, **`topic_leakage_count = 0`**, **`total_rows = 16.000`**): `train = 12.000` (`166` topik), `val = 2.000` (`28` topik), `test = 2.000` (`36` topik *held-out*), plus `human_eval_taskA_gold_test.csv` (`420` baris) & `human_eval_taskA_v3_key.json` (private).
3. **Pelatihan 4 Backbone Lokal pada RTX 4070 8GB (`Fase 6`, `src/evaluation/train_local_verifier.py`, `bf16` + *Temperature Scaling*):**
   * `indobert-base-p1`: Best Epoch `4`, `val_macro_f1 = 0,7972`, `T = 1,5011` (`ECE 0,0848 -> 0,0189`), `660,5s`.
   * `indobert-large-p1`: Best Epoch `2`, `val_macro_f1 = 0,8084`, `T = 1,0891` (`ECE 0,0322 -> 0,0218`), `2.610,0s`.
   * `xlm-roberta-base`: Best Epoch `2`, `val_macro_f1 = 0,8009`, `T = 1,1907` (`ECE 0,0480 -> 0,0215`), `800,7s`.
   * **`mdeberta-v3-base`:** Best Epoch `4`, **`val_macro_f1 = 0,8248`**, `T = 1,3005` (`ECE 0,0574 -> 0,0235`), `2.151,3s`.
4. **Evaluasi Multi-Benchmark & Generalisasi `IndoNLI` (`Fase 7A`, `src/evaluation/evaluate_verifiers.py`):**
   * **Held-Out Test (`N=2.000`):** **`mdeberta_v3_base`** mendominasi dengan **`4class_acc = 0,8230`**, **`4class_macro_f1 = 0,8070` (`[0,7888, 0,8251]`)**, **`nli_3class_macro_f1 = 0,8036`**, **`binary_macro_f1 = 0,8635`**, **`CULTURAL_OVERGEN F1 = 0,9408`**, latensi **`14,81 ms/klaim`**, McNemar vs zero-shot `mDeBERTa-XNLI` (`binary_macro_f1 = 0,7217`, `nli_3class = 0,5826`) **`p = 0,0`** (`398` vs `115`). Peringkat berikutnya: `indobert_large` (`0,7809`), `xlmr_base` (`0,7794`), `indobert_base` (`0,7732`, tercepat `3,42 ms`).
   * **Eksternal `IndoNLI` (`test_lay 2.201` / `test_expert 2.984`):** Zero-shot `mDeBERTa-XNLI` meraih `0,8094 / 0,7752`, sedangkan model khusus RAG kami mendapat `0,4617 / 0,4417` (`mdeberta_v3_base`), `0,3576 / 0,3767` (`indobert_base`), `0,3296 / 0,3865` (`indobert_large`), `0,3414 / 0,3510` (`xlmr_base`) — dilaporkan jujur sebagai *task-distribution shift* antara kalimat pendek NLI dan klaim RAG multi-paragraf (*sejalan dengan MiniCheck EMNLP 2024*).
   * **Suite Injeksi `N=200` + URL Guard:** **`mdeberta_v3_base`** meraih **`F1 = 0,8934`** (`Acc 0,8950`, `Spec 0,9100`, `100%` `cultural` & `citation_tamper`, `88%` `unsupported`, `64%` `contradicted`).
5. **Integrasi End-to-End `S3-Surgical-Local` (`Fase 7B`, `36` Topik Held-Out):**
   * Dieksekusi lewat `experiment_runner.py --held-out-only --verifier-checkpoint research/models/mdeberta_v3_base` (`s3_local_end2end.jsonl`), lalu dinilai dengan Judge `gpt-6-luna` (`108/108` Sync, `~$0,082`, `s3_local_evaluated_metrics.csv`) serta Local NLI Judge pada GPU CUDA (`s3_local_nli_scores.csv`).
   * **Hasil (`s3_local_comparison_summary.json`):** **`S3-Surgical-Local` mencetak Faithfulness `0,9444`** (`v1 0,8984`) vs `S3-Surgical (API)` `0,8567` (**`+8,77 pp`**, Wilcoxon `$p = 0,000284$`), `S3-Prose` `0,7845` (**`+15,98 pp`**, $p = 7,5 \times 10^{-7}$), `B1` `0,7662` ($p = 0,000024$), `B2` `0,7640` ($p < 10^{-6}$). Pada Judge independen NLI `mDeBERTa`, **`S3-Surgical-Local = 0,6065`** vs `S3-Surgical (API) = 0,4944` (**`+11,20 pp`**). Menghilangkan **100% biaya API Checker (`-31,6%` token verifikasi: `6.826,1` vs `9.974,4`)**, dengan *trade-off* preservasi paragraf turun (`0,3259` vs `0,9380`) dan regresi `0,2073` karena verifikator lokal bertindak jauh lebih ketat.
6. **Visualisasi Tambahan (`fig9–fig11`) & Pembaruan UI:** Merender 3 grafik 300 DPI tambahan di `visualize_results.py --v3` dan memperbarui `DOSPEM_BRIEF_SATSET.md`, `research/ui/index.html`, serta `README.md` publik.

### Hambatan / Anomali Teknis & Solusi
1. **`gpt-6-luna` Empty Output Batch (`batch_6b0fb93735848190b04b4b14b4390188`):** `914` request gagal mengembalikan teks akibat konsumsi *reasoning token* default pada OpenAI Batch. **Solusi:** Menambahkan subperintah `--step repair-sync --reasoning-effort none` di `build_training_dataset.py` yang memulihkan **`914/914` (`100%`)** secara akurat (`~$0,296`).
2. **`mdeberta-v3-base` NaN Gradient & HF `kernels-community` 502 Error:** Checkpoint HF `microsoft/mdeberta-v3-base` memuat bobot berjenis `float16` asli sehingga memicu `AdamW` *gradient underflow/NaN* sejak *step* 1 di `transformers 5.25.0`, sementara modul `kernels` HF sempat melempar HTTP `502 Bad Gateway`. **Solusi:** Memaksa pemuatan bobot `dtype=torch.float32` + `use_kernels=False` + `torch.amp.autocast("cuda", dtype=torch.bfloat16)` + `HF_HUB_DISABLE_XET=1` di `train_local_verifier.py` dan `surgical_verifier.py` (serta CUDA `use_kernels=False` di `nli_judge.py` yang mempercepat inferensi NLI `>50x`).

### Langkah Berikutnya (Fase 8 — Validasi Manusia & Naskah Final)
* Membagikan 3 paket evaluasi manusia (*0% fabrikasi*: `Task A` klaim, `Task B` artikel *blind*, `Task C` audit sub-genre `48` topik) ke 2–3 rater kampus + Dospem (*Adjudicator*), lalu menjalankan `.\venv\Scripts\python.exe src/evaluation/statistical_analysis.py --human-irr --v3` untuk melampirkan **Cohen's $\kappa$ / Fleiss' $\kappa$** ke manuskrip IMRaD final.

---

## [2026-12-20] Entry #08 — Audit Forensik 4 Temuan `NusantaraClaim-16K`, Probe GPU RTX 4070, & Perencanaan Opsi 2 (Dataset v2 — Belum Dijalankan)

### Kondisi & Progres Saat Ini
1. **Sinkronisasi Handoff:** Membaca penuh `MASTERCHAT_HANDOFF_ACV_RAG_JUTIF.md` (status Google Forms v3.0 *live*, ekspansi 50 referensi IEEE + Figure 1–3 + layout Section 2 manuskrip JUTIF, dan 4 temuan audit integritas dataset). Branch `research` berada di HEAD `4db99d2` dengan file pembaruan 17–20 Desember masih *uncommitted*.
2. **Verifikasi Empiris 4 Temuan Audit pada Data Mentah & 4 Checkpoint Lokal (`RTX 4070`, *Read-Only*):**
   * **Temuan #1 (3-Class NLI Mapping Mismatch):** `build_training_dataset.py` (L45), `evaluate_verifiers.py` (L160–180), dan seluruh `dataset_16k/*.jsonl` memetakan `CULTURAL_OVERGEN -> contradiction` (`8.000` Entailment, `5.379` Neutral, `2.621` Contradiction = `1.729 CONTRADICTED + 892 CULTURAL_OVERGEN`), sedangkan banner Figure 3 (`generate_jutif_figures.py` L351) dan draf Q1 (`generate_q1_manuscript_docx.py` L1279) masih menulis `UNSUP / CULT_OVER -> Neutral`.
   * **Temuan #2 (Cross-Split Evidence & URL Overlap):** Dikonfirmasi `207` `evidence_text` unik overlap `train ∩ test` (`525/2.000 = 26,25%` baris `test`; `615/2.000 = 30,75%` vs `train ∪ val`), `16` exact pair `train ∩ test` (`9` `train ∩ val`, `6` `val ∩ test`), `42` duplikat intra-`train` (`0` `val`, `1` `test`), serta `23/36` topik test berbagi `>=1` URL Wikipedia dengan `train` (`13/36` topik / `670` baris 100% URL-disjoint). Uji sensitivitas membuktikan **0 inflasi optimistis**: `mDeBERTa-v3-base` (`T=1.3005`) mencatat 4c Macro-F1 `0.8070` (`all_test` `2.000`), `0.8036` (`unseen_ev_vs_train` `1.475`), `0.8080` (`unseen_ev_vs_train_val` `1.385`), `0.8128` (`13` topik 100% URL-disjoint `670`), dan `0.8018` (`dedup_conflict_free` `1.977`). Pada *end-to-end* Table 8 (`13` topik 100% URL-disjoint), `S3-Surgical-Local` meraih Faithfulness `0.9487` / Local NLI `0.6346` vs `S3-Surgical (API)` `0.8499` (`+9.89 pp`, `Wilcoxon p = 0.009766`), `S3-Prose` `0.7978` (`p = 0.000488`), `B2` `0.7683` (`p = 0.000244`), dan `B1` `0.8327` (`p = 0.020996`). Google Form Task A (`420` baris: `320` test + `100` audit train) mencatat `189` baris `in_train_ev`, `105` pasangan persis di `train`, dan `0` dari 6 ID konflik.
   * **Temuan #3 (3 Pasang Konflik Label):**
     - `train` `NC16K_01393` (`CONTRADICTED`) vs `train` `NC16K_09468` (`UNSUPPORTED`) — *"Pulau Samosir terletak di tengah Danau Toba."* (ground truth: `UNSUPPORTED`).
     - `train` `NC16K_07145` (`CONTRADICTED`) vs `train` `NC16K_11667` (`UNSUPPORTED`) — *"Sebagian besar atap Rumah Gadang kini telah berganti menjadi seng."* (ground truth: `UNSUPPORTED`).
     - `train` `NC16K_10183` (`CONTRADICTED`, `L_B08`) vs `test` `NC16K_14426` (`SUPPORTED`, `H_W05`) — *"Gunung Bromo berada di Jawa Timur."* (ground truth: `SUPPORTED`; error akibat re-alignment `_align_evidence_top_k()`; 3 dari 4 model — `mDeBERTa-v3` `0.8400`, `IndoBERT-large` `0.8220`, `XLM-R` `0.8777` — memprediksi `SUPPORTED` benar pada `NC16K_14426`, hanya `IndoBERT-base` meleset ke `CONTRADICTED` `0.5170`).
   * **Temuan #4 (`CULTURAL_OVERGEN` Synthetic Dominance & Shortcut Probe):** `560/634` (`88,3%` train) dan `140/151` (`92,7%` test) adalah sintetis `hard_negative_cultural_overgen` dengan penanda *universal quantifier* pada `99,6%` train & `98,6%` test sintetis vs `14,9%` train & `0,0%` (`0/11`) test natural (`1,5%–1,8%` pada `SUPPORTED`). TF-IDF Claim-Only Probe meraih `0.9150` F1 pada `CULTURAL_OVERGEN` (`97,86%` recall sintetis vs `27,27%` natural). Zero-Evidence Neural Probe (`evidence=""`) menjatuhkan `SUPPORTED` recall `mDeBERTa-v3` `87,9% -> 8,4%` dan 4c Macro-F1 `0.8070 -> 0.3698` (bukti grounding inti valid), namun recall `CULTURAL_OVERGEN` sintetis tanpa bukti tetap `100,0%` (`mDeBERTa-v3` & `XLM-R`), `98,6%` (`IndoBERT-large`), dan `95,0%` (`IndoBERT-base`, empty F1 `0.9210` vs full `0.9338`). Pada irisan `Natural-Only` (`n=1.664`), `mDeBERTa-v3` tetap unggul jauh pada Binary Macro-F1 (`0.8303` vs Zero-Shot `0.6515`, `+17.88 pp`; `11/11` natural `CULTURAL_OVERGEN` tertangkap sebagai halusinasi), namun 4c Macro-F1 natural turun ke `0.5435` (`CONTRADICTED` natural recall `12,9%` vs sintetis `95,7%`; `CULTURAL_OVERGEN` natural `36,4%` vs sintetis `99,3%`). Stress Suite `evaluate_verifiers.py` L306 juga ditemukan memakai slice `[:25]` berurutan.
3. **Dry-Run Clustering URL + Chunk-Hash:** `230` topik *in-domain* terpetakan menjadi `106` klaster independen (`Train 165` / `Val 28` / `Test 37` topik) dengan **`0` URL overlap & `0` `evidence_text` overlap**.

### Keputusan & Perubahan Rencana
* Peneliti menyetujui **Opsi 2 (`NusantaraClaim-16K v2`)** dengan batas biaya OpenAI **`<= USD 1.00`** (estimasi riil `~$0.25–$0.50` dari sisa saldo eksisting `~$2.01`; `$0` OpenRouter; `$0` Gemini Free Tier) dan durasi GPU RTX 4070 `~2,5–3 jam`.
* Google Forms v3.0 dikonfirmasi **belum mulai diisi** oleh rater/Dosen Pembimbing, sehingga aman disinkronkan setelah v2 selesai (**Task A**, **Task B-Local**, **Kalibrasi 18 butir**).
* **Status Eksekusi:** **DITUNDA KE BESOK PAGI** sesuai permintaan peneliti (belum ada kode, dataset, model, API, atau manuskrip yang diubah malam ini). Seluruh runbook teknis V2-0 s.d. V2-6 didokumentasikan di [`research/DATASET_V2_OPSI2_PLAN.md`](./DATASET_V2_OPSI2_PLAN.md).
* **Pengingat Validasi Eksternal:** Klaim validasi eksternal tetap **ditahan** dari `Introduction` hingga pengisian Google Forms v3.0 selesai dan dihitung lewat `statistical_analysis.py --human-irr --v3`.

### Langkah Berikutnya
* Besok pagi: eksekusi **Fase V2-0 s.d. V2-6** sesuai [`research/DATASET_V2_OPSI2_PLAN.md`](./DATASET_V2_OPSI2_PLAN.md) dimulai dari backup v1 dan `--dry-run` sintesis v2.

---

## Entry #09 — 2026-12-20: Eksekusi Penuh Opsi 2 (`NusantaraClaim-16K v2`, Retrain 4 Backbone, Held-Out `N=37`, Revisi JUTIF DOCX/PDF, & Persiapan CSV Human Eval v2)

### Ringkasan Eksekusi & Biaya Riil
Seluruh fase **V2-0 s.d. V2-6** dari [`research/DATASET_V2_OPSI2_PLAN.md`](./DATASET_V2_OPSI2_PLAN.md) telah selesai dijalankan pada branch lokal `research` di GPU **NVIDIA GeForce RTX 4070 Laptop GPU** (`8 GB VRAM`).
* **Total Biaya OpenAI Kumulatif:** **`$0.3228`** (jauh di bawah batas yang disetujui `<= USD 1.00`):
  * `synth-v2` (`gpt-6-luna`, `reasoning_effort="none"`, `1.168` req, `0` error): `$0.1742`
  * `synth-v2-minpair` (`gpt-6-luna`, `reasoning_effort="none"`, `301` req, `0` error): `$0.0566`
  * Judge 1 `openai_sync_judge.py` (`N=37`, `111/111`, `0` error): `$0.0920`
* **Biaya OpenRouter & Gemini:** `$0.00` (Gemini Free Tier `gemini-3.5-flash-lite` + GPU lokal).

### Capaian Utama per Fase
1. **V2-0 — Backup v1:** Snapshot v1 diamankan ke `research/results/archive_v1/` (termasuk `dataset_16k_v1/` dan `v1_natural_neg_labels.json` berisi `8.368` label natural negatif untuk dipakai ulang `$0`).
2. **V2-1 — `NusantaraClaim-16K v2` (`ALL GATE ASSERTIONS PASSED`):**
   * *Clustering* `106` klaster URL + chunk-hash menghasilkan **`Train 12.000 (165 topik) / Val 2.000 (28 topik) / Test 2.000 (37 topik)`** dengan **`0` topic overlap, `0` URL overlap, `0` evidence overlap, `0` duplikat persis, `0` konflik label**.
   * Komposisi label: `SUPPORTED = 8.000 (50,0%)`, `UNSUPPORTED = 5.466 (34,2%)`, `CONTRADICTED = 1.695 (10,6%)`, `CULTURAL_OVERGEN = 839 (5,2%)` (`13.357` natural `83,5%` / `2.643` sintetis terdebias `16,5%`: `2.060` HN + `583` CS Pos).
   * *Debiasing minimal-pair contrastive* memangkas penanda *universal quantifier* `CULTURAL_OVERGEN` dari `99,6% / 98,6%` (v1) menjadi **`3,34%` train / `0,74%` test (`0,0%` sintetis test)** dan memangkas TF-IDF Claim-Only `CULTURAL_OVERGEN` F1 dari **`0.9150` menjadi `0.4661` (`−44,89 pp`)**.
3. **V2-2 — Pelatihan Ulang 4 Backbone Lokal (`2j 0m 37d`, Best Epoch = 4 semua model, `0` NaN/OOM):**
   * `indobert_base`: `629.3 s`, Val Acc `0.7720`, Val Macro-F1 `0.6409`, `T*=1.6269`, ECE `0.1051 -> 0.0255`.
   * `xlmr_base`: `789.3 s`, Val Acc `0.7765`, Val Macro-F1 `0.6621`, `T*=1.2545`, ECE `0.0546 -> 0.0288`.
   * `indobert_large`: `3322.5 s`, Val Acc `0.7830`, Val Macro-F1 `0.6606`, `T*=1.5145`, ECE `0.0914 -> 0.0200`.
   * **`mdeberta_v3_base` (terbaik):** `2124.8 s`, Val Acc `0.8095`, Val Macro-F1 **`0.7047`**, `T*=1.3141`, ECE `0.0725 -> 0.0394`.
4. **V2-3 — Evaluasi Multi-Benchmark & Audit Shortcut (`research/results/dataset_v2_shortcut_and_integrity_audit.json`):**
   * **`mdeberta_v3_base` Held-Out Test (`N=2.000`):** 4c Acc **`0.7515`**, 4c Macro-F1 **`0.6718`**, Binary Macro-F1 **`0.8286`** (McNemar vs Zero-Shot `0.6895`: `423` vs `147`, `p=0.0`), 3c NLI **`0.7317`** (`+14.54 pp` vs ZS `0.5863`), `CULTURAL_OVERGEN` F1 **`0.6484`**, Natural-Only Bin F1 **`0.8120`** (`7/8` nat CULT tertangkap), Stress Suite `seed=42` (`N=200`) F1 **`0.8808`** (`Spec 0.9200`, `cult 0.96`, `url 1.00`, `unsup 0.92`, `contra 0.52`).
   * **Zero-Evidence Probe (`evidence=""`):** Recall `CULTURAL_OVERGEN` sintetis anjlok dari `100,0%` (v1) ke **`27,34%`** (`mDeBERTa-v3`, **`−72,66 pp`**), `17,19%` (`IndoBERT-base`), `35,94%` (`IndoBERT-large`), `50,00%` (`XLM-R-base`).
   * **Transfer `IndoNLI` (v1 → v2):** `mdeberta_v3_base` naik **`0.4617 -> 0.5947` (`+13,30 pp`)** pada `test_lay` dan **`0.4417 -> 0.5320` (`+9,03 pp`)** pada `test_expert`.
5. **V2-4 — End-to-End `S3-Surgical-Local` (`N=37` topik 100% URL-disjoint):**
   * **`S3-Surgical-Local` (`mDeBERTa-v3-base`, USD 0 Check):** Faithfulness v1 `0.8903` → final **`0.9164`** (vs `S3-Surgical` API `0.8502`, **`+6.62 pp`**, Wilcoxon `p = 0.000254`; vs `S3-Prose` `0.7963`, **`+12.01 pp`**, `p = 4.07e-10`; vs `B1` `0.8244`, `p = 0.000444`; vs `B2` `0.7858`, `p = 1.83e-8`), Local NLI **`0.5676`** (`+10.27 pp` vs API `0.4649`), CAR **`100.0%`**, Verif/Decomp Tok **`7,825.2`** (`−21.5%` vs API `9,970.5`), Total Tok `22,737.6`, Lat `26.27 s`, Pres `0.1874`, Reg `0.2495`, VAP `0.5700 -> 0.6736`.
6. **V2-5 — Verifikasi CSV Human Eval v2 (Lokal):**
   * `research/results/human_eval_taskA_gold_test.csv`: `420` baris, `0` `#ERROR!`, `0` sel wajib kosong, **`136` baris `evidence_text` diawali `=`** (WAJIB unggah mode **`RAW`** ke Google Sheets Kit v3.0 sebelum menyegarkan form Task A & Kalibrasi Dosen!).
   * `research/results/human_eval_taskB_local_sheet.csv`: `24` pasang, `0` `#ERROR!`, `0` sel wajib kosong, `0` sel diawali `=`.
   * Plugin Google Workspace (`gsheets`/`gdocs`/`gdrive`) belum tersambung di sesi ini; panduan unggah manual mode `RAW` dicatat di `MASTERCHAT_HANDOFF_ACV_RAG_JUTIF.md` Bagian 6.
7. **V2-6 — Perbaikan Temuan #1 + Pembaruan Grafik & Manuskrip JUTIF:**
   * Temuan #1 (`SUPPORTED -> Entailment`, `UNSUPPORTED -> Neutral`, `CONTRADICTED ∪ CULTURAL_OVERGEN -> Contradiction`) diperbaiki di `jfig03_dataset_construction_pipeline.png`, `generate_q1_manuscript_docx.py` (L1279), dan narasi/tabel `generate_jutif_manuscript.py`.
   * Seluruh 15 grafik 300 DPI diperbarui dan diperiksa visual (termasuk perapian *padding* `jfig02`, posisi label scatter `jfig14`, dan kartu RQ4 `jfig15`).
   * Rebuild DOCX (`214` kata abstrak, `9.489` kata badan utama, `49` OMML `<oMath>`, `50/50` IEEE bijektif `[1]..[50]`) + ekspor PDF Word COM (`36` halaman, `3.141.915` byte, `SHA-256` identik di `research/manuscript/` dan `everythingaboutdocs/`, `0` kebocoran token terlarang/markdown/placeholder/istilah informal).
   * Catatan jujur di Section 4.3 mengenai *minor LLM edit noise* pada ~1–2 contoh *minimal-pair* sintetis yang memperkuat urgensi validasi manusia Task A.

### Catatan Wajib yang Tetap Ditahan
* **Validasi Eksternal Manusia:** **BELUM** ditambahkan ke `Introduction` karena Google Forms v3.0 belum diisi oleh pengecek eksternal. Setelah terisi, jalankan `.\venv\Scripts\python.exe src/evaluation/statistical_analysis.py --human-irr --v3`.
* **Zero-Touch Production & Remote:** Seluruh perubahan tetap di branch lokal `research`; `main`, kode produksi, `docs_magang/`, `static/covers/`, `*_key.json`, `research/models/`, dan remote `origin` tidak disentuh.

---

## Entry #10 — 2026-12-20: Audit Forensik Peer-Review Eksternal & Penyusunan Rencana Perbaikan Tuntas (`v2.1` — Belum Dieksekusi / `0` Kode Diubah)

### Ringkasan Verifikasi Forensik (*Read-Only*)
Menindaklanjuti masukan *peer-review* kritis atas draf PDF JUTIF (`c9befa8`), dilakukan verifikasi menyeluruh tanpa mengubah kode, data, maupun manuskrip:
1. **Temuan Valid yang Wajib Diperbaiki:**
   * **Confounder `Draft v1` & Mismatch `reasoning_effort` Judge 1 (`N=37`):** `S3-Surgical-Local` `Draft v1` (`0.8903`) unggul `+4,51 pp` (`Wilcoxon p = 0.010325`) atas `S3-Surgical (API)` `Draft v1` (`0.8452`) akibat (a) Judge 1 Tier 1 berjalan sebagai `gpt-6-luna-batch` dengan penalaran internal default (`~2.048` *reasoning tokens*, `30,4` klaim/artikel) sedangkan `S3-Surgical-Local` berjalan sebagai `gpt-6-luna-sync-none` (`reasoning_effort="none"`, `23,2` klaim/artikel); (b) keluarga `ACV-RAG` memakai `ACV_WRITER_SYSTEM_PROMPT` (sitasi kalimat `[1]`, `[2]`) berbeda dari `WRITER_SYSTEM_PROMPT` pada `B1/B2/S3-Prose`; dan (c) perbedaan tanggal/endpoint (`33/37` konteks identik). Pada Judge 3 non-LLM (`mDeBERTa-v3-xnli`) yang seragam, `S3-Surgical-Local` tetap unggul signifikan (`0.5676` vs `0.4649`, `p = 0.0497`).
   * **Ketidaksesuaian Algoritma 1 vs `surgical_verifier.py`:** Pembagian logit dengan $T^*=1.3141$ langsung diikuti `.argmax()` (*no-op* matematis → `86,9%` klaim gagal iterasi-1 adalah `UNSUPPORTED`), `apply_zero_regression_guard` ter-*bypass* saat jumlah paragraf berubah (`15/37` artikel), dan *monotonic VAP rollback* (Algoritma 1 Baris 16–18) belum dikodekan (`22/37` artikel sempat turun VAP, `37/37` mentok 3 iterasi, preservasi `18,74%`, regresi `24,95%`, total token `+36,0%` ke `22.737,6`; panjang kata artikel stabil `551,3 → 534,8` kata atau `−3,0%`).
   * **Penyelarasan RQ2, Rumus, Grafik, & 4 Metadata Referensi:** Korelasi entropi LOOCV vs *faithfulness* `S3-Prose` tidak signifikan (`Spearman rho = -0.0493, p = 0.4588`), kode `genre_purity_audit.py` L200 memakai ambang `>= 0.15` (teks `>= 0.20`), kode `retrieval_baselines.py` L114 memakai `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` (teks salah ketik `ms-marco-MiniLM-L-6-v2`) dan *LLM Context Grader* (bukan threshold $\tau_{\text{OOC}}$ di Persamaan 6), perapian Gambar 3/7/9b/11/14b/15 + baseline Zero-Shot Stress Suite Tabel 7 + 1 tabel kualitatif, serta koreksi metadata `[7]` CRAG (*Withdrawn* ICLR 2025 → *arXiv 2024*), tahun CrossRef `[34]` (`2026`) & `[38]`–`[39]` (`2027`), sub-judul `[24]`, dan penempatan `[33]`.
2. **Tudingan yang Terbantahkan:** Seluruh 50/50 DOI terbukti nyata & resolve *live* di CrossRef/arXiv; seluruh string model & library (`PyTorch 2.14.1+cu126`, `transformers 5.25.0`, `gpt-6-luna`, `gpt-6.2-sol`, `gemini-3.5-flash-lite`, `qwen3.8-flash`) 100% sesuai `venv` & log API; format 1 kolom resmi sesuai `JUTIF-Template.docx` P16; dan Gambar 7, Gambar 12(a), serta Ref `[47]` di PDF terbaru tidak terpotong. Dataset `NusantaraClaim-16K v2` dan keempat *checkpoint* model lokal **tidak perlu dilatih ulang**.

### Status & Langkah Berikutnya
* **Keputusan Peneliti Terkunci (2026-12-20):** Memilih **Opsi A** (Blok R1–R2), menyetujui penambahan **Judge 2 Frontier (`gpt-6.2-sol`)** pada seluruh 5 *arm* Tabel 8 (`N=37`, Batch `~$0.81`, total OpenAI `~$0.87–$1.03`), dan **mempertahankan *header* bawaan `JUTIF-Template.docx`**.
* Keempat pengaman pra-eksekusi (*100% Judge 1 Parity + 10-Anchor Drift Gate*, *3-Step `Draft v1` Causal Decomposition*, *Single-Shot Zero-Leakage $\tau_{\text{patch}}^*$ via $F_{0.5}$ di `val.jsonl` + Metrik Kata/Klaim/Total USD*, dan *Checklist Non-Kode Penuh R3–R6*) telah dikunci di [`research/REMEDIATION_AUDIT_AND_PLAN.md`](./REMEDIATION_AUDIT_AND_PLAN.md) Bagian 3.
* **Tahan sementara penyebaran Google Form Task B-Local (`24` pasang)** hingga eksekusi Blok R1–R2 selesai (Task A & Task C tidak berubah). Menunggu aba-aba eksekusi final dari peneliti (`0` kode diubah saat ini).

---

## Entry #11 — 2026-12-20: Eksekusi Tuntas Perbaikan `v2.1` (Blok R1–R6, Keempat Quality Gates Lulus 100%, & Build Final JUTIF DOCX/PDF)

### Ringkasan Eksekusi & Biaya Riil
Seluruh **Blok R1–R6** dari [`research/REMEDIATION_AUDIT_AND_PLAN.md`](./REMEDIATION_AUDIT_AND_PLAN.md) telah selesai dieksekusi dengan **keempat *Pre-Execution Quality Gates* lulus 100%** (branch lokal `research`; `0` push ke `origin`):
* **Biaya OpenAI `v2.1` Riil:** **`$1.5294`** (saldo awal setelah *top-up*: `US$5.15`):
  * Batch #2 Judge 2 Frontier `gpt-6.2-sol` (`batch_6b27b8d2e2c08190a220a17a597f4017`, `169/169`, `0` error, `580,167` in / `565,645` out / `71,847` reasoning tok): **`$1.4214`** (lebih tinggi dari estimasi awal `$0.9209` karena panjang keluaran aktual `gpt-6.2-sol`).
  * Judge 1 `gpt-6-luna` (*default reasoning*, `84/84`, `0` error, `206,054` in / `174,916` out / `84,264` reasoning tok): Batch #1 (`batch_6b27b8ced7648190b028bffa695b71ac`) macet di `0/84` setelah saldo sempat habis; dibatalkan aman (`completed=0`, *0 double-billing*) lalu dijalankan identik secara sinkron (`--run-j1-sync`): **`$0.1081`**.
* **Biaya Verifier Lokal, Stress Suite, & Judge 3 NLI:** **`$0.00`** (RTX 4070 8 GB).

### Capaian Utama per Gate & Blok
1. **Archive Pra-R1 (`$0`):** `7` file lokal lama dicadangkan ke `research/results/archive_v2_pre_r1/` (`*_key.json` tidak disalin).
2. **Gate 3A — Kalibrasi `tau_patch*` *Single-Shot Zero-Leakage* (`val.jsonl` ONLY, `N=2,000`):** **`tau_patch = 0.75`** (`T* = 1.3141`, kriteria maks $F_{0.5}$ dengan syarat `Specificity >= 0.85`): `F0.5 = 0.8754`, `P = 0.8998`, `R = 0.7900`, `Spec = 0.9120` (disimpan ke `research/models/mdeberta_v3_base/training_summary.json` & `research/results/tau_patch_val_calibration.json`; **0 *test peeking***).
3. **Gate 4A — Baseline Zero-Shot Stress Suite (`N=200`, `seed=42`, + URL Guard):** `zeroshot_mdeberta_xnli` mencatat **`F1 = 0.6961`** (`Acc 0.6900`, `P 0.6827`, `R 0.7100`, `Spec 0.6700`, `14.68 ms`; `unsup 0.68`, `contra 0.64`, `cult 0.52`, `url 1.00`) vs `mdeberta_v3_base` **`0.8808` (`+18.47 pp`)**.
4. **Gate 1 & Gate 2 — Paired Branching `S3-Surgical-Local` (`N=37`) & Triangulasi 3-Judge Penuh:**
   * **`retrieved_context` & `Draft v1` *byte-identical* `37/37`** (`0.00 pp` bias baseline terhadap `S3-Surgical` API; `Draft v1 = 0.8452`).
   * **Audit Judge 1:** `84/84` `reasoning_tokens > 0` (**100% paritas Tier 1**); **10-Anchor Temporal Drift (`Nov 29` vs `Dec 20`):** **`mean_diff = -0.0021`** (**LULUS `|Δ| <= 0.01`**).
   * **Hasil `S3-Surgical-Local` (`v2.1`, [`research/results/s3_local_comparison_summary.json`](./results/s3_local_comparison_summary.json)) — Peringkat #1 di Ketiga Judge:**
     - **Judge 1 (`gpt-6-luna`):** **`0.8970`** (`+5.18 pp` murni dari `Draft v1 0.8452` vs API `+0.50 pp`) — vs `S3-Surgical API 0.8502` (**`+4.68 pp`, `p = 0.00198`**), `B1 0.8244` (`p = 0.0093`), `S3-Prose 0.7963` (`p = 8.35e-8`), `B2 0.7858` (`p = 4.97e-7`).
     - **Judge 2 (Frontier `gpt-6.2-sol`, seluruh 5 *arm*):** **`0.9305`** — vs `S3-Surgical API 0.9054` (**`+2.51 pp`, `p = 0.00289`**), `B1 0.8911` (`p = 0.0143`), `B2 0.8664` (`p = 2.44e-7`), `S3-Prose 0.8509` (`p = 9.61e-8`).
     - **Judge 3 (Non-LLM `mDeBERTa-v3-xnli`):** **`0.5608`** — vs `B1 0.4703` (`p = 0.0866`), `S3-Surgical API 0.4649` (**`+9.60 pp`, `p = 0.0181`**), `B2 0.3838` (`p = 0.000545`), `S3-Prose 0.3297` (`p = 6.58e-6`).
   * **Pengaman Algoritmik, Anti-Pemangkasan, & Biaya Komersial Jujur:** `0/37` penurunan VAP (`VAP: 0.6545 -> 0.7936`, rollback aktif pada `28/37`: `15` naik iter 1→2 lalu berhenti, `13` kembali *verbatim* ke `v1`), preservasi paragraf naik `0.1874 -> 0.4859` (`+29.85 pp`), `regression_rate` klaim di paragraf termodifikasi `0.1326` (`0.2045` pada `24` artikel termodifikasi), kata **`526.4 -> 506.1` (`-3.86%`)**, paragraf **`5.43 -> 5.43`**, Answer Relevance pulih ke **`0.8108`**, CAR **`50.0% (3/6)`** (jujur dilaporkan sebagai *trade-off* konservatisme), total token **`18,393.6`** (`+10.0%` vs API `16,722.4`; decomposer `6,528.2`, checker `0.0`), latensi `22.54 s`, Checker API **`USD 0.00`**, total biaya komersial end-to-end (75/25 blended Gemini + OpenRouter) **`USD 1.56 / 100 artikel`** vs API ACV `USD 0.97`.
5. **Regenerasi Task B-Local (`$0`):** `research/results/human_eval_taskB_local_sheet.csv` diperbarui (`24` pasang *blind*, `0` `#ERROR!`, `0` sel kosong, `0` sel berawalan `=`).
6. **Blok R3–R6 (Grafik, Manuskrip, Referensi, & PDF Final):**
   * 15 grafik 300 DPI diperbarui & diverifikasi visual (`jfig01`, `jfig03` urutan Step 3/4, `jfig07`/`jfig12` `bbox_inches="tight"`, `jfig09` Panel b sumber `tier2_combined_7arms.csv` `N=80`, `jfig14` sumbu-X *Mean Total Tokens* + USD/100 art, `jfig15` label baseline eksplisit + nilai `v2.1`).
   * Manuskrip JUTIF diperbarui penuh: Abstract `224` kata, `10.745` kata badan utama, `54` OMML `<oMath>`, **`9` tabel akademik** (+ **Tabel 9** contoh kualitatif Indonesia: `NC16K_14601`, `NC16K_14480`, `NC16K_15895` *miss* desimal jujur, `NC16K_14321`, dan patch nyata `H_B15` *Gamelan* P3), `Algoritma 1` selaras 1-to-1 dengan `surgical_verifier.py`, `Persamaan (6)` *LLM Context Grader* & `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, `[CLS] c_i [SEP] E_i [SEP]`, RQ2 `>= 0.15` + korelasi Spearman nol jujur (`rho=-0.0493, p=0.4588`), koreksi `50/50` referensi IEEE (`[7]` arXiv 2024, `[24]` judul+hal ACL 2025, `[33]` keluar dari Gap 4, `[34]` 2026, `[37]`/`[38]` 2027, `[41]` konteks RAG vs FT).
   * *Catatan Checklist Persamaan Item 2:* Penomoran `(1)`–`(8)` ditempatkan *right-aligned* tanpa *caption* atas sesuai gaya asli `JUTIF-Template.docx` P53; *header* bawaan template (`Vol. 6, No. 6, December 2025, Page. 1530-1537`, `pg_start=1530`) dipertahankan sesuai keputusan peneliti.
   * **Verifikasi DOCX & PDF Final (`37` halaman, `3.179.856` byte, `0` token terlarang / `0` placeholder / `0` `dospem` / `[1]..[50]` lengkap / Ref `[47]` `Gradient-Disentangled` utuh):**
     - `DOCX SHA-256`: `84E83E05C7AB91D9EE090C8E675FE50ABBF87C70A5564C91A2AB111D47F989CF` (`MATCH=True`)
     - `PDF  SHA-256`: `AAE4BDFC6C4B2BE1F0E04184CF3009F595632CAC6AEBA781B7402E27AB7C7288` (`MATCH=True`)
   * **Polesan Konsistensi Akhir (`v2.1-polish`, `$0`, tanpa ubah eksperimen/gambar):**
     - Menyeragamkan urutan argumen `f_θ(c_i, E_i)` di Persamaan (3) & penjelasannya serta `(c_j, E(s_j))` di inline OMML & Persamaan (8).
     - Menyelaraskan Persamaan (8), `P_fail_def`, dan narasi Sub-bab 2.5 dengan ambang probabilitas terkalibrasi Algoritma 1 (`1 − p_SUP(c_j, E(s_j); T*) < τ_patch`, `τ_patch = 0.75`, `T* = 1.3141`; lebar `EQ_MATH_WIDTH_DXA["8"] = 6100`).
     - Menambahkan definisi jembatan `Zero-Regression Diff Guard (enforced via byte-verbatim paragraph locking and Monotonic VAP Rollback)` di Sub-bab 1.2 & 2.5, serta keterangan `3/6 vs. 4/6 in API ACV (single-topic difference)` pada `CAR` Sub-bab 3.5 & 4.3.
     - **Build final terverifikasi (`38` hal., `3.184.205` byte, `10.797` kata badan utama, `55` OMML `<oMath>`, `FORB=[]`, `MISSING_REFS=[]`, Eq. 3 & Eq. 8 satu baris tengah bersih):**
       - `DOCX SHA-256`: `14FCE26BE4422C546780AD3C7E28958EDD4213EC9FFE214984EADDFB18125621` (`MATCH=True`)
       - `PDF  SHA-256`: `EBDB5EA0BA42B9B5BEB83C795F18200556297B1FEE7334A1C753F7ED12C7F20F` (`MATCH=True`)
   * **Perbaikan Pagination & Anti-Split (`v2.1-layout`, `$0`, tanpa ubah eksperimen/gambar):**
     - Menambahkan `keep_together=True` + `widow_control=True` pada *caption* gambar (`Figure 1–15`), *caption* dan catatan kaki `Note:` tabel (`Table 1–9`), seluruh baris tabel `keep_all` (termasuk baris terakhir agar `Note:` tidak pernah lepas ke halaman berikutnya), serta seluruh entri referensi IEEE `[1]..[50]`; `keep_together=True` pada blok `p_img` dan `widow_control=True` global pada paragraf *body*/*bullet*.
     - Menambahkan 4 objek inline OMML atomik (`ci_Ei`, `f_theta_ci_Ei`, `k_classes`, `y_seq`) di `src/evaluation/jutif_omml_helpers.py`, memisahkan kalimat pengantar sebelum Eq. (4) & Eq. (7) dengan `keep_with_next=True` agar `y = (y_1, ..., y_L)` tidak terpotong lintas halaman, dan memasang `keep_with_next=True` pada seluruh *lead-in* **Eq. (1)–(8)**.
     - Menyesuaikan lebar **`Figure 1`** menjadi `5.80 in` agar gambar dan *caption* lengkap 4 baris menyatu utuh pada halaman `3` (`1532`).
     - Menambahkan fallback `try/except PermissionError` saat menyalin `OUT_REPO` di `src/evaluation/generate_jutif_manuscript.py`.
     - **Build & audit penuh 38 halaman terverifikasi (`pymupdf` + inspeksi visual `p03, p09, p10, p16, p27, p29, p33`):** `224` kata abstrak, `10.773` kata badan utama, `59` OMML `<oMath>`, `9` tabel + `Algoritma 1` + `15` grafik 300 DPI, `50/50` referensi `[1]..[50]`, `0` token terlarang, **`0` caption/tabel/catatan kaki/referensi/*lead-in* persamaan/rumus terpotong lintas halaman** (`3.163.426` byte):
       - `DOCX SHA-256`: `7166321E910AB608100953D02E09446EC641B224E367D16A4939642C66C0EBFF` (`MATCH=True`)
       - `PDF  SHA-256`: `5D2AB34CFE4854A06E567B058FC81FDFB8872E8FBD520711087100E5957A4983` (`MATCH=True`)

### Pengingat Wajib
* **Validasi Eksternal Manusia:** Klaim validasi eksternal **belum** ditambahkan ke `Introduction` karena Google Forms v3.0 belum diisi oleh rater eksternal. Unggah manual mode **`RAW`** ke Google Sheets Kit v3.0 untuk `human_eval_taskA_gold_test.csv` (`136` baris berawalan `=`) dan `human_eval_taskB_local_sheet.csv` (`24` pasang terbaru).
* **Zero-Touch Production & Remote:** Commit dan push dilakukan khusus pada branch `research` (sesuai izin eksplisit peneliti); `main`, `docs_magang/`, `static/covers/`, `*_key.json`, `research/models/`, dan `.env` tetap tidak disentuh.
