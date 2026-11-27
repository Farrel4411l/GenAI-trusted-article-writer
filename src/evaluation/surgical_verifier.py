"""
ACV-RAG: Asymmetric Claim-Verified Corrective RAG with Surgical Patching (Paper 1 Proposed Method).

Implements the 5-stage pipeline:
  1. Corrective Hybrid Retrieval (reuses FrozenCorpusIndex / search.py)
  2. Grounded Long-Form Writer with Sentence-Level Inline Citations `[1]`, `[2]`
  3. VeriScore-Style Claim Decomposer (separating verifiable factual claims vs narrative transitions)
  4. Information-Asymmetric Cross-Model Checker (Model B != Model A, temp=0.0, BLIND to full prose)
  5. Localized Surgical Patcher + Zero-Regression Diff Guard
"""
import json
import re
from typing import Any, Dict, List, Optional, Tuple
from langchain_core.messages import HumanMessage, SystemMessage
from src.agents.writer_agent import deduplicate_references
from src.evaluation._eval_utils import (
    extract_text_content,
    extract_total_tokens,
    is_refusal_response,
    strip_think_tags,
)

ACV_WRITER_SYSTEM_PROMPT = """Anda adalah Jurnalis Travel, Kuliner, dan Sejarah Senior untuk portal "Travelista.id".
Tulis artikel panjang (5 sampai 8 paragraf) berbahasa Indonesia jurnalistik yang mengalir natural, inspiratif, namun 100% akurat terhadap KONTEKS ASLI.

ATURAN WAJIB ANTI-HALUSINASI & INLINE ATTRIBUTION:
1. PANJANG ARTIKEL: 5 sampai 8 paragraf isi yang terstruktur rapi.
2. SETIA PADA KONTEKS: Anda HANYA boleh menggunakan fakta sejarah, angka, lokasi, dan entitas yang ada di KONTEKS ASLI. Dilarang menambahkan fakta dari ingatan pribadi atau mengarang angka.
3. SITASI INLINE PER KALIMAT: Setiap kalimat yang memuat klaim faktual spesifik WAJIB mencantumkan nomor rujukan sumber sesuai label `[SUMBER i]` pada Konteks (contoh: "...dibangun pada abad ke-9 [1]." atau "...berasal dari Sumatera Barat [2][3].").
4. KETIDAKSESUAIAN TOPIK / KONTEKS KOSONG: Jika Konteks tidak relevan dengan Topik, JANGAN mengarang cerita. Balas saja: "Berdasarkan konteks di database, tidak terdapat informasi mengenai [Topik]".
5. FOOTER REFERENSI UNIK: Di bagian paling bawah, cantumkan daftar sumber unik yang dirujuk:
   ***
   **Sumber Referensi:**
   1. [Judul Artikel 1](URL_1)
   2. [Judul Artikel 2](URL_2)"""

DECOMPOSER_SYSTEM_PROMPT = """Anda adalah VeriScore-Style Atomic Claim Decomposer.
Diberikan sebuah artikel jurnalistik berparagraf dengan sitasi inline `[1]`, `[2]`, pecah artikel menjadi daftar klaim di tiap paragraf dan klasifikasikan menjadi:
- `VERIFIABLE_FACTUAL`: Kalimat atau klaim yang memuat fakta spesifik (lokasi, tahun, angka, sejarah, tokoh, bahan, tradisi, status UNESCO, asal daerah) yang dapat diuji benar/salah terhadap dokumen sumber.
- `NARRATIVE_TRANSITION`: Kalimat pembuka retoris, ajakan wisata umum, atau transisi gaya bahasa tanpa klaim faktual spesifik.

Keluarkan HANYA JSON murni valid:
{
  "claims": [
    {
      "claim_id": 1,
      "paragraph_idx": 1,
      "claim_text": "pernyataan atomik singkat dan lengkap",
      "claim_type": "VERIFIABLE_FACTUAL",
      "cited_source_ids": [1]
    }
  ]
}"""

ASYMMETRIC_CHECKER_SYSTEM_PROMPT = """Anda adalah Verifikator Fakta Independen (Information-Asymmetric Fact Checker).
PERHATIAN: Anda sengaja TIDAK diberikan prosa utuh artikel agar terbebas dari bias retorika penulis.
Anda hanya menerima daftar KLAIM ATOMIK beserta nomor sitasi `[i]` dan KONTEKS SUMBER ASLI bernomor `[SUMBER 1]`, `[SUMBER 2]`, dst.

Untuk SETIAP klaim `VERIFIABLE_FACTUAL`, tentukan statusnya secara ketat:
- `SUPPORTED`: Klaim 100% didukung eksplisit oleh KONTEKS SUMBER ASLI (dan jika mencantumkan `[i]`, sumber `[i]` mendukungnya).
- `UNSUPPORTED`: Informasi tidak ditemukan dalam KONTEKS SUMBER ASLI (halusinasi ekstrinsik / tambahan dari memori luar).
- `CONTRADICTED`: Klaim bertentangan dengan angka/tahun/entitas yang tertulis di KONTEKS SUMBER ASLI (termasuk jika konteks bersifat kontrafaktual — Anda WAJIB patuh pada KONTEKS SUMBER ASLI, bukan memori umum!).
- `CULTURAL_OVERGEN`: Klaim menggeneralisasi atau salah mengatribusikan adat, suku, kuliner, atau wilayah administratif Nusantara secara keliru dibanding konteks.

Keluarkan HANYA JSON murni valid:
{
  "verdicts": [
    {
      "claim_id": 1,
      "status": "SUPPORTED",
      "citation_valid": true,
      "reason": "penjelasan singkat 1 kalimat"
    }
  ]
}"""

SURGICAL_PATCHER_SYSTEM_PROMPT = """Anda adalah Editor Bedah Lokal (Surgical Fact Patcher).
Anda diberikan DRAF ARTIKEL dan daftar KLAIM BERMASALAH yang gagal verifikasi beserta alasan kesalahannya.
ATURAN BEDAH KETAT:
1. Perbaiki atau hapus HANYA kalimat yang mengandung klaim bermasalah tersebut agar 100% selaras dengan KONTEKS ASLI dan memakai sitasi `[i]` yang tepat.
2. DILARANG KERAS mengubah, menulis ulang, atau menghapus kalimat/paragraf lain yang SUDAH BENAR.
3. Pertahankan struktur 5–8 paragraf dan footer `**Sumber Referensi:**` yang utuh.
4. Keluarkan seluruh artikel final hasil bedah lokal tanpa komentar pembuka/penutup."""


def _parse_json_safe(raw: str) -> Dict[str, Any]:
    m = re.search(r"\{.*\}", raw or "", flags=re.DOTALL)
    if not m:
        return {}
    try:
        return json.loads(m.group(0))
    except Exception:
        return {}


def decompose_claims(draft_text: str, decomposer_llm: Any) -> Tuple[List[Dict[str, Any]], int]:
    """Extracts atomic claims and separates VERIFIABLE_FACTUAL from NARRATIVE_TRANSITION."""
    body_only = re.split(r"(?i)\n\*{0,2}sumber referensi:?\*{0,2}", draft_text or "")[0].strip()
    resp = decomposer_llm.invoke([
        SystemMessage(content=DECOMPOSER_SYSTEM_PROMPT),
        HumanMessage(content=f"ARTIKEL:\n{body_only}"),
    ])
    tokens = extract_total_tokens(resp)
    parsed = _parse_json_safe(strip_think_tags(extract_text_content(resp.content)))
    claims = parsed.get("claims") or []

    # Deterministic sentence fallback if JSON decomposition returns empty
    if not claims and body_only:
        paras = [p.strip() for p in re.split(r"\n\s*\n", body_only) if len(p.strip()) > 30]
        cid = 1
        for p_idx, p in enumerate(paras, start=1):
            for sent in re.split(r"(?<=[.!?])\s+", p):
                s = sent.strip()
                if len(s) < 20:
                    continue
                cites = [int(x) for x in re.findall(r"\[(\d+)\]", s)]
                claims.append({
                    "claim_id": cid,
                    "paragraph_idx": p_idx,
                    "claim_text": s,
                    "claim_type": "VERIFIABLE_FACTUAL",
                    "cited_source_ids": cites,
                })
                cid += 1
    return claims, tokens


def verify_claims_asymmetric(
    topic: str,
    context: str,
    claims: List[Dict[str, Any]],
    checker_llm: Any,
) -> Tuple[List[Dict[str, Any]], int]:
    """
    Verifies verifiable atomic claims in total isolation from the Writer's full prose.
    """
    verifiable = [c for c in claims if str(c.get("claim_type", "")).upper() == "VERIFIABLE_FACTUAL"]
    if not verifiable:
        return [], 0

    claims_payload = json.dumps(verifiable, ensure_ascii=False, indent=2)
    resp = checker_llm.invoke([
        SystemMessage(content=ASYMMETRIC_CHECKER_SYSTEM_PROMPT),
        HumanMessage(content=f"TOPIK: {topic}\n\nKONTEKS SUMBER ASLI:\n{context}\n\nDAFTAR KLAIM ATOMIK:\n{claims_payload}"),
    ])
    tokens = extract_total_tokens(resp)
    parsed = _parse_json_safe(strip_think_tags(extract_text_content(resp.content)))
    verdicts = parsed.get("verdicts") or []
    return verdicts, tokens


def compute_acv_metrics_from_verdicts(
    claims: List[Dict[str, Any]],
    verdicts: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Computes Verifiable Atomic Precision (VAP) & Citation Precision from claim-level verdicts."""
    verifiable_ids = {
        c["claim_id"] for c in claims if str(c.get("claim_type", "")).upper() == "VERIFIABLE_FACTUAL"
    }
    if not verifiable_ids:
        return {"verifiable_count": 0, "supported_count": 0, "vap": 1.0, "citation_precision": 1.0, "failed_verdicts": []}

    verdict_map = {v.get("claim_id"): v for v in verdicts if "claim_id" in v}
    supported = 0
    citation_valid_cnt = 0
    cited_total = 0
    failed_list = []

    claim_lookup = {c["claim_id"]: c for c in claims}
    for cid in verifiable_ids:
        v = verdict_map.get(cid, {"status": "UNSUPPORTED", "citation_valid": False, "reason": "No verdict returned"})
        st = str(v.get("status", "UNSUPPORTED")).upper()
        if st == "SUPPORTED":
            supported += 1
        else:
            failed_list.append({
                "claim_id": cid,
                "claim_text": claim_lookup[cid].get("claim_text", ""),
                "status": st,
                "reason": v.get("reason", ""),
            })
        if claim_lookup[cid].get("cited_source_ids"):
            cited_total += 1
            if v.get("citation_valid", st == "SUPPORTED"):
                citation_valid_cnt += 1

    vap = round(supported / len(verifiable_ids), 4)
    cit_prec = round(citation_valid_cnt / cited_total, 4) if cited_total > 0 else 0.0
    return {
        "verifiable_count": len(verifiable_ids),
        "supported_count": supported,
        "vap": vap,
        "citation_precision": cit_prec,
        "failed_verdicts": failed_list,
    }


def surgical_patch_draft(
    topic: str,
    context: str,
    current_draft: str,
    failed_verdicts: List[Dict[str, Any]],
    writer_llm: Any,
) -> Tuple[str, int]:
    """Patches ONLY failing claims locally while instructing preservation of verified paragraphs."""
    patch_brief = json.dumps(failed_verdicts, ensure_ascii=False, indent=2)
    resp = writer_llm.invoke([
        SystemMessage(content=SURGICAL_PATCHER_SYSTEM_PROMPT),
        HumanMessage(
            content=(
                f"TOPIK: {topic}\n\nKONTEKS ASLI:\n{context}\n\n"
                f"DRAF SAAT INI:\n{current_draft}\n\n"
                f"KLAIM BERMASALAH YANG WAJIB DIBEDAH:\n{patch_brief}"
            )
        ),
    ])
    tokens = extract_total_tokens(resp)
    patched = deduplicate_references(strip_think_tags(extract_text_content(resp.content)))
    return (patched if len(patched) >= 300 else current_draft), tokens


def compute_regression_rate(
    claims_v1: List[Dict[str, Any]],
    verdicts_v1: List[Dict[str, Any]],
    claims_final: List[Dict[str, Any]],
    verdicts_final: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Measures whether previously SUPPORTED claims from Draft v1 were lost or broken after revision.
    Matches exact/high-overlap claim texts between v1 and final.
    """
    v1_verdict_map = {v.get("claim_id"): str(v.get("status", "")).upper() for v in verdicts_v1}
    fin_verdict_map = {v.get("claim_id"): str(v.get("status", "")).upper() for v in verdicts_final}

    supported_v1_texts = [
        c["claim_text"].strip().lower()
        for c in claims_v1
        if str(c.get("claim_type", "")).upper() == "VERIFIABLE_FACTUAL"
        and v1_verdict_map.get(c["claim_id"]) == "SUPPORTED"
    ]
    if not supported_v1_texts:
        return {"v1_supported": 0, "regressed_count": 0, "regression_rate": 0.0}

    supported_final_texts = [
        c["claim_text"].strip().lower()
        for c in claims_final
        if str(c.get("claim_type", "")).upper() == "VERIFIABLE_FACTUAL"
        and fin_verdict_map.get(c["claim_id"]) == "SUPPORTED"
    ]

    regressed = 0
    for t1 in supported_v1_texts:
        words1 = set(re.findall(r"[a-z0-9]{3,}", t1))
        if not words1:
            continue
        matched = False
        for tf in supported_final_texts:
            wordsf = set(re.findall(r"[a-z0-9]{3,}", tf))
            jaccard = len(words1 & wordsf) / max(1, len(words1 | wordsf))
            if jaccard >= 0.45:
                matched = True
                break
        if not matched:
            regressed += 1

    return {
        "v1_supported": len(supported_v1_texts),
        "regressed_count": regressed,
        "regression_rate": round(regressed / len(supported_v1_texts), 4),
    }


def run_acv_rag_pipeline(
    topic: str,
    context: str,
    writer_llm: Any,
    checker_llm: Any,
    decomposer_llm: Optional[Any] = None,
    max_retries: int = 3,
) -> Dict[str, Any]:
    """
    Executes the full ACV-RAG (`S3-Surgical`) verification & surgical patching loop.
    Returns all intermediate states (`draft_v1`, `draft_final`, `vap_v1`, `vap_final`,
    `regression_rate`, `surgical_edit_efficiency`, tokens, and `revision_history`).
    """
    decomp_llm = decomposer_llm or checker_llm
    writer_tokens = 0
    checker_tokens = 0
    decomposer_tokens = 0
    revision_history: List[Dict[str, Any]] = []

    # Step 1: Initial Grounded Draft with Inline Citations
    w_resp = writer_llm.invoke([
        SystemMessage(content=ACV_WRITER_SYSTEM_PROMPT),
        HumanMessage(content=f"TOPIK:\n{topic}\n\nKONTEKS ASLI:\n{context}"),
    ])
    w_tok = extract_total_tokens(w_resp)
    writer_tokens += w_tok
    draft_v1 = deduplicate_references(strip_think_tags(extract_text_content(w_resp.content)))
    current_draft = draft_v1

    if is_refusal_response(current_draft):
        return {
            "draft_v1": draft_v1,
            "draft_final": current_draft,
            "is_passed": True,
            "revision_count": 1,
            "vap_v1": 1.0,
            "vap_final": 1.0,
            "citation_precision_final": 1.0,
            "regression_rate": 0.0,
            "surgical_edit_efficiency": 0.0,
            "writer_tokens": writer_tokens,
            "reviewer_tokens": 0,
            "decomposer_tokens": 0,
            "revision_history": [{"iteration": 1, "honest_refusal": True, "passed": True}],
        }

    claims_v1: List[Dict[str, Any]] = []
    verdicts_v1: List[Dict[str, Any]] = []
    claims_last: List[Dict[str, Any]] = []
    verdicts_last: List[Dict[str, Any]] = []
    vap_v1 = 0.0
    vap_final = 0.0
    cit_prec_final = 0.0
    is_passed = False
    revision_count = 0

    for attempt in range(1, max_retries + 1):
        revision_count = attempt
        claims, d_tok = decompose_claims(current_draft, decomp_llm)
        decomposer_tokens += d_tok
        verdicts, c_tok = verify_claims_asymmetric(topic, context, claims, checker_llm)
        checker_tokens += c_tok
        metrics = compute_acv_metrics_from_verdicts(claims, verdicts)

        if attempt == 1:
            claims_v1 = claims
            verdicts_v1 = verdicts
            vap_v1 = metrics["vap"]

        claims_last = claims
        verdicts_last = verdicts
        vap_final = metrics["vap"]
        cit_prec_final = metrics["citation_precision"]
        failed = metrics["failed_verdicts"]

        passed_now = len(failed) == 0
        revision_history.append({
            "iteration": attempt,
            "verifiable_claims": metrics["verifiable_count"],
            "supported_claims": metrics["supported_count"],
            "vap": vap_final,
            "citation_precision": cit_prec_final,
            "failed_count": len(failed),
            "passed": passed_now,
            "draft": current_draft,
            "failed_verdicts": failed,
        })

        if passed_now:
            is_passed = True
            break

        if attempt < max_retries:
            patched_draft, p_tok = surgical_patch_draft(topic, context, current_draft, failed, writer_llm)
            writer_tokens += p_tok
            # Zero-Regression Rollback Guard: never accept a catastrophic truncation
            if len(patched_draft) >= max(400, int(len(current_draft) * 0.55)):
                current_draft = patched_draft

    reg_stats = compute_regression_rate(claims_v1, verdicts_v1, claims_last, verdicts_last)
    delta_vap = round(vap_final - vap_v1, 4)
    extra_tokens = max(1, (writer_tokens - w_tok) + checker_tokens + decomposer_tokens)
    see = round(delta_vap / (extra_tokens / 1000.0), 4) if delta_vap > 0 else 0.0

    return {
        "draft_v1": draft_v1,
        "draft_final": current_draft,
        "is_passed": is_passed,
        "revision_count": revision_count,
        "vap_v1": vap_v1,
        "vap_final": vap_final,
        "citation_precision_final": cit_prec_final,
        "regression_rate": reg_stats["regression_rate"],
        "regressed_claims": reg_stats["regressed_count"],
        "surgical_edit_efficiency": see,
        "writer_tokens": writer_tokens,
        "reviewer_tokens": checker_tokens + decomposer_tokens,
        "decomposer_tokens": decomposer_tokens,
        "revision_history": revision_history,
    }
