import threading
import flet as ft
from services.llm_service import create_quiz, grade_quiz
from services.history_service import log_completed_quiz


def build_test_view(page: ft.Page, app_state: dict) -> ft.Control:
    """
    Builds the interactive Test Mode screen backed by Pydantic-validated MCQs
    and atomic SQLite quiz + mastery logging.
    """
    quiz_state = {"quiz": None, "topic": "", "difficulty": "Medium", "selections": {}}

    topic_input = ft.TextField(
        label="Enter quiz topic (e.g., TCP, Normalization, Python)",
        expand=True,
        on_submit=lambda e: start_quiz_generation(e),
    )

    difficulty_dropdown = ft.Dropdown(
        label="Difficulty",
        width=140,
        value="Medium",
        options=[
            ft.dropdown.Option("Easy"),
            ft.dropdown.Option("Medium"),
            ft.dropdown.Option("Hard"),
        ],
    )

    count_dropdown = ft.Dropdown(
        label="Questions",
        width=130,
        value="3",
        options=[
            ft.dropdown.Option("3"),
            ft.dropdown.Option("4"),
            ft.dropdown.Option("5"),
            ft.dropdown.Option("6"),
            ft.dropdown.Option("7"),
            ft.dropdown.Option("8"),
            ft.dropdown.Option("9"),
            ft.dropdown.Option("10"),
        ],
    )

    status_ring = ft.ProgressRing(width=16, height=16, stroke_width=2, visible=False)
    status_text = ft.Text(
        f"Ready • Model: {app_state['model_name']}",
        size=12,
        color=ft.Colors.ON_SURFACE_VARIANT,
    )

    generate_btn = ft.FilledButton(
        "Generate Quiz",
        icon=ft.Icons.QUIZ,
        on_click=lambda e: start_quiz_generation(e),
    )

    questions_column = ft.Column(
        spacing=16,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text(
                "Enter a topic above and click Generate Quiz to start an interactive test.",
                italic=True,
                color=ft.Colors.ON_SURFACE_VARIANT,
            )
        ],
    )

    submit_btn = ft.FilledButton(
        "Submit & Grade Quiz",
        icon=ft.Icons.CHECK_CIRCLE,
        visible=False,
        on_click=lambda e: on_submit_quiz(e),
    )

    result_banner = ft.Container(visible=False)

    def render_questions(show_answers: bool = False):
        questions_column.controls.clear()
        quiz = quiz_state["quiz"]
        if not quiz:
            return

        for idx, mcq in enumerate(quiz.questions):
            selected = quiz_state["selections"].get(idx, "")

            def on_pick(e, q_idx=idx):
                quiz_state["selections"][q_idx] = e.control.value

            radio_group = ft.RadioGroup(
                value=selected,
                disabled=show_answers,
                on_change=on_pick,
                content=ft.Column(
                    spacing=6,
                    controls=[
                        ft.Radio(value="A", label=f"A) {mcq.option_a}"),
                        ft.Radio(value="B", label=f"B) {mcq.option_b}"),
                        ft.Radio(value="C", label=f"C) {mcq.option_c}"),
                        ft.Radio(value="D", label=f"D) {mcq.option_d}"),
                    ],
                ),
            )

            card_controls = [
                ft.Text(f"Q{idx + 1}. {mcq.question}", size=15, weight=ft.FontWeight.BOLD),
                radio_group,
            ]

            if show_answers:
                is_right = selected == mcq.correct_answer
                verdict_color = ft.Colors.GREEN_300 if is_right else ft.Colors.RED_300
                verdict_label = (
                    f"Correct ({mcq.correct_answer})"
                    if is_right
                    else f"Incorrect — Your answer: {selected or 'None'} | Correct: {mcq.correct_answer}"
                )
                card_controls.extend(
                    [
                        ft.Divider(height=1),
                        ft.Text(verdict_label, weight=ft.FontWeight.BOLD, color=verdict_color),
                        ft.Text(
                            f"Explanation: {mcq.explanation}",
                            size=13,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ]
                )

            questions_column.controls.append(
                ft.Container(
                    padding=16,
                    border_radius=12,
                    bgcolor=ft.Colors.SURFACE_CONTAINER,
                    border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                    content=ft.Column(spacing=10, controls=card_controls),
                )
            )

    async def apply_quiz_ready(quiz, topic: str, difficulty: str, count: int):
        quiz_state["quiz"] = quiz
        quiz_state["topic"] = topic
        quiz_state["difficulty"] = difficulty
        quiz_state["selections"] = {}
        render_questions(show_answers=False)
        submit_btn.visible = True
        status_text.value = f"Generated {count} questions on '{topic}'. Select your answers below."
        generate_btn.disabled = False
        topic_input.disabled = False
        status_ring.visible = False
        page.update()

    async def apply_quiz_error(err_msg: str):
        status_text.value = f"Error generating quiz: {err_msg}"
        generate_btn.disabled = False
        topic_input.disabled = False
        status_ring.visible = False
        page.update()

    def generate_worker(topic: str, difficulty: str, count: int):
        try:
            quiz = create_quiz(
                topic,
                difficulty=difficulty,
                count=count,
                app_state=app_state,
            )
            page.run_task(apply_quiz_ready, quiz, topic, difficulty, count)
        except Exception as ex:
            page.run_task(apply_quiz_error, str(ex))

    def start_quiz_generation(_):
        topic = topic_input.value.strip()
        if not topic:
            status_text.value = "Please enter a quiz topic first."
            page.update()
            return

        difficulty = difficulty_dropdown.value or "Medium"
        count = int(count_dropdown.value or "3")

        generate_btn.disabled = True
        topic_input.disabled = True
        submit_btn.visible = False
        result_banner.visible = False
        status_ring.visible = True
        status_text.value = f"Generating {count} {difficulty} MCQs on '{topic}' (structured JSON)..."
        questions_column.controls.clear()
        page.update()

        threading.Thread(
            target=generate_worker,
            args=(topic, difficulty, count),
            daemon=True,
        ).start()

    def on_submit_quiz(_):
        quiz = quiz_state["quiz"]
        if not quiz:
            return

        total = len(quiz.questions)
        if len(quiz_state["selections"]) < total:
            status_text.value = "Please answer all questions before submitting."
            page.update()
            return

        user_answers = [quiz_state["selections"].get(idx, "") for idx in range(total)]
        evaluation = grade_quiz(quiz, user_answers)

        log_completed_quiz(
            topic=quiz_state["topic"],
            difficulty=quiz_state["difficulty"],
            evaluation=evaluation,
        )

        render_questions(show_answers=True)
        submit_btn.visible = False

        score = evaluation["score"]
        pct = evaluation["percentage"]
        passed = pct >= 60
        result_banner.bgcolor = ft.Colors.GREEN_900 if passed else ft.Colors.RED_900
        result_banner.border = ft.Border.all(1, ft.Colors.GREEN_400 if passed else ft.Colors.RED_500)
        result_banner.padding = 14
        result_banner.border_radius = 12
        result_banner.content = ft.Text(
            f"Quiz Complete & Saved to SQLite! Score: {score}/{total} ({pct}%)"
            + ("" if passed else " — Flagged on Dashboard for revision."),
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.GREEN_200 if passed else ft.Colors.RED_200,
        )
        result_banner.visible = True
        status_text.value = "Results and topic mastery updated in SQLite."
        page.update()

    return ft.Column(
        expand=True,
        spacing=16,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Column(
                spacing=2,
                controls=[
                    ft.Text("Test Mode", size=26, weight=ft.FontWeight.BOLD),
                    ft.Text(
                        "Take a deterministic MCQ quiz and automatically update your topic mastery.",
                        size=13,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
            ),
            ft.Row(spacing=12, controls=[topic_input, difficulty_dropdown, count_dropdown, generate_btn]),
            ft.Row(spacing=8, controls=[status_ring, status_text]),
            ft.Container(
                expand=True,
                padding=20,
                border_radius=12,
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(
                    scroll=ft.ScrollMode.AUTO,
                    auto_scroll=True,
                    expand=True,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[result_banner, questions_column],
                    ),
                ),

            ft.Row(alignment=ft.MainAxisAlignment.END, controls=[submit_btn]),
        ],
    )