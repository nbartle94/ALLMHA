"""
overlay/layers/camera_layer.py — RTSP/MJPEG camera feed as a semi-transparent PiP layer.

Uses PyAV (av) to decode the stream in a background thread.
Each decoded frame is placed into a queue; the render loop blits the latest frame.
"""

import logging
import queue
import threading
from typing import Optional

import av
import pygame
from PIL import Image as PILImage

from overlay.engine import Layer, LayerManager

log = logging.getLogger(__name__)


class CameraStream:
    """
    Background thread that reads an RTSP/MJPEG stream and pushes
    decoded frames (as PIL Images) into a queue for the render loop.
    """

    def __init__(self, url: str, width: int, height: int):
        self.url = url
        self.width = width
        self.height = height
        self._frame_queue: queue.Queue = queue.Queue(maxsize=2)
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._decode_loop, daemon=True)

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        self._thread.join(timeout=3)

    def latest_frame(self) -> Optional[pygame.Surface]:
        try:
            return self._frame_queue.get_nowait()
        except queue.Empty:
            return None

    def _decode_loop(self):
        try:
            container = av.open(self.url, options={
                "rtsp_transport": "tcp",
                "stimeout": "5000000",
            })
            video_stream = next(s for s in container.streams if s.type == "video")
            video_stream.thread_type = "AUTO"

            for packet in container.demux(video_stream):
                if self._stop_event.is_set():
                    break
                for frame in packet.decode():
                    if self._stop_event.is_set():
                        break
                    img = frame.to_image().convert("RGBA").resize(
                        (self.width, self.height), PILImage.BILINEAR
                    )
                    raw = img.tobytes()
                    surf = pygame.image.frombytes(raw, img.size, "RGBA")
                    # Replace old frame with new (non-blocking)
                    try:
                        self._frame_queue.get_nowait()
                    except queue.Empty:
                        pass
                    self._frame_queue.put(surf)

            container.close()
        except Exception as e:
            if not self._stop_event.is_set():
                log.error("Camera stream error (%s): %s", self.url, e)


# Registry of active camera streams keyed by layer_id
_active_streams: dict[str, CameraStream] = {}


class LiveCameraLayer(Layer):
    """A Layer that updates its surface each frame from a CameraStream."""

    def __init__(self, layer_id: str, stream: CameraStream, **kwargs):
        super().__init__(layer_id=layer_id, **kwargs)
        self.stream = stream
        # Placeholder surface until first frame arrives
        placeholder = pygame.Surface((stream.width, stream.height), pygame.SRCALPHA)
        placeholder.fill((20, 20, 20, 180))
        self.surface = placeholder

    def blit_to(self, target: pygame.Surface):
        # Pull latest frame if available
        new_frame = self.stream.latest_frame()
        if new_frame is not None:
            self.surface = new_frame
        super().blit_to(target)


def make_camera_layer(
    manager: LayerManager,
    layer_id: str,
    rtsp_url: str,
    x: int = 0,
    y: int = 0,
    width: int = 480,
    height: int = 270,
    opacity: float = 0.85,
    ttl: float = 0.0,
) -> LiveCameraLayer:
    """
    Start a camera stream and add a LiveCameraLayer to the manager.
    Returns the layer object.
    """
    # Stop any existing stream for this layer_id
    stop_camera_layer(layer_id)

    stream = CameraStream(rtsp_url, width, height)
    stream.start()
    _active_streams[layer_id] = stream

    layer = LiveCameraLayer(
        layer_id=layer_id,
        stream=stream,
        x=x,
        y=y,
        opacity=opacity,
        ttl=ttl,
    )
    manager.put(layer)
    log.info("Camera PiP layer '%s' started: %s @ %dx%d", layer_id, rtsp_url, width, height)
    return layer


def stop_camera_layer(layer_id: str):
    stream = _active_streams.pop(layer_id, None)
    if stream:
        stream.stop()
        log.info("Camera PiP layer '%s' stopped", layer_id)
