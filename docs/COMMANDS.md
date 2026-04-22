# Commands

## Index framework
```bash
python -m enterprise_rag_playwright.cli index-framework   --framework-dir examples/sample_framework   --workspace workspace
```

## Scan DOM
```bash
python -m enterprise_rag_playwright.cli scan-dom   --base-url https://www.saucedemo.com/   --workspace workspace
```

## Generate tests
```bash
python -m enterprise_rag_playwright.cli generate-tests   --framework-dir examples/sample_framework   --testcase-file examples/functional_testcases/login_and_new_button.md   --workspace workspace   --output-dir output/generated
```
