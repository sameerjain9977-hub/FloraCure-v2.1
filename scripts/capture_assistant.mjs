import { spawn } from 'child_process';
import http from 'http';
import fs from 'fs';

const CHROME_PATH = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const PORT = 9225;
const TOKEN = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI5NDBhYjFjMi0yZDg3LTRiOGYtYWFiZi00ODFhNWRhMWQ4ZDQiLCJyb2xlIjoidXNlciIsInR5cGUiOiJhY2Nlc3MiLCJpYXQiOjE3OTU0ODQ5NTAsImV4cCI6MTc5NTQ4Njc1MH0.r28DILCNq38Kc0R1bklPiuC6OtiAYNLjdvJME5jhj2M';

async function run() {
  const chrome = spawn(CHROME_PATH, [
    '--headless',
    '--disable-gpu',
    `--remote-debugging-port=${PORT}`,
    'about:blank',
  ]);

  await new Promise((r) => setTimeout(r, 1500));

  // Get WebSocket URL
  const versionResp = await new Promise((resolve, reject) => {
    http.get(`http://127.0.0.1:${PORT}/json/list`, (res) => {
      let data = '';
      res.on('data', (c) => (data += c));
      res.on('end', () => resolve(JSON.parse(data)));
    }).on('error', reject);
  });

  const wsUrl = versionResp[0].webSocketDebuggerUrl;
  const ws = new WebSocket(wsUrl);

  await new Promise((resolve) => {
    ws.onopen = resolve;
  });

  let id = 1;
  const send = (method, params = {}) =>
    new Promise((resolve) => {
      const msgId = id++;
      const handler = (evt) => {
        const msg = JSON.parse(evt.data);
        if (msg.id === msgId) {
          ws.removeEventListener('message', handler);
          resolve(msg.result);
        }
      };
      ws.addEventListener('message', handler);
      ws.send(JSON.stringify({ id: msgId, method, params }));
    });

  await send('Page.enable');
  await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', {
    width: 1280,
    height: 850,
    deviceScaleFactor: 1,
    mobile: false,
  });

  // 1. Navigate to root to set localStorage
  console.log('Navigating to root to authenticate...');
  await send('Page.navigate', { url: 'http://127.0.0.1:5173/' });
  await new Promise((r) => setTimeout(r, 1200));

  // 2. Set auth tokens in localStorage
  console.log('Injecting auth token into localStorage...');
  await send('Runtime.evaluate', {
    expression: `
      localStorage.setItem('floracure_access_token', '${TOKEN}');
    `,
  });

  // 3. Navigate to /assistant
  console.log('Navigating to /assistant...');
  await send('Page.navigate', { url: 'http://127.0.0.1:5173/assistant' });
  await new Promise((r) => setTimeout(r, 2000));

  // 4. Click a suggested question pill
  console.log('Clicking suggested question...');
  await send('Runtime.evaluate', {
    expression: `
      (() => {
        const buttons = Array.from(document.querySelectorAll('button'));
        const qBtn = buttons.find(b => b.textContent.includes('What are the documented traditional uses'));
        if (qBtn) {
          qBtn.click();
        } else {
          // Fallback to any button in the suggested questions container
          const anyQ = buttons.find(b => b.textContent.includes('traditional uses and taxonomy'));
          if (anyQ) anyQ.click();
        }
      })()
    `,
  });

  // Wait for the botanical response to render
  console.log('Waiting for response...');
  await new Promise((r) => setTimeout(r, 4000));

  // 5. Capture Desktop Screenshot (Clean conversation view with no drawer)
  console.log('Capturing desktop_assistant.png...');
  const desktopScreenshot = await send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(
    '/Users/sameerjain/Documents/floracure version-2.1/docs/screenshots/desktop_assistant.png',
    Buffer.from(desktopScreenshot.data, 'base64')
  );
  console.log('Saved desktop_assistant.png!');

  // 5b. Open Herb Drawer for drawer screenshot
  console.log('Opening herb drawer...');
  await send('Runtime.evaluate', {
    expression: `
      (() => {
        const btn = Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('View Tulsi Profile') || b.textContent.includes('Profile'));
        if (btn) btn.click();
      })()
    `,
  });
  await new Promise((r) => setTimeout(r, 1500));
  const drawerScreenshot = await send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(
    '/Users/sameerjain/Documents/floracure version-2.1/docs/screenshots/desktop_assistant_drawer.png',
    Buffer.from(drawerScreenshot.data, 'base64')
  );
  console.log('Saved desktop_assistant_drawer.png!');

  // Close drawer before mobile capture
  await send('Runtime.evaluate', {
    expression: `
      (() => {
        const closeBtn = Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Close Profile') || b.getAttribute('aria-label') === 'Close');
        if (closeBtn) closeBtn.click();
      })()
    `,
  });
  await new Promise((r) => setTimeout(r, 1000));

  // 6. Mobile Emulation & Capture
  console.log('Switching to mobile viewport...');
  await send('Emulation.setDeviceMetricsOverride', {
    width: 375,
    height: 812,
    deviceScaleFactor: 2,
    mobile: true,
  });

  // Toggle mobile sidebar so chat messages are prominently shown
  await send('Runtime.evaluate', {
    expression: `
      (() => {
        const toggleBtn = document.querySelector('button[title="Toggle Consultations"]');
        if (toggleBtn) toggleBtn.click();
      })()
    `,
  });
  await new Promise((r) => setTimeout(r, 1200));

  const mobileScreenshot = await send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(
    '/Users/sameerjain/Documents/floracure version-2.1/docs/screenshots/mobile_assistant.png',
    Buffer.from(mobileScreenshot.data, 'base64')
  );
  console.log('Saved mobile_assistant.png!');

  ws.close();
  chrome.kill();
  process.exit(0);
}

run().catch((e) => {
  console.error(e);
  process.exit(1);
});
