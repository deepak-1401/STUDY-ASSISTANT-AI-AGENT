import flet as ft
from UI.mock_data import MOCK_HISTORY


def build_history_view(page: ft.Page) -> ft.Control:
    """
    Builds the Study History screen with category tabs (Roadmaps, Notes, Quiz Scores)
    and a live Markdown reader panel on the right.
    """
    selected_tab = {"value": "topics"}

    preview_title = ft.Text("Select an item to preview", size=18, weight=ft.FontWeight.BOLD)
    preview_meta = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT)
    preview_markdown = ft.Markdown(
        value="*Click any saved roadmap, concept note, or quiz attempt on the left to inspect it.*",
        selectable=True,
        extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
    )

    items_list = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=8)

    def show_preview(title: str, meta: str, md_content: str):
        preview_title.value = title
        preview_meta.value = meta
        preview_markdown.value = md_content
        page.update()

    def render_list():
        items_list.controls.clear()
        tab = selected_tab["value"]

        if tab == "topics":
            for item in MOCK_HISTORY["topics"]:
                items_list.controls.append(
                    ft.Container(
                        padding=14,
                        border_radius=10,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                        ink=True,
                        on_click=lambda _, i=item: show_preview(
                            f"Roadmap: {i['topic']}",
                            f"Saved on {i['created_at']}",
                            i["content"],
                        ),
                        content=ft.Row(
                            spacing=12,
                            controls=[
                                ft.Icon(ft.Icons.MAP, color=ft.Colors.BLUE_400),
                                ft.Column(
                                    expand=True,
                                    spacing=2,
                                    controls=[
                                        ft.Text(item["topic"], weight=ft.FontWeight.W_600),
                                        ft.Text(item["created_at"], size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                    ],
                                ),
                            ],
                        ),
                    )
                )

        elif tab == "sessions":
            for item in MOCK_HISTORY["sessions"]:
                items_list.controls.append(
                    ft.Container(
                        padding=14,
                        border_radius=10,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                        ink=True,
                        on_click=lambda _, i=item: show_preview(
                            f"Concept Note: {i['concept']}",
                            f"Saved on {i['created_at']}",
                            i["content"],
                        ),
                        content=ft.Row(
                            spacing=12,
                            controls=[
                                ft.Icon(ft.Icons.SCHOOL, color=ft.Colors.GREEN_400),
                                ft.Column(
                                    expand=True,
                                    spacing=2,
                                    controls=[
                                        ft.Text(item["concept"], weight=ft.FontWeight.W_600),
                                        ft.Text(item["created_at"], size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                    ],
                                ),
                            ],
                        ),
                    )
                )

        elif tab == "quizzes":
            for item in MOCK_HISTORY["quizzes"]:
                passed = item["percentage"] >= 60.0
                badge_color = ft.Colors.GREEN_400 if passed else ft.Colors.ERROR
                summary_md = (
                    f"## Quiz Attempt Summary\n"
                    f"- **Topic:** {item['topic']}\n"
                    f"- **Score:** {item['score']} / {item['total']} (**{item['percentage']}%**)\n"
                    f"- **Date:** {item['created_at']}\n"
                    f"- **Status:** {'Mastery Threshold Met' if passed else 'Recommended for Teacher Mode Revision'}"
                )
                items_list.controls.append(
                    ft.Container(
                        padding=14,
                        border_radius=10,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                        ink=True,
                        on_click=lambda _, i=item, md=summary_md: show_preview(
                            f"Quiz: {i['topic']}",
                            f"Attempted on {i['created_at']}",
                            md,
                        ),
                        content=ft.Row(
                            spacing=12,
                            controls=[
                                ft.Icon(ft.Icons.QUIZ, color=badge_color),
                                ft.Column(
                                    expand=True,
                                    spacing=2,
                                    controls=[
                                        ft.Text(item["topic"], weight=ft.FontWeight.W_600),
                                        ft.Text(
                                            f"{item['score']}/{item['total']} ({item['percentage']}%) • {item['created_at']}",
                                            size=12,
                                            color=badge_color,
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    )
                )

        page.update()

    def switch_category(tab_key: str):
        selected_tab["value"] = tab_key
        btn_roadmaps.style = ft.ButtonStyle(
            bgcolor=ft.Colors.PRIMARY_CONTAINER if tab_key == "topics" else None
        )
        btn_notes.style = ft.ButtonStyle(
            bgcolor=ft.Colors.PRIMARY_CONTAINER if tab_key == "sessions" else None
        )
        btn_quizzes.style = ft.ButtonStyle(
            bgcolor=ft.Colors.PRIMARY_CONTAINER if tab_key == "quizzes" else None
        )
        render_list()

    btn_roadmaps = ft.OutlinedButton(
        f"Roadmaps ({len(MOCK_HISTORY['topics'])})",
        icon=ft.Icons.MAP,
        on_click=lambda _: switch_category("topics"),
    )
    btn_notes = ft.OutlinedButton(
        f"Concept Notes ({len(MOCK_HISTORY['sessions'])})",
        icon=ft.Icons.SCHOOL,
        on_click=lambda _: switch_category("sessions"),
    )
    btn_quizzes = ft.OutlinedButton(
        f"Quiz Scores ({len(MOCK_HISTORY['quizzes'])})",
        icon=ft.Icons.QUIZ,
        on_click=lambda _: switch_category("quizzes"),
    )

    switch_category("topics")

    return ft.Column(
        expand=True,
        spacing=16,
        controls=[
            ft.Column(
                spacing=2,
                controls=[
                    ft.Text("Study History", size=26, weight=ft.FontWeight.BOLD),
                    ft.Text(
                        "Browse saved learning roadmaps, concept notes, and past quiz scores.",
                        size=13,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
            ),
            ft.Row(spacing=10, controls=[btn_roadmaps, btn_notes, btn_quizzes]),
            ft.Row(
                expand=True,
                spacing=16,
                controls=[
                    # Left List Pane
                    ft.Container(
                        width=340,
                        padding=12,
                        border_radius=12,
                        bgcolor=ft.Colors.SURFACE_CONTAINER,
                        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                        content=items_list,
                    ),
                    # Right Reader Pane
                    ft.Container(
                        expand=True,
                        padding=20,
                        border_radius=12,
                        bgcolor=ft.Colors.SURFACE_CONTAINER,
                        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                        content=ft.Column(
                            expand=True,
                            spacing=8,
                            controls=[
                                preview_title,
                                preview_meta,
                                ft.Divider(),
                                ft.Column(
                                    scroll=ft.ScrollMode.AUTO,
                                    expand=True,
                                    controls=[preview_markdown],
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        ],
    )