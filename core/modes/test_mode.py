from typing import Literal
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from core.modes._llm_factory import get_chat_ollama


class MCQ(BaseModel):
    question: str = Field(description="Clear multiple-choice question testing understanding of the topic.")
    option_a: str = Field(description="Option A text without any 'A.' prefix.")
    option_b: str = Field(description="Option B text without any 'B.' prefix.")
    option_c: str = Field(description="Option C text without any 'C.' prefix.")
    option_d: str = Field(description="Option D text without any 'D.' prefix.")
    correct_answer: Literal["A", "B", "C", "D"] = Field(description="The single correct option letter: A, B, C, or D.")
    explanation: str = Field(description="Brief 1-2 sentence explanation of why the correct option is right.")
    difficulty: Literal["Easy", "Medium", "Hard"] = Field(
        default="Medium",
        description="Difficulty rating of this question: Easy, Medium, or Hard.",
    )


class Quiz(BaseModel):
    topic: str = Field(description="The topic covered by this quiz.")
    difficulty: str = Field(default="Medium", description="Difficulty level of the quiz.")
    questions: list[MCQ] = Field(description="List of generated multiple-choice questions.")


SYSTEM_PROMPT = """You are an expert examiner creating multiple-choice questions for students.
Generate accurate, conceptual MCQs matching the requested topic, difficulty ({difficulty}), and question count.
Student profile context:
- Learning level: {learning_level}
- Preferred explanation style: {preferred_style}
Rules:
- Return ONLY valid JSON matching the schema.
- Each question must have 4 distinct, plausible options (A, B, C, D).
- Only one option can be correct.
- Avoid trick wording; focus on testing genuine understanding.
- Set each question's difficulty to match its actual challenge level ({difficulty} by default).
- Keep explanations concise, clear, and aligned with the student's preferred style."""


_QUIZ_PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "Generate {count} {difficulty}-level multiple-choice questions on the topic: {topic}"),
])


def generate_quiz(
    topic: str,
    difficulty: str = "Medium",
    count: int = 3,
    num_questions: int | None = None,
    learning_level: str = "Beginner",
    preferred_style: str = "Step-by-step with examples",
    model_name: str | None = None,
    num_ctx: int | None = None,
    num_predict: int | None = None,
) -> Quiz:
    """Generates a structured Quiz object tailored to difficulty and student profile."""
    q_count = num_questions if num_questions is not None else count

    llm = get_chat_ollama(
        model_name=model_name,
        temperature=0,
        num_ctx=num_ctx,
        num_predict=num_predict,
    )

    structured_llm = llm.with_structured_output(Quiz, method="json_schema")
    chain = _QUIZ_PROMPT | structured_llm
    quiz = chain.invoke({
        "topic": topic,
        "difficulty": difficulty,
        "count": q_count,
        "learning_level": learning_level,
        "preferred_style": preferred_style,
    })
    quiz.difficulty = difficulty
    for mcq in quiz.questions:
        if mcq.difficulty not in {"Easy", "Medium", "Hard"}:
            mcq.difficulty = difficulty
    return quiz


def evaluate_quiz(
    questions: list[MCQ],
    answers: list[str],
    default_difficulty: str = "Medium",
) -> dict:
    """Grades student answers against MCQ keys and returns detailed per-question results."""
    score = 0
    total = len(questions)
    breakdown = []

    for idx, mcq in enumerate(questions):
        user_ans = answers[idx].strip().upper() if idx < len(answers) and answers[idx] else ""
        is_correct = user_ans == mcq.correct_answer
        if is_correct:
            score += 1

        raw_diff = getattr(mcq, "difficulty", None) or default_difficulty
        item_difficulty = raw_diff if raw_diff in {"Easy", "Medium", "Hard"} else default_difficulty

        breakdown.append({
            "question": mcq.question,
            "question_text": mcq.question,
            "difficulty": item_difficulty,
            "option_a": mcq.option_a,
            "option_b": mcq.option_b,
            "option_c": mcq.option_c,
            "option_d": mcq.option_d,
            "correct_answer": mcq.correct_answer,
            "user_answer": user_ans or None,
            "is_correct": is_correct,
            "explanation": mcq.explanation,
        })

    percentage = round((score / total) * 100, 1) if total > 0 else 0.0
    return {
        "score": score,
        "total": total,
        "percentage": percentage,
        "details": breakdown,
    }