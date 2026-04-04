"""
overlay/layers/image_layer.py — Display a static image (URL or local path) as a layer.

Used for Immich photo casts, screenshots, and general image display.
Images are fetched/loaded synchronously (called from the command queue on render thread).
"""

import io
import logging
import urllib.request

import pygame
from PIL import Image as PILImage

from overlay.engine import Layer

log = logging.getLogger(__name__)


def _load_image_from_url(url: str) -> PILImage.Image:
    if url.startswith("http://") or url.startswith("https://"):
        headers = {"User-Agent": "OpenClaw-Overlay/1.0"}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = resp.read()
        return PILImage.open(io.BytesIO(data)).convert("RGBA")
    else:
        return PILImage.open(url).convert("RGBA")


def _pil_to_pygame(pil_img: PILImage.Image) -> pygame.Surface:
    raw = pil_img.tobytes()
    return pygame.image.frombytes(raw, pil_img.size, "RGBA")


def make_image_layer(
    layer_id: str,
    url: str,
    x: int = 0,
    y: int = 0,
    width: int | None = None,
    height: int | None = None,
    opacity: float = 1.0,
    ttl: float = 0.0,
    auth_header: str | None = None,
) -> Layer:
    """
    Fetch an image from a URL (or local path) and return a Layer.

    width/height: if provided, image is resized to fit (preserving aspect ratio).
    auth_header: optional 'Bearer <token>' string for authenticated endpoints (Immich, etc.)
    """
    pygame.init()

    if auth_header and (url.startswith("http://") or url.startswith("https://")):
        req = urllib.request.Request(url, headers={
            "Authorization": auth_header,
            "User-Agent": "OpenClaw-Overlay/1.0",
        })
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = resp.read()
        pil_img = PILImage.open(io.BytesIO(data)).convert("RGBA")
    else:
        pil_img = _load_image_from_url(url)

    orig_w, orig_h = pil_img.size

    if width or height:
        target_w = width or orig_w
        target_h = height or orig_h
        pil_img.thumbnail((target_w, target_h), PILImage.LANCZOS)

    surf = _pil_to_pygame(pil_img)

    log.info("Image layer '%s' loaded from %s (%dx%d)", layer_id, url, surf.get_width(), surf.get_height())

    return Layer(
        layer_id=layer_id,
        surface=surf,
        x=x,
        y=y,
        opacity=opacity,
        ttl=ttl,
    )
