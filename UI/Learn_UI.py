import threading
import flet as ft
from services.llm_service import stream_learn_mode
from services.history_service import log_learning_roadmap


def build_learn_view(page: ft.Page, app_state: dict) -> ft.Control:
    """
    Builds the Learn Mode screen with live Ollama streaming,
    loading indicator, automatic MySQL persistence, and a Stop Generation button.
    """
    stop_event = threading.Event()
    is_generating = {"active": False}

    topic_input = ft.TextField(
        label="Enter a broad topic to learn",
        hint_text="e.g., Artificial Intelligence, Java Programming, System Design",
        expand=True,
        on_submit=lambda _: start_generation(None),
    )

    status_ring = ft.ProgressRing(width=18, height=18, stroke_width=2, visible=False)
    status_text = ft.Text(
        f"Ready • Model: {app_state['model_name']}",
        size=13,
        color=ft.Colors.ON_SURFACE_VARIANT,
    )

    output_markdown = ft.Markdown(
        value="*Enter a topic above and click **Generate Roadmap** to start Learn Mode.*",
        selectable=True,
        extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
    )

    def set_generating_state(active: bool):
        is_generating["active"] = active
        generate_btn.disabled = active
        topic_input.disabled = active
        stop_btn.visible = active
        status_ring.visible = active
        page.update()

    def stream_worker(topic: str):
        collected = []
        try:
            for chunk in stream_learn_mode(topic, duration="4 weeks", app_state=app_state):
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
                    log_learning_roadmap(topic, final_text)
                status_text.value = f"Completed & saved roadmap for '{topic}' to MySQL!"
        except Exception as ex:
            status_text.value = f"Error: {ex}"
        finally:
            set_generating_state(False)

    def start_generation(_):
        topic = topic_input.value.strip()
        if not topic:
            status_text.value = "Please enter a topic first."
            page.update()
            return

        if is_generating["active"]:
            return

        stop_event.clear()
        output_markdown.value = ""
        status_text.value = f"Generating roadmap for '{topic}'..."
        set_generating_state(True)

        # Run in background thread so Stop button remains responsive
        threading.Thread(target=stream_worker, args=(topic,), daemon=True).start()

    def stop_generation(_):
        stop_event.set()
        status_text.value = "Stopping..."
        page.update()

    generate_btn = ft.FilledButton(
        "Generate Roadmap",
        icon=ft.Icons.AUTO_AWESOME,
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
                    ft.Text("Learn Mode", size=26, weight=ft.FontWeight.BOLD),
                    ft.Text(
                        "Generate a structured overview, multi-stage roadmap, and weekly timeline.",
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
                    generate_btn,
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