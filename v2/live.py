"""The newest sampler preview frame, kept for the sidebar's Live tab.

The built-in preview socket messages go only to the browser that queued the prompt,
so a run started elsewhere or by a script shows nothing in another tab. This keeps one
JPEG in memory and hands it out on demand over HTTP instead.
"""
import io
import time

from aiohttp import web
from server import PromptServer

SIZE = 512
# off for now: the per-step thumbnail/JPEG encode costs a little in every generation
ENABLED = False
LATEST = {"time": 0.0, "jpeg": b""}
routes = PromptServer.instance.routes


def set_preview(image):
    image = image.copy()
    image.thumbnail((SIZE, SIZE))
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="JPEG", quality=85)
    LATEST["jpeg"] = buffer.getvalue()
    LATEST["time"] = time.time()


@routes.get("/promptforge/live")
async def live(request):
    if not LATEST["jpeg"]:
        return web.Response(status=204)
    return web.Response(body=LATEST["jpeg"], content_type="image/jpeg", headers={"Cache-Control": "no-store"})
