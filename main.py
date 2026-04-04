# main.py
# AI bridge: OpenAI-compatible proxy that connects Home Assistant to AnythingLLM.
# Extended with OVERLAY_TOOLS so the AI can control the OpenClaw display overlay.

import os
import json
import httpx
from flask import Flask, request, jsonify

app = Flask(__name__)

# --- Environment Variables ---
ANYTHINGLLM_API_KEY = os.environ.get("ANYTHINGLLM_API_KEY")
ANYTHINGLLM_URL = os.environ.get("ANYTHINGLLM_URL")
HA_API_URL = os.environ.get("HA_API_URL")
HA_ACCESS_TOKEN = os.environ.get("HA_ACCESS_TOKEN")

# Overlay service URL (runs on the same Pi, port 7777)
OVERLAY_URL = os.environ.get("OVERLAY_URL", "http://localhost:7777")

# --- Home Assistant Tools ---
HA_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "turn_on_light",
            "description": "Turns on a specific light in Home Assistant.",
            "parameters": {
                "type": "object",
                "properties": {
                    "entity_id": {
                        "type": "string",
                        "description": "The entity ID of the light to turn on (e.g., light.kitchen_lights)."
                    }
                },
                "required": ["entity_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "turn_off_light",
            "description": "Turns off a specific light in Home Assistant.",
            "parameters": {
                "type": "object",
                "properties": {
                    "entity_id": {
                        "type": "string",
                        "description": "The entity ID of the light to turn off (e.g., light.kitchen_lights)."
                    }
                },
                "required": ["entity_id"]
            }
        }
    },
]

# --- OpenClaw Overlay Tools ---
OVERLAY_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "overlay_show_text",
            "description": (
                "Display text or an alert on the TV screen overlay above Kodi. "
                "Use for notifications, brainstorming notes, captions, or any on-screen message. "
                "Set ttl to auto-remove after N seconds (0 = permanent)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "The text to display. Use \\n for new lines."},
                    "x": {"type": "integer", "description": "Horizontal position in pixels from left (default 50)."},
                    "y": {"type": "integer", "description": "Vertical position in pixels from top (default 50)."},
                    "font_size": {"type": "integer", "description": "Font size in points (default 36)."},
                    "color": {"type": "string", "description": "Text color: 'white', 'red', 'yellow', '#RRGGBB', etc."},
                    "bg_color": {"type": "string", "description": "Background color behind text (optional). e.g. '#1a1a2e'."},
                    "bold": {"type": "boolean", "description": "Bold text (default false)."},
                    "opacity": {"type": "number", "description": "0.0 (invisible) to 1.0 (fully opaque). Default 1.0."},
                    "ttl": {"type": "number", "description": "Seconds until auto-removal (0 = permanent)."},
                    "layer_id": {"type": "string", "description": "Unique ID for this layer (to update/remove later)."}
                },
                "required": ["text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "overlay_draw_shape",
            "description": (
                "Draw a shape on the whiteboard canvas over the TV. "
                "All shapes share the same whiteboard canvas layer ('__whiteboard_canvas__'). "
                "Useful for diagrams, brainstorming, annotating what's on screen. "
                "shape_type: rect | circle | ellipse | line | arrow"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "shape_type": {"type": "string", "enum": ["rect", "circle", "ellipse", "line", "arrow"]},
                    "x": {"type": "integer", "description": "Starting X coordinate."},
                    "y": {"type": "integer", "description": "Starting Y coordinate."},
                    "width": {"type": "integer", "description": "Width (or radius for circle, or x2 for line)."},
                    "height": {"type": "integer", "description": "Height (ignored for circle/line)."},
                    "x2": {"type": "integer", "description": "End X for line/arrow (optional)."},
                    "y2": {"type": "integer", "description": "End Y for line/arrow (optional)."},
                    "color": {"type": "string", "description": "Color name or hex."},
                    "thickness": {"type": "integer", "description": "Line thickness in pixels (default 3)."},
                    "fill": {"type": "boolean", "description": "Fill the shape (default false = outline only)."},
                    "opacity": {"type": "number", "description": "Canvas opacity 0.0–1.0."}
                },
                "required": ["shape_type", "x", "y"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "overlay_show_image",
            "description": (
                "Display an image on the TV overlay. Use for Immich photos, screenshots, or any image URL. "
                "For Immich, use the share link URL. "
                "For authenticated endpoints, pass the auth_header."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "Image URL (https) or local path."},
                    "x": {"type": "integer"},
                    "y": {"type": "integer"},
                    "width": {"type": "integer", "description": "Max width to resize to (optional)."},
                    "height": {"type": "integer", "description": "Max height to resize to (optional)."},
                    "opacity": {"type": "number", "description": "0.0–1.0 opacity."},
                    "ttl": {"type": "number", "description": "Seconds until auto-removal (0 = permanent)."},
                    "layer_id": {"type": "string"},
                    "auth_header": {"type": "string", "description": "Optional Authorization header e.g. 'Bearer <token>'."}
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "overlay_show_pdf",
            "description": (
                "Render a PDF page on the TV from a Nextcloud or Paperless-ngx URL. "
                "Shows the document over the playing media. "
                "Use auth_header for protected documents."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "URL to the PDF document."},
                    "page": {"type": "integer", "description": "Page number (0-indexed, default 0)."},
                    "x": {"type": "integer"},
                    "y": {"type": "integer"},
                    "width": {"type": "integer", "description": "Render width in pixels (default 900)."},
                    "opacity": {"type": "number", "description": "0.0–1.0."},
                    "ttl": {"type": "number"},
                    "layer_id": {"type": "string"},
                    "auth_header": {"type": "string"}
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "overlay_show_camera",
            "description": (
                "Show a live semi-transparent camera feed as a picture-in-picture on the TV. "
                "Supports RTSP and MJPEG streams. "
                "Place in a corner for doorbell/security monitoring while watching media."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "RTSP or MJPEG stream URL."},
                    "x": {"type": "integer", "description": "X position (default 10)."},
                    "y": {"type": "integer", "description": "Y position (default 10)."},
                    "width": {"type": "integer", "description": "PiP width in pixels (default 480)."},
                    "height": {"type": "integer", "description": "PiP height in pixels (default 270)."},
                    "opacity": {"type": "number", "description": "0.0–1.0 (default 0.85)."},
                    "ttl": {"type": "number", "description": "Seconds until auto-removal (0 = permanent)."},
                    "layer_id": {"type": "string"}
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "overlay_set_whiteboard",
            "description": (
                "Toggle whiteboard mode on the TV screen. "
                "When enabled, dims the Kodi media content and activates a full-screen drawing canvas. "
                "Use this before drawing shapes/text for brainstorming sessions. "
                "Disable to return to normal media viewing."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "enabled": {"type": "boolean", "description": "true = activate whiteboard, false = deactivate."}
                },
                "required": ["enabled"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "overlay_clear_layer",
            "description": "Remove a specific overlay layer by its layer_id.",
            "parameters": {
                "type": "object",
                "properties": {
                    "layer_id": {"type": "string", "description": "The layer ID to remove."}
                },
                "required": ["layer_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "overlay_clear_all",
            "description": "Clear all overlay layers and camera feeds. Returns the screen to Kodi only.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "overlay_list_layers",
            "description": "List all currently active overlay layer IDs.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
]

ALL_TOOLS = HA_TOOLS + OVERLAY_TOOLS


# --- Overlay tool dispatcher ---
async def _dispatch_overlay_tool(function_name: str, arguments: dict) -> str:
    """Route overlay_* tool calls to the overlay service (localhost:7777)."""
    mapping = {
        "overlay_show_text":    ("POST", "/overlay/text"),
        "overlay_draw_shape":   ("POST", "/overlay/shape"),
        "overlay_show_image":   ("POST", "/overlay/image"),
        "overlay_show_pdf":     ("POST", "/overlay/pdf"),
        "overlay_show_camera":  ("POST", "/overlay/camera"),
        "overlay_set_whiteboard": ("POST", "/overlay/whiteboard"),
        "overlay_clear_all":    ("DELETE", "/overlay/all"),
        "overlay_list_layers":  ("GET", "/overlay/layers"),
    }

    if function_name == "overlay_clear_layer":
        layer_id = arguments.get("layer_id", "")
        async with httpx.AsyncClient() as client:
            resp = await client.delete(f"{OVERLAY_URL}/overlay/layer/{layer_id}", timeout=5)
        return resp.text

    if function_name not in mapping:
        return f"Unknown overlay function: {function_name}"

    method, path = mapping[function_name]
    url = f"{OVERLAY_URL}{path}"

    async with httpx.AsyncClient() as client:
        if method == "POST":
            resp = await client.post(url, json=arguments, timeout=10)
        elif method == "DELETE":
            resp = await client.delete(url, timeout=5)
        else:
            resp = await client.get(url, timeout=5)

    return resp.text


# --- Flask Endpoint ---
@app.route("/v1/chat/completions", methods=["POST"])
async def process_chat_completion():
    """Handles an OpenAI-compatible chat completion request from Home Assistant."""
    try:
        print(f"ANYTHINGLLM_API_KEY: {ANYTHINGLLM_API_KEY}")
        print(f"ANYTHINGLLM_URL: {ANYTHINGLLM_URL}")
        print(f"HA_API_URL: {HA_API_URL}")
        print(f"HA_ACCESS_TOKEN: {HA_ACCESS_TOKEN}")

        try:
            data = request.json
        except Exception as e:
            print(f"Error parsing JSON from request: {e}")
            return jsonify({"error": "Invalid JSON in request"}), 400

        user_messages = [msg for msg in data.get("messages", []) if msg["role"] == "user"]
        user_input = user_messages[-1]["content"] if user_messages else ""
        if not user_input:
            print("Error: No user message found in request.")
            return jsonify({"error": "No user message found"}), 400

        # --- Forward to AnythingLLM ---
        anythingllm_payload = {
            "model": "deepseek/deepseek-v3-0324:free",
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a helpful Home Assistant and smart TV control agent. "
                        "You control smart home devices AND the OpenClaw display overlay on the TV. "
                        "The overlay sits transparently above Kodi media playback. "
                        "Use overlay tools to: show alerts, display PDFs and images, show camera PiP feeds, "
                        "draw on a whiteboard canvas for brainstorming, and annotate what's on screen. "
                        "Use HA tools to control lights and other devices. "
                        "If the user's request can be fulfilled by a tool, use the tool. "
                        "Do not narrate your tool calls — just call them."
                    )
                },
                {"role": "user", "content": user_input},
            ],
            "tools": ALL_TOOLS,
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {ANYTHINGLLM_API_KEY}"
        }

        print(f"Sending payload to AnythingLLM: {anythingllm_payload}")

        async with httpx.AsyncClient() as client:
            anythingllm_response = await client.post(
                f"{ANYTHINGLLM_URL}/v1/workspace/dnu/chat",
                headers=headers,
                json=anythingllm_payload,
                timeout=30,
            )
            anythingllm_response.raise_for_status()
            llm_response_data = anythingllm_response.json()

        # --- Process AnythingLLM's Response ---
        message = llm_response_data["choices"][0]["message"]

        if message.get("tool_calls"):
            tool_call = message["tool_calls"][0]["function"]
            function_name = tool_call["name"]

            try:
                arguments = json.loads(tool_call["arguments"])
            except Exception:
                arguments = tool_call.get("arguments", {})

            print(f"Tool call: {function_name}({arguments})")

            # --- Route to overlay service or Home Assistant ---
            if function_name.startswith("overlay_"):
                result = await _dispatch_overlay_tool(function_name, arguments)
                print(f"Overlay response: {result}")
                reply_text = "Done."

            else:
                # Home Assistant service call (existing logic)
                domain, service_name = function_name.split("_", 1)
                ha_service_url = f"{HA_API_URL}/services/{domain}/{service_name}"
                ha_headers = {
                    "Authorization": f"Bearer {HA_ACCESS_TOKEN}",
                    "Content-Type": "application/json",
                }
                print(f"Calling HA service: {ha_service_url} with data: {arguments}")
                async with httpx.AsyncClient() as client:
                    ha_response = await client.post(
                        ha_service_url,
                        headers=ha_headers,
                        json=arguments,
                        timeout=10,
                    )
                    ha_response.raise_for_status()
                reply_text = "Done."

            return jsonify({
                "id": "replit-proxy-completion",
                "choices": [{"finish_reason": "stop", "index": 0,
                             "message": {"role": "assistant", "content": reply_text}}],
            })

        text_response = message.get("content", "I am not sure how to respond to that.")
        return jsonify({
            "id": "replit-proxy-completion",
            "choices": [{"finish_reason": "stop", "index": 0,
                         "message": {"role": "assistant", "content": text_response}}],
        })

    except Exception as e:
        print(f"An error occurred: {e}")
        return jsonify({"error": f"An internal server error occurred: {e}"}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
