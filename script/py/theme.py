BACKGROUND = "#101820"
PANEL = "#18232e"
CARD = "#1e2d3b"
BORDER = "#304455"
ACCENT = "#7db7ff"
ACCENT_HOVER = "#a1cbff"
TEXT = "#edf3f8"
MUTED = "#9bafbf"
DANGER = "#713c48"
DANGER_HOVER = "#8d4a59"
VERSION = "0.2.0-dev"
REPOSITORY = "https://github.com/RZU-IT/FileView"


def apply_defaults(ctk):
    ctk.set_appearance_mode("dark")
    ctk.ThemeManager.theme["CTkButton"].update(
        fg_color=ACCENT,
        hover_color=ACCENT_HOVER,
        text_color=BACKGROUND,
        corner_radius=8,
        border_width=0,
    )
    ctk.ThemeManager.theme["CTkProgressBar"]["progress_color"] = ACCENT
