from __future__ import annotations
import os
import re
from pathlib import Path

from enterprise_rag_playwright.framework.patcher import append_method, derive_locator_export_name, ensure_expect_import, ensure_locator_import
from enterprise_rag_playwright.models.domain import FrameworkManifest
from enterprise_rag_playwright.utils.files import read_text, write_text


def _ensure_page_object_file(page_object_file: Path, locator_file: Path) -> None:
    if page_object_file.exists():
        return
    export_name = derive_locator_export_name(locator_file)
    #module_path = locator_file.relative_to(page_object_file.parent).as_posix()
    module_path = os.path.relpath(locator_file, start=page_object_file.parent).replace("\\", "/")
    if not module_path.startswith("."):
        module_path = f"./{module_path}"
    if module_path.endswith(".js"):
        module_path = module_path[:-3]
    class_name = page_object_file.stem
    content = f"const {{ {export_name} }} = require('{module_path}');\n\nclass {class_name} {{\n  constructor(page) {{\n    this.page = page;\n  }}\n}}\n\nmodule.exports = {{ {class_name} }};\n"
    write_text(page_object_file, content)


def _base_name_from_locator_key(locator_key: str) -> str:
    cleaned = re.sub(r"(Button|Link|Input|Select|Checkbox|Radio|Textarea|Text|Locator)$", "", locator_key)
    cleaned = cleaned or locator_key
    return cleaned[:1].upper() + cleaned[1:]


def _build_click_body(export_name: str, locator_key: str) -> str:
    return "\n".join(["{", f"    await this.page.locator({export_name}.{locator_key}).click();", "  }"])


def _build_fill_body(export_name: str, locator_key: str) -> str:
    return "\n".join(["{", f"    await this.page.locator({export_name}.{locator_key}).fill(value);", "  }"])


def _build_select_body(export_name: str, locator_key: str) -> str:
    return "\n".join(["{", f"    await this.page.locator({export_name}.{locator_key}).selectOption({{ label: value }});", "  }"])


def _build_verify_body(export_name: str, locator_key: str) -> str:
    return "\n".join(["{", f"    await expect(this.page.locator({export_name}.{locator_key})).toContainText(expectedText);", "  }"])


def scaffold_page_objects(framework_dir: Path, manifest: FrameworkManifest, page_catalog: list[dict]) -> list[dict]:
    grouped: dict[str, list[dict]] = {}
    for entry in page_catalog:
        grouped.setdefault(entry["page_class"], []).append(entry)

    decisions: list[dict] = []
    for class_name, entries in grouped.items():
        page_object_file = framework_dir / "pageObjects" / f"{class_name}.js"
        locator_file = Path(entries[0]["locator_file"])
        _ensure_page_object_file(page_object_file, locator_file)
        export_name = ensure_locator_import(page_object_file, locator_file)

        text = read_text(page_object_file)
        if "async open(url)" not in text:
            append_method(page_object_file, "open", ["url"], "\n".join(["{", "    await this.page.goto(url);", "    await this.page.waitForLoadState('domcontentloaded');", "  }"]))
            decisions.append({"page_class": class_name, "method_name": "open", "status": "created"})

        for entry in entries:
            locator_key = entry["locator_key"]
            tag = entry["tag"]
            role = entry["role"] or ""
            base_name = _base_name_from_locator_key(locator_key)
            if locator_key.endswith("Input") or tag in {"input", "textarea"}:
                append_method(page_object_file, f"enter{base_name}", ["value"], _build_fill_body(export_name, locator_key))
                decisions.append({"page_class": class_name, "method_name": f"enter{base_name}", "status": "created_or_exists"})
            elif locator_key.endswith("Select") or tag == "select" or role == "combobox":
                append_method(page_object_file, f"select{base_name}", ["value"], _build_select_body(export_name, locator_key))
                decisions.append({"page_class": class_name, "method_name": f"select{base_name}", "status": "created_or_exists"})
            elif locator_key.endswith("Button") or tag == "button" or role == "button":
                append_method(page_object_file, f"click{base_name}", [], _build_click_body(export_name, locator_key))
                decisions.append({"page_class": class_name, "method_name": f"click{base_name}", "status": "created_or_exists"})
            elif locator_key.endswith("Link") or tag == "a" or role == "link":
                append_method(page_object_file, f"click{base_name}", [], _build_click_body(export_name, locator_key))
                decisions.append({"page_class": class_name, "method_name": f"click{base_name}", "status": "created_or_exists"})
            elif locator_key.endswith("Text"):
                ensure_expect_import(page_object_file)
                append_method(page_object_file, f"verify{base_name}", ["expectedText"], _build_verify_body(export_name, locator_key))
                decisions.append({"page_class": class_name, "method_name": f"verify{base_name}", "status": "created_or_exists"})

    return decisions
