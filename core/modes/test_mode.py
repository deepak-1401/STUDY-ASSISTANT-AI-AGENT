from typing import Literal
from pydantic import BaseModel , Field
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate

class MCQ(BaseModel):
    question: str = Field(description="clean multiple choice question testing understanding of the topic.")
    option_a: str = Field(description="Option A text without any 'A.' prefix.")
    option_b: str = Field(description="Option B text without any 'B.' prefix.")
    option_c: str = Field(description="Option C text without any 'C.' prefix.")
    option_d: str = Field(description="Option D text without any 'D.' prefix.")
    correct_answer: Literal["A","B","C","D",] = Field(description="The single correct option letter: A, B, C, or D.")
    explanation: str = Field(description="Brief 1-2 sentence explanation of why the correct option is right.")

class Quiz(BaseModel):
    topic: str = Field(description="The topic covered by this quiz. ")
    questions: list[MCQ] = Field(description="List of generated multiple-choice questions.")

SYSTEM_PROMPT = """You are an expert examiner creating multiple-choice questions for students.
Generate accurate, conceptual MCQs based on the requested topic and question count.
Rules:
- Each question must have 4 distinct, plausible options (A, B, C, D).
- Only one option can be correct.
- Avoid trick wording; focus on testing genuine understanding.
- Keep explanations concise and clear."""

def generate_quiz(topic: str, num_questions: int = 10, model_name: str = "qwen3.5:2b") -> Quiz:
    llm = ChatOllama(
        model = model_name,
        temperature= 0.0,
        reasoning=False,
        num_predict=2048,

    )

    structured_llm = llm.with_structured_output(Quiz,method="json_schema")

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human", "Generate {num_questions} multiple-choice questions on the topic: {topic}")
    ])

    chain = prompt | structured_llm
    return chain.invoke({"topic": topic, "num_questions": num_questions})

if __name__ == "__main__":
    user_topic = input("Enter a topic to test (press Enter for 'Artificial Intelligence'): ").strip()
    if not user_topic:
        user_topic = "Artificial Intelligence"

    count_input = input("Number of questions (press Enter for 3): ").strip()
    num_q = int(count_input) if count_input.isdigit() and int(count_input) > 0 else 3

    print(f"\nGenerating {num_q} MCQs on '{user_topic}'...\n")
    quiz = generate_quiz(user_topic, num_questions=num_q)

    score = 0
    for idx, mcq in enumerate(quiz.questions, start=1):
        print(f"Q{idx}. {mcq.question}")
        print(f"  A) {mcq.option_a}")
        print(f"  B) {mcq.option_b}")
        print(f"  C) {mcq.option_c}")
        print(f"  D) {mcq.option_d}")

        ans = ""
        while ans not in {"A", "B", "C", "D"}:
            ans = input("Your answer (A/B/C/D): ").strip().upper()

        if ans == mcq.correct_answer:
            print("Correct!")
            score += 1
        else:
            print(f"Incorrect. Correct answer: {mcq.correct_answer}")
        print(f"Explanation: {mcq.explanation}\n")

    print(f"Final Score: {score}/{len(quiz.questions)}")