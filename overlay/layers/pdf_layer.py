"""
overlay/layers/pdf_layer.py — Render a PDF page from a URL as an overlay layer.

Uses pypdfium2 (PDFium bindings) which has pre-built wheels for Pi arm64/armhf.
Supports Nextcloud share links and Paperless-ngx document URLs.
"""

import io
import logging
import urllib.request

import pygame
import pypdfium2 as pdfium
from PIL import Image as PILImage

from overlay.engine import Layer

log = logging.getLogger(__name__)


def _fetch_pdf_bytes(url: str, auth_header: str | None = None) -> bytes:
    if url.startswith("http://") or url.startswith("https://"):
        headers = {"User-Agent": "OpenClaw-Overlay/1.0"}
        if auth_header:
            headers["Authorization"] = auth_header
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read()
    else:
        with open(url, "rb") as f:
            return f.read()


def make_pdf_layer(
    layer_id: str,
    url: str,
    page: int = 0,
    x: int = 0,
    y: int = 0,
    width: int = 900,
    opacity: float = 1.0,
    ttl: float = 0.0,
    auth_header: str | None = None,
    bg_color: tuple = (255, 255, 255, 230),
) -> Layer:
    """
    Download a PDF and render page `page` (0-indexed) as a Layer.

    width: target render width in pixels; height is auto-calculated from aspect ratio.
    bg_color: RGBA background behind the PDF page (default: semi-transparent white).
    """
    pygame.init()

    pdf_bytes = _fetch_pdf_bytes(url, auth_header)
    doc = pdfium.PdfDocument(pdf_bytes)

    page_count = len(doc)
    page_idx = max(0, min(page, page_count - 1))
    pdf_page = doc[page_idx]

    page_w, page_h = pdf_page.get_size()
    scale = width / page_w
    render_h = int(page_h * scale)

    bitmap = pdf_page.render(scale=scale, rotation=0)
    pil_img = bitmap.to_pil().convert("RGBA")

    # Composite page onto bg
    bg_surf = PILImage.new("RGBA", pil_img.size, bg_color)
    bg_surf.paste(pil_img, (0, 0), pil_img)

    raw = bg_surf.tobytes()
    surf = pygame.image.frombytes(raw, bg_surf.size, "RGBA")

    log.info("PDF layer '%s': %s page %d/%d rendered at %dx%d",
             layer_id, url, page_idx + 1, page_count, surf.get_width(), surf.get_height())

    return Layer(
        layer_id=layer_id,
        surface=surf,
        x=x,
        y=y,
        opacity=opacity,
        ttl=ttl,
    )
