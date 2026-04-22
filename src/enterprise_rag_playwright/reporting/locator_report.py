from __future__ import annotations

from pathlib import Path

import orjson
import yaml

from enterprise_rag_playwright.dom.locator_ranker import rank_element_to_locators
from enterprise_rag_playwright.models.domain import RouteSnapshot
from enterprise_rag_playwright.utils.files import write_text


def build_locator_report(snapshots: list[RouteSnapshot]) -> dict:
    routes = []
    for snap in snapshots:
        entries = []
        for element in snap.elements:
            candidates = rank_element_to_locators(element)[:4]
            entries.append(
                {
                    "tag": element.tag,
                    "role": element.role,
                    "text": element.text,
                    "label": element.label,
                    "placeholder": element.placeholder,
                    "name": element.name,
                    "element_id": element.element_id,
                    "test_id": element.test_id,
                    "css_path": element.css_path,
                    "visible": element.visible,
                    "recommended_locators": [candidate.to_dict() for candidate in candidates],
                }
            )
        routes.append({"url": snap.url, "title": snap.title, "elements": entries})
    return {"route_count": len(routes), "routes": routes}


def write_locator_reports(snapshots: list[RouteSnapshot], output_dir: Path) -> tuple[Path, Path, Path]:
    payload = build_locator_report(snapshots)
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "locator_report.json"
    yaml_path = output_dir / "locator_report.yaml"
    md_path = output_dir / "locator_report.md"
    json_path.write_bytes(orjson.dumps(payload, option=orjson.OPT_INDENT_2))
    yaml_path.write_text(yaml.safe_dump(payload, sort_keys=False, allow_unicode=True), encoding="utf-8")

    lines = ["# Locator Report", ""]
    for route in payload["routes"]:
        lines.append(f"## {route['title'] or route['url']}")
        lines.append(route["url"])
        lines.append("")
        for item in route["elements"][:80]:
            summary = item["text"] or item["label"] or item["placeholder"] or item["name"] or item["css_path"]
            lines.append(f"- {item['tag']} / {item['role'] or 'n/a'} / {summary}")
            for cand in item["recommended_locators"][:3]:
                lines.append(f"  - {cand['strategy']}: `{cand['locator']}` ({cand['score']})")
        lines.append("")
    write_text(md_path, "\n".join(lines))
    return json_path, yaml_path, md_path
