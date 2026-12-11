// Bolo Book Reader - desktop app (Windows / Mac)
const { app, BrowserWindow, shell, ipcMain } = require('electron');
const path = require('path');

// Official Microsoft Azure voices (Neerja, Prabhat, Swara, Madhur...) - made here, in the app
const azureTts = require('./azure-tts');
ipcMain.handle('bolo-tts', async (_e, req) => {
  try {
    const { text, voice, rate, pitch, style, key, region } = req || {};
    if (typeof text !== 'string' || !text.trim() || text.length > 5000) return { ok: false, error: 'bad text' };
    const buf = await azureTts.synth({ text, voice, rate, pitch, style, key, region });
    return { ok: true, data: buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength) };
  } catch (err) {
    return { ok: false, error: String(err && err.message || err) };
  }
});

function createWindow() {
  const win = new BrowserWindow({
    width: 1200,
    height: 860,
    minWidth: 380,
    minHeight: 500,
    title: 'Bolo Book Reader',
    icon: path.join(__dirname, 'build', 'icon.png'),
    backgroundColor: '#f6f0e4',
    autoHideMenuBar: true,
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      preload: path.join(__dirname, 'preload.js')
    }
  });

  win.loadFile(path.join(__dirname, 'app', 'index.html'));

  // Links open in the normal web browser, not inside the app
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:/i.test(url)) shell.openExternal(url);
    return { action: 'deny' };
  });
  win.webContents.on('will-navigate', (e, url) => {
    if (!url.startsWith('file:')) { e.preventDefault(); shell.openExternal(url); }
  });
}

app.whenReady().then(() => {
  createWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
