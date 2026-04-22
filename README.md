# Enterprise Playwright RAG (v5)

Python-based enterprise RAG system for generating Playwright JavaScript automation from functional testcases.

## What changed in v5

This version adds a stronger **page catalog + pageObject scaffolding** phase before test generation:

1. Index the existing framework.
2. Crawl the live application with Playwright using authenticated `storageState`, optional seed routes, and optional click plans.
3. Build a route-level DOM inventory and locator report.
4. Materialize locators into concrete page files such as `pages/LoginPage.js` and `pages/HomePage.js`.
5. Scaffold or enrich pageObjects from those locator catalogs.
6. Complete incomplete vibe-coded methods using live DOM locator candidates.
7. Generate Playwright specs that reuse those methods first.

## Core flow

- `index-framework` builds the semantic index and framework manifest.
- `scan-dom` crawls same-origin routes and writes:
  - `workspace/dom/dom_inventory.json`
  - `workspace/dom/locator_report.json`
  - `workspace/dom/locator_report.yaml`
  - `workspace/dom/locator_report.md`
- `prepare-framework` now:
  - materializes page locators into `pages/*.js`
  - scaffolds pageObject methods for discovered elements
  - completes incomplete vibe-coded methods from comments
- `generate-tests` runs `prepare-framework` automatically, then writes the spec and reports.

## Installation

```bash
python -m venv venv
venv\Scriptsctivate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -e .
playwright install
```

For the sample JS framework:

```bash
cd examples/sample_framework
npm install
npx playwright install
cd ../..
```

## OpenAI vs Azure OpenAI

Use `.env` values to switch providers.

### OpenAI

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=...
OPENAI_MODEL=gpt-5
OPENAI_EMBEDDING_MODEL=text-embedding-3-large
```

### Azure OpenAI

```env
LLM_PROVIDER=azure_openai
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_BASE_URL=https://YOUR-RESOURCE.openai.azure.com/openai/v1/
AZURE_OPENAI_MODEL=YOUR_DEPLOYMENT_NAME
AZURE_OPENAI_EMBEDDING_MODEL=YOUR_EMBEDDING_DEPLOYMENT_NAME
```

## Recommended run sequence

### 1) Index the framework

```bash
python -m enterprise_rag_playwright.cli index-framework --framework-dir examples/sample_framework --workspace workspace
```

### 2) Scan the live application DOM

Without auth:

```bash
python -m enterprise_rag_playwright.cli scan-dom --base-url https://www.saucedemo.com/ --workspace workspace
```

With auth, seed routes, and click plan:

mkdir playwright\.auth
npx playwright codegen https://www.saucedemo.com/ --save-storage=playwright/.auth/storageState.json
```bash
python -m enterprise_rag_playwright.cli scan-dom --base-url https://www.saucedemo.com/ --storage-state playwright/.auth/storageState.json --seed-file examples/discovery/seed_routes.txt --click-plan-file examples/discovery/click_plan.yaml --workspace workspace
```
Then rerun
python -m enterprise_rag_playwright.cli index-framework --framework-dir examples/sample_framework --workspace workspace
python -m enterprise_rag_playwright.cli scan-dom --base-url https://www.saucedemo.com/ --storage-state playwright/.auth/storageState.json --workspace workspace
python -m enterprise_rag_playwright.cli prepare-framework --framework-dir examples/sample_framework --workspace workspace --output-dir output/generated
python -m enterprise_rag_playwright.cli generate-tests --framework-dir examples/sample_framework --testcase-file examples/functional_testcases/login_and_new_button.md --workspace workspace --output-dir output/generated

### 3) Prepare the framework first

```bash
python -m enterprise_rag_playwright.cli prepare-framework --framework-dir examples/sample_framework --workspace workspace --output-dir output/generated
```

### 4) Generate tests

```bash
python -m enterprise_rag_playwright.cli generate-tests --framework-dir examples/sample_framework --testcase-file examples/functional_testcases/login_and_new_button.md --workspace workspace --output-dir output/generated
```

## Output files

- `workspace/dom/dom_inventory.json`
- `workspace/dom/locator_report.json`
- `output/generated/page_catalog_report.json`
- `output/generated/framework_prepare_report.json`
- `output/generated/tests/*.spec.js`
- `output/generated/traceability.json`
- `output/generated/coverage_summary.json`
- `output/generated/unmapped_steps.md`
