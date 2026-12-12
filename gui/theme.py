"""
gui/theme.py — Design tokens for PixelClick.

Rules (keep these when adding UI):
  * One neutral family (cool slate). One accent (the logo blue). Nothing else
    is coloured except semantic status (ok / warn / err) used on text and dots.
  * Two corner radii: R_CTRL for anything you click or type in, R_PANEL for
    surfaces that contain things.
  * No emoji in the interface. Icons come from assets/icons only.
"""

import customtkinter as ctk

# Neutrals
BG       = "#0E1116"   # window
SURFACE  = "#151A21"   # panels
RAISED   = "#1C222B"   # inputs, secondary buttons, list rows
HOVER    = "#242B36"
BORDER   = "#2A323E"
TEXT     = "#E6E9EE"
MUTED    = "#9AA4B2"
DIM      = "#808A9B"   # hints / captions: 5.0:1 on SURFACE, 4.6:1 on RAISED (WCAG AA)
DISABLED = "#667082"   # disabled text and decoration only (exempt from contrast rules)

# The only accent. White on it is 4.8:1 (AA for normal text).
ACCENT       = "#1F6FE0"
ACCENT_HOVER = "#1A5FC2"
ON_ACCENT    = "#FFFFFF"

# Semantic status (text / dots only)
OK   = "#3FB950"
WARN = "#D29922"
ERR  = "#F85149"

# Shape
R_CTRL  = 6
R_PANEL = 10

# Spacing (px)
PAD = 16
GAP = 8

FONT_FAMILY = "Segoe UI"


def font(size: int = 12, bold: bool = False) -> ctk.CTkFont:
    return ctk.CTkFont(FONT_FAMILY, size, weight="bold" if bold else "normal")


def mono(size: int = 11) -> ctk.CTkFont:
    return ctk.CTkFont("Consolas", size)


def key_label(key: str) -> str:
    """Hotkey name from settings.json -> how buttons show it.
    "f10" -> "F10", "ctrl+shift+s" -> "Ctrl+Shift+S"."""
    return "+".join(part.strip().capitalize() for part in str(key).split("+"))
