import asyncio
import base64
import json
import os
import subprocess
import time
import urllib.request
import websockets

CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 9227
BASE_URL = "http://127.0.0.1:5173"
SCREENSHOTS_DIR = os.path.abspath("docs/screenshots/phase7")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

from backend.app.core.security import create_access_token
from backend.app.database.session import SessionLocal
from backend.app.models.user import User

db = SessionLocal()
admin = db.query(User).filter(User.role == "admin").first()
user = db.query(User).filter(User.role == "user").first()
ADMIN_TOKEN = create_access_token(str(admin.id), role=admin.role)
USER_TOKEN = create_access_token(str(user.id), role=user.role)
db.close()


async def capture():
    chrome = subprocess.Popen([
        CHROME_PATH,
        "--headless",
        "--disable-gpu",
        "--user-data-dir=/tmp/chrome-phase7-test",
        f"--remote-debugging-port={PORT}",
        "about:blank",
    ])
    await asyncio.sleep(2)

    try:
        req = urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list")
        targets = json.loads(req.read().decode())
        ws_url = targets[0]["webSocketDebuggerUrl"]

        async with websockets.connect(ws_url, max_size=25 * 1024 * 1024) as ws:
            msg_id = 1

            async def send(method, params=None):
                nonlocal msg_id
                cid = msg_id
                msg_id += 1
                payload = {"id": cid, "method": method}
                if params:
                    payload["params"] = params
                await ws.send(json.dumps(payload))
                while True:
                    resp = json.loads(await ws.recv())
                    if resp.get("id") == cid:
                        return resp.get("result", {})

            await send("Page.enable")
            await send("DOM.enable")

            # Setup auth token for user
            async def set_auth(token):
                await send("Runtime.evaluate", {
                    "expression": f"localStorage.setItem('floracure_access_token', '{token}');"
                })

            # Viewport setter
            async def set_viewport(w, h, mobile=False):
                await send("Emulation.setDeviceMetricsOverride", {
                    "width": w,
                    "height": h,
                    "deviceScaleFactor": 2,
                    "mobile": mobile,
                })

            async def capture_page(url, filename, wait_sec=2.0):
                print(f"Capturing {filename} ({url})...")
                await send("Page.navigate", {"url": f"{BASE_URL}{url}"})
                await asyncio.sleep(wait_sec)
                shot = await send("Page.captureScreenshot", {"format": "png"})
                with open(os.path.join(SCREENSHOTS_DIR, filename), "wb") as f:
                    f.write(base64.b64decode(shot["data"]))

            # ---------------------------------------------------------------
            # 1. Desktop Layouts (1440 x 900)
            # ---------------------------------------------------------------
            await set_viewport(1440, 900, mobile=False)
            await set_auth(USER_TOKEN)

            await capture_page("/", "desktop_dashboard.png", wait_sec=2.0)
            await capture_page("/identify", "desktop_identify.png", wait_sec=2.0)
            await capture_page("/herbs", "desktop_herbs.png", wait_sec=2.0)
            await capture_page("/assistant", "desktop_assistant.png", wait_sec=2.0)
            await capture_page("/settings", "desktop_settings.png", wait_sec=2.0)

            # ---------------------------------------------------------------
            # 2. Tablet Layouts (768 x 1024)
            # ---------------------------------------------------------------
            await set_viewport(768, 1024, mobile=True)
            await capture_page("/garden", "tablet_garden.png", wait_sec=2.0)
            await capture_page("/herbs", "tablet_herbs.png", wait_sec=2.0)

            # ---------------------------------------------------------------
            # 3. Mobile Layouts (375 x 812)
            # ---------------------------------------------------------------
            await set_viewport(375, 812, mobile=True)
            await capture_page("/disease-guidance", "mobile_disease_guidance.png", wait_sec=2.0)
            await capture_page("/", "mobile_dashboard.png", wait_sec=2.0)
            await capture_page("/identify", "mobile_identify.png", wait_sec=2.0)

            print("All responsive Phase 7 screenshots captured successfully!")

    finally:
        chrome.kill()


if __name__ == "__main__":
    asyncio.run(capture())
