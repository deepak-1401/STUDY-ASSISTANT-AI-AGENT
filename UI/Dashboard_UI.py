import flet as ft
from services.progress_service import get_dashboard_summary
from services.history_service import fetch_history_index


def _status_badge(status: str) -> ft.Control:
    palette = {
        "Strong": (ft.Colors.GREEN_900, ft.Colors.GREEN_200),
        "Good": (ft.Colors.BLUE_900, ft.Colors.BLUE_200),
        "Improving": (ft.Colors.AMBER_900, ft.Colors.AMBER_200),
        "Weak": (ft.Colors.RED_900, ft.Colors.RED_200),
        "Unassessed": (ft.Colors.SURFACE_CONTAINER_HIGHEST, ft.Colors.ON_SURFACE_VARIANT),
    }
    bg, fg = palette.get(status, (ft.Colors.SURFACE_CONTAINER_HIGHEST, ft.Colors.ON_SURFACE_VARIANT))
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=9, vertical=3),
        border_radius=10,
        bgcolor=bg,
        content=ft.Text(status, size=11, weight=ft.FontWeight.W_600, color=fg),
    )


def _mastery_bar_color(score: float, assessed: bool = True) -> str:
    if not assessed:
        return ft.Colors.OUTLINE
    if score >= 85:
        return ft.Colors.GREEN_400
    if score >= 70:
        return ft.Colors.BLUE_400
    if score >= 50:
        return ft.Colors.AMBER_400
    return ft.Colors.RED_400


def _countdown_pill(days_left: int | None, text: str) -> ft.Control:
    if days_left is None:
        bg, fg = ft.Colors.SURFACE_CONTAINER_HIGHEST, ft.Colors.ON_SURFACE_VARIANT
    elif days_left <= 7:
        bg, fg = ft.Colors.RED_900, ft.Colors.RED_200
    elif days_left <= 21:
        bg, fg = ft.Colors.AMBER_900, ft.Colors.AMBER_200
    else:
        bg, fg = ft.Colors.BLUE_900, ft.Colors.BLUE_200
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=9, vertical=3),
        border_radius=10,
        bgcolor=bg,
        content=ft.Text(text, size=11, weight=ft.FontWeight.W_500, color=fg),
    )


def build_dashboard_view(app_state: dict, switch_view) -> ft.Control:
    """
    Builds the live Dashboard screen displaying Phase 6 student profile metrics,
    subject-wise mastery progress bars, upcoming exam countdowns, weak-topic alerts
    (< 50% mastery), mastery status badges, and recent study activity.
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
            "overall_mastery": 0.0,
            "mastery_breakdown": {"Weak": 0, "Improving": 0, "Good": 0, "Strong": 0},
            "weak_topics": [],
            "subjects": [],
            "topic_mastery": [],
            "profile": {
                "name": "Student",
                "learning_level": "Beginner",
                "daily_study_hours": 1.0,
                "preferred_difficulty": "Medium",
            },
        }
        history = {"topics": [], "sessions": [], "quizzes": []}

    profile = summary.get("profile") or {}
    student_name = profile.get("name") or "Student"
    learning_level = profile.get("learning_level") or "Beginner"
    daily_hours = float(profile.get("daily_study_hours") or 1.0)
    pref_diff = profile.get("preferred_difficulty") or "Medium"

    def stat_card(title: str, value: str, icon, accent_color) -> ft.Control:
        return ft.Container(
            expand=True,
            padding=16,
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
                            ft.Text(value, size=22, weight=ft.FontWeight.BOLD),
                        ],
                    ),
                    ft.Icon(icon, size=26, color=accent_color),
                ],
            ),
        )

    def quick_mode_card(title: str, subtitle: str, icon, target_index: int) -> ft.Control:
        return ft.Container(
            expand=True,
            padding=16,
            border_radius=12,
            bgcolor=ft.Colors.SURFACE_CONTAINER,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            ink=True,
            on_click=lambda _: switch_view(target_index),
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Icon(icon, size=24, color=ft.Colors.PRIMARY),
                    ft.Text(title, size=15, weight=ft.FontWeight.BOLD),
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

    # Weak-topic alert banner (< 50% mastery)
    weak_topics = summary.get("weak_topics", [])
    if weak_topics:
        top_weak = weak_topics[0]
        extra = f" (+{len(weak_topics) - 1} more)" if len(weak_topics) > 1 else ""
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
                        expand=True,
                        controls=[
                            ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=ft.Colors.RED_300),
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Row(
                                        spacing=8,
                                        controls=[
                                            ft.Text(
                                                f"Weak Topic Alert: {top_weak['topic']} ({top_weak['avg_score']}% mastery){extra}",
                                                weight=ft.FontWeight.BOLD,
                                                color=ft.Colors.RED_200,
                                            ),
                                            _status_badge("Weak"),
                                        ],
                                    ),
                                    ft.Text(
                                        "Topics below 50% mastery need revision. Review in Teacher Mode or retake a quiz.",
                                        size=12,
                                        color=ft.Colors.RED_300,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.FilledTonalButton(
                                "Revise",
                                icon=ft.Icons.SCHOOL,
                                on_click=lambda _: switch_view(2),
                            ),
                            ft.OutlinedButton(
                                "Retake Quiz",
                                icon=ft.Icons.QUIZ,
                                on_click=lambda _: switch_view(3),
                            ),
                        ],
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
                        "All practiced topics are at or above 50% mastery. Great consistency!",
                        size=13,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
            ),
        )

    # Subject-wise mastery progress bars & upcoming exam countdowns
    subjects = summary.get("subjects", [])
    subject_rows: list[ft.Control] = []
    for subj in subjects:
        assessed = subj["topics_count"] > 0
        score = float(subj["mastery_score"])
        bar_value = max(0.0, min(1.0, score / 100.0)) if assessed else 0.0
        weak_note = f" • {subj['weak_count']} weak" if subj["weak_count"] > 0 else ""
        meta_text = (
            f"{score:.1f}% mastery • {subj['topics_count']} topic(s){weak_note}"
            if assessed
            else "No quizzes linked yet"
        )
        subject_rows.append(
            ft.Container(
                padding=12,
                border_radius=10,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(
                    spacing=8,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Row(
                                    spacing=8,
                                    controls=[
                                        ft.Text(subj["name"], size=14, weight=ft.FontWeight.W_600),
                                        _status_badge(subj["status"]),
                                    ],
                                ),
                                ft.Row(
                                    spacing=8,
                                    controls=[
                                        ft.Text(
                                            subj["exam_date"] or "No date",
                                            size=11,
                                            color=ft.Colors.ON_SURFACE_VARIANT,
                                        ),
                                        _countdown_pill(subj.get("days_until_exam"), subj["exam_countdown"]),
                                    ],
                                ),
                            ],
                        ),
                        ft.ProgressBar(
                            value=bar_value,
                            color=_mastery_bar_color(score, assessed=assessed),
                            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                            bar_height=8,
                            border_radius=4,
                        ),
                        ft.Text(meta_text, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ],
                ),
            )
        )

    if not subject_rows:
        subject_rows.append(
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(
                        "No subjects configured yet. Add your subjects and exam dates in Profile.",
                        italic=True,
                        size=13,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    ft.TextButton(
                        "Manage Profile & Subjects",
                        icon=ft.Icons.PERSON_OUTLINE,
                        on_click=lambda _: switch_view(5),
                    ),
                ],
            )
        )

    # Topic mastery breakdown with status badges
    topic_mastery = summary.get("topic_mastery", [])
    topic_rows: list[ft.Control] = []
    for tm in topic_mastery[:6]:
        score = float(tm["mastery_score"])
        subj_suffix = f" ({tm['subject_name']})" if tm.get("subject_name") else ""
        topic_rows.append(
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                border_radius=10,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(
                    spacing=6,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(
                                    f"{tm['topic_name']}{subj_suffix}",
                                    size=13,
                                    weight=ft.FontWeight.W_600,
                                    expand=True,
                                ),
                                ft.Row(
                                    spacing=8,
                                    controls=[
                                        ft.Text(f"{score:.1f}%", size=12, weight=ft.FontWeight.BOLD),
                                        _status_badge(tm["status"]),
                                    ],
                                ),
                            ],
                        ),
                        ft.ProgressBar(
                            value=max(0.0, min(1.0, score / 100.0)),
                            color=_mastery_bar_color(score),
                            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                            bar_height=6,
                            border_radius=4,
                        ),
                        ft.Text(
                            f"{tm['attempts_count']} attempt(s) • {tm['correct_answers']}/{tm['total_questions']} correct",
                            size=11,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ],
                ),
            )
        )

    if not topic_rows:
        topic_rows.append(
            ft.Text(
                "No topic mastery records yet. Complete a quiz in Test Mode to generate analytics.",
                italic=True,
                size=13,
                color=ft.Colors.ON_SURFACE_VARIANT,
            )
        )

    # Mastery distribution summary chips
    breakdown = summary.get("mastery_breakdown", {"Weak": 0, "Improving": 0, "Good": 0, "Strong": 0})
    breakdown_row = ft.Row(
        spacing=8,
        wrap=True,
        controls=[
            ft.Text(f"Weak: {breakdown.get('Weak', 0)}", size=12, color=ft.Colors.RED_300),
            ft.Text("•", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(f"Improving: {breakdown.get('Improving', 0)}", size=12, color=ft.Colors.AMBER_300),
            ft.Text("•", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(f"Good: {breakdown.get('Good', 0)}", size=12, color=ft.Colors.BLUE_300),
            ft.Text("•", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(f"Strong: {breakdown.get('Strong', 0)}", size=12, color=ft.Colors.GREEN_300),
        ],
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
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            # Header + Live Health Pills
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=2,
                        controls=[
                            ft.Text(f"Welcome back, {student_name}", size=26, weight=ft.FontWeight.BOLD),
                            ft.Text(
                                f"{learning_level} • {pref_diff} Quizzes • Active Model: {app_state['model_name']}",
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
            # KPI Stat Cards
            ft.Row(
                spacing=12,
                controls=[
                    stat_card("Daily Goal", f"{daily_hours:.1f}h/day", ft.Icons.SCHEDULE, ft.Colors.CYAN_300),
                    stat_card("Overall Mastery", f"{summary.get('overall_mastery', 0.0)}%", ft.Icons.TRACK_CHANGES, ft.Colors.GREEN_300),
                    stat_card("Quizzes Taken", str(summary["quizzes_taken"]), ft.Icons.QUIZ, ft.Colors.AMBER_300),
                    stat_card("Avg Quiz Score", f"{summary['avg_quiz_score']}%", ft.Icons.INSIGHTS, ft.Colors.BLUE_300),
                    stat_card("Roadmaps / Notes", f"{summary['roadmaps_count']} / {summary['notes_count']}", ft.Icons.MENU_BOOK, ft.Colors.PURPLE_300),
                ],
            ),
            # Weak-Topic Alert Banner (< 50% mastery)
            weak_banner,
            # Subject-Wise Mastery & Exam Countdowns
            ft.Container(
                padding=16,
                border_radius=12,
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(
                    spacing=10,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text("Subjects & Upcoming Exams", size=16, weight=ft.FontWeight.BOLD),
                                ft.TextButton(
                                    "Edit Subjects",
                                    icon=ft.Icons.EDIT_CALENDAR,
                                    on_click=lambda _: switch_view(5),
                                ),
                            ],
                        ),
                        *subject_rows,
                    ],
                ),
            ),
            # Topic Mastery Breakdown
            ft.Container(
                padding=16,
                border_radius=12,
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(
                    spacing=10,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text("Topic Mastery Breakdown", size=16, weight=ft.FontWeight.BOLD),
                                breakdown_row,
                            ],
                        ),
                        *topic_rows,
                    ],
                ),
            ),
            # Quick Launch Cards
            ft.Text("Quick Launch", size=16, weight=ft.FontWeight.BOLD),
            ft.Row(
                spacing=12,
                controls=[
                    quick_mode_card(
                        "Learn Mode",
                        "Structured overview, roadmap & timeline.",
                        ft.Icons.MAP_OUTLINED,
                        1,
                    ),
                    quick_mode_card(
                        "Teacher Mode",
                        "Personalized concept breakdowns.",
                        ft.Icons.SCHOOL_OUTLINED,
                        2,
                    ),
                    quick_mode_card(
                        "Test Mode",
                        "MCQ quizzes with dynamic mastery scoring.",
                        ft.Icons.QUIZ_OUTLINED,
                        3,
                    ),
                    quick_mode_card(
                        "Student Profile",
                        "Edit goals, difficulty & exam dates.",
                        ft.Icons.PERSON_OUTLINE,
                        5,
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
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Text("Recent Study Activity", size=15, weight=ft.FontWeight.BOLD),
                        *recent_rows,
                    ],
                ),
            ),
        ],
    )
