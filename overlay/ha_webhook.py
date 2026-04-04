"""
overlay/ha_webhook.py — Home Assistant webhook handler for the overlay.

HA automations POST to /overlay/ha-webhook with a JSON payload describing the event.
This module translates those events into overlay commands.

Register in HA as a webhook trigger pointing to:
    http://<pi-ip>:7777/overlay/ha-webhook

Example HA automation payload:
    {
        "event": "doorbell",
        "camera_url": "rtsp://192.168.1.50/stream",
        "message": "Someone at the front door"
    }

Supported event types:
    doorbell          — PiP camera + alert text for 30s
    motion            — alert text (+ optional camera PiP) for 15s
    alert             — generic alert text
    media_playing     — show what's playing on another device
    person_home       — "Welcome home, <name>" overlay
    person_away       — dismissal confirmation overlay
    whiteboard_on     — activate whiteboard mode
    whiteboard_off    — deactivate whiteboard mode
    clear             — clear all layers
    custom            — raw overlay commands passed through directly
"""

import logging
from typing import Optional

from fastapi import APIRouter, Request, HTTPException

log = logging.getLogger(__name__)

router = APIRouter()

# Import engine reference — resolved at runtime to avoid circular import
def _get_engine():
    from overlay.server import _engine
    if _engine is None:
        raise HTTPException(status_code=503, detail="Overlay engine not running")
    return _engine


# ---------------------------------------------------------------------------
# Webhook endpoint (mounted on the main FastAPI app in server.py)
# ---------------------------------------------------------------------------

@router.post("/overlay/ha-webhook", summary="Home Assistant event webhook")
async def ha_webhook(request: Request):
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    event = payload.get("event", "").lower()
    log.info("HA webhook received: event=%s", event)

    engine = _get_engine()

    if event == "doorbell":
        _handle_doorbell(engine, payload)

    elif event == "motion":
        _handle_motion(engine, payload)

    elif event == "alert":
        _handle_alert(engine, payload)

    elif event == "media_playing":
        _handle_media_playing(engine, payload)

    elif event == "person_home":
        _handle_person_home(engine, payload)

    elif event == "person_away":
        _handle_person_away(engine, payload)

    elif event in ("whiteboard_on", "whiteboard"):
        engine.submit(lambda: engine.set_whiteboard_mode(True))

    elif event == "whiteboard_off":
        engine.submit(lambda: engine.set_whiteboard_mode(False))

    elif event == "clear":
        engine.submit(lambda: engine.layers.clear())

    elif event == "custom":
        _handle_custom(engine, payload)

    else:
        log.warning("Unknown HA event type: %s", event)
        return {"status": "ignored", "event": event}

    return {"status": "ok", "event": event}


# ---------------------------------------------------------------------------
# Event handlers
# ---------------------------------------------------------------------------

def _handle_doorbell(engine, payload: dict):
    from overlay.layers.text_layer import make_text_layer
    from overlay.layers.camera_layer import make_camera_layer

    message = payload.get("message", "Doorbell — someone at the door")
    camera_url = payload.get("camera_url")

    def _cmd():
        # Alert text — top-right, 30s auto-expire
        alert_layer = make_text_layer(
            layer_id="ha_doorbell_alert",
            text=f"🔔 {message}",
            x=1400, y=40,
            font_size=40,
            color="white",
            bg_color="#c0392b",
            opacity=1.0,
            ttl=30.0,
        )
        engine.layers.put(alert_layer)

        # Camera PiP — bottom-right, 30s auto-expire
        if camera_url:
            make_camera_layer(
                manager=engine.layers,
                layer_id="ha_doorbell_cam",
                rtsp_url=camera_url,
                x=1430, y=730,
                width=480, height=270,
                opacity=0.9,
                ttl=30.0,
            )

    engine.submit(_cmd)


def _handle_motion(engine, payload: dict):
    from overlay.layers.text_layer import make_text_layer
    from overlay.layers.camera_layer import make_camera_layer

    area = payload.get("area", "Unknown area")
    camera_url = payload.get("camera_url")
    ttl = float(payload.get("ttl", 15.0))

    def _cmd():
        layer = make_text_layer(
            layer_id="ha_motion_alert",
            text=f"Motion detected: {area}",
            x=50, y=40,
            font_size=34,
            color="white",
            bg_color="#e67e22",
            opacity=0.95,
            ttl=ttl,
        )
        engine.layers.put(layer)
        if camera_url:
            make_camera_layer(
                manager=engine.layers,
                layer_id="ha_motion_cam",
                rtsp_url=camera_url,
                x=10, y=730,
                width=480, height=270,
                opacity=0.85,
                ttl=ttl,
            )

    engine.submit(_cmd)


def _handle_alert(engine, payload: dict):
    from overlay.layers.text_layer import make_text_layer

    message = payload.get("message", "Alert")
    color = payload.get("color", "white")
    bg_color = payload.get("bg_color", "#8e44ad")
    x = int(payload.get("x", 50))
    y = int(payload.get("y", 40))
    ttl = float(payload.get("ttl", 10.0))
    layer_id = payload.get("layer_id", "ha_alert")

    def _cmd():
        layer = make_text_layer(
            layer_id=layer_id,
            text=message,
            x=x, y=y,
            font_size=38,
            color=color,
            bg_color=bg_color,
            opacity=1.0,
            ttl=ttl,
        )
        engine.layers.put(layer)

    engine.submit(_cmd)


def _handle_media_playing(engine, payload: dict):
    from overlay.layers.text_layer import make_text_layer

    title = payload.get("title", "Unknown")
    artist = payload.get("artist", "")
    device = payload.get("device", "")
    text = f"Now playing: {title}"
    if artist:
        text += f"\n{artist}"
    if device:
        text += f"\n— {device}"

    def _cmd():
        layer = make_text_layer(
            layer_id="ha_media_playing",
            text=text,
            x=50, y=SCREEN_H - 150 if (SCREEN_H := 1080) else 930,
            font_size=30,
            color="white",
            bg_color="#1a1a2e",
            opacity=0.85,
            ttl=10.0,
        )
        engine.layers.put(layer)

    engine.submit(_cmd)


def _handle_person_home(engine, payload: dict):
    from overlay.layers.text_layer import make_text_layer

    name = payload.get("name", "Someone")

    def _cmd():
        layer = make_text_layer(
            layer_id="ha_person_home",
            text=f"Welcome home, {name}!",
            x=600, y=900,
            font_size=42,
            color="white",
            bg_color="#27ae60",
            opacity=1.0,
            ttl=8.0,
        )
        engine.layers.put(layer)

    engine.submit(_cmd)


def _handle_person_away(engine, payload: dict):
    from overlay.layers.text_layer import make_text_layer

    name = payload.get("name", "Someone")

    def _cmd():
        layer = make_text_layer(
            layer_id="ha_person_away",
            text=f"{name} has left home",
            x=600, y=900,
            font_size=38,
            color="white",
            bg_color="#2c3e50",
            opacity=0.9,
            ttl=6.0,
        )
        engine.layers.put(layer)

    engine.submit(_cmd)


def _handle_custom(engine, payload: dict):
    """
    Pass-through for custom overlay commands in the payload.
    Payload format:
        {
            "event": "custom",
            "command": "text",
            "params": { ... TextRequest fields ... }
        }
    """
    command = payload.get("command", "")
    params = payload.get("params", {})

    if command == "text":
        from overlay.layers.text_layer import make_text_layer
        def _cmd():
            layer = make_text_layer(layer_id=params.get("layer_id", "custom"), **params)
            engine.layers.put(layer)
        engine.submit(_cmd)

    elif command == "clear_layer":
        lid = params.get("layer_id")
        if lid:
            engine.submit(lambda: engine.layers.remove(lid))

    elif command == "clear_all":
        engine.submit(lambda: engine.layers.clear())

    else:
        log.warning("Unknown custom command: %s", command)
