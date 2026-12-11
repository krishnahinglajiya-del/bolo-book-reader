"""
PDF to Audiobook - Indian English voices
=======================================
Converts a full English book (PDF, Word .docx or .txt) into MP3 audio files read in an Indian English voice.

ONE-TIME SETUP (Windows / Mac / Linux, needs Python 3.9+ and internet):
    pip install edge-tts pypdf gTTS

VOICES (1-5 are free natural neural voices, very human-like):
    1 Neerja  2 Prabhat  3 Neerja Expressive  4 Swara  5 Madhur  6 Google (gTTS)
    + install ffmpeg (needed for expression and pauses):
        Windows:  winget install ffmpeg      Mac: brew install ffmpeg
        Linux:    sudo apt install ffmpeg

OFFICIAL MICROSOFT AZURE VOICES (optional, recommended):
    Same Neerja / Prabhat / Swara / Madhur voices through Microsoft's official service.
    Free tier: 500,000 characters a month. Create a "Speech" resource at portal.azure.com
    (pricing tier F0, region Central India) and copy KEY 1, then:
        python pdf_to_audiobook.py mybook.pdf --voice 1 --azure-key YOUR_KEY --azure-region centralindia
    Neerja Expressive (voice 3) then also gets real emotions (cheerful / sad).

EXPRESSION AND PAUSES (on by default):
    - Questions rise, exclamations are faster and higher, dialogue is a little brighter,
      sad lines are slower and lower, happy lines are brighter.
    - Silence between sentences, longer after paragraphs, longest after headings.

USAGE:
    python pdf_to_audiobook.py mybook.docx                (Word files work too)
    python pdf_to_audiobook.py mybook.pdf                 (asks you to choose a voice)
    python pdf_to_audiobook.py mybook.pdf --voice 2       (pick voice by number)
    python pdf_to_audiobook.py mybook.pdf --voice 1 --rate +10%
    python pdf_to_audiobook.py mybook.pdf --pages 1-20    (only some pages)
    python pdf_to_audiobook.py mybook.pdf --pause 1.0     (longer gaps)
    python pdf_to_audiobook.py mybook.pdf --no-expression (flat reading)
    python pdf_to_audiobook.py mybook.pdf --voice 4       (Swara)
    python pdf_to_audiobook.py --list                     (show voices)

OUTPUT:
    A folder "<book name>_audio" with one MP3 per chapter-sized part
    (part_001.mp3, part_002.mp3 ...) plus, if possible, one joined full_book.mp3.
    If you stop it midway, run the same command again: finished parts are skipped.
"""
import argparse
import asyncio
import os
import re
import shutil
import subprocess
import sys

VOICES = [
    # (label, engine, voice id)
    ("Neerja  - female, Indian English (natural)", "edge", "en-IN-NeerjaNeural"),
    ("Prabhat - male, Indian English (natural)", "edge", "en-IN-PrabhatNeural"),
    ("Neerja Expressive - female, livelier storytelling", "edge", "en-IN-NeerjaExpressiveNeural"),
    ("Swara   - female, Hindi-English accent (natural)", "edge", "hi-IN-SwaraNeural"),
    ("Madhur  - male, Hindi-English accent (natural)", "edge", "hi-IN-MadhurNeural"),
    ("Google Indian English - female (gTTS)", "gtts", "co.in"),
]

PART_CHARS = 20000  # about 20-25 minutes of audio per part


def list_voices():
    print("\nIndian English voices:")
    for i, (label, _, _) in enumerate(VOICES, 1):
        print(f"  {i}. {label}")
    print()


def parse_pages(spec, total):
    if not spec:
        return list(range(total))
    out = []
    for chunk in spec.split(","):
        if "-" in chunk:
            a, b = chunk.split("-", 1)
            out.extend(range(int(a) - 1, min(int(b), total)))
        else:
            out.append(int(chunk) - 1)
    return [p for p in out if 0 <= p < total]


def clean_text(t):
    """Join wrapped lines but keep paragraph breaks (short line ending a sentence = paragraph end)."""
    lines = [ln.strip() for ln in t.split("\n")]
    longest = max((len(ln) for ln in lines), default=0)
    out = ""
    for ln in lines:
        if not ln:
            out = out.rstrip() + "\n\n"
            continue
        if out.endswith("-") and not out.endswith(" -"):
            out = out[:-1] + ln
        else:
            out += (" " if out and not out.endswith("\n") else "") + ln
        is_end = re.search(r"[.!?:\"\u201d]$", ln) and len(ln) < 0.7 * longest
        is_title = len(ln) < 60 and not re.search(r"[.,;]$", ln) and ln[:1].isupper() and len(ln.split()) <= 8
        if is_end or is_title:
            out += "\n\n"
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def extract_docx(path):
    import zipfile
    import xml.etree.ElementTree as ET
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    paras = []
    for para in root.iter(ns + "p"):
        bits = []
        for node in para.iter():
            if node.tag == ns + "t" and node.text:
                bits.append(node.text)
            elif node.tag in (ns + "tab", ns + "br"):
                bits.append(" ")
        line = "".join(bits).strip()
        if line:
            paras.append(line)
    return "\n\n".join(paras)


def extract_any(path, page_spec):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        return extract_text(path, page_spec)
    if ext == ".docx":
        print("Reading Word document...")
        text = extract_docx(path)
    elif ext == ".txt":
        with open(path, encoding="utf-8", errors="ignore") as f:
            text = f.read()
    elif ext == ".doc":
        sys.exit("Old .doc format: open it in Word and 'Save As' .docx, then try again.")
    else:
        sys.exit("Please give a .pdf, .docx or .txt file.")
    text = re.sub(r"[ \t]+", " ", text).strip()
    if len(text) < 20:
        sys.exit("No text found in this file.")
    return text


def extract_text(pdf_path, page_spec):
    from pypdf import PdfReader
    reader = PdfReader(pdf_path)
    if reader.is_encrypted:
        try:
            reader.decrypt("")
        except Exception:
            sys.exit("This PDF is password protected. Remove the password first.")
    pages = parse_pages(page_spec, len(reader.pages))
    texts = []
    for n, i in enumerate(pages, 1):
        txt = clean_text(reader.pages[i].extract_text() or "")
        if txt:
            texts.append(txt)
        print(f"\rReading PDF text: page {n}/{len(pages)}", end="", flush=True)
    print()
    full = "\n\n".join(texts)
    if len(full) < 50:
        sys.exit("Almost no text found. This looks like a scanned PDF - run OCR on it first.")
    return full


def split_parts(text, size=PART_CHARS):
    """Group paragraphs into parts of about `size` characters, keeping paragraph breaks."""
    parts, cur = [], ""
    for para in [p.strip() for p in text.split("\n\n") if p.strip()]:
        while len(para) > size:                      # very long paragraph
            cut = para.rfind(". ", 0, size)
            cut = cut + 1 if cut > 0 else size
            if cur:
                parts.append(cur.strip()); cur = ""
            parts.append(para[:cut].strip()); para = para[cut:].strip()
        if len(cur) + len(para) > size and cur:
            parts.append(cur.strip()); cur = ""
        cur += para + "\n\n"
    if cur.strip():
        parts.append(cur.strip())
    return parts


SAD = re.compile(r"\b(died|dies|death|dead|tears?|cried|cry|crying|sad|sadly|sorrow|alone|lonely|grief|grieve|"
                 r"pain|painful|lost|sorry|wept|funeral|hurt|afraid|fear)\b", re.I)
HAPPY = re.compile(r"\b(happy|happily|joy|joyful|laugh|laughed|laughing|smile|smiled|wonderful|great|love|loved|"
                   r"delight|celebrat\w*|hurray|hooray|wow|yay|excited|amazing|beautiful)\b", re.I)


def tone(s):
    """Return (rate change %, pitch change Hz, is_heading) for one sentence."""
    s = s.strip()
    r, p = 0, 0
    if re.search(r"\?[\"'\u201d\u2019)]*$", s):
        r, p = r - 3, p + 8          # questions rise
    if re.search(r"![\"'\u201d\u2019)]*$", s):
        r, p = r + 7, p + 12         # excitement: faster, higher
    if re.match(r"^[\"\u201c\u2018']", s):
        p += 4                       # dialogue
    if SAD.search(s):
        r, p = r - 12, p - 8         # sad: slower, lower
    elif HAPPY.search(s):
        r, p = r + 4, p + 6          # happy: brighter
    heading = len(s) < 70 and not re.search(r"[.!?,;:][\"'\u201d\u2019)]*$", s)
    if heading:
        r -= 10
    return r, p, heading


def pct(v):
    return f"{'+' if v >= 0 else ''}{int(v)}%"


def hz(v):
    return f"{'+' if v >= 0 else ''}{int(v)}Hz"


def make_items(part_text, gap, expression):
    """Split a part into (sentence, rate_delta, pitch_delta, pause_after_seconds)."""
    items = []
    paras = [x.strip() for x in part_text.split("\n\n") if x.strip()]
    for para in paras:
        sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", para) if x.strip()]
        for i, s in enumerate(sents):
            r, p, head = tone(s) if expression else (0, 0, False)
            pause = gap
            if i == len(sents) - 1:
                pause = gap * 2          # end of paragraph
            if head:
                pause = gap * 3          # after a heading / chapter title
            items.append((s, r, p, pause))
    return items


AZURE = {}  # filled from --azure-key / --azure-region (official Microsoft Azure Speech)


def azure_one(text, voice, rate, pitch, out, style=""):
    import urllib.error
    import urllib.request
    from xml.sax.saxutils import escape
    lang = voice[:5]
    inner = f"<prosody rate='{rate}' pitch='{pitch}'>{escape(text)}</prosody>"
    if style and voice == "en-IN-NeerjaExpressiveNeural":
        inner = f"<mstts:express-as style='{style}'>{inner}</mstts:express-as>"
    ssml = ("<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' "
            f"xmlns:mstts='https://www.w3.org/2001/mstts' xml:lang='{lang}'>"
            f"<voice name='{voice}'>{inner}</voice></speak>")
    req = urllib.request.Request(
        f"https://{AZURE['region']}.tts.speech.microsoft.com/cognitiveservices/v1",
        data=ssml.encode("utf-8"), method="POST",
        headers={"Ocp-Apim-Subscription-Key": AZURE["key"],
                 "Content-Type": "application/ssml+xml",
                 "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3",
                 "User-Agent": "BoloBookReader"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise RuntimeError("Azure key or region is wrong")
        if e.code == 429:
            raise RuntimeError("Azure free limit reached, try again later")
        raise RuntimeError(f"Azure error {e.code}")
    with open(out, "wb") as f:
        f.write(data)


async def edge_one(text, voice, rate, pitch, out):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(out)


def gtts_one(text, tld, slow, out):
    from gtts import gTTS
    gTTS(text=text, lang="en", tld=tld, slow=slow).save(out)


def silence(path, seconds, sr=24000):
    if not os.path.exists(path):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"anullsrc=r={sr}:cl=mono", "-t", f"{seconds:.2f}",
                        "-c:a", "libmp3lame", "-b:a", "48k", path], check=True)
    return path


async def build_part(items, engine, vid, base_rate, base_pitch, tmp, out, has_ff=True):
    """Make one MP3 per sentence (several at once), then join them with silences."""
    sem = asyncio.Semaphore(6)
    sr = 24000
    files = [os.path.join(tmp, f"s{i:05d}.mp3") for i in range(len(items))]

    async def one(i):
        s, r, p, _ = items[i]
        if os.path.exists(files[i]) and os.path.getsize(files[i]) > 0:
            return
        async with sem:
            for attempt in range(4):
                try:
                    if engine == "edge" and AZURE:
                        style = "sad" if SAD.search(s) else ("cheerful" if HAPPY.search(s) or s.rstrip().endswith("!") else "")
                        await asyncio.to_thread(azure_one, s, vid, pct(base_rate + r), hz(base_pitch + p), files[i], style)
                    elif engine == "edge":
                        await edge_one(s, vid, pct(base_rate + r), hz(base_pitch + p), files[i])
                    else:
                        await asyncio.to_thread(gtts_one, s, vid, base_rate < 0, files[i])
                    return
                except Exception as e:
                    if attempt == 3:
                        raise RuntimeError(f"sentence {i}: {e}")
                    await asyncio.sleep(2 * (attempt + 1))

    await asyncio.gather(*(one(i) for i in range(len(items))))
    if not has_ff:
        with open(out + ".tmp.mp3", "wb") as w:
            for fp in files:
                with open(fp, "rb") as r:
                    w.write(r.read())
        os.replace(out + ".tmp.mp3", out)
        shutil.rmtree(tmp, ignore_errors=True)
        return
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for i, (_, _, _, pause) in enumerate(items):
            f.write(f"file '{os.path.abspath(files[i])}'\n")
            if pause > 0.05:
                sp = silence(os.path.join(tmp, f"sil_{pause:.2f}.mp3"), pause, sr)
                f.write(f"file '{os.path.abspath(sp)}'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-ar", str(sr), "-ac", "1", "-c:a", "libmp3lame", "-b:a", "96k", out + ".tmp.mp3"],
                   check=True)
    os.replace(out + ".tmp.mp3", out)
    shutil.rmtree(tmp, ignore_errors=True)


async def simple_part(text, engine, vid, rate, pitch, out):
    """Fallback without ffmpeg: whole part in one go (no extra pauses or expression)."""
    if engine == "edge":
        await edge_one(text, vid, rate, pitch, out + ".tmp")
    else:
        await asyncio.to_thread(gtts_one, text, vid, rate.startswith("-"), out + ".tmp")
    os.replace(out + ".tmp", out)


def join_mp3(files, out):
    if shutil.which("ffmpeg"):
        lst = out + ".txt"
        with open(lst, "w", encoding="utf-8") as f:
            for p in files:
                f.write(f"file '{os.path.abspath(p)}'\n")
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                            "-i", lst, "-c", "copy", out])
        os.remove(lst)
        return r.returncode == 0
    with open(out, "wb") as w:
        for p in files:
            with open(p, "rb") as r:
                w.write(r.read())
    return True


def main():
    ap = argparse.ArgumentParser(description="Turn a PDF / Word book into an Indian English audiobook (MP3).")
    ap.add_argument("pdf", nargs="?", help="path to the book: .pdf, .docx or .txt")
    ap.add_argument("--voice", type=int, help="voice number 1-4 (see --list)")
    ap.add_argument("--rate", default="+0%", help="speed, e.g. -10%%, +0%%, +20%% (edge voices)")
    ap.add_argument("--pitch", default="+0Hz", help="pitch, e.g. -5Hz, +0Hz, +5Hz (edge voices)")
    ap.add_argument("--pages", help="page range, e.g. 1-50 or 3,5,10-12")
    ap.add_argument("--out", help="output folder")
    ap.add_argument("--pause", type=float, default=0.6,
                    help="seconds of silence between sentences (paragraphs x2, headings x3). Default 0.6")
    ap.add_argument("--no-expression", action="store_true",
                    help="read everything in one flat tone")
    ap.add_argument("--azure-key", help="official Microsoft Azure Speech key (or set AZURE_SPEECH_KEY)")
    ap.add_argument("--azure-region", default=os.environ.get("AZURE_SPEECH_REGION", "centralindia"),
                    help="Azure region of your Speech resource, e.g. centralindia")
    ap.add_argument("--list", action="store_true", help="list voices")
    a = ap.parse_args()

    if a.list or not a.pdf:
        list_voices()
        if not a.pdf:
            print("Usage: python pdf_to_audiobook.py mybook.pdf --voice 1")
        return
    if not os.path.isfile(a.pdf):
        sys.exit(f"File not found: {a.pdf}")

    v = a.voice
    if not v:
        list_voices()
        try:
            v = int(input(f"Choose voice number (1-{len(VOICES)}): ").strip() or "1")
        except ValueError:
            v = 1
    if not 1 <= v <= len(VOICES):
        sys.exit(f"Voice number must be 1 to {len(VOICES)}.")
    label, engine, vid = VOICES[v - 1]
    print(f"Voice: {label}")
    key = a.azure_key or os.environ.get("AZURE_SPEECH_KEY")
    if key and engine == "edge":
        AZURE.update(key=key, region=a.azure_region)
        print(f"Using official Microsoft Azure Speech ({a.azure_region})")
    text = extract_any(a.pdf, a.pages)
    parts = split_parts(text)
    base = os.path.splitext(os.path.basename(a.pdf))[0]
    out_dir = a.out or base + "_audio"
    os.makedirs(out_dir, exist_ok=True)
    print(f"{len(text):,} characters -> {len(parts)} parts. Saving to: {out_dir}")

    has_ff = shutil.which("ffmpeg") is not None
    expression = not a.no_expression
    if not has_ff:
        print("NOTE: ffmpeg not found, so extra pauses and expression are OFF.")
        print("      Install ffmpeg (see top of this file) for the natural, expressive version.")
    else:
        print(f"Expression: {'ON' if expression else 'OFF'}   Pause: {a.pause}s between sentences")
    base_rate = int(re.sub(r"[^-0-9]", "", a.rate) or 0)
    base_pitch = int(re.sub(r"[^-0-9]", "", a.pitch) or 0)

    files = []
    for i, part in enumerate(parts, 1):
        out = os.path.join(out_dir, f"part_{i:03d}.mp3")
        files.append(out)
        if os.path.exists(out) and os.path.getsize(out) > 0:
            print(f"  part {i}/{len(parts)} already done, skipping")
            continue
        print(f"  making part {i}/{len(parts)} ...", flush=True)
        try:
            if has_ff:
                items = make_items(part, a.pause, expression)
                tmp = os.path.join(out_dir, f".work_{i:03d}")
                os.makedirs(tmp, exist_ok=True)
                asyncio.run(build_part(items, engine, vid, base_rate, base_pitch, tmp, out))
            else:
                asyncio.run(simple_part(part, engine, vid, a.rate, a.pitch, out))
        except Exception as e:
            sys.exit(f"Stopped ({e}). Check your internet and run the same command again - it continues.")

    full = os.path.join(out_dir, "full_book.mp3")
    if len(files) > 1 and join_mp3(files, full):
        print(f"Joined full book: {full}")
    print("Done! Play the MP3 files in any music player.")


if __name__ == "__main__":
    main()
