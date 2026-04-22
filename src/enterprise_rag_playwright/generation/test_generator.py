from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from enterprise_rag_playwright.dom.crawler import load_dom_inventory
from enterprise_rag_playwright.dom.resolver import resolve_locator_candidates
from enterprise_rag_playwright.framework.analyzer import analyze_framework, write_manifest
from enterprise_rag_playwright.framework.reuse_resolver import resolve_reusable_methods
from enterprise_rag_playwright.generation.action_parser import parse_functional_testcases
from enterprise_rag_playwright.generation.framework_preparer import prepare_framework
from enterprise_rag_playwright.generation.page_object_completer import complete_or_create_method
from enterprise_rag_playwright.indexing.vector_store import LocalVectorStore
from enterprise_rag_playwright.models.domain import GenerationDecision, StepAction
from enterprise_rag_playwright.providers.base import LLMProvider
from enterprise_rag_playwright.utils.files import write_text


@dataclass
class StepPlan:
    step: StepAction
    decision_type: str
    class_name: str = ""
    variable_name: str = ""
    method_name: str = ""
    locator_value: str = ""
    code_line: str = ""
    explanation: str = ""
    is_unmapped: bool = False


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", value.strip().lower())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned or "generated_test"


def _to_var_name(class_name: str) -> str:
    return class_name[0].lower() + class_name[1:] if class_name else "pageObject"


def _choose_page_object_file(manifest, step: StepAction, preferred_class_name: str = ""):
    if preferred_class_name:
        for candidate in manifest.page_object_files:
            if Path(candidate).stem.lower() == preferred_class_name.lower():
                return Path(candidate)
    target_terms = (step.target + " " + step.raw_text + " " + step.page_hint).lower()
    for candidate in manifest.page_object_files:
        stem = Path(candidate).stem.lower()
        base = stem.replace("page", "")
        if stem in target_terms or base in target_terms:
            return Path(candidate)
    if manifest.page_object_files:
        return Path(manifest.page_object_files[0])
    raise FileNotFoundError("No page object files found in framework manifest")


def _choose_locator_file(manifest, page_object_file: Path):
    base_name = page_object_file.stem.lower().replace("page", "")
    for locator_file in manifest.locator_files:
        locator_stem = Path(locator_file).stem.lower()
        if base_name and base_name in locator_stem:
            return Path(locator_file)
    return page_object_file.parent.parent / "pages" / f"{page_object_file.stem[0].lower() + page_object_file.stem[1:]}.locators.js"


def _find_existing_method(manifest, class_name: str, method_name: str):
    for method in manifest.methods:
        if method.class_name == class_name and method.method_name == method_name:
            return method
    return None


def _direct_playwright_line(step, locator: str) -> str:
    if step.action == "click":
        if locator:
            return f"await page.locator({locator!r}).click();"
        return "await page.locator('body').click();"
    if step.action == "fill":
        target = step.value.replace("'", "\\'")
        if locator:
            return f"await page.locator({locator!r}).fill('{target}');"
        return f"await page.locator('input').first().fill('{target}');"
    if step.action == "select":
        target = step.value.replace("'", "\\'")
        if locator:
            return f"await page.locator({locator!r}).selectOption({{ label: '{target}' }});"
        return f"await page.locator('select').first().selectOption({{ label: '{target}' }});"
    if step.action == "navigate":
        return "await page.goto(process.env.BASE_URL);"
    if step.action in {"assert_text", "assert_title"}:
        expected = (step.expected or step.raw_text).replace("'", "\\'")
        return f"await expect(page.getByText('{expected}', {{ exact: false }})).toBeVisible();"
    return f"// UNMAPPED direct fallback for: {step.raw_text}"


def _method_call(variable_name: str, method_name: str, step: StepAction) -> str:
    if step.action in {"fill", "select"} and step.value:
        return f"await {variable_name}.{method_name}('{step.value}');"
    if step.action == "assert_text" and step.expected:
        return f"await {variable_name}.{method_name}('{step.expected}');"
    if step.action == "navigate":
        return f"await {variable_name}.{method_name}(process.env.BASE_URL);"
    return f"await {variable_name}.{method_name}();"


def _plan_steps(provider: LLMProvider, manifest, vector_store: LocalVectorStore, steps, workspace_dir: Path):
    snapshots = load_dom_inventory(workspace_dir)
    plans: list[StepPlan] = []
    for step in steps:
        retrieval_hits = vector_store.search(provider, step.raw_text, top_k=6) if vector_store.exists() else []
        reusable = resolve_reusable_methods(step, manifest, retrieval_hits, top_k=5)
        selected_complete = next((item for item in reusable if item.score >= 0.35 and not item.is_incomplete), None)
        if selected_complete:
            plans.append(
                StepPlan(
                    step=step,
                    decision_type="reuse",
                    class_name=selected_complete.page_object,
                    variable_name=_to_var_name(selected_complete.page_object),
                    method_name=selected_complete.method_name,
                    explanation=selected_complete.reason,
                )
            )
            continue

        selected_incomplete = reusable[0] if reusable else None
        preferred_class_name = selected_incomplete.page_object if selected_incomplete else ""
        locator_candidates = resolve_locator_candidates(step, snapshots, top_k=8)
        can_patch_without_locator = step.action in {"navigate", "assert_text", "assert_title", "wait"}
        if locator_candidates or selected_incomplete or can_patch_without_locator:
            page_object_file = _choose_page_object_file(manifest, step, preferred_class_name=preferred_class_name)
            locator_file = _choose_locator_file(manifest, page_object_file)
            class_name = page_object_file.stem
            existing_method = (
                _find_existing_method(manifest, selected_incomplete.page_object, selected_incomplete.method_name)
                if selected_incomplete else None
            )
            payload = complete_or_create_method(
                provider=provider,
                step=step,
                class_name=class_name,
                page_object_file=page_object_file,
                locator_file=locator_file,
                existing_method=existing_method,
                locator_candidates=locator_candidates,
            )
            manifest = analyze_framework(Path(manifest.framework_dir))
            write_manifest(manifest, workspace_dir)
            plans.append(
                StepPlan(
                    step=step,
                    decision_type="patch_or_create",
                    class_name=class_name,
                    variable_name=_to_var_name(class_name),
                    method_name=payload["method_name"],
                    locator_value=payload.get("locator_value", ""),
                    explanation=payload.get("explanation", ""),
                )
            )
            continue

        if step.action != "unknown":
            locator = locator_candidates[0].locator if locator_candidates else ""
            plans.append(
                StepPlan(
                    step=step,
                    decision_type="direct_playwright",
                    code_line=_direct_playwright_line(step, locator),
                    explanation="No reusable method or live DOM locator candidate. Used direct fallback.",
                )
            )
            continue

        plans.append(
            StepPlan(
                step=step,
                decision_type="unmapped",
                is_unmapped=True,
                explanation="Unable to parse or map this step.",
            )
        )
    return plans


def generate_tests(provider: LLMProvider, framework_dir: Path, testcase_file: Path, workspace_dir: Path, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    prepare_framework(provider, framework_dir, workspace_dir, report_dir=output_dir)
    manifest = analyze_framework(framework_dir)
    write_manifest(manifest, workspace_dir)

    vector_store = LocalVectorStore(workspace_dir / "index")
    testcase_text = testcase_file.read_text(encoding="utf-8")
    steps = parse_functional_testcases(provider, testcase_text)
    plans = _plan_steps(provider, manifest, vector_store, steps, workspace_dir)

    required_classes = []
    for plan in plans:
        if plan.class_name and plan.class_name not in required_classes:
            required_classes.append(plan.class_name)

    generated_lines = ["const { test, expect } = require('@playwright/test');"]
    for class_name in required_classes:
        generated_lines.append(f"const {{ {class_name} }} = require('../../pageObjects/{class_name}');")
    generated_lines.extend(["", f"test('{testcase_file.stem.replace('_', ' ')}', async ({{ page }}) => {{"])
    for class_name in required_classes:
        generated_lines.append(f"  const {_to_var_name(class_name)} = new {class_name}(page);")
    generated_lines.append("")

    decisions = []
    for plan in plans:
        step = plan.step
        generated_lines.append(f"  // Step {step.index}: {step.raw_text}")
        if plan.decision_type in {"reuse", "patch_or_create"}:
            code_line = "  " + _method_call(plan.variable_name, plan.method_name, step)
            generated_lines.append(code_line)
            decisions.append(
                GenerationDecision(
                    step=step,
                    decision_type=plan.decision_type,
                    page_object=plan.class_name,
                    method_name=plan.method_name,
                    locator=plan.locator_value,
                    code_line=code_line.strip(),
                    explanation=plan.explanation,
                )
            )
            continue
        if plan.decision_type == "direct_playwright":
            direct_line = "  " + plan.code_line
            generated_lines.append(direct_line)
            decisions.append(
                GenerationDecision(
                    step=step,
                    decision_type="direct_playwright",
                    code_line=direct_line.strip(),
                    explanation=plan.explanation,
                )
            )
            continue
        generated_lines.append(f"  // UNMAPPED: {step.raw_text}")
        decisions.append(
            GenerationDecision(
                step=step,
                decision_type="unmapped",
                code_line=f"// UNMAPPED: {step.raw_text}",
                explanation=plan.explanation,
                is_unmapped=True,
            )
        )
        generated_lines.append("")

    generated_lines.extend(["});", ""])
    spec_path = output_dir / "tests" / f"{_slugify(testcase_file.stem)}.spec.js"
    write_text(spec_path, "\n".join(generated_lines))
    return spec_path, decisions
