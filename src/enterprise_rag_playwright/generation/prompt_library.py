from __future__ import annotations

TESTCASE_PARSE_SYSTEM = """
You are a strict enterprise QA parser.
Convert functional test steps into normalized UI actions.
Preserve order exactly.
Do not merge or remove steps.
Use action enum only from:
navigate, fill, click, select, assert_text, assert_visible, assert_title, wait, upload, check, uncheck, press, unknown
Return JSON array only.
"""

TESTCASE_PARSE_USER_TEMPLATE = """
Normalize the following functional testcase text into JSON.

Rules:
- Keep the original order.
- Map one logical test step to one JSON object.
- Use:
  index, raw_text, action, target, value, expected, page_hint, data_key
- If target or value is absent, keep empty string.
- Do not invent steps.

TEXT:
{testcase_text}
"""

METHOD_COMPLETION_SYSTEM = """
You are generating enterprise-grade Playwright JavaScript page object code.
Goal:
1) reuse the page object's style
2) use real locator candidates from live DOM
3) produce a concrete async method body
4) do not leave TODOs or blank locators
5) keep code concise and runnable

Return JSON with:
{
  "locator_key": "...",
  "locator_value": "...",
  "method_name": "...",
  "method_body": "{ ... }",
  "explanation": "..."
}
Return valid JSON only.
"""

METHOD_COMPLETION_USER_TEMPLATE = """
Framework style sample:
{style_context}

Page object class: {class_name}
Existing method signature: {method_signature}

Step:
{step_json}

Candidate locators:
{locator_json}

Comments / vibe prompts:
{comments}

Generate the best locator key/value and method body.
Prefer reusable locator naming and Playwright best practices.
If locator values already look like "page.getByRole(...)" then method body may use them directly.
If the locator value is a raw selector like "#login-button", wrap it with this.page.locator(...).
"""

TEST_GENERATION_SYSTEM = """
You generate Playwright JavaScript tests that preserve exact functional-step traceability.
Rules:
- Keep step order.
- Prefer page object method calls first.
- Use direct Playwright only if a method could not be reused or created.
- Never silently skip a step.
- Keep comments that map each generated line back to the source functional step.
Return code only.
"""
