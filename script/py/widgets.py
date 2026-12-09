import customtkinter as ctk
import theme


def button(parent, **options):
    fill = options.get("fg_color", theme.ACCENT)
    options.setdefault(
        "text_color", theme.BACKGROUND if fill == theme.ACCENT else theme.TEXT
    )
    return ctk.CTkButton(parent, **options)
