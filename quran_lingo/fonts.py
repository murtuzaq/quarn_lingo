import ctypes
import tkinter.font as tkfont

from quran_lingo.paths import ROOT_DIR

FONT_FILE = ROOT_DIR / "assets" / "fonts" / "AmiriQuran-Regular.ttf"
FONT_PRIVATE = 0x10
ARABIC_FAMILY = "Amiri Quran"
FALLBACK_FAMILY = "Arial"
UI_FAMILY = "Segoe UI"


def register_arabic_font():
    ctypes.windll.gdi32.AddFontResourceExW(str(FONT_FILE), FONT_PRIVATE, 0)


def resolve_arabic_family():
    if ARABIC_FAMILY in tkfont.families():
        return ARABIC_FAMILY
    return FALLBACK_FAMILY
