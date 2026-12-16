# Study Assistant AI Agent (v1.0)

A **100% offline, local-first desktop AI study assistant** built with **Python**, **Flet**, **LangChain**, **Ollama (`qwen3.5:2b`)**, and **SQLite**[cite: 2, 4, 6, 10]. Designed to run completely locally on consumer laptops—including CPU-only machines—with zero cloud API keys, zero subscription fees, and zero external database setup[cite: 2, 4].

---

## Key Features

- **Learn Mode (Curriculum & Roadmap Generator):** Generates structured topic overviews, 4-to-5 stage beginner-to-intermediate roadmaps, practice tasks, and weekly study schedules with live token streaming and **Stop Generation** support[cite: 6, 8, 9].
- **Teacher Mode (First-Principles Concept Tutor):** Explains specific concepts across three depth levels (**Beginner**, **Intermediate**, **Exam Prep**) using a structured _What, Why, How, Analogy, and Practical Example_ format[cite: 6, 9].
- **Test Mode (Deterministic MCQ Assessment):** Generates validated multiple-choice quizzes using **Pydantic** structured JSON schemas (`json_schema` mode), grades responses automatically, provides per-question explanations, and updates topic mastery[cite: 3, 4, 6].
- **Adaptive Mastery Dashboard:** Tracks saved roadmaps, concept notes, quizzes taken, and average scores, automatically flagging weak topics (`< 60%` average score) for targeted revision in Teacher Mode[cite: 7].
- **Persistent Local Study History:** Automatically saves all generated roadmaps, explanations, and granular quiz attempts in a local **SQLite** database (`~/.study_assistant/study_assistant.db`)[cite: 6, 10].
- **Dual Interfaces:** Includes a 6-screen native **Flet** desktop GUI (`app.py`) alongside an interactive terminal router (`main.py`)[cite: 6].

---

## System Architecture

```text
+-------------------------------------------------------------------+
|                     Presentation Layer                            |
|   Flet Desktop GUI (app.py + UI/)     |     CLI Router (main.py)  |
+-------------------------------------------------------------------+
                                 |
                                 v
+-------------------------------------------------------------------+
|                       Service Layer (services/)                   |
|  llm_service.py  |  history_service.py  |  progress_service.py    |
+-------------------------------------------------------------------+
                                 |
                 +---------------+---------------+
                 v                               v
+---------------------------------+ +-------------------------------+
|        Core AI Engine           | |       Local Persistence       |
|  core/modes/ (Learn, Teacher,   | |  core/database.py (sqlite3)   |
|  Test) + core/config.py         | |  ~/.study_assistant/*.db      |
+---------------------------------+ +-------------------------------+
                 |
                 v
+-------------------------------------------------------------------+
|              Local Inference Runtime (Ollama)                     |
|   qwen3.5:2b (reasoning=False, num_ctx=2048, keep_alive="30m")    |
+-------------------------------------------------------------------+

study assistant AI agent/
├── core/
│   ├── modes/
│   │   ├── learn_mode.py       # Streaming roadmap & timeline generator
│   │   ├── teacher_mode.py     # Level-based first-principles concept explainer
│   │   └── test_mode.py        # Pydantic-validated MCQ generator & grader
│   ├── config.py               # Centralized SQLite path & Ollama CPU parameters
│   └── database.py             # Zero-config SQLite schema & atomic transactions
├── services/
│   ├── llm_service.py          # Ollama health checks & mode wrappers
│   ├── history_service.py      # Persistence for roadmaps, notes & quiz breakdowns
│   └── progress_service.py     # Dashboard metrics & weak-topic analytics
├── UI/
│   ├── Dashboard_UI.py         # Live metrics, health status & weak-topic alerts
│   ├── Learn_UI.py             # Learn Mode screen with async event-loop streaming
│   ├── Teacher_UI.py           # Teacher Mode screen with depth selector
│   ├── Test_UI.py              # Interactive MCQ quiz cards & instant grading
│   ├── History_UI.py           # Split-pane browser for saved study material
│   └── Setting_UI.py           # Runtime model & parameter configuration
├── app.py                      # Flet desktop application entry point
├── main.py                     # Terminal CLI entry point
├── requirements.txt            # Direct Python dependencies
└── installer.iss               # Inno Setup script for Windows installer packaging
```
