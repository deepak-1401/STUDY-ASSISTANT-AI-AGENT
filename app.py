import threading
import flet as ft
from core.config import llm_config
from core.database import init_db, check_db_connection
from services.llm_service import check_ollama_status, warmup_ollama
from UI.Dashboard_UI import build_dashboard_view
from UI.Learn_UI import build_learn_view
from UI.Teacher_UI import build_teacher_view
from UI.Test_UI import build_test_view
from UI.History_UI import build_history_view
from UI.Profile_UI import build_profile_view
from UI.Setting_UI import build_settings_view


def main(page: ft.Page):
    page.title = "Study Assistant AI Agent"
    page.theme_mode = ft.ThemeMode.DARK
    page.window.width = 1150
    page.window.height = 760
    page.padding = 0

    try:
        init_db()
        db_ok, db_msg = check_db_connection()
    except Exception as e:
        db_ok, db_msg = False, f"SQLite Error: {e}"

    ollama_ok, ollama_msg = check_ollama_status()
    if ollama_ok:
        threading.Thread(
            target=warmup_ollama,
            args=(llm_config.default_model,),
            daemon=True,
        ).start()

    app_state = {
        "model_name": llm_config.default_model,
        "temperature": llm_config.temperature,
        "num_ctx": llm_config.num_ctx,
        "num_predict": llm_config.num_predict,
        "db_ok": db_ok,
        "db_status": db_msg,
        "ollama_ok": ollama_ok,
        "ollama_status": ollama_msg,
    }

    content_area = ft.Container(expand=True, padding=24)

    def switch_view(index: int):
        rail.selected_index = index

        if index == 0:
            content_area.content = build_dashboard_view(app_state, switch_view)
        elif index == 1:
            content_area.content = build_learn_view(page, app_state)
        elif index == 2:
            content_area.content = build_teacher_view(page, app_state)
        elif index == 3:
            content_area.content = build_test_view(page, app_state)
        elif index == 4:
            content_area.content = build_history_view(page)
        elif index == 5:
            content_area.content = build_profile_view(page, app_state)
        elif index == 6:
            content_area.content = build_settings_view(page, app_state)

        page.update()

    rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        min_width=90,
        destinations=[
            ft.NavigationRailDestination(icon=ft.Icons.DASHBOARD_OUTLINED, selected_icon=ft.Icons.DASHBOARD, label="Dashboard"),
            ft.NavigationRailDestination(icon=ft.Icons.MAP_OUTLINED, selected_icon=ft.Icons.MAP, label="Learn"),
            ft.NavigationRailDestination(icon=ft.Icons.SCHOOL_OUTLINED, selected_icon=ft.Icons.SCHOOL, label="Teacher"),
            ft.NavigationRailDestination(icon=ft.Icons.QUIZ_OUTLINED, selected_icon=ft.Icons.QUIZ, label="Test"),
            ft.NavigationRailDestination(icon=ft.Icons.HISTORY_OUTLINED, selected_icon=ft.Icons.HISTORY, label="History"),
            ft.NavigationRailDestination(icon=ft.Icons.PERSON_OUTLINE, selected_icon=ft.Icons.PERSON, label="Profile"),
            ft.NavigationRailDestination(icon=ft.Icons.SETTINGS_OUTLINED, selected_icon=ft.Icons.SETTINGS, label="Settings"),
        ],
        on_change=lambda e: switch_view(e.control.selected_index),
    )

    page.add(
        ft.Row(
            [rail, ft.VerticalDivider(width=1), content_area],
            expand=True,
        )
    )

    switch_view(0)


if __name__ == "__main__":
    ft.run(main)