import flet as ft
from services.history_service import (
    fetch_history_index,
    fetch_topic_content,
    fetch_session_content,
)


def build_history_view(page: ft.Page) -> ft.Control:
    """
    Builds the Study History screen backed by live SQLite records
    (saved roadmaps, concept notes, and quiz scores).
    """
    state = {"category": "topics", "data": {"topics": [], "sessions": [], "quizzes": []}}

    # STRETCH makes every record card fill the full width of the left sidebar column
    records_list = ft.Column(
        spacing=8,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
    preview_title = ft.Text(
        "Select a saved item on the left to read",
        size=18,
        weight=ft.FontWeight.BOLD,
    )
    preview_meta = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT)
    preview_markdown = ft.Markdown(
        value="*Your saved roadmaps, concept notes, and quiz attempts from SQLite appear here.*",
        selectable=True,
        extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
    )

    def load_from_db():
        try:
            state["data"] = fetch_history_index()
        except Exception as ex:
            preview_title.value = "Database Load Error"
            preview_markdown.value = f"Could not fetch history from SQLite:\n\n`{ex}`"

    def reset_preview(cat: str):
        labels = {
            "topics": ("Select a saved roadmap on the left", "Saved learning roadmaps appear here."),
            "sessions": ("Select a concept note on the left", "Saved Teacher Mode notes appear here."),
            "quizzes": ("Select a quiz attempt on the left", "Saved quiz scores and summaries appear here."),
        }
        title, hint = labels.get(cat, ("Select a saved item on the left to read", ""))
        preview_title.value = title
        preview_meta.value = ""
        preview_markdown.value = f"*{hint}*"

    def show_preview(title: str, meta: str, body: str):
        preview_title.value = title
        preview_meta.value = meta
        preview_markdown.value = body
        page.update()

    def open_lazy_record(item: dict, kind: str, title: str, meta: str):
        body = item.get("content")
        if body is None:
            try:
                body = (
                    fetch_topic_content(item["id"])
                    if kind == "topic"
                    else fetch_session_content(item["id"])
                )
                item["content"] = body
            except Exception as ex:
                body = f"Could not load content from SQLite:\n\n`{ex}`"
        show_preview(title, meta, body)

    def render_records():
        records_list.controls.clear()
        cat = state["category"]
        items = state["data"].get(cat, [])

        if not items:
            records_list.controls.append(
                ft.Text(
                    "No saved records in this category yet.",
                    italic=True,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                )
            )
            return

        if cat == "topics":
            for item in items:
                records_list.controls.append(
                    ft.Container(
                        padding=12,
                        border_radius=10,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                        ink=True,
                        on_click=lambda _, it=item: open_lazy_record(
                            it,
                            "topic",
                            it["topic"],
                            f"Saved Roadmap • {it['created_at']}",
                        ),
                        content=ft.Column(
                            spacing=2,
                            controls=[
                                ft.Text(
                                    item["topic"],
                                    weight=ft.FontWeight.W_600,
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.Text(
                                    str(item["created_at"]),
                                    size=11,
                                    color=ft.Colors.ON_SURFACE_VARIANT,
                                ),
                            ],
                        ),
                    )
                )

        elif cat == "sessions":
            for item in items:
                records_list.controls.append(
                    ft.Container(
                        padding=12,
                        border_radius=10,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                        ink=True,
                        on_click=lambda _, it=item: open_lazy_record(
                            it,
                            "session",
                            it["concept"],
                            f"Concept Notes • {it['created_at']}",
                        ),
                        content=ft.Column(
                            spacing=2,
                            controls=[
                                ft.Text(
                                    item["concept"],
                                    weight=ft.FontWeight.W_600,
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.Text(
                                    str(item["created_at"]),
                                    size=11,
                                    color=ft.Colors.ON_SURFACE_VARIANT,
                                ),
                            ],
                        ),
                    )
                )

        elif cat == "quizzes":
            for item in items:
                pct = item["percentage"]
                badge_color = ft.Colors.GREEN_300 if pct >= 60 else ft.Colors.RED_300
                summary_md = (
                    f"## Quiz Result: {item['topic']}\n\n"
                    f"- **Score:** {item['score']} / {item['total']}\n"
                    f"- **Percentage:** {pct}%\n"
                    f"- **Date:** {item['created_at']}\n\n"
                    f"> *Tip: Scores below 60% are automatically flagged on your Dashboard for revision.*"
                )
                records_list.controls.append(
                    ft.Container(
                        padding=12,
                        border_radius=10,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                        ink=True,
                        on_click=lambda _, it=item, md=summary_md: show_preview(
                            f"Quiz: {it['topic']}",
                            f"Attempted on {it['created_at']}",
                            md,
                        ),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Column(
                                    spacing=2,
                                    expand=True,
                                    controls=[
                                        ft.Text(
                                            item["topic"],
                                            weight=ft.FontWeight.W_600,
                                            max_lines=1,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                        ),
                                        ft.Text(
                                            str(item["created_at"]),
                                            size=11,
                                            color=ft.Colors.ON_SURFACE_VARIANT,
                                        ),
                                    ],
                                ),
                                ft.Text(f"{pct:.0f}%", weight=ft.FontWeight.BOLD, color=badge_color),
                            ],
                        ),
                    )
                )

    def switch_category(cat: str):
        state["category"] = cat
        render_records()
        reset_preview(cat)  # <-- Clears previous tab's content from the right reader pane
        page.update()

    def refresh_all(_):
        load_from_db()
        render_records()
        reset_preview(state["category"])
        page.update()

    load_from_db()
    render_records()

    category_tabs = ft.SegmentedButton(
        selected=["topics"],
        on_change=lambda e: switch_category(e.control.selected[0]),
        segments=[
            ft.Segment(value="topics", label=ft.Text("Roadmaps"), icon=ft.Icon(ft.Icons.MAP_OUTLINED)),
            ft.Segment(value="sessions", label=ft.Text("Notes"), icon=ft.Icon(ft.Icons.SCHOOL_OUTLINED)),
            ft.Segment(value="quizzes", label=ft.Text("Quizzes"), icon=ft.Icon(ft.Icons.QUIZ_OUTLINED)),
        ],
    )

    return ft.Column(
        expand=True,
        spacing=16,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            # Header
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=2,
                        controls=[
                            ft.Text("Study History", size=26, weight=ft.FontWeight.BOLD),
                            ft.Text(
                                "Browse saved roadmaps, concept notes, and quiz scores from SQLite.",
                                size=13,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                    ),
                    ft.OutlinedButton(
                        "Refresh",
                        icon=ft.Icons.REFRESH,
                        on_click=refresh_all,
                    ),
                ],
            ),
            category_tabs,
            # Split Pane Browser
            ft.Row(
                expand=True,
                spacing=16,
                controls=[
                    ft.Container(
                        width=320,
                        padding=14,
                        border_radius=12,
                        bgcolor=ft.Colors.SURFACE_CONTAINER,
                        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                        content=records_list,
                    ),
                    ft.Container(
                        expand=True,
                        padding=20,
                        border_radius=12,
                        bgcolor=ft.Colors.SURFACE_CONTAINER,
                        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                        content=ft.Column(
                            expand=True,
                            spacing=8,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            controls=[
                                preview_title,
                                preview_meta,
                                ft.Divider(height=1),
                                ft.Column(
                                    expand=True,
                                    scroll=ft.ScrollMode.AUTO,
                                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                                    controls=[preview_markdown],
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        ],
    )