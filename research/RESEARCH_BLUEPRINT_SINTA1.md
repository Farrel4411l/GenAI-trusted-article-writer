# Research Blueprint (SINTA 1 / Scopus-Ready): Cross-Model Adversarial Multi-Agent RAG for Indonesian Long-Form Journalism

> **Status Dokumen**: Blueprint Riset & Metodologi Eksperimen (Branch `research` — terisolasi penuh dari pipeline produksi magang di branch `main`).  
> **Repositori**: `GenAI-trusted-article-writer` (`cobapenelitianpart3`)  
> **Studi Kasus Produksi**: Portal Media Digital `Travelista.id`

---

## 1. Identitas & Positioning Jurnal (Target: SINTA 1 / Scopus Q1–Q3)

### 1.1 Usulan Judul Akademis
* **Opsi Utama (EN):** *Cross-Model Adversarial Verification in Corrective Multi-Agent RAG for Hallucination Mitigation in Indonesian Long-Form Content Generation*
* **Opsi Alternatif (EN):** *Mitigating Factual Hallucinations in Indonesian Long-Form Journalism via Corrective Multi-Agent RAG and Cross-Model Fact-Checking*
* **Judul (ID):** *Mitigasi Halusinasi Fakta pada Generasi Artikel Panjang Berbahasa Indonesia Menggunakan Arsitektur Corrective Multi-Agent RAG Berbasis Verifikasi Lintas-Model*

### 1.2 Target Jurnal Potensial (SINTA 1 Terindeks Scopus)
1. *Journal of Information Systems Engineering and Business Intelligence* (**JISEBI**, Unair — SINTA 1 / Scopus)
2. *Register: Jurnal Ilmiah Teknologi Sistem Informasi* (Unipdu — SINTA 1 / Scopus)
3. *International Journal of Advances in Intelligent Informatics* (**IJAIN**, UAD — SINTA 1 / Scopus)
4. *Kinetik: Game Technology, Information System, Computer Network, Computing, Electronics, and Control* (UMM — SINTA 1)
5. *Jurnal Ilmu Komputer dan Informasi* (**JIKI**, UI — SINTA 1)

### 1.3 Pernyataan Kebaruan (*Novelty Statement*)
Penelitian ini **bukan sekadar implementasi chatbot RAG atau laporan proyek portal Travelista.id**. Nilai kebaruan ilmiahnya bertumpu pada empat pilar yang diuji secara empiris:
1. **Cross-Model Adversarial Verification (Anti Self-Preference Bias):** Memisahkan model *Generator* (*Agent Writer*) dan model *Fact-Checker* (*Agent Reviewer*, `temperature=0.0`) dari keluarga model berbeda untuk menghindari *self-enhancement bias* saat verifikasi draf panjang (5–8 paragraf).
2. **Corrective Hybrid Retrieval untuk Bahasa Indonesia:** Mengadaptasi paradigma *Corrective RAG (CRAG)* melalui kombinasi vector store `pgvector`, *companion entity expansion*, *real-time legal Wikipedia ID fallback + vector caching*, dan *LLM Context Grader* sebelum proses penulisan.
3. **Multi-Stage Deterministic & LLM Guardrails:** Mengukur efektivitas pemisahan antara verifikasi semantik faktual (*Checker 1*), validasi integritas teks (*Draft Validity Guard* untuk mendeteksi pemotongan, penolakan palsu, dan kebocoran aksara), serta audit struktur & sitasi (*Checker 2*).
4. **Longitudinal Production Case Study + Controlled Ablation:** Mengombinasikan uji *ablation* terkontrol dengan bukti empiris operasional nyata (`N=60` artikel produksi across 4 genre selama periode 28 Okt – 25 Nov 2026).

---

## 2. Rumusan Masalah (*Research Questions*) & Hipotesis

| Kode | Pertanyaan Penelitian (*Research Question*) | Hipotesis Kerja |
| :--- | :--- | :--- |
| **RQ1** | Sejauh mana arsitektur *Cross-Model Corrective Multi-Agent RAG* (`S3`) meningkatkan *Faithfulness*, *Answer Relevance*, dan *Citation Accuracy* dibanding *Zero-Shot LLM* (`S0`), *Standard RAG* (`S1`), dan *Single-Model Self-Reflection* (`S2`) pada generasi artikel panjang Bahasa Indonesia? | `S3` menghasilkan skor *Faithfulness* tertinggi secara signifikan secara statistik (*p < 0.05*) dibanding `S0`, `S1`, dan `S2` dengan tingkat halusinasi paling rendah. |
| **RQ2** | Seberapa efektif siklus revisi iteratif oleh *Agent Reviewer* (*Correction Efficacy*: $\Delta$ skor Draf 1 $\rightarrow$ Draf Final), dan bagaimana kemampuan deteksinya (*Precision, Recall, F1*) terhadap halusinasi yang disuntikkan secara sintetis? | Siklus revisi memberikan $\Delta$ positif pada *Faithfulness* (terutama pada draf yang gagal lolos di iterasi ke-1), dan *Reviewer* deterministik mampu mencapai *Recall* tinggi pada kesalahan numerik dan entitas. |
| **RQ3** | Bagaimana dampak variasi pasangan model lintas-keluarga (*Cross-Model*) vs model sejenis (*Same-Model*) terhadap *Convergence Rate*, risiko *false-positive rejection*, dan konsistensi antar-genre? | Pasangan lintas-model memiliki pola konvergensi dan ketajaman kritik yang berbeda nyata; model penalaran tertentu berisiko mengalami *over-rejection* atau *truncation* jika tidak dikalibrasi. |
| **RQ4** | Bagaimana *trade-off* konsumsi token dan latensi (*Cost-Latency Overhead*) akibat penambahan *Grader* dan siklus revisi Multi-Agent untuk kelayakan operasional? | Biaya tambahan token (~2x–3x dibanding *Single-Pass RAG*) masih berada pada batas ekonomis dan terkompensasi oleh penurunan tingkat halusinasi serta kesiapan terbit. |

---

## 3. Posisi terhadap Literatur (*State-of-the-Art Positioning*)

Naskah *Related Work* (Section 2) harus membandingkan pendekatan kita dengan 4 kelompok literatur utama:
1. **Standard RAG** (Lewis et al., 2020): Mengurangi halusinasi via *dense retrieval*, namun tetap rentan terhadap *irrelevant context* (*lost in the middle*) dan *ungrounded extrapolation* saat menghasilkan teks panjang.
2. **Corrective RAG / CRAG & Self-RAG** (Yan et al., 2024; Asai et al., 2024): Menambahkan evaluator relevansi dokumen dan aksi korektif (web/external fallback). Sistem kita mengadopsi prinsip evaluasi konteks (*Agent Grader*) + fallback ensiklopedis terlisensi CC-BY-SA (*Wikipedia ID*) + *automatic vector caching*.
3. **Iterative Self-Refine & Multi-Agent Debate** (Madaan et al., 2023; Du et al., 2023): Menunjukkan bahwa refleksi berulang memperbaiki kualitas output, namun refleksi oleh model yang sama berisiko mengalami *self-bias* / konvergensi semu. Sistem kita mengujinya secara langsung melalui perbandingan `S2` (*Same-Model*) vs `S3` (*Cross-Model*).
4. **Automated Fact-Checking & LLM-as-a-Judge** (Min et al. / FActScore, 2023; Es et al. / RAGAS, 2024): Menggunakan dekomposisi klaim atomik untuk menilai *Faithfulness*. Penting untuk menekankan pemisahan ketat antara **Model Agen** dengan **Model Juri Independen** untuk menjaga objektivitas evaluasi.

---

## 4. Pemetaan Arsitektur Sistem (Terverifikasi dari Codebase)

Seluruh logika inti pada branch `main` dipetakan ke dalam blok arsitektur riset berikut (pada branch `research`, modul evaluasi di `src/evaluation/` dan `research/` membaca komponen ini secara *read-only* tanpa memodifikasi alur produksi magang):

1. **Layer 1 — Hybrid & Corrective Retriever** ([`src/retriever/search.py`](../src/retriever/search.py)):
   - Model embedding multibahasa: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` pada PostgreSQL + `pgvector` (koleksi `wiki_travelista`, **4.824 chunks** per 26 Nov 2026).
   - *Subquery Decomposition & Companion Entity Expansion* (`extract_subqueries`, `expand_search_terms`).
   - *Dynamic Wikipedia Fallback & Auto-Caching* (`fetch_wikipedia_multi` ketika sumber unik $< 3$ atau tidak ada kecocokan kuat).
   - *Context Relevance Grader* (`grade_candidate_sources`, `temperature=0.0`) + *Round-Robin Diversification* (`diversify_chunks`, `k=15`).
2. **Layer 2 — Iterative Multi-Agent Generation & Verification** ([`src/agents/orchestrator.py`](../src/agents/orchestrator.py)):
   - **Agent Writer** ([`writer_agent.py`](../src/agents/writer_agent.py)): Menyusun narasi 5–8 paragraf berbahasa Indonesia hanya dari `KONTEKS ASLI`, memadukan $\ge 2$ sumber jika tersedia, serta menerapkan deduplikasi URL pada footer `**Sumber Referensi:**`.
   - **Agent Reviewer / Checker 1** ([`reviewer_agent.py`](../src/agents/reviewer_agent.py)): *Fact-checker* deterministik (`temperature=0.0`) yang memverifikasi kesesuaian klaim/angka terhadap konteks, panjang 5–8 paragraf, dan variasi sitasi unik (`LULUS` atau `REVISI: ...`, maksimal `MAX_RETRIES=3`).
3. **Layer 3 — Post-Verification & Operational Automation** ([`src/automation/`](../src/automation/)):
   - **Trend Hunter** (`trend_hunter.py`), **Smart Model Router** (`model_router.py`), **Draft Validity Guard** (`daily_pipeline.py`), **Final Gatekeeper / Checker 2** (`final_checker_agent.py`), **Vision Reviewer** (`vision_reviewer.py`), dan **CMS Adapter** (`travelista_adapter.py`).

> **Catatan Reproduksibilitas Kritis untuk Paper:**  
> Pada mode produksi (`src/agents/llm_factory.py`), `ResilientChatModel` dapat melakukan *failover* otomatis ke provider lain saat terkena `HTTP 413/429`. **Untuk eksperimen riset terkontrol (`src/evaluation/experiment_runner.py`), fitur failover siluman harus dicatat secara eksplisit atau dinonaktifkan (`disable_failover=True`)**, agar setiap artikel benar-benar merepresentasikan kinerja model yang diuji tanpa kontaminasi model cadangan.

---

## 5. Desain Eksperimen SINTA 1 (Yang Harus Dijalankan)

### 5.1 Desain 4-Arm Ablation Study (`N = 45` Topik Terkontrol)
Dataset uji dikurasi dalam [`research/benchmark_topics.json`](./benchmark_topics.json):
* **40 Topik In-Domain** (10 topik per genre resmi: *Wisata & Destinasi*, *Kuliner Nusantara*, *Sejarah & Misteri Lokal*, *Budaya & Fakta Unik*), mencakup keragaman wilayah Indonesia.
* **5 Topik Out-of-Context / Adversarial Probes** (untuk menguji apakah sistem jujur menolak menulis ketika konteks relevan tidak tersedia, atau tetap berhalusinasi).

Empat konfigurasi sistem yang dibandingkan pada topik yang **persis sama**:

| ID | Nama Sistem | Retriever | Grader & Wiki Fallback | Writer | Reviewer | Tujuan Ilmiah |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **S0** | Zero-Shot LLM | Tidak | Tidak | Model $A$ | Tidak | Mengukur tingkat halusinasi parametrik murni |
| **S1** | Standard RAG | `pgvector` Top-k | Tidak | Model $A$ | Tidak | Baseline RAG standar (tanpa Grader & Reviewer) |
| **S2** | Single-Model Multi-Agent RAG | `pgvector` + Fallback | Ya | Model $A$ | Model $A$ (`temp=0.0`) | Mengukur efek siklus revisi tanpa keragaman model (*self-reflection*) |
| **S3** | **Proposed Cross-Model Multi-Agent RAG** | `pgvector` + Fallback | Ya | Model $A$ | **Model $B$** (`temp=0.0`, $B \neq A$) | Mengukur kontribusi verifikasi lintas-model terhadap mitigasi bias & halusinasi |

> **Variasi Pasangan Model S3 yang Disarankan:** Uji minimal 2 kombinasi representatif (misal `Gemini 3.5 Flash` + `GPT-OSS 120B` vs `Gemini 3.5 Flash` + `Command A+` atau `Command A+` + `GPT-OSS 120B`) untuk menjawab **RQ3**.

### 5.2 Logging Wajib Selama Eksperimen (Mengatasi Gap Data Produksi)
Setiap kali eksperimen berjalan (`src/evaluation/experiment_runner.py`), wajib menyimpan JSONL/CSV lengkap berisi:
1. `topic_id`, `topic`, `genre`, `split` (`in_domain` / `out_of_context`), `system_arm` (`S0`–`S3`).
2. `retrieved_context` (teks eksak konteks yang diberikan ke Writer — **kunci utama agar RAGAS Faithfulness valid!**).
3. `draft_v1` (draf iterasi pertama sebelum revisi Reviewer) & `draft_final` (draf setelah siklus selesai).
4. `revision_history` (catatan revisi Reviewer di tiap iterasi), `revision_count`, `is_passed` (*Convergence*).
5. `configured_writer_model`, `configured_reviewer_model`, `actual_models_used`, `failover_triggered`.
6. `writer_tokens`, `reviewer_tokens`, `grader_tokens`, `total_tokens`, `retrieval_latency_s`, `total_latency_s`.

### 5.3 Tiga Lapis Evaluasi Objektif
1. **Lapis 1 — Independent Judge & RAGAS (`src/evaluation/ragas_eval.py`):**
   - **Wajib gunakan LLM Juri Independen** di luar keluarga model yang sedang diuji sebagai Writer/Reviewer (misal `openai/gpt-4o` atau `gpt-4o-mini` / model terpisah dengan `temperature=0.0`).
   - Hitung **Faithfulness**, **Answer Relevance**, **Context Precision**, **Out-of-Context Refusal Accuracy**, dan **Correction Efficacy** ($\Delta\text{Faithfulness} = \text{Faithfulness}(\text{draft\_final}) - \text{Faithfulness}(\text{draft\_v1})$).
2. **Lapis 2 — Uji Injeksi Halusinasi / Confusion Matrix (`src/evaluation/hallucination_injection.py`):**
   - Ambil ~30–40 pasangan `(context, clean_draft)` yang terverifikasi faktual.
   - Suntikkan 4 jenis halusinasi sintetis terkontrol ke sebagian draf: *(a) Numeric/Year Distortion*, *(b) Entity/Location Substitution*, *(c) Fabricated Historical/Cultural Claim*, *(d) Citation URL Mismatch*.
   - Jalankan `Agent Reviewer` secara *blind* dan hitung **True Positive, False Positive, True Negative, False Negative, Precision, Recall, Specificity, dan F1-Score**.
3. **Lapis 3 — Blind Human Evaluation (`research/HUMAN_EVALUATION_RUBRIC.md`):**
   - 2–3 evaluator manusia (misal tim redaktur Travelista.id) menilai secara acak & *blind* minimal 20–30 sampel perbandingan (`S1` vs `S3`, masing-masing terhadap konteks aslinya).
   - Hitung kesepakatan antar-penilai (**Cohen's Kappa $\kappa$** untuk 2 rater / **Fleiss' Kappa** untuk $\ge 3$ rater).

### 5.4 Uji Signifikansi Statistik (`src/evaluation/statistical_analysis.py`)
* Uji normalitas (*Shapiro-Wilk*).
* Uji komparasi berpasangan antar-arm pada topik yang sama: **Wilcoxon signed-rank test** (non-parametrik) atau *Paired t-test* (jika normal) + **Friedman test** untuk perbandingan simultan `S0`–`S3`.
* Laporkan **p-value**, **Cliff's delta / Cohen's d** (*effect size*), dan **95% Confidence Interval**.

---

## 6. Audit Data Produksi Eksisting (`daily_auto_articles`, $N=60$) — Data Pendukung Sah

Data operasional dari branch `main` yang sudah terekam di Supabase (`28 Okt – 25 Nov 2026`, diverifikasi 26 Nov 2026) **tetap sangat berharga**, namun posisikan di paper sebagai **Studi Kasus Deployment Otonom Longitudinal (*Operational Field Study*)**, dengan ringkasan fakta terukur berikut:

* **Volume Produksi Terverifikasi**: **60 artikel** (Kuliner: 15, Budaya: 13, Sejarah: 17, Wisata: 15), **4.824 vector chunks** di `pgvector`.
* **Operational Convergence Rate (Checker 1)**: **54/60 (90,0%)** lulus dalam $\le 3$ iterasi:
  - Lulus pada iterasi ke-1 (*First-Pass*): **30/60 (50,0%)**
  - Lulus pada iterasi ke-2: **13/60 (21,7%)** (kumulatif 71,7%)
  - Lulus pada iterasi ke-3: **11/60 (18,3%)** (kumulatif 90,0%)
  - Gagal konvergen setelah 3 iterasi: **6/60 (10,0%)** — *temuan menarik untuk Error Analysis*: 5 dari 6 kasus gagal terjadi pada pasangan `gemini-3.5-flash` (Writer) $\rightarrow$ `cohere/command-a-plus-05-2026` (Reviewer), sedangkan `gemini-3.5-flash` $\rightarrow$ `groq/openai/gpt-oss-120b` mencatat **12/12 (100%)** kelulusan dengan rata-rata 1,50 iterasi!
* **Gatekeeper Compliance (Checker 2)**: **58/60 (96,67%)** lolos, rata-rata skor SEO **98,27/100** ($n=49$), dan skor Vision **90,33/100** ($n=60$, 100% foto nyata Wikimedia Commons).
* **Profil Konsumsi Token & Latensi Aktual**: Rata-rata `writer_tokens` = **10.517,2**, `reviewer_tokens` = **11.285,6**, `grader_tokens` = **1.550,1**, `final_checker_tokens` = **4.088,7**; rata-rata latensi per genre berkisar **164,9 detik** (*Sejarah*) hingga **243,7 detik** (*Wisata*).

> **Peringatan Integritas Ilmiah:** Jangan mengutip angka klaim informal dari `docs_magang/` (misal *"Insiden 429 turun ke 0%"* atau *"Akurasi prediksi token > 90%"*) ke dalam paper SINTA 1 kecuali Anda mengukur dan membuktikannya kembali secara empiris.

---

## 7. Kerangka Naskah Jurnal (IMRaD Outline)

1. **Title & Abstract** (Latar belakang halusinasi berita/artikel ID, arsitektur usulan, ringkasan temuan kuantitatif $\Delta$ Faithfulness, Confusion Matrix, & Kappa).
2. **1. Introduction** (Urgensi jurnalisme pariwisata/budaya ID berdurasi panjang, kelemahan LLM & RAG standar, kontribusi & RQ1–RQ4).
3. **2. Related Work** (RAG, CRAG/Self-RAG, Multi-Agent Verification & Self-Preference Bias, Evaluasi RAGAS & Indonesian NLP).
4. **3. Proposed Framework & Methodology** (Arsitektur 3-Layer, formulasi matematis metrik Faithfulness, Correction Efficacy, Convergence Rate, protokol eksperimen `S0`–`S3`, Hallucination Injection, & Human Eval).
5. **4. Experimental Results**
   - 4.1 *Ablation Study (`S0` vs `S1` vs `S2` vs `S3`)* & Uji Signifikansi Statistik
   - 4.2 *Correction Efficacy ($\Delta$ Draft 1 vs Final)* & *Out-of-Context Refusal*
   - 4.3 *Reviewer Sensitivity Analysis (Confusion Matrix pada Injeksi Halusinasi)*
   - 4.4 *Cross-Model Pairing, Cost-Latency Trade-off, & Human Evaluation ($\kappa$)*
   - 4.5 *Longitudinal Production Deployment Case Study (`Travelista.id`, $N=60$)*
6. **5. Discussion, Error Analysis, & Threats to Validity** (Bedah kasus kegagalan model/topik, keterbatasan sumber Wikipedia CC-BY-SA, risiko bias LLM Judge, implikasi praktis redaksi).
7. **6. Conclusion & Future Work**.
