import flet as ft
from services.profile_service import (
    DIFFICULTY_LEVELS,
    LEARNING_LEVELS,
    PREFERRED_STYLES,
    add_subject,
    delete_subject,
    get_student_profile,
    get_subjects,
    update_student_profile,
)
from services.progress_service import get_topic_mastery, link_topic_to_subject


def _mastery_badge_colors(status: str) -> tuple[str, str]:
    if status == "Strong":
        return ft.Colors.GREEN_900, ft.Colors.GREEN_200
    if status == "Good":
        return ft.Colors.BLUE_900, ft.Colors.BLUE_200
    if status == "Improving":
        return ft.Colors.AMBER_900, ft.Colors.AMBER_200
    if status == "Weak":
        return ft.Colors.RED_900, ft.Colors.RED_200
    return ft.Colors.SURFACE_CONTAINER_HIGHEST, ft.Colors.ON_SURFACE_VARIANT


def _countdown_colors(days_left: int | None) -> tuple[str, str]:
    if days_left is None:
        return ft.Colors.SURFACE_CONTAINER_HIGHEST, ft.Colors.ON_SURFACE_VARIANT
    if days_left < 0:
        return ft.Colors.RED_900, ft.Colors.RED_200
    if days_left <= 7:
        return ft.Colors.RED_900, ft.Colors.RED_200
    if days_left <= 21:
        return ft.Colors.AMBER_900, ft.Colors.AMBER_200
    return ft.Colors.BLUE_900, ft.Colors.BLUE_200


def build_profile_view(page: ft.Page, app_state: dict | None = None) -> ft.Control:
    """
    Builds the Student Profile & Subjects Manager screen:
      - Student profile form (name, learning level, goals, explanation style,
        daily study hours, preferred quiz difficulty)
      - Subjects & Exam Dates CRUD manager with live countdown badges
      - Topic-to-Subject assignment table for mastery rollups
    """
    profile = get_student_profile()

    profile_status = ft.Text("", size=13, color=ft.Colors.GREEN_300)
    subject_status = ft.Text("", size=13, color=ft.Colors.GREEN_300)
    topic_link_status = ft.Text("", size=12, color=ft.Colors.GREEN_300)

    name_input = ft.TextField(
        label="Student Name",
        value=profile.get("name", "Student"),
        expand=True,
    )

    level_dropdown = ft.Dropdown(
        label="Learning Level",
        value=profile.get("learning_level", "Beginner")
        if profile.get("learning_level") in LEARNING_LEVELS
        else "Beginner",
        expand=True,
        options=[ft.dropdown.Option(lvl) for lvl in LEARNING_LEVELS],
    )

    goals_input = ft.TextField(
        label="Learning Goals",
        value=profile.get("learning_goals", "") or "",
        hint_text="e.g., Ace OS & DBMS finals, master DSA fundamentals",
        multiline=True,
        min_lines=2,
        max_lines=4,
    )

    current_style = profile.get("preferred_style") or PREFERRED_STYLES[0]
    style_options = list(PREFERRED_STYLES)
    if current_style not in style_options:
        style_options.insert(0, current_style)

    style_dropdown = ft.Dropdown(
        label="Preferred Explanation Depth / Style",
        value=current_style,
        expand=True,
        options=[ft.dropdown.Option(s) for s in style_options],
    )

    difficulty_dropdown = ft.Dropdown(
        label="Preferred Quiz Difficulty",
        value=profile.get("preferred_difficulty", "Medium")
        if profile.get("preferred_difficulty") in DIFFICULTY_LEVELS
        else "Medium",
        expand=True,
        options=[ft.dropdown.Option(d) for d in DIFFICULTY_LEVELS],
    )

    initial_hours = float(profile.get("daily_study_hours") or 1.0)
    clamped_hours = max(0.5, min(12.0, round(initial_hours * 2) / 2))
    hours_label = ft.Text(f"Daily Study Goal: {clamped_hours:.1f} hrs/day", size=14, weight=ft.FontWeight.W_500)

    def on_hours_change(e):
        val = round(float(e.control.value) * 2) / 2
        hours_label.value = f"Daily Study Goal: {val:.1f} hrs/day"
        page.update()

    hours_slider = ft.Slider(
        min=0.5,
        max=12.0,
        divisions=23,
        value=clamped_hours,
        on_change=on_hours_change,
    )

    def on_save_profile(_):
        try:
            saved = update_student_profile(
                student_id=1,
                name=name_input.value,
                learning_level=level_dropdown.value or "Beginner",
                learning_goals=goals_input.value or "",
                preferred_style=style_dropdown.value or PREFERRED_STYLES[0],
                daily_study_hours=round(float(hours_slider.value) * 2) / 2,
                preferred_difficulty=difficulty_dropdown.value or "Medium",
            )
            if app_state is not None:
                app_state["student_name"] = saved["name"]
                app_state["learning_level"] = saved["learning_level"]
                app_state["preferred_style"] = saved["preferred_style"]
                app_state["preferred_difficulty"] = saved["preferred_difficulty"]
                app_state["daily_study_hours"] = saved["daily_study_hours"]
            profile_status.color = ft.Colors.GREEN_300
            profile_status.value = (
                f"Profile saved for {saved['name']} "
                f"({saved['learning_level']} • {saved['preferred_difficulty']} • {saved['daily_study_hours']}h/day)."
            )
        except Exception as ex:
            profile_status.color = ft.Colors.RED_300
            profile_status.value = f"Could not save profile: {ex}"
        page.update()

    # Subjects & Exam Dates Manager
    subject_name_input = ft.TextField(
        label="Subject Name",
        hint_text="e.g., Operating Systems, DBMS",
        expand=True,
    )
    exam_date_input = ft.TextField(
        label="Exam Date (optional, YYYY-MM-DD)",
        hint_text="2027-05-15",
        width=250,
    )

    subjects_list_col = ft.Column(
        spacing=8,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
    topics_list_col = ft.Column(
        spacing=8,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    def render_subjects():
        subjects_list_col.controls.clear()
        subjects = get_subjects()

        if not subjects:
            subjects_list_col.controls.append(
                ft.Text(
                    "No subjects added yet. Add a subject and exam date above to track countdowns and mastery.",
                    italic=True,
                    size=13,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                )
            )
            return

        for subj in subjects:
            pill_bg, pill_fg = _countdown_colors(subj.get("days_until_exam"))
            date_label = subj.get("exam_date") or "Not scheduled"
            subj_id = subj["id"]
            subj_name = subj["name"]

            subjects_list_col.controls.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                    border_radius=10,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                    border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Text(subj_name, size=14, weight=ft.FontWeight.W_600),
                                    ft.Text(
                                        f"Exam Date: {date_label}",
                                        size=12,
                                        color=ft.Colors.ON_SURFACE_VARIANT,
                                    ),
                                ],
                            ),
                            ft.Row(
                                spacing=8,
                                controls=[
                                    ft.Container(
                                        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                        border_radius=10,
                                        bgcolor=pill_bg,
                                        content=ft.Text(
                                            subj["exam_countdown"],
                                            size=12,
                                            weight=ft.FontWeight.W_500,
                                            color=pill_fg,
                                        ),
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE_OUTLINE,
                                        tooltip=f"Delete {subj_name}",
                                        icon_color=ft.Colors.RED_300,
                                        on_click=lambda _, sid=subj_id, sname=subj_name: on_delete_subject(sid, sname),
                                    ),
                                ],
                            ),
                        ],
                    ),
                )
            )

    def render_topic_links():
        topics_list_col.controls.clear()
        topics = get_topic_mastery()
        subjects = get_subjects()

        if not topics:
            topics_list_col.controls.append(
                ft.Text(
                    "Take a quiz in Test Mode to start tracking topic mastery and linking topics to subjects.",
                    italic=True,
                    size=13,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                )
            )
            return

        subject_options = [ft.dropdown.Option(key="", text="Unassigned")] + [
            ft.dropdown.Option(key=str(s["id"]), text=s["name"]) for s in subjects
        ]

        for t in topics:
            badge_bg, badge_fg = _mastery_badge_colors(t["status"])
            topic_name = t["topic_name"]
            current_subj_key = str(t["subject_id"]) if t.get("subject_id") is not None else ""

            def on_subject_assign(e, tname=topic_name):
                raw_val = e.control.value or ""
                subj_id = int(raw_val) if raw_val.isdigit() else None
                link_topic_to_subject(tname, subj_id)
                topic_link_status.color = ft.Colors.GREEN_300
                topic_link_status.value = f"Updated subject link for '{tname}'."
                page.update()

            topics_list_col.controls.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                    border_radius=10,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                    border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Text(topic_name, size=14, weight=ft.FontWeight.W_600),
                                    ft.Text(
                                        f"Mastery: {t['mastery_score']}% • {t['attempts_count']} attempt(s) ({t['correct_answers']}/{t['total_questions']} correct)",
                                        size=12,
                                        color=ft.Colors.ON_SURFACE_VARIANT,
                                    ),
                                ],
                            ),
                            ft.Row(
                                spacing=10,
                                controls=[
                                    ft.Container(
                                        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                        border_radius=10,
                                        bgcolor=badge_bg,
                                        content=ft.Text(
                                            t["status"],
                                            size=12,
                                            weight=ft.FontWeight.W_600,
                                            color=badge_fg,
                                        ),
                                    ),
                                    ft.Dropdown(
                                        label="Subject",
                                        width=180,
                                        dense=True,
                                        value=current_subj_key,
                                        options=subject_options,
                                        on_select=on_subject_assign,
                                    ),
                                ],
                            ),
                        ],
                    ),
                )
            )

    def on_add_subject(_):
        try:
            name = (subject_name_input.value or "").strip()
            exam_date = (exam_date_input.value or "").strip() or None
            add_subject(name=name, exam_date=exam_date)
            subject_name_input.value = ""
            exam_date_input.value = ""
            subject_status.color = ft.Colors.GREEN_300
            subject_status.value = f"Added subject '{name}'."
            render_subjects()
            render_topic_links()
        except Exception as ex:
            subject_status.color = ft.Colors.RED_300
            subject_status.value = f"Error: {ex}"
        page.update()

    def on_delete_subject(subject_id: int, subject_name: str):
        try:
            delete_subject(subject_id)
            subject_status.color = ft.Colors.GREEN_300
            subject_status.value = f"Deleted subject '{subject_name}'."
            render_subjects()
            render_topic_links()
        except Exception as ex:
            subject_status.color = ft.Colors.RED_300
            subject_status.value = f"Error deleting subject: {ex}"
        page.update()

    render_subjects()
    render_topic_links()

    return ft.Column(
        expand=True,
        spacing=20,
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Column(
                spacing=2,
                controls=[
                    ft.Text("Student Profile & Subjects", size=26, weight=ft.FontWeight.BOLD),
                    ft.Text(
                        "Personalize AI explanations, quiz difficulty, daily study goals, and upcoming exam dates.",
                        size=13,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
            ),
            # Student Profile Card
            ft.Container(
                padding=22,
                border_radius=12,
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(
                    spacing=14,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Text("Learner Preferences", size=17, weight=ft.FontWeight.W_600),
                        ft.Row(spacing=14, controls=[name_input, level_dropdown]),
                        goals_input,
                        ft.Row(spacing=14, controls=[style_dropdown, difficulty_dropdown]),
                        ft.Column(spacing=2, controls=[hours_label, hours_slider]),
                        ft.Row(
                            spacing=12,
                            controls=[
                                ft.FilledButton(
                                    "Save Profile",
                                    icon=ft.Icons.SAVE,
                                    on_click=on_save_profile,
                                ),
                                profile_status,
                            ],
                        ),
                    ],
                ),
            ),
            # Subjects & Exam Dates Card
            ft.Container(
                padding=22,
                border_radius=12,
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(
                    spacing=14,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Text("Subjects & Exam Dates", size=17, weight=ft.FontWeight.W_600),
                        ft.Row(
                            spacing=12,
                            controls=[
                                subject_name_input,
                                exam_date_input,
                                ft.FilledButton(
                                    "Add Subject",
                                    icon=ft.Icons.ADD,
                                    on_click=on_add_subject,
                                ),
                            ],
                        ),
                        subject_status,
                        subjects_list_col,
                    ],
                ),
            ),
            # Topic Mastery & Subject Assignment Card
            ft.Container(
                padding=22,
                border_radius=12,
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(
                    spacing=12,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text("Tracked Topics & Subject Mapping", size=17, weight=ft.FontWeight.W_600),
                                topic_link_status,
                            ],
                        ),
                        topics_list_col,
                    ],
                ),
            ),
        ],
    )
