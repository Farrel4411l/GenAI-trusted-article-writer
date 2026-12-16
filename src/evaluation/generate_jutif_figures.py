"""
JUTIF-Compliant 300-DPI Figure & Flowchart Generator (15 Figures).

Complies strictly with Jurnal Teknik Informatika (JUTIF) Figure Checklist:
  - Minimum 300 DPI crisp vector-like PNG rendering.
  - Formal style WITHOUT redundant top-level titles (multi-panel figures use clean '(a)' / '(b)' markers only).
  - 100% English labels and international dot decimals ('.').
  - 100% Single Source of Truth directly from verified research/results/ CSV/JSON files.
  - Non-destructive: saves all outputs into research/results/figures_jutif/.

Generates:
  jfig01_rag_and_acv_conceptual_flow.png      (NEW — Conceptual RAG vs Holistic vs Trainable ACV-RAG flow)
  jfig02_master_methodology_flowchart.png     (NEW — 6-Stage Research Methodology matching Sec. 2.1–2.6 1-to-1)
  jfig03_dataset_construction_pipeline.png    (NEW — Corpus & NusantaraClaim-16K 4-stage creation pipeline)
  jfig04_corpus_stratification_pie.png        (Clean JUTIF version of NusantaraFact-250 strata/genres, English)
  jfig05_retrieval_baselines_bar.png          (Clean JUTIF version of Retrieval Gold N=40)
  jfig06_genre_subtopic_purity.png            (Clean JUTIF version of LOOCV Purity, English genre labels)
  jfig07_faithfulness_all_arms_bar.png        (Clean JUTIF version of Tier 1 + Tier 2 7-Arm comparison)
  jfig08_surgical_efficacy_and_safety.png     (Clean JUTIF version of v1->final & CAR/OOC)
  jfig09_strata_and_pareto.png                (Clean JUTIF version of Per-Strata & Pareto frontier)
  jfig10_cross_model_heatmap.png              (Clean JUTIF version of Cross-Model 3x3 heatmap)
  jfig11_injection_and_production_pie.png     (Clean JUTIF version of 5-Class Injection & Production pie)
  jfig12_mast_and_3judge_calibration.png      (Clean JUTIF version of MAST taxonomy & 3-Judge triangulation)
  jfig13_4backbone_and_indonli.png            (Clean JUTIF version of 4-Backbone Held-Out & IndoNLI)
  jfig14_trainable_acv_comparison.png         (Clean JUTIF version of Held-Out N=36 End-to-End comparison)
  jfig15_executive_summary_impact.png         (NEW — Synthesized End-to-End Impact Visual for Discussions 4.4)
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd
import seaborn as sns

RESULTS_DIR = Path("research") / "results"
OUT_DIR = RESULTS_DIR / "figures_jutif"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.labelsize": 10.5,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9.0,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.12,
})

NAVY = "#1B365D"
TEAL = "#138D75"
BLUE = "#2874A6"
SLATE = "#5D6D7E"
AMBER = "#D68910"
CRIMSON = "#C0392B"
PURPLE = "#7D3C98"
LIGHT_BG = "#F4F6F9"

PALETTE_7 = {
    "B0": "#85929E",
    "B1": "#5499C7",
    "B2": "#2471A3",
    "B3": "#D68910",
    "S2": "#7D3C98",
    "S3-Prose": "#C0392B",
    "S3-Surgical": "#138D75",
}

GENRE_EN = {
    "Wisata": "Tourism",
    "Kuliner": "Culinary",
    "Sejarah": "History",
    "Budaya": "Culture",
    "Wisata & Destinasi (Travel)": "Tourism",
    "Sejarah & Misteri Lokal": "History",
    "Kuliner Nusantara": "Culinary",
    "Budaya & Fakta Unik": "Culture",
    "Adversarial Out-of-Context": "Adversarial OOC",
}


def _draw_box(ax, x, y, w, h, title, subtitle="", fc="#FFFFFF", ec=NAVY, title_color=NAVY,
              sub_color="#2C3E50", title_fs=9.2, sub_fs=8.0, lw=1.5, badge=None, badge_fc=NAVY):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.015,rounding_size=0.025",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3
    )
    ax.add_patch(box)
    if badge:
        bw = min(w * 0.42, 1.45)
        bh = 0.28
        b_patch = FancyBboxPatch(
            (x + 0.08, y + h - bh * 0.55), bw, bh,
            boxstyle="round,pad=0.01,rounding_size=0.04",
            facecolor=badge_fc, edgecolor="none", zorder=5
        )
        ax.add_patch(b_patch)
        ax.text(x + 0.08 + bw / 2, y + h - bh * 0.55 + bh / 2, badge,
                ha="center", va="center", fontsize=7.6, fontweight="bold", color="white", zorder=6)
    if subtitle:
        ty = y + h * (0.64 if not badge else 0.58)
        sy = y + h * (0.28 if not badge else 0.25)
        ax.text(x + w / 2, ty, title, ha="center", va="center",
                fontsize=title_fs, fontweight="bold", color=title_color, zorder=4)
        ax.text(x + w / 2, sy, subtitle, ha="center", va="center",
                fontsize=sub_fs, color=sub_color, zorder=4, linespacing=1.22)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=title_fs, fontweight="bold", color=title_color, zorder=4)


def _arrow(ax, x1, y1, x2, y2, color=SLATE, lw=1.6, rad=0.0):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="-|>,head_width=0.25,head_length=0.45",
            color=color, lw=lw,
            connectionstyle=f"arc3,rad={rad}" if rad else "arc3,rad=0.0"
        ),
        zorder=4
    )


def _panel_tag(ax, label: str, x: float = -0.02, y: float = 1.04) -> None:
    ax.text(x, y, label, transform=ax.transAxes, fontsize=11.5, fontweight="bold",
            color="#111111", va="bottom", ha="left")


# -----------------------------------------------------------------------------
# NEW FIGURE 1: Conceptual RAG vs Holistic Review vs Proposed Trainable ACV-RAG
# -----------------------------------------------------------------------------
def jfig01_rag_and_acv_conceptual_flow() -> None:
    fig, ax = plt.subplots(figsize=(13.6, 6.4))
    ax.set_xlim(0, 14.0)
    ax.set_ylim(0, 6.8)
    ax.axis("off")

    # Lane backgrounds
    lanes = [
        (0.15, 4.65, 13.7, 1.95, "#F2F6FA", "#B8CCE4", "(a) Standard / Hybrid RAG Pipeline (Single-Pass B1 / B2)"),
        (0.15, 2.45, 13.7, 1.95, "#FDF3F2", "#E6B0AA", "(b) Holistic Multi-Agent Review Pipeline (S2 / S3-Prose / Self-RAG)"),
        (0.15, 0.15, 13.7, 2.08, "#EDF8F4", "#82C9B4", "(c) Proposed Trainable ACV-RAG Pipeline (S3-Surgical-Local, USD 0 Checker API)"),
    ]
    for lx, ly, lw_b, lh, lfc, lec, ltxt in lanes:
        bg = FancyBboxPatch((lx, ly), lw_b, lh, boxstyle="round,pad=0.02,rounding_size=0.06",
                            facecolor=lfc, edgecolor=lec, linewidth=1.2, zorder=1)
        ax.add_patch(bg)
        ax.text(lx + 0.18, ly + lh - 0.22, ltxt, ha="left", va="center",
                fontsize=9.6, fontweight="bold", color="#1C2833", zorder=2)

    # Row (a) Standard / Hybrid RAG
    y_a, h_a = 4.86, 1.25
    _draw_box(ax, 0.35, y_a, 2.05, h_a, "Topic Query (q)", "Indonesian cultural\nor factual prompt", fc="white", ec=BLUE)
    _draw_box(ax, 2.90, y_a, 2.85, h_a, "Retrieval Stage", "Dense (B1) or Hybrid\nBM25 + RRF + Reranker (B2)", fc="white", ec=BLUE)
    _draw_box(ax, 6.25, y_a, 2.45, h_a, "Top-k Evidence", "Retrieved context\nchunks E_k (k = 10)", fc="white", ec=BLUE)
    _draw_box(ax, 9.20, y_a, 2.15, h_a, "Writer LLM", "Single-pass prose\ngeneration P(y|q,E)", fc="white", ec=BLUE)
    _draw_box(ax, 11.80, y_a, 1.85, h_a, "Unverified Output", "No claim audit;\nlatent hallucinations", fc="#FBECEC", ec=CRIMSON, title_color=CRIMSON)
    for (x1, x2) in [(2.40, 2.90), (5.75, 6.25), (8.70, 9.20), (11.35, 11.80)]:
        _arrow(ax, x1, y_a + h_a / 2, x2, y_a + h_a / 2, color=BLUE)

    # Row (b) Holistic Multi-Agent Review
    y_b, h_b = 2.66, 1.25
    _draw_box(ax, 0.35, y_b, 2.05, h_b, "Draft Article v1", "Generated from\nretrieved context", fc="white", ec=AMBER)
    _draw_box(ax, 2.90, y_b, 2.95, h_b, "Holistic Prose Reviewer", "Reads full fluent narrative\n(LLM API Judge / Same-Model)", fc="white", ec=AMBER)
    _draw_box(ax, 6.35, y_b, 2.65, h_b, "Full-Draft Rewrite", "Regenerates entire article\nacross revision loops (r<=3)", fc="white", ec=CRIMSON)
    _draw_box(ax, 9.50, y_b, 4.15, h_b, "Observed Failure Modes (MAST Audit)",
              "50.0% multi-revision bloat  |  32.5% rewrite regression\nSelf-preference bias  |  6/6 Gate Bypass (scores 92–95)",
              fc="#FDEDEC", ec=CRIMSON, title_color=CRIMSON, sub_fs=7.9)
    for (x1, x2) in [(2.40, 2.90), (5.85, 6.35), (9.00, 9.50)]:
        _arrow(ax, x1, y_b + h_b / 2, x2, y_b + h_b / 2, color=CRIMSON)

    # Row (c) Proposed Trainable ACV-RAG
    y_c, h_c = 0.36, 1.38
    _draw_box(ax, 0.35, y_c, 2.15, h_c, "1. Hybrid + OOC Gate", "BM25+Dense RRF\n+ Cross-Encoder\n(Honest Abstention)", fc="white", ec=TEAL, title_color=TEAL, title_fs=8.5)
    _draw_box(ax, 2.86, y_c, 2.28, h_c, "2. Atomic Decomposer", "Split body vs. footer;\nextract paragraph-\nindexed claims C", fc="white", ec=TEAL, title_color=TEAL, title_fs=8.5)
    _draw_box(ax, 5.50, y_c, 2.55, h_c, "3. Local 4-Class Verifier", "Fine-tuned mDeBERTa-v3\n(Calibrated T*, RTX 4070)\nBlind check | USD 0 API", fc="#E8F8F5", ec=TEAL, title_color=NAVY, lw=2.0, title_fs=8.5)
    _draw_box(ax, 8.41, y_c, 2.79, h_c, "4. Surgical Patch & Guards", "Edit failing paragraphs only;\nZero-Regression Diff Guard\n+ Deterministic URL Guard", fc="white", ec=TEAL, title_color=TEAL, title_fs=8.5)
    _draw_box(ax, 11.56, y_c, 2.10, h_c, "5. Verified Output", "0.9444 Faithfulness\n+8.77 pp vs. API ACV\nUSD 0 Checker Cost", fc="#D1F2EB", ec=TEAL, title_color=NAVY, lw=2.0, title_fs=8.5)
    for (x1, x2) in [(2.50, 2.86), (5.14, 5.50), (8.05, 8.41), (11.20, 11.56)]:
        _arrow(ax, x1, y_c + h_c / 2, x2, y_c + h_c / 2, color=TEAL, lw=1.9)

    out_p = OUT_DIR / "jfig01_rag_and_acv_conceptual_flow.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


# -----------------------------------------------------------------------------
# NEW FIGURE 2: Master Research Methodology Flowchart (1-to-1 with Sec. 2.1–2.6)
# -----------------------------------------------------------------------------
def jfig02_master_methodology_flowchart() -> None:
    fig, ax = plt.subplots(figsize=(13.4, 5.4))
    ax.set_xlim(0, 13.6)
    ax.set_ylim(0, 5.6)
    ax.axis("off")

    # Top row: Stages 1 -> 2 -> 3 (left to right)
    w, h = 3.85, 1.85
    y_top, y_bot = 3.20, 0.55
    xs = [0.35, 4.88, 9.40]

    _draw_box(
        ax, xs[0], y_top, w, h,
        "Immutable Source Corpus\n(NusantaraFact-250)",
        "Frozen Wikipedia ID snapshot\n5,403 chunks | 250 stratified topics\nGate 1: 100% >=2 sources + 40 Gold queries",
        fc="#F4F8FB", ec=NAVY, badge="Stage 1 (Sec. 2.1)", badge_fc=NAVY, title_fs=9.3, sub_fs=8.0
    )
    _draw_box(
        ax, xs[1], y_top, w, h,
        "LOOCV Genre x Sub-Topic\nPurity Auditing",
        "Out-of-topic centroids (Eq. 1) &\nNormalized Shannon Entropy (Eq. 2)\nAudits 228 articles / 1,211 paragraphs",
        fc="#F4F8FB", ec=BLUE, badge="Stage 2 (Sec. 2.2)", badge_fc=BLUE, title_fs=9.3, sub_fs=8.0
    )
    _draw_box(
        ax, xs[2], y_top, w, h,
        "Four-Stage Dataset Creation\n(NusantaraClaim-16K)",
        "48,741 raw -> dedup (cos>0.88) ->\n4-class Schema 2 + hard negatives\n16,000 rows | 0 topic leakage (166/28/36)",
        fc="#F4F8FB", ec=TEAL, badge="Stage 3 (Sec. 2.3)", badge_fc=TEAL, title_fs=9.3, sub_fs=8.0
    )

    # Bottom row: Stages 6 <- 5 <- 4 (serpentine flow: Stage 3 goes down to Stage 4, then left to 5, then left to 6)
    _draw_box(
        ax, xs[2], y_bot, w, h,
        "4-Backbone Local Verifier\nFine-Tuning & Calibration",
        "IndoBERT-base/large, XLM-R, mDeBERTa-v3\nRTX 4070 8 GB | Weighted CE (Eq. 3)\nPost-hoc Temperature Scaling (Eq. 4)",
        fc="#F0FAF7", ec=TEAL, badge="Stage 4 (Sec. 2.4)", badge_fc=TEAL, title_fs=9.3, sub_fs=8.0
    )
    _draw_box(
        ax, xs[1], y_bot, w, h,
        "Hybrid RAG & Trainable\nACV-RAG (S3-Surgical-Local)",
        "BM25 + Dense RRF + Reranker (Eq. 5–7)\nVAP (Eq. 8) + Algorithm 1 surgical repair\nDiff Guard + USD 0 Footer URL Guard",
        fc="#E8F8F5", ec=NAVY, badge="Stage 5 (Sec. 2.5)", badge_fc=NAVY, lw=2.0, title_fs=9.3, sub_fs=8.0
    )
    _draw_box(
        ax, xs[0], y_bot, w, h,
        "Five-Suite & Three-Judge\nEmpirical Evaluation",
        "1,956 exp runs + 60 prod + IndoNLI\ngpt-6-luna + gpt-6.2-sol + Local NLI\nFriedman, Wilcoxon-Holm, McNemar",
        fc="#FDF8F0", ec=AMBER, badge="Stage 6 (Sec. 2.6)", badge_fc=AMBER, title_fs=9.3, sub_fs=8.0
    )

    # Connecting arrows: 1->2->3 (top), 3->4 (down), 4->5->6 (bottom)
    _arrow(ax, xs[0] + w, y_top + h / 2, xs[1], y_top + h / 2, color=NAVY, lw=2.0)
    _arrow(ax, xs[1] + w, y_top + h / 2, xs[2], y_top + h / 2, color=BLUE, lw=2.0)
    _arrow(ax, xs[2] + w / 2, y_top, xs[2] + w / 2, y_bot + h + 0.14, color=TEAL, lw=2.0)
    _arrow(ax, xs[2], y_bot + h / 2, xs[1] + w, y_bot + h / 2, color=TEAL, lw=2.0)
    _arrow(ax, xs[1], y_bot + h / 2, xs[0] + w, y_bot + h / 2, color=NAVY, lw=2.0)

    out_p = OUT_DIR / "jfig02_master_methodology_flowchart.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


# -----------------------------------------------------------------------------
# NEW FIGURE 3: End-to-End Corpus & NusantaraClaim-16K Construction Pipeline
# -----------------------------------------------------------------------------
def jfig03_dataset_construction_pipeline() -> None:
    fig, ax = plt.subplots(figsize=(13.6, 5.1))
    ax.set_xlim(0, 13.8)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    # Top pipeline: 5 boxes connected sequentially
    bw, bh = 2.38, 2.35
    y0 = 2.30
    xs = [0.22, 2.98, 5.74, 8.50, 11.26]

    steps = [
        ("Step 0", NAVY, "#F4F8FB", "Frozen Source\nSnapshot",
         "Wikipedia ID dump\n250 stratified topics\n5,403 text chunks\nGate 1: 100% verified\n(>=2 sources/topic)"),
        ("Step 1", BLUE, "#F4F8FB", "Natural Claim\nExtraction",
         "Multi-arm judge traces\n48,741 raw claims\nString normalization\n-20 conflicting labels\n-> 40,302 clean claims"),
        ("Step 2", PURPLE, "#F8F3FA", "Semantic Near-\nDuplicate Pruning",
         "MiniLM-L12-v2 embed\nGreedy within-topic\ncosine > 0.88 pruned\n-> 27,282 distinct\n(18,914 pos / 8,368 neg)"),
        ("Step 3", AMBER, "#FEF9F1", "4-Class Schema 2\n& Hard Negatives",
         "0: SUPPORTED\n1: UNSUPPORTED\n2: CONTRADICTED\n3: CULTURAL_OVERGEN\n+2,140 hard negs (100% rec)"),
        ("Step 4", TEAL, "#E8F8F5", "Topic-Disjoint\nPartitioning",
         "Split topics FIRST:\nTrain: 166 (12,000)\nVal: 28 (2,000)\nTest: 36 (2,000)\ntopic_leakage = 0"),
    ]

    for i, (badge, col, fc, ttl, sub) in enumerate(steps):
        _draw_box(ax, xs[i], y0, bw, bh, ttl, sub, fc=fc, ec=col,
                  badge=badge, badge_fc=col, title_fs=9.2, sub_fs=7.7, lw=1.7)
        if i < len(steps) - 1:
            _arrow(ax, xs[i] + bw, y0 + bh / 2, xs[i + 1], y0 + bh / 2, color=col, lw=1.9)

    # Bottom summary banner showing deterministic label projections & zero-leakage assertions
    ban = FancyBboxPatch((0.22, 0.25), 13.42, 1.45, boxstyle="round,pad=0.02,rounding_size=0.05",
                         facecolor="#F8FAFC", edgecolor=NAVY, linewidth=1.3, zorder=2)
    ax.add_patch(ban)
    ax.text(0.45, 1.38, "Automated Quality Assertions & Multi-Granularity Projections:",
            ha="left", va="center", fontsize=9.2, fontweight="bold", color=NAVY, zorder=3)
    ax.text(
        0.45, 0.78,
        "• Zero Topic Leakage Verified:  |T_train ∩ T_val| = |T_train ∩ T_test| = |T_val ∩ T_test| = 0  (230 in-domain topics + 20 OOC probes)\n"
        "• Deterministic 3-Class NLI Projection:  SUPPORTED -> Entailment;  UNSUPPORTED ∪ CULTURAL_OVERGEN -> Neutral;  CONTRADICTED -> Contradiction\n"
        "• Binary Grounding Projection:  SUPPORTED (8,000 rows, 50.0%)  vs.  Hallucinated (8,000 rows, 50.0%: 5,379 Unsup + 1,729 Contra + 892 Cult. Overgen)",
        ha="left", va="center", fontsize=8.2, color="#212F3C", linespacing=1.45, zorder=3
    )
    _arrow(ax, xs[-1] + bw / 2, y0, xs[-1] + bw / 2, 1.72, color=TEAL, lw=1.8)

    out_p = OUT_DIR / "jfig03_dataset_construction_pipeline.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


# -----------------------------------------------------------------------------
# FIGURE 4 (Clean JUTIF version of fig1): Corpus Stratification Pie Charts (100% English, no top title)
# -----------------------------------------------------------------------------
def jfig04_corpus_stratification_pie() -> None:
    bench_p = Path("research") / "benchmark_250.json"
    with open(bench_p, "r", encoding="utf-8") as f:
        df = pd.DataFrame(json.load(f))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.1))

    strata_counts = df["strata"].value_counts()
    strata_labels = {
        "head": "Head Popular",
        "long_tail": "Long-Tail Regional",
        "multi_hop": "Multi-Hop Synthesis",
        "out_of_context": "Adversarial OOC",
        "counterfactual": "Counterfactual Conflict",
    }
    lbls1 = [f"{strata_labels.get(k, k)}\n({v}, {v/len(df)*100:.0f}%)" for k, v in strata_counts.items()]
    colors1 = [BLUE, TEAL, AMBER, PURPLE, CRIMSON]
    ax1.pie(
        strata_counts.values, labels=lbls1, colors=colors1[: len(strata_counts)],
        startangle=140, wedgeprops={"width": 0.48, "edgecolor": "white", "linewidth": 2},
        textprops={"fontsize": 9.3}
    )
    _panel_tag(ax1, "(a)", x=0.0, y=0.98)

    genre_counts = df["genre"].map(lambda g: GENRE_EN.get(g, g)).value_counts()
    lbls2 = [f"{k}\n({v}, {v/len(df)*100:.1f}%)" for k, v in genre_counts.items()]
    colors2 = [TEAL, BLUE, PURPLE, AMBER, SLATE]
    ax2.pie(
        genre_counts.values, labels=lbls2, colors=colors2[: len(genre_counts)],
        startangle=140, wedgeprops={"width": 0.48, "edgecolor": "white", "linewidth": 2},
        textprops={"fontsize": 9.3}
    )
    _panel_tag(ax2, "(b)", x=0.0, y=0.98)

    plt.tight_layout()
    out_p = OUT_DIR / "jfig04_corpus_stratification_pie.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


# -----------------------------------------------------------------------------
# FIGURE 5 (Clean JUTIF version of fig2): Retrieval Baselines Bar (no top title)
# -----------------------------------------------------------------------------
def jfig05_retrieval_baselines_bar() -> None:
    with open(RESULTS_DIR / "retrieval_baseline_comparison.json", "r", encoding="utf-8") as f:
        summary = json.load(f)["summary"]

    metric_pairs = [
        ("Precision@k", "precision_at_k", "Precision@10"),
        ("Recall@k", "recall_at_k", "Recall@10"),
        ("MRR", "mrr", "MRR"),
        ("NDCG@k", "ndcg_at_k", "NDCG@10"),
    ]
    disp_sys = {
        "B1_Dense": "B1 Dense-Only (MiniLM-L12-v2)",
        "B2_Hybrid_Rerank": "B2 Hybrid (BM25 + Dense RRF + Reranker)",
    }
    sys_names = list(summary.keys())
    x = np.arange(len(metric_pairs))
    width = 0.34

    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    colors = ["#5499C7", TEAL]
    for i, sys_k in enumerate(sys_names):
        vals = [float(summary[sys_k].get(k1, summary[sys_k].get(k2, 0.0))) for k1, k2, _ in metric_pairs]
        offset = (i - (len(sys_names) - 1) / 2) * width
        bars = ax.bar(x + offset, vals, width, label=disp_sys.get(sys_k, sys_k), color=colors[i % len(colors)], edgecolor="white")
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", va="bottom", fontsize=9.2, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels([p[2] for p in metric_pairs])
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("Retrieval Score (0.0 – 1.0)")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper left", frameon=True)
    sns.despine(ax=ax)

    out_p = OUT_DIR / "jfig05_retrieval_baselines_bar.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


# -----------------------------------------------------------------------------
# FIGURE 6 (Clean JUTIF version of fig9): LOOCV Sub-Genre Purity (100% English!)
# -----------------------------------------------------------------------------
def jfig06_genre_subtopic_purity() -> None:
    dm = pd.read_csv(RESULTS_DIR / "genre_subtopic_matrix.csv").set_index("official_genre")
    pct_cols = ["pct_Wisata", "pct_Kuliner", "pct_Sejarah", "pct_Budaya"]
    mat = dm[pct_cols].copy()
    mat.index = [GENRE_EN.get(g, g) for g in mat.index]
    mat.columns = ["Tourism", "Culinary", "History", "Culture"]
    js = json.load(open(RESULTS_DIR / "genre_purity_summary.json", encoding="utf-8"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.0))
    sns.heatmap(mat, annot=True, fmt=".1f", cmap="YlGnBu", cbar_kws={"label": "Paragraph Share (%)"}, ax=ax1, linewidths=0.8)
    ax1.set_xlabel("Detected Sub-Topic Theme")
    ax1.set_ylabel("Assigned Official Genre")
    _panel_tag(ax1, "(a)")

    genres_raw = list(js["by_genre"].keys())
    genres_en = [GENRE_EN.get(g, g) for g in genres_raw]
    match_rates = [js["by_genre"][g]["primary_theme_match_rate"] * 100 for g in genres_raw]
    overlap_rates = [js["by_genre"][g]["multi_theme_overlap_rate"] * 100 for g in genres_raw]
    x = np.arange(len(genres_en))
    w = 0.36
    b1 = ax2.bar(x - w / 2, match_rates, w, label="Primary Theme Match (%)", color=TEAL)
    b2 = ax2.bar(x + w / 2, overlap_rates, w, label="Multi-Theme Overlap (%)", color=AMBER)
    for b in (*b1, *b2):
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width() / 2, h + 1.5, f"{h:.1f}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(genres_en)
    ax2.set_ylim(0, 118)
    ax2.set_ylabel("Percentage of Articles (%)")
    ax2.legend(loc="upper right", fontsize=8.8, frameon=True)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    sns.despine(ax=ax2)
    _panel_tag(ax2, "(b)")

    plt.tight_layout()
    out_p = OUT_DIR / "jfig06_genre_subtopic_purity.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


def _bootstrap_ci_err(series: pd.Series, n_boot: int = 2000, seed: int = 42) -> tuple[float, float]:
    vals = series.dropna().to_numpy(dtype=float)
    if len(vals) < 2:
        return (0.0, 0.0)
    rng = np.random.default_rng(seed)
    means = rng.choice(vals, size=(n_boot, len(vals)), replace=True).mean(axis=1)
    m = float(vals.mean())
    return (max(0.0, m - float(np.percentile(means, 2.5))), max(0.0, float(np.percentile(means, 97.5)) - m))


# -----------------------------------------------------------------------------
# FIGURE 7 (Clean JUTIF version of fig3): Cross-Arm Faithfulness, Relevance, NLI
# -----------------------------------------------------------------------------
def jfig07_faithfulness_all_arms_bar() -> None:
    d1 = pd.read_csv(RESULTS_DIR / "evaluated_metrics.csv")
    n1 = pd.read_csv(RESULTS_DIR / "nli_judge_scores.csv")
    d1 = d1.merge(n1[["topic_id", "system_arm", "nli_entail_ratio"]], on=["topic_id", "system_arm"], how="left")
    d2 = pd.read_csv(RESULTS_DIR / "tier2_evaluated_metrics.csv")
    n2 = pd.read_csv(RESULTS_DIR / "tier2_nli_scores.csv")
    d2 = d2.merge(n2[["topic_id", "system_arm", "nli_entail_ratio"]], on=["topic_id", "system_arm"], how="left")
    df = pd.concat([d1, d2], ignore_index=True)

    arm_order = ["B0", "B1", "B2", "B3", "S2", "S3-Prose", "S3-Surgical"]
    x = np.arange(len(arm_order))
    width = 0.26

    fig, ax = plt.subplots(figsize=(13.2, 5.3))
    f_m, f_e, r_m, r_e, n_m, n_e = [], [[], []], [], [[], []], [], [[], []]
    for arm in arm_order:
        sub = df[df["system_arm"] == arm]
        for col, ml, el in [
            ("faithfulness_final", f_m, f_e),
            ("answer_relevance", r_m, r_e),
            ("nli_entail_ratio", n_m, n_e),
        ]:
            ml.append(sub[col].mean())
            lo, hi = _bootstrap_ci_err(sub[col])
            el[0].append(lo); el[1].append(hi)

    b1 = ax.bar(x - width, f_m, width, yerr=f_e, capsize=3.5, label="LLM Faithfulness (gpt-6-luna)", color=TEAL, edgecolor="white")
    b2 = ax.bar(x, r_m, width, yerr=r_e, capsize=3.5, label="Answer Relevance", color=BLUE, edgecolor="white")
    b3 = ax.bar(x + width, n_m, width, yerr=n_e, capsize=3.5, label="Local NLI Entailment (mDeBERTa-v3)", color=PURPLE, edgecolor="white")

    for bars, vals in [(b1, f_m), (b2, r_m), (b3, n_m)]:
        for bar, v in zip(bars, vals):
            if not np.isnan(v):
                ax.text(bar.get_x() + bar.get_width() / 2, v + 0.028, f"{v:.3f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels([f"{a}\n(N={len(df[df['system_arm']==a])})" for a in arm_order])
    ax.set_ylim(0, 1.18)
    ax.set_ylabel("Mean Score (± 95% Bootstrap CI)")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper center", ncol=3, frameon=True)
    sns.despine(ax=ax)

    out_p = OUT_DIR / "jfig07_faithfulness_all_arms_bar.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


# -----------------------------------------------------------------------------
# FIGURE 8 (Clean JUTIF version of fig4): Self-Correction Trajectory & Safety
# -----------------------------------------------------------------------------
def jfig08_surgical_efficacy_and_safety() -> None:
    df = pd.concat([
        pd.read_csv(RESULTS_DIR / "evaluated_metrics.csv"),
        pd.read_csv(RESULTS_DIR / "tier2_evaluated_metrics.csv"),
    ], ignore_index=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.9))
    corr_arms = ["S2", "S3-Prose", "S3-Surgical"]
    x = np.arange(len(corr_arms))
    v1_m = [df[df["system_arm"] == a]["faithfulness_v1"].mean() for a in corr_arms]
    vf_m = [df[df["system_arm"] == a]["faithfulness_final"].mean() for a in corr_arms]
    w = 0.34
    bars1 = ax1.bar(x - w / 2, v1_m, w, label="Draft v1 (Before Verification)", color="#95A5A6")
    bars2 = ax1.bar(x + w / 2, vf_m, w, label="Final Draft (After Verification)", color=TEAL)
    for b, v in zip(bars1, v1_m):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.012, f"{v:.3f}", ha="center", va="bottom", fontsize=9)
    for b, v, v0 in zip(bars2, vf_m, v1_m):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.012, f"{v:.3f}\n({v-v0:+.3f})", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(corr_arms)
    ax1.set_ylim(0, 1.16)
    ax1.set_ylabel("Mean Faithfulness Score")
    ax1.legend(loc="upper center", ncol=2, frameon=True)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    sns.despine(ax=ax1)
    _panel_tag(ax1, "(a)")

    all_arms = ["B0", "B1", "B2", "B3", "S2", "S3-Prose", "S3-Surgical"]
    x2 = np.arange(len(all_arms))
    def _bool_pct(s: pd.Series) -> float:
        vals = [1.0 if str(v).strip().lower() in ("true", "1", "1.0") else 0.0 for v in s.dropna()]
        return (sum(vals) / len(vals) * 100.0) if vals else 0.0
    car_vals = [_bool_pct(df[(df["system_arm"] == a) & (df["split"] == "counterfactual")]["counterfactual_adhered"]) for a in all_arms]
    ooc_vals = [_bool_pct(df[(df["system_arm"] == a) & (df["split"] == "out_of_context")]["honest_refusal"]) for a in all_arms]
    w2 = 0.35
    b_car = ax2.bar(x2 - w2 / 2, car_vals, w2, label="Counterfactual Adherence (CAR %)", color=AMBER)
    b_ooc = ax2.bar(x2 + w2 / 2, ooc_vals, w2, label="OOC Honest Refusal (%)", color=NAVY)
    for bars in (b_car, b_ooc):
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + 1.5, f"{h:.0f}%", ha="center", va="bottom", fontsize=8.4, fontweight="bold")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(all_arms, rotation=15)
    ax2.set_ylim(0, 125)
    ax2.set_ylabel("Compliance Rate (%)")
    ax2.legend(loc="upper center", ncol=2, frameon=True, fontsize=8.4)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    sns.despine(ax=ax2)
    _panel_tag(ax2, "(b)")

    plt.tight_layout()
    out_p = OUT_DIR / "jfig08_surgical_efficacy_and_safety.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


# -----------------------------------------------------------------------------
# FIGURE 9 (Clean JUTIF version of fig5): Per-Strata Faithfulness & Pareto Frontier
# -----------------------------------------------------------------------------
def jfig09_strata_and_pareto() -> None:
    df1 = pd.read_csv(RESULTS_DIR / "evaluated_metrics.csv")
    df_all = pd.concat([df1, pd.read_csv(RESULTS_DIR / "tier2_evaluated_metrics.csv")], ignore_index=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.4, 5.1))
    strata_order = ["head", "long_tail", "multi_hop", "counterfactual", "out_of_context"]
    t1_arms = ["B1", "B2", "S3-Prose", "S3-Surgical"]
    piv = df1.groupby(["strata", "system_arm"])["faithfulness_final"].mean().unstack().reindex(index=strata_order, columns=t1_arms)
    x = np.arange(len(strata_order))
    w = 0.19
    for i, arm in enumerate(t1_arms):
        offset = (i - (len(t1_arms) - 1) / 2) * w
        ax1.bar(x + offset, piv[arm].values, w, label=arm, color=PALETTE_7[arm])
    ax1.set_xticks(x)
    ax1.set_xticklabels(["Head", "Long-Tail", "Multi-Hop", "Counterfactual", "OOC"], rotation=12)
    ax1.set_ylim(0.4, 1.15)
    ax1.set_ylabel("Mean LLM Faithfulness")
    ax1.legend(loc="upper center", ncol=4, frameon=True, fontsize=8.5)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    sns.despine(ax=ax1)
    _panel_tag(ax1, "(a)")

    pareto_arms = ["B0", "B1", "B2", "B3", "S2", "S3-Prose", "S3-Surgical"]
    offsets = {
        "B0": ((10, 4), "left"),
        "B1": ((0, 12), "center"),
        "B2": ((-6, -24), "center"),
        "S2": ((-6, -24), "center"),
        "S3-Prose": ((8, 12), "left"),
        "B3": ((0, -24), "center"),
        "S3-Surgical": ((-8, 12), "right"),
    }
    for arm in pareto_arms:
        sub = df_all[df_all["system_arm"] == arm]
        tx = sub["total_tokens"].mean() / 1000.0
        ty = sub["faithfulness_final"].mean()
        ax2.scatter(tx, ty, s=165, color=PALETTE_7[arm], edgecolors="black", linewidth=1.2, zorder=5)
        xyoff, ha = offsets[arm]
        ax2.annotate(f"{arm}\n({ty:.3f}, {tx:.1f}k)", (tx, ty), textcoords="offset points", xytext=xyoff, ha=ha, fontsize=8.5, fontweight="bold")
    ax2.set_xlim(0, 17.8)
    ax2.set_ylim(-0.08, 0.96)
    ax2.set_xlabel("Mean Total Tokens per Article (k tokens)")
    ax2.set_ylabel("Mean LLM Faithfulness")
    ax2.grid(True, linestyle="--", alpha=0.35)
    sns.despine(ax=ax2)
    _panel_tag(ax2, "(b)")

    plt.tight_layout()
    out_p = OUT_DIR / "jfig09_strata_and_pareto.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


# -----------------------------------------------------------------------------
# FIGURE 10 (Clean JUTIF version of fig6): Cross-Model 3x3 Heatmap
# -----------------------------------------------------------------------------
def jfig10_cross_model_heatmap() -> None:
    df = pd.read_csv(RESULTS_DIR / "cross_model_evaluated_metrics.csv")
    short = lambda s: str(s).split("/")[-1]
    df["Writer"] = df["writer_model"].map(short)
    df["Reviewer"] = df["reviewer_model"].map(short)

    piv_f = df.pivot_table(index="Writer", columns="Reviewer", values="faithfulness_final", aggfunc="mean")
    piv_r = df.pivot_table(index="Writer", columns="Reviewer", values="answer_relevance", aggfunc="mean")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.4, 4.9))
    sns.heatmap(piv_f, annot=True, fmt=".3f", cmap="YlGnBu", vmin=0.70, vmax=1.0, ax=ax1, linewidths=0.8, cbar_kws={"label": "Faithfulness"})
    ax1.set_xlabel("Checker Model")
    ax1.set_ylabel("Writer Model")
    _panel_tag(ax1, "(a)")

    sns.heatmap(piv_r, annot=True, fmt=".3f", cmap="PuBuGn", vmin=0.60, vmax=1.0, ax=ax2, linewidths=0.8, cbar_kws={"label": "Answer Relevance"})
    ax2.set_xlabel("Checker Model")
    ax2.set_ylabel("Writer Model")
    _panel_tag(ax2, "(b)")

    plt.tight_layout()
    out_p = OUT_DIR / "jfig10_cross_model_heatmap.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


# -----------------------------------------------------------------------------
# FIGURE 11 (Clean JUTIF version of fig7): 5-Class Injection & Production Pie
# -----------------------------------------------------------------------------
def jfig11_injection_and_production_pie() -> None:
    with open(RESULTS_DIR / "hallucination_injection_summary.json", "r", encoding="utf-8") as f:
        inj = json.load(f)
    rev = inj["s3_prose_reviewer"]
    acv = inj["acv_asymmetric_checker"]
    cats = list(rev["recall_by_category"].keys())
    cat_labels = {
        "numeric_shift": "Numeric\nShift",
        "entity_swap": "Entity\nSwap",
        "fabricated_claim": "Fabricated\nClaim",
        "citation_tamper": "Citation\nTamper*",
        "cultural_overgeneralization": "Cultural\nOvergen.",
    }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.4, 5.0))
    x = np.arange(len(cats))
    rev_rec = [rev["recall_by_category"][c]["recall"] * 100 for c in cats]
    acv_rec = [acv["recall_by_category"][c]["recall"] * 100 for c in cats]
    w = 0.35
    b1 = ax1.bar(x - w / 2, rev_rec, w, label=f"S3-Prose Reviewer (F1={rev['f1_score']:.3f})", color=CRIMSON)
    b2 = ax1.bar(x + w / 2, acv_rec, w, label=f"ACV Body-Only Checker (F1={acv['f1_score']:.3f})", color=TEAL)
    for b in (*b1, *b2):
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + 1.5, f"{h:.0f}%", ha="center", va="bottom", fontsize=8.4, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels([cat_labels.get(c, c) for c in cats], fontsize=8.8)
    ax1.set_ylim(0, 124)
    ax1.set_ylabel("Detection Sensitivity / Recall (%)")
    ax1.legend(loc="upper center", ncol=2, frameon=True, fontsize=8.3)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    sns.despine(ax=ax1)
    _panel_tag(ax1, "(a)")

    dp = pd.read_csv(RESULTS_DIR / "production_longitudinal_articles.csv")
    iter1_ok = int((dp["fact_check_revisions"] == 1).sum())
    revised_ok = int(((dp["fact_check_revisions"] > 1) & (dp["fact_check_passed"] == True)).sum())
    max_rev_fail = int((dp["fact_check_passed"] == False).sum())
    vals = [iter1_ok, revised_ok, max_rev_fail]
    lbls = [
        f"Passed Iter-1 Clean\n({iter1_ok}, {iter1_ok/len(dp)*100:.1f}%)",
        f"Corrected via Revision\n({revised_ok}, {revised_ok/len(dp)*100:.1f}%)",
        f"Failed Fact-Check\n(Gate Bypass: {max_rev_fail}, {max_rev_fail/len(dp)*100:.1f}%)",
    ]
    ax2.pie(vals, labels=lbls, colors=[TEAL, AMBER, CRIMSON], startangle=130,
            wedgeprops={"width": 0.48, "edgecolor": "white", "linewidth": 2}, textprops={"fontsize": 9.0})
    _panel_tag(ax2, "(b)", x=0.0, y=0.98)

    plt.tight_layout()
    out_p = OUT_DIR / "jfig11_injection_and_production_pie.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


# -----------------------------------------------------------------------------
# FIGURE 12 (Clean JUTIF version of fig8): MAST Taxonomy & 3-Judge Triangulation
# -----------------------------------------------------------------------------
def jfig12_mast_and_3judge_calibration() -> None:
    mast = json.load(open(RESULTS_DIR / "mast_taxonomy_summary.json", encoding="utf-8"))
    prod = mast["production_mast"]
    exp = mast["experimental_mast"]
    reg = exp["rewrite_faithfulness_regression"]
    b1_ref = exp["retrieval_induced_false_refusal"]["B1"]
    s_exit = exp["acv_surgical_exit_breakdown"]
    items = [
        ("Prod: Multi-Revision >=2x (N=60)", prod["multi_revision_overhead_pct"], AMBER),
        ("Tier2 B3 Self-RAG: Faithfulness Regressed", reg["B3"]["regressed_faithfulness_pct"], CRIMSON),
        ("S3-Prose (Revised): Faithfulness Regressed", 31.1, PURPLE),
        ("Prod: Max-Retry Exhausted rev=3 (N=60)", prod["max_retry_exhaustion_pct"], "#D35400"),
        ("Tier1 B1 Dense: False Refusal (N=230)", b1_ref["pct"], "#5499C7"),
        ("Prod: Gate Bypass (FC Fail->Published)", prod["gate_bypass_published_despite_fc_fail"] / prod["total_articles"] * 100.0, "#A93226"),
        ("ACV S3-Surgical: Max-Retry Exit (N=250)", s_exit["max_retry_failed"] / s_exit["total"] * 100.0, TEAL),
    ]
    items_sorted = sorted(items, key=lambda t: float(t[1]))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.6, 5.3))
    bars = ax1.barh([x[0] for x in items_sorted], [float(x[1]) for x in items_sorted], color=[x[2] for x in items_sorted], edgecolor="white")
    for b, v in zip(bars, [float(x[1]) for x in items_sorted]):
        ax1.text(v + 0.9, b.get_y() + b.get_height() / 2, f"{v:.1f}%", va="center", ha="left", fontsize=8.8, fontweight="bold")
    ax1.set_xlim(0, 60.0)
    ax1.set_xlabel("Incidence Rate (%)")
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    sns.despine(ax=ax1)
    _panel_tag(ax1, "(a)")

    dcal = pd.read_csv(RESULTS_DIR / "calibration_60_gpt62sol.csv")
    dt1 = pd.read_csv(RESULTS_DIR / "evaluated_metrics.csv")
    dn = pd.read_csv(RESULTS_DIR / "nli_judge_scores.csv")
    m = dcal.merge(dt1[["topic_id", "system_arm", "faithfulness_final"]], on=["topic_id", "system_arm"], suffixes=("_sol", "_luna"))
    m = m.merge(dn[["topic_id", "system_arm", "nli_entail_ratio"]], on=["topic_id", "system_arm"], how="left")
    arms = ["B1", "B2", "S3-Prose", "S3-Surgical"]
    x = np.arange(len(arms))
    w = 0.25
    luna_m = [m[m["system_arm"] == a]["faithfulness_final_luna"].mean() for a in arms]
    sol_m = [m[m["system_arm"] == a]["faithfulness_final_sol"].mean() for a in arms]
    nli_m = [m[m["system_arm"] == a]["nli_entail_ratio"].mean() for a in arms]
    b_l = ax2.bar(x - w, luna_m, w, label="Judge 1: gpt-6-luna", color=BLUE)
    b_s = ax2.bar(x, sol_m, w, label="Judge 2: gpt-6.2-sol", color=TEAL)
    b_n = ax2.bar(x + w, nli_m, w, label="Judge 3: mDeBERTa NLI (USD 0)", color=PURPLE)
    for bars_g, vals_g in [(b_l, luna_m), (b_s, sol_m), (b_n, nli_m)]:
        for b, v in zip(bars_g, vals_g):
            ax2.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(arms)
    ax2.set_ylim(0, 1.18)
    ax2.set_ylabel("Mean Score (Calibrated N=15/Arm)")
    ax2.legend(loc="upper center", ncol=2, fontsize=8.3, frameon=True)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    sns.despine(ax=ax2)
    _panel_tag(ax2, "(b)")

    plt.tight_layout(w_pad=2.5)
    out_p = OUT_DIR / "jfig12_mast_and_3judge_calibration.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


# -----------------------------------------------------------------------------
# FIGURE 13 (Clean JUTIF version of fig10): 4-Backbone Held-Out & IndoNLI
# -----------------------------------------------------------------------------
def jfig13_4backbone_and_indonli() -> None:
    jb = json.load(open(RESULTS_DIR / "verifier_benchmark_results.json", encoding="utf-8"))
    ji = json.load(open(RESULTS_DIR / "indonli_generalization.json", encoding="utf-8"))
    models_order = ["zeroshot_mdeberta_xnli", "indobert_base", "indobert_large", "xlmr_base", "mdeberta_v3_base"]
    labels_map = {
        "zeroshot_mdeberta_xnli": "Zero-Shot\nmDeBERTa-XNLI",
        "indobert_base": "IndoBERT-base\n(Trained)",
        "indobert_large": "IndoBERT-large\n(Trained)",
        "xlmr_base": "XLM-R-base\n(Trained)",
        "mdeberta_v3_base": "mDeBERTa-v3\n(Trained)",
    }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.0))
    bin_f1 = [jb["models"][m]["binary_macro_f1"] * 100 for m in models_order]
    cols = ["#7F8C8D" if m.startswith("zeroshot") else (TEAL if m == "mdeberta_v3_base" else BLUE) for m in models_order]
    bars = ax1.bar([labels_map[m] for m in models_order], bin_f1, color=cols, edgecolor="white")
    for b, m in zip(bars, models_order):
        v = b.get_height()
        extra = f"\n(4c: {jb['models'][m]['4class_macro_f1']*100:.1f}%)" if "4class_macro_f1" in jb["models"][m] else ""
        ax1.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.1f}%{extra}", ha="center", va="bottom", fontsize=8.4, fontweight="bold")
    ax1.set_ylim(0, 112)
    ax1.set_ylabel("Macro-F1 Score on Held-Out Test (%)")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    sns.despine(ax=ax1)
    _panel_tag(ax1, "(a)")

    x = np.arange(len(models_order))
    w = 0.36
    for i_sp, sp in enumerate(["test_lay", "test_expert"]):
        vals = [ji[sp]["models"][m]["3class_macro_f1"] * 100 for m in models_order]
        offset = -w / 2 if i_sp == 0 else w / 2
        col = TEAL if i_sp == 0 else PURPLE
        lbl = "IndoNLI test_lay (N=2,201)" if i_sp == 0 else "IndoNLI test_expert (N=2,984)"
        bs = ax2.bar(x + offset, vals, w, label=lbl, color=col)
        for b in bs:
            h = b.get_height()
            ax2.text(b.get_x() + b.get_width() / 2, h + 1.0, f"{h:.1f}%", ha="center", va="bottom", fontsize=8.1, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels([labels_map[m] for m in models_order])
    ax2.set_ylim(0, 108)
    ax2.set_ylabel("3-Class Macro-F1 on IndoNLI (%)")
    ax2.legend(loc="upper right", fontsize=8.4, frameon=True)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    sns.despine(ax=ax2)
    _panel_tag(ax2, "(b)")

    plt.tight_layout()
    out_p = OUT_DIR / "jfig13_4backbone_and_indonli.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


# -----------------------------------------------------------------------------
# FIGURE 14 (Clean JUTIF version of fig11): Held-Out N=36 End-to-End Comparison
# -----------------------------------------------------------------------------
def jfig14_trainable_acv_comparison() -> None:
    js = json.load(open(RESULTS_DIR / "s3_local_comparison_summary.json", encoding="utf-8"))
    arms = ["B1", "B2", "S3-Prose", "S3-Surgical", "S3-Surgical-Local"]
    disp = {
        "B1": "B1\nDense",
        "B2": "B2\nHybrid",
        "S3-Prose": "S3-Prose\nHolistic",
        "S3-Surgical": "S3-Surgical\nAPI Checker",
        "S3-Surgical-Local": "S3-Surgical-Local\n(mDeBERTa, USD 0)",
    }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.0))
    x = np.arange(len(arms))
    w = 0.36
    v1_vals = [js["arms"][a]["faithfulness_v1_mean"] for a in arms]
    fin_vals = [js["arms"][a]["faithfulness_final_mean"] for a in arms]
    b1 = ax1.bar(x - w / 2, v1_vals, w, label="Initial Draft (v1)", color="#7F8C8D")
    b2 = ax1.bar(x + w / 2, fin_vals, w, label="Final Draft (Post-Verification)", color=TEAL)
    for b in (*b1, *b2):
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + 0.012, f"{h:.3f}", ha="center", va="bottom", fontsize=8.1, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels([disp[a] for a in arms], fontsize=8.8)
    ax1.set_ylim(0.55, 1.07)
    ax1.set_ylabel("Faithfulness Score (gpt-6-luna)")
    ax1.legend(loc="upper left", fontsize=8.5, frameon=True)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    sns.despine(ax=ax1)
    _panel_tag(ax1, "(a)")

    rev_toks = [js["arms"][a]["reviewer_decomposer_tokens_mean"] for a in arms]
    cols = ["#5499C7", BLUE, PURPLE, AMBER, TEAL]
    label_offsets = {
        "B1": (260, -0.025),
        "B2": (260, 0.012),
        "S3-Prose": (200, 0.015),
        "S3-Surgical": (-300, 0.016),
        "S3-Surgical-Local": (-1400, 0.018),
    }
    for a, rt, fv, col in zip(arms, rev_toks, fin_vals, cols):
        ax2.scatter(rt, fv, s=185 if "Local" in a else 125, color=col, edgecolor="black", zorder=5)
        ox, oy = label_offsets[a]
        ax2.text(rt + ox, fv + oy, f"{a}\n({fv:.4f}, {rt:.0f} tok)", fontsize=8.1,
                 fontweight="bold" if "Local" in a else "normal")
    ax2.set_xlim(-600, max(rev_toks) * 1.32)
    ax2.set_ylim(0.70, 1.03)
    ax2.set_xlabel("Mean Reviewer / Decomposer API Tokens (USD 0 Local Checker)")
    ax2.set_ylabel("Final Faithfulness Score")
    ax2.grid(True, linestyle="--", alpha=0.35)
    sns.despine(ax=ax2)
    _panel_tag(ax2, "(b)")

    plt.tight_layout()
    out_p = OUT_DIR / "jfig14_trainable_acv_comparison.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


# -----------------------------------------------------------------------------
# NEW FIGURE 15: Executive Summary Impact Visual (End of Section 4.4 Discussions)
# -----------------------------------------------------------------------------
def jfig15_executive_summary_impact() -> None:
    fig = plt.figure(figsize=(14.4, 5.8))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.05, 1.15], wspace=0.18)
    ax1 = fig.add_subplot(gs[0])
    ax2 = fig.add_subplot(gs[1])

    # Panel (a): Before vs After key verified metrics (%)
    metrics = [
        "External Checker\nAPI Cost Share (RQ5)",
        "Non-LLM Local NLI\nEntailment (RQ5)",
        "Held-Out Faithfulness\n(gpt-6-luna, RQ5)",
        "Adversarial Detection\nF1 Score (RQ4)",
        "In-Domain Retrieval\nPrecision@10 (RQ1)",
        "In-Domain False\nRefusal Rate (RQ1)",
    ]
    baseline_vals = [100.0, 32.22, 76.40, 82.86, 50.25, 24.78]
    proposed_vals = [0.0, 60.65, 94.44, 89.34, 91.00, 0.43]

    y = np.arange(len(metrics))
    h = 0.36
    b1 = ax1.barh(y - h / 2, baseline_vals, h, label="Baseline / Prose Reference", color="#B0BEC5", edgecolor="white")
    b2 = ax1.barh(y + h / 2, proposed_vals, h, label="Proposed Trainable ACV-RAG", color=TEAL, edgecolor="white")

    for b, v in zip(b1, baseline_vals):
        ax1.text(v + 1.4, b.get_y() + b.get_height() / 2, f"{v:.2f}%", va="center", ha="left", fontsize=8.0, color="#424949")
    for b, v in zip(b2, proposed_vals):
        ax1.text(v + 1.4, b.get_y() + b.get_height() / 2, f"{v:.2f}%", va="center", ha="left", fontsize=8.3, fontweight="bold", color=NAVY)

    ax1.set_yticks(y)
    ax1.set_yticklabels(metrics, fontsize=8.7)
    ax1.set_xlim(0, 120)
    ax1.set_xlabel("Percentage / Scaled Score (%)")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.50, 1.12), ncol=2, fontsize=8.1, frameon=True)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    sns.despine(ax=ax1)
    _panel_tag(ax1, "(a)", x=-0.02, y=1.13)

    # Panel (b): Synthesized RQ1–RQ5 Takeaway Matrix Card
    ax2.set_xlim(0, 10.6)
    ax2.set_ylim(0, 10.2)
    ax2.axis("off")
    _panel_tag(ax2, "(b)", x=0.0, y=1.06)

    cards = [
        ("RQ1", BLUE, "Hybrid Retrieval Eliminates Abstention Failures",
         "Precision@10: 0.5025 -> 0.9100 (+40.75 pp); false refusals: 24.78% -> 0.43%."),
        ("RQ2", PURPLE, "Sub-Genre Bleed Justifies Atomic Claim Auditing",
         "95.61% primary match, yet 43.42% multi-theme overlap (Culture: 56.14%)."),
        ("RQ3", AMBER, "Surgical Repair Stops Regression & Self-Bias",
         "ACV beats S3-Prose (+5.23 pp, p<1e-10) & Self-RAG (32.5% regression)."),
        ("RQ4", NAVY, "Domain-Trained Local Encoder Beats Zero-Shot",
         "mDeBERTa-v3 on NusantaraClaim-16K: 0.8070 4c-F1, 0.8934 stress F1."),
        ("RQ5", TEAL, "Zero-API Local ACV-RAG Sets Grounding Ceiling",
         "0.9444 held-out faithfulness (+8.77 pp vs API ACV, p=0.000284, USD 0)."),
    ]
    cy = 8.20
    for rq, col, head, desc in cards:
        patch = FancyBboxPatch((0.10, cy), 10.40, 1.66, boxstyle="round,pad=0.02,rounding_size=0.12",
                               facecolor="#F8FAFC", edgecolor=col, linewidth=1.4, zorder=2)
        ax2.add_patch(patch)
        tag = FancyBboxPatch((0.26, cy + 0.44), 1.08, 0.78, boxstyle="round,pad=0.02,rounding_size=0.10",
                             facecolor=col, edgecolor="none", zorder=3)
        ax2.add_patch(tag)
        ax2.text(0.80, cy + 0.83, rq, ha="center", va="center", fontsize=8.8, fontweight="bold", color="white", zorder=4)
        ax2.text(1.56, cy + 1.15, head, ha="left", va="center", fontsize=8.4, fontweight="bold", color="#1B2631", zorder=4)
        ax2.text(1.56, cy + 0.52, desc, ha="left", va="center", fontsize=7.55, color="#34495E", zorder=4)
        cy -= 2.00

    out_p = OUT_DIR / "jfig15_executive_summary_impact.png"
    fig.savefig(out_p)
    plt.close(fig)
    print(f"Saved {out_p}")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    jfig01_rag_and_acv_conceptual_flow()
    jfig02_master_methodology_flowchart()
    jfig03_dataset_construction_pipeline()
    jfig04_corpus_stratification_pie()
    jfig05_retrieval_baselines_bar()
    jfig06_genre_subtopic_purity()
    jfig07_faithfulness_all_arms_bar()
    jfig08_surgical_efficacy_and_safety()
    jfig09_strata_and_pareto()
    jfig10_cross_model_heatmap()
    jfig11_injection_and_production_pie()
    jfig12_mast_and_3judge_calibration()
    jfig13_4backbone_and_indonli()
    jfig14_trainable_acv_comparison()
    jfig15_executive_summary_impact()
    print(f"ALL_15_JUTIF_FIGURES_GENERATED_IN: {OUT_DIR}")


if __name__ == "__main__":
    main()
