import threading
import flet as ft
from services.llm_service import stream_teacher_mode
from services.history_service import log_teacher_session


def build_teacher_view(page: ft.Page, app_state: dict) -> ft.Control:
    """
    Builds the Teacher Mode screen with concept input, learning-level selector,
    live Ollama streaming, automatic MySQL persistence, and Stop Generation.
    """
    stop_event = threading.Event()
    is_generating = {"active": False}

    concept_input = ft.TextField(
        label="Enter a specific concept to understand",
        hint_text="e.g., Retrieval-Augmented Generation, Java Streams, Gradient Descent",
        expand=True,
        on_submit=lambda _: start_generation(None),
    )

    level_dropdown = ft.Dropdown(
        label="Depth Level",
        value="Beginner",
        width=180,
        options=[
            ft.dropdown.Option("Beginner"),
            ft.dropdown.Option("Intermediate"),
            ft.dropdown.Option("Exam Prep"),
        ],
    )

    status_ring = ft.ProgressRing(width=18, height=18, stroke_width=2, visible=False)
    status_text = ft.Text(
        f"Ready • Model: {app_state['model_name']}",
        size=13,
        color=ft.Colors.ON_SURFACE_VARIANT,
    )

    output_markdown = ft.Markdown(
        value="*Enter a concept above, pick a depth level, and click **Explain Concept**.*",
        selectable=True,
        extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
    )

    def set_generating_state(active: bool):
        is_generating["active"] = active
        explain_btn.disabled = active
        concept_input.disabled = active
        level_dropdown.disabled = active
        stop_btn.visible = active
        status_ring.visible = active
        page.update()

    def stream_worker(concept: str, level: str):
        collected = []
        try:
            for chunk in stream_teacher_mode(concept, level=level, app_state=app_state):
                if stop_event.is_set():
                    collected.append("\n\n> *[Generation stopped by user]*")
                    output_markdown.value = "".join(collected)
                    status_text.value = "Stopped"
                    break

                collected.append(chunk)
                output_markdown.value = "".join(collected)
                page.update()
            else:
                final_text = "".join(collected).strip()
                if final_text:
                    log_teacher_session(concept, final_text)
                status_text.value = f"Completed & saved '{concept}' ({level}) notes to MySQL!"
        except Exception as ex:
            status_text.value = f"Error: {ex}"
        finally:
            set_generating_state(False)

    def start_generation(_):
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
        set_generating_state(True)

        threading.Thread(
            target=stream_worker, args=(concept, level), daemon=True
        ).start()

    def stop_generation(_):
        stop_event.set()
        status_text.value = "Stopping..."
        page.update()

    explain_btn = ft.FilledButton(
        "Explain Concept",
        icon=ft.Icons.SCHOOL,
        on_click=start_generation,
    )

    stop_btn = ft.FilledTonalButton(
        "Stop Generation",
        icon=ft.Icons.STOP_CIRCLE_OUTLINED,
        visible=False,
        on_click=stop_generation,
        style=ft.ButtonStyle(color=ft.Colors.ERROR),
    )

    return ft.Column(
        expand=True,
        spacing=16,
        controls=[
            # Header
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
            # Input Bar
            ft.Row(
                spacing=12,
                controls=[
                    concept_input,
                    level_dropdown,
                    explain_btn,
                    stop_btn,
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
            # Scrollable Markdown Output Area
            ft.Container(
                expand=True,
                padding=20,
                border_radius=12,
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(
                    scroll=ft.ScrollMode.AUTO,
                    expand=True,
                    controls=[output_markdown],
                ),
            ),
        ],
    )