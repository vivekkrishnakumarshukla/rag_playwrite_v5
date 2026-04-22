from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

import orjson

from enterprise_rag_playwright.framework.page_catalog import group_snapshots_by_page_class, locator_file_for_class
from enterprise_rag_playwright.framework.patcher import append_locator, ensure_locator_file
from enterprise_rag_playwright.models.domain import DOMElement, FrameworkManifest, RouteSnapshot


def _clean_text(text: str, limit: int = 80) -> str:
    value = re.sub(r"\s+", " ", text or "").strip()
    return value[:limit]


def _element_base_name(element: DOMElement) -> str:
    candidates = [element.test_id, element.element_id, element.name, element.label, element.placeholder, element.text]
    for candidate in candidates:
        value = _clean_text(candidate)
        if value:
            return value
    return f"{element.tag}_{element.role or 'element'}"


def _to_camel(text: str) -> str:
    tokens = re.findall(r"[A-Za-z0-9]+", text)
    if not tokens:
        return "generatedLocator"
    head, *tail = tokens[:6]
    return head[:1].lower() + head[1:] + "".join(token[:1].upper() + token[1:] for token in tail)


def _locator_suffix(element: DOMElement) -> str:
    if element.tag == "button" or element.role == "button":
        return "Button"
    if element.tag == "a" or element.role == "link":
        return "Link"
    if element.tag == "select" or element.role == "combobox":
        return "Select"
    if element.input_type == "checkbox" or element.role == "checkbox":
        return "Checkbox"
    if element.input_type == "radio" or element.role == "radio":
        return "Radio"
    if element.tag == "textarea":
        return "Textarea"
    if element.tag == "input":
        return "Input"
    if element.text and len(element.text) <= 60:
        return "Text"
    return "Locator"


def _best_selector(element: DOMElement) -> tuple[str, str]:
    if element.test_id:
        return f"[data-testid='{element.test_id}']", "testid"
    if element.element_id:
        return f"#{element.element_id}", "id"
    if element.name:
        return f"[name='{element.name}']", "name"
    if element.placeholder and element.tag in {"input", "textarea"}:
        escaped = element.placeholder.replace("'", "\\'")
        return f"[placeholder='{escaped}']", "placeholder"
    if element.css_path:
        return element.css_path, "css"
    return "", "none"


def _route_weight(snapshot: RouteSnapshot) -> int:
    path_depth = len([part for part in snapshot.url.split("/") if part])
    return path_depth + len(snapshot.elements)


def _dedupe_elements(elements: Iterable[tuple[RouteSnapshot, DOMElement]]) -> list[tuple[RouteSnapshot, DOMElement]]:
    seen: set[tuple[str, str, str, str]] = set()
    result: list[tuple[RouteSnapshot, DOMElement]] = []
    for snapshot, element in sorted(elements, key=lambda item: _route_weight(item[0]), reverse=True):
        selector, _ = _best_selector(element)
        fingerprint = (selector, _clean_text(element.text), _clean_text(element.label), _clean_text(element.placeholder))
        if not selector or fingerprint in seen:
            continue
        seen.add(fingerprint)
        result.append((snapshot, element))
    return result


def materialize_page_catalogs(
    framework_dir: Path,
    manifest: FrameworkManifest,
    snapshots: list[RouteSnapshot],
    report_dir: Path | None = None,
) -> list[dict]:
    grouped = group_snapshots_by_page_class(snapshots, manifest=manifest)
    decisions: list[dict] = []

    for class_name, page_snapshots in grouped.items():
        locator_file = locator_file_for_class(framework_dir, manifest, class_name)
        ensure_locator_file(locator_file)
        used_keys: set[str] = set()
        flattened = [(snapshot, element) for snapshot in page_snapshots for element in snapshot.elements if element.visible]
        for snapshot, element in _dedupe_elements(flattened):
            selector, strategy = _best_selector(element)
            if not selector:
                continue
            key = _to_camel(_element_base_name(element)) + _locator_suffix(element)
            original_key = key
            counter = 2
            while key in used_keys:
                key = f"{original_key}{counter}"
                counter += 1
            used_keys.add(key)
            comment = " | ".join(
                item for item in [snapshot.title or class_name, snapshot.url, f"strategy={strategy}", _clean_text(element.text or element.label or element.placeholder or element.name)] if item
            )
            append_locator(locator_file, key, selector, comment=comment)
            decisions.append(
                {
                    "page_class": class_name,
                    "locator_file": str(locator_file),
                    "locator_key": key,
                    "selector": selector,
                    "strategy": strategy,
                    "url": snapshot.url,
                    "tag": element.tag,
                    "role": element.role,
                }
            )

    if report_dir:
        report_dir.mkdir(parents=True, exist_ok=True)
        (report_dir / "page_catalog_report.json").write_bytes(orjson.dumps(decisions, option=orjson.OPT_INDENT_2))
    return decisions
