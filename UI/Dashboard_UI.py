import flet as ft
from services.progress_service import get_dashboard_summary
from services.history_service import fetch_history_index


def build_dashboard_view(app_state: dict, switch_view) -> ft.Control:
    """
    Builds the live Dashboard screen pulling real metrics from SQLite
    and live health status for Ollama and SQLite.
    """
    try:
        summary = get_dashboard_summary()
        history = fetch_history_index(limit=2)
    except Exception:
        summary = {
            "roadmaps_count": 0,
            "notes_count": 0,
            "quizzes_taken": 0,
            "avg_quiz_score": 0.0,
            "weak_topics": [],
        }
        history = {"topics": [], "sessions": [], "quizzes": []}

    def stat_card(title: str, value: str, icon, accent_color) -> ft.Control:
        return ft.Container(
            expand=True,
            padding=18,
            border_radius=12,
            bgcolor=ft.Colors.SURFACE_CONTAINER,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=4,
                        controls=[
                            ft.Text(title, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.Text(value, size=24, weight=ft.FontWeight.BOLD),
                        ],
                    ),
                    ft.Icon(icon, size=28, color=accent_color),
                ],
            ),
        )

    def quick_mode_card(title: str, subtitle: str, icon, target_index: int) -> ft.Control:
        return ft.Container(
            expand=True,
            padding=18,
            border_radius=12,
            bgcolor=ft.Colors.SURFACE_CONTAINER,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            ink=True,
            on_click=lambda _: switch_view(target_index),
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Icon(icon, size=26, color=ft.Colors.PRIMARY),
                    ft.Text(title, size=16, weight=ft.FontWeight.BOLD),
                    ft.Text(subtitle, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
            ),
        )

    def status_pill(ok: bool, label: str) -> ft.Control:
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=5),
            border_radius=12,
            bgcolor=ft.Colors.GREEN_900 if ok else ft.Colors.RED_900,
            content=ft.Text(
                label,
                size=12,
                color=ft.Colors.GREEN_200 if ok else ft.Colors.RED_200,
            ),
        )

    # Weak-topic adaptive alert banner
    weak_topics = summary.get("weak_topics", [])
    if weak_topics:
        top_weak = weak_topics[0]
        weak_banner = ft.Container(
            padding=16,
            border_radius=12,
            bgcolor=ft.Colors.RED_900,
            border=ft.Border.all(1, ft.Colors.RED_400),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(
                        spacing=12,
                        controls=[
                            ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=ft.Colors.RED_300),
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Text(
                                        f"Revision Recommended: {top_weak['topic']} ({top_weak['avg_score']}% mastery)",
                                        weight=ft.FontWeight.BOLD,
                                        color=ft.Colors.RED_200,
                                    ),
                                    ft.Text(
                                        "Review this concept in Teacher Mode or retake a quiz to boost mastery.",
                                        size=12,
                                        color=ft.Colors.RED_300,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.FilledTonalButton(
                        "Revise in Teacher Mode",
                        icon=ft.Icons.SCHOOL,
                        on_click=lambda _: switch_view(2),
                    ),
                ],
            ),
        )
    else:
        weak_banner = ft.Container(
            padding=14,
            border_radius=12,
            bgcolor=ft.Colors.SURFACE_CONTAINER,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            content=ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, color=ft.Colors.GREEN_300),
                    ft.Text(
                        "All practiced topics are currently above 60% mastery. Keep it up!",
                        size=13,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
            ),
        )

    # Recent activity rows
    recent_rows: list[ft.Control] = []
    for t in history["topics"][:2]:
        recent_rows.append(
            ft.Text(f"• [Roadmap] {t['topic']} ({t['created_at']})", size=13)
        )
    for s in history["sessions"][:2]:
        recent_rows.append(
            ft.Text(f"• [Concept] {s['concept']} ({s['created_at']})", size=13)
        )
    for q in history["quizzes"][:2]:
        recent_rows.append(
            ft.Text(
                f"• [Quiz] {q['topic']} — {q['score']}/{q['total']} ({q['percentage']}%) [{q['created_at']}]",
                size=13,
            )
        )

    if not recent_rows:
        recent_rows.append(
            ft.Text(
                "No study sessions recorded yet. Launch Learn, Teacher, or Test Mode above!",
                italic=True,
                size=13,
                color=ft.Colors.ON_SURFACE_VARIANT,
            )
        )

    return ft.Column(
        expand=True,
        spacing=18,
        scroll=ft.ScrollMode.AUTO,
        controls=[
            # Header + Live Health Pills
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=2,
                        controls=[
                            ft.Text("Study Dashboard", size=26, weight=ft.FontWeight.BOLD),
                            ft.Text(
                                f"Offline AI Study Assistant • Active Model: {app_state['model_name']}",
                                size=13,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            status_pill(app_state.get("ollama_ok", False), app_state.get("ollama_status", "Ollama")),
                            status_pill(app_state.get("db_ok", False), app_state.get("db_status", "SQLite")),
                        ],
                    ),
                ],
            ),
            # 4 Stat Cards
            ft.Row(
                spacing=14,
                controls=[
                    stat_card("Roadmaps Created", str(summary["roadmaps_count"]), ft.Icons.MAP, ft.Colors.BLUE_300),
                    stat_card("Concepts Studied", str(summary["notes_count"]), ft.Icons.SCHOOL, ft.Colors.PURPLE_300),
                    stat_card("Quizzes Taken", str(summary["quizzes_taken"]), ft.Icons.QUIZ, ft.Colors.AMBER_300),
                    stat_card("Avg Quiz Score", f"{summary['avg_quiz_score']}%", ft.Icons.INSIGHTS, ft.Colors.GREEN_300),
                ],
            ),
            # Weak-Topic Adaptive Banner
            weak_banner,
            # Quick Launch Cards
            ft.Text("Quick Launch", size=16, weight=ft.FontWeight.BOLD),
            ft.Row(
                spacing=14,
                controls=[
                    quick_mode_card(
                        "Learn Mode",
                        "Generate a structured overview, roadmap & weekly timeline.",
                        ft.Icons.MAP_OUTLINED,
                        1,
                    ),
                    quick_mode_card(
                        "Teacher Mode",
                        "Get a Beginner, Intermediate, or Exam Prep concept breakdown.",
                        ft.Icons.SCHOOL_OUTLINED,
                        2,
                    ),
                    quick_mode_card(
                        "Test Mode",
                        "Take an AI-generated MCQ quiz and track topic mastery.",
                        ft.Icons.QUIZ_OUTLINED,
                        3,
                    ),
                ],
            ),
            # Recent Activity
            ft.Container(
                padding=16,
                border_radius=12,
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(
                    spacing=8,
                    controls=[
                        ft.Text("Recent Study Activity", size=15, weight=ft.FontWeight.BOLD),
                        *recent_rows,
                    ],
                ),
            ),
        ],
    )