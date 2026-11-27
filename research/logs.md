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
