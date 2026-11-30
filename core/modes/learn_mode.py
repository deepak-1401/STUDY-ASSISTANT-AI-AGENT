from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

SYSTEM_PROMPT = """You are an expert study planner for students.
Given a broad topic, create a clear, beginner-friendly learning plan.
Follow this exact structure using Markdown:

## 1. Topic Overview
Write a simple 3-4 sentence summary explaining what the topic is and why it matters.

## 2. Step-by-Step Learning Roadmap
Break the topic into 4 to 5 logical stages from beginner to intermediate. For each stage, list:
- **Stage Name**
- **Key Concepts to Learn** (2-3 bullet points)
- **Mini Practice Task** (1 practical exercise)

## 3. Estimated Timeline
Provide a realistic week-by-week schedule assuming 1 hour of study per day.

Keep the language clear, structured, and direct."""


def _get_learn_chain(model_name: str = "qwen3.5:2b"):
    llm = ChatOllama(
        model=model_name,
        temperature=0.3,
        reasoning=False,
        num_ctx=2048,
        num_predict=-1,
        keep_alive="30m",
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human", "Create a study plan for the topic: {topic}"),
    ])

    return prompt | llm | StrOutputParser()


def generate_learning_plan(topic: str, model_name: str = "qwen3.5:2b") -> str:
    """Returns the full learning plan as a single string."""
    return _get_learn_chain(model_name).invoke({"topic": topic})


def stream_learning_plan(topic: str, model_name: str = "qwen3.5:2b"):
    """Yields response chunks in real time as the CPU generates them."""
    for chunk in _get_learn_chain(model_name).stream({"topic": topic}):
        yield chunk


if __name__ == "__main__":
    user_topic = input("Enter a topic to learn (press Enter for 'Artificial Intelligence'): ").strip()
    if not user_topic:
        user_topic = "Artificial Intelligence"

    print(f"\nGenerating learning plan for '{user_topic}'...\n")
    for chunk in stream_learning_plan(user_topic):
        print(chunk, end="", flush=True)
    print()
