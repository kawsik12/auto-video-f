"""প্রতি ঘণ্টায় বাংলা খবর: RSS থেকে নতুন খবর বেছে Gemini দিয়ে সংক্ষেপ লিখে পেজে পোস্ট।
ব্যবহার: python news.py   (DRY_RUN=1 দিলে পোস্ট না করে শুধু দেখায়)"""
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

PAGE_NAME = "আরিন্ধী"
GRAPH_VERSION = os.environ.get("GRAPH_VERSION", "v27.0")
HISTORY = Path("news_history.json")
MAX_KEEP = 400
FEEDS = [
    # (উৎসের নাম, RSS লিংক)
    ("গুগল নিউজ বাংলাদেশ", "https://news.google.com/rss?hl=bn&gl=BD&ceid=BD:bn"),
    ("গুগল নিউজ বিশ্ব", "https://news.google.com/rss/headlines/section/topic/WORLD?hl=bn&gl=BD&ceid=BD:bn"),
    ("গুগল নিউজ খেলা", "https://news.google.com/rss/headlines/section/topic/SPORTS?hl=bn&gl=BD&ceid=BD:bn"),
    ("গুগল নিউজ প্রযুক্তি", "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=bn&gl=BD&ceid=BD:bn"),
]
# ঘণ্টা অনুযায়ী কোন ধরনের খবর (ঢাকার সময়ে ঘণ্টা ÷ ফিড সংখ্যা): প্রধানত বাংলাদেশ
ROTATION = [0, 0, 1, 0, 2, 0, 3, 0]
MODELS = [os.environ.get("GEMINI_MODEL", ""), "gemini-flash-latest", "gemini-2.5-flash", "gemini-2.0-flash"]

PROMPT = """তুমি একটি বাংলা নিউজ পেজের সম্পাদক। নিচের খবরের শিরোনাম থেকে ফেসবুক পোস্ট লেখো।
শিরোনাম: {title}
উৎস: {source}
নিয়ম:
- শুধু শিরোনামে যা আছে তার ওপর ভিত্তি করে লেখো। নিজে কোনো তথ্য, সংখ্যা, নাম বা কারণ বানাবে না।
- ২-৩টি ছোট বাক্যে সহজ বাংলায় সারকথা, নিরপেক্ষ ভাষায়। রাজনৈতিক পক্ষপাত, গুজব, উসকানি, সাম্প্রদায়িক বা কারও চরিত্রহনন নয়।
- মৃত্যু/দুর্ঘটনার খবরে সংবেদনশীল ভাষা, চটকদার নয়।
- শুরুতে একটি উপযুক্ত ইমোজি। শেষে ১-২টি বাংলা হ্যাশট্যাগ।
- ভেতরে লিংক বা উৎসের নাম লিখো না (আমরা আলাদা যোগ করব)।
- যদি শিরোনামটি বিজ্ঞাপন, গুজব বা অস্পষ্ট হয়, শুধু SKIP লেখো।
শুধু পোস্টের লেখা দাও।"""


def load_history():
    try:
        return json.loads(HISTORY.read_text(encoding="utf-8"))
    except Exception:
        return {"posted": []}


def fetch(feed_url):
    r = requests.get(feed_url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    items = []
    for it in ET.fromstring(r.content).iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        src = it.find("source")
        source = (src.text if src is not None and src.text else "").strip()
        if source and title.endswith(" - " + source):  # শিরোনামের শেষের উৎস কেটে ফেলি
            title = title[: -len(source) - 3].strip()
        if title and link:
            items.append({"title": title, "link": link, "source": source or "অনলাইন সংবাদমাধ্যম"})
    return items


def norm(t):
    return re.sub(r"[\s\W_]+", "", t.lower())[:60]


def gemini(prompt):
    key = os.environ["GEMINI_API_KEY"]
    last = None
    for rnd in range(3):
        for m in [x for x in MODELS if x]:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"
            try:
                r = requests.post(url, params={"key": key}, timeout=90,
                                  json={"contents": [{"parts": [{"text": prompt}]}]})
            except requests.RequestException as e:
                last = e
                continue
            if r.status_code == 200:
                try:
                    return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                except Exception as e:
                    last = e
                    continue
            last = f"{m}: {r.status_code}"
        time.sleep(10 * (rnd + 1))
    raise RuntimeError(f"Gemini ব্যর্থ: {last}")


def post(message, link):
    r = requests.post(
        f"https://graph.facebook.com/{GRAPH_VERSION}/{os.environ['FB_PAGE_ID']}/feed",
        data={"message": message, "link": link, "access_token": os.environ["FB_PAGE_TOKEN"]},
        timeout=60,
    )
    print("Facebook উত্তর:", r.status_code, r.text[:300])
    r.raise_for_status()


def main():
    dry = os.environ.get("DRY_RUN", "").lower() in ("1", "true", "yes")
    need = ["GEMINI_API_KEY"] + ([] if dry else ["FB_PAGE_ID", "FB_PAGE_TOKEN"])
    missing = [k for k in need if not os.environ.get(k)]
    if missing:
        sys.exit("এই Secret গুলো নেই: " + ", ".join(missing))

    hist = load_history()
    seen = set(hist["posted"])
    hour = int(os.environ.get("NEWS_HOUR", time.strftime("%H", time.gmtime(time.time() + 6 * 3600))))
    order = [ROTATION[hour % len(ROTATION)]] + [i for i in range(len(FEEDS))]
    chosen = None
    for fi in dict.fromkeys(order):
        name, url = FEEDS[fi]
        try:
            items = fetch(url)
        except Exception as e:
            print(f"ফিড ব্যর্থ ({name}): {e}")
            continue
        for it in items[:25]:
            if norm(it["title"]) in seen:
                continue
            chosen = it
            break
        if chosen:
            break
    if not chosen:
        print("নতুন খবর পাওয়া যায়নি।")
        return
    print("বেছে নেওয়া খবর:", chosen["title"], "|", chosen["source"])

    text = gemini(PROMPT.format(title=chosen["title"], source=chosen["source"]))
    if text.strip().upper().startswith("SKIP"):
        print("সম্পাদক বাদ দিল:", chosen["title"])
        hist["posted"].append(norm(chosen["title"]))
        hist["posted"] = hist["posted"][-MAX_KEEP:]
        if not dry:
            HISTORY.write_text(json.dumps(hist, ensure_ascii=False), encoding="utf-8")
        return
    message = f"{text}\n\n📰 সূত্র: {chosen['source']}\n🔔 {PAGE_NAME} পেজ ফলো করুন, প্রতি ঘণ্টায় নতুন খবর।"
    print(message)
    if dry:
        print("DRY_RUN: পোস্ট করা হয়নি।")
        return
    post(message, chosen["link"])
    hist["posted"].append(norm(chosen["title"]))
    hist["posted"] = hist["posted"][-MAX_KEEP:]
    HISTORY.write_text(json.dumps(hist, ensure_ascii=False), encoding="utf-8")
    print("পোস্ট সম্পন্ন।")


if __name__ == "__main__":
    main()
