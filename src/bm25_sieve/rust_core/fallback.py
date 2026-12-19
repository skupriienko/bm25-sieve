"""Pure-Python fallback algorithms with exact parity to curator-sieve-worker."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any


def _round4(v: float) -> float:
    return round(v, 4)


def ping() -> dict[str, Any]:
    return {"worker": "python-fallback", "version": "1.0.0", "forbid_unsafe": True}


def _tokenize_words(text: str) -> list[str]:
    tokens: list[str] = []
    cur: list[str] = []
    for ch in text:
        if ch.isascii() and ch.isalnum():
            cur.append(ch.lower())
        elif cur:
            tokens.append("".join(cur))
            cur.clear()
    if cur:
        tokens.append("".join(cur))
    return tokens


def _trigram_tf(text: str) -> dict[str, float]:
    norm = "".join(" " if (ch.isascii() and ch.isspace()) else ch.lower() for ch in text)
    if len(norm) < 3:
        return {}
    counts: dict[str, float] = {}
    for i in range(len(norm) - 2):
        tri = norm[i : i + 3]
        counts[tri] = counts.get(tri, 0.0) + 1.0
    return counts


def _cosine_sim(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(va * b[k] for k, va in a.items() if k in b)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    if na <= 1e-12 or nb <= 1e-12:
        return 0.0
    return dot / (na * nb)


def _bm25_scores(docs: list[list[str]], query_tokens: list[str]) -> list[float]:
    n = len(docs)
    if n == 0 or not query_tokens:
        return [0.0] * n
    avg_dl = sum(len(d) for d in docs) / n
    if avg_dl <= 1e-9:
        avg_dl = 1.0

    unique_q: list[str] = []
    seen_q: set[str] = set()
    for q in query_tokens:
        if q not in seen_q:
            seen_q.add(q)
            unique_q.append(q)

    df: dict[str, int] = {}
    for doc in docs:
        doc_set = set(doc)
        for q in unique_q:
            if q in doc_set:
                df[q] = df.get(q, 0) + 1

    k1 = 1.5
    b = 0.75
    scores: list[float] = []
    for doc in docs:
        dl = float(len(doc))
        tf_map = Counter(doc)
        score = 0.0
        for q in unique_q:
            tf = float(tf_map.get(q, 0))
            if tf <= 0.0:
                continue
            doc_freq = float(df.get(q, 0))
            idf = math.log((n - doc_freq + 0.5) / (doc_freq + 0.5) + 1.0)
            num = tf * (k1 + 1.0)
            den = tf + k1 * (1.0 - b + b * (dl / avg_dl))
            score += idf * (num / den)
        scores.append(score)
    return scores


def filter_stream_by_exemplars(
    exemplars: Sequence[Any],
    candidates: Sequence[Any],
    *,
    min_score: float = 0.15,
) -> dict[str, Any]:
    exemplar_joined = " ".join(str(e) for e in exemplars if isinstance(e, str))
    query_tokens = _tokenize_words(exemplar_joined)
    ex_tri = _trigram_tf(exemplar_joined)

    parsed_cands: list[tuple[str, str]] = []
    doc_tokens: list[list[str]] = []
    for idx, item in enumerate(candidates):
        if isinstance(item, Mapping):
            iid = str(item.get("item_id", "")).strip() or f"item-{idx}"
            txt = str(item.get("text", "")).strip()
        elif isinstance(item, str):
            iid = f"item-{idx}"
            txt = item.strip()
        else:
            raise TypeError(f"Candidate at index {idx} must be string or mapping")
        parsed_cands.append((iid, txt))
        doc_tokens.append(_tokenize_words(txt))

    bm25_raw = _bm25_scores(doc_tokens, query_tokens)
    accepted: list[dict[str, Any]] = []
    rejected_ids: list[str] = []

    for i, (iid, txt) in enumerate(parsed_cands):
        b_raw = bm25_raw[i]
        b_norm = b_raw / (b_raw + 1.0) if b_raw > 0.0 else 0.0
        c_tri = _trigram_tf(txt)
        cos = _cosine_sim(ex_tri, c_tri)
        score = _round4(0.5 * b_norm + 0.5 * cos)
        if score >= min_score:
            accepted.append(
                {
                    "item_id": iid,
                    "score": score,
                    "bm25_norm": _round4(b_norm),
                    "trigram_cos": _round4(cos),
                }
            )
        else:
            rejected_ids.append(iid)

    accepted.sort(key=lambda h: (-float(h["score"]), str(h["item_id"])))
    total = len(parsed_cands)
    acc_cnt = len(accepted)
    rej_cnt = len(rejected_ids)
    rej_rate = _round4(rej_cnt / total) if total > 0 else 0.0
    status = "filtered" if acc_cnt > 0 else "empty"

    return {
        "total_candidates": total,
        "accepted_count": acc_cnt,
        "rejected_count": rej_cnt,
        "rejection_rate": rej_rate,
        "accepted": accepted,
        "rejected_ids": rejected_ids,
        "status": status,
    }


def _extract_snippet(content: str, query_tokens: list[str]) -> str:
    lower = content.lower()
    best_pos: int | None = None
    matched_len = 0
    for q in query_tokens:
        pos = lower.find(q)
        if pos != -1 and (best_pos is None or pos < best_pos):
            best_pos = pos
            matched_len = len(q)
    if best_pos is None:
        return content[:120]
    start = max(0, best_pos - 30)
    end = min(len(content), best_pos + matched_len + 60)
    before = content[start:best_pos]
    hit = content[best_pos : min(len(content), best_pos + matched_len)]
    after = content[min(len(content), best_pos + matched_len) : end]
    return f"{before}<<{hit}>>{after}".strip()


def search_prometheus_vault(
    documents: Sequence[Any],
    query: str,
    *,
    top_k: int = 5,
) -> dict[str, Any]:
    if not isinstance(query, str):
        raise TypeError("query must be a string")
    k = max(1, int(top_k))
    q_tokens = _tokenize_words(query)

    parsed_docs: list[tuple[str, str]] = []
    doc_tokens: list[list[str]] = []
    for idx, item in enumerate(documents):
        if not isinstance(item, Mapping):
            raise TypeError(f"Document at index {idx} must be a mapping")
        did = str(item.get("doc_id", "")).strip() or f"doc-{idx}"
        content = str(item.get("content", ""))
        parsed_docs.append((did, content))
        doc_tokens.append(_tokenize_words(content))

    scores = _bm25_scores(doc_tokens, q_tokens)
    hits: list[dict[str, Any]] = []
    for i, (did, content) in enumerate(parsed_docs):
        if scores[i] > 0.0:
            hits.append(
                {
                    "doc_id": did,
                    "score": _round4(scores[i]),
                    "snippet": _extract_snippet(content, q_tokens),
                }
            )
    hits.sort(key=lambda h: (-float(h["score"]), str(h["doc_id"])))
    hits = hits[:k]

    return {
        "query": query,
        "total_docs": len(parsed_docs),
        "hit_count": len(hits),
        "hits": hits,
    }


def resurface_doppelganger(
    notes: Sequence[Any],
    context_text: str,
    *,
    min_age_days: float = 30.0,
    top_k: int = 3,
) -> dict[str, Any]:
    if not isinstance(context_text, str):
        raise TypeError("context_text must be a string")
    min_age = max(0.0, float(min_age_days))
    k = max(1, int(top_k))
    ctx_tri = _trigram_tf(context_text)

    eligible_count = 0
    hits: list[dict[str, Any]] = []
    for idx, item in enumerate(notes):
        if not isinstance(item, Mapping):
            raise TypeError(f"Note at index {idx} must be a mapping")
        nid = str(item.get("note_id", "")).strip() or f"note-{idx}"
        content = str(item.get("content", ""))
        age_days = max(0.0, float(item.get("age_days", 0.0)))
        if age_days < min_age:
            continue
        eligible_count += 1
        n_tri = _trigram_tf(content)
        sim = _cosine_sim(ctx_tri, n_tri)
        age_weight = min(2.0, 1.0 + math.log10(1.0 + age_days / 30.0))
        score = _round4(sim * age_weight)
        if score > 0.0:
            hits.append(
                {
                    "note_id": nid,
                    "age_days": _round4(age_days),
                    "similarity": _round4(sim),
                    "resurface_score": score,
                }
            )

    hits.sort(key=lambda h: (-float(h["resurface_score"]), str(h["note_id"])))
    hits = hits[:k]

    return {
        "eligible_count": eligible_count,
        "resurfaced_count": len(hits),
        "resurfaced": hits,
    }
