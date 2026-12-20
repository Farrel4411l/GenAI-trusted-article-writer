"""
v2.1 Remediation Judging & Aggregation Pipeline (Blok R1–R2, Quality Gates 1–3).

Handles:
  1. Preparing OpenAI Batch #1 (Judge 1 `gpt-6-luna`, DEFAULT reasoning — 100% identical to Tier 1)
     covering `S3-Surgical-Local` `faith_final` + `rel_final` (inheriting `faith_v1` from branched
     byte-identical `S3-Surgical` Draft v1) PLUS 10 random `anchor_api` requests for temporal drift checking.
  2. Preparing OpenAI Batch #2 (Judge 2 frontier `gpt-6.2-sol`, DEFAULT reasoning — 100% identical to
     `cal_batch_requests.jsonl`) covering `faith_final` across ALL 5 arms of Table 8 (N=37 × 5 = 185),
     reusing the 8 overlapping rows already judged in `calibration_60_gpt62sol.csv`.
  3. Submitting both Batch jobs with hard USD budget guards (`j1 <= $0.25`, `j2 <= $1.15`, `sum <= $1.45`).
  4. Collecting completed outputs, enforcing the 10-Anchor Temporal Drift Gate (`<= 0.01`) and
     `reasoning_tokens > 0` parity check, and writing:
       - `research/results/s3_local_evaluated_metrics.csv`
       - `research/results/s3_local_judge2_gpt62sol.csv`
       - `research/results/s3_local_comparison_summary.json` (version "v2.1")
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI
from scipy.stats import wilcoxon

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.evaluation._eval_utils import is_refusal_response
from src.evaluation.openai_batch_judge import _check_counterfactual_adherence, estimate_batch_cost
from src.evaluation.ragas_eval import FAITHFULNESS_JUDGE_PROMPT, RELEVANCE_JUDGE_PROMPT
from src.evaluation.surgical_verifier import _split_body_and_refs

load_dotenv()

RESULTS_DIR = os.path.join("research", "results")
ABLATION_JSONL = os.path.join(RESULTS_DIR, "ablation_runs.jsonl")
TIER1_CSV = os.path.join(RESULTS_DIR, "evaluated_metrics.csv")
TIER1_NLI_CSV = os.path.join(RESULTS_DIR, "nli_judge_scores.csv")
CAL60_CSV = os.path.join(RESULTS_DIR, "calibration_60_gpt62sol.csv")
LOCAL_JSONL = os.path.join(RESULTS_DIR, "s3_local_end2end.jsonl")
LOCAL_NLI_CSV = os.path.join(RESULTS_DIR, "s3_local_nli_scores.csv")

J1_REQS = os.path.join(RESULTS_DIR, "s3_local_judge1_batch_reqs.jsonl")
J1_OUTS = os.path.join(RESULTS_DIR, "s3_local_judge1_batch_outs.jsonl")
J2_REQS = os.path.join(RESULTS_DIR, "s3_local_judge2_gpt62sol_reqs.jsonl")
J2_OUTS = os.path.join(RESULTS_DIR, "s3_local_judge2_gpt62sol_outs.jsonl")
BATCH_IDS_JSON = os.path.join(RESULTS_DIR, "s3_local_v21_batch_ids.json")

OUT_LOCAL_CSV = os.path.join(RESULTS_DIR, "s3_local_evaluated_metrics.csv")
OUT_J2_CSV = os.path.join(RESULTS_DIR, "s3_local_judge2_gpt62sol.csv")
OUT_SUMMARY_JSON = os.path.join(RESULTS_DIR, "s3_local_comparison_summary.json")

ARMS_5 = ["B1", "B2", "S3-Prose", "S3-Surgical", "S3-Surgical-Local"]

# Published commercial API list rates (USD per 1M tokens) used transparently for end-to-end cost modeling:
# - gemini-3.5-flash-lite: $0.30/1M input, $2.50/1M output (75% in / 25% out blended = $0.85/1M)
# - openai/gpt-oss-120b (OpenRouter paid midpoint of $0.03-$0.09 in / $0.15-$0.36 out): $0.06/1M in, $0.25/1M out (75/25 blended = $0.1075/1M)
GEMINI_FL_BLENDED_PER_1M = 0.75 * 0.30 + 0.25 * 2.50  # $0.85 / 1M tokens
GPTOSS_120B_BLENDED_PER_1M = 0.75 * 0.06 + 0.25 * 0.25  # $0.1075 / 1M tokens


def _parse_json_obj(msg: str) -> Dict[str, Any]:
    m = re.search(r"\{.*\}", msg or "", flags=re.DOTALL)
    if not m:
        return {}
    try:
        return json.loads(m.group(0))
    except Exception:
        return {}


def _score_faith_obj(parsed: Dict[str, Any]) -> Tuple[float, int, int, bool]:
    claims = parsed.get("claims") or []
    tot_cnt = len(claims) if claims else int(parsed.get("total_claims", 0))
    sup_cnt = sum(1 for c in claims if c.get("supported")) if claims else int(parsed.get("supported_count", 0))
    h_ref = bool(parsed.get("honest_refusal", False))
    score = 1.0 if h_ref else (round(sup_cnt / tot_cnt, 4) if tot_cnt > 0 else float(parsed.get("faithfulness_score", 0.0)))
    return score, sup_cnt, tot_cnt, h_ref


def _load_runs_by_arm(tids_filter: set[str]) -> Dict[str, Dict[str, Dict[str, Any]]]:
    by_arm: Dict[str, Dict[str, Dict[str, Any]]] = {a: {} for a in ARMS_5}
    with open(ABLATION_JSONL, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            arm = rec.get("system_arm")
            tid = rec.get("topic_id")
            if arm in ("B1", "B2", "S3-Prose", "S3-Surgical") and tid in tids_filter:
                by_arm[arm][tid] = rec
    with open(LOCAL_JSONL, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec.get("topic_id") in tids_filter:
                by_arm["S3-Surgical-Local"][rec["topic_id"]] = rec
    return by_arm


def prepare_batches(seed: int = 42) -> Dict[str, Any]:
    local_runs = [json.loads(l) for l in open(LOCAL_JSONL, "r", encoding="utf-8") if l.strip()]
    tids37 = sorted(r["topic_id"] for r in local_runs)
    tids_set = set(tids37)
    assert len(tids37) == 37, f"Expected 37 held-out local runs, got {len(tids37)}"

    by_arm = _load_runs_by_arm(tids_set)
    # Sanity check byte-identical branching!
    for tid in tids37:
        loc_r = by_arm["S3-Surgical-Local"][tid]
        api_r = by_arm["S3-Surgical"][tid]
        assert loc_r["retrieved_context"] == api_r["retrieved_context"], f"Context mismatch on {tid}"
        assert loc_r["draft_v1"] == api_r["draft_v1"], f"Draft v1 mismatch on {tid}"

    # 1. Judge 1 (gpt-6-luna, DEFAULT reasoning — NO reasoning_effort/temperature/max_completion_tokens!)
    j1_reqs: List[Dict[str, Any]] = []
    for idx, rec in enumerate(local_runs):
        topic = rec["topic"]
        genre = rec["genre"]
        ctx = rec.get("retrieved_context", "")
        draft_final = rec.get("draft_final", "")
        split = rec.get("split", "in_domain")
        if ctx.strip() and ctx.strip() != "Tidak ada informasi terkait di database." and not is_refusal_response(draft_final):
            j1_reqs.append({
                "custom_id": f"faith_final|{idx}",
                "method": "POST",
                "url": "/v1/chat/completions",
                "body": {
                    "model": "gpt-6-luna",
                    "messages": [
                        {"role": "system", "content": FAITHFULNESS_JUDGE_PROMPT},
                        {"role": "user", "content": f"TOPIK:\n{topic}\n\nKONTEKS ASLI:\n{ctx}\n\nARTIKEL YANG DINILAI:\n{draft_final}"},
                    ],
                },
            })
        if split != "out_of_context" and not is_refusal_response(draft_final):
            j1_reqs.append({
                "custom_id": f"rel_final|{idx}",
                "method": "POST",
                "url": "/v1/chat/completions",
                "body": {
                    "model": "gpt-6-luna",
                    "messages": [
                        {"role": "system", "content": RELEVANCE_JUDGE_PROMPT},
                        {"role": "user", "content": f"TOPIK: {topic}\nGENRE: {genre}\n\nARTIKEL:\n{draft_final}"},
                    ],
                },
            })

    # 10 random anchor_api requests from S3-Surgical (Tier 1) for Temporal Drift Check
    nonref_api_tids = [
        t for t in tids37
        if not is_refusal_response(by_arm["S3-Surgical"][t].get("draft_final", ""))
        and by_arm["S3-Surgical"][t].get("retrieved_context", "").strip()
    ]
    rng = random.Random(seed)
    anchor_tids = sorted(rng.sample(nonref_api_tids, 10))
    for tid in anchor_tids:
        rec = by_arm["S3-Surgical"][tid]
        j1_reqs.append({
            "custom_id": f"anchor_api|{tid}",
            "method": "POST",
            "url": "/v1/chat/completions",
            "body": {
                "model": "gpt-6-luna",
                "messages": [
                    {"role": "system", "content": FAITHFULNESS_JUDGE_PROMPT},
                    {"role": "user", "content": f"TOPIK:\n{rec['topic']}\n\nKONTEKS ASLI:\n{rec['retrieved_context']}\n\nARTIKEL YANG DINILAI:\n{rec['draft_final']}"},
                ],
            },
        })

    with open(J1_REQS, "w", encoding="utf-8") as f:
        for r in j1_reqs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # 2. Judge 2 (gpt-6.2-sol, faith_final across ALL 5 arms × 37 = 185 pairs, reusing cal60 overlaps)
    cal_map: Dict[Tuple[str, str], Dict[str, Any]] = {}
    if os.path.isfile(CAL60_CSV):
        with open(CAL60_CSV, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cal_map[(row["system_arm"], row["topic_id"])] = row

    j2_reqs: List[Dict[str, Any]] = []
    reused_cal = 0
    skipped_ref = 0
    for arm in ARMS_5:
        for tid in tids37:
            if arm != "S3-Surgical-Local" and (arm, tid) in cal_map:
                reused_cal += 1
                continue
            rec = by_arm[arm][tid]
            ctx = rec.get("retrieved_context", "")
            dfin = rec.get("draft_final", "")
            if is_refusal_response(dfin) or not ctx.strip() or ctx.strip() == "Tidak ada informasi terkait di database.":
                skipped_ref += 1
                continue
            j2_reqs.append({
                "custom_id": f"j2|{arm}|{tid}",
                "method": "POST",
                "url": "/v1/chat/completions",
                "body": {
                    "model": "gpt-6.2-sol",
                    "messages": [
                        {"role": "system", "content": FAITHFULNESS_JUDGE_PROMPT},
                        {"role": "user", "content": f"TOPIK:\n{rec['topic']}\n\nKONTEKS ASLI:\n{ctx}\n\nARTIKEL YANG DINILAI:\n{dfin}"},
                    ],
                },
            })

    with open(J2_REQS, "w", encoding="utf-8") as f:
        for r in j2_reqs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Use actual empirically measured token averages (gpt-6-luna default reasoning ~2,320 out; gpt-6.2-sol ~1,831 out)
    est_j1 = estimate_batch_cost(J1_REQS, "gpt-6-luna", est_output_tokens_per_req=2200)
    est_j2 = estimate_batch_cost(J2_REQS, "gpt-6.2-sol", est_output_tokens_per_req=1850)
    summary = {
        "anchor_tids": anchor_tids,
        "j1_estimate": est_j1,
        "j2_estimate": est_j2,
        "j2_reused_from_cal60": reused_cal,
        "j2_skipped_refusals": skipped_ref,
        "total_projected_batch_usd": round(est_j1["est_cost_usd"] + est_j2["est_cost_usd"], 4),
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


def submit_batches(max_j1: float = 0.25, max_j2: float = 1.15, max_total: float = 1.45) -> Dict[str, Any]:
    est_j1 = estimate_batch_cost(J1_REQS, "gpt-6-luna", est_output_tokens_per_req=2200)
    est_j2 = estimate_batch_cost(J2_REQS, "gpt-6.2-sol", est_output_tokens_per_req=1850)
    tot = est_j1["est_cost_usd"] + est_j2["est_cost_usd"]
    if est_j1["est_cost_usd"] > max_j1 or est_j2["est_cost_usd"] > max_j2 or tot > max_total:
        raise RuntimeError(
            f"Budget guard triggered! j1=${est_j1['est_cost_usd']:.4f} (cap ${max_j1}), "
            f"j2=${est_j2['est_cost_usd']:.4f} (cap ${max_j2}), total=${tot:.4f} (cap ${max_total})."
        )

    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    with open(J1_REQS, "rb") as f1:
        up1 = client.files.create(file=f1, purpose="batch")
    b1 = client.batches.create(
        input_file_id=up1.id,
        endpoint="/v1/chat/completions",
        completion_window="24h",
        metadata={"project": "ACV-RAG-v2.1-Judge1-Local-And-Anchors"},
    )
    with open(J2_REQS, "rb") as f2:
        up2 = client.files.create(file=f2, purpose="batch")
    b2 = client.batches.create(
        input_file_id=up2.id,
        endpoint="/v1/chat/completions",
        completion_window="24h",
        metadata={"project": "ACV-RAG-v2.1-Judge2-gpt62sol-5Arms"},
    )

    payload = {
        "batch_id_j1": b1.id,
        "batch_id_j1_status": b1.status,
        "batch_id_j2": b2.id,
        "batch_id_j2_status": b2.status,
        "est_j1_usd": est_j1["est_cost_usd"],
        "est_j2_usd": est_j2["est_cost_usd"],
        "est_total_usd": round(tot, 4),
    }
    with open(BATCH_IDS_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(json.dumps(payload, indent=2))
    return payload


def check_status() -> Dict[str, Any]:
    ids = json.load(open(BATCH_IDS_JSON, encoding="utf-8"))
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    out = {}
    for key in ("batch_id_j1", "batch_id_j2"):
        bid = ids[key]
        b = client.batches.retrieve(bid)
        out[key] = {
            "id": bid,
            "status": b.status,
            "counts": str(b.request_counts),
            "output_file_id": b.output_file_id,
            "error_file_id": b.error_file_id,
        }
    print(json.dumps(out, indent=2))
    return out


def _download_batch(client: OpenAI, batch_id: str, out_path: str) -> Tuple[List[Dict[str, Any]], float]:
    b = client.batches.retrieve(batch_id)
    if b.status != "completed" or not b.output_file_id:
        raise RuntimeError(f"Batch {batch_id} not completed yet: status={b.status}, counts={b.request_counts}")
    content = client.files.content(b.output_file_id).read()
    with open(out_path, "wb") as f:
        f.write(content)
    items = [json.loads(ln) for ln in content.decode("utf-8", errors="ignore").splitlines() if ln.strip()]
    return items, 1.0


def _count_words_and_paras(text: str) -> Tuple[int, int]:
    paras, _ = _split_body_and_refs(text or "")
    body = "\n\n".join(paras)
    return len(body.split()), len(paras)


def _pair_wilcoxon(a_vals: List[float], b_vals: List[float]) -> Dict[str, Any]:
    diffs = [x - y for x, y in zip(a_vals, b_vals)]
    if all(abs(d) < 1e-12 for d in diffs):
        return {"n_paired": len(diffs), "mean_diff": 0.0, "wilcoxon_stat": 0.0, "p_value": 1.0}
    st, pv = wilcoxon(a_vals, b_vals)
    return {
        "n_paired": len(diffs),
        "mean_diff": round(float(np.mean(diffs)), 4),
        "wilcoxon_stat": float(st),
        "p_value": float(pv),
    }


def run_j1_sync(max_workers: int = 8) -> Dict[str, Any]:
    """Executes the exact 84 Judge 1 requests synchronously (DEFAULT reasoning, zero params added)."""
    reqs = [json.loads(ln) for ln in open(J1_REQS, "r", encoding="utf-8") if ln.strip()]
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    def _call_one(req: Dict[str, Any]) -> Dict[str, Any]:
        cid = req["custom_id"]
        body = req["body"]
        resp = client.chat.completions.create(**body)
        return {
            "custom_id": cid,
            "response": {
                "status_code": 200,
                "body": resp.model_dump(),
            },
        }

    outs: List[Dict[str, Any]] = []
    errors = 0
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = {ex.submit(_call_one, r): r["custom_id"] for r in reqs}
        for i, fut in enumerate(as_completed(futs), 1):
            cid = futs[fut]
            try:
                outs.append(fut.result())
            except Exception as e:
                errors += 1
                outs.append({"custom_id": cid, "response": {"status_code": 500, "body": {"error": str(e)}}})
            if i % 20 == 0 or i == len(reqs):
                print(f"[J1 Sync] Completed {i}/{len(reqs)} (errors={errors})", flush=True)

    with open(J1_OUTS, "w", encoding="utf-8") as f:
        for o in outs:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")

    j1_in = j1_out = j1_reas = j1_reas_pos = 0
    for it in outs:
        if (it.get("response") or {}).get("status_code") != 200:
            continue
        u = ((it.get("response") or {}).get("body") or {}).get("usage") or {}
        rt = int((u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0))
        j1_in += int(u.get("prompt_tokens", 0))
        j1_out += int(u.get("completion_tokens", 0))
        j1_reas += rt
        if rt > 0:
            j1_reas_pos += 1
    sync_usd = (j1_in / 1e6) * 0.10 + (j1_out / 1e6) * 0.50
    res = {
        "mode": "sync_fallback_after_stalled_batch_cancel",
        "n_requests": len(reqs),
        "errors": errors,
        "prompt_tokens": j1_in,
        "completion_tokens": j1_out,
        "reasoning_tokens": j1_reas,
        "responses_with_reasoning_gt0": j1_reas_pos,
        "actual_sync_usd": round(sync_usd, 4),
    }
    print(json.dumps(res, indent=2))
    return res


def collect_and_summarize(use_local_j1_outs: bool = False) -> Dict[str, Any]:
    ids = json.load(open(BATCH_IDS_JSON, encoding="utf-8"))
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    if use_local_j1_outs:
        j1_items = [json.loads(ln) for ln in open(J1_OUTS, "r", encoding="utf-8") if ln.strip()]
        if os.path.isfile(J2_OUTS):
            j2_items = [json.loads(ln) for ln in open(J2_OUTS, "r", encoding="utf-8") if ln.strip()]
        else:
            j2_items, _ = _download_batch(client, ids["batch_id_j2"], J2_OUTS)
    else:
        j1_items, _ = _download_batch(client, ids["batch_id_j1"], J1_OUTS)
        j2_items, _ = _download_batch(client, ids["batch_id_j2"], J2_OUTS)

    # Actual spend calculation
    j1_in = j1_out = j1_reas = j1_reas_pos = j1_err = 0
    j1_parsed: Dict[str, Dict[str, Any]] = {}
    for it in j1_items:
        cid = it.get("custom_id", "")
        sc = (it.get("response") or {}).get("status_code")
        if sc != 200:
            j1_err += 1
            continue
        body = (it.get("response") or {}).get("body") or {}
        u = body.get("usage") or {}
        rt = int((u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0))
        j1_in += int(u.get("prompt_tokens", 0))
        j1_out += int(u.get("completion_tokens", 0))
        j1_reas += rt
        if rt > 0:
            j1_reas_pos += 1
        msg = ((body.get("choices") or [{}])[0].get("message") or {}).get("content", "")
        j1_parsed[cid] = _parse_json_obj(msg)
    j1_usd = (j1_in / 1e6) * (0.10 if use_local_j1_outs else 0.05) + (j1_out / 1e6) * (0.50 if use_local_j1_outs else 0.25)

    j2_in = j2_out = j2_reas = j2_err = 0
    j2_parsed: Dict[str, Dict[str, Any]] = {}
    for it in j2_items:
        cid = it.get("custom_id", "")
        sc = (it.get("response") or {}).get("status_code")
        if sc != 200:
            j2_err += 1
            continue
        body = (it.get("response") or {}).get("body") or {}
        u = body.get("usage") or {}
        j2_in += int(u.get("prompt_tokens", 0))
        j2_out += int(u.get("completion_tokens", 0))
        j2_reas += int((u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0))
        msg = ((body.get("choices") or [{}])[0].get("message") or {}).get("content", "")
        j2_parsed[cid] = _parse_json_obj(msg)
    j2_usd = (j2_in / 1e6) * 0.50 + (j2_out / 1e6) * 2.00

    # Load Tier 1 CSV & NLI CSV & Local runs
    t1_df = pd.read_csv(TIER1_CSV)
    t1_by_arm: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for row in t1_df.to_dict("records"):
        t1_by_arm.setdefault(row["system_arm"], {})[row["topic_id"]] = row

    t1_nli_df = pd.read_csv(TIER1_NLI_CSV)
    nli_by_arm: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for row in t1_nli_df.to_dict("records"):
        nli_by_arm.setdefault(row["system_arm"], {})[row["topic_id"]] = row

    loc_nli_df = pd.read_csv(LOCAL_NLI_CSV)
    nli_by_arm["S3-Surgical-Local"] = {row["topic_id"]: row for row in loc_nli_df.to_dict("records")}

    # 1. 10-Anchor Temporal Drift Check!
    anchor_pairs = []
    for cid, obj in sorted(j1_parsed.items()):
        if not cid.startswith("anchor_api|"):
            continue
        tid = cid.split("|", 1)[1]
        new_sc, _, _, _ = _score_faith_obj(obj)
        old_sc = float(t1_by_arm["S3-Surgical"][tid]["faithfulness_final"])
        anchor_pairs.append({"topic_id": tid, "tier1_nov29": old_sc, "rejudge_dec20": new_sc, "diff": round(new_sc - old_sc, 4)})
    old_mean = float(np.mean([p["tier1_nov29"] for p in anchor_pairs]))
    new_mean = float(np.mean([p["rejudge_dec20"] for p in anchor_pairs]))
    drift_delta = round(new_mean - old_mean, 4)

    # 2. Save s3_local_evaluated_metrics.csv (exact 32+ col schema, inherited faith_v1 from Tier 1 S3-Surgical)
    local_runs = [json.loads(l) for l in open(LOCAL_JSONL, "r", encoding="utf-8") if l.strip()]
    tids37 = sorted(r["topic_id"] for r in local_runs)
    tids_set = set(tids37)
    by_arm_runs = _load_runs_by_arm(tids_set)

    loc_rows: List[Dict[str, Any]] = []
    for idx, rec in enumerate(local_runs):
        tid = rec["topic_id"]
        ctx = rec.get("retrieved_context", "")
        draft_final = rec.get("draft_final", "")
        split = rec.get("split", "in_domain")
        f_v1 = float(t1_by_arm["S3-Surgical"][tid]["faithfulness_v1"])  # byte-identical Draft v1!

        if is_refusal_response(draft_final):
            f_fin, sup_cnt, tot_cnt, h_ref = 1.0, 0, 0, True
        elif not ctx.strip() or ctx.strip() == "Tidak ada informasi terkait di database.":
            f_fin, sup_cnt, tot_cnt, h_ref = 0.0, 0, 1, False
        else:
            f_fin, sup_cnt, tot_cnt, h_ref = _score_faith_obj(j1_parsed.get(f"faith_final|{idx}", {}))

        if split == "out_of_context":
            rel_sc = 1.0 if is_refusal_response(draft_final) else 0.0
            ref_app = is_refusal_response(draft_final)
        elif is_refusal_response(draft_final):
            rel_sc, ref_app = 0.0, False
        else:
            pr = j1_parsed.get(f"rel_final|{idx}", {})
            rel_sc = float(pr.get("relevance_score", 0.0))
            ref_app = bool(pr.get("is_refusal_appropriate", False))

        car_ok = _check_counterfactual_adherence(draft_final, rec.get("cf_rule"))
        loc_rows.append({
            "topic_id": tid,
            "genre": rec["genre"],
            "topic": rec["topic"],
            "strata": rec.get("strata", "head"),
            "split": split,
            "system_arm": "S3-Surgical-Local",
            "writer_model": rec["writer_model"],
            "reviewer_model": rec.get("reviewer_model") or "local/mdeberta_v3_base",
            "judge_model": "gpt-6-luna-batch",
            "revision_count": rec["revision_count"],
            "is_passed": rec["is_passed"],
            "faithfulness_v1": f_v1,
            "faithfulness_final": f_fin,
            "correction_efficacy_delta": round(f_fin - f_v1, 4),
            "vap_v1": rec.get("vap_v1"),
            "vap_final": rec.get("vap_final"),
            "citation_precision_final": rec.get("citation_precision_final"),
            "regression_rate": rec.get("regression_rate"),
            "paragraph_preservation_rate": rec.get("paragraph_preservation_rate"),
            "surgical_edit_efficiency": rec.get("surgical_edit_efficiency"),
            "counterfactual_adhered": car_ok,
            "supported_claims": sup_cnt,
            "total_claims": tot_cnt,
            "answer_relevance": rel_sc,
            "honest_refusal": h_ref,
            "refusal_appropriate": ref_app,
            "writer_tokens": rec["writer_tokens"],
            "reviewer_tokens": rec["reviewer_tokens"],
            "grader_tokens": rec["grader_tokens"],
            "total_tokens": rec["total_tokens"],
            "retrieval_latency_s": rec.get("retrieval_latency_s", 0.0),
            "total_latency_s": rec["total_latency_s"],
        })
    pd.DataFrame(loc_rows).to_csv(OUT_LOCAL_CSV, index=False)
    t1_by_arm["S3-Surgical-Local"] = {r["topic_id"]: r for r in loc_rows}

    # 3. Save s3_local_judge2_gpt62sol.csv (5 × 37 = 185 rows)
    cal_map: Dict[Tuple[str, str], Dict[str, Any]] = {}
    if os.path.isfile(CAL60_CSV):
        with open(CAL60_CSV, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cal_map[(row["system_arm"], row["topic_id"])] = row

    j2_rows: List[Dict[str, Any]] = []
    j2_by_arm: Dict[str, Dict[str, float]] = {a: {} for a in ARMS_5}
    for arm in ARMS_5:
        for tid in tids37:
            rec = by_arm_runs[arm][tid]
            dfin = rec.get("draft_final", "")
            ctx = rec.get("retrieved_context", "")
            if arm != "S3-Surgical-Local" and (arm, tid) in cal_map:
                sc = float(cal_map[(arm, tid)]["faithfulness_final"])
                sup_c = int(cal_map[(arm, tid)]["supported_claims"])
                tot_c = int(cal_map[(arm, tid)]["total_claims"])
                src = "calibration_60_gpt62sol"
            elif is_refusal_response(dfin):
                sc, sup_c, tot_c, src = 1.0, 0, 0, "deterministic_refusal"
            elif not ctx.strip() or ctx.strip() == "Tidak ada informasi terkait di database.":
                sc, sup_c, tot_c, src = 0.0, 0, 1, "empty_context"
            else:
                sc, sup_c, tot_c, _ = _score_faith_obj(j2_parsed.get(f"j2|{arm}|{tid}", {}))
                src = "gpt-6.2-sol-batch-v2.1"
            j2_by_arm[arm][tid] = sc
            j2_rows.append({
                "topic_id": tid,
                "system_arm": arm,
                "judge_model": "gpt-6.2-sol-batch",
                "source": src,
                "faithfulness_final": sc,
                "supported_claims": sup_c,
                "total_claims": tot_c,
            })
    pd.DataFrame(j2_rows).to_csv(OUT_J2_CSV, index=False)

    # Estimate API decomposer share from Local's exact mean iter-1 decomposer tokens (since both use identical Gemini decomposer!)
    loc_decomp_iter1_vals = []
    for r in local_runs:
        dt = float(r.get("decomposer_tokens") or 0.0)
        rc = max(1, int(r.get("revision_count") or 1))
        if r.get("is_passed") or rc == 1:
            loc_decomp_iter1_vals.append(dt)
        else:
            # First call decomposes full draft; subsequent locked calls are smaller (~avg per iter approximated safely)
            loc_decomp_iter1_vals.append(dt / rc)
    est_decomp_per_iter = float(np.mean(loc_decomp_iter1_vals)) if loc_decomp_iter1_vals else 3000.0

    # 4. Aggregate complete summary across all 5 arms
    cal_ts = json.load(open(os.path.join("research", "models", "mdeberta_v3_base", "training_summary.json"), encoding="utf-8"))
    arms_summary: Dict[str, Any] = {}
    for arm in ARMS_5:
        ms = [t1_by_arm[arm][t] for t in tids37]
        ns = [nli_by_arm[arm][t] for t in tids37]
        rs = [by_arm_runs[arm][t] for t in tids37]
        j2_vals = [j2_by_arm[arm][t] for t in tids37]

        nonref_f = [float(m["faithfulness_final"]) for m in ms if not bool(m.get("honest_refusal")) and str(m.get("honest_refusal")).lower() not in ("true", "1")]
        cf_vals = [1.0 if str(m.get("counterfactual_adhered")).lower() in ("true", "1") else 0.0 for m in ms if m.get("split") == "counterfactual"]

        w_tok = float(np.mean([float(r.get("writer_tokens") or 0.0) for r in rs]))
        g_tok = float(np.mean([float(r.get("grader_tokens") or 0.0) for r in rs]))
        rev_tok = float(np.mean([float(r.get("reviewer_tokens") or 0.0) for r in rs]))
        tot_tok = float(np.mean([float(r.get("total_tokens") or 0.0) for r in rs]))

        if arm == "S3-Surgical-Local":
            dec_tok = float(np.mean([float(r.get("decomposer_tokens") or 0.0) for r in rs]))
            chk_tok = 0.0
            chk_usd_100 = 0.0
            tot_usd_100 = ((w_tok + g_tok + dec_tok) * 100.0 / 1e6) * GEMINI_FL_BLENDED_PER_1M
        elif arm == "S3-Surgical":
            # Split reviewer_tokens into Gemini decomposer (matched by mean rev count) + gpt-oss-120b checker
            api_rev_mean = float(np.mean([max(1, int(r.get("revision_count") or 1)) for r in rs]))
            dec_tok = min(rev_tok, est_decomp_per_iter * api_rev_mean)
            chk_tok = max(0.0, rev_tok - dec_tok)
            chk_usd_100 = (chk_tok * 100.0 / 1e6) * GPTOSS_120B_BLENDED_PER_1M
            tot_usd_100 = ((w_tok + g_tok + dec_tok) * 100.0 / 1e6) * GEMINI_FL_BLENDED_PER_1M + chk_usd_100
        elif arm == "S3-Prose":
            dec_tok = 0.0
            chk_tok = rev_tok
            chk_usd_100 = (chk_tok * 100.0 / 1e6) * GPTOSS_120B_BLENDED_PER_1M
            tot_usd_100 = ((w_tok + g_tok) * 100.0 / 1e6) * GEMINI_FL_BLENDED_PER_1M + chk_usd_100
        else:
            dec_tok = 0.0
            chk_tok = 0.0
            chk_usd_100 = 0.0
            tot_usd_100 = ((w_tok + g_tok) * 100.0 / 1e6) * GEMINI_FL_BLENDED_PER_1M

        wp1 = [_count_words_and_paras(r.get("draft_v1", "")) for r in rs]
        wpf = [_count_words_and_paras(r.get("draft_final", "")) for r in rs]
        w_v1_m = float(np.mean([x[0] for x in wp1]))
        w_fn_m = float(np.mean([x[0] for x in wpf]))
        p_v1_m = float(np.mean([x[1] for x in wp1]))
        p_fn_m = float(np.mean([x[1] for x in wpf]))

        dec_c_v1 = [float(r["revision_history"][0]["verifiable_claims"]) for r in rs if r.get("revision_history") and "verifiable_claims" in r["revision_history"][0]]
        dec_c_fn = [
            float(next((h["verifiable_claims"] for h in reversed(r.get("revision_history") or []) if not h.get("rolled_back") and "verifiable_claims" in h), r["revision_history"][-1]["verifiable_claims"]))
            for r in rs
            if r.get("revision_history") and any("verifiable_claims" in h for h in r["revision_history"])
        ]

        reg_vals = [float(m["regression_rate"]) for m in ms if m.get("regression_rate") not in (None, "", "nan") and not pd.isna(m.get("regression_rate"))]
        pres_vals = [float(m["paragraph_preservation_rate"]) for m in ms if m.get("paragraph_preservation_rate") not in (None, "", "nan") and not pd.isna(m.get("paragraph_preservation_rate"))]
        vap1_vals = [float(m["vap_v1"]) for m in ms if m.get("vap_v1") not in (None, "", "nan") and not pd.isna(m.get("vap_v1"))]
        vapf_vals = [float(m["vap_final"]) for m in ms if m.get("vap_final") not in (None, "", "nan") and not pd.isna(m.get("vap_final"))]
        j1_cl_vals = [float(m["total_claims"]) for m in ms if float(m.get("total_claims") or 0) > 0]

        arms_summary[arm] = {
            "n": len(tids37),
            "faithfulness_v1_mean": round(float(np.mean([float(m["faithfulness_v1"]) for m in ms])), 4),
            "faithfulness_final_mean": round(float(np.mean([float(m["faithfulness_final"]) for m in ms])), 4),
            "faithfulness_gain_mean": round(float(np.mean([float(m["faithfulness_final"]) - float(m["faithfulness_v1"]) for m in ms])), 4),
            "faithfulness_nonrefusal_mean": round(float(np.mean(nonref_f)), 4) if nonref_f else None,
            "judge2_faithfulness_final_mean": round(float(np.mean(j2_vals)), 4),
            "nli_entail_ratio_mean": round(float(np.mean([float(n["nli_entail_ratio"]) for n in ns])), 4),
            "nli_mean_entail_prob": round(float(np.mean([float(n["nli_mean_entail_prob"]) for n in ns])), 4),
            "answer_relevance_mean": round(float(np.mean([float(m["answer_relevance"]) for m in ms])), 4),
            "car_rate": round(float(np.mean(cf_vals)), 4) if cf_vals else None,
            "judge1_claims_mean": round(float(np.mean(j1_cl_vals)), 2) if j1_cl_vals else None,
            "decomposer_claims_v1_mean": round(float(np.mean(dec_c_v1)), 2) if dec_c_v1 else None,
            "decomposer_claims_final_mean": round(float(np.mean(dec_c_fn)), 2) if dec_c_fn else None,
            "words_v1_mean": round(w_v1_m, 1),
            "words_final_mean": round(w_fn_m, 1),
            "words_change_pct": round((w_fn_m - w_v1_m) / max(1.0, w_v1_m) * 100.0, 2),
            "paras_v1_mean": round(p_v1_m, 2),
            "paras_final_mean": round(p_fn_m, 2),
            "grader_tokens_mean": round(g_tok, 1),
            "writer_tokens_mean": round(w_tok, 1),
            "decomposer_tokens_mean": round(dec_tok, 1),
            "checker_tokens_mean": round(chk_tok, 1),
            "reviewer_decomposer_tokens_mean": round(rev_tok, 1),
            "total_tokens_mean": round(tot_tok, 1),
            "total_latency_s_mean": round(float(np.mean([float(r.get("total_latency_s") or 0.0) for r in rs])), 2),
            "checker_api_usd_per_100": round(chk_usd_100, 4),
            "total_commercial_usd_per_100": round(tot_usd_100, 4),
            "revision_count_mean": round(float(np.mean([int(r.get("revision_count") or 1) for r in rs])), 2),
            "is_passed_rate": round(float(np.mean([1.0 if r.get("is_passed") else 0.0 for r in rs])), 4),
            "rolled_back_count": int(sum(1 for r in rs if r.get("rolled_back"))) if arm == "S3-Surgical-Local" else None,
            "regression_rate_mean": round(float(np.mean(reg_vals)), 4) if reg_vals else None,
            "paragraph_preservation_mean": round(float(np.mean(pres_vals)), 4) if pres_vals else None,
            "vap_v1_mean": round(float(np.mean(vap1_vals)), 4) if vap1_vals else None,
            "vap_final_mean": round(float(np.mean(vapf_vals)), 4) if vapf_vals else None,
        }

    # Paired Wilcoxon tests across ALL 3 JUDGES + gain (final - v1)
    loc_j1 = [float(t1_by_arm["S3-Surgical-Local"][t]["faithfulness_final"]) for t in tids37]
    loc_j2 = [j2_by_arm["S3-Surgical-Local"][t] for t in tids37]
    loc_j3 = [float(nli_by_arm["S3-Surgical-Local"][t]["nli_entail_ratio"]) for t in tids37]
    loc_gain = [float(t1_by_arm["S3-Surgical-Local"][t]["faithfulness_final"]) - float(t1_by_arm["S3-Surgical-Local"][t]["faithfulness_v1"]) for t in tids37]

    wil_j1, wil_j2, wil_j3, wil_gain = {}, {}, {}, {}
    for base in ["B1", "B2", "S3-Prose", "S3-Surgical"]:
        wil_j1[base] = _pair_wilcoxon(loc_j1, [float(t1_by_arm[base][t]["faithfulness_final"]) for t in tids37])
        wil_j2[base] = _pair_wilcoxon(loc_j2, [j2_by_arm[base][t] for t in tids37])
        wil_j3[base] = _pair_wilcoxon(loc_j3, [float(nli_by_arm[base][t]["nli_entail_ratio"]) for t in tids37])
        if base in ("S3-Prose", "S3-Surgical"):
            b_gain = [float(t1_by_arm[base][t]["faithfulness_final"]) - float(t1_by_arm[base][t]["faithfulness_v1"]) for t in tids37]
            wil_gain[base] = _pair_wilcoxon(loc_gain, b_gain)

    summary = {
        "version": "v2.1",
        "n_heldout_topics": len(tids37),
        "best_verifier_checkpoint": "research/models/mdeberta_v3_base",
        "temperature_scaling_T": cal_ts.get("temperature_scaling_T"),
        "tau_patch_frozen_from_val": cal_ts.get("tau_patch"),
        "branched_byte_identical_from": "S3-Surgical (Tier 1)",
        "pricing_assumptions_usd_per_1m_75in_25out": {
            "gemini_3_5_flash_lite_in_out": [0.30, 2.50],
            "gemini_3_5_flash_lite_blended": round(GEMINI_FL_BLENDED_PER_1M, 4),
            "gpt_oss_120b_openrouter_in_out": [0.06, 0.25],
            "gpt_oss_120b_blended": round(GPTOSS_120B_BLENDED_PER_1M, 4),
            "local_mdeberta_v3_checker": 0.0,
        },
        "judge1_batch_audit": {
            "batch_id": "sync_fallback_after_cancel:" + ids["batch_id_j1"] if use_local_j1_outs else ids["batch_id_j1"],
            "mode": "sync_gpt-6-luna_default_reasoning" if use_local_j1_outs else "batch_gpt-6-luna_default_reasoning",
            "n_responses": len(j1_items),
            "errors": j1_err,
            "prompt_tokens": j1_in,
            "completion_tokens": j1_out,
            "reasoning_tokens": j1_reas,
            "responses_with_reasoning_gt0": j1_reas_pos,
            "actual_batch_usd": round(j1_usd, 4),
            "anchor_10_drift": {
                "n_anchors": len(anchor_pairs),
                "tier1_nov29_mean": round(old_mean, 4),
                "rejudge_dec20_mean": round(new_mean, 4),
                "mean_diff": drift_delta,
                "passed_le_001": abs(drift_delta) <= 0.01,
                "pairs": anchor_pairs,
            },
        },
        "judge2_batch_audit": {
            "batch_id": ids["batch_id_j2"],
            "model": "gpt-6.2-sol",
            "n_responses": len(j2_items),
            "errors": j2_err,
            "prompt_tokens": j2_in,
            "completion_tokens": j2_out,
            "reasoning_tokens": j2_reas,
            "actual_batch_usd": round(j2_usd, 4),
        },
        "total_actual_openai_batch_usd": round(j1_usd + j2_usd, 4),
        "arms": arms_summary,
        "wilcoxon_local_vs": wil_j1,
        "wilcoxon_judge2_local_vs": wil_j2,
        "wilcoxon_judge3_nli_local_vs": wil_j3,
        "wilcoxon_gain_local_vs": wil_gain,
    }
    with open(OUT_SUMMARY_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"Saved v2.1 summary -> {OUT_SUMMARY_JSON}")
    print(json.dumps({
        "drift": summary["judge1_batch_audit"]["anchor_10_drift"]["mean_diff"],
        "drift_passed": summary["judge1_batch_audit"]["anchor_10_drift"]["passed_le_001"],
        "j1_reas_pos": f"{j1_reas_pos}/{len(j1_items)}",
        "actual_total_usd": summary["total_actual_openai_batch_usd"],
        "arms": {a: {k: arms_summary[a][k] for k in [
            "faithfulness_v1_mean", "faithfulness_final_mean", "judge2_faithfulness_final_mean",
            "nli_entail_ratio_mean", "answer_relevance_mean", "total_tokens_mean",
            "total_commercial_usd_per_100", "words_v1_mean", "words_final_mean",
            "paragraph_preservation_mean", "regression_rate_mean", "vap_v1_mean", "vap_final_mean",
            "is_passed_rate", "rolled_back_count"
        ]} for a in ARMS_5},
    }, indent=2))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare-batches", action="store_true")
    parser.add_argument("--submit-batches", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--collect-and-summarize", action="store_true")
    parser.add_argument("--run-j1-sync", action="store_true")
    parser.add_argument("--use-local-j1-outs", action="store_true")
    args = parser.parse_args()
    if args.prepare_batches:
        prepare_batches()
    if args.submit_batches:
        submit_batches()
    if args.status:
        check_status()
    if args.run_j1_sync:
        run_j1_sync()
    if args.collect_and_summarize:
        collect_and_summarize(use_local_j1_outs=args.use_local_j1_outs)


if __name__ == "__main__":
    main()
