import time
import threading
import flet as ft
from services.llm_service import stream_learn_mode
from services.history_service import log_learning_roadmap


def build_learn_view(page: ft.Page, app_state: dict) -> ft.Control:
    """
    Builds the Learn Mode screen with live token streaming on Flet's event loop,
    Stop Generation support, and automatic SQLite persistence.
    """
    stop_event = threading.Event()
    is_generating = {"active": False}

    topic_input = ft.TextField(
        label="Enter a broad topic to learn (e.g., Operating Systems, RAG, Python)",
        expand=True,
        on_submit=lambda e: start_generation(e),
    )

    output_markdown = ft.Markdown(
        value="*Enter a topic above and click **Generate Roadmap** to start.*",
        selectable=True,
        extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
    )

    status_ring = ft.ProgressRing(width=16, height=16, stroke_width=2, visible=False)
    status_text = ft.Text(
        f"Ready • Model: {app_state['model_name']}",
        size=12,
        color=ft.Colors.ON_SURFACE_VARIANT,
    )

    generate_btn = ft.FilledButton(
        "Generate Roadmap",
        icon=ft.Icons.AUTO_AWESOME,
        on_click=lambda e: start_generation(e),
    )

    stop_btn = ft.OutlinedButton(
        "Stop Generation",
        icon=ft.Icons.STOP_CIRCLE_OUTLINED,
        visible=False,
        on_click=lambda e: stop_generation(e),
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
            generate_btn.disabled = generating
            topic_input.disabled = generating
            stop_btn.visible = generating
            status_ring.visible = generating
        page.update()

    def stream_worker(topic: str):
        collected = []
        last_ui_push = 0.0
        try:
            for chunk in stream_learn_mode(topic, duration="4 weeks", app_state=app_state):
                if stop_event.is_set():
                    collected.append("\n\n> *[Generation stopped by user]*")
                    page.run_task(push_ui_update, "".join(collected), "Stopped", False)
                    return

                collected.append(chunk)
                now = time.monotonic()
                if now - last_ui_push >= 0.15:
                    page.run_task(push_ui_update, "".join(collected), None, None)
                    last_ui_push = now

            final_text = "".join(collected).strip()
            if final_text:
                log_learning_roadmap(topic, final_text)
            page.run_task(
                push_ui_update,
                final_text,
                f"Completed & saved roadmap for '{topic}' to SQLite!",
                False,
            )
        except Exception as ex:
            page.run_task(push_ui_update, None, f"Error: {ex}", False)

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
        is_generating["active"] = True
        generate_btn.disabled = True
        topic_input.disabled = True
        stop_btn.visible = True
        status_ring.visible = True
        page.update()

        threading.Thread(target=stream_worker, args=(topic,), daemon=True).start()

    def stop_generation(_):
        stop_event.set()
        status_text.value = "Stopping generation..."
        page.update()

    return ft.Column(
        expand=True,
        spacing=16,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Column(
                spacing=2,
                controls=[
                    ft.Text("Learn Mode", size=26, weight=ft.FontWeight.BOLD),
                    ft.Text(
                        "Generate a structured topic overview, multi-stage roadmap, and weekly study plan.",
                        size=13,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
            ),
            ft.Row(spacing=12, controls=[topic_input, generate_btn, stop_btn]),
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