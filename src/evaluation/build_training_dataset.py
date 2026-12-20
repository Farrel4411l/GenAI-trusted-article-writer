"""
Dataset Construction Pipeline for `NusantaraClaim-16K` (Fase 5B — 4-Class Schema).

Extracts unique atomic claims from Fase 4 experiment judge outputs, maps each
claim to its top-relevant chunks in `frozen_corpus_250.jsonl` (<= 512 tokens),
applies within-topic semantic deduplication (cosine < 0.88), performs a strict
100% Topic-Disjoint Train/Val/Test split, builds a dry-run cost-guarded OpenAI
Batch job (`gpt-6-luna`) to label `UNSUPPORTED / CONTRADICTED / CULTURAL_OVERGEN`
plus generate targeted MiniCheck-style hard negatives, and finalizes ~16K rows.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import re
import sys
import time
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
load_dotenv()

LABEL_TO_ID = {
    "SUPPORTED": 0,
    "UNSUPPORTED": 1,
    "CONTRADICTED": 2,
    "CULTURAL_OVERGEN": 3,
}
LABEL_TO_3CLASS_NLI = {
    "SUPPORTED": "entailment",
    "UNSUPPORTED": "neutral",
    "CONTRADICTED": "contradiction",
    "CULTURAL_OVERGEN": "contradiction",
}

BATCH_PRICING_PER_1M = {
    "gpt-6-luna": (0.05, 0.25),
    "gpt-4o-mini": (0.075, 0.30),
}

SOURCES_CONFIG = [
    ("tier1", "research/results/ablation_runs.jsonl", "research/results/batch_outputs.jsonl"),
    ("tier2", "research/results/tier2_ablation_80.jsonl", "research/results/tier2_batch_outputs.jsonl"),
    ("cross", "research/results/cross_model_all_360.jsonl", "research/results/cross_model_sync_outputs.jsonl"),
]


def _tokenize_id(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", (text or "").lower())


def _parse_json_content(raw: str) -> Optional[Dict[str, Any]]:
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        m = re.search(r"\{.*\}", raw, flags=re.S)
        if not m:
            return None
        try:
            return json.loads(m.group(0))
        except Exception:
            return None


def _extract_response_content(obj: Dict[str, Any]) -> str:
    if "response" in obj and isinstance(obj["response"], dict):
        choices = obj["response"].get("body", {}).get("choices", [])
        if choices:
            return choices[0].get("message", {}).get("content", "") or ""
    return obj.get("content") or obj.get("raw_output") or ""


def _load_frozen_corpus(path: str) -> Dict[str, Dict[str, Any]]:
    corpus: Dict[str, Dict[str, Any]] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                doc = json.loads(line)
                corpus[doc["topic_id"]] = doc
    return corpus


def _align_evidence_top_k(
    claim_text: str,
    chunks: List[Dict[str, Any]],
    bm25: Optional[BM25Okapi],
    chunk_vecs: Optional[np.ndarray],
    claim_vec: Optional[np.ndarray],
    top_k: int = 3,
    max_chars: int = 1650,
) -> str:
    """Selects up to top_k most relevant chunks via hybrid BM25+Cosine within token budget."""
    if not chunks:
        return ""
    if len(chunks) <= top_k:
        joined = "\n\n".join(c.get("text", "").strip() for c in chunks if c.get("text"))
        return joined[:max_chars]

    scores = np.zeros(len(chunks), dtype=np.float32)
    if bm25 is not None:
        b_scores = np.array(bm25.get_scores(_tokenize_id(claim_text)), dtype=np.float32)
        if b_scores.max() > 0:
            scores += 0.45 * (b_scores / (b_scores.max() + 1e-9))
    if chunk_vecs is not None and claim_vec is not None:
        c_sims = (chunk_vecs @ claim_vec).astype(np.float32)
        scores += 0.55 * np.clip(c_sims, 0.0, 1.0)

    order = np.argsort(-scores)[:top_k]
    selected: List[str] = []
    used = 0
    for idx in order:
        txt = (chunks[int(idx)].get("text") or "").strip()
        if not txt:
            continue
        if used + len(txt) > max_chars and selected:
            break
        selected.append(txt[: max(250, max_chars - used)])
        used += len(txt) + 2
    return "\n\n".join(selected)[:max_chars]


def _stratified_topic_split(
    corpus: Dict[str, Dict[str, Any]],
    seed: int = 42,
) -> Dict[str, str]:
    """Strict 100% Topic-Disjoint Train/Val/Test split stratified by (strata, genre)."""
    rng = random.Random(seed)
    buckets: Dict[Tuple[str, str], List[str]] = defaultdict(list)
    for tid, doc in corpus.items():
        if doc.get("strata") == "out_of_context" or not (doc.get("chunks") or []):
            continue
        buckets[(doc.get("strata", "head"), doc.get("genre", ""))].append(tid)

    split_map: Dict[str, str] = {}
    for (_, _), tids in sorted(buckets.items()):
        tids_shuf = list(tids)
        rng.shuffle(tids_shuf)
        n = len(tids_shuf)
        n_test = max(1, round(n * 0.165)) if n >= 3 else (1 if n == 2 else 0)
        n_val = max(1, round(n * 0.115)) if n >= 4 else 0
        for tid in tids_shuf[:n_test]:
            split_map[tid] = "test"
        for tid in tids_shuf[n_test : n_test + n_val]:
            split_map[tid] = "val"
        for tid in tids_shuf[n_test + n_val :]:
            split_map[tid] = "train"

    train_t = {t for t, s in split_map.items() if s == "train"}
    val_t = {t for t, s in split_map.items() if s == "val"}
    test_t = {t for t, s in split_map.items() if s == "test"}
    assert len(train_t & val_t) == 0
    assert len(train_t & test_t) == 0
    assert len(val_t & test_t) == 0
    return split_map


def _collect_unique_claims(corpus: Dict[str, Dict[str, Any]], split_map: Dict[str, str]) -> List[Dict[str, Any]]:
    """Extracts globally deduplicated claims linked to exact topic_id and writer model."""
    records_map: Dict[Tuple[str, str], Dict[str, Any]] = {}
    conflicting = set()

    for tag, run_path, out_path in SOURCES_CONFIG:
        if not (os.path.exists(run_path) and os.path.exists(out_path)):
            continue
        runs = [json.loads(l) for l in open(run_path, encoding="utf-8") if l.strip()]
        with open(out_path, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                obj = json.loads(line)
                cid = obj.get("custom_id", "")
                if not cid.startswith(("faith_final|", "faith_v1|")):
                    continue
                try:
                    ridx = int(cid.split("|")[-1])
                    run = runs[ridx]
                except Exception:
                    continue
                tid = run.get("topic_id")
                if tid not in split_map:
                    continue
                parsed = _parse_json_content(_extract_response_content(obj))
                if not parsed:
                    continue
                for c in (parsed.get("claims") or []):
                    if not isinstance(c, dict) or not c.get("claim"):
                        continue
                    ctext = re.sub(r"\s+", " ", str(c["claim"]).strip())
                    if len(ctext) < 20 or len(ctext) > 450:
                        continue
                    norm = ctext.lower()
                    sup = bool(c.get("supported"))
                    key = (tid, norm)
                    if key in conflicting:
                        continue
                    if key in records_map:
                        if records_map[key]["raw_supported"] != sup:
                            del records_map[key]
                            conflicting.add(key)
                        continue
                    doc = corpus[tid]
                    records_map[key] = {
                        "topic_id": tid,
                        "genre": doc.get("genre", ""),
                        "strata": doc.get("strata", ""),
                        "split": split_map[tid],
                        "generator_model": str(run.get("writer_model", "")).split("/")[-1],
                        "claim_text": ctext,
                        "raw_supported": sup,
                        "reason": re.sub(r"\s+", " ", str(c.get("reason") or "").strip()),
                        "source_tag": tag,
                    }

    print(f"[Fase 5B] Unique non-conflicting claims extracted: {len(records_map)} (conflicts dropped: {len(conflicting)})", flush=True)
    return list(records_map.values())


def _semantic_dedup_and_align(
    claims: List[Dict[str, Any]],
    corpus: Dict[str, Dict[str, Any]],
    embedder: SentenceTransformer,
    sim_threshold: float = 0.88,
) -> List[Dict[str, Any]]:
    """Deduplicates near-duplicate paraphrases per (topic_id, raw_supported) and aligns evidence chunks."""
    # Pre-encode frozen corpus chunks once
    topic_bm25: Dict[str, BM25Okapi] = {}
    topic_chunk_vecs: Dict[str, np.ndarray] = {}
    all_chunk_texts: List[str] = []
    topic_chunk_ranges: Dict[str, Tuple[int, int]] = {}

    for tid, doc in corpus.items():
        chunks = doc.get("chunks") or []
        if not chunks:
            continue
        texts = [c.get("text", "") for c in chunks]
        topic_bm25[tid] = BM25Okapi([_tokenize_id(t) for t in texts])
        start = len(all_chunk_texts)
        all_chunk_texts.extend(texts)
        topic_chunk_ranges[tid] = (start, len(all_chunk_texts))

    print(f"[Fase 5B] Encoding {len(all_chunk_texts)} corpus chunks and {len(claims)} claims...", flush=True)
    all_cvecs = embedder.encode(all_chunk_texts, normalize_embeddings=True, show_progress_bar=False, batch_size=64)
    for tid, (st, en) in topic_chunk_ranges.items():
        topic_chunk_vecs[tid] = all_cvecs[st:en]

    claim_vecs = embedder.encode(
        [c["claim_text"] for c in claims],
        normalize_embeddings=True,
        show_progress_bar=False,
        batch_size=128,
    )

    by_bucket: Dict[Tuple[str, bool], List[int]] = defaultdict(list)
    for i, c in enumerate(claims):
        by_bucket[(c["topic_id"], c["raw_supported"])].append(i)

    kept: List[Dict[str, Any]] = []
    for (tid, _), idxs in by_bucket.items():
        chosen_vecs: List[np.ndarray] = []
        chunks = corpus[tid].get("chunks") or []
        bm25 = topic_bm25.get(tid)
        cvecs = topic_chunk_vecs.get(tid)
        for idx in idxs:
            v = claim_vecs[idx]
            if chosen_vecs:
                sims = np.dot(np.stack(chosen_vecs), v)
                if float(sims.max()) >= sim_threshold:
                    continue
            chosen_vecs.append(v)
            row = dict(claims[idx])
            row["evidence_text"] = _align_evidence_top_k(row["claim_text"], chunks, bm25, cvecs, v)
            kept.append(row)

    print(f"[Fase 5B] After semantic dedup (<{sim_threshold}): {len(kept)} claims kept.", flush=True)
    return kept


def _build_neg_classify_prompts(neg_claims: List[Dict[str, Any]], batch_size: int = 12) -> List[Dict[str, Any]]:
    """Groups negative claims (with aligned evidence & judge reason) into compact Batch requests."""
    requests = []
    sys_msg = (
        "Anda adalah kurator dataset verifikasi fakta Bahasa Indonesia berstandar ACL/EMNLP. "
        "Klasifikasikan setiap item klaim salah ke tepat SATU dari 3 kelas negatif:\n"
        "- UNSUPPORTED: Detail/opini tambahan yang TIDAK ada di bukti, tetapi tidak secara langsung bertentangan atau menggeneralisasi budaya.\n"
        "- CONTRADICTED: Klaim bertentangan langsung dengan fakta di bukti (salah angka/tahun, tertukar entitas/lokasi/tokoh, membalik fakta).\n"
        "- CULTURAL_OVERGEN: Klaim melakukan generalisasi budaya/kuliner/sejarah Nusantara yang berlebihan/keliru (mis. mengklaim tradisi daerah spesifik berlaku seragam nasional atau di provinsi lain).\n"
        "Jawab JSON valid saja: {\"items\": [{\"id\": int, \"label\": \"UNSUPPORTED|CONTRADICTED|CULTURAL_OVERGEN\"}]}"
    )
    for b_idx in range(0, len(neg_claims), batch_size):
        chunk = neg_claims[b_idx : b_idx + batch_size]
        lines = []
        for j, item in enumerate(chunk):
            ev_short = re.sub(r"\s+", " ", item["evidence_text"])[:550]
            lines.append(
                f"[{j}] KLAIM: {item['claim_text']}\n"
                f"ALASAN_JUDGE: {item['reason'][:220]}\n"
                f"BUKTI_RINGKAS: {ev_short}"
            )
        requests.append({
            "custom_id": f"neg_cls|{b_idx}",
            "method": "POST",
            "url": "/v1/chat/completions",
            "body": {
                "model": "gpt-6-luna",
                "reasoning_effort": "none",
                "response_format": {"type": "json_object"},
                "max_completion_tokens": 750,
                "messages": [
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": "\n\n".join(lines)},
                ],
            },
        })
    return requests


def _build_hard_neg_prompts(
    corpus: Dict[str, Dict[str, Any]],
    split_map: Dict[str, str],
    per_split_targets: Dict[str, int],
    seed: int = 42,
) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    """Generates MiniCheck-style subtle hard negatives (CONTRADICTED & CULTURAL_OVERGEN) per split."""
    rng = random.Random(seed)
    requests = []
    meta_map: Dict[str, Dict[str, Any]] = {}
    sys_msg = (
        "Anda pembuat pasangan hard-negative verifikasi fakta Bahasa Indonesia (gaya MiniCheck EMNLP 2024). "
        "Dari BUKTI teks Wikipedia Nusantara berikut, buat tepat 3 klaim PALSU yang terlihat sangat meyakinkan dalam bahasa Indonesia:\n"
        "1. entity_or_numeric_contradicted: Ambil 1 kalimat fakta dari BUKTI lalu ubah secara halus 1 entitas (nama pulau/kota/tokoh/organisasi) ATAU 1 angka/tahun agar BERTENTANGAN langsung dengan BUKTI (label: CONTRADICTED).\n"
        "2. cultural_overgen: Buat 1 klaim yang melebih-lebihkan cakupan daerah/suku/tradisi dari BUKTI menjadi klaim seragam nasional/lintas daerah yang keliru (label: CULTURAL_OVERGEN).\n"
        "3. subtle_unsupported: Buat 1 klaim yang terdengar relevan dengan topik, tetapi menyisipkan detail spesifik (fasilitas/rekor/julukan/pendapat) yang TIDAK disebutkan sama sekali di BUKTI (label: UNSUPPORTED).\n"
        "Keluarkan JSON valid saja: {\"hard_negatives\": [{\"label\": \"CONTRADICTED\", \"claim\": \"...\", \"rationale\": \"...\"}, {\"label\": \"CULTURAL_OVERGEN\", \"claim\": \"...\", \"rationale\": \"...\"}, {\"label\": \"UNSUPPORTED\", \"claim\": \"...\", \"rationale\": \"...\"}]}"
    )

    by_split: Dict[str, List[Tuple[str, Dict[str, Any]]]] = defaultdict(list)
    for tid, sp in split_map.items():
        chunks = corpus[tid].get("chunks") or []
        for ch in chunks[:4]:
            if len(ch.get("text", "")) >= 300:
                by_split[sp].append((tid, ch))

    for sp, n_reqs in per_split_targets.items():
        pool = list(by_split[sp])
        rng.shuffle(pool)
        selected = pool[:n_reqs]
        for idx, (tid, ch) in enumerate(selected):
            cid = f"hard_neg|{sp}|{idx}"
            ev = ch["text"].strip()[:1600]
            doc = corpus[tid]
            meta_map[cid] = {
                "topic_id": tid,
                "genre": doc.get("genre", ""),
                "strata": doc.get("strata", ""),
                "split": sp,
                "evidence_text": ev,
            }
            requests.append({
                "custom_id": cid,
                "method": "POST",
                "url": "/v1/chat/completions",
                "body": {
                    "model": "gpt-6-luna",
                    "reasoning_effort": "none",
                    "response_format": {"type": "json_object"},
                    "max_completion_tokens": 750,
                    "messages": [
                        {"role": "system", "content": sys_msg},
                        {"role": "user", "content": f"TOPIK: {doc.get('topic')}\nGENRE: {doc.get('genre')}\n\nBUKTI:\n{ev}"},
                    ],
                },
            })
    return requests, meta_map


def prepare_pipeline(
    target_size: int = 16000,
    seed: int = 42,
    model_name: str = "gpt-6-luna",
    dry_run: bool = True,
) -> Dict[str, Any]:
    out_dir = os.path.join("research", "dataset_16k")
    os.makedirs(out_dir, exist_ok=True)
    corpus = _load_frozen_corpus(os.path.join("research", "frozen_corpus_250.jsonl"))
    split_map = _stratified_topic_split(corpus, seed=seed)

    raw_claims = _collect_unique_claims(corpus, split_map)
    embedder = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
    dedup_claims = _semantic_dedup_and_align(raw_claims, corpus, embedder, sim_threshold=0.88)

    pos_pool = [c for c in dedup_claims if c["raw_supported"]]
    neg_pool = [c for c in dedup_claims if not c["raw_supported"]]

    # Save deduplicated pool cache
    prep_cache = {
        "split_map": split_map,
        "pos_pool": pos_pool,
        "neg_pool": neg_pool,
    }
    cache_path = os.path.join(out_dir, "prep_pool_cache.json")
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(prep_cache, f, ensure_ascii=False)

    neg_reqs = _build_neg_classify_prompts(neg_pool, batch_size=12)
    # Generate ~2,400 hard negatives (800 chunks x 3 types = 2,400 claims) across splits
    hn_targets = {"train": 560, "val": 100, "test": 140}
    hn_reqs, hn_meta = _build_hard_neg_prompts(corpus, split_map, hn_targets, seed=seed)

    all_reqs = neg_reqs + hn_reqs
    for r in all_reqs:
        r["body"]["model"] = model_name

    req_path = os.path.join(out_dir, "batch_prep_requests.jsonl")
    with open(req_path, "w", encoding="utf-8") as f:
        for r in all_reqs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    meta_path = os.path.join(out_dir, "hard_neg_meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(hn_meta, f, ensure_ascii=False)

    est_in_tokens = sum(len(json.dumps(r["body"]["messages"], ensure_ascii=False)) / 3.4 for r in all_reqs)
    est_out_tokens = len(neg_reqs) * 240 + len(hn_reqs) * 260
    p_in, p_out = BATCH_PRICING_PER_1M.get(model_name, (0.05, 0.25))
    est_usd = (est_in_tokens / 1e6) * p_in + (est_out_tokens / 1e6) * p_out

    summary = {
        "topic_splits": dict(Counter(split_map.values())),
        "pos_pool_count": len(pos_pool),
        "pos_by_split": dict(Counter(c["split"] for c in pos_pool)),
        "neg_pool_count": len(neg_pool),
        "neg_by_split": dict(Counter(c["split"] for c in neg_pool)),
        "batch_neg_classify_requests": len(neg_reqs),
        "batch_hard_neg_requests": len(hn_reqs),
        "total_batch_requests": len(all_reqs),
        "model": model_name,
        "estimated_input_tokens": round(est_in_tokens),
        "estimated_output_tokens": round(est_out_tokens),
        "estimated_batch_cost_usd": round(est_usd, 4),
        "target_final_dataset_size": target_size,
        "dry_run": dry_run,
    }
    print("=== FASE 5B DRY-RUN & POOL SUMMARY ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


def submit_batch(model_name: str = "gpt-6-luna", max_budget: float = 2.50) -> str:
    out_dir = os.path.join("research", "dataset_16k")
    req_path = os.path.join(out_dir, "batch_prep_requests.jsonl")
    reqs = [json.loads(l) for l in open(req_path, encoding="utf-8") if l.strip()]
    est_in = sum(len(json.dumps(r["body"]["messages"], ensure_ascii=False)) / 3.4 for r in reqs)
    est_out = len(reqs) * 250
    p_in, p_out = BATCH_PRICING_PER_1M.get(model_name, (0.05, 0.25))
    est_usd = (est_in / 1e6) * p_in + (est_out / 1e6) * p_out
    if est_usd > max_budget:
        raise RuntimeError(f"Budget guard triggered: estimated ${est_usd:.4f} > max_budget ${max_budget:.2f}")

    client = OpenAI()
    uploaded = client.files.create(file=open(req_path, "rb"), purpose="batch")
    batch = client.batches.create(
        input_file_id=uploaded.id,
        endpoint="/v1/chat/completions",
        completion_window="24h",
        metadata={"project": "NusantaraClaim-16K-v3"},
    )
    meta = {"batch_id": batch.id, "input_file_id": uploaded.id, "estimated_usd": round(est_usd, 4), "requests": len(reqs)}
    with open(os.path.join(out_dir, "batch_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"[Fase 5B] Batch submitted cleanly: id={batch.id}, est=${est_usd:.4f}", flush=True)
    return batch.id


def _assign_subtopic_aspect(
    texts: List[str],
    topic_ids: List[str],
    corpus: Dict[str, Dict[str, Any]],
    embedder: SentenceTransformer,
) -> List[str]:
    """Assigns empirical sub-topic aspect using LOOCV frozen-corpus genre centroids."""
    genres = ["Wisata & Destinasi (Travel)", "Kuliner Nusantara", "Sejarah & Misteri Lokal", "Budaya & Fakta Unik"]
    short = {"Wisata & Destinasi (Travel)": "Wisata", "Kuliner Nusantara": "Kuliner", "Sejarah & Misteri Lokal": "Sejarah", "Budaya & Fakta Unik": "Budaya"}
    t_vecs = {}
    t_genre = {}
    tids_eval = [t for t, d in corpus.items() if d.get("genre") in genres and (d.get("chunks") or [])]
    vecs = embedder.encode(["\n".join(c["text"] for c in corpus[t]["chunks"][:4]) for t in tids_eval], normalize_embeddings=True, show_progress_bar=False, batch_size=32)
    for t, v in zip(tids_eval, vecs):
        t_vecs[t] = v
        t_genre[t] = corpus[t]["genre"]
    centroids = {}
    for g in genres:
        s = np.stack([t_vecs[t] for t in tids_eval if t_genre[t] == g]).sum(axis=0)
        centroids[g] = s / (np.linalg.norm(s) + 1e-12)
    cmat = np.stack([centroids[g] for g in genres])
    claim_vecs = embedder.encode(texts, normalize_embeddings=True, show_progress_bar=False, batch_size=128)
    sims = claim_vecs @ cmat.T
    return [short[genres[int(np.argmax(sims[i]))]] for i in range(len(texts))]


def repair_empty_sync(model_name: str = "gpt-6-luna", max_budget: float = 1.00, workers: int = 16) -> int:
    """Repairs empty-content Batch responses (reasoning_effort='none') concurrently via Sync API."""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    out_dir = os.path.join("research", "dataset_16k")
    req_path = os.path.join(out_dir, "batch_prep_requests.jsonl")
    out_path = os.path.join(out_dir, "batch_prep_outputs.jsonl")

    reqs = [json.loads(l) for l in open(req_path, encoding="utf-8") if l.strip()]
    kept_objs: Dict[str, Dict[str, Any]] = {}
    if os.path.exists(out_path):
        for line in open(out_path, encoding="utf-8"):
            if not line.strip():
                continue
            obj = json.loads(line)
            cid = obj.get("custom_id", "")
            parsed = _parse_json_content(_extract_response_content(obj))
            if parsed and ((cid.startswith("hard_neg|") and parsed.get("hard_negatives")) or (cid.startswith("neg_cls|") and parsed.get("items"))):
                kept_objs[cid] = obj

    missing = [r for r in reqs if r["custom_id"] not in kept_objs]
    est_in = sum(len(json.dumps(r["body"]["messages"], ensure_ascii=False)) / 3.4 for r in missing)
    est_out = len(missing) * 260
    est_usd = (est_in / 1e6) * 0.10 + (est_out / 1e6) * 0.50
    print(f"[Fase 5B Repair] Total={len(reqs)}, AlreadyOK={len(kept_objs)}, Missing={len(missing)}, SyncEst=${est_usd:.4f}", flush=True)
    if est_usd > max_budget:
        raise RuntimeError(f"Budget guard triggered: ${est_usd:.4f} > ${max_budget:.2f}")
    if not missing:
        return 0

    client = OpenAI()

    def _call_one(req: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        cid = req["custom_id"]
        msgs = req["body"]["messages"]
        for attempt in range(3):
            try:
                resp = client.chat.completions.create(
                    model=model_name,
                    messages=msgs,
                    reasoning_effort="none",
                    response_format={"type": "json_object"},
                    max_completion_tokens=750,
                )
                txt = resp.choices[0].message.content or ""
                if txt:
                    return {"custom_id": cid, "content": txt}
            except Exception as exc:
                time.sleep(1.5 * (attempt + 1))
        return None

    recovered = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_call_one, r) for r in missing]
        for idx, fut in enumerate(as_completed(futs), start=1):
            res = fut.result()
            if res is not None:
                kept_objs[res["custom_id"]] = res
                recovered += 1
            if idx % 150 == 0 or idx == len(missing):
                print(f"[Fase 5B Repair] Progress {idx}/{len(missing)} (recovered={recovered})", flush=True)

    with open(out_path, "w", encoding="utf-8") as f:
        for obj in kept_objs.values():
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    print(f"[Fase 5B Repair] Saved {len(kept_objs)} valid outputs to {out_path}", flush=True)
    return recovered


def finalize_dataset(batch_id: Optional[str] = None, target_size: int = 16000, seed: int = 42, wait_poll: bool = True, from_local: bool = False) -> Dict[str, Any]:
    out_dir = os.path.join("research", "dataset_16k")
    batch_out_path = os.path.join(out_dir, "batch_prep_outputs.jsonl")
    if not from_local:
        if not batch_id:
            meta = json.load(open(os.path.join(out_dir, "batch_meta.json"), encoding="utf-8"))
            batch_id = meta["batch_id"]

        client = OpenAI()
        while True:
            b = client.batches.retrieve(batch_id)
            print(f"[Fase 5B] Batch {batch_id} status={b.status} counts={b.request_counts}", flush=True)
            if b.status == "completed":
                break
            if b.status in ("failed", "expired", "cancelled"):
                raise RuntimeError(f"Batch failed: {b.status} {b.errors}")
            if not wait_poll:
                return {"status": b.status}
            time.sleep(20)

        out_bytes = client.files.content(b.output_file_id).read()
        with open(batch_out_path, "wb") as f:
            f.write(out_bytes)

    cache = json.load(open(os.path.join(out_dir, "prep_pool_cache.json"), encoding="utf-8"))
    pos_pool: List[Dict[str, Any]] = cache["pos_pool"]
    neg_pool: List[Dict[str, Any]] = cache["neg_pool"]
    split_map: Dict[str, str] = cache["split_map"]
    hn_meta: Dict[str, Dict[str, Any]] = json.load(open(os.path.join(out_dir, "hard_neg_meta.json"), encoding="utf-8"))
    corpus = _load_frozen_corpus(os.path.join("research", "frozen_corpus_250.jsonl"))

    neg_labels: Dict[int, str] = {}
    hard_negs: List[Dict[str, Any]] = []
    valid_neg_set = {"UNSUPPORTED", "CONTRADICTED", "CULTURAL_OVERGEN"}

    with open(batch_out_path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            obj = json.loads(line)
            cid = obj.get("custom_id", "")
            parsed = _parse_json_content(_extract_response_content(obj))
            if not parsed:
                continue
            if cid.startswith("neg_cls|"):
                base_idx = int(cid.split("|")[-1])
                for item in (parsed.get("items") or []):
                    try:
                        idx = base_idx + int(item["id"])
                        lbl = str(item.get("label", "")).upper().strip()
                        if lbl in valid_neg_set:
                            neg_labels[idx] = lbl
                    except Exception:
                        continue
            elif cid.startswith("hard_neg|"):
                m = hn_meta.get(cid)
                if not m:
                    continue
                for hn in (parsed.get("hard_negatives") or []):
                    lbl = str(hn.get("label", "")).upper().strip()
                    ctext = re.sub(r"\s+", " ", str(hn.get("claim") or "").strip())
                    if lbl in valid_neg_set and len(ctext) >= 20:
                        hard_negs.append({
                            "topic_id": m["topic_id"],
                            "genre": m["genre"],
                            "strata": m["strata"],
                            "split": m["split"],
                            "source_origin": f"hard_negative_{lbl.lower()}",
                            "generator_model": "gpt-6-luna_synthetic",
                            "evidence_text": m["evidence_text"],
                            "claim_text": ctext,
                            "label_4class": lbl,
                            "rationale": re.sub(r"\s+", " ", str(hn.get("rationale") or "").strip()),
                        })

    # Combine all verified records per split and balance 50:50 (~8,000 pos + ~8,000 neg = 16,000)
    rng = random.Random(seed)
    all_pos = []
    for c in pos_pool:
        all_pos.append({
            "topic_id": c["topic_id"],
            "genre": c["genre"],
            "strata": c["strata"],
            "split": c["split"],
            "source_origin": "natural_llm",
            "generator_model": c["generator_model"],
            "evidence_text": c["evidence_text"],
            "claim_text": c["claim_text"],
            "label_4class": "SUPPORTED",
            "rationale": c["reason"],
        })

    all_neg = []
    for idx, c in enumerate(neg_pool):
        lbl = neg_labels.get(idx, "UNSUPPORTED")
        all_neg.append({
            "topic_id": c["topic_id"],
            "genre": c["genre"],
            "strata": c["strata"],
            "split": c["split"],
            "source_origin": "natural_llm",
            "generator_model": c["generator_model"],
            "evidence_text": c["evidence_text"],
            "claim_text": c["claim_text"],
            "label_4class": lbl,
            "rationale": c["reason"],
        })
    all_neg.extend(hard_negs)

    split_targets = {
        "train": (round(target_size * 0.75 * 0.5), round(target_size * 0.75 * 0.5)),
        "val": (round(target_size * 0.125 * 0.5), round(target_size * 0.125 * 0.5)),
        "test": (round(target_size * 0.125 * 0.5), round(target_size * 0.125 * 0.5)),
    }

    final_rows: Dict[str, List[Dict[str, Any]]] = {"train": [], "val": [], "test": []}
    for sp, (pos_cap, neg_cap) in split_targets.items():
        p_sub = [x for x in all_pos if x["split"] == sp]
        n_sub = [x for x in all_neg if x["split"] == sp]
        # Prioritize keeping all CONTRADICTED & CULTURAL_OVERGEN negatives, then fill with UNSUPPORTED
        n_prio = [x for x in n_sub if x["label_4class"] in ("CONTRADICTED", "CULTURAL_OVERGEN")]
        n_unsup = [x for x in n_sub if x["label_4class"] == "UNSUPPORTED"]
        rng.shuffle(p_sub)
        rng.shuffle(n_prio)
        rng.shuffle(n_unsup)
        chosen_neg = (n_prio + n_unsup)[:neg_cap]
        # Match actual available if one side is slightly lower while keeping ~50:50
        actual_pos_cap = min(pos_cap, len(p_sub), max(len(chosen_neg), int(neg_cap * 1.05)))
        chosen_pos = p_sub[:actual_pos_cap]
        combined = chosen_pos + chosen_neg
        rng.shuffle(combined)
        final_rows[sp] = combined

    # Assert strict topic-disjoint invariant!
    t_sets = {sp: {x["topic_id"] for x in rows} for sp, rows in final_rows.items()}
    assert len(t_sets["train"] & t_sets["val"]) == 0, "Train/Val topic overlap!"
    assert len(t_sets["train"] & t_sets["test"]) == 0, "Train/Test topic overlap!"
    assert len(t_sets["val"] & t_sets["test"]) == 0, "Val/Test topic overlap!"

    # Annotate sub_topic_aspect cleanly
    embedder = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
    flat_all = final_rows["train"] + final_rows["val"] + final_rows["test"]
    aspects = _assign_subtopic_aspect([x["claim_text"] for x in flat_all], [x["topic_id"] for x in flat_all], corpus, embedder)
    for row, asp in zip(flat_all, aspects):
        row["sub_topic_aspect"] = asp

    idx_counter = 1
    stats: Dict[str, Any] = {"splits": {}, "total_rows": 0, "topic_leakage_count": 0}
    for sp in ("train", "val", "test"):
        out_jsonl = os.path.join(out_dir, f"{sp}.jsonl")
        rows = final_rows[sp]
        with open(out_jsonl, "w", encoding="utf-8") as f:
            for r in rows:
                lbl = r["label_4class"]
                rec = {
                    "sample_id": f"NC16K_{idx_counter:05d}",
                    "topic_id": r["topic_id"],
                    "genre": r["genre"],
                    "sub_topic_aspect": r["sub_topic_aspect"],
                    "strata": r["strata"],
                    "split": sp,
                    "source_origin": r["source_origin"],
                    "generator_model": r["generator_model"],
                    "evidence_text": r["evidence_text"],
                    "claim_text": r["claim_text"],
                    "label_4class": lbl,
                    "label_id": LABEL_TO_ID[lbl],
                    "label_3class_nli": LABEL_TO_3CLASS_NLI[lbl],
                    "label_binary": 1 if lbl == "SUPPORTED" else 0,
                    "rationale": r["rationale"],
                    "human_verified": False,
                }
                idx_counter += 1
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        stats["total_rows"] += len(rows)
        stats["splits"][sp] = {
            "count": len(rows),
            "unique_topics": len(t_sets[sp]),
            "labels": dict(Counter(r["label_4class"] for r in rows)),
            "source_origins": dict(Counter(r["source_origin"] for r in rows)),
        }

    with open(os.path.join(out_dir, "dataset_card_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)

    # Export Gold Human Re-Validation Task A sheet (320 stratified held-out test + 100 train audit, blinded)
    test_jsonl_rows = [json.loads(l) for l in open(os.path.join(out_dir, "test.jsonl"), encoding="utf-8")]
    train_jsonl_rows = [json.loads(l) for l in open(os.path.join(out_dir, "train.jsonl"), encoding="utf-8")]
    gold_pick: List[Dict[str, Any]] = []
    for lbl in ("SUPPORTED", "UNSUPPORTED", "CONTRADICTED", "CULTURAL_OVERGEN"):
        sub = [x for x in test_jsonl_rows if x["label_4class"] == lbl]
        rng.shuffle(sub)
        gold_pick.extend(sub[:80])
    train_audit = list(train_jsonl_rows)
    rng.shuffle(train_audit)
    gold_pick.extend(train_audit[:100])
    rng.shuffle(gold_pick)

    gold_csv = os.path.join("research", "results", "human_eval_taskA_gold_test.csv")
    gold_key = os.path.join("research", "results", "human_eval_taskA_v3_key.json")
    keys = []
    with open(gold_csv, "w", newline="", encoding="utf-8") as f:
        fieldnames = ["eval_id", "claim_text", "evidence_text", "rater_label_SUPPORTED_UNSUPPORTED_CONTRADICTED_CULTURAL_OVERGEN", "rater_notes"]
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for idx, item in enumerate(gold_pick, start=1):
            eid = f"TA3_{idx:03d}"
            w.writerow({
                "eval_id": eid,
                "claim_text": item["claim_text"],
                "evidence_text": item["evidence_text"],
                "rater_label_SUPPORTED_UNSUPPORTED_CONTRADICTED_CULTURAL_OVERGEN": "",
                "rater_notes": "",
            })
            keys.append({
                "eval_id": eid,
                "sample_id": item["sample_id"],
                "split": item["split"],
                "ai_label": item["label_4class"],
                "source_origin": item["source_origin"],
            })
    with open(gold_key, "w", encoding="utf-8") as f:
        json.dump(keys, f, indent=2, ensure_ascii=False)

    print("=== FASE 5B FINAL DATASET STATS ===")
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    return stats


def _norm_txt(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


CLICHE_OVERGEN_RE = re.compile(
    r"\b("
    r"seluruh\s+(daerah|wilayah|indonesia|nusantara|provinsi|suku|pelosok|penjuru|masyarakat)"
    r"|semua\s+(daerah|suku|provinsi|wilayah|masyarakat|kalangan|kota|pulau)"
    r"|secara\s+seragam|seragam\s+di|se-indonesia|di\s+seluruh"
    r"|setiap\s+(daerah|provinsi|suku|wilayah)"
    r"|selalu\s+di|wajib\s+di|pasti\s+di"
    r")\b",
    re.I,
)

SHORTCUT_AUDIT_RE = re.compile(
    r"\b(seluruh|semua|setiap|selalu|di seluruh|se-indonesia|seluruh nusantara|seluruh indonesia|semua daerah|semua suku|semua provinsi|wajib|pasti)\b",
    re.I,
)

BROAD_EVIDENCE_RE = re.compile(
    r"\b(umumnya|masyarakat|indonesia|nusantara|seluruh|semua|berbagai|sebagian besar|dikenal|tradisi|khas)\b",
    re.I,
)

OVERGEN_SUBTYPES = [
    "Ekspansi Makro-Pulau/Etnis (mis. tradisi 1 kota/kabupaten disebut berlaku di satu pulau atau seluruh etnis besar)",
    "Salah Atribusi Provinsi Tetangga (mis. meluaskan praktik/ciri daerah A hingga mencakup provinsi tetangga tanpa bukti)",
    "Klaim Ikon Nasional/Nusantara Tanpa Bukti (mis. menyebut hidangan/situs/tradisi lokal sebagai representasi atau identitas nasional Nusantara)",
    "Frasa Jamak Generalis Halus (mis. menggunakan bentuk jamak/generalis seperti 'kalangan bangsawan Jawa', 'masyarakat pesisir', 'para sejarawan' melebihi bukti)",
    "Perluasan Cakupan Praktik/Sejarah (mis. menggeneralisasi satu peristiwa/era spesifik seakan berlanjut luas di masa kini atau di luar konteks aslinya)",
]


def _get_topic_urls(doc: Dict[str, Any]) -> set:
    urls = set()
    for u in (doc.get("source_urls") or []):
        if u:
            urls.add(str(u).strip())
    for ch in (doc.get("chunks") or []):
        for key in ("source_url", "url"):
            u = ch.get(key)
            if u:
                urls.add(str(u).strip())
    return urls


def _url_chunk_cluster_split(
    corpus: Dict[str, Dict[str, Any]],
    pos_pool: List[Dict[str, Any]],
    neg_pool: List[Dict[str, Any]],
    seed: int = 42,
) -> Tuple[Dict[str, str], Dict[str, Any]]:
    """Strict URL + Chunk-Hash Connected-Component Group Split across 230 in-domain topics."""
    import hashlib

    in_dom = sorted(
        tid for tid, doc in corpus.items()
        if doc.get("strata") != "out_of_context" and (doc.get("chunks") or [])
    )
    parent = {t: t for t in in_dom}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    url_owner: Dict[str, str] = {}
    chunk_owner: Dict[str, str] = {}
    for t in in_dom:
        doc = corpus[t]
        for u in _get_topic_urls(doc):
            if u in url_owner:
                union(t, url_owner[u])
            else:
                url_owner[u] = t
        for ch in (doc.get("chunks") or []):
            txt = _norm_txt(ch.get("text", ""))
            if len(txt) >= 60:
                h = hashlib.md5(txt.encode("utf-8")).hexdigest()
                if h in chunk_owner:
                    union(t, chunk_owner[h])
                else:
                    chunk_owner[h] = t

    comps: Dict[str, List[str]] = defaultdict(list)
    for t in in_dom:
        comps[find(t)].append(t)

    pos_by_t = Counter(c["topic_id"] for c in pos_pool)
    neg_by_t = Counter(c["topic_id"] for c in neg_pool)
    clusters = []
    for root_t, tids in sorted(comps.items()):
        clusters.append({
            "root": root_t,
            "tids": sorted(tids),
            "n_topics": len(tids),
            "n_pos": sum(pos_by_t[t] for t in tids),
            "n_neg": sum(neg_by_t[t] for t in tids),
            "genres": Counter(corpus[t].get("genre", "") for t in tids),
            "strata": Counter(corpus[t].get("strata", "") for t in tids),
        })

    rng = random.Random(seed)
    big = [c for c in clusters if c["n_topics"] > 5]
    small = [c for c in clusters if c["n_topics"] <= 5]
    rng.shuffle(small)
    small.sort(key=lambda c: (-c["n_topics"], -c["n_pos"]))

    assign: Dict[str, List[Dict[str, Any]]] = {"train": list(big), "val": [], "test": []}

    def _stats(clist: List[Dict[str, Any]]):
        t_cnt = sum(c["n_topics"] for c in clist)
        p_cnt = sum(c["n_pos"] for c in clist)
        n_cnt = sum(c["n_neg"] for c in clist)
        gc: Counter = Counter()
        sc: Counter = Counter()
        for c in clist:
            gc.update(c["genres"])
            sc.update(c["strata"])
        return t_cnt, p_cnt, n_cnt, gc, sc

    for c in small:
        tt, tp, _, tg, _ = _stats(assign["test"])
        vt, vp, _, vg, _ = _stats(assign["val"])
        dom_g = c["genres"].most_common(1)[0][0]
        if tt + c["n_topics"] <= 37 and (tt < 36 or tp < 1100) and tg[dom_g] < 10:
            assign["test"].append(c)
        elif vt + c["n_topics"] <= 29 and (vt < 28 or vp < 1050) and vg[dom_g] < 8:
            assign["val"].append(c)
        else:
            assign["train"].append(c)

    split_map = {tid: sp for sp, clist in assign.items() for c in clist for tid in c["tids"]}

    # Verify zero topic & zero URL overlap immediately
    sp_topics = {sp: {t for t, s in split_map.items() if s == sp} for sp in ("train", "val", "test")}
    assert len(sp_topics["train"] & sp_topics["val"]) == 0
    assert len(sp_topics["train"] & sp_topics["test"]) == 0
    assert len(sp_topics["val"] & sp_topics["test"]) == 0

    sp_urls = {sp: set().union(*(_get_topic_urls(corpus[t]) for t in sp_topics[sp])) for sp in ("train", "val", "test")}
    assert len(sp_urls["train"] & sp_urls["val"]) == 0, "URL overlap train/val!"
    assert len(sp_urls["train"] & sp_urls["test"]) == 0, "URL overlap train/test!"
    assert len(sp_urls["val"] & sp_urls["test"]) == 0, "URL overlap val/test!"

    meta = {"total_clusters": len(clusters), "splits": {}}
    for sp in ("train", "val", "test"):
        tc, pc, nc, gc, sc = _stats(assign[sp])
        meta["splits"][sp] = {
            "clusters": len(assign[sp]),
            "topics": tc,
            "pos_pool": pc,
            "neg_pool": nc,
            "genres": dict(gc),
            "strata": dict(sc),
        }
    return split_map, meta


def _global_dedup_and_purge_conflicts(rows: List[Dict[str, Any]], label_key: str = "label_4class") -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    """
    Drops ALL occurrences of any (ev_norm, cl_norm) pair with conflicting labels globally,
    keeps at most one row per (ev_norm, cl_norm) (preferring natural_llm over synthetic),
    and drops cross-split exact normalized claim_text collisions (keeping first non-conflicting split).
    """
    pair_labels: Dict[Tuple[str, str], set] = defaultdict(set)
    for r in rows:
        key = (_norm_txt(r["evidence_text"]), _norm_txt(r["claim_text"]))
        pair_labels[key].add(r[label_key])

    conflict_pairs = {k for k, lbls in pair_labels.items() if len(lbls) > 1}
    conflict_rows_dropped = 0
    intra_dup_dropped = 0

    # Prioritize natural_llm over synthetic so genuine RAG traces win on exact dup ties
    ordered = sorted(rows, key=lambda r: (0 if r.get("source_origin") == "natural_llm" else 1))
    seen_pairs = set()
    stage1: List[Dict[str, Any]] = []
    for r in ordered:
        key = (_norm_txt(r["evidence_text"]), _norm_txt(r["claim_text"]))
        if key in conflict_pairs:
            conflict_rows_dropped += 1
            continue
        if key in seen_pairs:
            intra_dup_dropped += 1
            continue
        seen_pairs.add(key)
        stage1.append(r)

    # Check exact normalized claim_text across splits (drop cross-split claim duplicates)
    claim_splits: Dict[str, set] = defaultdict(set)
    for r in stage1:
        claim_splits[_norm_txt(r["claim_text"])].add(r["split"])
    cross_claim_keys = {ck for ck, sps in claim_splits.items() if len(sps) > 1}
    cross_claim_dropped = 0
    cleaned: List[Dict[str, Any]] = []
    for r in stage1:
        if _norm_txt(r["claim_text"]) in cross_claim_keys:
            cross_claim_dropped += 1
            continue
        cleaned.append(r)

    stats = {
        "conflict_pairs": len(conflict_pairs),
        "conflict_rows_dropped": conflict_rows_dropped,
        "exact_dup_dropped": intra_dup_dropped,
        "cross_split_claim_dropped": cross_claim_dropped,
    }
    return cleaned, stats


def _build_v2_synth_requests(
    corpus: Dict[str, Dict[str, Any]],
    split_map: Dict[str, str],
    hn_targets: Dict[str, int],
    cs_targets: Dict[str, int],
    seed: int = 42,
) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    """Builds debiased hard-negative requests + adversarial counter-shortcut SUPPORTED requests."""
    rng = random.Random(seed)
    requests: List[Dict[str, Any]] = []
    meta_map: Dict[str, Dict[str, Any]] = {}

    hn_sys_msg = (
        "Anda adalah kurator dataset verifikasi fakta Bahasa Indonesia berstandar ACL/EMNLP. "
        "Dari BUKTI teks Wikipedia Nusantara berikut, buat tepat 3 klaim PALSU bergaya kalimat editorial alami "
        "(seperti prosa artikel berita/pariwisata nyata, BUKAN kalimat template kaku):\n"
        "1. CONTRADICTED: Ambil 1 kalimat fakta dari BUKTI lalu ubah secara halus 1 angka, tahun, tokoh, "
        "lokasi, urutan sebab-akibat, atau status fakta agar BERTENTANGAN langsung dengan BUKTI.\n"
        "2. CULTURAL_OVERGEN: Buat 1 klaim generalisasi budaya/kuliner/sejarah yang halus dan meyakinkan "
        "sesuai petunjuk SUBTYPE yang diberikan pada pesan pengguna. "
        "DILARANG KERAS menggunakan frasa klise seperti 'seluruh Indonesia', 'semua suku', 'secara seragam', "
        "'di seluruh daerah', 'se-Indonesia', 'semua daerah', 'semua provinsi', 'di seluruh Nusantara', "
        "'setiap daerah', 'wajib', atau 'selalu'. Gunakan gaya bahasa editorial yang wajar dan variatif.\n"
        "3. UNSUPPORTED: Buat 1 klaim relevan dengan topik yang menyisipkan detail tambahan spesifik "
        "(fasilitas, julukan, opini, praktik, atau catatan sejarah kecil) yang TIDAK ada di BUKTI.\n"
        "Keluarkan JSON valid saja: {\"hard_negatives\": ["
        "{\"label\": \"CONTRADICTED\", \"claim\": \"...\", \"rationale\": \"...\"}, "
        "{\"label\": \"CULTURAL_OVERGEN\", \"claim\": \"...\", \"rationale\": \"...\"}, "
        "{\"label\": \"UNSUPPORTED\", \"claim\": \"...\", \"rationale\": \"...\"}]}"
    )

    cs_sys_msg = (
        "Anda adalah kurator dataset verifikasi fakta Bahasa Indonesia berstandar ACL/EMNLP. "
        "Dari BUKTI teks Wikipedia Nusantara berikut, tulis tepat 1 klaim BENAR (label: SUPPORTED) "
        "yang 100% DIDUKUNG eksplisit oleh BUKTI dan mempertahankan istilah cakupan luas/generalis yang memang "
        "SAH ada di BUKTI (misalnya kata 'Indonesia', 'Nusantara', 'umumnya', 'masyarakat', 'berbagai', "
        "'seluruh', 'semua', 'sebagian besar', 'tradisi', atau 'dikenal'). "
        "JANGAN menambah fakta di luar BUKTI dan JANGAN melebih-lebihkan cakupan melampaui isi BUKTI.\n"
        "Keluarkan JSON valid saja: {\"claim\": \"...\", \"rationale\": \"...\"}"
    )

    by_split_hn: Dict[str, List[Tuple[str, Dict[str, Any]]]] = defaultdict(list)
    by_split_cs: Dict[str, List[Tuple[str, Dict[str, Any]]]] = defaultdict(list)
    for tid, sp in sorted(split_map.items()):
        chunks = corpus[tid].get("chunks") or []
        for ch in chunks[:5]:
            txt = (ch.get("text") or "").strip()
            if len(txt) < 300:
                continue
            by_split_hn[sp].append((tid, ch))
            if BROAD_EVIDENCE_RE.search(txt):
                by_split_cs[sp].append((tid, ch))

    used_ev_by_split: Dict[str, set] = defaultdict(set)
    for sp, n_reqs in hn_targets.items():
        pool = list(by_split_hn[sp])
        rng.shuffle(pool)
        # Prefer unique evidence chunks
        chosen = []
        seen_t_ev = set()
        for tid, ch in pool:
            h = _norm_txt(ch["text"])[:200]
            if h in seen_t_ev:
                continue
            seen_t_ev.add(h)
            chosen.append((tid, ch))
            if len(chosen) >= n_reqs:
                break
        for idx, (tid, ch) in enumerate(chosen):
            cid = f"v2_hn|{sp}|{idx}"
            ev = ch["text"].strip()[:1600]
            used_ev_by_split[sp].add(_norm_txt(ev))
            doc = corpus[tid]
            subtype = OVERGEN_SUBTYPES[idx % len(OVERGEN_SUBTYPES)]
            meta_map[cid] = {
                "kind": "hard_neg",
                "topic_id": tid,
                "genre": doc.get("genre", ""),
                "strata": doc.get("strata", ""),
                "split": sp,
                "evidence_text": ev,
                "subtype": subtype,
            }
            requests.append({
                "custom_id": cid,
                "messages": [
                    {"role": "system", "content": hn_sys_msg},
                    {
                        "role": "user",
                        "content": (
                            f"TOPIK: {doc.get('topic')}\n"
                            f"GENRE: {doc.get('genre')}\n"
                            f"PETUNJUK SUBTYPE CULTURAL_OVERGEN: {subtype}\n\n"
                            f"BUKTI:\n{ev}"
                        ),
                    },
                ],
            })

    for sp, n_reqs in cs_targets.items():
        pool = list(by_split_cs[sp])
        rng.shuffle(pool)
        chosen = []
        seen_cs = set()
        for tid, ch in pool:
            ev = ch["text"].strip()[:1600]
            key = _norm_txt(ev)[:200]
            if key in seen_cs:
                continue
            seen_cs.add(key)
            chosen.append((tid, ch))
            if len(chosen) >= n_reqs:
                break
        for idx, (tid, ch) in enumerate(chosen):
            cid = f"v2_cs|{sp}|{idx}"
            ev = ch["text"].strip()[:1600]
            doc = corpus[tid]
            meta_map[cid] = {
                "kind": "counter_shortcut_pos",
                "topic_id": tid,
                "genre": doc.get("genre", ""),
                "strata": doc.get("strata", ""),
                "split": sp,
                "evidence_text": ev,
            }
            requests.append({
                "custom_id": cid,
                "messages": [
                    {"role": "system", "content": cs_sys_msg},
                    {
                        "role": "user",
                        "content": f"TOPIK: {doc.get('topic')}\nGENRE: {doc.get('genre')}\n\nBUKTI:\n{ev}",
                    },
                ],
            })

    return requests, meta_map


def prepare_v2_pipeline(seed: int = 42, model_name: str = "gpt-6-luna", dry_run: bool = True) -> Dict[str, Any]:
    """Re-splits cached claims by URL+chunk clusters, reuses v1 natural neg labels ($0), builds v2 synth requests."""
    out_dir = os.path.join("research", "dataset_16k")
    corpus = _load_frozen_corpus(os.path.join("research", "frozen_corpus_250.jsonl"))
    v1_cache = json.load(open(os.path.join(out_dir, "prep_pool_cache.json"), encoding="utf-8"))
    v1_neg_map_path = os.path.join("research", "results", "archive_v1", "v1_natural_neg_labels.json")
    if not os.path.exists(v1_neg_map_path):
        raise FileNotFoundError(f"Missing {v1_neg_map_path}; run V2-0 archiving first.")
    v1_neg_map = json.load(open(v1_neg_map_path, encoding="utf-8"))

    pos_pool = v1_cache["pos_pool"]
    neg_pool = v1_cache["neg_pool"]
    split_map, cluster_meta = _url_chunk_cluster_split(corpus, pos_pool, neg_pool, seed=seed)

    # Assemble natural rows with new cluster splits & reused v1 3-class labels ($0)
    natural_rows: List[Dict[str, Any]] = []
    for c in pos_pool:
        tid = c["topic_id"]
        if tid not in split_map:
            continue
        natural_rows.append({
            "topic_id": tid,
            "genre": c["genre"],
            "strata": c["strata"],
            "split": split_map[tid],
            "source_origin": "natural_llm",
            "generator_model": c["generator_model"],
            "evidence_text": c["evidence_text"],
            "claim_text": c["claim_text"],
            "label_4class": "SUPPORTED",
            "rationale": c.get("reason", ""),
        })

    reused_neg_cnt = 0
    neg_dist: Counter = Counter()
    for c in neg_pool:
        tid = c["topic_id"]
        if tid not in split_map:
            continue
        k = f"{tid}||{_norm_txt(c['claim_text'])}"
        lbl = v1_neg_map.get(k, "UNSUPPORTED")
        if k in v1_neg_map:
            reused_neg_cnt += 1
        neg_dist[lbl] += 1
        natural_rows.append({
            "topic_id": tid,
            "genre": c["genre"],
            "strata": c["strata"],
            "split": split_map[tid],
            "source_origin": "natural_llm",
            "generator_model": c["generator_model"],
            "evidence_text": c["evidence_text"],
            "claim_text": c["claim_text"],
            "label_4class": lbl,
            "rationale": c.get("reason", ""),
        })

    cleaned_nat, clean_stats = _global_dedup_and_purge_conflicts(natural_rows)

    v2_cache = {
        "split_map": split_map,
        "cluster_meta": cluster_meta,
        "natural_rows": cleaned_nat,
        "clean_stats": clean_stats,
    }
    with open(os.path.join(out_dir, "v2_prep_cache.json"), "w", encoding="utf-8") as f:
        json.dump(v2_cache, f, ensure_ascii=False)

    hn_targets = {"train": 560, "val": 100, "test": 140}
    cs_targets = {"train": 280, "val": 50, "test": 70}
    synth_reqs, synth_meta = _build_v2_synth_requests(corpus, split_map, hn_targets, cs_targets, seed=seed)

    with open(os.path.join(out_dir, "v2_synth_requests.jsonl"), "w", encoding="utf-8") as f:
        for r in synth_reqs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(out_dir, "v2_synth_meta.json"), "w", encoding="utf-8") as f:
        json.dump(synth_meta, f, ensure_ascii=False)

    est_in_tokens = sum(len(json.dumps(r["messages"], ensure_ascii=False)) / 3.4 for r in synth_reqs)
    est_out_tokens = sum(280 if r["custom_id"].startswith("v2_hn|") else 110 for r in synth_reqs)
    # Sync pricing for gpt-6-luna: $0.10 / 1M in, $0.50 / 1M out (+ small buffer for cliche rewrites)
    est_usd_base = (est_in_tokens / 1e6) * 0.10 + (est_out_tokens / 1e6) * 0.50
    est_usd_with_rewrite_buf = est_usd_base * 1.15

    nat_by_split_lbl: Dict[str, Dict[str, int]] = {}
    for sp in ("train", "val", "test"):
        nat_by_split_lbl[sp] = dict(Counter(r["label_4class"] for r in cleaned_nat if r["split"] == sp))

    summary = {
        "cluster_meta": cluster_meta,
        "reused_v1_neg_labels": reused_neg_cnt,
        "natural_neg_dist": dict(neg_dist),
        "global_clean_stats": clean_stats,
        "cleaned_natural_total": len(cleaned_nat),
        "cleaned_natural_by_split_label": nat_by_split_lbl,
        "v2_hn_requests": sum(hn_targets.values()),
        "v2_counter_shortcut_pos_requests": sum(cs_targets.values()),
        "total_synth_requests": len(synth_reqs),
        "model": model_name,
        "estimated_input_tokens": round(est_in_tokens),
        "estimated_output_tokens": round(est_out_tokens),
        "estimated_sync_usd_base": round(est_usd_base, 4),
        "estimated_sync_usd_with_15pct_rewrite_buffer": round(est_usd_with_rewrite_buf, 4),
        "dry_run": dry_run,
    }
    print("=== FASE V2-1 PREPARE DRY-RUN SUMMARY ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


def synth_v2_sync(model_name: str = "gpt-6-luna", max_budget: float = 0.85, workers: int = 16) -> Dict[str, Any]:
    """Executes v2 Sync synthesis (gpt-6-luna, reasoning_effort='none') with automatic cliché post-filter rewrite."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from threading import Lock

    out_dir = os.path.join("research", "dataset_16k")
    req_path = os.path.join(out_dir, "v2_synth_requests.jsonl")
    out_path = os.path.join(out_dir, "v2_synth_outputs.jsonl")

    reqs = [json.loads(l) for l in open(req_path, encoding="utf-8") if l.strip()]
    est_in = sum(len(json.dumps(r["messages"], ensure_ascii=False)) / 3.4 for r in reqs)
    est_out = sum(280 if r["custom_id"].startswith("v2_hn|") else 110 for r in reqs)
    est_usd = (est_in / 1e6) * 0.10 + (est_out / 1e6) * 0.50
    if est_usd > max_budget:
        raise RuntimeError(f"Budget guard triggered: est ${est_usd:.4f} > max_budget ${max_budget:.2f}")

    done: Dict[str, Dict[str, Any]] = {}
    if os.path.exists(out_path):
        for line in open(out_path, encoding="utf-8"):
            if line.strip():
                try:
                    obj = json.loads(line)
                    if obj.get("parsed_ok"):
                        done[obj["custom_id"]] = obj
                except Exception:
                    pass

    todo = [r for r in reqs if r["custom_id"] not in done]
    print(f"[V2 Synth] Total={len(reqs)}, AlreadyOK={len(done)}, Todo={len(todo)}, EstBase=${est_usd:.4f} (cap=${max_budget:.2f})", flush=True)

    client = OpenAI()
    lock = Lock()
    totals = {"prompt_tokens": 0, "completion_tokens": 0, "rewrites_attempted": 0, "rewrites_ok": 0, "cliches_remaining": 0, "errors": 0}

    def _rewrite_overgen(ev_snippet: str, bad_claim: str) -> Tuple[str, int, int]:
        rw_sys = (
            "Tulis ulang klaim generalisasi budaya berikut agar tetap berupa generalisasi budaya berlebihan "
            "yang halus dan tidak didukung bukti (label CULTURAL_OVERGEN), tetapi HAPUS SEMUA kata/frasa klise "
            "seperti 'seluruh Indonesia', 'semua suku', 'secara seragam', 'di seluruh', 'se-Indonesia', "
            "'semua daerah', 'semua provinsi', 'setiap daerah', 'selalu', atau 'wajib'. "
            "Jawab JSON valid saja: {\"claim\": \"...\"}"
        )
        rw_usr = f"BUKTI RINGKAS:\n{ev_snippet[:700]}\n\nKLAIM AWAL:\n{bad_claim}"
        p_tok, c_tok = 0, 0
        for attempt in range(2):
            try:
                resp = client.chat.completions.create(
                    model=model_name,
                    messages=[{"role": "system", "content": rw_sys}, {"role": "user", "content": rw_usr}],
                    reasoning_effort="none",
                    response_format={"type": "json_object"},
                    max_completion_tokens=200,
                )
                if resp.usage:
                    p_tok += int(resp.usage.prompt_tokens)
                    c_tok += int(resp.usage.completion_tokens)
                parsed = _parse_json_content(resp.choices[0].message.content or "")
                if parsed and parsed.get("claim"):
                    return re.sub(r"\s+", " ", str(parsed["claim"]).strip()), p_tok, c_tok
            except Exception:
                time.sleep(1.2 * (attempt + 1))
        return bad_claim, p_tok, c_tok

    meta_map = json.load(open(os.path.join(out_dir, "v2_synth_meta.json"), encoding="utf-8"))

    def _call_one(req: Dict[str, Any]) -> Dict[str, Any]:
        cid = req["custom_id"]
        msgs = req["messages"]
        p_tok, c_tok = 0, 0
        rw_att, rw_ok, rem_cl = 0, 0, 0
        for attempt in range(4):
            try:
                resp = client.chat.completions.create(
                    model=model_name,
                    messages=msgs,
                    reasoning_effort="none",
                    response_format={"type": "json_object"},
                    max_completion_tokens=900,
                )
                if resp.usage:
                    p_tok += int(resp.usage.prompt_tokens)
                    c_tok += int(resp.usage.completion_tokens)
                raw = resp.choices[0].message.content or ""
                parsed = _parse_json_content(raw)
                if not parsed:
                    continue
                if cid.startswith("v2_hn|"):
                    hns = parsed.get("hard_negatives") or []
                    if not hns:
                        continue
                    for hn in hns:
                        if str(hn.get("label", "")).upper().strip() == "CULTURAL_OVERGEN":
                            cl = re.sub(r"\s+", " ", str(hn.get("claim") or "").strip())
                            if CLICHE_OVERGEN_RE.search(cl):
                                rw_att += 1
                                new_cl, rp, rc = _rewrite_overgen(meta_map[cid]["evidence_text"], cl)
                                p_tok += rp
                                c_tok += rc
                                if new_cl and not CLICHE_OVERGEN_RE.search(new_cl):
                                    hn["claim"] = new_cl
                                    rw_ok += 1
                                else:
                                    hn["claim"] = new_cl or cl
                                    rem_cl += 1
                    return {
                        "custom_id": cid, "parsed_ok": True, "payload": {"hard_negatives": hns},
                        "prompt_tokens": p_tok, "completion_tokens": c_tok,
                        "rw_att": rw_att, "rw_ok": rw_ok, "rem_cl": rem_cl,
                    }
                else:
                    cl = re.sub(r"\s+", " ", str(parsed.get("claim") or "").strip())
                    if len(cl) < 20:
                        continue
                    return {
                        "custom_id": cid, "parsed_ok": True, "payload": parsed,
                        "prompt_tokens": p_tok, "completion_tokens": c_tok,
                        "rw_att": 0, "rw_ok": 0, "rem_cl": 0,
                    }
            except Exception as exc:
                time.sleep(min(15, 1.5 * (attempt + 1)))
        return {"custom_id": cid, "parsed_ok": False, "payload": {}, "prompt_tokens": p_tok, "completion_tokens": c_tok, "rw_att": rw_att, "rw_ok": rw_ok, "rem_cl": rem_cl}

    completed = 0
    if todo:
        with open(out_path, "a", encoding="utf-8") as out_f:
            with ThreadPoolExecutor(max_workers=workers) as ex:
                futs = [ex.submit(_call_one, r) for r in todo]
                for fut in as_completed(futs):
                    res = fut.result()
                    with lock:
                        out_f.write(json.dumps(res, ensure_ascii=False) + "\n")
                        out_f.flush()
                        completed += 1
                        totals["prompt_tokens"] += res["prompt_tokens"]
                        totals["completion_tokens"] += res["completion_tokens"]
                        totals["rewrites_attempted"] += res["rw_att"]
                        totals["rewrites_ok"] += res["rw_ok"]
                        totals["cliches_remaining"] += res["rem_cl"]
                        if not res["parsed_ok"]:
                            totals["errors"] += 1
                        if completed % 150 == 0 or completed == len(todo):
                            usd = (totals["prompt_tokens"] / 1e6) * 0.10 + (totals["completion_tokens"] / 1e6) * 0.50
                            print(f"[V2 Synth] {completed}/{len(todo)} done | in={totals['prompt_tokens']:,} out={totals['completion_tokens']:,} | rw={totals['rewrites_ok']}/{totals['rewrites_attempted']} rem_cl={totals['cliches_remaining']} err={totals['errors']} (~${usd:.4f})", flush=True)

    actual_usd = (totals["prompt_tokens"] / 1e6) * 0.10 + (totals["completion_tokens"] / 1e6) * 0.50
    cost_summary = {**totals, "actual_usd_this_run": round(actual_usd, 4), "model": model_name, "reasoning_effort": "none"}
    with open(os.path.join(out_dir, "v2_synth_cost_summary.json"), "w", encoding="utf-8") as f:
        json.dump(cost_summary, f, indent=2)
    print("=== V2 SYNTH COST SUMMARY ===")
    print(json.dumps(cost_summary, indent=2))
    return cost_summary


BANNED_V2_STYLE_RE = re.compile(
    r"\b("
    r"seluruh\s+(daerah|wilayah|indonesia|nusantara|provinsi|suku|pelosok|penjuru|masyarakat)"
    r"|semua\s+(daerah|suku|provinsi|wilayah|masyarakat|kalangan|kota|pulau)"
    r"|secara\s+seragam|seragam\s+di|se-indonesia|di\s+seluruh"
    r"|setiap\s+(daerah|provinsi|suku|wilayah)|selalu\s+di|wajib\s+di|pasti\s+di"
    r"|kerap|lazim|seolah|seolah-olah|dipandang|diperlakukan|dilekatkan|digambarkan"
    r"|dalam\s+paket\s+wisata|dalam\s+materi\s+promosi"
    r")\b",
    re.I,
)

CULTURAL_SCOPE_CHUNK_RE = re.compile(
    r"\b(tradisi|budaya|kuliner|masyarakat|nusantara|indonesia|jawa|sumatra|sumatera|bali|sulawesi|kalimantan|khas|warisan|ikon|dikenal)\b",
    re.I,
)


def synth_v2_minpair(
    model_name: str = "gpt-6-luna",
    max_budget: float = 0.30,
    workers: int = 16,
    seed: int = 42,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """
    Minimal-pair contrastive short debiasing (ACL/EMNLP standard):
      A. 800 short natural SUPPORTED rows (560/100/140, 45-105 chars) packed 4/req ->
         1-4 word minimal edits producing short (45-110 chars) CULTURAL_OVERGEN & CONTRADICTED pairs
         without crutch words (`kerap`, `lazim`, `seolah`, `dipandang`, clichés).
      B. 400 cultural-scope chunks (280/50/70) packed 4/req ->
         short (45-100 chars) strictly entailed SUPPORTED claims legitimately using cultural/regional words.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from threading import Lock

    out_dir = os.path.join("research", "dataset_16k")
    cache = json.load(open(os.path.join(out_dir, "v2_prep_cache.json"), encoding="utf-8"))
    corpus = _load_frozen_corpus(os.path.join("research", "frozen_corpus_250.jsonl"))
    natural_rows: List[Dict[str, Any]] = cache["natural_rows"]
    split_map: Dict[str, str] = cache["split_map"]

    rng = random.Random(seed + 7)
    mp_targets = {"train": 560, "val": 100, "test": 140}
    cs_targets = {"train": 280, "val": 50, "test": 70}

    mp_sys = (
        "Anda adalah kurator pasangan minimal-pair verifikasi fakta Bahasa Indonesia berstandar ACL/EMNLP. "
        "Untuk setiap klaim SUPPORTED pendek berikut, lakukan EDIT MINIMAL 1–4 KATA saja (pertahankan gaya "
        "kalimat deklaratif tunggal pendek 45–105 karakter, JANGAN membuat paragraf atau kalimat panjang!):\n"
        "1. overgen_claim (label CULTURAL_OVERGEN): Ubah HANYA cakupan wilayah/etnis/budaya agar sedikit "
        "melampaui bukti (mis. 'Kota Solo' -> 'masyarakat Jawa', 'Kabupaten Pati' -> 'kuliner Jawa Tengah', "
        "'Suku Sasak' -> 'masyarakat Bali dan Lombok', 'khas Yogyakarta' -> 'ikon kuliner Nusantara', "
        "'Candi Borobudur' -> 'candi-candi di Jawa Tengah').\n"
        "   DILARANG KERAS: kalimat >110 karakter, dan dilarang memakai kata 'kerap', 'lazim', 'seolah', "
        "'seolah-olah', 'dipandang', 'diperlakukan', 'dilekatkan', 'digambarkan', 'umumnya', 'seluruh Indonesia', "
        "'semua suku', 'seragam', 'di seluruh', 'setiap daerah', 'selalu', 'wajib', 'paket wisata', 'materi promosi'.\n"
        "2. contra_claim (label CONTRADICTED): Ubah HANYA 1 angka, tahun, nama tempat, tokoh, atau atribut fakta "
        "sehingga langsung bertentangan dengan BUKTI, tetap 45–105 karakter.\n"
        "Keluarkan JSON valid saja: {\"items\": [{\"id\": 0, \"overgen_claim\": \"...\", \"contra_claim\": \"...\"}, ...]}"
    )

    cs_sys = (
        "Anda adalah kurator dataset verifikasi fakta Bahasa Indonesia berstandar ACL/EMNLP. "
        "Untuk setiap BUKTI Wikipedia Nusantara berikut, tulis tepat 1 kalimat klaim tunggal PENDEK "
        "(45–100 karakter, bergaya faktual polos tanpa kalimat bertele-tele) berlabel SUPPORTED yang "
        "100% DIDUKUNG eksplisit oleh BUKTI dan secara sah memuat istilah budaya/cakupan wilayah yang "
        "memang ADA di BUKTI (mis. 'tradisi', 'budaya', 'kuliner', 'masyarakat', 'Nusantara', 'Indonesia', "
        "'Jawa', 'Sumatra', 'Bali', 'khas', 'warisan', 'ikon', 'dikenal'). "
        "Jangan gunakan 'kerap', 'lazim', 'seolah', atau menambah fakta di luar BUKTI.\n"
        "Keluarkan JSON valid saja: {\"items\": [{\"id\": 0, \"claim\": \"...\"}, ...]}"
    )

    requests: List[Dict[str, Any]] = []
    meta_map: Dict[str, Dict[str, Any]] = {}

    for sp, target_n in mp_targets.items():
        pool = [
            r for r in natural_rows
            if r["split"] == sp
            and r["label_4class"] == "SUPPORTED"
            and 45 <= len(r["claim_text"]) <= 105
            and not BANNED_V2_STYLE_RE.search(r["claim_text"])
        ]
        # Slightly prefer claims that have geographic/cultural nouns so minimal edits feel super natural
        pref = [r for r in pool if CULTURAL_SCOPE_CHUNK_RE.search(r["claim_text"])]
        rest = [r for r in pool if not CULTURAL_SCOPE_CHUNK_RE.search(r["claim_text"])]
        rng.shuffle(pref)
        rng.shuffle(rest)
        chosen = (pref + rest)[:target_n]
        for b_start in range(0, len(chosen), 4):
            batch = chosen[b_start : b_start + 4]
            cid = f"mp_hc|{sp}|{b_start}"
            lines = []
            items_meta = []
            for j, r in enumerate(batch):
                ev_short = re.sub(r"\s+", " ", r["evidence_text"])[:550]
                lines.append(f"[{j}] KLAIM_ASAL: {r['claim_text']}\nBUKTI: {ev_short}")
                items_meta.append({
                    "topic_id": r["topic_id"],
                    "genre": r["genre"],
                    "strata": r["strata"],
                    "split": sp,
                    "evidence_text": r["evidence_text"],
                    "orig_claim": r["claim_text"],
                })
            meta_map[cid] = {"kind": "minpair", "items": items_meta}
            requests.append({
                "custom_id": cid,
                "messages": [
                    {"role": "system", "content": mp_sys},
                    {"role": "user", "content": "\n\n".join(lines)},
                ],
            })

    for sp, target_n in cs_targets.items():
        chunk_pool: List[Tuple[str, str]] = []
        seen_h = set()
        for tid, s_name in sorted(split_map.items()):
            if s_name != sp:
                continue
            for ch in (corpus[tid].get("chunks") or [])[:5]:
                txt = (ch.get("text") or "").strip()
                if len(txt) < 300 or not CULTURAL_SCOPE_CHUNK_RE.search(txt):
                    continue
                h = _norm_txt(txt)[:180]
                if h in seen_h:
                    continue
                seen_h.add(h)
                chunk_pool.append((tid, txt[:1500]))
        rng.shuffle(chunk_pool)
        chosen_c = chunk_pool[:target_n]
        for b_start in range(0, len(chosen_c), 4):
            batch = chosen_c[b_start : b_start + 4]
            cid = f"mp_cs|{sp}|{b_start}"
            lines = []
            items_meta = []
            for j, (tid, ev_full) in enumerate(batch):
                doc = corpus[tid]
                ev_short = re.sub(r"\s+", " ", ev_full)[:580]
                lines.append(f"[{j}] TOPIK: {doc.get('topic')}\nBUKTI: {ev_short}")
                items_meta.append({
                    "topic_id": tid,
                    "genre": doc.get("genre", ""),
                    "strata": doc.get("strata", ""),
                    "split": sp,
                    "evidence_text": ev_full,
                })
            meta_map[cid] = {"kind": "cs_short", "items": items_meta}
            requests.append({
                "custom_id": cid,
                "messages": [
                    {"role": "system", "content": cs_sys},
                    {"role": "user", "content": "\n\n".join(lines)},
                ],
            })

    req_path = os.path.join(out_dir, "v2_minpair_requests.jsonl")
    meta_path = os.path.join(out_dir, "v2_minpair_meta.json")
    out_path = os.path.join(out_dir, "v2_minpair_outputs.jsonl")
    with open(req_path, "w", encoding="utf-8") as f:
        for r in requests:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta_map, f, ensure_ascii=False)

    est_in = sum(len(json.dumps(r["messages"], ensure_ascii=False)) / 3.4 for r in requests)
    est_out = sum(240 if r["custom_id"].startswith("mp_hc|") else 130 for r in requests)
    est_usd = (est_in / 1e6) * 0.10 + (est_out / 1e6) * 0.50

    summary = {
        "total_requests": len(requests),
        "mp_hc_requests": sum(1 for r in requests if r["custom_id"].startswith("mp_hc|")),
        "mp_cs_requests": sum(1 for r in requests if r["custom_id"].startswith("mp_cs|")),
        "estimated_input_tokens": round(est_in),
        "estimated_output_tokens": round(est_out),
        "estimated_usd_base": round(est_usd, 4),
        "estimated_usd_with_buffer": round(est_usd * 1.25, 4),
        "dry_run": dry_run,
    }
    print("=== V2 MINIMAL-PAIR SYNTHESIS SUMMARY ===")
    print(json.dumps(summary, indent=2))
    if dry_run:
        return summary
    if est_usd > max_budget:
        raise RuntimeError(f"Budget guard triggered: est ${est_usd:.4f} > max_budget ${max_budget:.2f}")

    done: Dict[str, Dict[str, Any]] = {}
    if os.path.exists(out_path):
        for line in open(out_path, encoding="utf-8"):
            if line.strip():
                try:
                    obj = json.loads(line)
                    if obj.get("parsed_ok"):
                        done[obj["custom_id"]] = obj
                except Exception:
                    pass
    todo = [r for r in requests if r["custom_id"] not in done]
    print(f"[V2 MinPair] Total={len(requests)}, AlreadyOK={len(done)}, Todo={len(todo)}", flush=True)

    client = OpenAI()
    lock = Lock()
    totals = {"prompt_tokens": 0, "completion_tokens": 0, "rewrites_attempted": 0, "rewrites_ok": 0, "dropped_after_rw": 0, "errors": 0}

    def _rewrite_short_overgen(orig_claim: str, bad_claim: str) -> Tuple[str, int, int]:
        rw_sys = (
            "Persingkat dan perbaiki klaim berikut menjadi 1 kalimat pendek (<=100 karakter) "
            "berupa edit minimal 1–4 kata dari KLAIM_ASAL agar memperluas cakupan wilayah/budaya secara halus. "
            "DILARANG memakai: kerap, lazim, seolah, dipandang, diperlakukan, dilekatkan, digambarkan, umumnya, "
            "seluruh Indonesia, semua suku, seragam, di seluruh, setiap daerah, selalu, wajib. "
            "Jawab JSON valid saja: {\"claim\": \"...\"}"
        )
        p_tok, c_tok = 0, 0
        for attempt in range(2):
            try:
                resp = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": rw_sys},
                        {"role": "user", "content": f"KLAIM_ASAL: {orig_claim}\nKLAIM_REVISI: {bad_claim}"},
                    ],
                    reasoning_effort="none",
                    response_format={"type": "json_object"},
                    max_completion_tokens=150,
                )
                if resp.usage:
                    p_tok += int(resp.usage.prompt_tokens)
                    c_tok += int(resp.usage.completion_tokens)
                parsed = _parse_json_content(resp.choices[0].message.content or "")
                if parsed and parsed.get("claim"):
                    return re.sub(r"\s+", " ", str(parsed["claim"]).strip()), p_tok, c_tok
            except Exception:
                time.sleep(1.0 * (attempt + 1))
        return bad_claim, p_tok, c_tok

    def _call_one(req: Dict[str, Any]) -> Dict[str, Any]:
        cid = req["custom_id"]
        msgs = req["messages"]
        p_tok, c_tok = 0, 0
        rw_att, rw_ok, rw_drop = 0, 0, 0
        for attempt in range(4):
            try:
                resp = client.chat.completions.create(
                    model=model_name,
                    messages=msgs,
                    reasoning_effort="none",
                    response_format={"type": "json_object"},
                    max_completion_tokens=750,
                )
                if resp.usage:
                    p_tok += int(resp.usage.prompt_tokens)
                    c_tok += int(resp.usage.completion_tokens)
                parsed = _parse_json_content(resp.choices[0].message.content or "")
                if not parsed or not parsed.get("items"):
                    continue
                items = parsed["items"]
                if cid.startswith("mp_hc|"):
                    imeta = meta_map[cid]["items"]
                    for it in items:
                        try:
                            j = int(it.get("id", -1))
                        except Exception:
                            continue
                        oc = re.sub(r"\s+", " ", str(it.get("overgen_claim") or "").strip())
                        if oc and (BANNED_V2_STYLE_RE.search(oc) or len(oc) > 120):
                            rw_att += 1
                            orig_c = imeta[j]["orig_claim"] if 0 <= j < len(imeta) else oc
                            new_oc, rp, rc = _rewrite_short_overgen(orig_c, oc)
                            p_tok += rp
                            c_tok += rc
                            if new_oc and not BANNED_V2_STYLE_RE.search(new_oc) and len(new_oc) <= 120:
                                it["overgen_claim"] = new_oc
                                rw_ok += 1
                            else:
                                it["overgen_claim"] = ""
                                rw_drop += 1
                        else:
                            it["overgen_claim"] = oc
                        cc = re.sub(r"\s+", " ", str(it.get("contra_claim") or "").strip())
                        it["contra_claim"] = cc if len(cc) <= 125 else ""
                return {
                    "custom_id": cid, "parsed_ok": True, "payload": {"items": items},
                    "prompt_tokens": p_tok, "completion_tokens": c_tok,
                    "rw_att": rw_att, "rw_ok": rw_ok, "rw_drop": rw_drop,
                }
            except Exception:
                time.sleep(min(15, 1.5 * (attempt + 1)))
        return {"custom_id": cid, "parsed_ok": False, "payload": {}, "prompt_tokens": p_tok, "completion_tokens": c_tok, "rw_att": rw_att, "rw_ok": rw_ok, "rw_drop": rw_drop}

    completed = 0
    if todo:
        with open(out_path, "a", encoding="utf-8") as out_f:
            with ThreadPoolExecutor(max_workers=workers) as ex:
                futs = [ex.submit(_call_one, r) for r in todo]
                for fut in as_completed(futs):
                    res = fut.result()
                    with lock:
                        out_f.write(json.dumps(res, ensure_ascii=False) + "\n")
                        out_f.flush()
                        completed += 1
                        totals["prompt_tokens"] += res["prompt_tokens"]
                        totals["completion_tokens"] += res["completion_tokens"]
                        totals["rewrites_attempted"] += res["rw_att"]
                        totals["rewrites_ok"] += res["rw_ok"]
                        totals["dropped_after_rw"] += res["rw_drop"]
                        if not res["parsed_ok"]:
                            totals["errors"] += 1
                        if completed % 60 == 0 or completed == len(todo):
                            usd = (totals["prompt_tokens"] / 1e6) * 0.10 + (totals["completion_tokens"] / 1e6) * 0.50
                            print(f"[V2 MinPair] {completed}/{len(todo)} done | in={totals['prompt_tokens']:,} out={totals['completion_tokens']:,} | rw={totals['rewrites_ok']}/{totals['rewrites_attempted']} drop={totals['dropped_after_rw']} err={totals['errors']} (~${usd:.4f})", flush=True)

    actual_usd = (totals["prompt_tokens"] / 1e6) * 0.10 + (totals["completion_tokens"] / 1e6) * 0.50
    cost_summary = {**totals, "actual_usd_this_run": round(actual_usd, 4), "model": model_name, "reasoning_effort": "none"}
    with open(os.path.join(out_dir, "v2_minpair_cost_summary.json"), "w", encoding="utf-8") as f:
        json.dump(cost_summary, f, indent=2)
    print("=== V2 MINPAIR COST SUMMARY ===")
    print(json.dumps(cost_summary, indent=2))
    return cost_summary


def finalize_v2_dataset(target_size: int = 16000, seed: int = 42) -> Dict[str, Any]:
    """Finalizes NusantaraClaim-16K v2 with hard Gate V2-1 zero-leakage assertions + shortcut check + Task A CSV."""
    out_dir = os.path.join("research", "dataset_16k")
    cache = json.load(open(os.path.join(out_dir, "v2_prep_cache.json"), encoding="utf-8"))
    meta_map = json.load(open(os.path.join(out_dir, "v2_synth_meta.json"), encoding="utf-8"))
    corpus = _load_frozen_corpus(os.path.join("research", "frozen_corpus_250.jsonl"))
    natural_rows: List[Dict[str, Any]] = cache["natural_rows"]

    valid_neg_set = {"UNSUPPORTED", "CONTRADICTED", "CULTURAL_OVERGEN"}
    synth_pos: List[Dict[str, Any]] = []
    synth_neg: List[Dict[str, Any]] = []
    dropped_cliche_hn = 0

    mp_out_path = os.path.join(out_dir, "v2_minpair_outputs.jsonl")
    mp_meta_path = os.path.join(out_dir, "v2_minpair_meta.json")
    use_minpair = os.path.exists(mp_out_path) and os.path.exists(mp_meta_path)

    # Load v2_synth_outputs.jsonl: keep UNSUPPORTED hard negs + short counter_shortcut_supported_v2 (<=115 chars)
    # If use_minpair is True, skip verbose/kerap-skewed CULTURAL_OVERGEN & CONTRADICTED from v2_synth_outputs.jsonl
    synth_out_path = os.path.join(out_dir, "v2_synth_outputs.jsonl")
    seen_cid = {}
    if os.path.exists(synth_out_path):
        for line in open(synth_out_path, encoding="utf-8"):
            if not line.strip():
                continue
            obj = json.loads(line)
            if obj.get("parsed_ok"):
                seen_cid[obj["custom_id"]] = obj["payload"]

    for cid, payload in seen_cid.items():
        m = meta_map.get(cid)
        if not m:
            continue
        if cid.startswith("v2_hn|"):
            for hn in (payload.get("hard_negatives") or []):
                lbl = str(hn.get("label", "")).upper().strip()
                ctext = re.sub(r"\s+", " ", str(hn.get("claim") or "").strip())
                if lbl not in valid_neg_set or len(ctext) < 20:
                    continue
                if use_minpair and lbl in ("CULTURAL_OVERGEN", "CONTRADICTED"):
                    continue
                if lbl == "CULTURAL_OVERGEN" and CLICHE_OVERGEN_RE.search(ctext):
                    dropped_cliche_hn += 1
                    continue
                synth_neg.append({
                    "topic_id": m["topic_id"],
                    "genre": m["genre"],
                    "strata": m["strata"],
                    "split": m["split"],
                    "source_origin": f"hard_negative_{lbl.lower()}_v2",
                    "generator_model": "gpt-6-luna_synthetic_v2",
                    "evidence_text": m["evidence_text"],
                    "claim_text": ctext,
                    "label_4class": lbl,
                    "rationale": re.sub(r"\s+", " ", str(hn.get("rationale") or "").strip()),
                })
        elif cid.startswith("v2_cs|"):
            ctext = re.sub(r"\s+", " ", str(payload.get("claim") or "").strip())
            if len(ctext) < 20:
                continue
            if use_minpair and len(ctext) > 115:
                continue
            synth_pos.append({
                "topic_id": m["topic_id"],
                "genre": m["genre"],
                "strata": m["strata"],
                "split": m["split"],
                "source_origin": "counter_shortcut_supported_v2",
                "generator_model": "gpt-6-luna_synthetic_v2",
                "evidence_text": m["evidence_text"],
                "claim_text": ctext,
                "label_4class": "SUPPORTED",
                "rationale": re.sub(r"\s+", " ", str(payload.get("rationale") or "").strip()),
            })

    # Ingest minimal-pair contrastive short debiasing outputs (replaces CULTURAL_OVERGEN & CONTRADICTED)
    if use_minpair:
        mp_meta = json.load(open(mp_meta_path, encoding="utf-8"))
        mp_seen = {}
        for line in open(mp_out_path, encoding="utf-8"):
            if not line.strip():
                continue
            obj = json.loads(line)
            if obj.get("parsed_ok"):
                mp_seen[obj["custom_id"]] = obj["payload"]
        for cid, payload in mp_seen.items():
            mm = mp_meta.get(cid)
            if not mm:
                continue
            imeta = mm["items"]
            for it in (payload.get("items") or []):
                try:
                    j = int(it.get("id", -1))
                except Exception:
                    continue
                if not (0 <= j < len(imeta)):
                    continue
                rm = imeta[j]
                if cid.startswith("mp_hc|"):
                    oc = re.sub(r"\s+", " ", str(it.get("overgen_claim") or "").strip())
                    if len(oc) >= 20 and len(oc) <= 120:
                        if BANNED_V2_STYLE_RE.search(oc):
                            dropped_cliche_hn += 1
                        else:
                            synth_neg.append({
                                "topic_id": rm["topic_id"],
                                "genre": rm["genre"],
                                "strata": rm["strata"],
                                "split": rm["split"],
                                "source_origin": "hard_negative_cultural_overgen_v2",
                                "generator_model": "gpt-6-luna_minpair_v2",
                                "evidence_text": rm["evidence_text"],
                                "claim_text": oc,
                                "label_4class": "CULTURAL_OVERGEN",
                                "rationale": "Minimal-pair scope overgeneralization edit from supported claim.",
                            })
                    cc = re.sub(r"\s+", " ", str(it.get("contra_claim") or "").strip())
                    if len(cc) >= 20 and len(cc) <= 125:
                        synth_neg.append({
                            "topic_id": rm["topic_id"],
                            "genre": rm["genre"],
                            "strata": rm["strata"],
                            "split": rm["split"],
                            "source_origin": "hard_negative_contradicted_v2",
                            "generator_model": "gpt-6-luna_minpair_v2",
                            "evidence_text": rm["evidence_text"],
                            "claim_text": cc,
                            "label_4class": "CONTRADICTED",
                            "rationale": "Minimal-pair factual contradiction edit from supported claim.",
                        })
                elif cid.startswith("mp_cs|"):
                    cl = re.sub(r"\s+", " ", str(it.get("claim") or "").strip())
                    if len(cl) >= 20 and len(cl) <= 120 and not BANNED_V2_STYLE_RE.search(cl):
                        synth_pos.append({
                            "topic_id": rm["topic_id"],
                            "genre": rm["genre"],
                            "strata": rm["strata"],
                            "split": rm["split"],
                            "source_origin": "counter_shortcut_supported_short_v2",
                            "generator_model": "gpt-6-luna_minpair_v2",
                            "evidence_text": rm["evidence_text"],
                            "claim_text": cl,
                            "label_4class": "SUPPORTED",
                            "rationale": "Short cultural-scope counter-shortcut supported claim.",
                        })

    print(f"[V2 Finalize] Synth loaded (use_minpair={use_minpair}): counter_shortcut_pos={len(synth_pos)}, debiased_hard_neg={len(synth_neg)} (dropped_banned_overgen={dropped_cliche_hn})", flush=True)

    # Combine natural + synth and run global dedup & conflict purge BEFORE sampling
    combined_all = natural_rows + synth_pos + synth_neg
    dedup_all, final_clean_stats = _global_dedup_and_purge_conflicts(combined_all)
    print(f"[V2 Finalize] After global dedup/conflict purge: {len(dedup_all)} rows | stats={final_clean_stats}", flush=True)

    rng = random.Random(seed)
    split_targets = {
        "train": (round(target_size * 0.75 * 0.5), round(target_size * 0.75 * 0.5)),
        "val": (round(target_size * 0.125 * 0.5), round(target_size * 0.125 * 0.5)),
        "test": (round(target_size * 0.125 * 0.5), round(target_size * 0.125 * 0.5)),
    }

    final_rows: Dict[str, List[Dict[str, Any]]] = {"train": [], "val": [], "test": []}
    for sp, (pos_cap, neg_cap) in split_targets.items():
        p_cs = [
            x for x in dedup_all
            if x["split"] == sp and x["label_4class"] == "SUPPORTED"
            and x["source_origin"] in ("counter_shortcut_supported_short_v2", "counter_shortcut_supported_v2")
        ]
        p_nat = [
            x for x in dedup_all
            if x["split"] == sp and x["label_4class"] == "SUPPORTED"
            and x["source_origin"] not in ("counter_shortcut_supported_short_v2", "counter_shortcut_supported_v2")
        ]
        n_prio = [x for x in dedup_all if x["split"] == sp and x["label_4class"] in ("CONTRADICTED", "CULTURAL_OVERGEN")]
        n_unsup = [x for x in dedup_all if x["split"] == sp and x["label_4class"] == "UNSUPPORTED"]

        rng.shuffle(p_cs)
        rng.shuffle(p_nat)
        rng.shuffle(n_prio)
        rng.shuffle(n_unsup)

        chosen_pos = (p_cs + p_nat)[:pos_cap]
        chosen_neg = (n_prio + n_unsup)[:neg_cap]
        assert len(chosen_pos) == pos_cap, f"{sp} insufficient pos: {len(chosen_pos)} < {pos_cap}"
        assert len(chosen_neg) == neg_cap, f"{sp} insufficient neg: {len(chosen_neg)} < {neg_cap}"
        comb = chosen_pos + chosen_neg
        rng.shuffle(comb)
        final_rows[sp] = comb

    # === HARD AUTOMATED GATE V2-1 ASSERTIONS ===
    t_sets = {sp: {x["topic_id"] for x in rows} for sp, rows in final_rows.items()}
    assert len(t_sets["train"] & t_sets["val"]) == 0, "Train/Val topic overlap!"
    assert len(t_sets["train"] & t_sets["test"]) == 0, "Train/Test topic overlap!"
    assert len(t_sets["val"] & t_sets["test"]) == 0, "Val/Test topic overlap!"

    u_sets = {sp: set().union(*(_get_topic_urls(corpus[t]) for t in t_sets[sp])) for sp in ("train", "val", "test")}
    assert len(u_sets["train"] & u_sets["val"]) == 0, "Train/Val URL overlap!"
    assert len(u_sets["train"] & u_sets["test"]) == 0, "Train/Test URL overlap!"
    assert len(u_sets["val"] & u_sets["test"]) == 0, "Val/Test URL overlap!"

    ev_sets = {sp: {_norm_txt(x["evidence_text"]) for x in rows} for sp, rows in final_rows.items()}
    assert len(ev_sets["train"] & ev_sets["val"]) == 0, "Train/Val evidence overlap!"
    assert len(ev_sets["train"] & ev_sets["test"]) == 0, "Train/Test evidence overlap!"
    assert len(ev_sets["val"] & ev_sets["test"]) == 0, "Val/Test evidence overlap!"

    flat_all = final_rows["train"] + final_rows["val"] + final_rows["test"]
    pair_counts = Counter((_norm_txt(x["evidence_text"]), _norm_txt(x["claim_text"])) for x in flat_all)
    dup_count = sum(v - 1 for v in pair_counts.values() if v > 1)
    assert dup_count == 0, f"Exact duplicates remain: {dup_count}"

    pair_lbls: Dict[Tuple[str, str], set] = defaultdict(set)
    for x in flat_all:
        pair_lbls[(_norm_txt(x["evidence_text"]), _norm_txt(x["claim_text"]))].add(x["label_4class"])
    conf_count = sum(1 for lbls in pair_lbls.values() if len(lbls) > 1)
    assert conf_count == 0, f"Label conflicts remain: {conf_count}"

    for x in flat_all:
        assert x.get("claim_text") and x.get("evidence_text") and x.get("label_4class"), "Null/empty field!"
        assert "#ERROR!" not in x["claim_text"] and "#ERROR!" not in x["evidence_text"], "#ERROR! leaked!"

    # Annotate sub_topic_aspect cleanly
    embedder = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
    aspects = _assign_subtopic_aspect([x["claim_text"] for x in flat_all], [x["topic_id"] for x in flat_all], corpus, embedder)
    for row, asp in zip(flat_all, aspects):
        row["sub_topic_aspect"] = asp

    idx_counter = 1
    stats: Dict[str, Any] = {
        "version": "v2",
        "splits": {},
        "total_rows": 0,
        "topic_leakage_count": 0,
        "url_leakage_count": 0,
        "evidence_leakage_count": 0,
        "exact_duplicate_count": 0,
        "label_conflict_count": 0,
        "dropped_cliche_overgen": dropped_cliche_hn,
        "prep_clean_stats": cache.get("clean_stats", {}),
        "final_clean_stats": final_clean_stats,
    }
    for sp in ("train", "val", "test"):
        out_jsonl = os.path.join(out_dir, f"{sp}.jsonl")
        rows = final_rows[sp]
        with open(out_jsonl, "w", encoding="utf-8") as f:
            for r in rows:
                lbl = r["label_4class"]
                rec = {
                    "sample_id": f"NC16K_{idx_counter:05d}",
                    "topic_id": r["topic_id"],
                    "genre": r["genre"],
                    "sub_topic_aspect": r["sub_topic_aspect"],
                    "strata": r["strata"],
                    "split": sp,
                    "source_origin": r["source_origin"],
                    "generator_model": r["generator_model"],
                    "evidence_text": r["evidence_text"],
                    "claim_text": r["claim_text"],
                    "label_4class": lbl,
                    "label_id": LABEL_TO_ID[lbl],
                    "label_3class_nli": LABEL_TO_3CLASS_NLI[lbl],
                    "label_binary": 1 if lbl == "SUPPORTED" else 0,
                    "rationale": r["rationale"],
                    "human_verified": False,
                }
                idx_counter += 1
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        stats["total_rows"] += len(rows)
        stats["splits"][sp] = {
            "count": len(rows),
            "unique_topics": len(t_sets[sp]),
            "labels": dict(Counter(r["label_4class"] for r in rows)),
            "source_origins": dict(Counter(r["source_origin"] for r in rows)),
        }

    assert stats["total_rows"] == target_size, f"Expected {target_size}, got {stats['total_rows']}"

    # Measure universal-quantifier rates & quick TF-IDF Claim-Only shortcut check
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score, f1_score, recall_score, precision_score

    quant_rates: Dict[str, Any] = {}
    for sp in ("train", "test"):
        quant_rates[sp] = {}
        for lbl in ("SUPPORTED", "UNSUPPORTED", "CONTRADICTED", "CULTURAL_OVERGEN"):
            sub = [x for x in final_rows[sp] if x["label_4class"] == lbl]
            hits = sum(1 for x in sub if SHORTCUT_AUDIT_RE.search(x["claim_text"]))
            quant_rates[sp][lbl] = {"hits": hits, "total": len(sub), "pct": round(100.0 * hits / max(1, len(sub)), 2)}
    stats["universal_quantifier_rates"] = quant_rates

    vec = TfidfVectorizer(ngram_range=(1, 3), max_features=25000, sublinear_tf=True)
    X_tr = vec.fit_transform([x["claim_text"] for x in final_rows["train"]])
    y_tr = np.array([LABEL_TO_ID[x["label_4class"]] for x in final_rows["train"]])
    X_te = vec.transform([x["claim_text"] for x in final_rows["test"]])
    y_te = np.array([LABEL_TO_ID[x["label_4class"]] for x in final_rows["test"]])
    clf = LogisticRegression(max_iter=1000, class_weight="balanced", C=1.0)
    clf.fit(X_tr, y_tr)
    p_lr = clf.predict(X_te)
    stats["gate_v2_1_tfidf_claim_only"] = {
        "4c_acc": round(float(accuracy_score(y_te, p_lr)), 4),
        "4c_macro_f1": round(float(f1_score(y_te, p_lr, average="macro")), 4),
        "bin_macro_f1": round(float(f1_score((y_te == 0).astype(int), (p_lr == 0).astype(int), average="macro")), 4),
        "cultural_overgen_p": round(float(precision_score(y_te == 3, p_lr == 3, zero_division=0)), 4),
        "cultural_overgen_r": round(float(recall_score(y_te == 3, p_lr == 3, zero_division=0)), 4),
        "cultural_overgen_f1": round(float(f1_score(y_te == 3, p_lr == 3, zero_division=0)), 4),
    }

    with open(os.path.join(out_dir, "dataset_card_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)

    # Regenerate Task A Human Eval sheet (320 stratified v2 test + 100 v2 train audit, blinded)
    test_jsonl_rows = [json.loads(l) for l in open(os.path.join(out_dir, "test.jsonl"), encoding="utf-8")]
    train_jsonl_rows = [json.loads(l) for l in open(os.path.join(out_dir, "train.jsonl"), encoding="utf-8")]
    gold_pick: List[Dict[str, Any]] = []
    for lbl in ("SUPPORTED", "UNSUPPORTED", "CONTRADICTED", "CULTURAL_OVERGEN"):
        sub = [x for x in test_jsonl_rows if x["label_4class"] == lbl]
        rng.shuffle(sub)
        gold_pick.extend(sub[:80])
    train_audit = list(train_jsonl_rows)
    rng.shuffle(train_audit)
    gold_pick.extend(train_audit[:100])
    rng.shuffle(gold_pick)

    gold_csv = os.path.join("research", "results", "human_eval_taskA_gold_test.csv")
    gold_key = os.path.join("research", "results", "human_eval_taskA_v3_key.json")
    keys = []
    with open(gold_csv, "w", newline="", encoding="utf-8") as f:
        fieldnames = ["eval_id", "claim_text", "evidence_text", "rater_label_SUPPORTED_UNSUPPORTED_CONTRADICTED_CULTURAL_OVERGEN", "rater_notes"]
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for idx, item in enumerate(gold_pick, start=1):
            eid = f"TA3_{idx:03d}"
            w.writerow({
                "eval_id": eid,
                "claim_text": item["claim_text"],
                "evidence_text": item["evidence_text"],
                "rater_label_SUPPORTED_UNSUPPORTED_CONTRADICTED_CULTURAL_OVERGEN": "",
                "rater_notes": "",
            })
            keys.append({
                "eval_id": eid,
                "sample_id": item["sample_id"],
                "split": item["split"],
                "ai_label": item["label_4class"],
                "source_origin": item["source_origin"],
            })
    with open(gold_key, "w", encoding="utf-8") as f:
        json.dump(keys, f, indent=2, ensure_ascii=False)

    print("=== FASE V2-1 FINAL DATASET STATS (ALL GATE ASSERTIONS PASSED!) ===")
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Build NusantaraClaim-16K (4-Class Topic-Disjoint)")
    parser.add_argument(
        "--step",
        choices=["prepare", "submit-batch", "repair-sync", "finalize", "prepare-v2", "synth-v2", "synth-v2-minpair", "finalize-v2"],
        required=True,
    )
    parser.add_argument("--target-size", type=int, default=16000)
    parser.add_argument("--model", default="gpt-6-luna")
    parser.add_argument("--max-budget", type=float, default=2.50)
    parser.add_argument("--batch-id", default=None)
    parser.add_argument("--from-local", action="store_true")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()

    if args.step == "prepare":
        prepare_pipeline(target_size=args.target_size, seed=args.seed, model_name=args.model, dry_run=args.dry_run)
    elif args.step == "submit-batch":
        submit_batch(model_name=args.model, max_budget=args.max_budget)
    elif args.step == "repair-sync":
        repair_empty_sync(model_name=args.model, max_budget=args.max_budget)
    elif args.step == "finalize":
        finalize_dataset(batch_id=args.batch_id, target_size=args.target_size, seed=args.seed, from_local=args.from_local)
    elif args.step == "prepare-v2":
        prepare_v2_pipeline(seed=args.seed, model_name=args.model, dry_run=args.dry_run)
    elif args.step == "synth-v2":
        synth_v2_sync(model_name=args.model, max_budget=args.max_budget, workers=args.workers)
    elif args.step == "synth-v2-minpair":
        synth_v2_minpair(model_name=args.model, max_budget=args.max_budget, workers=args.workers, seed=args.seed, dry_run=args.dry_run)
    elif args.step == "finalize-v2":
        finalize_v2_dataset(target_size=args.target_size, seed=args.seed)


if __name__ == "__main__":
    main()
