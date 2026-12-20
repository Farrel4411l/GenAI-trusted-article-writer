# Dokumentasi Audit Peer-Review Kritis & Rencana Perbaikan Tuntas (`v2.1` — JUTIF & `Trainable ACV-RAG`)

> **Tanggal Audit & Perencanaan:** 20 Desember 2026  
> **Branch Riset:** `research` (`c:\Users\Farrel\Documents\cobapenelitianpart3`, HEAD `c9befa8`)  
> **Keputusan Peneliti (Terkunci):** **(1) Opsi A** untuk Blok R1–R2 (`Controlled Paired Branching` + perbaikan `surgical_verifier.py`); **(2) Tambahkan Judge 2 Frontier (`gpt-6.2-sol`)** pada seluruh 5 *arm* Tabel 8 (`N=37`) via Batch (`~$0.81`); **(3) Pertahankan *header* bawaan `JUTIF-Template.docx`**.  
> **Status Eksekusi:** **`SELESAI (Blok R1–R6 Tuntas — Keempat Pre-Execution Quality Gates Lulus 100%, 20 Desember 2026)`**

---

## 1. Ringkasan Verifikasi Forensik atas Kritik Peer-Review

Seluruh poin kritik *peer-review* eksternal telah diverifikasi secara *read-only* terhadap kode sumber, log JSON/CSV mentah, lingkungan `venv`, `JUTIF-Template.docx`, PDF terbaru (`c9befa8`), serta kueri *live* CrossRef, arXiv, dan OpenReview:

### A. Temuan yang Terbukti BENAR (Wajib Diperbaiki)
1. **Confounder `Draft v1` & Mismatch `reasoning_effort` Judge 1 (Tabel 8 / Gambar 14a):**
   - Pada `N = 37` topik *held-out*, `S3-Surgical-Local` `Draft v1` (`0.8903`) sudah unggul signifikan atas `S3-Surgical (API)` `Draft v1` (`0.8452`, `+4,51 pp`, Wilcoxon `p = 0.010325`) sebelum verifier lokal bekerja.
   - **Tiga akar penyebab di log:**
     1. *Mismatch `reasoning_effort` Judge 1:* Tier 1 dinilai oleh `gpt-6-luna-batch` dengan penalaran default (`~2.048` *reasoning tokens*, rata-rata `30,4–31,6` klaim/artikel), sedangkan `S3-Surgical-Local` dinilai oleh `gpt-6-luna-sync-none` (`reasoning_effort="none"`, `0` *reasoning tokens*, rata-rata `23,2–24,7` klaim/artikel).
     2. *Perbedaan Prompt Writer:* `S3-Surgical` & `S3-Surgical-Local` menggunakan `ACV_WRITER_SYSTEM_PROMPT` (wajib sitasi kalimat `[1]`, `[2]`), sedangkan `B1/B2/S3-Prose` menggunakan `WRITER_SYSTEM_PROMPT` — sehingga frasa *"identical prompt seeds"* di Section 2.6 tidak tepat.
     3. *Perbedaan Tanggal/Endpoint & `4/37` Konteks:* Tier 1 berjalan `29 Nov 2026` (`openrouter/google/gemini-3.5-flash-lite`), sedangkan `S3-Surgical-Local` berjalan `20 Des 2026` (`gemini/gemini-3.5-flash-lite`) dengan `retrieved_context` identik pada `33/37` topik (berbeda pada `H_W01`, `H_W08`, `H_S11`, `MH_26`).
   - *Catatan:* Pada **Judge 3 non-LLM (`mDeBERTa-v3-xnli`)** yang 100% seragam tanpa parameter `reasoning_effort`, `S3-Surgical-Local` (`0.5676`) tetap mengungguli `S3-Surgical API` (`0.4649`, `+10,27 pp`, Wilcoxon `p = 0.0497`) dan `S3-Prose` (`0.3297`, `p = 1.52e-5`).
2. **Ketidaksesuaian Algoritma 1 Baris 16–18 vs. Kode [`src/evaluation/surgical_verifier.py`](../src/evaluation/surgical_verifier.py):**
   - `LocalClaimVerifier.predict_batch()` membagi logit dengan $T^* = 1.3141$ lalu langsung mengambil `.argmax()`, sehingga Temperature Scaling menjadi *no-op* matematis dan `86,9%` (`246/283`) klaim gagal iterasi-1 adalah `UNSUPPORTED` (`7,65` klaim gagal dari `17,86` klaim/artikel).
   - `apply_zero_regression_guard()` mem-*bypass* penguncian paragraf jika `len(pre_paras) != len(post_paras)` — terjadi pada `15/37` (`40,5%`) artikel.
   - *Monotonic VAP rollback guard* (Algoritma 1 Baris 16–18) belum dikodekan di `surgical_verifier.py`, sehingga VAP sempat turun pada `22/37` (`59,5%`) artikel, `0/37` lulus bersih (`37/37` mentok `revision_count = 3`), *paragraph preservation* turun ke `18,74%`, regresi internal naik ke `24,95%`, dan total token naik `+36,0%` (`16.722,4 → 22.737,6`).
3. **Framing Sumbu-X Gambar 14(b) & Biaya End-to-End:** Gambar 9(b) memakai *Mean Total Tokens*, sedangkan Gambar 14(b) memakai *Mean Reviewer/Decomposer Tokens* yang menyembunyikan kenaikan Writer tokens `2,5×` (`5.404,8 → 13.543,7`). *(Klarifikasi panjang teks: kata artikel hanya berubah `−3,0%` dari `551,3` ke `534,8` kata, bukan pemangkasan ekstrem, namun wajib dilaporkan di Tabel 8.)*
4. **Kausalitas RQ2 & Detail Teknis Rumus/Grafik:**
   - Uji korelasi langsung pada 228 artikel menunjukkan entropi LOOCV tidak berkorelasi signifikan dengan *faithfulness* `S3-Prose` (`Spearman rho = -0.0493, p = 0.4588`; Pure `0.7901` vs Mixed `0.7886`, MWU `p = 0.7214`), dan ambang di `genre_purity_audit.py` L200 adalah `>= 0.15` (bukan `>= 0.20`).
   - Section 2.5 salah menyebut `ms-marco-MiniLM-L-6-v2` (kode aktual `retrieval_baselines.py` L114 memakai `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` yang memang multilingual) dan menulis threshold fiktif $\tau_{\text{OOC}}$ di Persamaan (6) padahal gate OOC menggunakan *LLM Context Relevance Grader*.
   - Inkonsistensi visual/teks pada Gambar 3 (urutan Step 4 vs Step 3), teks Gambar 7 (`0.528` vs `B1 0.552`), Gambar 9(b) (campur Tier 1 `15.2k` & Tier 2 `14.1k` vs teks `13.8k`), teks Gambar 11 (*"60-day"* vs *"60-article"* & penjelasan `40% + 10% = 50%`), catatan kaki Stress Suite Tabel 7 (`4×25` klaim *held-out* vs `5×20` artikel Suite 2), legenda tunggal Gambar 15(a), serta ketiadaan tabel contoh kualitatif.
5. **Koreksi Metadata 4 Referensi (dari 50 DOI yang 100% Resolve Live):**
   - `[7]` Yan et al. (CRAG): *Withdrawn* di OpenReview ICLR 2025 → harus ditulis sebagai *arXiv preprint* (`2024`).
   - `[38]` & `[39]` (*IP&M* Vol. 64 No. 2) tercatat tahun `2027` di CrossRef; `[34]` (*KBS* Vol. 331) tercatat tahun `2026` di CrossRef; `[24]` *CulturalBench* sub-judul final ACL 2025 *"...Through Human-AI Red-Teaming"*; `[33]` Budakoglu & Emekci membahas RAG vs Fine-Tuning umum (bukan *compact encoder verifier* di Gap 4).

### B. Kritik yang Terbukti TIDAK BENAR (Terbantahkan oleh Bukti Sistem & Template Resmi)
1. **String Model & Versi Library 100% Nyata:** `venv` dan log respons server API memverifikasi `Python 3.13.1`, `PyTorch 2.14.1+cu126`, `transformers 5.25.0`, `gpt-6-luna`, `gpt-6.2-sol-batch`, `gemini/gemini-3.5-flash-lite`, `openrouter/openai/gpt-oss-120b`, dan `openrouter/qwen/qwen3.8-flash`.
2. **Format 1 Kolom & Minimum Kata JUTIF Resmi:** `JUTIF-Template.docx` P15–P16 & Checklist Baris 2 secara resmi menetapkan kertas A4 **1 kolom** (*single or double column*) dengan panjang minimum `>= 4.000` kata.
3. **Visual PDF Terbaru (`c9befa8`) Bersih:** Gambar 7 (hal. 18), Gambar 12(a) (hal. 23), dan Referensi `[47]` (hal. 34, *"with Gradient-Disentangled Embedding Sharing"*) utuh 100% tanpa pemotongan.
4. **Dataset `NusantaraClaim-16K v2` & 4 Checkpoint Verifier Lokal Tetap Valid:** Tidak ada perubahan atau pelatihan ulang GPU 2 jam yang diperlukan pada dataset v2 maupun keempat model lokal.

---

## 2. Rencana Eksekusi Perbaikan (Blok R1 s.d. R6 — Menunggu Persetujuan Peneliti)

### Blok R1 & R2 — Perbaikan Eksperimen Held-Out `N=37` & `surgical_verifier.py`
* **Opsi A (Direkomendasikan — Perbaikan Penuh Kausal & Algoritmik):**
  1. **Controlled Paired Branching:** Jalankan `S3-Surgical-Local` mulai dari `retrieved_context` dan `draft_v1` yang **100% identik (*byte-for-byte*)** dengan `S3-Surgical (API)` pada ke-37 topik *held-out* (`Draft v1` keduanya sama persis di `0.8452`, `0,00 pp` *pre-verifier bias*).
  2. **Temperature-Calibrated Patch Threshold ($\tau_{\text{patch}}$):** Aktifkan $p = \text{softmax}(z / T^*)$ di `LocalClaimVerifier` dengan ambang $\tau_{\text{patch}}$ yang dikalibrasi hanya pada `val.jsonl` (`N=2.000`) untuk mencegah pembongkaran paragraf akibat klaim `UNSUPPORTED` berkeyakinan rendah.
  3. **Paragraph-Indexed Patching & Monotonic VAP Rollback:** Bedah hanya paragraf gagal (`P_fail`) sambil menyalin paragraf bersih (`P_clean`) secara *verbatim* di Python (`0%` bypass jumlah paragraf), serta terapkan *VAP rollback & early exit* persis sesuai Algoritma 1 Baris 16–18.
  4. **Penilaian Adil Judge 1 (+ Opsional Judge 2 Frontier):** Nilai `draft_final` & `answer_relevance` cabang lokal dengan `gpt-6-luna` penalaran default (100% seragam dengan Tier 1; estimasi **`~$0.06` Batch / `~$0.12` Sync**) + Judge 3 `mDeBERTa-v3-xnli` (`$0`) [+ opsional Judge 2 `gpt-6.2-sol` Batch pada `N=37` pasang, **`~$0.42`**].
  5. **Regenerasi `human_eval_taskB_local_sheet.csv` (`24` pasang)** dari hasil `S3-Surgical-Local` yang baru sebelum disebarkan ke rater kampus.
* **Opsi B (Minimal — Tanpa Run Ulang Pipeline):** Hanya menilai ulang `s3_local_end2end.jsonl` eksisting dengan Judge 1 penalaran default (`~$0.08` Batch / `~$0.16` Sync) dan merevisi Algoritma 1 serta klaim naskah agar mengakui ketiadaan *VAP rollback* dan kenaikan token `+36%`.

### Blok R3 — Penyelarasan RQ2 & Rumus Bagian 2.5
* Ubah teks ambang RQ2 menjadi `>= 0.15` sesuai `genre_purity_audit.py` L200; laporkan uji korelasi Spearman (`rho = -0.0493, p = 0.4588`) secara transparan sebagai karakterisasi struktural domain + motivasi Task C manusia.
* Ganti `ms-marco-MiniLM-L-6-v2` menjadi `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` dan selaraskan Persamaan (6) serta Algoritma 1 Baris 2 dengan mekanisme *LLM Context Relevance Grader* aktual di `retrieval_baselines.py`.

### Blok R4 — Perapian Grafik, Stress Suite `N=200`, Biaya End-to-End, & Tabel Kualitatif
* Perbaiki urutan kotak Gambar 3 (`Step 3: Cluster Split` → `Step 4: Synthesis`), narasi NLI Gambar 7, data *iso-topic* Tier 2 (`N=80`) pada Gambar 9(b), narasi Gambar 11, sumbu-X Total Token/Biaya USD End-to-End pada Gambar 14(b) & Tabel 8 (beserta jumlah kata/klaim `v1 → final`), serta pelabelan baseline spesifik pada Gambar 15(a).
* Jalankan Zero-Shot `mDeBERTa-v3-xnli` + URL Guard pada 200 kasus *Held-Out Stress Suite* (`$0`, ~5 detik GPU) untuk mengisi sel pembanding *apples-to-apples* di Tabel 7, perhalus klaim *shortcut* & ukuran sampel alami `CULTURAL_OVERGEN`, dan tambahkan **1 Tabel Contoh Kualitatif Bahasa Indonesia**.

### Blok R5 & R6 — Pembersihan 50 Referensi IEEE & Finalisasi Dokumen JUTIF
* Perbarui metadata `[7]` CRAG (*arXiv 2024*), tahun `[34]` (`2026`) & `[38]`–`[39]` (`2027`), sub-judul `[24]` *CulturalBench* + halaman prosiding 2025, serta penempatan sitasi `[33]` & konteks `[34], [36]–[41]`.
* Selaraskan Checklist Persamaan Baris 2 & konfirmasi preferensi *header* template ke Dosen Pembimbing, lalu bangun ulang DOCX + PDF dan jalankan audit visual menyeluruh.


---

## 3. Penguncian Keputusan Peneliti & 4 Pre-Execution Quality Gates (20 Desember 2026)

1. **Gate 1 — Keseragaman 100% Judge 1 + 10-Anchor Drift Check + Judge 2 (`gpt-6.2-sol`) 5-Arm:**
   - Terverifikasi di `batch_outputs.jsonl` bahwa `295/295` request ke-4 *arm* baseline (`B1`, `B2`, `S3-Prose`, `S3-Surgical API`) pada `N=37` menggunakan `gpt-6-luna` dengan `reasoning_effort` default (`reasoning_tokens > 0`).
   - `S3-Surgical-Local` baru dinilai tanpa `reasoning_effort="none"` + menyertakan `10` *anchor requests* dari `S3-Surgical API` (jika drift `> 0.01`, seluruh 5 *arm* dinilai ulang serentak dalam 1 Batch job `~$0.22`).
   - Judge 2 (`gpt-6.2-sol`) dijalankan via Batch pada `faith_final` seluruh **5 *arm* Tabel 8** (`~168` req baru = `~$0.81`, total OpenAI `~$0.87–$1.03` di dalam sisa saldo `~$1.68`).
2. **Gate 2 — Dekomposisi Kausal 3-Tangga `Draft v1`:** Menghapus *"identical prompt seeds"* di Section 2.6 dan melaporkan secara terpisah: (i) `B2 → S3-Prose v1` (`0.7858 → 0.8043`, efek *Corrective Retrieval + Grader*), (ii) `S3-Prose v1 → ACV Draft v1` (`0.8043 → 0.8452` di `N=37`; `0.8032 → 0.8574` di `N=250`, efek *Citation-Constrained Drafting* `[SUMBER i]`), dan (iii) `ACV Draft v1 → Final` dari `Draft v1` yang 100% identik antara API dan Local.
3. **Gate 3 — Protokol *Single-Shot Zero-Leakage* $\tau_{\text{patch}}^*$ & Metrik Anti-Pemangkasan:**
   - Pilih $\tau_{\text{patch}}^* \in \{0.50, 0.55, \dots, 0.90\}$ **hanya pada `val.jsonl` (`N=2.000`)** yang memaksimumkan $F_{0.5}$ deteksi halusinasi biner ($1 - p_{\text{SUP}}(T^*) \ge \tau$, syarat $\text{Specificity}_{\text{val}}(\text{SUP}) \ge 0.85$), kunci ke `training_summary.json`, lalu eksekusi `N=37` **tepat satu kali** (0 *test peeking*).
   - Catat dan tampilkan di Tabel 8 & Gambar 14(b): (a) Total USD/100 Artikel End-to-End (Grader + Writer + Decomposer + Checker), (b) Mean Total Tokens pada sumbu-X Gambar 14(b), dan (c) rata-rata kata (`words_v1 → words_final`), paragraf, dan klaim sebelum vs. sesudah patching.
4. **Gate 4 — Checklist Non-Kode Penuh R3–R6:** Urutan simbol `[CLS] c_i [SEP] E_i [SEP]` (Sec 2.4), `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` & Persamaan (6) *LLM Context Grader* (Sec 2.5), ambang `>= 0.15` & pelaporan jujur `Spearman rho = -0.0493 (p = 0.4588)` RQ2, perapian Gambar 3/7/9b/11/12a (`pad_inches=0.14`)/14b/15 + Zero-Shot Stress Suite Tabel 7 + Tabel 9 Contoh Kualitatif + koreksi metadata CrossRef/OpenReview `[7], [24], [33], [34], [38], [39]`, dengan mempertahankan *header* bawaan `JUTIF-Template.docx`.
