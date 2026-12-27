from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from core.modes._llm_factory import get_chat_ollama

SYSTEM_PROMPT = """You are a patient, expert teacher for students.
Tailor your depth to the student's requested level ({level}):
- Beginner: Simple analogies, zero assumed jargon, foundational intuition.
- Intermediate: Technical mechanics, practical trade-offs, clean code examples.
- Exam Prep: Crisp definitions, key formulas/rules, common pitfalls, and viva-ready points.

Active student preferences:
- Preferred explanation style: {preferred_style}
- Preferred practice difficulty: {preferred_difficulty}

Follow this exact structure using Markdown:

## 1. What It Is
Define the concept in 2-3 clear sentences.

## 2. Why It Matters
Explain the problem it solves and why students or developers use it (2-3 bullet points).

## 3. How It Works
Break down the core mechanism step-by-step in 3 to 4 numbered steps.

## 4. Real-World Analogy & Example
Give one relatable everyday analogy and one concrete technical example.

## 5. Practical Implementation Guide
Provide a short, runnable code snippet or a 3-step hands-on mini exercise ({preferred_difficulty} difficulty) to try it out.

Keep the explanation clear, practical, and easy to follow."""


_TEACHER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "Teach me the following concept at a {level} level: {topic}"),
])
_STR_PARSER = StrOutputParser()


def _get_teacher_chain(
    model_name: str | None = None,
    temperature: float | None = None,
    num_ctx: int | None = None,
    num_predict: int | None = None,
):
    llm = get_chat_ollama(
        model_name=model_name,
        temperature=temperature,
        num_ctx=num_ctx,
        num_predict=num_predict,
    )
    return _TEACHER_PROMPT | llm | _STR_PARSER


def explain_concept(
    topic: str,
    level: str = "Beginner",
    preferred_style: str = "Step-by-step with examples",
    preferred_difficulty: str = "Medium",
    model_name: str | None = None,
    **llm_kwargs,
) -> str:
    """Returns the complete concept explanation tailored to student profile."""
    chain = _get_teacher_chain(model_name=model_name, **llm_kwargs)
    return chain.invoke({
        "topic": topic,
        "level": level,
        "preferred_style": preferred_style,
        "preferred_difficulty": preferred_difficulty,
    })


def stream_concept(
    concept: str,
    level: str = "Beginner",
    preferred_style: str = "Step-by-step with examples",
    preferred_difficulty: str = "Medium",
    model_name: str | None = None,
    **llm_kwargs,
):
    """Yields explanation chunks in real time as the CPU generates them."""
    chain = _get_teacher_chain(model_name=model_name, **llm_kwargs)
    for chunk in chain.stream({
        "topic": concept,
        "level": level,
        "preferred_style": preferred_style,
        "preferred_difficulty": preferred_difficulty,
    }):
        yield chunk


# Backward-compatible alias for older imports
teach_concept = explain_concept