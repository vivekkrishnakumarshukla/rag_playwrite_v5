from __future__ import annotations

from enterprise_rag_playwright.models.domain import DOMElement, LocatorCandidate

def rank_element_to_locators(element: DOMElement) -> list[LocatorCandidate]:
    candidates: list[LocatorCandidate] = []
    if element.test_id:
        candidates.append(LocatorCandidate(
            locator=f"[data-testid='{element.test_id}']",
            strategy="testid",
            score=0.98,
            reason="Stable data-testid attribute",
            element_text=element.text,
            page_url=element.url,
            element_summary=element.to_dict(),
        ))
    if element.label:
        candidates.append(LocatorCandidate(
            locator=f"page.getByLabel('{element.label}')",
            strategy="label",
            score=0.95,
            reason="Accessible label locator",
            element_text=element.text,
            page_url=element.url,
            element_summary=element.to_dict(),
        ))
    if element.role and (element.text or element.label):
        name = element.text or element.label
        candidates.append(LocatorCandidate(
            locator=f"page.getByRole('{element.role}', {{ name: /{name}/i }})",
            strategy="role",
            score=0.93,
            reason="Role + accessible name locator",
            element_text=element.text,
            page_url=element.url,
            element_summary=element.to_dict(),
        ))
    if element.placeholder:
        candidates.append(LocatorCandidate(
            locator=f"page.getByPlaceholder('{element.placeholder}')",
            strategy="placeholder",
            score=0.88,
            reason="Placeholder based locator",
            element_text=element.text,
            page_url=element.url,
            element_summary=element.to_dict(),
        ))
    if element.element_id:
        candidates.append(LocatorCandidate(
            locator=f"#{element.element_id}",
            strategy="id",
            score=0.84,
            reason="Direct id selector",
            element_text=element.text,
            page_url=element.url,
            element_summary=element.to_dict(),
        ))
    if element.name:
        candidates.append(LocatorCandidate(
            locator=f"[name='{element.name}']",
            strategy="name",
            score=0.82,
            reason="Form name selector",
            element_text=element.text,
            page_url=element.url,
            element_summary=element.to_dict(),
        ))
    if element.text and element.role in {"button", "link"}:
        candidates.append(LocatorCandidate(
            locator=f"page.getByText('{element.text}', {{ exact: true }})",
            strategy="text",
            score=0.77,
            reason="Exact text locator",
            element_text=element.text,
            page_url=element.url,
            element_summary=element.to_dict(),
        ))
    if element.css_path:
        candidates.append(LocatorCandidate(
            locator=f"page.locator('{element.css_path}')",
            strategy="css",
            score=0.58,
            reason="CSS path fallback",
            element_text=element.text,
            page_url=element.url,
            element_summary=element.to_dict(),
        ))
    return sorted(candidates, key=lambda item: item.score, reverse=True)
