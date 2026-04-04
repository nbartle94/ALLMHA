"""
overlay/engine.py — OpenClaw Display Engine

Runs a pygame window as a transparent, always-on-top overlay above Kodi.
The LayerManager holds ordered layers; the render loop composites them at 60fps.
Commands arrive via a thread-safe queue fed by the FastAPI server.
"""

import os
import time
import queue
import threading
import logging
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Optional, Callable

os.environ.setdefault("SDL_VIDEODRIVER", "x11")
os.environ.setdefault("DISPLAY", ":0")

import pygame
from Xlib import display as xdisplay, X
from Xlib.ext import shape as xshape

log = logging.getLogger(__name__)

SCREEN_W = int(os.environ.get("OVERLAY_WIDTH", 1920))
SCREEN_H = int(os.environ.get("OVERLAY_HEIGHT", 1080))
FPS = 60
WINDOW_CLASS = "openclaw-overlay"


# ---------------------------------------------------------------------------
# Layer base
# ---------------------------------------------------------------------------

@dataclass
class Layer:
    layer_id: str
    surface: Optional[pygame.Surface] = None
    x: int = 0
    y: int = 0
    opacity: float = 1.0          # 0.0 fully transparent, 1.0 fully opaque
    ttl: float = 0.0              # seconds until auto-remove; 0 = permanent
    visible: bool = True
    created_at: float = field(default_factory=time.time)

    def is_expired(self) -> bool:
        if self.ttl <= 0:
            return False
        return (time.time() - self.created_at) >= self.ttl

    def blit_to(self, target: pygame.Surface):
        if not self.visible or self.surface is None:
            return
        surf = self.surface.copy()
        alpha = int(self.opacity * 255)
        surf.set_alpha(alpha)
        target.blit(surf, (self.x, self.y))


# ---------------------------------------------------------------------------
# Layer manager
# ---------------------------------------------------------------------------

class LayerManager:
    def __init__(self):
        self._layers: OrderedDict[str, Layer] = OrderedDict()
        self._lock = threading.Lock()

    def put(self, layer: Layer):
        with self._lock:
            self._layers[layer.layer_id] = layer

    def remove(self, layer_id: str):
        with self._lock:
            self._layers.pop(layer_id, None)

    def clear(self):
        with self._lock:
            self._layers.clear()

    def get(self, layer_id: str) -> Optional[Layer]:
        with self._lock:
            return self._layers.get(layer_id)

    def list_ids(self) -> list:
        with self._lock:
            return list(self._layers.keys())

    def composite(self, target: pygame.Surface):
        with self._lock:
            expired = [lid for lid, l in self._layers.items() if l.is_expired()]
            for lid in expired:
                del self._layers[lid]
                log.debug("Layer %s expired", lid)
            for layer in self._layers.values():
                layer.blit_to(target)


# ---------------------------------------------------------------------------
# X11 helpers — make window always-on-top and transparent
# ---------------------------------------------------------------------------

def _set_x11_window_properties(pygame_hwnd: int):
    """Set _NET_WM_STATE_ABOVE and override-redirect via python-xlib."""
    try:
        d = xdisplay.Display()
        root = d.screen().root

        win = d.create_resource_object("window", pygame_hwnd)

        # Always-on-top
        wm_state = d.intern_atom("_NET_WM_STATE")
        above = d.intern_atom("_NET_WM_STATE_ABOVE")
        win.change_property(
            wm_state,
            d.intern_atom("ATOM"),
            32,
            [1, above, 0],
        )

        # Window type: dock (tells WM to keep it on top, skip taskbar)
        wm_type = d.intern_atom("_NET_WM_WINDOW_TYPE")
        dock = d.intern_atom("_NET_WM_WINDOW_TYPE_DOCK")
        win.change_property(wm_type, d.intern_atom("ATOM"), 32, [dock])

        # Skip taskbar and pager
        skip_bar = d.intern_atom("_NET_WM_STATE_SKIP_TASKBAR")
        skip_pager = d.intern_atom("_NET_WM_STATE_SKIP_PAGER")
        win.change_property(wm_state, d.intern_atom("ATOM"), 32, [1, skip_bar, skip_pager])

        d.sync()
        d.close()
        log.info("X11 window properties set (always-on-top, dock type)")
    except Exception as e:
        log.warning("Could not set X11 window properties: %s", e)


def _set_x11_class(wm_class: str):
    """Set WM_CLASS so picom can target this window by name."""
    try:
        import subprocess
        subprocess.run(
            ["xprop", "-id", str(pygame.display.get_wm_info()["window"]),
             "-f", "WM_CLASS", "8s", "-set", "WM_CLASS", f"{wm_class}\0{wm_class}"],
            capture_output=True,
        )
    except Exception as e:
        log.debug("xprop WM_CLASS set failed (non-fatal): %s", e)


# ---------------------------------------------------------------------------
# Render engine
# ---------------------------------------------------------------------------

class OverlayEngine:
    """
    Owns the pygame window and render loop.
    Created and run in the main thread (pygame requirement on some platforms).
    The FastAPI server feeds commands via `command_queue`.
    """

    def __init__(self):
        self.layers = LayerManager()
        self.command_queue: queue.Queue = queue.Queue()
        self._running = False
        self._whiteboard_mode = False
        self._scrim_layer_id = "__scrim__"

    # -----------------------------------------------------------------------
    # Public API (called from any thread via command_queue)
    # -----------------------------------------------------------------------

    def submit(self, fn: Callable):
        """Queue a callable to run on the render thread before the next frame."""
        self.command_queue.put(fn)

    def stop(self):
        self._running = False

    # -----------------------------------------------------------------------
    # Internal render loop
    # -----------------------------------------------------------------------

    def run(self):
        pygame.init()

        flags = pygame.NOFRAME
        screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), flags)
        pygame.display.set_caption(WINDOW_CLASS)

        # Set X11 window properties for transparency + always-on-top
        wm_info = pygame.display.get_wm_info()
        hwnd = wm_info.get("window")
        if hwnd:
            _set_x11_window_properties(hwnd)
        _set_x11_class(WINDOW_CLASS)

        clock = pygame.time.Clock()
        self._running = True
        log.info("OpenClaw overlay engine running at %dx%d @ %dfps", SCREEN_W, SCREEN_H, FPS)

        while self._running:
            # --- Process pygame events ---
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self._running = False

            # --- Drain command queue ---
            try:
                while True:
                    fn = self.command_queue.get_nowait()
                    fn()
            except queue.Empty:
                pass

            # --- Composite frame ---
            # Start with fully transparent black
            canvas = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            canvas.fill((0, 0, 0, 0))

            self.layers.composite(canvas)

            screen.blit(canvas, (0, 0))
            pygame.display.flip()
            clock.tick(FPS)

        pygame.quit()
        log.info("OpenClaw overlay engine stopped")

    # -----------------------------------------------------------------------
    # Layer manipulation helpers (safe to call from command_queue lambdas)
    # -----------------------------------------------------------------------

    def set_whiteboard_mode(self, enabled: bool):
        self._whiteboard_mode = enabled
        if enabled:
            # Add dark scrim to dim Kodi content underneath
            scrim = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            scrim.fill((0, 0, 0, 160))  # ~63% opacity black
            self.layers.put(Layer(
                layer_id=self._scrim_layer_id,
                surface=scrim,
                x=0, y=0,
                opacity=1.0,
            ))
            log.info("Whiteboard mode ON")
        else:
            self.layers.remove(self._scrim_layer_id)
            log.info("Whiteboard mode OFF")
