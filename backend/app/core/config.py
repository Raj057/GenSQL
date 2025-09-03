from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    groq_api_key: str | None = None
    openai_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"  # <-- add this

    embed_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    default_dialect: str = "duckdb"
    sandbox_db_path: str = ".data/text2sql.duckdb"

    max_preview_rows: int = 50
    query_timeout_ms: int = 5000

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

settings = Settings()
