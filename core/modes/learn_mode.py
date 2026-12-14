from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from core.config import llm_config


SYSTEM_PROMPT = """You are an expert study planner for students.
Given a broad subject and target duration, create a clear, beginner-friendly learning plan.
Follow this exact structure using Markdown:

## 1. Topic Overview
Write a simple 3-4 sentence summary explaining what the subject is and why it matters.

## 2. Step-by-Step Learning Roadmap
Break the subject into 4 to 5 logical stages from beginner to intermediate. For each stage, list:
- **Stage Name**
- **Key Concepts to Learn** (2-3 bullet points)
- **Mini Practice Task** (1 practical exercise)

## 3. Estimated Timeline
Provide a realistic schedule fitting within {duration}, assuming 1 hour of study per day.

Keep the language clear, structured, and direct."""


def _get_learn_chain(
    model_name: str | None = None,
    temperature: float | None = None,
    num_ctx: int | None = None,
    num_predict: int | None = None,
):
    llm = ChatOllama(
        model=model_name or llm_config.default_model,
        base_url=llm_config.base_url,
        temperature=llm_config.temperature if temperature is None else temperature,
        reasoning=llm_config.reasoning,
        num_ctx=num_ctx or llm_config.num_ctx,
        num_predict=num_predict or llm_config.num_predict,
        keep_alive=llm_config.keep_alive,
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human", "Create a {duration} study plan for the subject: {subject}"),
    ])

    return prompt | llm | StrOutputParser()


def generate_learning_plan(
    subject: str,
    duration: str = "4 weeks",
    model_name: str | None = None,
    **llm_kwargs,
) -> str:
    """Returns the complete learning plan as a single string."""
    chain = _get_learn_chain(model_name=model_name, **llm_kwargs)
    return chain.invoke({"subject": subject, "duration": duration})


def stream_learning_plan(
    subject: str,
    duration: str = "4 weeks",
    model_name: str | None = None,
    **llm_kwargs,
):
    """Yields response chunks in real time as the CPU generates them."""
    chain = _get_learn_chain(model_name=model_name, **llm_kwargs)
    for chunk in chain.stream({"subject": subject, "duration": duration}):
        yield chunk