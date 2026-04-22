from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


@dataclass(slots=True)
class Settings:
    llm_provider: str
    openai_api_key: str
    openai_model: str
    openai_embedding_model: str
    azure_openai_api_key: str
    azure_openai_base_url: str
    azure_openai_model: str
    azure_openai_embedding_model: str
    workspace_dir: Path
    max_chunk_tokens: int
    chunk_overlap_tokens: int
    dom_max_pages: int
    dom_max_elements_per_page: int
    dom_navigation_timeout_ms: int
    default_output_dir: Path
    log_level: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            llm_provider=os.getenv("LLM_PROVIDER", "openai").strip(),
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-5").strip(),
            openai_embedding_model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-large").strip(),
            azure_openai_api_key=os.getenv("AZURE_OPENAI_API_KEY", "").strip(),
            azure_openai_base_url=os.getenv("AZURE_OPENAI_BASE_URL", "").strip(),
            azure_openai_model=os.getenv("AZURE_OPENAI_MODEL", "").strip(),
            azure_openai_embedding_model=os.getenv("AZURE_OPENAI_EMBEDDING_MODEL", "").strip(),
            workspace_dir=Path(os.getenv("WORKSPACE_DIR", "workspace")).resolve(),
            max_chunk_tokens=int(os.getenv("MAX_CHUNK_TOKENS", "900")),
            chunk_overlap_tokens=int(os.getenv("CHUNK_OVERLAP_TOKENS", "120")),
            dom_max_pages=int(os.getenv("DOM_MAX_PAGES", "25")),
            dom_max_elements_per_page=int(os.getenv("DOM_MAX_ELEMENTS_PER_PAGE", "350")),
            dom_navigation_timeout_ms=int(os.getenv("DOM_NAVIGATION_TIMEOUT_MS", "15000")),
            default_output_dir=Path(os.getenv("DEFAULT_OUTPUT_DIR", "output/generated")).resolve(),
            log_level=os.getenv("LOG_LEVEL", "INFO").strip(),
        )

    def ensure_workspace(self) -> None:
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        (self.workspace_dir / "index").mkdir(parents=True, exist_ok=True)
        (self.workspace_dir / "dom").mkdir(parents=True, exist_ok=True)
        (self.workspace_dir / "runs").mkdir(parents=True, exist_ok=True)
