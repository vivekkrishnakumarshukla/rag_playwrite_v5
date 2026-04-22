from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from enterprise_rag_playwright.utils.files import iter_files

def categorize_file(path: Path) -> str:
    normalized = "/".join(path.parts).lower()
    if "/pageobjects/" in normalized:
        return "page_object"
    if "/pages/" in normalized:
        return "locator_page"
    if "/tests/" in normalized:
        return "test"
    if "/testfixtures/" in normalized or "/fixtures/" in normalized:
        return "fixture"
    if "/utils/" in normalized:
        return "utility"
    if path.suffix.lower() in {".md", ".txt"}:
        return "document"
    return "code"

def scan_framework_files(framework_dir: Path) -> List[Dict[str, str]]:
    files: List[Dict[str, str]] = []
    for path in iter_files(framework_dir):
        files.append(
            {
                "file_path": str(path),
                "relative_path": str(path.relative_to(framework_dir)),
                "category": categorize_file(path),
            }
        )
    return sorted(files, key=lambda item: item["relative_path"])
