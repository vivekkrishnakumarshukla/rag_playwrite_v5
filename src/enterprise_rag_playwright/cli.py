from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich import print as rprint

from enterprise_rag_playwright.config import Settings
from enterprise_rag_playwright.dom.codegen import launch_codegen
from enterprise_rag_playwright.dom.codegen_merge import merge_codegen_file
from enterprise_rag_playwright.dom.crawler import crawl_same_origin, save_dom_inventory
from enterprise_rag_playwright.dom.discovery import load_click_plan, load_seed_urls
from enterprise_rag_playwright.framework.analyzer import analyze_framework, write_manifest
from enterprise_rag_playwright.generation.framework_preparer import prepare_framework
from enterprise_rag_playwright.generation.test_generator import generate_tests
from enterprise_rag_playwright.generation.traceability import write_traceability
from enterprise_rag_playwright.indexing.chunker import build_chunks
from enterprise_rag_playwright.indexing.embeddings import embed_chunks
from enterprise_rag_playwright.indexing.scanner import scan_framework_files
from enterprise_rag_playwright.indexing.vector_store import LocalVectorStore
from enterprise_rag_playwright.logging_utils import configure_logging
from enterprise_rag_playwright.providers.factory import build_provider
from enterprise_rag_playwright.reporting.coverage import summarize_coverage
from enterprise_rag_playwright.reporting.locator_report import write_locator_reports
from enterprise_rag_playwright.reporting.report_writer import write_json_report, write_unmapped_report

app = typer.Typer(add_completion=False, help="Enterprise Playwright RAG CLI")


@app.callback()
def main() -> None:
    settings = Settings.from_env()
    configure_logging(settings.log_level)


@app.command("index-framework")
def index_framework(
    framework_dir: Path = typer.Option(..., exists=True, file_okay=False, dir_okay=True),
    workspace: Path = typer.Option(Path("workspace")),
) -> None:
    settings = Settings.from_env()
    settings.workspace_dir = workspace.resolve()
    settings.ensure_workspace()

    provider = build_provider(settings)
    scanned = scan_framework_files(framework_dir)
    chunks = build_chunks(framework_dir, scanned, settings.max_chunk_tokens, settings.chunk_overlap_tokens)
    embeddings = embed_chunks(provider, chunks)
    store = LocalVectorStore(settings.workspace_dir / "index")
    store.save(chunks, embeddings)

    manifest = analyze_framework(framework_dir)
    write_manifest(manifest, settings.workspace_dir)
    rprint(f"[green]Indexed[/green] {len(scanned)} files and {len(chunks)} chunks into {settings.workspace_dir}")


@app.command("scan-dom")
def scan_dom(
    base_url: str = typer.Option(...),
    workspace: Path = typer.Option(Path("workspace")),
    storage_state: str | None = typer.Option(None),
    seed_file: Path | None = typer.Option(None),
    click_plan_file: Path | None = typer.Option(None),
) -> None:
    settings = Settings.from_env()
    settings.workspace_dir = workspace.resolve()
    settings.ensure_workspace()
    seed_urls = load_seed_urls(seed_file, base_url) if seed_file else []
    click_plan = load_click_plan(click_plan_file) if click_plan_file else []
    snapshots = asyncio.run(
        crawl_same_origin(
            base_url=base_url,
            storage_state=storage_state,
            max_pages=settings.dom_max_pages,
            max_elements_per_page=settings.dom_max_elements_per_page,
            timeout_ms=settings.dom_navigation_timeout_ms,
            seed_urls=seed_urls,
            click_plan=click_plan,
        )
    )
    target = save_dom_inventory(snapshots, settings.workspace_dir)
    json_path, yaml_path, md_path = write_locator_reports(snapshots, settings.workspace_dir / "dom")
    rprint(f"[green]Saved DOM inventory[/green] with {len(snapshots)} pages -> {target}")
    rprint(f"[green]Locator reports[/green] -> {json_path}, {yaml_path}, {md_path}")


@app.command("prepare-framework")
def prepare_framework_cli(
    framework_dir: Path = typer.Option(..., exists=True, file_okay=False, dir_okay=True),
    workspace: Path = typer.Option(Path("workspace")),
    output_dir: Path = typer.Option(Path("output/generated")),
) -> None:
    settings = Settings.from_env()
    settings.workspace_dir = workspace.resolve()
    settings.ensure_workspace()
    provider = build_provider(settings)
    manifest_path, decisions = prepare_framework(provider=provider, framework_dir=framework_dir.resolve(), workspace_dir=settings.workspace_dir, report_dir=output_dir.resolve())
    rprint(f"[green]Prepared framework[/green] -> {manifest_path}")
    rprint(f"[green]Framework decisions[/green] {len(decisions)}")


@app.command("generate-tests")
def generate_cli(
    framework_dir: Path = typer.Option(..., exists=True, file_okay=False, dir_okay=True),
    testcase_file: Path = typer.Option(..., exists=True, file_okay=True, dir_okay=False),
    workspace: Path = typer.Option(Path("workspace")),
    output_dir: Path = typer.Option(Path("output/generated")),
) -> None:
    settings = Settings.from_env()
    settings.workspace_dir = workspace.resolve()
    settings.ensure_workspace()
    provider = build_provider(settings)

    spec_path, decisions = generate_tests(provider=provider, framework_dir=framework_dir.resolve(), testcase_file=testcase_file.resolve(), workspace_dir=settings.workspace_dir, output_dir=output_dir.resolve())

    traceability = write_traceability(decisions, output_dir.resolve())
    coverage_payload = summarize_coverage(decisions)
    coverage_path = write_json_report("coverage_summary.json", coverage_payload, output_dir.resolve())
    unmapped_path = write_unmapped_report(decisions, output_dir.resolve())

    rprint(f"[green]Generated test[/green] -> {spec_path}")
    rprint(f"[green]Traceability[/green] -> {traceability}")
    rprint(f"[green]Coverage[/green] -> {coverage_path}")
    rprint(f"[green]Unmapped[/green] -> {unmapped_path}")


@app.command("codegen-launch")
def codegen_launch(url: str = typer.Option(...), storage_state: str | None = typer.Option(None)) -> None:
    raise SystemExit(launch_codegen(url, storage_state=storage_state))


@app.command("merge-codegen")
def merge_codegen(
    recorded_file: Path = typer.Option(..., exists=True, dir_okay=False),
    page_object_file: Path = typer.Option(..., exists=True, dir_okay=False),
    method_name: str = typer.Option("playwrightCodegenFlow"),
) -> None:
    merge_codegen_file(recorded_file=recorded_file, page_object_file=page_object_file, method_name=method_name)
    rprint(f"[green]Merged recorded actions[/green] into {page_object_file}")


if __name__ == "__main__":
    app()
