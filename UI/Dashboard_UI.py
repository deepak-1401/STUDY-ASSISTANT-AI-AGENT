import flet as ft
from UI.mock_data import MOCK_HISTORY


def build_dashboard_view(app_state: dict, on_navigate) -> ft.Control:
    """
    Builds the Dashboard screen using mock data.
    on_navigate(index) switches the NavigationRail view:
      1 = Learn, 2 = Teacher, 3 = Test, 4 = History, 5 = Settings
    """
    topics = MOCK_HISTORY["topics"]
    sessions = MOCK_HISTORY["sessions"]
    quizzes = MOCK_HISTORY["quizzes"]

    avg_score = (
        round(sum(q["percentage"] for q in quizzes) / len(quizzes), 1)
        if quizzes
        else 0.0
    )
    weak_topics = [q for q in quizzes if q["percentage"] < 60.0]

    def stat_card(title: str, value: str, subtitle: str, icon, accent_color):
        return ft.Container(
            expand=True,
            padding=18,
            border_radius=12,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(title, size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.Icon(icon, color=accent_color, size=20),
                        ],
                    ),
                    ft.Text(value, size=28, weight=ft.FontWeight.BOLD),
                    ft.Text(subtitle, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
            ),
        )

    def quick_action_card(title: str, desc: str, icon, color, target_index: int):
        return ft.Container(
            expand=True,
            padding=16,
            border_radius=12,
            bgcolor=ft.Colors.SURFACE_CONTAINER,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            ink=True,
            on_click=lambda _: on_navigate(target_index),
            content=ft.Row(
                spacing=14,
                controls=[
                    ft.Container(
                        padding=10,
                        border_radius=10,
                        bgcolor=color,
                        content=ft.Icon(icon, color=ft.Colors.WHITE, size=22),
                    ),
                    ft.Column(
                        expand=True,
                        spacing=2,
                        controls=[
                            ft.Text(title, size=15, weight=ft.FontWeight.W_600),
                            ft.Text(desc, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                        ],
                    ),
                    ft.Icon(ft.Icons.ARROW_FORWARD_IOS, size=14, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
            ),
        )

    # Weak topic revision banner (adaptive agent preview)
    weak_banner = ft.Container(visible=False)
    if weak_topics:
        top_weak = weak_topics[0]
        weak_banner = ft.Container(
            padding=16,
            border_radius=12,
            bgcolor=ft.Colors.ERROR_CONTAINER,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(
                        spacing=12,
                        controls=[
                            ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=ft.Colors.ON_ERROR_CONTAINER),
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Text(
                                        f"Revision Recommended: {top_weak['topic']}",
                                        weight=ft.FontWeight.BOLD,
                                        color=ft.Colors.ON_ERROR_CONTAINER,
                                    ),
                                    ft.Text(
                                        f"Recent quiz score: {top_weak['percentage']}% (Below 60% threshold)",
                                        size=12,
                                        color=ft.Colors.ON_ERROR_CONTAINER,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.FilledButton(
                        "Revise in Teacher Mode",
                        icon=ft.Icons.SCHOOL,
                        on_click=lambda _: on_navigate(2),
                    ),
                ],
            ),
        )

    # Recent activity rows
    recent_items = []
    for t in topics[:2]:
        recent_items.append(
            ft.ListTile(
                leading=ft.Icon(ft.Icons.MAP, color=ft.Colors.BLUE_400),
                title=ft.Text(f"Roadmap: {t['topic']}"),
                subtitle=ft.Text(t["created_at"]),
                trailing=ft.TextButton("View", on_click=lambda _: on_navigate(4)),
            )
        )
    for s in sessions[:2]:
        recent_items.append(
            ft.ListTile(
                leading=ft.Icon(ft.Icons.SCHOOL, color=ft.Colors.GREEN_400),
                title=ft.Text(f"Concept Note: {s['concept']}"),
                subtitle=ft.Text(s["created_at"]),
                trailing=ft.TextButton("View", on_click=lambda _: on_navigate(4)),
            )
        )
    for q in quizzes[:2]:
        recent_items.append(
            ft.ListTile(
                leading=ft.Icon(ft.Icons.QUIZ, color=ft.Colors.PURPLE_400),
                title=ft.Text(f"Quiz: {q['topic']} — {q['score']}/{q['total']} ({q['percentage']}%)"),
                subtitle=ft.Text(q["created_at"]),
                trailing=ft.TextButton("Scores", on_click=lambda _: on_navigate(4)),
            )
        )

    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=20,
        controls=[
            # Top Header
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=2,
                        controls=[
                            ft.Text("Dashboard", size=26, weight=ft.FontWeight.BOLD),
                            ft.Text(
                                f"Active Model: {app_state['model_name']} • Context: {app_state['num_ctx']} tokens",
                                size=13,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                    ),
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                        border_radius=12,
                        bgcolor=ft.Colors.AMBER_900,
                        content=ft.Text("UI Mock Mode", size=12, color=ft.Colors.AMBER_200),
                    ),
                ],
            ),
            # Summary Stats Row
            ft.Row(
                spacing=16,
                controls=[
                    stat_card("Saved Roadmaps", str(len(topics)), "Learn Mode plans", ft.Icons.MAP, ft.Colors.BLUE_400),
                    stat_card("Concept Notes", str(len(sessions)), "Teacher Mode sessions", ft.Icons.SCHOOL, ft.Colors.GREEN_400),
                    stat_card("Quizzes Taken", str(len(quizzes)), "Completed assessments", ft.Icons.QUIZ, ft.Colors.PURPLE_400),
                    stat_card("Average Score", f"{avg_score}%", "Across all topics", ft.Icons.INSIGHTS, ft.Colors.ORANGE_400),
                ],
            ),
            weak_banner,
            # Quick Launch Study Modes
            ft.Text("Start Studying", size=18, weight=ft.FontWeight.W_600),
            ft.Row(
                spacing=16,
                controls=[
                    quick_action_card(
                        "Learn Mode",
                        "Generate a step-by-step roadmap & timeline",
                        ft.Icons.MAP,
                        ft.Colors.BLUE_700,
                        1,
                    ),
                    quick_action_card(
                        "Teacher Mode",
                        "Deep dive into any concept from first principles",
                        ft.Icons.SCHOOL,
                        ft.Colors.GREEN_700,
                        2,
                    ),
                    quick_action_card(
                        "Test Mode",
                        "Take an auto-graded MCQ quiz",
                        ft.Icons.QUIZ,
                        ft.Colors.PURPLE_700,
                        3,
                    ),
                ],
            ),
            # Recent Study Activity
            ft.Text("Recent Study Activity", size=18, weight=ft.FontWeight.W_600),
            ft.Container(
                padding=8,
                border_radius=12,
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(spacing=0, controls=recent_items),
            ),
        ],
    )