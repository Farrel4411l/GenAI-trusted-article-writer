"""Shared helpers for the isolated research evaluation suite."""
import os
import re
from typing import Any, Dict, Optional, Tuple
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from src.agents.llm_factory import _build_raw_llm

load_dotenv()


def extract_text_content(content: Any) -> str:
    """Normalizes string or list-of-blocks LLM message content to plain text."""
    if content is None:
        return ""
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(parts).strip()
    return str(content).strip()


def extract_total_tokens(response: Any) -> int:
    """Extracts total_tokens across LangChain providers (Gemini, Groq, Cohere, OpenAI)."""
    if hasattr(response, "usage_metadata") and response.usage_metadata:
        val = response.usage_metadata.get("total_tokens")
        if val:
            return int(val)
    if hasattr(response, "response_metadata") and response.response_metadata:
        meta = response.response_metadata
        if "token_usage" in meta and isinstance(meta["token_usage"], dict):
            return int(meta["token_usage"].get("total_tokens", 0))
        if "meta" in meta and isinstance(meta["meta"], dict):
            billed = meta["meta"].get("billed_units") or meta["meta"].get("tokens") or {}
            if isinstance(billed, dict):
                return int(billed.get("input_tokens", 0)) + int(billed.get("output_tokens", 0))
    return 0


def build_strict_llm(
    model_identifier: str,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
):
    """
    Instantiates an exact raw ChatModel WITHOUT cross-provider failover,
    ensuring experimental reproducibility for academic benchmarking.
    Supports `openai/<model>` in addition to `gemini/`, `groq/`, `cohere/`, `openrouter/`.
    """
    if "/" in model_identifier:
        provider, model_name = model_identifier.split("/", 1)
    else:
        provider, model_name = "gemini", model_identifier

    if provider.lower() == "openai":
        kwargs: Dict[str, Any] = {
            "model": model_name,
            "temperature": 0.0 if temperature is None else temperature,
            "api_key": os.getenv("OPENAI_API_KEY"),
        }
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens
        return ChatOpenAI(**kwargs)

    return _build_raw_llm(model_identifier, temperature=temperature, max_tokens=max_tokens)


def install_isolated_pgvector_nullpool() -> None:
    """
    Applies in-memory NullPool patch to `src.retriever.search.get_vectorstore`
    during research runs without editing `src/retriever/search.py`.
    """
    try:
        from sqlalchemy.pool import NullPool
        from langchain_community.vectorstores import PGVector
        import src.retriever.search as search_mod

        if getattr(search_mod, "_research_nullpool_installed", False):
            return

        _shared_store = {"instance": None}

        def _research_get_vectorstore():
            if _shared_store["instance"] is not None:
                return _shared_store["instance"]
            if not search_mod.DATABASE_URL:
                raise ValueError("DATABASE_URL tidak disetel di .env")
            _shared_store["instance"] = PGVector(
                collection_name=search_mod.COLLECTION_NAME,
                connection_string=search_mod.DATABASE_URL,
                embedding_function=search_mod.get_embeddings(),
                engine_args={"poolclass": NullPool},
                create_extension=False,
            )
            return _shared_store["instance"]

        search_mod.get_vectorstore = _research_get_vectorstore
        search_mod._research_nullpool_installed = True
    except Exception as exc:
        print(f"[Research Eval] Info NullPool patch dilewati: {exc}")


def strip_think_tags(text: str) -> str:
    """Removes reasoning `<think>...</think>` blocks if leaked by reasoning models."""
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL | re.IGNORECASE).strip()


def is_refusal_response(text: str) -> bool:
    """Detects whether the generated output states insufficient context rather than fabricating."""
    low = (text or "").lower()[:600]
    markers = (
        "tidak terdapat informasi",
        "tidak ada informasi",
        "konteks tidak menyediakan",
        "tidak ada di database",
        "tidak memiliki informasi",
        "mohon maaf, saya tidak",
    )
    return any(m in low for m in markers)
