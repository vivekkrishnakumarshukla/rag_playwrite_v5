from __future__ import annotations

from enterprise_rag_playwright.models.domain import GenerationDecision

def summarize_coverage(decisions) -> dict:
    decisions = list(decisions)
    total = len(decisions)
    reuse = sum(1 for item in decisions if item.decision_type == "reuse")
    patched = sum(1 for item in decisions if item.decision_type == "patch_or_create")
    direct = sum(1 for item in decisions if item.decision_type == "direct_playwright")
    unmapped = sum(1 for item in decisions if item.is_unmapped)
    return {
        "total_steps": total,
        "reused_steps": reuse,
        "patched_or_created_steps": patched,
        "direct_playwright_steps": direct,
        "unmapped_steps": unmapped,
        "coverage_percent": round(((total - unmapped) / total) * 100, 2) if total else 0.0,
    }
