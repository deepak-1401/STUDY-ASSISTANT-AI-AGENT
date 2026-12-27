import json
import urllib.request
from core.config import llm_config
from core.modes.learn_mode import generate_learning_plan, stream_learning_plan
from core.modes.teacher_mode import explain_concept, stream_concept
from core.modes.test_mode import generate_quiz, evaluate_quiz, Quiz
from services.profile_service import get_student_profile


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


def get_student_prompt_context(student_id: int = 1) -> dict:
    """Fetches active student preferences to inject into Learn, Teacher, and Test prompts."""
    try:
        profile = get_student_profile(student_id)
    except Exception:
        profile = {}
    return {
        "learning_level": profile.get("learning_level") or "Beginner",
        "preferred_style": profile.get("preferred_style") or "Step-by-step with examples",
        "preferred_difficulty": profile.get("preferred_difficulty") or "Medium",
        "daily_study_hours": float(profile.get("daily_study_hours") or 1.0),
    }


def run_learn_mode(
    subject: str,
    duration: str = "4 weeks",
    app_state: dict | None = None,
    student_id: int = 1,
) -> str:
    ctx = get_student_prompt_context(student_id)
    try:
        return generate_learning_plan(
            subject=subject,
            duration=duration,
            learning_level=ctx["learning_level"],
            preferred_style=ctx["preferred_style"],
            preferred_difficulty=ctx["preferred_difficulty"],
            daily_study_hours=ctx["daily_study_hours"],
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
    student_id: int = 1,
):
    ctx = get_student_prompt_context(student_id)
    try:
        yield from stream_learning_plan(
            subject=subject,
            duration=duration,
            learning_level=ctx["learning_level"],
            preferred_style=ctx["preferred_style"],
            preferred_difficulty=ctx["preferred_difficulty"],
            daily_study_hours=ctx["daily_study_hours"],
            **_extract_llm_kwargs(app_state),
        )
    except Exception as e:
        raise RuntimeError(
            f"Learn Mode streaming failed. Check Ollama service. Details: {e}"
        ) from e


def run_teacher_mode(
    topic: str,
    level: str | None = None,
    app_state: dict | None = None,
    student_id: int = 1,
) -> str:
    ctx = get_student_prompt_context(student_id)
    resolved_level = level or ctx["learning_level"]
    try:
        return explain_concept(
            topic=topic,
            level=resolved_level,
            preferred_style=ctx["preferred_style"],
            preferred_difficulty=ctx["preferred_difficulty"],
            **_extract_llm_kwargs(app_state),
        )
    except Exception as e:
        raise RuntimeError(
            f"Teacher Mode failed. Ensure Ollama is running and model is pulled. Details: {e}"
        ) from e


def stream_teacher_mode(
    topic: str,
    level: str | None = None,
    app_state: dict | None = None,
    student_id: int = 1,
):
    ctx = get_student_prompt_context(student_id)
    resolved_level = level or ctx["learning_level"]
    try:
        yield from stream_concept(
            concept=topic,
            level=resolved_level,
            preferred_style=ctx["preferred_style"],
            preferred_difficulty=ctx["preferred_difficulty"],
            **_extract_llm_kwargs(app_state),
        )
    except Exception as e:
        raise RuntimeError(
            f"Teacher Mode streaming failed. Check Ollama service. Details: {e}"
        ) from e


def create_quiz(
    topic: str,
    difficulty: str | None = None,
    count: int = 10,
    app_state: dict | None = None,
    student_id: int = 1,
) -> Quiz:
    ctx = get_student_prompt_context(student_id)
    resolved_difficulty = difficulty or ctx["preferred_difficulty"]
    kwargs = _extract_llm_kwargs(app_state)
    kwargs.pop("temperature", None)  # Test Mode enforces temperature=0 for JSON validity
    try:
        return generate_quiz(
            topic=topic,
            difficulty=resolved_difficulty,
            count=count,
            learning_level=ctx["learning_level"],
            preferred_style=ctx["preferred_style"],
            **kwargs,
        )
    except Exception as e:
        raise RuntimeError(
            f"Quiz generation failed. Ensure Ollama is running and model is pulled. Details: {e}"
        ) from e


def grade_quiz(quiz: Quiz, answers: list[str]) -> dict:
    return evaluate_quiz(
        quiz.questions,
        answers,
        default_difficulty=getattr(quiz, "difficulty", "Medium") or "Medium",
    )
