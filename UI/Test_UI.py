import threading
import time
import flet as ft
from UI.mock_data import MOCK_QUIZ


def build_test_view(page: ft.Page, app_state: dict) -> ft.Control:
    """
    Builds the Test Mode screen with topic + question count inputs,
    simulated non-blocking quiz generation, interactive MCQ cards,
    and automatic grading with explanations.
    """
    state = {
        "questions": [],
        "user_answers": {},
        "submitted": False,
        "is_generating": False,
    }

    topic_input = ft.TextField(
        label="Enter a topic to test yourself on",
        hint_text="e.g., Artificial Intelligence, Python Decorators, Neural Networks",
        expand=True,
        on_submit=lambda _: start_quiz_generation(None),
    )

    count_dropdown = ft.Dropdown(
        label="Questions",
        value="3",
        width=130,
        options=[
            ft.dropdown.Option("2"),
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

    status_ring = ft.ProgressRing(width=18, height=18, stroke_width=2, visible=False)
    status_text = ft.Text(
        f"Ready • Structured JSON Mode (temp=0) • Model: {app_state['model_name']}",
        size=13,
        color=ft.Colors.ON_SURFACE_VARIANT,
    )

    quiz_container = ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=16,
        controls=[
            ft.Text(
                "Enter a topic above and click Generate Quiz to start an MCQ test.",
                italic=True,
                color=ft.Colors.ON_SURFACE_VARIANT,
            )
        ],
    )

    score_banner = ft.Container(visible=False)

    def render_questions():
        quiz_container.controls.clear()

        for idx, q in enumerate(state["questions"]):
            selected_opt = state["user_answers"].get(idx)
            correct_opt = q["correct"]

            def make_on_change(q_index: int):
                def handler(e):
                    if not state["submitted"]:
                        state["user_answers"][q_index] = e.control.value
                return handler

            radio_options = []
            for letter in ["A", "B", "C", "D"]:
                opt_text = f"{letter}) {q['options'][letter]}"
                label_color = None
                if state["submitted"]:
                    if letter == correct_opt:
                        label_color = ft.Colors.GREEN_300
                        opt_text += "  ✓ (Correct)"
                    elif letter == selected_opt and selected_opt != correct_opt:
                        label_color = ft.Colors.ERROR
                        opt_text += "  ✗ (Your choice)"

                radio_options.append(
                    ft.Radio(
                        value=letter,
                        label=opt_text,
                        disabled=state["submitted"],
                        label_style=ft.TextStyle(color=label_color) if label_color else None,
                    )
                )

            feedback_box = ft.Container(visible=False)
            if state["submitted"]:
                is_right = selected_opt == correct_opt
                feedback_box = ft.Container(
                    visible=True,
                    padding=12,
                    border_radius=8,
                    bgcolor=ft.Colors.GREEN_950 if is_right else ft.Colors.ERROR_CONTAINER,
                    content=ft.Column(
                        spacing=4,
                        controls=[
                            ft.Text(
                                "Correct!" if is_right else f"Incorrect — Correct Answer: {correct_opt}",
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.GREEN_200 if is_right else ft.Colors.ON_ERROR_CONTAINER,
                            ),
                            ft.Text(
                                f"Explanation: {q['explanation']}",
                                size=13,
                                color=ft.Colors.GREEN_100 if is_right else ft.Colors.ON_ERROR_CONTAINER,
                            ),
                        ],
                    ),
                )

            card_border = ft.Colors.OUTLINE_VARIANT
            if state["submitted"]:
                card_border = (
                    ft.Colors.GREEN_400
                    if selected_opt == correct_opt
                    else ft.Colors.ERROR
                )

            quiz_container.controls.append(
                ft.Container(
                    padding=18,
                    border_radius=12,
                    bgcolor=ft.Colors.SURFACE_CONTAINER,
                    border=ft.Border.all(1, card_border),
                    content=ft.Column(
                        spacing=10,
                        controls=[
                            ft.Text(
                                f"Q{idx + 1}. {q['question']}",
                                size=16,
                                weight=ft.FontWeight.W_600,
                            ),
                            ft.RadioGroup(
                                value=selected_opt,
                                on_change=make_on_change(idx),
                                content=ft.Column(spacing=4, controls=radio_options),
                            ),
                            feedback_box,
                        ],
                    ),
                )
            )

        if state["questions"] and not state["submitted"]:
            quiz_container.controls.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.END,
                    controls=[
                        ft.FilledButton(
                            "Submit & Grade Quiz",
                            icon=ft.Icons.CHECK_CIRCLE_OUTLINE,
                            on_click=submit_quiz,
                        )
                    ],
                )
            )

        page.update()

    def submit_quiz(_):
        total = len(state["questions"])
        if len(state["user_answers"]) < total:
            status_text.value = f"Please answer all {total} questions before submitting."
            page.update()
            return

        score = sum(
            1
            for idx, q in enumerate(state["questions"])
            if state["user_answers"].get(idx) == q["correct"]
        )
        percentage = round((score / total) * 100, 1) if total > 0 else 0.0
        state["submitted"] = True

        passed = percentage >= 60.0
        score_banner.visible = True
        score_banner.padding = 16
        score_banner.border_radius = 12
        score_banner.bgcolor = ft.Colors.GREEN_950 if passed else ft.Colors.ERROR_CONTAINER
        score_banner.content = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Column(
                    spacing=2,
                    controls=[
                        ft.Text(
                            f"Quiz Result: {score}/{total} ({percentage}%)",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.GREEN_200 if passed else ft.Colors.ON_ERROR_CONTAINER,
                        ),
                        ft.Text(
                            "Great job! Score logged to mock history."
                            if passed
                            else "Score below 60% — flagged for Teacher Mode revision.",
                            size=13,
                            color=ft.Colors.GREEN_100 if passed else ft.Colors.ON_ERROR_CONTAINER,
                        ),
                    ],
                ),
                ft.OutlinedButton(
                    "Retake Quiz",
                    icon=ft.Icons.REFRESH,
                    on_click=retake_quiz,
                ),
            ],
        )

        status_text.value = f"Graded '{topic_input.value.strip()}' • {score}/{total} ({percentage}%)"
        render_questions()

    def retake_quiz(_):
        state["user_answers"] = {}
        state["submitted"] = False
        score_banner.visible = False
        status_text.value = "Quiz reset — select your answers and submit again."
        render_questions()

    def generate_worker(topic: str, num_q: int):
        try:
            # Simulates non-streaming generate_quiz(topic, num_questions)
            time.sleep(1.2)
            # Repeat mock questions if user picked more than len(MOCK_QUIZ)
            generated = [MOCK_QUIZ[i % len(MOCK_QUIZ)] for i in range(num_q)]

            state["questions"] = generated
            state["user_answers"] = {}
            state["submitted"] = False
            score_banner.visible = False
            status_text.value = f"Generated {num_q} MCQs on '{topic}'. Select your answers below."
            render_questions()
        except Exception as ex:
            status_text.value = f"Error generating quiz: {ex}"
            page.update()
        finally:
            state["is_generating"] = False
            generate_btn.disabled = False
            topic_input.disabled = False
            count_dropdown.disabled = False
            status_ring.visible = False
            page.update()

    def start_quiz_generation(_):
        topic = topic_input.value.strip()
        if not topic:
            status_text.value = "Please enter a topic to generate a quiz."
            page.update()
            return

        if state["is_generating"]:
            return

        num_q = int(count_dropdown.value or "3")
        state["is_generating"] = True
        generate_btn.disabled = True
        topic_input.disabled = True
        count_dropdown.disabled = True
        status_ring.visible = True
        score_banner.visible = False
        status_text.value = f"Generating {num_q} validated MCQs on '{topic}' (waiting for full JSON)..."
        quiz_container.controls.clear()
        page.update()

        threading.Thread(
            target=generate_worker, args=(topic, num_q), daemon=True
        ).start()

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
                        "Generate deterministic MCQs, submit your answers, and review instant explanations.",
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
            score_banner,
            # Scrollable Quiz Area
            quiz_container,
        ],
    )