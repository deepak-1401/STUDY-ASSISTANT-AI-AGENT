from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from core.modes._llm_factory import get_chat_ollama


SYSTEM_PROMPT = """You are an expert study planner for students.
Given a broad subject and target duration, create a clear, structured learning plan.
Adapt your plan to the active student profile:
- Learning level: {learning_level}
- Preferred explanation style: {preferred_style}
- Preferred quiz/practice difficulty: {preferred_difficulty}
- Daily study commitment: {daily_study_hours} hour(s) per day

Follow this exact structure using Markdown:

## 1. Topic Overview
Write a simple 3-4 sentence summary explaining what the subject is and why it matters.

## 2. Step-by-Step Learning Roadmap
Break the subject into 4 to 5 logical stages matching a {learning_level} learner. For each stage, list:
- **Stage Name**
- **Key Concepts to Learn** (2-3 bullet points)
- **Mini Practice Task** (1 practical exercise at {preferred_difficulty} difficulty)

## 3. Estimated Timeline
Provide a realistic schedule fitting within {duration}, assuming {daily_study_hours} hour(s) of study per day.

Keep the language clear, structured, and aligned with the student's preferred style."""


_LEARN_PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "Create a {duration} study plan for the subject: {subject}"),
])
_STR_PARSER = StrOutputParser()


def _get_learn_chain(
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
    return _LEARN_PROMPT | llm | _STR_PARSER


def generate_learning_plan(
    subject: str,
    duration: str = "4 weeks",
    learning_level: str = "Beginner",
    preferred_style: str = "Step-by-step with examples",
    preferred_difficulty: str = "Medium",
    daily_study_hours: float = 1.0,
    model_name: str | None = None,
    **llm_kwargs,
) -> str:
    """Returns the complete learning plan as a single string."""
    chain = _get_learn_chain(model_name=model_name, **llm_kwargs)
    return chain.invoke({
        "subject": subject,
        "duration": duration,
        "learning_level": learning_level,
        "preferred_style": preferred_style,
        "preferred_difficulty": preferred_difficulty,
        "daily_study_hours": daily_study_hours,
    })


def stream_learning_plan(
    subject: str,
    duration: str = "4 weeks",
    learning_level: str = "Beginner",
    preferred_style: str = "Step-by-step with examples",
    preferred_difficulty: str = "Medium",
    daily_study_hours: float = 1.0,
    model_name: str | None = None,
    **llm_kwargs,
):
    """Yields response chunks in real time as the CPU generates them."""
    chain = _get_learn_chain(model_name=model_name, **llm_kwargs)
    for chunk in chain.stream({
        "subject": subject,
        "duration": duration,
        "learning_level": learning_level,
        "preferred_style": preferred_style,
        "preferred_difficulty": preferred_difficulty,
        "daily_study_hours": daily_study_hours,
    }):
        yield chunk