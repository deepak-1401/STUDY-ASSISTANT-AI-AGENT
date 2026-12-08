import threading
import flet as ft
from UI.mock_data import MOCK_EXPLANATION, mock_stream_text


def build_teacher_view(page: ft.Page, app_state: dict) -> ft.Control:
    """
    Builds the Teacher Mode screen with concept input, level selector,
    live Markdown streaming, and a working Stop Generation button.
    """
    stop_event = threading.Event()
    is_generating = {"active": False}

    concept_input = ft.TextField(
        label="Enter a specific concept to understand",
        hint_text="e.g., Vector Databases, RAG, Java Interfaces, Backpropagation",
        expand=True,
        on_submit=lambda _: start_explanation(None),
    )

    level_dropdown = ft.Dropdown(
        label="Depth",
        value="Beginner",
        width=165,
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
        value="*Enter a specific concept above and click **Explain Concept** to preview Teacher Mode.*",
        selectable=True,
        extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
    )

    save_btn = ft.OutlinedButton(
        "Save Notes (Mock)",
        icon=ft.Icons.NOTE_ADD_OUTLINED,
        disabled=True,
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
            header = f"*Explanation Depth: **{level}***\n\n"
            collected.append(header)
            output_markdown.value = header
            page.update()

            # Simulates streaming chunks from stream_concept(concept, level)
            for chunk in mock_stream_text(MOCK_EXPLANATION):
                if stop_event.is_set():
                    collected.append("\n\n> *[Explanation stopped by user]*")
                    output_markdown.value = "".join(collected)
                    status_text.value = "Stopped"
                    break

                collected.append(chunk)
                output_markdown.value = "".join(collected)
                page.update()
            else:
                status_text.value = f"Completed explanation for '{concept}' ({level})"
                save_btn.disabled = False
        except Exception as ex:
            status_text.value = f"Error: {ex}"
        finally:
            set_generating_state(False)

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
        save_btn.disabled = True
        output_markdown.value = ""
        status_text.value = f"Explaining '{concept}' ({level})..."
        set_generating_state(True)

        threading.Thread(
            target=stream_worker, args=(concept, level), daemon=True
        ).start()

    def stop_explanation(_):
        stop_event.set()
        status_text.value = "Stopping..."
        page.update()

    def on_mock_save(_):
        status_text.value = f"Saved '{concept_input.value.strip()}' notes to mock history!"
        save_btn.disabled = True
        page.update()

    save_btn.on_click = on_mock_save

    explain_btn = ft.FilledButton(
        "Explain Concept",
        icon=ft.Icons.SCHOOL,
        on_click=start_explanation,
    )

    stop_btn = ft.FilledTonalButton(
        "Stop Generation",
        icon=ft.Icons.STOP_CIRCLE_OUTLINED,
        visible=False,
        on_click=stop_explanation,
        style=ft.ButtonStyle(color=ft.Colors.ERROR),
    )

    return ft.Column(
        expand=True,
        spacing=16,
        controls=[
            # Header
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=2,
                        controls=[
                            ft.Text("Teacher Mode", size=26, weight=ft.FontWeight.BOLD),
                            ft.Text(
                                "First-principles breakdown: What, Why, How, Analogy & Practical Example.",
                                size=13,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                    ),
                    save_btn,
                ],
            ),
            # Input Bar + Depth Selector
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