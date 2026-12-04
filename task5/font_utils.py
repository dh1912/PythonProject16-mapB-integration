"""Tạo font dùng được trên browser (font đóng gói) và desktop (SysFont dự phòng)."""
from pathlib import Path
import sys
import os
import pygame


def task5_font(size: int, bold: bool = False):
    font_path = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "NotoSans.ttf"
    if sys.platform == "emscripten" and font_path.is_file():
        font = pygame.font.Font(str(font_path), size)
        font.set_bold(bold)
        return font
    if sys.platform == "win32":
        system_font = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / ("segoeuib.ttf" if bold else "segoeui.ttf")
        if system_font.is_file():
            return pygame.font.Font(str(system_font), size)
    return pygame.font.SysFont("arial,segoeui,timesnewroman", size, bold=bold)