// Safe bridge: lets the reader page use the app's natural voices.
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('boloNative', {
  tts: (req) => ipcRenderer.invoke('bolo-tts', req)
});
