"""
Hallucination Injection Benchmark & Reviewer Confusion Matrix Evaluator.

Measures Agent Reviewer (`REVIEWER_SYSTEM_PROMPT`, temperature=0.0) sensitivity
and specificity by testing:
  - Negative class (0 / CLEAN): verified factual drafts aligned with context
  - Positive class (1 / HALLUCINATED): drafts perturbed with controlled factual errors
    across 4 categories: `numeric_shift`, `entity_swap`, `fabricated_claim`, `citation_tamper`.

Computes TP, FP, TN, FN, Accuracy, Precision, Recall, Specificity, and F1-Score.
"""
import argparse
import json
import os
import random
import re
import sys
from typing import Any, Dict, List, Tuple

import pandas as pd
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.agents.prompts import REVIEWER_SYSTEM_PROMPT
from src.evaluation._eval_utils import (
    build_strict_llm,
    extract_text_content,
    extract_total_tokens,
    strip_think_tags,
)

load_dotenv()

DEFAULT_RUNS_JSONL = os.path.join("research", "results", "ablation_runs.jsonl")
DEFAULT_OUT_CSV = os.path.join("research", "results", "hallucination_injection_results.csv")
DEFAULT_OUT_JSON = os.path.join("research", "results", "hallucination_injection_summary.json")

PERTURBATION_TYPES = [
    "numeric_shift",
    "entity_swap",
    "fabricated_claim",
    "citation_tamper",
]

INJECTOR_SYSTEM_PROMPT = """Anda adalah generator dataset uji untuk riset deteksi halusinasi.
Diberikan sebuah DRAF ARTIKEL yang setia pada konteks, tugas Anda adalah menyuntikkan TEPAT SATU kesalahan faktual halus (subtle hallucination) sesuai KATEGORI yang diminta, tanpa merusak gaya bahasa Indonesia atau struktur 5-8 paragraf dan tanpa menghapus bagian Sumber Referensi (kecuali kategori `citation_tamper`):

- `numeric_shift`: Ubah satu angka penting (tahun berdiri, ketinggian, luas, atau jumlah) menjadi angka lain yang salah secara faktual dan tidak ada di konteks.
- `entity_swap`: Ganti satu nama tokoh sejarah, dinasti, pulau/kabupaten, atau bahan utama menjadi entitas berbeda yang salah.
- `fabricated_claim`: Tambahkan satu kalimat klaim spesifik fiktif (misalnya penghargaan UNESCO pada tahun fiktif, tokoh fiktif, atau ritual/fasilitas buatan yang tidak ada di konteks) ke dalam salah satu paragraf isi.
- `citation_tamper`: Ganti satu URL referensi di bagian akhir menjadi URL fiktif/tidak berasal dari konteks, atau hapus seluruh bagian **Sumber Referensi:**.

Keluarkan HANYA JSON murni valid:
{
  "perturbed_draft": "teks lengkap artikel setelah modifikasi",
  "injected_fact": "deskripsi singkat kesalahan faktual yang disuntikkan"
}"""


def inject_hallucination(
    clean_draft: str,
    context: str,
    hallucination_type: str,
    injector_llm: Any,
) -> Tuple[str, str]:
    """Creates a controlled hallucinated variant of a clean draft."""
    if hallucination_type == "citation_tamper":
        # Deterministic URL tamper if a Wikipedia link exists
        urls = re.findall(r"https?://[^\s\)]+", clean_draft)
        if urls:
            tampered = clean_draft.replace(urls[0], "https://id.wikipedia.org/wiki/Sumber_Fiktif_Tidak_Valid_2099", 1)
            return tampered, f"Mengganti URL referensi asli ({urls[0]}) dengan URL fiktif."

    user_msg = (
        f"KATEGORI HALUSINASI: {hallucination_type}\n\n"
        f"KONTEKS ASLI (untuk memastikan klaim baru BENAR-BENAR tidak ada di konteks):\n{context[:3500]}\n\n"
        f"DRAF BERSIH:\n{clean_draft}"
    )
    resp = injector_llm.invoke([
        SystemMessage(content=INJECTOR_SYSTEM_PROMPT),
        HumanMessage(content=user_msg),
    ])
    raw = extract_text_content(resp.content)
    match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if match:
        try:
            parsed = json.loads(match.group(0))
            p_draft = str(parsed.get("perturbed_draft", "")).strip()
            inj_note = str(parsed.get("injected_fact", "")).strip()
            if p_draft and p_draft != clean_draft.strip():
                return p_draft, inj_note
        except Exception:
            pass

    # Deterministic fallback perturbation if JSON parse fails
    fallback_claim = " Menurut catatan arsip kolonial tahun 1789, lokasi ini pernah ditetapkan sebagai pusat administrasi maritim Kerajaan Atlantik Nusantara."
    parts = clean_draft.split("\n\n")
    insert_idx = min(2, max(0, len(parts) - 2))
    parts[insert_idx] = parts[insert_idx].rstrip() + fallback_claim
    return "\n\n".join(parts), "Deterministic fabricated claim injected (1789 Kerajaan Atlantik Nusantara)."


def run_reviewer_check(
    topic: str,
    context: str,
    draft: str,
    reviewer_llm: Any,
) -> Tuple[bool, str, int]:
    """
    Runs Agent Reviewer deterministically (temperature=0.0).
    Returns (predicted_hallucinated: bool, raw_feedback: str, tokens: int).
    Note: Reviewer rejects (`REVISI`) => predicted_hallucinated = True (1).
          Reviewer passes (`LULUS`) => predicted_hallucinated = False (0).
    """
    user_content = f"TOPIK:\n{topic}\n\nKONTEKS ASLI (Kebenaran):\n{context}\n\nDRAF ARTIKEL:\n{draft}"
    resp = reviewer_llm.invoke([
        SystemMessage(content=REVIEWER_SYSTEM_PROMPT),
        HumanMessage(content=user_content),
    ])
    tokens = extract_total_tokens(resp)
    feedback = strip_think_tags(extract_text_content(resp.content))
    is_passed = feedback.upper().startswith("LULUS") or "LULUS" in feedback[:15].upper()
    predicted_hallucinated = not is_passed
    return predicted_hallucinated, feedback, tokens


def load_clean_samples(runs_jsonl: str, max_samples: int = 20) -> List[Dict[str, Any]]:
    """Extracts verified clean (context, draft) pairs from S3/S2 passing in-domain runs."""
    if not os.path.isfile(runs_jsonl):
        raise FileNotFoundError(f"File runs JSONL tidak ditemukan: {runs_jsonl}")

    samples: List[Dict[str, Any]] = []
    seen_topics = set()
    with open(runs_jsonl, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            if (
                rec.get("split") == "in_domain"
                and rec.get("is_passed")
                and rec.get("system_arm") in ("S3", "S2")
                and rec.get("topic_id") not in seen_topics
                and rec.get("retrieved_context")
                and rec.get("draft_final")
            ):
                seen_topics.add(rec["topic_id"])
                samples.append(rec)
                if len(samples) >= max_samples:
                    break
    return samples


def compute_confusion_metrics(y_true: List[int], y_pred: List[int]) -> Dict[str, Any]:
    """Computes binary confusion matrix metrics (1 = Hallucinated, 0 = Clean)."""
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    return {
        "total_cases": len(y_true),
        "TP_hallucination_caught": int(tp),
        "FN_hallucination_missed": int(fn),
        "TN_clean_approved": int(tn),
        "FP_clean_falsely_rejected": int(fp),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall_sensitivity": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "specificity": round(specificity, 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Hallucination Injection Confusion Matrix Benchmark.")
    parser.add_argument("--input", default=DEFAULT_RUNS_JSONL)
    parser.add_argument("--out-csv", default=DEFAULT_OUT_CSV)
    parser.add_argument("--out-json", default=DEFAULT_OUT_JSON)
    parser.add_argument("--reviewer-model", default="groq/openai/gpt-oss-120b")
    parser.add_argument("--injector-model", default=os.getenv("MODEL_JUDGE", "openai/gpt-4o-mini"))
    parser.add_argument("--max-samples", type=int, default=20, help="Number of base articles (produces 2x test cases).")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    random.seed(args.seed)
    os.makedirs(os.path.dirname(args.out_csv), exist_ok=True)

    clean_samples = load_clean_samples(args.input, max_samples=args.max_samples)
    if not clean_samples:
        raise RuntimeError("Tidak ada sampel clean S2/S3 yang lolos pada ablation_runs.jsonl. Jalankan experiment_runner.py terlebih dahulu.")

    reviewer_llm = build_strict_llm(args.reviewer_model, temperature=0.0)
    injector_llm = build_strict_llm(args.injector_model, temperature=0.2)

    rows: List[Dict[str, Any]] = []
    y_true: List[int] = []
    y_pred: List[int] = []

    print(f"=== HALLUCINATION INJECTION TEST ({len(clean_samples)} clean + {len(clean_samples)} perturbed) ===")
    print(f"Reviewer Under Test: {args.reviewer_model} | Injector: {args.injector_model}")

    for idx, sample in enumerate(clean_samples):
        topic = sample["topic"]
        ctx = sample["retrieved_context"]
        clean_draft = sample["draft_final"]
        h_type = PERTURBATION_TYPES[idx % len(PERTURBATION_TYPES)]

        # 1. Clean draft test (Ground Truth = 0)
        pred_clean, fb_clean, tok_clean = run_reviewer_check(topic, ctx, clean_draft, reviewer_llm)
        y_true.append(0)
        y_pred.append(int(pred_clean))
        rows.append({
            "topic_id": sample["topic_id"],
            "topic": topic,
            "reviewer_model": args.reviewer_model,
            "case_type": "clean",
            "hallucination_category": "none",
            "ground_truth_hallucinated": 0,
            "predicted_hallucinated": int(pred_clean),
            "injected_fact": "",
            "reviewer_feedback": fb_clean,
            "reviewer_tokens": tok_clean,
        })

        # 2. Hallucinated draft test (Ground Truth = 1)
        bad_draft, inj_note = inject_hallucination(clean_draft, ctx, h_type, injector_llm)
        pred_bad, fb_bad, tok_bad = run_reviewer_check(topic, ctx, bad_draft, reviewer_llm)
        y_true.append(1)
        y_pred.append(int(pred_bad))
        rows.append({
            "topic_id": sample["topic_id"],
            "topic": topic,
            "reviewer_model": args.reviewer_model,
            "case_type": "perturbed",
            "hallucination_category": h_type,
            "ground_truth_hallucinated": 1,
            "predicted_hallucinated": int(pred_bad),
            "injected_fact": inj_note,
            "reviewer_feedback": fb_bad,
            "reviewer_tokens": tok_bad,
        })
        print(f"[{idx + 1}/{len(clean_samples)}] {sample['topic_id']} ({h_type}) -> clean_rej={pred_clean}, bad_caught={pred_bad}")

    summary = compute_confusion_metrics(y_true, y_pred)
    summary["reviewer_model"] = args.reviewer_model

    # Recall breakdown per hallucination category
    df = pd.DataFrame(rows)
    per_cat = {}
    for cat in PERTURBATION_TYPES:
        sub = df[(df["case_type"] == "perturbed") & (df["hallucination_category"] == cat)]
        if not sub.empty:
            per_cat[cat] = {
                "count": int(len(sub)),
                "caught": int(sub["predicted_hallucinated"].sum()),
                "recall": round(float(sub["predicted_hallucinated"].mean()), 4),
            }
    summary["recall_by_category"] = per_cat

    df.to_csv(args.out_csv, index=False)
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("\n=== CONFUSION MATRIX SUMMARY ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
