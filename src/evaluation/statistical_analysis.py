"""
Statistical Significance (Friedman, Wilcoxon + Holm-Bonferroni, Cliff's delta),
Inter-Rater Reliability (Cohen's Kappa), and Read-Only Production Longitudinal Analyzer.

Modes:
  --production     : Read-only export of Supabase `daily_auto_articles` longitudinal stats.
  --ablation       : Runs normality + Friedman + Holm-corrected Wilcoxon/t-test + Cliff's delta.
  --human-template : Builds blinded S3-Prose/B1 vs S3-Surgical CSV template for campus editors.
  --human-irr      : Computes Cohen's Kappa & Likert comparison on completed human eval CSV.
"""
import argparse
import json
import os
import random
import sys
from typing import Any, Dict, List

import pandas as pd
import psycopg2
from dotenv import load_dotenv
from scipy import stats
from sklearn.metrics import cohen_kappa_score

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

load_dotenv()

RESULTS_DIR = os.path.join("research", "results")


def cliffs_delta(x: List[float], y: List[float]) -> float:
    """Computes Cliff's delta non-parametric effect size (-1 to +1)."""
    if not x or not y:
        return 0.0
    more = sum(1 for xi in x for yj in y if xi > yj)
    less = sum(1 for xi in x for yj in y if xi < yj)
    return round((more - less) / (len(x) * len(y)), 4)


def holm_bonferroni(p_values: Dict[str, float]) -> Dict[str, float]:
    """Applies Holm-Bonferroni step-down correction to a dict of {comparison: p_val}."""
    m = len(p_values)
    if m == 0:
        return {}
    sorted_items = sorted(p_values.items(), key=lambda kv: kv[1])
    adjusted: Dict[str, float] = {}
    running_max = 0.0
    for rank, (name, p) in enumerate(sorted_items):
        adj = min(1.0, p * (m - rank))
        running_max = max(running_max, adj)
        adjusted[name] = round(running_max, 6)
    return adjusted


def analyze_production_supabase(out_dir: str = RESULTS_DIR) -> None:
    """Read-only export of longitudinal operational metrics from Supabase `daily_auto_articles`."""
    os.makedirs(out_dir, exist_ok=True)
    db_url = (os.getenv("DATABASE_URL") or "").replace("postgresql+psycopg2://", "postgresql://", 1)
    if not db_url:
        raise ValueError("DATABASE_URL tidak ditemukan di .env")

    conn = psycopg2.connect(db_url, connect_timeout=10)
    try:
        query = """
            SELECT
                id, created_at, run_date, genre, topic, final_title,
                writer_model, reviewer_model, fact_check_passed, fact_check_revisions,
                final_check_passed, final_check_score, writer_tokens, reviewer_tokens,
                grader_tokens, final_checker_tokens, total_latency, cms_payload_json
            FROM daily_auto_articles
            ORDER BY id ASC;
        """
        df = pd.read_sql_query(query, conn)
    finally:
        conn.close()

    if df.empty:
        print("Tabel daily_auto_articles kosong.")
        return

    seo_scores = []
    vision_scores = []
    for raw in df["cms_payload_json"]:
        try:
            c = json.loads(raw) if raw else {}
            seo_scores.append((c.get("seo_audit") or {}).get("seo_score"))
            v = (c.get("verification") or {}).get("stage3_vision_reviewer") or {}
            vision_scores.append(v.get("score"))
        except Exception:
            seo_scores.append(None)
            vision_scores.append(None)

    df["seo_score"] = seo_scores
    df["vision_score"] = vision_scores
    df["total_tokens"] = (
        df["writer_tokens"].fillna(0)
        + df["reviewer_tokens"].fillna(0)
        + df["grader_tokens"].fillna(0)
        + df["final_checker_tokens"].fillna(0)
    )

    export_cols = [
        "id", "run_date", "genre", "topic", "writer_model", "reviewer_model",
        "fact_check_passed", "fact_check_revisions", "final_check_passed",
        "final_check_score", "seo_score", "vision_score", "writer_tokens",
        "reviewer_tokens", "grader_tokens", "final_checker_tokens", "total_tokens", "total_latency",
    ]
    csv_path = os.path.join(out_dir, "production_longitudinal_articles.csv")
    df[export_cols].to_csv(csv_path, index=False)

    genre_tbl = df.groupby("genre").agg(
        articles=("id", "count"),
        checker1_pass_rate=("fact_check_passed", "mean"),
        checker2_pass_rate=("final_check_passed", "mean"),
        avg_revisions=("fact_check_revisions", "mean"),
        avg_checker2_score=("final_check_score", "mean"),
        avg_seo_score=("seo_score", "mean"),
        avg_total_tokens=("total_tokens", "mean"),
        avg_latency_s=("total_latency", "mean"),
    ).round(3)

    pair_tbl = df.groupby(["writer_model", "reviewer_model"]).agg(
        articles=("id", "count"),
        checker1_pass=("fact_check_passed", "sum"),
        checker1_pass_rate=("fact_check_passed", "mean"),
        avg_revisions=("fact_check_revisions", "mean"),
        avg_total_tokens=("total_tokens", "mean"),
        avg_latency_s=("total_latency", "mean"),
    ).round(3)

    md_path = os.path.join(out_dir, "production_longitudinal_summary.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Longitudinal Production Data Summary (`daily_auto_articles`)\n\n")
        f.write(f"- **Total Articles**: {len(df)}\n")
        f.write(f"- **Checker 1 Convergence Rate**: {df['fact_check_passed'].mean()*100:.2f}% ({int(df['fact_check_passed'].sum())}/{len(df)})\n")
        f.write(f"- **Checker 2 Pass Rate**: {df['final_check_passed'].mean()*100:.2f}% ({int(df['final_check_passed'].sum())}/{len(df)})\n")
        f.write(f"- **First-Pass Convergence (Iter=1)**: {(df['fact_check_revisions'] == 1).sum()}/{len(df)} ({(df['fact_check_revisions'] == 1).mean()*100:.2f}%)\n\n")
        f.write("## Breakdown by Genre\n\n")
        f.write(genre_tbl.to_markdown() + "\n\n")
        f.write("## Breakdown by Model Pair\n\n")
        f.write(pair_tbl.to_markdown() + "\n")

    print(f"Exported production longitudinal stats -> {csv_path} & {md_path}")


def analyze_ablation_statistics(
    eval_csv: str = os.path.join(RESULTS_DIR, "evaluated_metrics.csv"),
    out_json: str = os.path.join(RESULTS_DIR, "ablation_statistical_tests.json"),
) -> None:
    """Computes descriptive stats, Friedman test, Holm-corrected Wilcoxon/t-test, and Cliff's delta."""
    if not os.path.isfile(eval_csv):
        raise FileNotFoundError(f"Evaluated CSV tidak ditemukan: {eval_csv}")

    df = pd.read_csv(eval_csv)
    in_dom = df[df["split"] == "in_domain"].copy()
    arms = sorted(in_dom["system_arm"].unique())

    desc = (
        in_dom.groupby("system_arm")[
            ["faithfulness_v1", "faithfulness_final", "correction_efficacy_delta", "answer_relevance", "total_tokens", "total_latency_s"]
        ]
        .agg(["count", "mean", "std", "median"])
        .round(4)
    )
    print("\n=== DESCRIPTIVE STATISTICS (IN-DOMAIN) ===")
    print(desc)

    proposed_arm = "S3-Surgical" if "S3-Surgical" in arms else ("S3-Prose" if "S3-Prose" in arms else "S3")
    report: Dict[str, Any] = {
        "in_domain_rows": int(len(in_dom)),
        "arms_present": arms,
        "proposed_arm": proposed_arm,
        "pairwise_comparisons": {},
    }

    piv_faith = in_dom.pivot_table(index="topic_id", columns="system_arm", values="faithfulness_final", aggfunc="first").dropna()
    if len(piv_faith.columns) >= 3 and len(piv_faith) >= 3:
        stat_f, p_f = stats.friedmanchisquare(*[piv_faith[col].values for col in piv_faith.columns])
        report["friedman_faithfulness"] = {"statistic": round(float(stat_f), 4), "p_value": round(float(p_f), 6), "n_topics": int(len(piv_faith))}

    raw_pvals: Dict[str, float] = {}
    for baseline_arm in [a for a in arms if a != proposed_arm]:
        if proposed_arm in piv_faith.columns and baseline_arm in piv_faith.columns and len(piv_faith) >= 3:
            a = piv_faith[proposed_arm].values
            b = piv_faith[baseline_arm].values
            diff = a - b
            _, p_shapiro = stats.shapiro(diff) if len(diff) >= 3 else (0.0, 0.0)
            try:
                w_stat, p_wil = stats.wilcoxon(a, b, zero_method="wilcox")
            except ValueError:
                w_stat, p_wil = 0.0, 1.0
            t_stat, p_t = stats.ttest_rel(a, b)
            key_name = f"{proposed_arm}_vs_{baseline_arm}_faithfulness"
            raw_pvals[key_name] = float(p_wil)
            report["pairwise_comparisons"][key_name] = {
                "n": int(len(a)),
                f"mean_{proposed_arm}": round(float(a.mean()), 4),
                f"mean_{baseline_arm}": round(float(b.mean()), 4),
                "shapiro_p": round(float(p_shapiro), 6),
                "wilcoxon_stat": round(float(w_stat), 4),
                "wilcoxon_p_raw": round(float(p_wil), 6),
                "paired_t_p": round(float(p_t), 6) if not pd.isna(p_t) else None,
                "cliffs_delta": cliffs_delta(a.tolist(), b.tolist()),
            }

    holm_adj = holm_bonferroni(raw_pvals)
    for k, p_adj in holm_adj.items():
        report["pairwise_comparisons"][k]["wilcoxon_p_holm"] = p_adj

    # Correction Efficacy within proposed arm
    prop_sub = in_dom[in_dom["system_arm"] == proposed_arm]
    if not prop_sub.empty and len(prop_sub) >= 3:
        v1 = prop_sub["faithfulness_v1"].values
        vf = prop_sub["faithfulness_final"].values
        try:
            _, p_ce = stats.wilcoxon(vf, v1, zero_method="wilcox")
        except ValueError:
            p_ce = 1.0
        report[f"correction_efficacy_{proposed_arm}"] = {
            "n": int(len(prop_sub)),
            "mean_v1": round(float(v1.mean()), 4),
            "mean_final": round(float(vf.mean()), 4),
            "mean_delta": round(float((vf - v1).mean()), 4),
            "wilcoxon_p": round(float(p_ce), 6),
        }

    # Strata breakdown (Head vs Long-Tail)
    if "strata" in df.columns:
        strata_tbl = df.groupby(["strata", "system_arm"])["faithfulness_final"].mean().round(4).unstack()
        report["strata_mean_faithfulness"] = strata_tbl.to_dict()

    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"\nSaved statistical test report -> {out_json}")
    print(json.dumps(report, indent=2, ensure_ascii=False))


def generate_blind_human_eval_sheet(
    runs_jsonl: str = os.path.join(RESULTS_DIR, "ablation_runs.jsonl"),
    out_csv: str = os.path.join(RESULTS_DIR, "human_eval_blind_sheet.csv"),
    key_json: str = os.path.join(RESULTS_DIR, "human_eval_key.json"),
    arm_left: str = "S3-Prose",
    arm_right: str = "S3-Surgical",
    sample_n: int = 24,
    seed: int = 42,
) -> None:
    """Builds anonymized paired comparison CSV for blind evaluation by campus raters."""
    if not os.path.isfile(runs_jsonl):
        raise FileNotFoundError(f"Runs JSONL tidak ditemukan: {runs_jsonl}")

    by_topic: Dict[str, Dict[str, Any]] = {}
    with open(runs_jsonl, "r", encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line.strip())
            if rec.get("split") != "in_domain":
                continue
            by_topic.setdefault(rec["topic_id"], {})[rec["system_arm"]] = rec

    paired_ids = [tid for tid, arms in by_topic.items() if arm_left in arms and arm_right in arms]
    random.seed(seed)
    random.shuffle(paired_ids)
    selected_ids = paired_ids[:sample_n]

    sheet_rows = []
    answer_key = []
    for tid in selected_ids:
        r_l = by_topic[tid][arm_left]
        r_r = by_topic[tid][arm_right]
        swap = random.choice([True, False])
        art_a, arm_a = (r_r, arm_right) if swap else (r_l, arm_left)
        art_b, arm_b = (r_l, arm_left) if swap else (r_r, arm_right)

        sheet_rows.append({
            "topic_id": tid,
            "genre": r_r["genre"],
            "topic": r_r["topic"],
            "ground_truth_context": r_r["retrieved_context"],
            "article_A": art_a["draft_final"],
            "article_B": art_b["draft_final"],
            "rater1_A_factual_1to5": "",
            "rater1_A_fluency_1to5": "",
            "rater1_A_citation_1to5": "",
            "rater1_A_decision": "",
            "rater1_B_factual_1to5": "",
            "rater1_B_fluency_1to5": "",
            "rater1_B_citation_1to5": "",
            "rater1_B_decision": "",
            "rater2_A_factual_1to5": "",
            "rater2_A_fluency_1to5": "",
            "rater2_A_citation_1to5": "",
            "rater2_A_decision": "",
            "rater2_B_factual_1to5": "",
            "rater2_B_fluency_1to5": "",
            "rater2_B_citation_1to5": "",
            "rater2_B_decision": "",
        })
        answer_key.append({"topic_id": tid, "article_A_arm": arm_a, "article_B_arm": arm_b})

    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    pd.DataFrame(sheet_rows).to_csv(out_csv, index=False)
    with open(key_json, "w", encoding="utf-8") as kf:
        json.dump(answer_key, kf, indent=2)
    print(f"Generated blind human eval sheet ({len(sheet_rows)} pairs: {arm_left} vs {arm_right}) -> {out_csv}")


def compute_human_irr(
    sheet_csv: str = os.path.join(RESULTS_DIR, "human_eval_blind_sheet.csv"),
    key_json: str = os.path.join(RESULTS_DIR, "human_eval_key.json"),
) -> None:
    """Computes Cohen's Kappa and unblinded arm scores from completed blind eval sheet."""
    df = pd.read_csv(sheet_csv)
    with open(key_json, "r", encoding="utf-8") as kf:
        key_map = {x["topic_id"]: x for x in json.load(kf)}

    r1_dec = df["rater1_A_decision"].tolist() + df["rater1_B_decision"].tolist()
    r2_dec = df["rater2_A_decision"].tolist() + df["rater2_B_decision"].tolist()
    valid_pairs = [(a, b) for a, b in zip(r1_dec, r2_dec) if pd.notna(a) and pd.notna(b) and str(a).strip() and str(b).strip()]
    if not valid_pairs:
        raise ValueError("Kolom keputusan penilai pada human_eval_blind_sheet.csv belum diisi.")

    k_decision = cohen_kappa_score([a for a, _ in valid_pairs], [b for _, b in valid_pairs])

    r1_fac = df["rater1_A_factual_1to5"].tolist() + df["rater1_B_factual_1to5"].tolist()
    r2_fac = df["rater2_A_factual_1to5"].tolist() + df["rater2_B_factual_1to5"].tolist()
    fac_pairs = [(int(a), int(b)) for a, b in zip(r1_fac, r2_fac) if pd.notna(a) and pd.notna(b)]
    k_factual = cohen_kappa_score([a for a, _ in fac_pairs], [b for _, b in fac_pairs], weights="quadratic") if fac_pairs else 0.0

    arm_scores: Dict[str, List[float]] = {}
    for _, row in df.iterrows():
        km = key_map.get(row["topic_id"], {})
        for slot in ("A", "B"):
            arm = km.get(f"article_{slot}_arm")
            if arm:
                vals = [row[f"rater1_{slot}_factual_1to5"], row[f"rater2_{slot}_factual_1to5"]]
                vals = [float(v) for v in vals if pd.notna(v)]
                if vals:
                    arm_scores.setdefault(arm, []).append(sum(vals) / len(vals))

    print(f"Cohen's Kappa (Editorial Decision): {k_decision:.4f}")
    print(f"Weighted Cohen's Kappa (Factual 1-5): {k_factual:.4f}")
    for arm, sc in arm_scores.items():
        print(f"{arm} Mean Factual Score: {sum(sc)/len(sc):.4f} (n={len(sc)})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Paper 1 Statistical & Longitudinal Data Analyzer.")
    parser.add_argument("--production", action="store_true")
    parser.add_argument("--ablation", action="store_true")
    parser.add_argument("--human-template", action="store_true")
    parser.add_argument("--human-irr", action="store_true")
    parser.add_argument("--arm-left", default="S3-Prose")
    parser.add_argument("--arm-right", default="S3-Surgical")
    args = parser.parse_args()

    if not any([args.production, args.ablation, args.human_template, args.human_irr]):
        parser.print_help()
        return

    if args.production:
        analyze_production_supabase()
    if args.ablation:
        analyze_ablation_statistics()
    if args.human_template:
        generate_blind_human_eval_sheet(arm_left=args.arm_left, arm_right=args.arm_right)
    if args.human_irr:
        compute_human_irr()


if __name__ == "__main__":
    main()
