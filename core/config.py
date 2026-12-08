import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class DBConfig:
    host: str = os.getenv("MYSQL_HOST", "localhost")
    port: int = int(os.getenv("MYSQL_PORT", "3306"))
    user: str = os.getenv("MYSQL_USER", "root")
    password: str = os.getenv("MYSQL_PASSWORD", "")
    database: str = os.getenv("MYSQL_DATABASE", "study_assistant")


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