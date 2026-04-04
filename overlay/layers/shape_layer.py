"""
overlay/layers/shape_layer.py — Draw geometric shapes for whiteboard mode.

Shapes are accumulated on a persistent canvas layer ('__whiteboard_canvas__').
Each call to draw_shape adds to that canvas rather than creating a new layer,
which is the natural metaphor for whiteboard drawing.
"""

import pygame
from overlay.engine import Layer, LayerManager, SCREEN_W, SCREEN_H


WHITEBOARD_CANVAS_ID = "__whiteboard_canvas__"


def _parse_color(color: str | tuple) -> tuple:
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


def _get_or_create_canvas(manager: LayerManager) -> pygame.Surface:
    layer = manager.get(WHITEBOARD_CANVAS_ID)
    if layer is None or layer.surface is None:
        surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        new_layer = Layer(layer_id=WHITEBOARD_CANVAS_ID, surface=surf, x=0, y=0, opacity=1.0)
        manager.put(new_layer)
        return surf
    return layer.surface


def draw_shape(
    manager: LayerManager,
    shape_type: str,
    x: int,
    y: int,
    width: int = 100,
    height: int = 100,
    color: str = "white",
    thickness: int = 3,
    fill: bool = False,
    # For 'line': x2, y2 are the endpoint
    x2: int | None = None,
    y2: int | None = None,
    # For 'arrow': same as line but draws arrowhead
    # For 'circle': width is used as radius
    opacity: float = 1.0,
):
    """
    Draw a shape onto the persistent whiteboard canvas layer.

    shape_type: 'rect' | 'circle' | 'line' | 'arrow' | 'ellipse'
    """
    canvas = _get_or_create_canvas(manager)
    color_tuple = _parse_color(color)
    draw_color = color_tuple[:3]  # pygame draw functions don't use alpha directly
    lw = 0 if fill else max(1, thickness)

    if shape_type == "rect":
        pygame.draw.rect(canvas, draw_color, pygame.Rect(x, y, width, height), lw)

    elif shape_type == "circle":
        radius = width // 2
        pygame.draw.circle(canvas, draw_color, (x + radius, y + radius), radius, lw)

    elif shape_type == "ellipse":
        pygame.draw.ellipse(canvas, draw_color, pygame.Rect(x, y, width, height), lw)

    elif shape_type in ("line", "arrow"):
        ex = x2 if x2 is not None else x + width
        ey = y2 if y2 is not None else y + height
        pygame.draw.line(canvas, draw_color, (x, y), (ex, ey), max(1, thickness))

        if shape_type == "arrow":
            import math
            angle = math.atan2(ey - y, ex - x)
            head_len = max(12, thickness * 4)
            head_angle = math.radians(30)
            for sign in (1, -1):
                ax = ex - head_len * math.cos(angle - sign * head_angle)
                ay = ey - head_len * math.sin(angle - sign * head_angle)
                pygame.draw.line(canvas, draw_color, (ex, ey), (int(ax), int(ay)), max(1, thickness))

    # Apply per-shape opacity by modulating the canvas layer's opacity
    layer = manager.get(WHITEBOARD_CANVAS_ID)
    if layer:
        layer.opacity = opacity


def clear_whiteboard(manager: LayerManager):
    """Wipe the whiteboard canvas (keep the layer, just blank the surface)."""
    layer = manager.get(WHITEBOARD_CANVAS_ID)
    if layer and layer.surface:
        layer.surface.fill((0, 0, 0, 0))
