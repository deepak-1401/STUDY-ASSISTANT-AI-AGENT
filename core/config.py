import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

APP_DATA_DIR = Path.home() / ".study_assistant"
APP_DATA_DIR.mkdir(parents=True, exist_ok=True)


@dataclass(frozen=True)
class DBConfig:
    sqlite_path: str = os.getenv(
        "SQLITE_DB_PATH",
        str(APP_DATA_DIR / "study_assistant.db"),
    )


@dataclass(frozen=True)
class LLMConfig:
    default_model: str = os.getenv("OLLAMA_MODEL", "qwen3.5:2b")
    base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    temperature: float = 0.3
    num_ctx: int = 2048
    num_predict: int = 1500
    keep_alive: str = "30m"
    reasoning: bool = False


db_config = DBConfig()
llm_config = LLMConfig()