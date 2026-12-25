#!/usr/bin/env python3
"""
আরিন্ধী পেজের অটো ভিডিও পোস্টার।

  python main.py morning  -> সকালের ভিডিও: দোকান/ব্যবসার কার্টুন-গল্প (১৬:৯, আড়াআড়ি, ~৩ মিনিট)
  python main.py night    -> রাতের ভিডিও: চীনা-ড্রামা ঢঙের এআই সিরিজ গল্প (৯:১৬, রিল, বাস্তবসদৃশ ছবি, ~৩-৪ মিনিট)

ধাপ: Gemini দিয়ে গল্প -> Pollinations দিয়ে ছবি -> Edge TTS বাংলা ভয়েস
     -> ffmpeg দিয়ে ভিডিও (শিরোনাম/সাবটাইটেলসহ) -> Facebook Page-এ পোস্ট
"""
import asyncio
import base64
import glob
import io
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

try:  # ৬০ দিনের পরিকল্পনা (plan.py), না থাকলে এআই নিজে বিষয় বাছবে
    import plan as PLAN
except ImportError:
    PLAN = None

try:  # সকালের কার্টুন আঁকার ইঞ্জিন (toon.py): রহিম-করিম-মামা সব দৃশ্যে হুবহু এক চেহারায়
    import toon
except ImportError:
    toon = None

PAGE_NAME = "আরিন্ধী"
FPS = 25
WORK = Path("work")
OUT = Path("output.mp4")
HISTORY_FILE = Path("history.json")

VOICE_RATE = os.environ.get("VOICE_RATE", "+5%")
GRAPH_VERSION = os.environ.get("GRAPH_VERSION", "v27.0")
IMG_MODEL = os.environ.get("IMG_MODEL", "flux")
MAX_EPISODES = int(os.environ.get("MAX_EPISODES", "5"))  # একটি সিরিজে সর্বোচ্চ কত পর্ব
VOICES = {
    "morning": os.environ.get("VOICE_MORNING", "bn-BD-PradeepNeural"),
    "night": os.environ.get("VOICE_NIGHT", "bn-BD-NabanitaNeural"),
}

# ভিডিওর ফরম্যাট: সকাল = আড়াআড়ি কার্টুন, রাত = লম্বা রিল
FORMATS = {
    "morning": dict(w=1280, h=720, iw=1024, ih=576, headline=True, subs=False, badge="corner", fade="white"),
    "night": dict(w=720, h=1280, iw=576, ih=1024, headline=False, subs=True, badge="top", fade="black"),
}
FMT = FORMATS["morning"]
W, H, IMG_W, IMG_H = FMT["w"], FMT["h"], FMT["iw"], FMT["ih"]
SUBS = False


def configure(mode):
    global FMT, W, H, IMG_W, IMG_H, SUBS
    FMT = FORMATS[mode]
    W, H, IMG_W, IMG_H = FMT["w"], FMT["h"], FMT["iw"], FMT["ih"]
    SUBS = {"1": True, "0": False}.get(os.environ.get("SUBTITLES", ""), FMT["subs"])


STYLES = {
    "morning": (
        "flat 2D cartoon explainer illustration, simple stick-figure style characters with round heads "
        "and thin limbs, clean dark outlines, plain light grey background, soft muted colors with a few "
        "bright accents, minimal detail, wide 16:9 composition, no text, no letters, no numbers, no watermark"
    ),
    "night": (
        "photorealistic cinematic film still from a Chinese drama, natural dramatic lighting, realistic "
        "faces and skin, shallow depth of field, muted moody color grading, vertical 9:16 composition, "
        "no text, no subtitles, no letters, no watermark"
    ),
}

JSON_FORMAT = """
শুধু একটি JSON অবজেক্ট দাও, আর কিছু না। ফরম্যাট:
{
  "title": "ভিডিওর আকর্ষণীয় বাংলা শিরোনাম (৮০ অক্ষরের মধ্যে)",
  "caption": "ফেসবুক ক্যাপশন, ২-৩ লাইন বাংলা, ইমোজিসহ",
  "hashtags": ["#বাংলা_হ্যাশট্যাগ", "#..."],
  "characters": "ENGLISH: প্রধান চরিত্রদের স্থায়ী চেহারা (বয়স, চুল, মুখের ধরন, জামার রং ও ধরন), যাতে সব ছবিতে একই দেখায়",
  "scenes": [
    {"headline": "পর্দায় বড় করে দেখানোর ছোট শিরোনাম, সর্বোচ্চ ৪টি শব্দ",
     "narration": "এই দৃশ্যের বাংলা ভয়েসওভার, ২-৩টি ছোট বাক্য, প্রতিটি বাক্য '।' বা '?' দিয়ে শেষ",
     "image_prompt": "ENGLISH: এই দৃশ্যের ছবির বর্ণনা (কে কী করছে, কোথায়, মুখের ভাব)"}
  ]
}
image_prompt-এর নিয়ম: ইংরেজিতে লিখবে; বাস্তব মানুষ, অভিনেতা, সেলিব্রিটি, লোগো, ব্র্যান্ড বা কোনো লেখা/সংখ্যা ছবিতে থাকবে না।
ভয়েসওভার ছোট বাক্যে, সহজ চলিত বাংলায়।
"""

DEFAULT_TOPIC_RULE = (
    "বিষয় প্রতিদিন আলাদা হবে (চায়ের দোকান, মুদি, কাপড়, মোবাইল সার্ভিসিং, ফাস্টফুড, অনলাইন বিক্রি, সবজি ইত্যাদি থেকে বেছে নাও)।"
)

MORNING_JSON_FORMAT = """
শুধু একটি JSON অবজেক্ট দাও, আর কিছু না। ফরম্যাট:
{
  "title": "ভিডিওর আকর্ষণীয় বাংলা শিরোনাম (৮০ অক্ষরের মধ্যে)",
  "caption": "ফেসবুক ক্যাপশন, ২-৩ লাইন বাংলা, ইমোজিসহ",
  "hashtags": ["#বাংলা_হ্যাশট্যাগ", "#..."],
  "scenes": [
    {"headline": "পর্দায় বড় করে দেখানোর ছোট শিরোনাম, সর্বোচ্চ ৪টি শব্দ (যেমন: লুকানো খরচ, সময় ও পরিশ্রম)",
     "narration": "এই দৃশ্যের বাংলা ভয়েসওভার, ২-৩টি ছোট বাক্য, প্রতিটি বাক্য '।' বা '?' দিয়ে শেষ",
     "visual": {
       "bg": "stall",
       "sign": "রহিমের চা",
       "people": [
         {"who": "rahim", "x": "center", "behind": true, "pose": "pour", "mood": "tired", "apron": true},
         {"who": "customer", "x": "far_left", "variant": 1, "pose": "point", "mood": "angry"}
       ],
       "props": [{"type": "kettle", "x": "center_left"}, {"type": "cups", "x": "center_right", "n": 4}],
       "callouts": [{"x": "far_left", "y": 0.2, "text": "চা কই?"}],
       "card": ["বিক্রি ২০০০ টাকা", "খরচ ১৫০০ টাকা", "= লাভ ৫০০ টাকা"]
     }}
  ]
}
"visual" হলো ছবির নির্দেশ, ছবি আমাদের কোড নিজে আঁকবে। নিয়ম:
- "bg": "plain" (ফাঁকা) | "stall" (টিনের চালার চায়ের/ছোট দোকান) | "two_stalls" (দুই দোকান পাশাপাশি, তুলনার জন্য) | "shop" (সামনে ডোরাকাটা চাঁদোয়ার দোকান)
- "sign": দোকানের নাম (ছোট, bg stall/shop-এ), two_stalls-এ "sign" বাঁয়ের ও "sign2" ডানের দোকানের নাম।
- "people": সর্বোচ্চ ৪ জন। "who": "rahim" (সমস্যায় থাকা দোকানি) | "karim" (বুদ্ধিমান দোকানি) | "uncle" (শিক্ষক-মামা, হিসাব বোঝান) | "customer" (ক্রেতা, "variant": ০-৫)।
  "x": far_left | left | center_left | center | center_right | right | far_right
  "pose": stand | wave | hands_up | cheer | point | pour | hold | shrug | think | cross | hips | serve | push
  "mood": happy | sad | worried | angry | surprised | tired | thinking | neutral
  "facing": "left" বা "right"; "behind": true মানে কাউন্টারের পেছনে (শুধু stall/two_stalls/shop-এ); "apron": true (শুধু দোকানি)
- "props": সর্বোচ্চ ৮টি। "type": kettle | cups | money | coins | ledger | chart_up | chart_down | clock | box | sack | jar | tag | shelf | shirts | basket | phone | calculator | bucket | sign | question | exclaim | check | cross | arrow_up | arrow_down | bag
  "x": উপরের মতো; "level": "counter" (কাউন্টারের ওপর) | "ground" | "wall" | "float"; "label": খুব ছোট বাংলা লেবেল (tag, box, sack, jar, bag, sign-এর জন্য); "size": ০.৬-২; "n": cups-এর সংখ্যা
- "callouts": সর্বোচ্চ ১টি কথার বুদবুদ, "text" খুব ছোট (৩-৪ শব্দ), "y": ০.১৫-০.৩
- "card": হিসাব দেখানোর দৃশ্যে সর্বোচ্চ ৩ লাইনের সংখ্যার কার্ড (যেমন "বিক্রি ২০০০ টাকা", "খরচ ১৫০০ টাকা", "= লাভ ৫০০ টাকা")। card থাকলে মানুষ দুই পাশে রাখো।
- তুলনার দৃশ্যে two_stalls (বাঁয়ে রহিম, ডানে করিম)। হিসাবের দৃশ্যে card। একই চরিত্র সব দৃশ্যে একই থাকবে, শুধু ভঙ্গি ও মুখের ভাব বদলাবে।
- ছবিতে লেখা শুধু sign, label, callouts, card-এ, সবই বাংলায় ও ছোট। বাস্তব মানুষ বা ব্র্যান্ড নয়।
ভয়েসওভার ছোট বাক্যে, সহজ চলিত বাংলায়।
"""

MORNING_PROMPT = """তুমি বাংলাদেশের ছোট দোকানদার ও ব্যবসায়ীদের জন্য কার্টুন-গল্পের ভিডিও স্ক্রিপ্ট লেখক।
ভিডিওর ঢং (এটা হুবহু মেনে চলো):
১) প্রথম দৃশ্যে এক ধাঁধা বা উল্টো-প্রশ্ন দিয়ে হুক। যেমন "ভিড় বেশি তবুও লাভ কম, অথচ ভিড় কম দোকানির আয় বেশি, কীভাবে?"
২) দুই কাল্পনিক দোকানি/ব্যবসায়ীর তুলনা: রহিম (সমস্যায় থাকে) আর করিম (বুদ্ধি করে চলে)। অবস্থা প্রায় একই, কিন্তু ফল আলাদা।
৩) সহজ সংখ্যার হিসাব দেখিয়ে আসল কারণ ধরিয়ে দাও (লুকানো খরচ, অপচয়, দাম নির্ধারণ, বাকি, মার্জিন ইত্যাদি)। সব অঙ্ক নিজে মিলিয়ে নেবে, যোগ-বিয়োগে ভুল চলবে না।
৪) মাঝে একবার স্পষ্ট বলো: "এটি শুধু একটি কাল্পনিক উদাহরণ।"
৫) এরপর দোকানদার নিজের দোকানে প্রয়োগ করতে পারে এমন ৩-৫টি বাস্তব টিপস।
৬) শেষে এক লাইনের সারকথা এবং পেজ ফলো করার অনুরোধ।
নিয়ম:
- __TOPIC_RULE__
- ভুয়া আয়ের দাবি, "রাতারাতি ধনী", "নিশ্চিত লাভ" ধরনের কথা একদম নয়। কোনো বাস্তব ব্যক্তি/কোম্পানির নামে গল্প নয়।
- ১৪-১৬টি দৃশ্য। সব দৃশ্য মিলিয়ে ভয়েসওভার মোট ৪০০-৪৫০ শব্দ (ভিডিও প্রায় ৩ মিনিট)।
- এই বিষয়গুলো আগে হয়ে গেছে, এড়িয়ে চলো: __HISTORY__
""" + MORNING_JSON_FORMAT

NIGHT_EXTRA = """
এই ভিডিওর জন্য JSON-এ আরও তিনটি ফিল্ড দাও:
  "series_title": "পুরো সিরিজের বাংলা নাম (ছোট)",
  "summary": "এ পর্যন্ত পুরো গল্পের সারাংশ বাংলায় ৪-৬ বাক্যে (পরের পর্ব লেখার জন্য)",
  "finished": true অথবা false (গল্প এই পর্বেই শেষ হলে true)
এই ভিডিওর দৃশ্যগুলোতে "headline" খালি স্ট্রিং "" রাখো (পর্দায় দেখানো হবে না)।
"""

NIGHT_NEW_PROMPT = """তুমি ফেসবুক রিলের জন্য চীনা-ড্রামা ঢঙের সিরিজ গল্পের লেখক। বাংলা ভাষায় লিখবে।
প্রথমে ওয়েব সার্চ করে দেখো ফেসবুক ও ইউটিউবে এখন কোন ধরনের চীনা ড্রামা (C-drama) ও তার কাহিনির ঘরানা সবচেয়ে ভাইরাল
(যেমন গ্রামের দারিদ্র্য ও পারিবারিক টানাপোড়েন, প্রতিশোধ, লুকানো পরিচয়, ত্যাগী নারী, ধনী-গরিব প্রেম, ঐতিহাসিক রাজদরবার)।
সেই জনপ্রিয় ঘরানা ও মোড়গুলো থেকে অনুপ্রাণিত হয়ে একটি **সম্পূর্ণ মৌলিক নতুন গল্প** লেখো: নিজের বানানো চরিত্র, নিজের
ঘটনা। কোনো নির্দিষ্ট ড্রামার প্লট, চরিত্র, সংলাপ বা নাম হুবহু নেবে না।
এটি সিরিজের **পর্ব ১**। ঢং:
- প্রথম দৃশ্যেই এমন এক নাটকীয় হুক, যাতে দর্শক থেমে যায়।
- চরিত্রের নাম চীনা নামের বাংলা উচ্চারণে (যেমন লিন শিয়াও, ওয়াং মা)। দুই-তিনটি প্রধান চরিত্র।
- আবেগ, অন্যায়, চমক ও ছোট মোড়, আর শেষে এক বড় ক্লিফহ্যাঙ্গার। শেষ দৃশ্যে বলো: "পরের পর্ব দেখতে আরিন্ধী পেজ ফলো করুন।"
- ভিডিওর একদম শেষ বাক্যে সংক্ষেপে বলো: "এই গল্পটি কাল্পনিক।"
নিয়ম:
- ১৬-১৮টি দৃশ্য, ভয়েসওভার মোট ৫০০-৬০০ শব্দ (ভিডিও প্রায় ৩-৪ মিনিট)।
- সহিংসতা, যৌনতা বা অশ্লীলতা নয়। পারিবারিক দেখার উপযোগী রাখো।
- চরিত্রের চেহারা (characters ফিল্ড) ইংরেজিতে বিস্তারিত: বয়স, চুলের ধরন, পোশাক, সময়কাল (গ্রামীণ/ঐতিহাসিক/আধুনিক)।
- এগুলোর মতো গল্প আগে হয়ে গেছে, এড়িয়ে চলো: __HISTORY__
""" + JSON_FORMAT + NIGHT_EXTRA

NIGHT_NEXT_PROMPT = """তুমি ফেসবুক রিলের জন্য চীনা-ড্রামা ঢঙের সিরিজ গল্পের লেখক। বাংলা ভাষায় লিখবে।
সিরিজের নাম: __SERIES__
এ পর্যন্ত গল্পের সারাংশ: __SUMMARY__
এবার **পর্ব __EP__** লেখো। আগের ঘটনার ধারাবাহিকতা রাখো, একই চরিত্র ও পরিবেশ।
ঢং:
- শুরুতে এক বাক্যে আগের পর্বের সূত্র ধরিয়ে দাও ("আগের পর্বে দেখেছিলেন...")।
- নতুন মোড়, আবেগ ও চমক।
- __ENDING__
- ভিডিওর একদম শেষ বাক্যে সংক্ষেপে বলো: "এই গল্পটি কাল্পনিক।"
নিয়ম:
- ১৬-১৮টি দৃশ্য, ভয়েসওভার মোট ৫০০-৬০০ শব্দ।
- সহিংসতা, যৌনতা বা অশ্লীলতা নয়।
- "characters" ফিল্ডে হুবহু এটাই লেখো: __CHARS__
""" + JSON_FORMAT + NIGHT_EXTRA


NIGHT_EXTRA_PLANNED = """
এই ভিডিওর দৃশ্যগুলোতে "headline" খালি স্ট্রিং "" রাখো (পর্দায় দেখানো হবে না)।
"""

NIGHT_PLANNED_PROMPT = """তুমি ফেসবুক রিলের জন্য চীনা-ড্রামা ঢঙের সিরিজ গল্পের লেখক। বাংলা ভাষায় লিখবে।
সিরিজ: __SERIES__ (ঘরানা: __GENRE__)
পুরো সিরিজের রূপরেখা (৫ পর্ব):
__OUTLINE__
এ পর্যন্ত যা ঘটেছে: __SOFAR__
এবার **পর্ব __EP__** লেখো। এই পর্বে মূলত যা ঘটবে: __BEAT__
ঢং:
- __OPENING__
- চরিত্রের আবেগ ও সংলাপের ভাব ফুটিয়ে তোলো, ছোট নাটকীয় মোড় রাখো।
- __ENDING__
- ভিডিওর একদম শেষ বাক্যে সংক্ষেপে বলো: "এই গল্পটি কাল্পনিক।"
নিয়ম:
- ১৬-১৮টি দৃশ্য, ভয়েসওভার মোট ৫০০-৬০০ শব্দ (ভিডিও প্রায় ৩-৪ মিনিট)।
- সহিংসতা, যৌনতা বা অশ্লীলতা নয়। পারিবারিক দেখার উপযোগী রাখো।
- রূপরেখার বাইরে নতুন বড় চরিত্র আনবে না। চরিত্রের নাম বাংলা উচ্চারণে রাখো।
- "characters" ফিল্ডে হুবহু এটাই লেখো: __CHARS__
""" + JSON_FORMAT + NIGHT_EXTRA_PLANNED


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


def _build_prompt(mode, hist):
    """প্রম্পট ও অবস্থা (state) ফেরত দেয়। পরিকল্পনা থাকলে সেই অনুযায়ী, শেষ হলে এআই-এর স্বাধীন মোডে।"""
    past = ", ".join(hist.get(mode, [])[-30:]) or "নেই"

    if mode == "morning":
        idx = hist.get("morning_index", 0)
        if PLAN and idx < len(PLAN.MORNING):
            shop, shop_en, topic = PLAN.MORNING[idx]
            rule = (
                f"আজকের নির্ধারিত বিষয় (দিন {idx + 1}/{len(PLAN.MORNING)}): দোকান: {shop}। বিষয়: {topic}। "
                "প্রধান দুই চরিত্র রহিম ও করিম (আজ তারা এই ধরনের দোকান চালায়, রহিম সমস্যায়, করিম বুদ্ধি করে চলে), "
                "প্রয়োজনে শিক্ষক-মামা হিসাব বুঝিয়ে দেবেন।"
            )
            prompt = MORNING_PROMPT.replace("__TOPIC_RULE__", rule).replace("__HISTORY__", past)
            chars = f"{PLAN.MORNING_CAST}. Today's setting: {shop_en} in a village bazaar in Bangladesh"
            return prompt, {"planned": True, "idx": idx, "characters": chars}
        return MORNING_PROMPT.replace("__TOPIC_RULE__", DEFAULT_TOPIC_RULE).replace("__HISTORY__", past), None

    # রাত
    idx = hist.get("night_index", 0)
    if PLAN and idx < len(PLAN.NIGHT) * PLAN.EPISODES:
        series = PLAN.NIGHT[idx // PLAN.EPISODES]
        ep = idx % PLAN.EPISODES + 1
        beats = series["beats"]
        outline = "\n".join(f"পর্ব {i + 1}: {b}" for i, b in enumerate(beats))
        sofar = " ".join(beats[: ep - 1]) or "কিছুই না, এটি প্রথম পর্ব।"
        opening = (
            "প্রথম দৃশ্যেই এমন নাটকীয় হুক, যাতে দর্শক থেমে যায়। এরপর দুই-তিন দৃশ্যে প্রধান চরিত্রদের পরিচয় ও পরিবেশ।"
            if ep == 1
            else "শুরুতে এক বাক্যে আগের পর্বের সূত্র ধরিয়ে দাও (\"আগের পর্বে দেখেছিলেন...\"), তারপর নতুন ঘটনায় যাও।"
        )
        ending = (
            "এটি সিরিজের শেষ পর্ব: সব রহস্য খুলে দাও, আবেগঘন সুন্দর সমাপ্তি দাও, শেষে নতুন গল্পের জন্য আরিন্ধী পেজ ফলো করতে বলো।"
            if ep == PLAN.EPISODES
            else "শেষে এক বড় ক্লিফহ্যাঙ্গার রেখে বলো: \"পরের পর্ব দেখতে আরিন্ধী পেজ ফলো করুন।\""
        )
        prompt = (
            NIGHT_PLANNED_PROMPT.replace("__SERIES__", series["title"])
            .replace("__GENRE__", series["genre"])
            .replace("__OUTLINE__", outline)
            .replace("__SOFAR__", sofar)
            .replace("__EP__", str(ep))
            .replace("__BEAT__", beats[ep - 1])
            .replace("__OPENING__", opening)
            .replace("__ENDING__", ending)
            .replace("__CHARS__", series["characters"])
        )
        state = {"planned": True, "idx": idx, "ep": ep, "series_title": series["title"],
                 "characters": series["characters"]}
        return prompt, state

    # পরিকল্পনা শেষ বা নেই: এআই নিজে সিরিজ চালায়
    st = hist.get("night_series")
    if st and not st.get("finished") and st.get("episode", 1) < MAX_EPISODES:
        ep = st["episode"] + 1
        ending = (
            "এটি সিরিজের শেষ পর্ব: সব রহস্য খুলে দাও, সুন্দর ও আবেগঘন সমাপ্তি দাও, "
            "শেষে নতুন গল্পের জন্য পেজ ফলো করতে বলো। finished: true দাও।"
            if ep >= MAX_EPISODES
            else "শেষে আবার এক ক্লিফহ্যাঙ্গার রেখে বলো: \"পরের পর্ব দেখতে আরিন্ধী পেজ ফলো করুন।\""
        )
        prompt = (
            NIGHT_NEXT_PROMPT.replace("__SERIES__", st["series_title"])
            .replace("__SUMMARY__", st["summary"])
            .replace("__EP__", str(ep))
            .replace("__ENDING__", ending)
            .replace("__CHARS__", st["characters"])
        )
        return prompt, dict(st, ep=ep, planned=False)
    return NIGHT_NEW_PROMPT.replace("__HISTORY__", past), None


QUALITY_MORNING = """
লেখার মান (খুব জরুরি):
- পাঠ্যবইয়ের মতো নয়, গল্পকারের মতো বলো: যেন পাশে বসা বন্ধুকে বলছ। "চলুন", "ভাবুন তো", "মজার ব্যাপার কী জানেন?" ধরনের কথা ব্যবহার করো।
- প্রথম বাক্যেই কৌতূহল বা ধাক্কা (উল্টো প্রশ্ন, অবাক করা সংখ্যা)। প্রথম ১০ সেকেন্ডেই দর্শক যেন আটকে যায়।
- রহিম-করিমের ছোট সংলাপ রাখো (যেমন: রহিম বলল, "আজও লোকসান!")। প্রতিটি দৃশ্যে নতুন তথ্য বা মোড় থাকবে, একই কথা ঘুরিয়ে নয়।
- সংখ্যা সহজ ও মিলানো (যেমন ২০০০, ১৫০০, ৫০০), প্রতিটি টিপস আলাদা ও কাজে লাগার মতো, শুধু "ভালো সেবা দিন" ধরনের ফাঁকা উপদেশ নয়।
- ইংরেজি শব্দ লিখো না, বাংলায় লেখো। ভয়েসে পড়তে সুন্দর হবে এমন ছোট বাক্য, মাঝে মাঝে প্রশ্ন।
"""

QUALITY_NIGHT = """
লেখার মান (খুব জরুরি):
- ভয়েসওভারে সংলাপ ও আবেগ বেশি: "সে ফিসফিস করে বলল..." ধরনের নাটকীয় বর্ণনা, প্রতিটি দৃশ্যে একটি নতুন মোড় বা উত্তেজনা।
- শুরুর ৫ সেকেন্ডেই চমক বা প্রশ্ন, যাতে স্ক্রল থামে। শেষ দৃশ্যে এমন ক্লিফহ্যাঙ্গার যেন পরের পর্ব দেখতেই হয়।
- একই চরিত্র একই নামে সব দৃশ্যে। আবেগ বাড়াতে ছোট বাক্য, থেমে থেমে বলার ভঙ্গি।
- সহজ, কথ্য ও সুন্দর বাংলা, বইয়ের কঠিন শব্দ নয়।
"""


def build_prompt(mode, hist):
    prompt, st = _build_prompt(mode, hist)
    return prompt + (QUALITY_MORNING if mode == "morning" else QUALITY_NIGHT), st



def generate_script(mode, hist):
    prompt, state = build_prompt(mode, hist)
    last_err = None
    for attempt in range(4):
        try:
            text = gemini(prompt, use_search=(mode == "night" and state is None and attempt < 2))
            data = extract_json(text)
            scenes = data["scenes"]
            assert len(scenes) >= 6, "দৃশ্য কম"
            for s in scenes:
                assert s["narration"].strip()
                if mode == "morning":
                    v = s.get("visual")
                    s["visual"] = v if isinstance(v, dict) else {}
                    s.setdefault("image_prompt", "")
                else:
                    assert s["image_prompt"].strip()
                s["headline"] = (s.get("headline") or "").strip()
                if mode == "morning" and not s["headline"]:
                    s["headline"] = " ".join(s["narration"].split()[:4])
            data.setdefault("hashtags", [])
            data.setdefault("caption", "")
            data.setdefault("characters", "")
            if state:
                data["characters"] = state["characters"]
            return data, state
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


def plain_image():
    return Image.new("RGB", (W, H), (236, 236, 236) if FMT["fade"] == "white" else (30, 28, 26))


def make_image(prompt, path, seed):
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt[:900])
    for i in range(5):
        try:
            r = requests.get(
                url,
                params={"width": IMG_W, "height": IMG_H, "nologo": "true", "model": IMG_MODEL, "seed": seed + i},
                timeout=150,
            )
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image"):
                tmp = path.with_suffix(".raw")
                tmp.write_bytes(r.content)
                fit_cover(Image.open(tmp)).save(path, quality=92)
                tmp.unlink()
                time.sleep(2)
                return
            print(f"ছবি পাওয়া যায়নি, স্ট্যাটাস {r.status_code}")
        except Exception as e:
            print(f"ছবির সমস্যা: {e}")
        time.sleep(6 * (i + 1))
    print("ছবি আনা যায়নি, সাদামাটা ব্যাকগ্রাউন্ড ব্যবহার হচ্ছে")
    plain_image().save(path, quality=92)


# ---------------------------------------------------------------- font / overlay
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


HEAD_COLORS = [(106, 60, 30), (20, 20, 24), (30, 48, 96), (110, 30, 40)]


def make_overlay(headline, subtitle, path, font_path, hcolor=None):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    dark, halo = (22, 22, 32, 255), (255, 255, 255, 235)

    # বড় শিরোনাম (সকালের কার্টুন ভিডিও)
    if FMT["headline"] and headline:
        for size in (92, 82, 72, 62, 52):
            f = load_font(font_path, size)
            lines = wrap(d, headline, f, W - 160)
            if len(lines) <= 2:
                break
        lh = int(size * 1.3)
        for i, line in enumerate(lines):
            xy = (W / 2, 28 + i * lh)
            if hcolor:  # কার্টুনের সাদামাটা ব্যাকগ্রাউন্ডে রঙিন বোল্ড অক্ষর, আভা ছাড়া
                col = tuple(hcolor) + (255,)
                d.text(xy, line, font=f, fill=col, anchor="ma", stroke_width=2, stroke_fill=col)
            else:
                d.text(xy, line, font=f, fill=halo, anchor="ma", stroke_width=12, stroke_fill=halo)
                d.text(xy, line, font=f, fill=dark, anchor="ma", stroke_width=2, stroke_fill=dark)

    # পেজের ব্যাজ
    if FMT["badge"] == "corner":
        fp = load_font(font_path, 26)
        d.text((W - 22, H - 16), PAGE_NAME, font=fp, fill=(70, 70, 70, 230), anchor="rd",
               stroke_width=3, stroke_fill=(255, 255, 255, 200))
    else:  # ওপরে ডানে "লাইক ও ফলো" ব্যাজ, রিলের মতো
        fb, fs = load_font(font_path, 30), load_font(font_path, 22)
        sub = "লাইক ও ফলো করুন"
        bw = max(d.textlength(PAGE_NAME, font=fb), d.textlength(sub, font=fs)) + 40
        x1 = W - 24
        x0 = x1 - bw
        d.rounded_rectangle((x0, 36, x1, 116), 14, fill=(255, 255, 255, 235))
        d.text(((x0 + x1) / 2, 42), PAGE_NAME, font=fb, fill=(20, 20, 30, 255), anchor="ma")
        d.text(((x0 + x1) / 2, 82), sub, font=fs, fill=(190, 30, 30, 255), anchor="ma")

    # সাবটাইটেল
    if subtitle:
        if FMT["headline"]:  # আড়াআড়ি ভিডিও: নিচে কালো বক্স
            for size in (38, 34, 30, 26):
                f = load_font(font_path, size)
                lines = wrap(d, subtitle, f, W - 220)
                if len(lines) <= 3:
                    break
            lh = int(size * 1.6)
            box_h = lh * len(lines) + 28
            y0 = H - 56 - box_h
            d.rounded_rectangle((90, y0, W - 90, y0 + box_h), 20, fill=(0, 0, 0, 165))
            for i, line in enumerate(lines):
                d.text((W / 2, y0 + 14 + i * lh), line, font=f, fill="white", anchor="ma")
        else:  # রিল: সাদা অক্ষর, কালো কিনারা, নিচে হালকা ছায়া
            top = int(H * 0.55)
            for y in range(top, H):
                a = int(150 * (y - top) / (H - top))
                d.line([(0, y), (W, y)], fill=(0, 0, 0, a))
            for size in (46, 42, 38, 34):
                f = load_font(font_path, size)
                lines = wrap(d, subtitle, f, W - 90)
                if len(lines) <= 3:
                    break
            lh = int(size * 1.45)
            y0 = int(H * 0.82) - lh * len(lines)
            for i, line in enumerate(lines):
                d.text((W / 2, y0 + i * lh), line, font=f, fill="white", anchor="ma",
                       stroke_width=5, stroke_fill=(0, 0, 0, 255))
    img.save(path)


# ---------------------------------------------------------------- voice / video
def split_sentences(text):
    parts = re.split(r"(?<=[।?!])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def synth(text, path, voice):
    async def run():
        await edge_tts.Communicate(text, voice, rate=VOICE_RATE).save(str(path))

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


def motion_expr(motion, frames):
    """ক্যামেরা-নড়াচড়া: ০ জুম-ইন, ১ জুম-আউট, ২ বাঁ থেকে ডানে, ৩ ডান থেকে বাঁয়ে"""
    cy = "ih/2-(ih/zoom/2)"
    if motion == 0:
        return f"1+0.07*on/{frames}", "iw/2-(iw/zoom/2)", cy
    if motion == 1:
        return f"1.07-0.07*on/{frames}", "iw/2-(iw/zoom/2)", cy
    if motion == 2:
        return "1.12", f"(iw-iw/zoom)*on/{frames}", cy
    return "1.12", f"(iw-iw/zoom)*(1-on/{frames})", cy


def make_clip(image, overlay, audio, dur, out, motion, first):
    total = dur + 0.35
    frames = int(math.ceil(total * FPS))
    z, x, y = motion_expr(motion, frames)
    bg = (
        f"[0:v]scale={W * 3 // 2}:{H * 3 // 2},zoompan=z='{z}':x='{x}':y='{y}'"
        f":d={frames}:s={W}x{H}:fps={FPS}"
    )
    ov = "[1:v]format=rgba"
    if first:  # নতুন দৃশ্যের শুরুতে ফেড-ইন
        bg += f",fade=t=in:st=0:d=0.5:color={FMT['fade']}"
        if FMT["headline"]:
            ov += ",fade=t=in:st=0.2:d=0.5:alpha=1"
    graph = f"{bg}[bg];{ov}[ov];[bg][ov]overlay=0:0:format=auto,format=yuv420p[v]"
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(image),
        "-loop", "1", "-framerate", str(FPS), "-t", f"{total:.2f}", "-i", str(overlay),
        "-i", str(audio),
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


# ---------------------------------------------------------------- ব্যাকগ্রাউন্ড মিউজিক (নিজে বানানো, কপিরাইট-মুক্ত)
MUSIC_VOL = float(os.environ.get("MUSIC_VOL", "0.16"))
NOTE = {"C3": 130.81, "D3": 146.83, "E3": 164.81, "F3": 174.61, "G3": 196.0, "A3": 220.0, "B3": 246.94,
        "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.0, "A4": 440.0, "B4": 493.88, "C5": 523.25}
CHORDS = {  # মাঝারি লয়ের হালকা সুর: সকাল = উজ্জ্বল, রাত = গম্ভীর
    "morning": [("C3", "E3", "G3", "E4"), ("A3", "C4", "E4", "C5"), ("F3", "A3", "C4", "A4"), ("G3", "B3", "D4", "B4")],
    "night": [("A3", "C4", "E4", "A4"), ("F3", "A3", "C4", "F4"), ("C3", "E3", "G3", "C4"), ("G3", "B3", "D4", "G4")],
}


def make_music(path, dur, mode):
    """সুর বানিয়ে wav ফাইলে রাখে। numpy না থাকলে False ফেরত দেয়।"""
    try:
        import numpy as np
    except ImportError:
        return False
    sr = 44100
    bpm = 96 if mode == "morning" else 66
    beat = 60 / bpm
    n = int((dur + 2) * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)
    bar = beat * 4
    chords = CHORDS[mode]
    for b in range(int((dur + 2) / bar) + 1):
        ch = chords[b % 4]
        t0 = b * bar
        i0, i1 = int(t0 * sr), min(n, int((t0 + bar + 0.6) * sr))
        if i0 >= n:
            break
        tt = t[i0:i1] - t0
        env = np.minimum(1, tt / 0.5) * np.exp(-0.18 * tt)
        for nm in ch[:3]:  # নরম প্যাড
            f = NOTE[nm]
            out[i0:i1] += 0.10 * env * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt))
        for k in range(8 if mode == "morning" else 4):  # ছোট আরপেজিও
            nt = k * (bar / (8 if mode == "morning" else 4))
            m0 = int((t0 + nt) * sr)
            m1 = min(n, m0 + int(1.2 * sr))
            if m0 >= n:
                break
            ttn = t[m0:m1] - (t0 + nt)
            f = NOTE[ch[(k * 3 + 1) % 4]] * (2 if mode == "morning" else 1)
            out[m0:m1] += 0.07 * np.exp(-3.2 * ttn) * np.sin(2 * np.pi * f * ttn)
        if mode == "morning":  # নরম বাস
            ib1 = min(n, i0 + int(bar * sr))
            tb = t[i0:ib1] - t0
            out[i0:ib1] += 0.12 * np.sin(2 * np.pi * (NOTE[ch[0]] / 2) * tb) * (0.6 + 0.4 * np.sin(2 * np.pi * tb / beat) ** 2)
    out /= max(1e-6, np.abs(out).max())
    fade = int(2 * sr)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    import wave
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((out * 32000).astype("<i2").tobytes())
    return True


def add_music(video, out, mode):
    """ভয়েসের নিচে মিউজিক মেশায়; ভয়েস চলার সময় মিউজিক আরও কমে (ducking)।"""
    wav = WORK / "music.wav"
    try:
        if not make_music(wav, probe(video), mode):
            print("numpy নেই, মিউজিক বাদ")
            shutil.copy(video, out)
            return
        graph = (
            f"[1:a]volume={MUSIC_VOL},aecho=0.8:0.6:60:0.25[m];"
            "[0:a]asplit=2[v][sc];[m][sc]sidechaincompress=threshold=0.04:ratio=4:attack=20:release=400[md];"
            "[v][md]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(wav),
             "-filter_complex", graph, "-map", "0:v", "-map", "[a]", "-c:v", "copy",
             "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)],
            check=True,
        )
        print("মিউজিক যোগ হলো")
    except Exception as e:
        print("মিউজিক ব্যর্থ, ছাড়াই চলছে:", e)
        shutil.copy(video, out)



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
            timeout=1800,
        )
    print("Facebook উত্তর:", r.status_code, r.text[:500])
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------- main
def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "morning"
    if mode not in FORMATS:
        sys.exit("ব্যবহার: python main.py morning|night")
    configure(mode)
    dry = os.environ.get("DRY_RUN", "").lower() in ("1", "true", "yes")

    need = ["GEMINI_API_KEY"] + ([] if dry else ["FB_PAGE_ID", "FB_PAGE_TOKEN"])
    missing = [k for k in need if not os.environ.get(k)]
    if missing:
        sys.exit("এই Secret/Environment গুলো নেই: " + ", ".join(missing))

    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir()

    hist = load_history()
    script, state = generate_script(mode, hist)
    title = script["title"].strip()
    episode = 1
    if mode == "night":
        episode = state["ep"] if state else 1
        series = (state or {}).get("series_title") or script.get("series_title") or title
        title = f"{title} | পর্ব {episode}"
    print("শিরোনাম:", title, "| দৃশ্য:", len(script["scenes"]))

    font_path = find_font()
    if not features.check("raqm"):
        print("সতর্কতা: raqm নেই, বাংলা যুক্তাক্ষর ভেঙে যেতে পারে")

    scenes = script["scenes"]
    chars = script.get("characters", "").strip()
    seed = random.randint(1, 10**6)
    if mode == "night":  # একই সিরিজের সব পর্বে একই seed, যাতে মুখ-চেহারা কাছাকাছি থাকে
        seed = sum(ord(ch) * (n + 1) for n, ch in enumerate(series)) % 900000 + 1
    images = []
    for i, s in enumerate(scenes):
        p = WORK / f"scene{i}.jpg"
        if mode == "morning" and toon is not None:  # নিজে আঁকা কার্টুন: চরিত্র সব দৃশ্যে হুবহু এক
            try:
                toon.render(s.get("visual") or {}, font_path, seed=i).convert("RGB").save(p, quality=95)
                images.append(p)
                print(f"কার্টুন দৃশ্য {i + 1}/{len(scenes)} আঁকা হলো")
                continue
            except Exception as e:  # একটি দৃশ্যে ভুল স্পেক হলে ভিডিও আটকাবে না
                print(f"কার্টুন আঁকা ব্যর্থ ({e}), ডিফল্ট দৃশ্য দিচ্ছি")
                toon.render({}, font_path, seed=i).convert("RGB").save(p, quality=95)
                images.append(p)
                continue
        full = (
            f"{STYLES[mode]}. Recurring characters (keep identical faces, hair and clothes in every picture): "
            f"{chars}. Scene: {s['image_prompt']}"
        )
        make_image(full, p, seed)
        images.append(p)
        print(f"ছবি {i + 1}/{len(scenes)} তৈরি")

    voice = VOICES[mode]
    clips, k = [], 0
    for si, scene in enumerate(scenes):
        for j, sent in enumerate(split_sentences(scene["narration"])):
            audio = WORK / f"a{k}.mp3"
            synth(sent, audio, voice)
            dur = probe(audio)
            ov = WORK / (f"o{si}_{j}.png" if SUBS else f"o{si}.png")
            if not ov.exists():
                make_overlay(scene["headline"], sent if SUBS else "", ov, font_path,
                             hcolor=HEAD_COLORS[si % 4] if (mode == "morning" and toon is not None) else None)
            clip = WORK / f"c{k}.mp4"
            motion = (si % 2) if mode == "morning" else (si % 4)
            make_clip(images[si], ov, audio, dur, clip, motion=motion, first=(j == 0))
            clips.append(clip)
            k += 1
    concat(clips, WORK / "voice_only.mp4")
    add_music(WORK / "voice_only.mp4", OUT, mode)
    print(f"ভিডিও তৈরি: {OUT} ({probe(OUT):.0f} সেকেন্ড)")

    tags = " ".join(script.get("hashtags", [])[:8])
    caption = f"{script['caption'].strip()}\n\n{tags}\n\n🤖 ভিডিওটি এআই দিয়ে তৈরি।".strip()

    if dry:
        print("DRY_RUN: পোস্ট করা হয়নি।\n", caption)
        return
    post_video(OUT, title, caption)
    if state and state.get("planned"):  # পরিকল্পনার পরের দিনে যাও (ব্যর্থ হলে একই দিন আবার আসবে)
        hist[f"{mode}_index"] = state["idx"] + 1
    elif mode == "night":  # স্বাধীন মোডে সিরিজের অবস্থা সেভ
        hist["night_series"] = {
            "series_title": series,
            "episode": episode,
            "summary": script.get("summary") or (state or {}).get("summary", ""),
            "characters": chars,
            "finished": bool(script.get("finished")) or episode >= MAX_EPISODES,
        }
    save_history(hist, mode, title)
    print("পোস্ট সম্পন্ন।")


if __name__ == "__main__":
    main()
