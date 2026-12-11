// Official Microsoft Azure Speech (neural voices: Neerja, Prabhat, Swara, Madhur...).
// Needs the user's own Azure Speech key + region. Free tier: 500,000 characters / month.
const VOICES = {
  'en-IN-NeerjaNeural': 'en-IN',
  'en-IN-PrabhatNeural': 'en-IN',
  'en-IN-NeerjaExpressiveNeural': 'en-IN',
  'hi-IN-SwaraNeural': 'hi-IN',
  'hi-IN-MadhurNeural': 'hi-IN'
};
const STYLES = new Set(['cheerful', 'sad', 'empathetic', 'excited', 'newscast']);

function esc(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&apos;');
}
function signed(v, unit) {
  const n = Math.round(Number(v) || 0);
  return (n >= 0 ? '+' : '') + n + unit;
}

async function synth({ text, voice, rate = 0, pitch = 0, style = '', key, region }) {
  if (!VOICES[voice]) throw new Error('Unknown voice');
  if (!key || !region) throw new Error('Add your Azure Speech key and region first.');
  if (!/^[a-z0-9]+$/.test(region)) throw new Error('Region looks wrong (example: centralindia).');
  let inner = `<prosody rate='${signed(rate, '%')}' pitch='${signed(pitch, 'Hz')}'>${esc(text)}</prosody>`;
  if (style && STYLES.has(style) && voice === 'en-IN-NeerjaExpressiveNeural') {
    inner = `<mstts:express-as style='${style}'>${inner}</mstts:express-as>`;
  }
  const ssml = `<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' ` +
    `xmlns:mstts='https://www.w3.org/2001/mstts' xml:lang='${VOICES[voice]}'>` +
    `<voice name='${voice}'>${inner}</voice></speak>`;
  const res = await fetch(`https://${region}.tts.speech.microsoft.com/cognitiveservices/v1`, {
    method: 'POST',
    headers: {
      'Ocp-Apim-Subscription-Key': key,
      'Content-Type': 'application/ssml+xml',
      'X-Microsoft-OutputFormat': 'audio-24khz-48kbitrate-mono-mp3',
      'User-Agent': 'BoloBookReader'
    },
    body: ssml
  });
  if (res.status === 401) throw new Error('Azure says the key or region is wrong.');
  if (res.status === 403) throw new Error('Azure refused: check the key belongs to a Speech resource in this region.');
  if (res.status === 429) throw new Error('Azure free limit reached for now (too many requests or monthly characters).');
  if (!res.ok) throw new Error('Azure error ' + res.status + ': ' + (await res.text()).slice(0, 150));
  const buf = Buffer.from(await res.arrayBuffer());
  if (!buf.length) throw new Error('Azure returned no audio.');
  return buf;
}

module.exports = { synth, VOICES };
