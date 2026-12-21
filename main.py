#!/usr/bin/env python3
"""
আরিন্ধী পেজের অটো ভিডিও পোস্টার।

  python main.py morning   -> দোকান/ব্যবসার আয়-বৃদ্ধির কৌশল নিয়ে ভিডিও
  python main.py night     -> এখন ভাইরাল চীনা ড্রামার নিজের ভাষায় বাংলা রিক্যাপ

ধাপ: Gemini দিয়ে স্ক্রিপ্ট -> Pollinations দিয়ে এআই ছবি -> Edge TTS বাংলা ভয়েস
     -> সাবটাইটেলসহ ffmpeg ভিডিও -> Facebook Page-এ পোস্ট
"""
import asyncio
import glob
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

import edge_tts
import requests
from PIL import Image, ImageDraw, ImageFont, features

PAGE_NAME = "আরিন্ধী"
W, H, FPS = 720, 1280, 25
WORK = Path("work")
OUT = Path("output.mp4")
HISTORY_FILE = Path("history.json")

GRAPH_VERSION = os.environ.get("GRAPH_VERSION", "v27.0")
VOICES = {
    "morning": os.environ.get("VOICE_MORNING", "bn-BD-PradeepNeural"),
    "night": os.environ.get("VOICE_NIGHT", "bn-BD-NabanitaNeural"),
}

JSON_FORMAT = """
শুধু একটি JSON অবজেক্ট দাও, আর কিছু না। ফরম্যাট:
{
  "title": "ভিডিওর আকর্ষণীয় বাংলা শিরোনাম (৮০ অক্ষরের মধ্যে)",
  "caption": "ফেসবুক ক্যাপশন, ২-৩ লাইন বাংলা, ইমোজিসহ",
  "hashtags": ["#বাংলা_হ্যাশট্যাগ", "#..."],
  "scenes": [
    {"narration": "এই দৃশ্যের বাংলা ভয়েসওভার, ২-৩টি ছোট বাক্য, প্রতিটি বাক্য '।' দিয়ে শেষ",
     "image_prompt": "English prompt for an illustration of this scene"}
  ]
}
image_prompt-এর নিয়ম: ইংরেজিতে লিখবে; বাস্তব মানুষের নাম, অভিনেতা, লোগো, ব্র্যান্ড বা লেখা থাকবে না;
আঁকা/সিনেমাটিক ইলাস্ট্রেশন স্টাইল।
"""

MORNING_PROMPT = """তুমি বাংলাদেশের ছোট দোকানদার ও ব্যবসায়ীদের জন্য ভিডিও স্ক্রিপ্ট লেখক।
আজকের বিষয়: দোকানে বিক্রি ও আয় বাড়ানোর বাস্তব কৌশল, অথবা ছোট ব্যবসার শিক্ষণীয় সফলতার গল্প
(যেমন সাজানো, বাকি আদায়, দাম নির্ধারণ, কাস্টমার ধরে রাখা, মুনাফা হিসাব, অনলাইন বিক্রি)।
নিয়ম:
- সহজ চলিত বাংলা, সরাসরি কাজে লাগার মতো ধাপ বা উদাহরণ।
- ভুয়া আয়ের দাবি, "এত টাকা আয় নিশ্চিত", "রাতারাতি ধনী" ধরনের কথা একদম নয়।
- কোনো নির্দিষ্ট বাস্তব মানুষ বা কোম্পানির নামে মিথ্যা গল্প বানানো যাবে না।
- ৭টি দৃশ্য। প্রথম দৃশ্যে কৌতূহল জাগানো হুক, শেষ দৃশ্যে পেজ ফলো করার অনুরোধ।
- এই বিষয়গুলো আগে হয়ে গেছে, এড়িয়ে চলো: __HISTORY__
""" + JSON_FORMAT

NIGHT_PROMPT = """তুমি বাংলা ভিডিও স্ক্রিপ্ট লেখক। প্রথমে ওয়েব সার্চ করে খুঁজে বের করো এই মুহূর্তে কোন চীনা ড্রামা
(C-drama) ফেসবুক/ইউটিউবে সবচেয়ে ভাইরাল বা আলোচিত। তার মধ্য থেকে একটি বেছে নাও।
সেই ড্রামার গল্প নিজের ভাষায়, রোমাঞ্চকর ধারাবাহিক রিক্যাপ আকারে বাংলায় লেখো।
নিয়ম:
- সংলাপ বা সাবটাইটেল হুবহু কপি করা যাবে না, পুরো গল্প নিজের ভাষায় সারাংশ।
- শুরুতে ড্রামার নাম বলো। ছবির প্রম্পটে অভিনেতা বা আসল দৃশ্যের বর্ণনা নয়, গল্পের মেজাজ অনুযায়ী
  সাধারণ চীনা-ধাঁচের আঁকা ইলাস্ট্রেশন (প্রাচীন বা আধুনিক সেটিং) হবে।
- ৮টি দৃশ্য। শেষে বলো পরের অংশের জন্য পেজ ফলো করতে।
- নিশ্চিত না হলে ড্রামার ঘটনা বানিয়ে লিখো না, যেটুকু জানো সেটুকুই লেখো।
- এগুলো আগে হয়ে গেছে, এড়িয়ে চলো: __HISTORY__
""" + JSON_FORMAT


# ---------------------------------------------------------------- history
def load_history():
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"morning": [], "night": []}


def save_history(hist, mode, title):
    hist.setdefault(mode, []).append(title)
    hist[mode] = hist[mode][-60:]
    HISTORY_FILE.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------- gemini
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"
_model_cache = {}


def discover_models():
    """Google-এর তালিকা থেকে চালু Flash মডেলগুলো নতুন ভার্সন আগে সাজিয়ে আনে।"""
    r = requests.get(
        f"{GEMINI_BASE}/models",
        params={"key": os.environ["GEMINI_API_KEY"], "pageSize": 200},
        timeout=60,
    )
    r.raise_for_status()
    found = []
    for m in r.json().get("models", []):
        name = m["name"].split("/")[-1]
        if "generateContent" not in m.get("supportedGenerationMethods", []):
            continue
        if "flash" not in name or any(x in name for x in ("lite", "image", "tts", "live", "audio", "thinking", "exp")):
            continue
        ver = re.search(r"gemini-(\d+(?:\.\d+)?)", name)
        found.append((float(ver.group(1)) if ver else 0, name))
    found.sort(reverse=True)
    return [n for _, n in found]


def model_candidates():
    first = [os.environ["GEMINI_MODEL"]] if os.environ.get("GEMINI_MODEL") else []
    return first + ["gemini-flash-latest", "gemini-2.5-flash", "gemini-2.0-flash"]


def gemini(prompt, use_search=False):
    body = {"contents": [{"parts": [{"text": prompt}]}]}
    if use_search:
        body["tools"] = [{"google_search": {}}]
    else:
        body["generationConfig"] = {"responseMimeType": "application/json"}

    order = ([_model_cache["ok"]] if "ok" in _model_cache else []) + model_candidates()
    order = list(dict.fromkeys(order))
    dead, discovered = set(), False
    for rnd in range(6):
        for model in order:
            if model in dead:
                continue
            try:
                r = requests.post(
                    f"{GEMINI_BASE}/models/{model}:generateContent",
                    params={"key": os.environ["GEMINI_API_KEY"]},
                    json=body,
                    timeout=180,
                )
            except requests.RequestException as e:
                print(f"মডেল {model}: নেটওয়ার্ক সমস্যা {e}")
                continue
            if r.status_code in (404, 400):
                dead.add(model)
                print(f"মডেল {model} কাজ করেনি ({r.status_code}): {r.text[:150]}")
                continue
            if r.status_code in (429, 500, 502, 503, 504):
                print(f"মডেল {model} এখন ব্যস্ত ({r.status_code}), অন্য মডেল দেখা হচ্ছে")
                continue
            r.raise_for_status()
            try:
                parts = r.json()["candidates"][0]["content"]["parts"]
            except (KeyError, IndexError):
                print(f"মডেল {model}: খালি উত্তর, পরেরটি দেখা হচ্ছে")
                continue
            _model_cache["ok"] = model
            print("Gemini মডেল:", model)
            return "".join(p.get("text", "") for p in parts)
        if not discovered:
            discovered = True
            try:
                extra = discover_models()
                print("তালিকা থেকে পাওয়া মডেল:", extra[:5])
                order += [m for m in extra if m not in order]
            except Exception as e:
                print("মডেলের তালিকা আনা যায়নি:", e)
        if all(m in dead for m in order):
            raise RuntimeError("কোনো Gemini মডেল কাজ করেনি, API Key বা মডেলের নাম দেখুন")
        wait = 20 * (rnd + 1)
        print(f"সব মডেল ব্যস্ত, {wait} সেকেন্ড অপেক্ষা করে আবার চেষ্টা (রাউন্ড {rnd + 1}/6)")
        time.sleep(wait)
    raise RuntimeError("Gemini অনেকক্ষণ ব্যস্ত ছিল, কিছুক্ষণ পরে আবার চালান")


def extract_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("JSON পাওয়া যায়নি")
    return json.loads(m.group(0))


def generate_script(mode, history):
    tpl = MORNING_PROMPT if mode == "morning" else NIGHT_PROMPT
    prompt = tpl.replace("__HISTORY__", ", ".join(history[-30:]) or "নেই")
    last_err = None
    for attempt in range(4):
        try:
            text = gemini(prompt, use_search=(mode == "night" and attempt < 2))
            data = extract_json(text)
            scenes = data["scenes"]
            assert len(scenes) >= 4
            for s in scenes:
                assert s["narration"].strip() and s["image_prompt"].strip()
            data.setdefault("hashtags", [])
            data.setdefault("caption", "")
            return data
        except Exception as e:
            last_err = e
            print(f"স্ক্রিপ্ট তৈরিতে সমস্যা (চেষ্টা {attempt + 1}): {e}")
            time.sleep(10)
    raise RuntimeError(f"স্ক্রিপ্ট তৈরি হয়নি: {last_err}")


# ---------------------------------------------------------------- images
def fit_cover(img):
    img = img.convert("RGB")
    scale = max(W / img.width, H / img.height)
    img = img.resize((math.ceil(img.width * scale), math.ceil(img.height * scale)))
    left, top = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((left, top, left + W, top + H))


def gradient_image():
    c1 = tuple(random.randint(20, 120) for _ in range(3))
    c2 = tuple(random.randint(60, 200) for _ in range(3))
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)))
    return img


def make_image(prompt, path, seed):
    full = prompt + ", cinematic lighting, vertical composition, highly detailed, no text, no watermark"
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(full)
    for i in range(4):
        try:
            r = requests.get(
                url,
                params={"width": W, "height": H, "nologo": "true", "seed": seed + i},
                timeout=150,
            )
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image"):
                tmp = path.with_suffix(".raw")
                tmp.write_bytes(r.content)
                fit_cover(Image.open(tmp)).save(path, quality=92)
                tmp.unlink()
                return
            print(f"ছবি পাওয়া যায়নি, স্ট্যাটাস {r.status_code}")
        except Exception as e:
            print(f"ছবির সমস্যা: {e}")
        time.sleep(6 * (i + 1))
    print("ছবি আনা যায়নি, গ্রেডিয়েন্ট ব্যবহার হচ্ছে")
    gradient_image().save(path, quality=92)


# ---------------------------------------------------------------- font / subtitle
def find_font():
    if Path("fonts/bengali.ttf").exists():
        return "fonts/bengali.ttf"
    try:
        out = subprocess.run(
            ["fc-match", "-f", "%{file}", "Noto Sans Bengali"], capture_output=True, text=True
        ).stdout.strip()
        if out and Path(out).exists() and "engali" in out:
            return out
    except Exception:
        pass
    for pat in ("/usr/share/fonts/**/NotoSansBengali*.ttf", "/usr/share/fonts/**/*engali*.ttf"):
        found = glob.glob(pat, recursive=True)
        if found:
            return found[0]
    raise RuntimeError("বাংলা ফন্ট পাওয়া যায়নি (fonts-noto-core ইনস্টল করুন বা fonts/bengali.ttf রাখুন)")


def load_font(path, size):
    engine = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
    return ImageFont.truetype(path, size, layout_engine=engine)


def wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for word in text.split():
        test = (cur + " " + word).strip()
        if draw.textlength(test, font=font) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def make_overlay(text, path, font_path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # উপরে পেজের নাম
    fb = load_font(font_path, 34)
    tw = d.textlength(PAGE_NAME, font=fb)
    d.rounded_rectangle((24, 40, 24 + tw + 36, 108), 16, fill=(0, 0, 0, 130))
    d.text((42, 48), PAGE_NAME, font=fb, fill="white")
    # নিচে সাবটাইটেল
    for size in (42, 38, 34, 30):
        f = load_font(font_path, size)
        lines = wrap(d, text, f, W - 110)
        if len(lines) <= 5:
            break
    lh = int(size * 1.6)
    box_h = lh * len(lines) + 36
    y0 = int(H * 0.68)
    d.rounded_rectangle((30, y0, W - 30, y0 + box_h), 24, fill=(0, 0, 0, 165))
    for i, line in enumerate(lines):
        d.text((W / 2, y0 + 18 + i * lh), line, font=f, fill="white", anchor="ma")
    img.save(path)


# ---------------------------------------------------------------- voice / video
def split_sentences(text):
    parts = re.split(r"(?<=[।?!])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def synth(text, path, voice):
    async def run():
        await edge_tts.Communicate(text, voice).save(str(path))

    for i in range(3):
        try:
            asyncio.run(run())
            if path.exists() and path.stat().st_size > 0:
                return
        except Exception as e:
            print(f"ভয়েস সমস্যা: {e}")
        time.sleep(4)
    raise RuntimeError("ভয়েস তৈরি হয়নি")


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def make_clip(image, overlay, audio, dur, out, zoom_in):
    total = dur + 0.35
    frames = int(math.ceil(total * FPS))
    z = f"1+0.08*on/{frames}" if zoom_in else f"1.08-0.08*on/{frames}"
    graph = (
        f"[0:v]scale=1440:2560,zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        f":d={frames}:s={W}x{H}:fps={FPS}[bg];"
        f"[bg][1:v]overlay=0:0:format=auto,format=yuv420p[v]"
    )
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(image), "-i", str(overlay), "-i", str(audio),
        "-filter_complex", graph, "-map", "[v]", "-map", "2:a",
        "-af", "apad", "-t", f"{total:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-r", str(FPS), "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
        str(out),
    ]
    subprocess.run(cmd, check=True)


def concat(clips, out):
    lst = WORK / "list.txt"
    lst.write_text("".join(f"file '{c.resolve()}'\n" for c in clips), encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(out)],
        check=True,
    )


# ---------------------------------------------------------------- facebook
def post_video(path, title, description):
    page_id = os.environ["FB_PAGE_ID"]
    token = os.environ["FB_PAGE_TOKEN"]
    url = f"https://graph-video.facebook.com/{GRAPH_VERSION}/{page_id}/videos"
    with open(path, "rb") as f:
        r = requests.post(
            url,
            data={"title": title, "description": description, "access_token": token},
            files={"source": f},
            timeout=1200,
        )
    print("Facebook উত্তর:", r.status_code, r.text[:500])
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------- main
def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "morning"
    if mode not in ("morning", "night"):
        sys.exit("ব্যবহার: python main.py morning|night")
    dry = os.environ.get("DRY_RUN", "").lower() in ("1", "true", "yes")

    need = ["GEMINI_API_KEY"] + ([] if dry else ["FB_PAGE_ID", "FB_PAGE_TOKEN"])
    missing = [k for k in need if not os.environ.get(k)]
    if missing:
        sys.exit("এই Secret/Environment গুলো নেই: " + ", ".join(missing))

    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir()

    hist = load_history()
    script = generate_script(mode, hist.get(mode, []))
    title = script["title"].strip()
    print("শিরোনাম:", title)

    font_path = find_font()
    if not features.check("raqm"):
        print("সতর্কতা: raqm নেই, বাংলা যুক্তাক্ষর ভেঙে যেতে পারে")

    scenes = script["scenes"]
    seed = random.randint(1, 10**6)
    images = []
    for i, s in enumerate(scenes):
        p = WORK / f"scene{i}.jpg"
        make_image(s["image_prompt"], p, seed + i * 10)
        images.append(p)
        print(f"ছবি {i + 1}/{len(scenes)} তৈরি")

    voice = VOICES[mode]
    clips, k = [], 0
    for si, scene in enumerate(scenes):
        for sent in split_sentences(scene["narration"]):
            audio = WORK / f"a{k}.mp3"
            synth(sent, audio, voice)
            dur = probe(audio)
            ov = WORK / f"s{k}.png"
            make_overlay(sent, ov, font_path)
            clip = WORK / f"c{k}.mp4"
            make_clip(images[si], ov, audio, dur, clip, zoom_in=(k % 2 == 0))
            clips.append(clip)
            k += 1
    concat(clips, OUT)
    print(f"ভিডিও তৈরি: {OUT} ({probe(OUT):.0f} সেকেন্ড)")

    tags = " ".join(script.get("hashtags", [])[:8])
    caption = f"{script['caption'].strip()}\n\n{tags}\n\n🤖 ভিডিওটি এআই দিয়ে তৈরি।".strip()

    if dry:
        print("DRY_RUN: পোস্ট করা হয়নি।\n", caption)
        return
    post_video(OUT, title, caption)
    save_history(hist, mode, title)
    print("পোস্ট সম্পন্ন।")


if __name__ == "__main__":
    main()
    
