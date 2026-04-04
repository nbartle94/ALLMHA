"""
overlay/server.py — OpenClaw Display REST API (FastAPI, port 7777)

Receives commands from the AI bridge (main.py), Home Assistant webhooks,
and any other client on the local network.

The FastAPI app runs in the main thread via uvicorn; the pygame engine runs in
a background thread. Commands are submitted to engine.command_queue so the
render loop picks them up before the next frame.

Start with:
    python -m overlay.server
or via the systemd overlay.service unit.
"""

import logging
import os
import threading
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from overlay.engine import OverlayEngine
from overlay.ha_webhook import router as ha_router

log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# Global engine — started in lifespan
_engine: OverlayEngine | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _engine
    _engine = OverlayEngine()
    t = threading.Thread(target=_engine.run, daemon=True, name="overlay-render")
    t.start()
    log.info("Overlay render thread started")
    yield
    if _engine:
        _engine.stop()
    log.info("Overlay engine stopped")


app = FastAPI(
    title="OpenClaw Display API",
    description="Control the transparent overlay on top of Kodi. Used by the AI and Home Assistant.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(ha_router)


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class TextRequest(BaseModel):
    text: str
    x: int = 50
    y: int = 50
    font_size: int = 36
    color: str = "white"
    bg_color: Optional[str] = "rgba(0,0,0,0.6)"
    bold: bool = False
    max_width: int = 900
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)
    ttl: float = Field(default=0.0, description="Auto-remove after N seconds (0 = permanent)")
    layer_id: str = "text_default"


class ShapeRequest(BaseModel):
    shape_type: str = Field(..., description="rect | circle | ellipse | line | arrow")
    x: int
    y: int
    width: int = 100
    height: int = 100
    x2: Optional[int] = None
    y2: Optional[int] = None
    color: str = "white"
    thickness: int = 3
    fill: bool = False
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)


class ImageRequest(BaseModel):
    url: str
    x: int = 0
    y: int = 0
    width: Optional[int] = None
    height: Optional[int] = None
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)
    ttl: float = 0.0
    layer_id: str = "image_default"
    auth_header: Optional[str] = Field(default=None, description="Optional Authorization header e.g. 'Bearer <token>'")


class PdfRequest(BaseModel):
    url: str
    page: int = 0
    x: int = 0
    y: int = 0
    width: int = 900
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)
    ttl: float = 0.0
    layer_id: str = "pdf_default"
    auth_header: Optional[str] = None


class CameraRequest(BaseModel):
    url: str = Field(..., description="RTSP or MJPEG URL")
    x: int = 10
    y: int = 10
    width: int = 480
    height: int = 270
    opacity: float = Field(default=0.85, ge=0.0, le=1.0)
    ttl: float = 0.0
    layer_id: str = "camera_default"


class WhiteboardRequest(BaseModel):
    enabled: bool


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _require_engine() -> OverlayEngine:
    if _engine is None:
        raise HTTPException(status_code=503, detail="Overlay engine not running")
    return _engine


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/overlay/text", summary="Show text / alert on screen")
async def overlay_text(req: TextRequest):
    engine = _require_engine()
    from overlay.layers.text_layer import make_text_layer

    def _cmd():
        layer = make_text_layer(
            layer_id=req.layer_id,
            text=req.text,
            x=req.x,
            y=req.y,
            font_size=req.font_size,
            color=req.color,
            bg_color=req.bg_color if req.bg_color not in ("", "none", "null") else None,
            bold=req.bold,
            max_width=req.max_width,
            opacity=req.opacity,
            ttl=req.ttl,
        )
        engine.layers.put(layer)

    engine.submit(_cmd)
    return {"status": "ok", "layer_id": req.layer_id}


@app.post("/overlay/shape", summary="Draw a shape on the whiteboard canvas")
async def overlay_shape(req: ShapeRequest):
    engine = _require_engine()
    from overlay.layers.shape_layer import draw_shape

    def _cmd():
        draw_shape(
            manager=engine.layers,
            shape_type=req.shape_type,
            x=req.x,
            y=req.y,
            width=req.width,
            height=req.height,
            x2=req.x2,
            y2=req.y2,
            color=req.color,
            thickness=req.thickness,
            fill=req.fill,
            opacity=req.opacity,
        )

    engine.submit(_cmd)
    return {"status": "ok", "canvas_layer_id": "__whiteboard_canvas__"}


@app.post("/overlay/image", summary="Display an image (Immich, URL, local path)")
async def overlay_image(req: ImageRequest):
    engine = _require_engine()
    from overlay.layers.image_layer import make_image_layer

    def _cmd():
        try:
            layer = make_image_layer(
                layer_id=req.layer_id,
                url=req.url,
                x=req.x,
                y=req.y,
                width=req.width,
                height=req.height,
                opacity=req.opacity,
                ttl=req.ttl,
                auth_header=req.auth_header,
            )
            engine.layers.put(layer)
        except Exception as e:
            log.error("Image layer error: %s", e)

    engine.submit(_cmd)
    return {"status": "ok", "layer_id": req.layer_id}


@app.post("/overlay/pdf", summary="Render a PDF page from Nextcloud or Paperless")
async def overlay_pdf(req: PdfRequest):
    engine = _require_engine()
    from overlay.layers.pdf_layer import make_pdf_layer

    def _cmd():
        try:
            layer = make_pdf_layer(
                layer_id=req.layer_id,
                url=req.url,
                page=req.page,
                x=req.x,
                y=req.y,
                width=req.width,
                opacity=req.opacity,
                ttl=req.ttl,
                auth_header=req.auth_header,
            )
            engine.layers.put(layer)
        except Exception as e:
            log.error("PDF layer error: %s", e)

    engine.submit(_cmd)
    return {"status": "ok", "layer_id": req.layer_id}


@app.post("/overlay/camera", summary="Start a semi-transparent camera PiP feed")
async def overlay_camera(req: CameraRequest):
    engine = _require_engine()
    from overlay.layers.camera_layer import make_camera_layer

    def _cmd():
        make_camera_layer(
            manager=engine.layers,
            layer_id=req.layer_id,
            rtsp_url=req.url,
            x=req.x,
            y=req.y,
            width=req.width,
            height=req.height,
            opacity=req.opacity,
            ttl=req.ttl,
        )

    engine.submit(_cmd)
    return {"status": "ok", "layer_id": req.layer_id}


@app.post("/overlay/whiteboard", summary="Toggle whiteboard mode (dims Kodi, enables drawing canvas)")
async def overlay_whiteboard(req: WhiteboardRequest):
    engine = _require_engine()
    engine.submit(lambda: engine.set_whiteboard_mode(req.enabled))
    return {"status": "ok", "whiteboard": req.enabled}


@app.delete("/overlay/layer/{layer_id}", summary="Remove a specific layer")
async def delete_layer(layer_id: str):
    engine = _require_engine()
    from overlay.layers.camera_layer import stop_camera_layer
    stop_camera_layer(layer_id)  # no-op if not a camera layer
    engine.submit(lambda: engine.layers.remove(layer_id))
    return {"status": "ok", "removed": layer_id}


@app.delete("/overlay/all", summary="Clear all overlay layers")
async def clear_all():
    engine = _require_engine()
    from overlay.layers.camera_layer import stop_camera_layer, _active_streams
    from overlay.layers.shape_layer import clear_whiteboard

    def _cmd():
        for lid in list(_active_streams.keys()):
            stop_camera_layer(lid)
        engine.layers.clear()

    engine.submit(_cmd)
    return {"status": "ok"}


@app.get("/overlay/layers", summary="List all active layer IDs")
async def list_layers():
    engine = _require_engine()
    return {"layers": engine.layers.list_ids()}


@app.get("/health")
async def health():
    return {"status": "running", "engine": _engine is not None}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("OVERLAY_PORT", 7777))
    uvicorn.run("overlay.server:app", host="0.0.0.0", port=port, reload=False)
