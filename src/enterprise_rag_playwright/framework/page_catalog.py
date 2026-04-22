from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlparse

from enterprise_rag_playwright.models.domain import FrameworkManifest, RouteSnapshot

STOPWORDS = {
    "app", "apps", "ui", "web", "page", "pages", "screen", "view", "index", "default", "main"
}


def to_pascal(text: str) -> str:
    tokens = re.findall(r"[A-Za-z0-9]+", text)
    if not tokens:
        return "Home"
    return "".join(token[:1].upper() + token[1:] for token in tokens)


def to_camel(text: str) -> str:
    pascal = to_pascal(text)
    return pascal[:1].lower() + pascal[1:] if pascal else "generated"


def _existing_class_match(manifest: FrameworkManifest | None, haystack: str) -> str | None:
    if not manifest:
        return None
    for page_object in manifest.page_object_files:
        stem = Path(page_object).stem
        lowered = stem.lower()
        base = lowered.replace("page", "")
        if lowered in haystack or (base and base in haystack):
            return stem
    return None


def infer_page_class_name(snapshot: RouteSnapshot, manifest: FrameworkManifest | None = None) -> str:
    haystack = f"{snapshot.url} {snapshot.title}".lower()
    matched = _existing_class_match(manifest, haystack)
    if matched:
        return matched

    if any(token in haystack for token in ["login", "sign in", "signin", "authentication", "auth"]):
        return "LoginPage"
    if any(token in haystack for token in ["inventory", "products", "catalog", "dashboard", "home"]):
        return "HomePage"
    if any(token in haystack for token in ["cart", "basket"]):
        return "CartPage"
    if any(token in haystack for token in ["checkout"]):
        return "CheckoutPage"

    parsed = urlparse(snapshot.url)
    parts = [part for part in parsed.path.split("/") if part and part.lower() not in STOPWORDS]
    source = parts[-1] if parts else (snapshot.title or parsed.netloc or "Home")
    return f"{to_pascal(source)}Page"


def group_snapshots_by_page_class(
    snapshots: list[RouteSnapshot],
    manifest: FrameworkManifest | None = None,
) -> dict[str, list[RouteSnapshot]]:
    grouped: dict[str, list[RouteSnapshot]] = {}
    for snapshot in snapshots:
        class_name = infer_page_class_name(snapshot, manifest=manifest)
        grouped.setdefault(class_name, []).append(snapshot)
    return grouped


def locator_file_for_class(framework_dir: Path, manifest: FrameworkManifest, class_name: str) -> Path:
    target_base = class_name.lower().replace("page", "")
    for locator_file in manifest.locator_files:
        stem = Path(locator_file).stem.lower().replace(".locators", "")
        stem_base = stem.replace("page", "")
        if stem == class_name.lower() or stem_base == target_base or target_base in stem:
            return Path(locator_file)
    return framework_dir / "pages" / f"{class_name}.js"


def page_object_file_for_class(framework_dir: Path, manifest: FrameworkManifest, class_name: str) -> Path:
    for page_object in manifest.page_object_files:
        if Path(page_object).stem.lower() == class_name.lower():
            return Path(page_object)
    return framework_dir / "pageObjects" / f"{class_name}.js"
