# Panduan Eksekusi Eksperimen SINTA 1 (Branch `research`)

Semua skrip di bawah ini berjalan **terisolasi penuh** di branch `research`, membaca prompt/retriever inti tanpa memodifikasi `src/automation/`, `run_daily_job.py`, `app.py`, `experiment_metrics.csv`, atau menulis ke `daily_auto_articles`.

---

## Langkah 0: Ekspor Data Produksi Longitudinal (`N=60`, Read-Only)
Menghasilkan tabel ringkasan dan CSV bersih dari data historis Supabase `daily_auto_articles`:
```powershell
python src/evaluation/statistical_analysis.py --production
```
Output:
- `research/results/production_longitudinal_articles.csv`
- `research/results/production_longitudinal_summary.md`

---

## Langkah 1: Uji Pilot (*Smoke Test* 4 Topik = 1 per Genre)
Sebelum menjalankan 45 topik penuh, uji terlebih dahulu 4 topik untuk memastikan API key & estimasi biaya token aman:
```powershell
python src/evaluation/ablation_study.py --quick --writer-model gemini/gemini-3.5-flash --reviewer-model groq/openai/gpt-oss-120b --judge-model openai/gpt-4o-mini
```

---

## Langkah 2: Eksperimen Penuh 4-Arm Ablation (`N=45` Topik)
Menjalankan perbandingan `S0` (Zero-Shot), `S1` (Standard RAG), `S2` (Single-Model RAG), dan `S3` (Cross-Model Corrective Multi-Agent RAG) pada seluruh korpus `research/benchmark_topics.json`. Mendukung fitur *resume* otomatis jika terputus:
```powershell
python src/evaluation/experiment_runner.py --arms S0 S1 S2 S3 --writer-model gemini/gemini-3.5-flash --reviewer-model groq/openai/gpt-oss-120b --cooldown 3
```
*(Opsional RQ3 — Variasi pasangan model S3 kedua, misal Writer `gemini/gemini-3.5-flash` + Reviewer `cohere/command-a-plus-05-2026`)*:
```powershell
python src/evaluation/experiment_runner.py --arms S3 --writer-model gemini/gemini-3.5-flash --reviewer-model cohere/command-a-plus-05-2026 --cooldown 3
```

---

## Langkah 3: Evaluasi Independen (RAGAS Faithfulness & Correction Efficacy)
Menilai Draf 1 vs Draf Final dengan model juri independen (`openai/gpt-4o-mini` atau `openai/gpt-4o`, `temperature=0.0`):
```powershell
python src/evaluation/ragas_eval.py --judge-model openai/gpt-4o-mini
```
Output: `research/results/evaluated_metrics.csv` & `research/results/evaluated_runs.jsonl`.

---

## Langkah 4: Uji Injeksi Halusinasi (*Confusion Matrix Agent Reviewer*)
Mengukur *Precision*, *Recall*, *Specificity*, dan *F1-Score* Agent Reviewer pada draf bersih vs draf yang disuntik 4 jenis halusinasi sintetis:
```powershell
python src/evaluation/hallucination_injection.py --reviewer-model groq/openai/gpt-oss-120b --max-samples 20
```
Output: `research/results/hallucination_injection_results.csv` & `research/results/hallucination_injection_summary.json`.

---

## Langkah 5: Uji Signifikansi Statistik & Evaluasi Manusia (*Cohen's Kappa*)
1. **Hitung Friedman, Wilcoxon, Paired t-test, dan Cliff's delta:**
   ```powershell
   python src/evaluation/statistical_analysis.py --ablation
   ```
2. **Buat lembar *Blind Human Evaluation* (`S1` vs `S3` anonim):**
   ```powershell
   python src/evaluation/statistical_analysis.py --human-template
   ```
   Setelah 2 editor mengisi kolom `rater1_*` dan `rater2_*` di `research/results/human_eval_blind_sheet.csv` sesuai `research/HUMAN_EVALUATION_RUBRIC.md`, hitung kesepakatan penilai:
   ```powershell
   python src/evaluation/statistical_analysis.py --human-irr
   ```
