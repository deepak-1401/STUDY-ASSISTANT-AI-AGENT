import flet as ft
from UI.Dashboard_UI import build_dashboard_view
from UI.Learn_UI import build_learn_view
from UI.Teacher_UI import build_teacher_view
from UI.Test_UI import build_test_view
from UI.History_UI import build_history_view
from UI.Setting_UI import build_settings_view

def main(page: ft.Page):
    page.title = "Study Assistant AI Agent (UI Prototype)"
    page.theme_mode = ft.ThemeMode.DARK
    page.window.width = 1150
    page.window.height = 760
    page.padding = 0

    # Frontend-only UI state
    app_state = {
        "model_name": "qwen3.5:2b",
        "temperature": 0.3,
        "num_ctx": 2048,
        "num_predict": 1500,
    }

    content_area = ft.Container(expand=True, padding=24)

    def switch_view(index: int):
        rail.selected_index =index
        titles = [
            "Dashboard",
            "Learn Mode",
            "Teacher Mode",
            "Test Mode",
            "Study History",
            "Settings",
        ]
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
            content_area.content = build_settings_view(page, app_state)
        else:
            content_area.content = ft.Column(
                [ 
                    ft.Row(
                        [
                            ft.Text(titles[index], size=26, weight=ft.FontWeight.BOLD),
                            ft.Container(
                                content=ft.Text("UI Mock Mode", size=12, color=ft.Colors.AMBER_200),
                                bgcolor=ft.Colors.AMBER_900,
                                padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                border_radius=12,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(),
                    ft.Text(f"Ready to build the {titles[index]} layout."),
                ],
                expand=True,
            )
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