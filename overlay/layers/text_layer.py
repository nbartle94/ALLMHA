"""
overlay/layers/text_layer.py — Render text/alert boxes onto a pygame Surface.
"""

import pygame
from overlay.engine import Layer

# Default font path (falls back to pygame default if not found)
_FONT_CACHE: dict = {}


def _get_font(size: int, bold: bool = False) -> pygame.font.Font:
    key = (size, bold)
    if key not in _FONT_CACHE:
        try:
            _FONT_CACHE[key] = pygame.font.SysFont("DejaVu Sans", size, bold=bold)
        except Exception:
            _FONT_CACHE[key] = pygame.font.Font(None, size)
    return _FONT_CACHE[key]


def _parse_color(color: str | tuple) -> tuple:
    """Accept '#RRGGBB', 'white', or (R,G,B[,A]) tuple."""
    if isinstance(color, (list, tuple)):
        return tuple(color)
    color = color.strip()
    if color.startswith("#"):
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:7], 16)
        a = int(color[7:9], 16) if len(color) == 9 else 255
        return (r, g, b, a)
    named = {
        "white": (255, 255, 255, 255),
        "black": (0, 0, 0, 255),
        "red": (220, 50, 50, 255),
        "green": (50, 200, 50, 255),
        "blue": (50, 120, 255, 255),
        "yellow": (255, 220, 0, 255),
        "orange": (255, 140, 0, 255),
        "cyan": (0, 220, 220, 255),
    }
    return named.get(color.lower(), (255, 255, 255, 255))


def make_text_layer(
    layer_id: str,
    text: str,
    x: int = 50,
    y: int = 50,
    font_size: int = 36,
    color: str = "white",
    bg_color: str | None = None,
    padding: int = 12,
    max_width: int = 800,
    opacity: float = 1.0,
    ttl: float = 0.0,
    bold: bool = False,
) -> Layer:
    """
    Create a Layer containing rendered text.
    Supports multi-line text via '\\n'.
    Optional bg_color draws a rounded rectangle behind the text.
    """
    pygame.font.init()
    font = _get_font(font_size, bold=bold)
    fg = _parse_color(color)

    lines = text.split("\n")
    rendered_lines = []
    total_w, total_h = 0, 0

    for line in lines:
        surf = font.render(line or " ", True, fg[:3])
        rendered_lines.append(surf)
        total_w = max(total_w, surf.get_width())
        total_h += surf.get_height() + 4

    total_w = min(total_w, max_width)
    surf_w = total_w + padding * 2
    surf_h = total_h + padding * 2

    surface = pygame.Surface((surf_w, surf_h), pygame.SRCALPHA)
    surface.fill((0, 0, 0, 0))

    if bg_color:
        bg = _parse_color(bg_color)
        bg_rect = pygame.Rect(0, 0, surf_w, surf_h)
        pygame.draw.rect(surface, bg, bg_rect, border_radius=10)

    cy = padding
    for line_surf in rendered_lines:
        surface.blit(line_surf, (padding, cy))
        cy += line_surf.get_height() + 4

    return Layer(
        layer_id=layer_id,
        surface=surface,
        x=x,
        y=y,
        opacity=opacity,
        ttl=ttl,
    )
