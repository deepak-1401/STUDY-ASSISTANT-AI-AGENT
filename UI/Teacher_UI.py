import time
import threading
import flet as ft
from services.llm_service import stream_teacher_mode
from services.history_service import log_teacher_session
from services.profile_service import get_student_profile


def build_teacher_view(page: ft.Page, app_state: dict) -> ft.Control:
    """
    Builds the Teacher Mode screen with depth-level selection,
    event-loop-safe streaming, Stop Generation, and SQLite persistence.
    """
    try:
        default_level = get_student_profile().get("learning_level") or "Beginner"
    except Exception:
        default_level = "Beginner"
    if default_level not in {"Beginner", "Intermediate", "Exam Prep"}:
        default_level = "Beginner"

    stop_event = threading.Event()
    is_generating = {"active": False}

    concept_input = ft.TextField(
        label="Enter a specific concept to understand",
        expand=True,
        on_submit=lambda e: start_explanation(e),
    )

    level_dropdown = ft.Dropdown(
        label="Depth Level",
        width=180,
        value=default_level,
        options=[
            ft.dropdown.Option("Beginner"),
            ft.dropdown.Option("Intermediate"),
            ft.dropdown.Option("Exam Prep"),
        ],
    )

    output_markdown = ft.Markdown(
        value="*Enter a concept above, pick a depth level, and click **Explain Concept**.*",
        selectable=True,
        extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
    )

    status_ring = ft.ProgressRing(width=16, height=16, stroke_width=2, visible=False)
    status_text = ft.Text(
        f"Ready • Model: {app_state['model_name']}",
        size=12,
        color=ft.Colors.ON_SURFACE_VARIANT,
    )

    explain_btn = ft.FilledButton(
        "Explain Concept",
        icon=ft.Icons.SCHOOL,
        on_click=lambda e: start_explanation(e),
    )

    stop_btn = ft.OutlinedButton(
        "Stop Generation",
        icon=ft.Icons.STOP_CIRCLE_OUTLINED,
        visible=False,
        on_click=lambda e: stop_explanation(e),
    )

    async def push_ui_update(
        md_text: str | None = None,
        status: str | None = None,
        generating: bool | None = None,
    ):
        if md_text is not None:
            output_markdown.value = md_text
        if status is not None:
            status_text.value = status
        if generating is not None:
            is_generating["active"] = generating
            explain_btn.disabled = generating
            concept_input.disabled = generating
            level_dropdown.disabled = generating
            stop_btn.visible = generating
            status_ring.visible = generating
        page.update()

    def stream_worker(concept: str, level: str):
        collected = []
        last_ui_push = 0.0
        try:
            for chunk in stream_teacher_mode(concept, level=level, app_state=app_state):
                if stop_event.is_set():
                    collected.append("\n\n> *[Explanation stopped by user]*")
                    page.run_task(push_ui_update, "".join(collected), "Stopped", False)
                    return

                collected.append(chunk)
                now = time.monotonic()
                if now - last_ui_push >= 0.15:
                    page.run_task(push_ui_update, "".join(collected), None, None)
                    last_ui_push = now

            final_text = "".join(collected).strip()
            if final_text:
                log_teacher_session(concept, final_text)
            page.run_task(
                push_ui_update,
                final_text,
                f"Completed & saved '{concept}' ({level}) notes to SQLite!",
                False,
            )
        except Exception as ex:
            page.run_task(push_ui_update, None, f"Error: {ex}", False)

    def start_explanation(_):
        concept = concept_input.value.strip()
        if not concept:
            status_text.value = "Please enter a concept first."
            page.update()
            return

        if is_generating["active"]:
            return

        level = level_dropdown.value or "Beginner"
        stop_event.clear()
        output_markdown.value = ""
        status_text.value = f"Explaining '{concept}' ({level} level)..."
        is_generating["active"] = True
        explain_btn.disabled = True
        concept_input.disabled = True
        level_dropdown.disabled = True
        stop_btn.visible = True
        status_ring.visible = True
        page.update()

        threading.Thread(target=stream_worker, args=(concept, level), daemon=True).start()

    def stop_explanation(_):
        stop_event.set()
        status_text.value = "Stopping explanation..."
        page.update()

    return ft.Column(
        expand=True,
        spacing=16,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Column(
                spacing=2,
                controls=[
                    ft.Text("Teacher Mode", size=26, weight=ft.FontWeight.BOLD),
                    ft.Text(
                        "First-principles explanations tailored to your selected learning level.",
                        size=13,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
            ),
            ft.Row(spacing=12, controls=[concept_input, level_dropdown, explain_btn, stop_btn]),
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
                    controls=[output_markdown],
                ),
            ),
        ],
    )