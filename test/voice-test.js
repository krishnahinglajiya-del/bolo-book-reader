// Connects to Microsoft's real voice service using the app's own edge-tts.js
const fs = require('fs');
const { synth, VOICES } = require('../edge-tts');
const text = 'Namaste! I am your book reader. Was it going to rain today? Nobody knew, but she smiled and kept reading.';
(async () => {
  fs.mkdirSync('samples', { recursive: true });
  let ok = 0;
  for (const v of Object.keys(VOICES)) {
    try {
      const buf = await synth({ text, voice: v, rate: 0, pitch: 0 });
      fs.writeFileSync(`samples/${v}.mp3`, buf);
      console.log(`OK   ${v}: ${buf.length} bytes of real audio`);
      ok++;
    } catch (e) {
      console.log(`FAIL ${v}: ${e.message}`);
    }
  }
  console.log(`${ok}/${Object.keys(VOICES).length} voices worked`);
  process.exit(ok === Object.keys(VOICES).length ? 0 : 1);
})();
