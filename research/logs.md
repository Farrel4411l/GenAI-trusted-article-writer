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
