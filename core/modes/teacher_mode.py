from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

SYSTEM_PROMPT = """You are a patient, expert teacher for students.
Given a specific concept, explain it clearly from first principles.
Follow this exact structure using Markdown:

## 1. What It Is
Define the concept in 2-3 simple, jargon-free sentences.

## 2. Why It Matters
Explain the problem it solves and why students or developers use it (2-3 bullet points).

## 3. How It Works
Break down the core mechanism step-by-step in 3 to 4 numbered steps.

## 4. Real-World Analogy & Example
Give one relatable everyday analogy and one concrete technical example.

## 5. Practical Implementation Guide
Provide a short, runnable code snippet or a 3-step hands-on mini exercise to try it out.

Keep the explanation clear, practical, and easy to follow."""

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
            ("human", "teach me the following concept: {concept}"),
        ])
    return prompt | llm | StrOutputParser()

    

def teach_concept(concept: str, model_name : str = "qwen3.5:2b") -> str:
    """Generates a structured explanation (What, Why, How, Example, Implementation) for a concept."""
    return _get_learn_chain(model_name).invoke({"concept": concept})

def stream_concept(concept: str, model_name: str = "qwen3.5:2b"):
    """Yields response chunks in real time as the CPU generates them."""
    for chunk in _get_learn_chain(model_name).stream({"concept": concept}):
        yield chunk

if __name__ == "__main__":
    user_concept = input("Enter a specific concept to learn (press Enter for 'RAG'): ").strip()
    if not user_concept:
        user_concept = "RAG (retrival-agumented generation)"

    print(f"\nTeaching  '{user_concept}'...\n")
    for chunk in stream_concept(user_concept):
        print(chunk, end="", flush=True)
    print()