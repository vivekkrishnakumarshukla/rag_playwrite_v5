from __future__ import annotations

import re
from typing import Iterable, List

from enterprise_rag_playwright.dom.locator_ranker import rank_element_to_locators
from enterprise_rag_playwright.models.domain import LocatorCandidate, RouteSnapshot, StepAction

def _terms(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[A-Za-z0-9_+]+", text.lower())
        if len(token) > 1 and token not in {"the", "and", "to", "on", "of", "a", "an"}
    }

def resolve_locator_candidates(step: StepAction, snapshots: Iterable[RouteSnapshot], top_k: int = 6) -> List[LocatorCandidate]:
    step_terms = _terms(" ".join([step.raw_text, step.target, step.expected, step.value, step.page_hint]))
    ranked: list[LocatorCandidate] = []
    for snap in snapshots:
        for element in snap.elements:
            haystack = " ".join([
                element.tag, element.role, element.text, element.label, element.placeholder,
                element.element_id, element.name, " ".join(element.options), snap.title, snap.url,
            ]).lower()
            overlap = len(step_terms & _terms(haystack))
            if overlap == 0:
                continue
            for candidate in rank_element_to_locators(element):
                candidate.score = round(candidate.score + min(0.2, overlap * 0.03), 4)
                candidate.reason = f"{candidate.reason}; semantic_overlap={overlap}"
                ranked.append(candidate)

    ranked.sort(key=lambda item: item.score, reverse=True)
    deduped: list[LocatorCandidate] = []
    seen = set()
    for item in ranked:
        if item.locator in seen:
            continue
        seen.add(item.locator)
        deduped.append(item)
        if len(deduped) >= top_k:
            break
    return deduped
