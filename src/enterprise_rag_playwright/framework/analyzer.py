from __future__ import annotations

from pathlib import Path
import orjson

from enterprise_rag_playwright.framework.parser import parse_locator_definitions, parse_page_object_methods
from enterprise_rag_playwright.models.domain import FrameworkManifest
from enterprise_rag_playwright.utils.files import iter_files

def analyze_framework(framework_dir: Path) -> FrameworkManifest:
    manifest = FrameworkManifest(framework_dir=str(framework_dir.resolve()))
    for path in iter_files(framework_dir, extensions={".js", ".ts", ".jsx", ".tsx"}):
        normalized = "/".join(path.parts).lower()
        if "/pageobjects/" in normalized:
            manifest.page_object_files.append(str(path))
            manifest.methods.extend(parse_page_object_methods(path))
        elif "/pages/" in normalized:
            manifest.locator_files.append(str(path))
            manifest.locators.extend(parse_locator_definitions(path))

        if "/tests/" in normalized and not manifest.tests_dir:
            manifest.tests_dir = str(path.parent)
        if ("/testfixtures/" in normalized or "/fixtures/" in normalized) and not manifest.fixtures_dir:
            manifest.fixtures_dir = str(path.parent)

    manifest.page_object_files = sorted(set(manifest.page_object_files))
    manifest.locator_files = sorted(set(manifest.locator_files))
    return manifest

def write_manifest(manifest: FrameworkManifest, workspace_dir: Path) -> Path:
    target = workspace_dir / "index" / "framework_manifest.json"
    target.write_bytes(orjson.dumps(manifest.to_dict(), option=orjson.OPT_INDENT_2))
    return target

def load_manifest(workspace_dir: Path) -> FrameworkManifest:
    payload = orjson.loads((workspace_dir / "index" / "framework_manifest.json").read_bytes())
    manifest = FrameworkManifest(
        framework_dir=payload["framework_dir"],
        page_object_files=payload.get("page_object_files", []),
        locator_files=payload.get("locator_files", []),
        tests_dir=payload.get("tests_dir", ""),
        fixtures_dir=payload.get("fixtures_dir", ""),
    )
    from enterprise_rag_playwright.models.domain import PageObjectMethod, LocatorDefinition
    manifest.methods = [PageObjectMethod(**item) for item in payload.get("methods", [])]
    manifest.locators = [LocatorDefinition(**item) for item in payload.get("locators", [])]
    return manifest
