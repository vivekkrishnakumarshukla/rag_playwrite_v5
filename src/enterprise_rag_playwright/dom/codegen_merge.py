from __future__ import annotations

import re
from pathlib import Path

from enterprise_rag_playwright.framework.patcher import append_method
from enterprise_rag_playwright.utils.files import read_text

ACTION_PATTERN = re.compile(r"await\s+page\.(?P<expr>.*?);")

def merge_codegen_file(recorded_file: Path, page_object_file: Path, method_name: str = "playwrightCodegenFlow") -> None:
    text = read_text(recorded_file)
    body_lines: list[str] = ["{"]
    for line in text.splitlines():
        match = ACTION_PATTERN.search(line)
        if not match:
            continue
        expr = match.group("expr")
        body_lines.append(f"    await this.page.{expr};")
    body_lines.append("  }")
    append_method(page_object_file, method_name, [], "\n".join(body_lines))
