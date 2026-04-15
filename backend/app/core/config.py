from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_provider: str = "openai"

    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"
    openai_embed_model: str = "text-embedding-3-small"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"

    rag_index_dir: str = "./data/indexes/kb"
    rag_top_k: int = 5

    web_search_provider: str = "tavily"
    tavily_api_key: str | None = None
    serpapi_api_key: str | None = None
    web_max_results: int = 5
    web_fetch_timeout_s: int = 12

    memory_db_path: str = "./data/memory.sqlite"
    memory_longterm_index_dir: str = "./data/indexes/memory"

    code_exec_enabled: bool = False
    project_write_enabled: bool = False
    generated_projects_dir: str = "./generated"

    allowed_origins: str = "http://localhost:3000"


settings = Settings()

