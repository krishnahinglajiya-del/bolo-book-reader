// Free natural (neural) Microsoft voices - the same service the Edge browser's "Read aloud" uses.
// Returns MP3 audio (24 kHz mono) for a piece of text.
const crypto = require('crypto');
const WebSocket = require('ws');

const TRUSTED_CLIENT_TOKEN = '6A5AA1D4EAFF4E9FB37E23D68491D6F4';
const CHROMIUM_FULL_VERSION = '130.0.2849.68';
const CHROMIUM_MAJOR = CHROMIUM_FULL_VERSION.split('.')[0];
const BASE_URL = process.env.BOLO_TTS_URL ||
  'wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1';

const VOICES = {
  'en-IN-NeerjaNeural': 'en-IN',
  'en-IN-PrabhatNeural': 'en-IN',
  'en-IN-NeerjaExpressiveNeural': 'en-IN',
  'hi-IN-SwaraNeural': 'hi-IN',
  'hi-IN-MadhurNeural': 'hi-IN'
};

let clockSkew = 0; // seconds, corrected if the server says our clock is off

function secMsGec() {
  let ticks = Date.now() / 1000 + clockSkew + 11644473600; // seconds since 1601
  ticks -= ticks % 300;                                       // round down to 5 minutes
  ticks *= 1e7;                                               // to 100-nanosecond units
  return crypto.createHash('sha256')
    .update(`${ticks.toFixed(0)}${TRUSTED_CLIENT_TOKEN}`, 'ascii')
    .digest('hex').toUpperCase();
}

function stamp() {
  return new Date().toUTCString().replace('GMT', 'GMT+0000 (Coordinated Universal Time)');
}

function esc(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&apos;');
}

function longName(v) {
  // en-IN-NeerjaNeural -> Microsoft Server Speech Text to Speech Voice (en-IN, NeerjaNeural)
  const m = /^([a-z]{2}-[A-Z]{2})-(.+)$/.exec(v);
  return m ? `Microsoft Server Speech Text to Speech Voice (${m[1]}, ${m[2]})` : v;
}

function signed(v, unit) {
  const n = Math.round(Number(v) || 0);
  return (n >= 0 ? '+' : '') + n + unit;
}

function synthOnce({ text, voice, rate = 0, pitch = 0 }) {
  return new Promise((resolve, reject) => {
    if (!VOICES[voice]) return reject(new Error('Unknown voice ' + voice));
    const id = crypto.randomUUID().replace(/-/g, '');
    const url = `${BASE_URL}?TrustedClientToken=${TRUSTED_CLIENT_TOKEN}&ConnectionId=${id}` +
      `&Sec-MS-GEC=${secMsGec()}&Sec-MS-GEC-Version=1-${CHROMIUM_FULL_VERSION}`;
    const ws = new WebSocket(url, {
      headers: {
        'Pragma': 'no-cache',
        'Cache-Control': 'no-cache',
        'Origin': 'chrome-extension://jdiccldimpdaibmpdkjnbmckianbfold',
        'Accept-Encoding': 'gzip, deflate, br',
        'Accept-Language': 'en-US,en;q=0.9',
        'User-Agent': `Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) ` +
          `Chrome/${CHROMIUM_MAJOR}.0.0.0 Safari/537.36 Edg/${CHROMIUM_MAJOR}.0.0.0`
      },
      perMessageDeflate: false
    });
    const chunks = [];
    let done = false;
    const timer = setTimeout(() => finish(new Error('Voice service timed out')), 30000);

    function finish(err) {
      if (done) return;
      done = true;
      clearTimeout(timer);
      try { ws.close(); } catch (_) {}
      if (err) return reject(err);
      if (!chunks.length) return reject(new Error('No audio received'));
      resolve(Buffer.concat(chunks));
    }

    ws.on('unexpected-response', (_req, res) => {
      // 403 often means the computer clock is wrong: fix skew from the server's Date and retry once
      const d = Date.parse(res.headers && res.headers.date);
      if (res.statusCode === 403 && d) clockSkew = (d - Date.now()) / 1000;
      finish(new Error('Voice service refused the connection (' + res.statusCode + ')'));
    });
    ws.on('error', (e) => finish(e));
    ws.on('close', () => finish(chunks.length ? null : new Error('Connection closed early')));

    ws.on('open', () => {
      ws.send(`X-Timestamp:${stamp()}\r\nContent-Type:application/json; charset=utf-8\r\nPath:speech.config\r\n\r\n` +
        '{"context":{"synthesis":{"audio":{"metadataoptions":{"sentenceBoundaryEnabled":"false",' +
        '"wordBoundaryEnabled":"false"},"outputFormat":"audio-24khz-48kbitrate-mono-mp3"}}}}\r\n');
      const ssml = `<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'>` +
        `<voice name='${longName(voice)}'><prosody pitch='${signed(pitch, 'Hz')}' rate='${signed(rate, '%')}' volume='+0%'>` +
        `${esc(text)}</prosody></voice></speak>`;
      ws.send(`X-RequestId:${id}\r\nContent-Type:application/ssml+xml\r\nX-Timestamp:${stamp()}Z\r\nPath:ssml\r\n\r\n${ssml}`);
    });

    ws.on('message', (data, isBinary) => {
      if (isBinary) {
        const buf = Buffer.from(data);
        if (buf.length < 2) return;
        const headLen = buf.readUInt16BE(0);
        const head = buf.subarray(2, 2 + headLen).toString('utf8');
        if (head.includes('Path:audio')) {
          const audio = buf.subarray(2 + headLen);
          if (audio.length) chunks.push(audio);
        }
      } else if (String(data).includes('Path:turn.end')) {
        finish(null);
      }
    });
  });
}

async function synth(opts) {
  try {
    return await synthOnce(opts);
  } catch (e) {
    return await synthOnce(opts); // one retry (also uses any clock correction)
  }
}

module.exports = { synth, VOICES };
