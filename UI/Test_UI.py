import threading
import flet as ft
from services.llm_service import create_quiz, grade_quiz
from services.history_service import log_completed_quiz


def build_test_view(page: ft.Page, app_state: dict) -> ft.Control:
    """
    Builds the Test Mode screen with topic/difficulty/count inputs,
    non-blocking Pydantic MCQ generation, interactive radio cards,
    and atomic MySQL grading & mastery logging.
    """
    is_generating = {"active": False}
    quiz_state = {"quiz": None, "submitted": False}
    radio_groups: list[ft.RadioGroup] = []

    topic_input = ft.TextField(
        label="Enter a topic to test yourself on",
        hint_text="e.g., Retrieval-Augmented Generation, Java OOP, Neural Networks",
        expand=True,
        on_submit=lambda _: start_quiz_generation(None),
    )

    difficulty_dropdown = ft.Dropdown(
        label="Difficulty",
        value="Medium",
        width=150,
        options=[
            ft.dropdown.Option("Easy"),
            ft.dropdown.Option("Medium"),
            ft.dropdown.Option("Hard"),
        ],
    )

    count_dropdown = ft.Dropdown(
        label="Questions",
        value="3",
        width=130,
        options=[
            ft.dropdown.Option("3"),
            ft.dropdown.Option("5"),
        ],
    )

    status_ring = ft.ProgressRing(width=18, height=18, stroke_width=2, visible=False)
    status_text = ft.Text(
        f"Ready • Model: {app_state['model_name']}",
        size=13,
        color=ft.Colors.ON_SURFACE_VARIANT,
    )

    score_banner = ft.Container(visible=False)
    questions_column = ft.Column(
        spacing=16,
        controls=[
            ft.Text(
                "Enter a topic above and click Generate Quiz to start.",
                italic=True,
                color=ft.Colors.ON_SURFACE_VARIANT,
            )
        ],
    )

    submit_btn = ft.FilledButton(
        "Submit & Grade Quiz",
        icon=ft.Icons.CHECK_CIRCLE_OUTLINE,
        visible=False,
    )

    def render_quiz_cards(quiz, evaluation: dict | None = None):
        questions_column.controls.clear()
        radio_groups.clear()

        details = evaluation["details"] if evaluation else []

        for idx, mcq in enumerate(quiz.questions):
            rg = ft.RadioGroup(
                value=details[idx]["user_answer"] if evaluation else None,
                disabled=evaluation is not None,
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
            radio_groups.append(rg)

            card_controls = [
                ft.Text(f"Q{idx + 1}. {mcq.question}", size=15, weight=ft.FontWeight.W_600),
                rg,
            ]

            border_color = ft.Colors.OUTLINE_VARIANT

            if evaluation:
                item = details[idx]
                if item["is_correct"]:
                    border_color = ft.Colors.GREEN_400
                    feedback = ft.Text(
                        f"✓ Correct! ({mcq.correct_answer}) — {mcq.explanation}",
                        size=13,
                        color=ft.Colors.GREEN_300,
                    )
                else:
                    border_color = ft.Colors.RED_400
                    picked = item["user_answer"] or "None"
                    feedback = ft.Text(
                        f"✗ Your answer: {picked} | Correct: {mcq.correct_answer} — {mcq.explanation}",
                        size=13,
                        color=ft.Colors.RED_300,
                    )
                card_controls.append(ft.Divider(height=1))
                card_controls.append(feedback)

            questions_column.controls.append(
                ft.Container(
                    padding=16,
                    border_radius=12,
                    bgcolor=ft.Colors.SURFACE_CONTAINER,
                    border=ft.Border.all(1, border_color),
                    content=ft.Column(spacing=10, controls=card_controls),
                )
            )

    def generate_worker(topic: str, difficulty: str, count: int):
        try:
            quiz = create_quiz(
                topic=topic,
                difficulty=difficulty,
                count=count,
                app_state=app_state,
            )
            quiz_state["quiz"] = quiz
            quiz_state["submitted"] = False

            render_quiz_cards(quiz, evaluation=None)
            submit_btn.visible = True
            submit_btn.disabled = False
            status_text.value = (
                f"Generated {len(quiz.questions)} {difficulty} questions for '{topic}'."
            )
        except Exception as ex:
            status_text.value = f"Error: {ex}"
        finally:
            is_generating["active"] = False
            generate_btn.disabled = False
            topic_input.disabled = False
            difficulty_dropdown.disabled = False
            count_dropdown.disabled = False
            status_ring.visible = False
            page.update()

    def start_quiz_generation(_):
        topic = topic_input.value.strip()
        if not topic:
            status_text.value = "Please enter a topic first."
            page.update()
            return

        if is_generating["active"]:
            return

        difficulty = difficulty_dropdown.value or "Medium"
        count = int(count_dropdown.value or "3")

        is_generating["active"] = True
        generate_btn.disabled = True
        topic_input.disabled = True
        difficulty_dropdown.disabled = True
        count_dropdown.disabled = True
        submit_btn.visible = False
        score_banner.visible = False
        status_ring.visible = True
        status_text.value = f"Generating {count} {difficulty} MCQs on '{topic}' (please wait)..."
        questions_column.controls.clear()
        page.update()

        threading.Thread(
            target=generate_worker,
            args=(topic, difficulty, count),
            daemon=True,
        ).start()

    def on_submit_quiz(_):
        quiz = quiz_state["quiz"]
        if not quiz or quiz_state["submitted"]:
            return

        user_answers = [rg.value or "" for rg in radio_groups]
        if any(ans == "" for ans in user_answers):
            status_text.value = "Please answer all questions before submitting."
            page.update()
            return

        evaluation = grade_quiz(quiz, user_answers)
        quiz_state["submitted"] = True
        submit_btn.disabled = True

        try:
            log_completed_quiz(
                topic=quiz.topic,
                difficulty=quiz.difficulty,
                evaluation=evaluation,
            )
            save_note = "Saved to MySQL & updated topic mastery."
        except Exception as ex:
            save_note = f"Graded, but MySQL save failed: {ex}"

        pct = evaluation["percentage"]
        passed = pct >= 60.0
        score_banner.bgcolor = ft.Colors.GREEN_900 if passed else ft.Colors.RED_900
        score_banner.padding = 14
        score_banner.border_radius = 12
        score_banner.visible = True
        score_banner.content = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Text(
                    f"Final Score: {evaluation['score']}/{evaluation['total']} ({pct}%)",
                    size=16,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Text(save_note, size=13),
            ],
        )

        render_quiz_cards(quiz, evaluation=evaluation)
        status_text.value = f"Quiz complete • {save_note}"
        page.update()

    submit_btn.on_click = on_submit_quiz

    generate_btn = ft.FilledButton(
        "Generate Quiz",
        icon=ft.Icons.QUIZ,
        on_click=start_quiz_generation,
    )

    return ft.Column(
        expand=True,
        spacing=16,
        controls=[
            # Header
            ft.Column(
                spacing=2,
                controls=[
                    ft.Text("Test Mode", size=26, weight=ft.FontWeight.BOLD),
                    ft.Text(
                        "Generate structured MCQs, test your recall, and log topic mastery to MySQL.",
                        size=13,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
            ),
            # Input Bar
            ft.Row(
                spacing=12,
                controls=[
                    topic_input,
                    difficulty_dropdown,
                    count_dropdown,
                    generate_btn,
                ],
            ),
            # Status Strip
            ft.Row(
                spacing=10,
                controls=[
                    status_ring,
                    status_text,
                ],
            ),
            # Score Result Banner
            score_banner,
            # Scrollable Questions List
            ft.Container(
                expand=True,
                content=ft.Column(
                    scroll=ft.ScrollMode.AUTO,
                    expand=True,
                    spacing=14,
                    controls=[questions_column, submit_btn],
                ),
            ),
        ],
    )