import json
import urllib.request
from core.config import llm_config
from core.modes.learn_mode import generate_learning_plan, stream_learning_plan
from core.modes.teacher_mode import explain_concept, stream_concept
from core.modes.test_mode import generate_quiz, evaluate_quiz, Quiz


def check_ollama_status() -> tuple[bool, str]:
    """Checks if the local Ollama service is reachable."""
    try:
        req = urllib.request.urlopen(f"{llm_config.base_url}/api/tags", timeout=2)
        if req.status == 200:
            return True, f"Ollama Ready ({llm_config.default_model})"
        return False, f"Ollama HTTP {req.status}"
    except Exception:
        return False, "Ollama Offline (start Ollama app)"


def warmup_ollama(model_name: str | None = None) -> bool:
    """Preloads the configured Ollama model into memory without generating tokens."""
    payload = json.dumps({
        "model": model_name or llm_config.default_model,
        "prompt": "",
        "keep_alive": llm_config.keep_alive,
        "stream": False,
        "options": {"num_ctx": llm_config.num_ctx},
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{llm_config.base_url}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status == 200
    except Exception:
        return False


def _extract_llm_kwargs(app_state: dict | None = None) -> dict:
    if not app_state:
        return {}
    return {
        "model_name": app_state.get("model_name"),
        "temperature": app_state.get("temperature"),
        "num_ctx": app_state.get("num_ctx"),
        "num_predict": app_state.get("num_predict"),
    }


def run_learn_mode(
    subject: str,
    duration: str = "4 weeks",
    app_state: dict | None = None,
) -> str:
    try:
        return generate_learning_plan(
            subject=subject,
            duration=duration,
            **_extract_llm_kwargs(app_state),
        )
    except Exception as e:
        raise RuntimeError(
            f"Learn Mode failed. Ensure Ollama is running and model is pulled. Details: {e}"
        ) from e


def stream_learn_mode(
    subject: str,
    duration: str = "4 weeks",
    app_state: dict | None = None,
):
    try:
        yield from stream_learning_plan(
            subject=subject,
            duration=duration,
            **_extract_llm_kwargs(app_state),
        )
    except Exception as e:
        raise RuntimeError(
            f"Learn Mode streaming failed. Check Ollama service. Details: {e}"
        ) from e


def run_teacher_mode(
    topic: str,
    level: str = "Beginner",
    app_state: dict | None = None,
) -> str:
    try:
        return explain_concept(
            topic=topic,
            level=level,
            **_extract_llm_kwargs(app_state),
        )
    except Exception as e:
        raise RuntimeError(
            f"Teacher Mode failed. Ensure Ollama is running and model is pulled. Details: {e}"
        ) from e


def stream_teacher_mode(
    topic: str,
    level: str = "Beginner",
    app_state: dict | None = None,
):
    try:
        yield from stream_concept(
            concept=topic,
            level=level,
            **_extract_llm_kwargs(app_state),
        )
    except Exception as e:
        raise RuntimeError(
            f"Teacher Mode streaming failed. Check Ollama service. Details: {e}"
        ) from e


def create_quiz(
    topic: str,
    difficulty: str = "Medium",
    count: int = 10,
    app_state: dict | None = None,
) -> Quiz:
    kwargs = _extract_llm_kwargs(app_state)
    kwargs.pop("temperature", None)  # Test Mode enforces temperature=0 for JSON validity
    try:
        return generate_quiz(
            topic=topic,
            difficulty=difficulty,
            count=count,
            **kwargs,
        )
    except Exception as e:
        raise RuntimeError(
            f"Quiz generation failed. Ensure Ollama is running and model is pulled. Details: {e}"
        ) from e


def grade_quiz(quiz: Quiz, answers: list[str]) -> dict:
    return evaluate_quiz(quiz.questions, answers)