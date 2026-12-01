import time

MOCK_ROADMAP = """## 1. Topic Overview
Retrieval-Augmented Generation (RAG) combines local document search with a Large Language Model so answers stay grounded in your own study notes rather than guessing.

## 2. Step-by-Step Learning Roadmap
- **Stage 1: Document Loading & Chunking**
  - **Key Concepts:** Extracting text from PDFs, splitting text into overlapping chunks.
  - **Mini Practice Task:** Extract text from a 5-page PDF and print 500-character chunks.
- **Stage 2: Embeddings & Vector Search**
  - **Key Concepts:** Converting text to vectors, cosine similarity search.
  - **Mini Practice Task:** Store chunks in ChromaDB and query the top 3 matches.

## 3. Estimated Timeline
- **Week 1:** PDF extraction, chunking, and local embeddings.
- **Week 2:** Vector retrieval + LangChain answer generation with citations.
"""

MOCK_EXPLANATION = """## 1. What It Is
A **Vector Database** stores text as numerical lists (embeddings) so software can search by *meaning* instead of exact keyword matches.

## 2. Why It Matters
- Finds relevant notes even when your question uses different words.
- Keeps local LLMs accurate without retraining the model.

## 3. How It Works
1. Pass text through an embedding model to get a vector.
2. Save the vector alongside the original text and page number.
3. Convert the student's question into a vector and fetch the closest matches.
"""

MOCK_QUIZ = [
    {
        "question": "Why does Test Mode use temperature=0 with structured JSON output?",
        "options": {
            "A": "To make the model generate longer essays",
            "B": "To keep responses deterministic and strictly follow the schema",
            "C": "To enable internet search",
            "D": "To speed up MySQL queries",
        },
        "correct": "B",
        "explanation": "Setting temperature=0 removes randomness so the model adheres to the JSON schema reliably.",
    },
    {
        "question": "Why should LLM generation run in a background thread in Flet?",
        "options": {
            "A": "To prevent the desktop window from freezing during inference",
            "B": "Because Flet cannot display Markdown",
            "C": "To bypass Ollama completely",
            "D": "To compress the database",
        },
        "correct": "A",
        "explanation": "CPU inference takes several seconds; a background worker keeps buttons like Stop Generation clickable.",
    },
]

MOCK_HISTORY = {
    "topics": [
        {"id": 1, "topic": "Artificial Intelligence", "created_at": "2026-11-30 14:30", "content": MOCK_ROADMAP},
        {"id": 2, "topic": "Java Programming", "created_at": "2026-11-30 16:10", "content": MOCK_ROADMAP},
    ],
    "sessions": [
        {"id": 1, "concept": "Vector Databases", "created_at": "2026-12-01 10:15", "content": MOCK_EXPLANATION},
    ],
    "quizzes": [
        {"id": 1, "topic": "Python Decorators", "score": 2, "total": 3, "percentage": 66.7, "created_at": "2026-12-01 11:00"},
        {"id": 2, "topic": "Neural Networks", "score": 1, "total": 3, "percentage": 33.3, "created_at": "2026-12-01 12:20"},
    ],
}


def mock_stream_text(text: str):
    """Simulates word-by-word CPU streaming just like Ollama."""
    for word in text.split(" "):
        time.sleep(0.03)
        yield word + " "