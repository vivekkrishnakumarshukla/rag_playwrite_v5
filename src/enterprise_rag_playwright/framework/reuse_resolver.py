from __future__ import annotations

import re
from typing import List

from enterprise_rag_playwright.models.domain import FrameworkManifest, MethodCandidate, SearchHit, StepAction

def _keywords(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[A-Za-z0-9_]+", text.lower())
        if len(token) > 2 and token not in {"the", "and", "then", "when", "with", "from", "into"}
    }

def resolve_reusable_methods(step: StepAction, manifest: FrameworkManifest, retrieval_hits: List[SearchHit], top_k: int = 5) -> List[MethodCandidate]:
    step_terms = _keywords(" ".join([step.action, step.target, step.raw_text, step.expected, step.page_hint]))
    hit_text = " ".join(hit.chunk.text for hit in retrieval_hits)
    hit_terms = _keywords(hit_text)
    candidates: List[MethodCandidate] = []
    for method in manifest.methods:
        method_terms = _keywords(" ".join([method.method_name] + method.comments + [method.class_name, method.body]))
        overlap = len(step_terms & method_terms)
        hit_overlap = len(method_terms & hit_terms)
        score = 0.0
        if step.action and step.action in method.method_name.lower():
            score += 0.35
        if step.target and any(term in method.method_name.lower() for term in _keywords(step.target)):
            score += 0.25
        score += min(0.3, overlap * 0.06)
        score += min(0.1, hit_overlap * 0.02)
        if method.is_incomplete:
            score -= 0.05
        if score <= 0:
            continue
        candidates.append(MethodCandidate(
            page_object=method.class_name,
            method_name=method.method_name,
            file_path=method.file_path,
            score=round(score, 4),
            reason=f"method={method.method_name} overlap={overlap} hit_overlap={hit_overlap} incomplete={method.is_incomplete}",
            is_incomplete=method.is_incomplete,
        ))
    return sorted(candidates, key=lambda item: item.score, reverse=True)[:top_k]
