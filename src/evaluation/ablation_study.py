"""
Unified Entry Point for the SINTA 1 4-Arm Ablation Study.

Fixes legacy signature mismatches with `src.retriever.search.search_context`
and wraps `experiment_runner` + `ragas_eval` into a reproducible CLI workflow.
"""
import argparse
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.evaluation.experiment_runner import (
    DEFAULT_BENCHMARK_PATH,
    DEFAULT_OUTPUT_JSONL,
    load_completed_keys,
    run_single_arm,
)
from src.evaluation._eval_utils import install_isolated_pgvector_nullpool
from src.evaluation.ragas_eval import (
    DEFAULT_EVAL_CSV,
    DEFAULT_EVAL_JSONL,
    evaluate_ablation_jsonl,
)
import json
import time


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SINTA 1 Ablation Study (S0, S1, S2, S3) + Independent Judge.")
    parser.add_argument("--benchmark", default=DEFAULT_BENCHMARK_PATH)
    parser.add_argument("--runs-jsonl", default=DEFAULT_OUTPUT_JSONL)
    parser.add_argument("--eval-jsonl", default=DEFAULT_EVAL_JSONL)
    parser.add_argument("--eval-csv", default=DEFAULT_EVAL_CSV)
    parser.add_argument("--arms", nargs="+", default=["S0", "S1", "S2", "S3"], choices=["S0", "S1", "S2", "S3"])
    parser.add_argument("--writer-model", default="gemini/gemini-3.5-flash")
    parser.add_argument("--reviewer-model", default="groq/openai/gpt-oss-120b")
    parser.add_argument("--judge-model", default=os.getenv("MODEL_JUDGE", "openai/gpt-4o-mini"))
    parser.add_argument("--quick", action="store_true", help="Run 1 topic per genre (4 topics total) as a smoke/pilot run.")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--cooldown", type=float, default=2.0)
    parser.add_argument("--skip-eval", action="store_true", help="Only run generation, skip independent judge scoring.")
    args = parser.parse_args()

    install_isolated_pgvector_nullpool()
    os.makedirs(os.path.dirname(args.runs_jsonl), exist_ok=True)

    with open(args.benchmark, "r", encoding="utf-8") as f:
        topics = json.load(f)

    if args.quick:
        picked = []
        seen_genres = set()
        for t in topics:
            if t.get("split") == "in_domain" and t["genre"] not in seen_genres:
                picked.append(t)
                seen_genres.add(t["genre"])
        topics = picked
    elif args.limit > 0:
        topics = topics[: args.limit]

    completed = load_completed_keys(args.runs_jsonl)
    print(f"=== ABLATION STUDY ({len(topics)} topics x {len(args.arms)} arms) ===")

    for item in topics:
        for arm in args.arms:
            rev_id = args.writer_model if arm == "S2" else (args.reviewer_model if arm == "S3" else None)
            key = (str(item["id"]), arm, args.writer_model, str(rev_id))
            if key in completed:
                continue
            print(f"[Run] {item['id']} | {arm} | {item['topic']}")
            rec = run_single_arm(
                topic_item=item,
                arm=arm,
                writer_model_id=args.writer_model,
                reviewer_model_id=args.reviewer_model,
            )
            with open(args.runs_jsonl, "a", encoding="utf-8") as out_f:
                out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if args.cooldown > 0:
                time.sleep(args.cooldown)

    if not args.skip_eval:
        evaluate_ablation_jsonl(
            input_jsonl=args.runs_jsonl,
            output_jsonl=args.eval_jsonl,
            output_csv=args.eval_csv,
            judge_model_id=args.judge_model,
        )


if __name__ == "__main__":
    main()
