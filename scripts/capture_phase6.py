import asyncio
import json
import os
import subprocess
import time
import urllib.request
import websockets

CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 9226
BASE_URL = "http://127.0.0.1:5173"
SCREENSHOTS_DIR = os.path.abspath("docs/screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

# Generate tokens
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
    # Launch Chrome
    chrome = subprocess.Popen([
        CHROME_PATH,
        "--headless",
        "--disable-gpu",
        "--user-data-dir=/tmp/chrome-phase6-test",
        f"--remote-debugging-port={PORT}",
        "about:blank",
    ])
    await asyncio.sleep(2)

    try:
        # Get WS URL
        req = urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list")
        targets = json.loads(req.read().decode())
        ws_url = targets[0]["webSocketDebuggerUrl"]

        async with websockets.connect(ws_url, max_size=20 * 1024 * 1024) as ws:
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

            # 1. Desktop Garden Screenshot
            print("Capturing Desktop Garden...")
            await send("Emulation.setDeviceMetricsOverride", {
                "width": 1440,
                "height": 900,
                "deviceScaleFactor": 2,
                "mobile": False,
            })
            await send("Page.navigate", {"url": f"{BASE_URL}/garden"})
            await asyncio.sleep(1)

            # Set user token in localStorage
            await send("Runtime.evaluate", {
                "expression": f"localStorage.setItem('floracure_access_token', '{USER_TOKEN}');"
            })
            await send("Page.navigate", {"url": f"{BASE_URL}/garden"})
            await asyncio.sleep(2.5)

            shot = await send("Page.captureScreenshot", {"format": "png"})
            import base64
            with open(os.path.join(SCREENSHOTS_DIR, "desktop_garden.png"), "wb") as f:
                f.write(base64.b64decode(shot["data"]))

            # 2. Desktop Disease Guidance Screenshot
            print("Capturing Disease Guidance...")
            await send("Page.navigate", {"url": f"{BASE_URL}/disease-guidance"})
            await asyncio.sleep(2)
            shot = await send("Page.captureScreenshot", {"format": "png"})
            with open(os.path.join(SCREENSHOTS_DIR, "desktop_disease_guidance.png"), "wb") as f:
                f.write(base64.b64decode(shot["data"]))

            # 3. Desktop Admin Panel Screenshot
            print("Capturing Admin Panel...")
            await send("Runtime.evaluate", {
                "expression": f"localStorage.setItem('floracure_access_token', '{ADMIN_TOKEN}');"
            })
            await send("Page.navigate", {"url": f"{BASE_URL}/admin"})
            await asyncio.sleep(2.5)
            shot = await send("Page.captureScreenshot", {"format": "png"})
            with open(os.path.join(SCREENSHOTS_DIR, "desktop_admin.png"), "wb") as f:
                f.write(base64.b64decode(shot["data"]))

            # 4. Desktop Profile Screenshot
            print("Capturing Profile Page...")
            await send("Page.navigate", {"url": f"{BASE_URL}/profile"})
            await asyncio.sleep(2)
            shot = await send("Page.captureScreenshot", {"format": "png"})
            with open(os.path.join(SCREENSHOTS_DIR, "desktop_profile.png"), "wb") as f:
                f.write(base64.b64decode(shot["data"]))

            # 5. Mobile Garden Screenshot
            print("Capturing Mobile Garden...")
            await send("Emulation.setDeviceMetricsOverride", {
                "width": 390,
                "height": 844,
                "deviceScaleFactor": 2,
                "mobile": True,
            })
            await send("Runtime.evaluate", {
                "expression": f"localStorage.setItem('floracure_access_token', '{USER_TOKEN}');"
            })
            await send("Page.navigate", {"url": f"{BASE_URL}/garden"})
            await asyncio.sleep(2)
            shot = await send("Page.captureScreenshot", {"format": "png"})
            with open(os.path.join(SCREENSHOTS_DIR, "mobile_garden.png"), "wb") as f:
                f.write(base64.b64decode(shot["data"]))

            print("Screenshots captured successfully!")

    finally:
        chrome.kill()


if __name__ == "__main__":
    asyncio.run(capture())
