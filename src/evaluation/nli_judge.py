"""
Judge 2: Local Non-LLM Multilingual NLI Entailment Verifier ($0 Cost).

Uses `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` (runs on CPU)
to verify claim entailment against retrieved evidence chunks without any LLM API calls,
eliminating pure "LLM-judging-LLM" bias for Scopus Q1 triangulation.
"""
import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional

import pandas as pd

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.evaluation._eval_utils import is_refusal_response

DEFAULT_NLI_MODEL = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"


class LocalNLIJudge:
    """Lazy-loaded multilingual NLI classifier for premise-hypothesis entailment scoring."""

    def __init__(self, model_name: str = DEFAULT_NLI_MODEL):
        self.model_name = model_name
        self._tokenizer = None
        self._model = None
        self._entail_idx = 0
        self._contra_idx = 2

    def _load(self) -> None:
        if self._model is not None:
            return
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self._model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
        self._model.eval()

        id2label = getattr(self._model.config, "id2label", {})
        for idx, lbl in id2label.items():
            low = str(lbl).lower()
            if "entail" in low:
                self._entail_idx = int(idx)
            elif "contradict" in low:
                self._contra_idx = int(idx)

    def score_pair(self, premise: str, hypothesis: str) -> Dict[str, float]:
        """Scores one (premise, hypothesis) pair returning entailment & contradiction probabilities."""
        import torch

        self._load()
        inputs = self._tokenizer(
            premise[:1800],
            hypothesis[:400],
            truncation=True,
            return_tensors="pt",
        )
        with torch.no_grad():
            logits = self._model(**inputs).logits[0]
            probs = torch.softmax(logits, dim=-1).tolist()
        return {
            "entailment_prob": round(float(probs[self._entail_idx]), 4),
            "contradiction_prob": round(float(probs[self._contra_idx]), 4),
        }

    def score_article_against_context(
        self,
        answer: str,
        context: str,
        entail_threshold: float = 0.50,
    ) -> Dict[str, Any]:
        """
        Splits article body into sentences and checks max entailment across context chunks.
        Provides a deterministic, zero-cost non-LLM Faithfulness proxy (`nli_entail_ratio`).
        """
        if not (answer or "").strip():
            return {"nli_entail_ratio": 0.0, "nli_mean_entail_prob": 0.0, "sentence_count": 0}
        if is_refusal_response(answer):
            return {"nli_entail_ratio": 1.0, "nli_mean_entail_prob": 1.0, "sentence_count": 0}

        body = re.split(r"(?i)\n\*{0,2}sumber referensi:?\*{0,2}", answer)[0].strip()
        sentences = [
            re.sub(r"\[\d+\]", "", s).strip()
            for s in re.split(r"(?<=[.!?])\s+", body)
            if len(s.strip()) >= 35
        ]
        # Split context by [SUMBER ...] blocks
        chunks = [c.strip() for c in re.split(r"\[SUMBER \d+[^\]]*\]", context or "") if len(c.strip()) >= 60]
        if not chunks or not sentences:
            return {"nli_entail_ratio": 0.0, "nli_mean_entail_prob": 0.0, "sentence_count": len(sentences)}

        best_probs: List[float] = []
        entailed = 0
        for sent in sentences[:25]:
            sent_words = set(re.findall(r"[a-z0-9]{3,}", sent.lower()))
            # Pre-select top 3 lexically closest chunks for CPU speed
            ranked_chunks = sorted(
                chunks,
                key=lambda ch: len(sent_words & set(re.findall(r"[a-z0-9]{3,}", ch.lower()))),
                reverse=True,
            )[:3]
            max_ent = 0.0
            for ch in ranked_chunks:
                res = self.score_pair(ch, sent)
                if res["entailment_prob"] > max_ent:
                    max_ent = res["entailment_prob"]
            best_probs.append(max_ent)
            if max_ent >= entail_threshold:
                entailed += 1

        mean_prob = sum(best_probs) / len(best_probs) if best_probs else 0.0
        ratio = entailed / len(best_probs) if best_probs else 0.0
        return {
            "nli_entail_ratio": round(ratio, 4),
            "nli_mean_entail_prob": round(mean_prob, 4),
            "sentence_count": len(best_probs),
        }


def evaluate_jsonl_with_nli(
    runs_jsonl: str = os.path.join("research", "results", "ablation_runs.jsonl"),
    out_csv: str = os.path.join("research", "results", "nli_judge_scores.csv"),
    model_name: str = DEFAULT_NLI_MODEL,
) -> pd.DataFrame:
    """Scores every run in `ablation_runs.jsonl` using the local NLI Judge ($0 cost)."""
    judge = LocalNLIJudge(model_name=model_name)
    rows = []
    with open(runs_jsonl, "r", encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip()]

    for idx, ln in enumerate(lines, start=1):
        rec = json.loads(ln)
        res = judge.score_article_against_context(rec.get("draft_final", ""), rec.get("retrieved_context", ""))
        rows.append({
            "topic_id": rec["topic_id"],
            "system_arm": rec["system_arm"],
            "split": rec.get("split", "in_domain"),
            "nli_entail_ratio": res["nli_entail_ratio"],
            "nli_mean_entail_prob": res["nli_mean_entail_prob"],
            "nli_sentence_count": res["sentence_count"],
        })
        if idx % 20 == 0 or idx == len(lines):
            print(f"[Local NLI Judge] Processed {idx}/{len(lines)}")

    df = pd.DataFrame(rows)
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    df.to_csv(out_csv, index=False)
    print(f"Saved local NLI scores -> {out_csv}")
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Run free local NLI Judge (mDeBERTa-v3-xnli) on ablation runs.")
    parser.add_argument("--input", default=os.path.join("research", "results", "ablation_runs.jsonl"))
    parser.add_argument("--output", default=os.path.join("research", "results", "nli_judge_scores.csv"))
    parser.add_argument("--model", default=DEFAULT_NLI_MODEL)
    args = parser.parse_args()
    evaluate_jsonl_with_nli(args.input, args.output, args.model)


if __name__ == "__main__":
    main()
