import flet as ft


def build_settings_view(page: ft.Page, app_state: dict) -> ft.Control:
    """
    Builds the Settings screen to configure the Ollama model and CPU parameters
    stored in shared app_state.
    """
    status_text = ft.Text("", size=13, color=ft.Colors.GREEN_300)

    model_dropdown = ft.Dropdown(
        label="Local Ollama Model",
        value=app_state["model_name"],
        width=320,
        options=[
            ft.dropdown.Option("qwen3.5:2b"),
            ft.dropdown.Option("qwen3.5:0.8b"),
            ft.dropdown.Option("qwen2.5:1.5b"),
        ],
    )

    temp_label = ft.Text(f"Temperature: {app_state['temperature']:.1f}", size=14)
    temp_slider = ft.Slider(
        min=0.0,
        max=1.0,
        divisions=10,
        value=app_state["temperature"],
        width=320,
        on_change=lambda e: update_temp_label(e.control.value),
    )

    def update_temp_label(val: float):
        temp_label.value = f"Temperature: {val:.1f}"
        page.update()

    ctx_dropdown = ft.Dropdown(
        label="Context Window (num_ctx)",
        value=str(app_state["num_ctx"]),
        width=320,
        options=[
            ft.dropdown.Option("1024"),
            ft.dropdown.Option("2048"),
            ft.dropdown.Option("4096"),
        ],
    )

    predict_dropdown = ft.Dropdown(
        label="Max Output Tokens (num_predict)",
        value=str(app_state["num_predict"]),
        width=320,
        options=[
            ft.dropdown.Option("800"),
            ft.dropdown.Option("1500"),
            ft.dropdown.Option("2048"),
        ],
    )

    def save_settings(_):
        app_state["model_name"] = model_dropdown.value or "qwen3.5:2b"
        app_state["temperature"] = round(float(temp_slider.value), 1)
        app_state["num_ctx"] = int(ctx_dropdown.value or "2048")
        app_state["num_predict"] = int(predict_dropdown.value or "1500")
        status_text.value = (
            f"Saved! Active config: {app_state['model_name']} | "
            f"temp={app_state['temperature']} | num_ctx={app_state['num_ctx']} | "
            f"num_predict={app_state['num_predict']}"
        )
        page.update()

    def reset_defaults(_):
        model_dropdown.value = "qwen3.5:2b"
        temp_slider.value = 0.3
        temp_label.value = "Temperature: 0.3"
        ctx_dropdown.value = "2048"
        predict_dropdown.value = "1500"
        save_settings(None)

    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=20,
        controls=[
            ft.Column(
                spacing=2,
                controls=[
                    ft.Text("Settings", size=26, weight=ft.FontWeight.BOLD),
                    ft.Text(
                        "Configure local Ollama model and CPU inference parameters across all study modes.",
                        size=13,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
            ),
            ft.Container(
                padding=24,
                border_radius=12,
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(
                    spacing=18,
                    controls=[
                        ft.Text("LLM & CPU Inference Parameters", size=17, weight=ft.FontWeight.W_600),
                        model_dropdown,
                        ft.Column(spacing=2, controls=[temp_label, temp_slider]),
                        ctx_dropdown,
                        predict_dropdown,
                        ft.Row(
                            spacing=12,
                            controls=[
                                ft.FilledButton("Apply Settings", icon=ft.Icons.SAVE, on_click=save_settings),
                                ft.OutlinedButton("Reset CPU Defaults", icon=ft.Icons.RESTORE, on_click=reset_defaults),
                            ],
                        ),
                        status_text,
                    ],
                ),
            ),
        ],
    )