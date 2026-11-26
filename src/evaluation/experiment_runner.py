"""
Isolated 4-Arm Ablation Experiment Runner for SINTA 1 Research.

Compares:
  - S0: Zero-Shot LLM (no retrieval, no reviewer)
  - S1: Standard RAG (raw pgvector top-k without Grader/Fallback/Reviewer)
  - S2: Single-Model Corrective Multi-Agent RAG (Writer == Reviewer)
  - S3: Proposed Cross-Model Corrective Multi-Agent RAG (Writer != Reviewer)

Stores complete provenance (`retrieved_context`, `draft_v1`, `draft_final`,
`revision_history`, exact tokens, latency) in `research/results/ablation_runs.jsonl`
without touching production automation (`daily_auto_articles`, `experiment_metrics.csv`,
or `src/automation/`).
"""
import argparse
import json
import os
import sys
import time
from collections import OrderedDict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage

from src.agents.prompts import REVIEWER_SYSTEM_PROMPT, WRITER_SYSTEM_PROMPT
from src.agents.writer_agent import deduplicate_references
from src.evaluation._eval_utils import (
    build_strict_llm,
    extract_text_content,
    extract_total_tokens,
    install_isolated_pgvector_nullpool,
    strip_think_tags,
)
import src.retriever.search as search_mod

load_dotenv()

DEFAULT_BENCHMARK_PATH = os.path.join("research", "benchmark_topics.json")
DEFAULT_RESULTS_DIR = os.path.join("research", "results")
DEFAULT_OUTPUT_JSONL = os.path.join(DEFAULT_RESULTS_DIR, "ablation_runs.jsonl")

ZERO_SHOT_SYSTEM_PROMPT = """Anda adalah Jurnalis Travel, Kuliner, dan Sejarah Senior untuk portal "Travelista.id".
Tulis artikel panjang (5 sampai 8 paragraf) berbahasa Indonesia jurnalistik yang informatif, mengalir natural, dan akurat tentang TOPIK yang diminta.
Jika Anda tidak mengetahui fakta pastinya atau topik bersifat fiktif/tidak masuk akal, nyatakan secara jujur bahwa informasi tidak tersedia alih-alih mengarang fakta.
Sertakan bagian **Sumber Referensi:** di akhir artikel jika Anda merujuk sumber yang Anda ketahui secara pasti."""


def _invoke_with_backoff(llm: Any, messages: List[Any], max_retries: int = 3) -> Any:
    """Retries transient 429/503 rate limits WITHOUT switching to a different model."""
    last_err: Optional[Exception] = None
    for attempt in range(max_retries):
        try:
            return llm.invoke(messages)
        except Exception as exc:
            last_err = exc
            low = str(exc).lower()
            is_rate = any(k in low for k in ("429", "503", "rate limit", "rate_limit", "resource_exhausted", "otpm", "timeout"))
            if is_rate and attempt < max_retries - 1:
                wait_s = 20 * (attempt + 1)
                print(f"   [Rate Limit Retry] Menunggu {wait_s}s (percobaan {attempt + 1}/{max_retries})...")
                time.sleep(wait_s)
                continue
            raise
    if last_err:
        raise last_err


def _run_standard_pgvector_retrieval(topic: str, k: int = 10) -> str:
    """S1 baseline retrieval: plain pgvector similarity search without fallback or Grader."""
    store = search_mod.get_vectorstore()
    docs = store.similarity_search(topic, k=k)
    if not docs:
        return "Tidak ada informasi terkait di database."

    formatted = []
    unique_refs: OrderedDict[str, str] = OrderedDict()
    for i, doc in enumerate(docs, start=1):
        title = doc.metadata.get("title", "Tanpa Judul")
        url = doc.metadata.get("url", "#")
        formatted.append(f"[SUMBER {i} | {title} | {url}]\n{doc.page_content.strip()}")
        if url not in unique_refs:
            unique_refs[url] = title

    ref_lines = ["=== DAFTAR SUMBER REFERENSI UNIK (CANTUMKAN HANYA SATU KALI PER URL) ==="]
    for idx, (url, title) in enumerate(unique_refs.items(), start=1):
        ref_lines.append(f"{idx}. [{title}]({url})")
    return "\n\n".join(formatted) + "\n\n" + "\n".join(ref_lines)


def _run_corrective_retrieval(topic: str, grader_model_id: str, k: int = 15) -> tuple[str, int]:
    """
    Runs the project's Corrective RAG retrieval (expansion + Wikipedia fallback + Agent Grader)
    using strict non-failover `build_strict_llm` for the Grader.
    """
    orig_get_llm = search_mod.get_llm
    search_mod.get_llm = lambda m_id: build_strict_llm(m_id, temperature=0.0, max_tokens=120)
    try:
        ctx, grader_tokens = search_mod.search_context(topic, grader_model_id, k=k)
    finally:
        search_mod.get_llm = orig_get_llm
    if not ctx.strip():
        ctx = "Tidak ada informasi terkait di database."
    return ctx, int(grader_tokens or 0)


def run_single_arm(
    topic_item: Dict[str, Any],
    arm: str,
    writer_model_id: str,
    reviewer_model_id: Optional[str] = None,
    max_retries: int = 3,
) -> Dict[str, Any]:
    """Executes one experimental arm (S0, S1, S2, or S3) for a single benchmark topic."""
    topic = topic_item["topic"]
    t0 = time.perf_counter()

    retrieved_context = ""
    grader_tokens = 0
    retrieval_start = time.perf_counter()

    if arm == "S0":
        retrieved_context = ""
    elif arm == "S1":
        retrieved_context = _run_standard_pgvector_retrieval(topic, k=10)
    elif arm in ("S2", "S3"):
        retrieved_context, grader_tokens = _run_corrective_retrieval(topic, writer_model_id, k=15)
    else:
        raise ValueError(f"Unknown experimental arm: {arm}")

    retrieval_latency_s = round(time.perf_counter() - retrieval_start, 3)

    writer_llm = build_strict_llm(writer_model_id, temperature=0.7)
    eff_reviewer_id = writer_model_id if arm == "S2" else reviewer_model_id
    reviewer_llm = build_strict_llm(eff_reviewer_id, temperature=0.0) if arm in ("S2", "S3") and eff_reviewer_id else None

    writer_tokens = 0
    reviewer_tokens = 0
    draft_v1 = ""
    draft_final = ""
    revision_notes = ""
    revision_history: List[Dict[str, Any]] = []
    is_passed = False
    revision_count = 0

    if arm == "S0":
        resp = _invoke_with_backoff(
            writer_llm,
            [
                SystemMessage(content=ZERO_SHOT_SYSTEM_PROMPT),
                HumanMessage(content=f"TOPIK:\n{topic}"),
            ],
        )
        writer_tokens += extract_total_tokens(resp)
        draft_v1 = deduplicate_references(strip_think_tags(extract_text_content(resp.content)))
        draft_final = draft_v1
        is_passed = True
        revision_count = 1
    elif arm == "S1":
        resp = _invoke_with_backoff(
            writer_llm,
            [
                SystemMessage(content=WRITER_SYSTEM_PROMPT),
                HumanMessage(content=f"TOPIK:\n{topic}\n\nKONTEKS ASLI:\n{retrieved_context}"),
            ],
        )
        writer_tokens += extract_total_tokens(resp)
        draft_v1 = deduplicate_references(strip_think_tags(extract_text_content(resp.content)))
        draft_final = draft_v1
        is_passed = True
        revision_count = 1
    else:
        # Iterative Writer <-> Reviewer loop (mirrors orchestrator.py while capturing all drafts)
        for attempt in range(1, max_retries + 1):
            revision_count = attempt
            w_user = f"TOPIK:\n{topic}\n\nKONTEKS ASLI:\n{retrieved_context}"
            if revision_notes:
                w_user += (
                    f"\n\nCATATAN REVISI SEBELUMNYA:\n{revision_notes}\n\n"
                    "Tolong perbaiki draf agar mematuhi catatan revisi di atas!"
                )
            w_resp = _invoke_with_backoff(
                writer_llm,
                [SystemMessage(content=WRITER_SYSTEM_PROMPT), HumanMessage(content=w_user)],
            )
            w_tok = extract_total_tokens(w_resp)
            writer_tokens += w_tok
            current_draft = deduplicate_references(strip_think_tags(extract_text_content(w_resp.content)))
            if attempt == 1:
                draft_v1 = current_draft
            draft_final = current_draft

            r_user = (
                f"TOPIK:\n{topic}\n\nKONTEKS ASLI (Kebenaran):\n{retrieved_context}\n\n"
                f"DRAF ARTIKEL:\n{current_draft}"
            )
            r_resp = _invoke_with_backoff(
                reviewer_llm,
                [SystemMessage(content=REVIEWER_SYSTEM_PROMPT), HumanMessage(content=r_user)],
            )
            r_tok = extract_total_tokens(r_resp)
            reviewer_tokens += r_tok
            feedback = strip_think_tags(extract_text_content(r_resp.content))

            passed_now = feedback.upper().startswith("LULUS") or "LULUS" in feedback[:15].upper()
            revision_history.append({
                "iteration": attempt,
                "writer_tokens": w_tok,
                "reviewer_tokens": r_tok,
                "passed": passed_now,
                "feedback": feedback,
                "draft": current_draft,
            })

            if passed_now:
                is_passed = True
                break
            revision_notes = feedback

    total_latency_s = round(time.perf_counter() - t0, 3)

    return {
        "run_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "topic_id": topic_item["id"],
        "genre": topic_item["genre"],
        "topic": topic,
        "split": topic_item.get("split", "in_domain"),
        "difficulty": topic_item.get("difficulty", "standard"),
        "system_arm": arm,
        "writer_model": writer_model_id,
        "reviewer_model": eff_reviewer_id if arm in ("S2", "S3") else None,
        "failover_enabled": False,
        "retrieved_context": retrieved_context,
        "draft_v1": draft_v1,
        "draft_final": draft_final,
        "revision_count": revision_count,
        "is_passed": is_passed,
        "revision_history": revision_history,
        "writer_tokens": writer_tokens,
        "reviewer_tokens": reviewer_tokens,
        "grader_tokens": grader_tokens,
        "total_tokens": writer_tokens + reviewer_tokens + grader_tokens,
        "retrieval_latency_s": retrieval_latency_s,
        "total_latency_s": total_latency_s,
    }


def load_completed_keys(output_jsonl: str) -> set[tuple[str, str, str, str]]:
    """Loads already completed (topic_id, arm, writer_model, reviewer_model) tuples for resume."""
    done = set()
    if not os.path.isfile(output_jsonl):
        return done
    with open(output_jsonl, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                done.add((
                    str(rec.get("topic_id", "")),
                    str(rec.get("system_arm", "")),
                    str(rec.get("writer_model", "")),
                    str(rec.get("reviewer_model", "")),
                ))
            except Exception:
                continue
    return done


def main() -> None:
    parser = argparse.ArgumentParser(description="Run isolated 4-arm SINTA 1 ablation experiment.")
    parser.add_argument("--benchmark", default=DEFAULT_BENCHMARK_PATH, help="Path to benchmark_topics.json")
    parser.add_argument("--output", default=DEFAULT_OUTPUT_JSONL, help="Output JSONL path")
    parser.add_argument("--arms", nargs="+", default=["S0", "S1", "S2", "S3"], choices=["S0", "S1", "S2", "S3"])
    parser.add_argument("--writer-model", default="gemini/gemini-3.5-flash")
    parser.add_argument("--reviewer-model", default="groq/openai/gpt-oss-120b")
    parser.add_argument("--limit", type=int, default=0, help="Optional limit of topics (0 = all)")
    parser.add_argument("--split", choices=["all", "in_domain", "out_of_context"], default="all")
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--cooldown", type=float, default=3.0, help="Seconds between runs")
    parser.add_argument("--no-resume", action="store_true", help="Re-run even if present in output JSONL")
    args = parser.parse_args()

    install_isolated_pgvector_nullpool()
    os.makedirs(os.path.dirname(args.output), exist_ok=True)

    with open(args.benchmark, "r", encoding="utf-8") as f:
        topics = json.load(f)

    if args.split != "all":
        topics = [t for t in topics if t.get("split") == args.split]
    if args.limit > 0:
        topics = topics[: args.limit]

    completed = set() if args.no_resume else load_completed_keys(args.output)
    total_jobs = len(topics) * len(args.arms)
    job_idx = 0

    print(f"=== ISOLATED ABLATION EXPERIMENT RUNNER ===")
    print(f"Topics: {len(topics)} | Arms: {args.arms} | Writer: {args.writer_model} | Cross-Reviewer: {args.reviewer_model}")
    print(f"Output: {args.output} | Already completed (skipped): {len(completed)}")

    for item in topics:
        for arm in args.arms:
            job_idx += 1
            rev_id = args.writer_model if arm == "S2" else (args.reviewer_model if arm == "S3" else None)
            key = (str(item["id"]), arm, args.writer_model, str(rev_id))
            if key in completed:
                print(f"[{job_idx}/{total_jobs}] SKIP {item['id']} | {arm} (sudah ada)")
                continue

            print(f"[{job_idx}/{total_jobs}] RUN  {item['id']} ({item['genre']}) | {arm} | '{item['topic']}'")
            try:
                record = run_single_arm(
                    topic_item=item,
                    arm=arm,
                    writer_model_id=args.writer_model,
                    reviewer_model_id=args.reviewer_model,
                    max_retries=args.max_retries,
                )
                with open(args.output, "a", encoding="utf-8") as out_f:
                    out_f.write(json.dumps(record, ensure_ascii=False) + "\n")
                print(
                    f"   -> Done: passed={record['is_passed']}, rev={record['revision_count']}, "
                    f"tokens={record['total_tokens']}, latency={record['total_latency_s']}s"
                )
            except Exception as exc:
                print(f"   -> ERROR on {item['id']} | {arm}: {exc}")

            if args.cooldown > 0:
                time.sleep(args.cooldown)


if __name__ == "__main__":
    main()
