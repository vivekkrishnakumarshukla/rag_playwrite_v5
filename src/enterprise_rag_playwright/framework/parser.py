from __future__ import annotations

import re
from pathlib import Path
from typing import List

from enterprise_rag_playwright.models.domain import LocatorDefinition, PageObjectMethod
from enterprise_rag_playwright.utils.files import read_text

METHOD_PATTERN = re.compile(
    r"(?P<indent>^\s*)(?P<async>async\s+)?(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*\((?P<params>[^)]*)\)\s*\{",
    flags=re.MULTILINE,
)
CLASS_PATTERN = re.compile(r"class\s+([A-Za-z0-9_]+)")
LOCATOR_OBJECT_PATTERN = re.compile(
    r"(?P<key>[A-Za-z_][A-Za-z0-9_]*)\s*:\s*(?P<value>[`\"\'].*?[`\"\'])\s*,?",
    flags=re.MULTILINE,
)
LOCATOR_EXPORT_CONST_PATTERN = re.compile(
    r"export\s+const\s+(?P<key>[A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?P<value>[`\"\'].*?[`\"\'])\s*;?",
    flags=re.MULTILINE,
)

def _find_block_end(text: str, start_index: int) -> int:
    depth = 0
    in_string = False
    quote = ""
    escape = False
    for idx in range(start_index, len(text)):
        char = text[idx]
        if in_string:
            if escape:
                escape = False
                continue
            if char == "\\":
                escape = True
                continue
            if char == quote:
                in_string = False
            continue
        if char in ("'", '"', "`"):
            in_string = True
            quote = char
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return idx
    return len(text) - 1

def parse_page_object_methods(file_path: Path) -> List[PageObjectMethod]:
    text = read_text(file_path)
    class_match = CLASS_PATTERN.search(text)
    class_name = class_match.group(1) if class_match else file_path.stem
    methods: List[PageObjectMethod] = []

    for match in METHOD_PATTERN.finditer(text):
        name = match.group("name")
        if name == "constructor":
            continue
        params = [p.strip() for p in match.group("params").split(",") if p.strip()]
        body_start = match.end() - 1
        body_end = _find_block_end(text, body_start)
        body = text[body_start : body_end + 1]
        line_start = text[: match.start()].count("\n") + 1
        line_end = text[: body_end].count("\n") + 1

        comment_window = text[max(0, match.start() - 300) : match.start()]
        comments = [line.strip().lstrip("/").strip() for line in comment_window.splitlines() if line.strip().startswith("//")]
        body_lines = [line.strip() for line in body.splitlines() if line.strip() and line.strip() not in {"{", "}"}]
        is_incomplete = False
        if not body_lines:
            is_incomplete = True
        elif all(line.startswith("//") or line in {"{", "}"} for line in body_lines):
            is_incomplete = True
        elif re.search(r"TODO|write the locator|add locator|pass the url|verify", body, flags=re.IGNORECASE):
            is_incomplete = True

        methods.append(PageObjectMethod(
            class_name=class_name,
            method_name=name,
            file_path=str(file_path),
            body=body,
            comments=comments,
            parameters=params,
            line_start=line_start,
            line_end=line_end,
            is_incomplete=is_incomplete,
        ))
    return methods

def parse_locator_definitions(file_path: Path) -> List[LocatorDefinition]:
    text = read_text(file_path)
    lines = text.splitlines()
    found: List[LocatorDefinition] = []
    for pattern in (LOCATOR_EXPORT_CONST_PATTERN, LOCATOR_OBJECT_PATTERN):
        for match in pattern.finditer(text):
            line_no = text[: match.start()].count("\n") + 1
            prev_line = lines[line_no - 2].strip() if line_no - 2 >= 0 else ""
            comment = prev_line if prev_line.startswith("//") else ""
            found.append(LocatorDefinition(
                key=match.group("key"),
                value=match.group("value"),
                file_path=str(file_path),
                line_number=line_no,
                comment=comment,
            ))
    return found
