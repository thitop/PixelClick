"""Buttons that do different things must not share an icon."""
import pytest


@pytest.mark.parametrize("name", ["minimize", "maximize", "square-dashed"])
def test_new_icons_render(name):
    from utils.icon_loader import load_svg_icon
    icon = load_svg_icon(f"assets/icons/{name}.svg", (14, 14))
    assert icon is not None
    # Rendered with visible strokes, not an empty/transparent square.
    assert icon.cget("light_image").getextrema()[3][1] > 0


def test_compact_expand_and_area_buttons_use_different_icons(app):
    import customtkinter as ctk

    def find(w, text):
        for c in w.winfo_children():
            if isinstance(c, ctk.CTkButton) and c.cget("text").startswith(text):
                return c
            r = find(c, text)
            if r:
                return r

    compact = find(app, "Compact view").cget("image")
    area = find(app._settings_frame, "Select area").cget("image")
    expand = app._mini_hud._expand.cget("image")
    assert len({id(compact), id(area), id(expand)}) == 3
