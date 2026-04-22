from __future__ import annotations

import re
from typing import List

from enterprise_rag_playwright.generation.prompt_library import TESTCASE_PARSE_SYSTEM, TESTCASE_PARSE_USER_TEMPLATE
from enterprise_rag_playwright.models.domain import StepAction
from enterprise_rag_playwright.providers.base import LLMProvider

def _rule_based_steps(text: str) -> list[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    steps: list[str] = []
    for line in lines:
        if re.match(r"^(test case|precondition|steps?)\s*:", line, flags=re.IGNORECASE):
            continue
        cleaned = re.sub(r"^\d+[\.\)]\s*", "", line)
        cleaned = re.sub(r"^(given|when|then|and)\s+", "", cleaned, flags=re.IGNORECASE)
        if cleaned.startswith("- "):
            cleaned = cleaned[2:]
        steps.append(cleaned)
    return steps

def _simple_action_guess(step: str) -> tuple[str, str, str, str]:
    lowered = step.lower()
    action = "unknown"
    target = ""
    value = ""
    expected = ""
    if any(term in lowered for term in ["open ", "navigate", "go to", "launch "]):
        action = "navigate"
        value = step
    elif any(term in lowered for term in ["enter ", "type ", "fill "]):
        action = "fill"
    elif any(term in lowered for term in ["click ", "tap ", "press button"]):
        action = "click"
    elif any(term in lowered for term in ["select ", "choose "]):
        action = "select"
    elif any(term in lowered for term in ["verify", "assert", "should see", "should display"]):
        action = "assert_text"
    elif any(term in lowered for term in ["check ", "tick "]):
        action = "check"
    elif any(term in lowered for term in ["uncheck ", "untick "]):
        action = "uncheck"

    fill_match = re.search(r"(?:enter|type|fill)\s+(.*?)\s+(?:as|with)\s+(.*)", step, flags=re.IGNORECASE)
    if fill_match:
        target, value = fill_match.group(1).strip(), fill_match.group(2).strip()
    click_match = re.search(r"(?:click|tap)\s+(.*)", step, flags=re.IGNORECASE)
    if click_match and not target:
        target = click_match.group(1).strip()
    select_match = re.search(r"(?:select|choose)\s+(.*?)\s+(?:as|with|to)\s+(.*)", step, flags=re.IGNORECASE)
    if select_match:
        target, value = select_match.group(1).strip(), select_match.group(2).strip()
    verify_match = re.search(r"(?:verify|assert)\s+(.*)", step, flags=re.IGNORECASE)
    if verify_match:
        expected = verify_match.group(1).strip()

    if action == "navigate" and not value:
        value = step
    if not target and action in {"fill", "click", "select"}:
        target = step
    if action.startswith("assert") and not expected:
        expected = step
    return action, target, value, expected

def parse_functional_testcases(provider: LLMProvider, testcase_text: str) -> List[StepAction]:
    steps = _rule_based_steps(testcase_text)
    if not steps:
        return []
    try:
        parsed = provider.complete_json(
            TESTCASE_PARSE_SYSTEM,
            TESTCASE_PARSE_USER_TEMPLATE.format(testcase_text=testcase_text),
        )
        return [StepAction(**item) for item in parsed]
    except Exception:
        fallback: list[StepAction] = []
        for idx, step in enumerate(steps, start=1):
            action, target, value, expected = _simple_action_guess(step)
            fallback.append(StepAction(
                index=idx,
                raw_text=step,
                action=action,
                target=target,
                value=value,
                expected=expected,
                page_hint="",
                data_key="",
            ))
        return fallback
