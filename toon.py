# -*- coding: utf-8 -*-
"""
কার্টুন দৃশ্য আঁকার ইঞ্জিন (সকালের ভিডিওর জন্য)।

রহিম, করিম ও শিক্ষক-মামা এখানে কোড দিয়ে আঁকা হয়, তাই প্রতিটা দৃশ্যে ও প্রতিদিন হুবহু এক চেহারা থাকে।
এআই শুধু দৃশ্যের বর্ণনা (কে কোথায়, কী ভঙ্গিতে, কী জিনিস) দেয়, আঁকে এই ফাইল।
"""
import math
import random

from PIL import Image, ImageDraw, ImageFont, features

W0, H0, S = 1280, 720, 2          # আঁকার মাপ (২ গুণ বড় করে এঁকে ছোট করা হয়, মসৃণ রেখার জন্য)
BG = (236, 236, 236)
INK = (36, 36, 42)
WHITE = (252, 252, 252)
WOOD = (178, 124, 80)
WOOD_D = (128, 86, 52)
TIN = (150, 160, 168)
TIN_L = (186, 194, 200)
GLASS = (190, 222, 238, 210)
TEA = (150, 84, 40)
GREEN_NOTE = (120, 176, 120)
RED = (200, 70, 60)
GREEN = (70, 160, 90)
YELLOW = (236, 190, 60)
SKIN = WHITE

CUSTOMER_SHIRTS = [(150, 150, 156), (176, 98, 70), (120, 140, 178), (206, 176, 124), (92, 96, 108), (150, 110, 150)]

PEOPLE = {
    "rahim": dict(shirt=(96, 154, 96), hair="bald", extra=[]),
    "karim": dict(shirt=(72, 112, 176), hair="short", extra=["scarf"]),
    "uncle": dict(shirt=(238, 238, 240), hair="grey", extra=["glasses", "tie"]),
}

# হাতের ভঙ্গি: (বাম হাত: উপরের অংশ, নিচের অংশ), (ডান হাত: ...)। কোণ ০=সোজা নিচে, ৯০=পাশে সমান্তরাল, ১৮০=সোজা ওপরে
POSES = {
    "stand": ((12, 6), (12, 6)),
    "wave": ((12, 6), (130, 165)),
    "hands_up": ((150, 176), (150, 176)),
    "cheer": ((160, 172), (160, 172)),
    "point": ((12, 6), (96, 92)),
    "pour": ((28, 38), (68, 108)),
    "hold": ((42, 100), (42, 100)),
    "count": ((42, 100), (42, 100)),
    "shrug": ((56, 78), (56, 78)),
    "think": ((12, 6), (34, 204)),
    "cross": ((30, -72), (30, -72)),
    "hips": ((46, -22), (46, -22)),
    "serve": ((20, 40), (62, 96)),
    "push": ((70, 92), (70, 92)),
}
MOODS = {"happy", "sad", "worried", "angry", "surprised", "tired", "thinking", "neutral"}

_font_cache = {}


def font(path, size):
    key = (path, size)
    if key not in _font_cache:
        engine = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
        _font_cache[key] = ImageFont.truetype(path, size, layout_engine=engine)
    return _font_cache[key]


class Canvas:
    def __init__(self, font_path, bg=BG):
        self.fp = font_path
        self.img = Image.new("RGB", (W0 * S, H0 * S), bg)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def _p(self, pts):
        return [(x * S, y * S) for x, y in pts]

    def line(self, pts, w=5, fill=INK):
        self.d.line(self._p(pts), fill=fill, width=max(1, int(w * S)), joint="curve")

    def poly(self, pts, fill=None, outline=INK, w=4):
        if fill is not None:
            self.d.polygon(self._p(pts), fill=fill)
        if outline is not None:
            self.line(list(pts) + [pts[0]], w, outline)

    def rect(self, x0, y0, x1, y1, fill=None, outline=INK, w=4, r=0):
        box = [x0 * S, y0 * S, x1 * S, y1 * S]
        if r:
            self.d.rounded_rectangle(box, r * S, fill=fill, outline=outline, width=int(w * S) if outline else 0)
        else:
            self.d.rectangle(box, fill=fill, outline=outline, width=int(w * S) if outline else 0)

    def ell(self, x0, y0, x1, y1, fill=None, outline=INK, w=4):
        self.d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=fill, outline=outline,
                       width=int(w * S) if outline else 0)

    def circ(self, x, y, r, fill=None, outline=INK, w=4):
        self.ell(x - r, y - r, x + r, y + r, fill, outline, w)

    def arc(self, x0, y0, x1, y1, a0, a1, w=4, fill=INK):
        self.d.arc([x0 * S, y0 * S, x1 * S, y1 * S], a0, a1, fill=fill, width=max(1, int(w * S)))

    def text(self, x, y, s, size=30, fill=INK, anchor="mm", bold=True):
        f = font(self.fp, size * S)
        self.d.text((x * S, y * S), s, font=f, fill=fill, anchor=anchor,
                    stroke_width=int(1.2 * S) if bold else 0, stroke_fill=fill)

    def text_w(self, s, size):
        return self.d.textlength(s, font=font(self.fp, size * S)) / S

    def done(self):
        return self.img.resize((W0, H0), Image.LANCZOS)


# ------------------------------------------------------------------ মানুষ
def _arm(c, sx, sy, upper, fore, side, k, w=5):
    """side: +1 = পর্দার ডানদিকের হাত, -1 = বাম"""
    a1, a2 = math.radians(upper), math.radians(fore)
    ex, ey = sx + side * math.sin(a1) * 52 * k, sy + math.cos(a1) * 52 * k
    hx, hy = ex + side * math.sin(a2) * 48 * k, ey + math.cos(a2) * 48 * k
    c.line([(sx, sy), (ex, ey), (hx, hy)], w * k ** 0.5)
    c.circ(hx, hy, 5.5 * k, fill=SKIN, w=3)
    return hx, hy


def _face(c, cx, cy, r, mood, facing, k):
    sh = facing * 3 * k
    ey = cy - 4 * k
    ex = 12 * k
    big = 1.35 if mood == "surprised" else 1.0
    if mood == "tired":
        for sx in (-1, 1):
            c.line([(cx + sx * ex + sh - 5 * k, ey), (cx + sx * ex + sh + 5 * k, ey)], 3)
            c.arc(cx + sx * ex + sh - 5 * k, ey + 2 * k, cx + sx * ex + sh + 5 * k, ey + 12 * k, 20, 160, 2, (120, 120, 130))
    else:
        for sx in (-1, 1):
            c.circ(cx + sx * ex + sh, ey, 3.4 * k * big, fill=INK, outline=None)
    by = ey - 10 * k
    if mood in ("worried", "sad"):
        c.line([(cx - ex + sh - 6 * k, by + 3 * k), (cx - ex + sh + 5 * k, by - 3 * k)], 3)
        c.line([(cx + ex + sh + 6 * k, by + 3 * k), (cx + ex + sh - 5 * k, by - 3 * k)], 3)
    elif mood == "angry":
        c.line([(cx - ex + sh - 6 * k, by - 4 * k), (cx - ex + sh + 6 * k, by + 3 * k)], 4)
        c.line([(cx + ex + sh + 6 * k, by - 4 * k), (cx + ex + sh - 6 * k, by + 3 * k)], 4)
    elif mood == "surprised":
        c.line([(cx - ex + sh - 5 * k, by - 4 * k), (cx - ex + sh + 5 * k, by - 4 * k)], 3)
        c.line([(cx + ex + sh - 5 * k, by - 4 * k), (cx + ex + sh + 5 * k, by - 4 * k)], 3)
    elif mood == "thinking":
        c.line([(cx + ex + sh - 5 * k, by - 5 * k), (cx + ex + sh + 5 * k, by - 2 * k)], 3)
    my = cy + 16 * k
    if mood == "happy":
        c.arc(cx - 14 * k + sh, my - 12 * k, cx + 14 * k + sh, my + 10 * k, 15, 165, 3.5)
    elif mood in ("sad", "worried", "tired"):
        c.arc(cx - 12 * k + sh, my + 2 * k, cx + 12 * k + sh, my + 24 * k, 195, 345, 3.5)
    elif mood == "angry":
        c.arc(cx - 13 * k + sh, my + 3 * k, cx + 13 * k + sh, my + 23 * k, 195, 345, 4)
    elif mood == "surprised":
        c.circ(cx + sh, my + 3 * k, 6.5 * k, fill=(90, 60, 60), w=3)
    elif mood == "thinking":
        c.line([(cx - 8 * k + sh, my + 4 * k), (cx + 9 * k + sh, my + 1 * k)], 3.5)
    else:
        c.line([(cx - 9 * k + sh, my + 2 * k), (cx + 9 * k + sh, my + 2 * k)], 3.5)
    if mood in ("worried", "tired", "surprised"):
        for dx, dy in ((r + 8 * k, -r * 0.5), (-r - 10 * k, -r * 0.2), (r + 14 * k, r * 0.1)):
            px, py = cx + dx, cy + dy
            c.poly([(px, py - 9 * k), (px - 5 * k, py + 2 * k), (px + 5 * k, py + 2 * k)], fill=(150, 200, 235), outline=None)
            c.circ(px, py + 3 * k, 5 * k, fill=(150, 200, 235), outline=None)


def _hair(c, cx, cy, r, kind, seed):
    if kind == "short":
        c.d.pieslice([(cx - r - 1) * S, (cy - r - 4) * S, (cx + r + 1) * S, (cy + r - 6) * S], 188, 352, fill=INK)
    elif kind == "grey":
        c.d.pieslice([(cx - r - 1) * S, (cy - r - 3) * S, (cx + r + 1) * S, (cy + r - 14) * S], 190, 350, fill=(150, 150, 156))
    elif kind == "spiky":
        rnd = random.Random(seed)
        for i in range(5):
            a = math.radians(205 + i * 32)
            x0, y0 = cx + math.cos(a) * r, cy + math.sin(a) * r
            c.line([(x0, y0), (x0 + math.cos(a) * 12 + rnd.uniform(-3, 3), y0 + math.sin(a) * 12)], 4)
    elif kind == "cap":
        c.d.pieslice([(cx - r - 2) * S, (cy - r - 6) * S, (cx + r + 2) * S, (cy + r - 8) * S], 185, 355, fill=(90, 110, 130), outline=INK, width=3 * S)


def person(c, x, base_y, who="customer", pose="stand", mood="neutral", scale=1.0, facing=1, idx=0, apron=False):
    k = scale
    info = PEOPLE.get(who)
    if info is None:
        shirt = CUSTOMER_SHIRTS[idx % len(CUSTOMER_SHIRTS)]
        hair = ["bald", "short", "spiky", "cap"][idx % 4]
        info = dict(shirt=shirt, hair=hair, extra=[])
    pose = pose if pose in POSES else "stand"
    mood = mood if mood in MOODS else "neutral"
    r = 36 * k
    hy = base_y - 272 * k
    sy = hy + r + 12 * k
    hip = sy + 112 * k
    # ছায়া
    c.ell(x - 52 * k, base_y - 7 * k, x + 52 * k, base_y + 9 * k, fill=(208, 208, 208), outline=None)
    # পা
    c.line([(x - 6 * k, hip), (x - 24 * k, base_y)], 5 * k ** 0.5)
    c.line([(x + 6 * k, hip), (x + 24 * k, base_y)], 5 * k ** 0.5)
    c.line([(x - 24 * k, base_y), (x - 38 * k, base_y)], 5 * k ** 0.5)
    c.line([(x + 24 * k, base_y), (x + 38 * k, base_y)], 5 * k ** 0.5)
    # হাত (শরীরের আগে সরু রেখা)
    (lu, lf), (ru, rf) = POSES[pose]
    if facing < 0:
        (lu, lf), (ru, rf) = (ru, rf), (lu, lf)
    _arm(c, x - 18 * k, sy + 10 * k, lu, lf, -1, k)
    # শার্ট
    sh = info["shirt"]
    c.poly([(x - 19 * k, sy), (x + 19 * k, sy), (x + 16 * k, hip + 6 * k), (x - 16 * k, hip + 6 * k)], fill=sh, w=4)
    if apron:
        c.poly([(x - 15 * k, sy + 40 * k), (x + 15 * k, sy + 40 * k), (x + 18 * k, hip + 44 * k), (x - 18 * k, hip + 44 * k)],
               fill=(214, 190, 150), w=3)
    if "tie" in info["extra"]:
        c.poly([(x, sy + 2 * k), (x - 6 * k, sy + 16 * k), (x, sy + 62 * k), (x + 6 * k, sy + 16 * k)], fill=(110, 112, 124), w=3)
    if "scarf" in info["extra"]:
        c.poly([(x - 20 * k, sy), (x + 20 * k, sy), (x + 8 * k, sy + 12 * k), (x + 13 * k, sy + 62 * k), (x + 2 * k, sy + 60 * k), (x - 7 * k, sy + 12 * k)],
               fill=(232, 138, 52), w=3)
    _arm(c, x + 18 * k, sy + 10 * k, ru, rf, 1, k)
    # গলা ও মাথা
    c.line([(x, hy + r - 2 * k), (x, sy + 2 * k)], 5 * k ** 0.5)
    c.circ(x, hy, r, fill=SKIN, w=5 * k ** 0.5)
    _hair(c, x, hy, r, info["hair"], idx + 7)
    _face(c, x, hy, r, mood, facing, k)
    if "glasses" in info["extra"]:
        for sx in (-1, 1):
            c.circ(x + sx * 12 * k + facing * 3 * k, hy - 4 * k, 10 * k, fill=(255, 255, 255, 60), w=3)
        c.line([(x - 2 * k + facing * 3 * k, hy - 4 * k), (x + 2 * k + facing * 3 * k, hy - 4 * k)], 3)
    return hy


# ------------------------------------------------------------------ পটভূমি
def stall(c, cx, k=1.0, sign=None):
    """টিনের চালার দোকান। ফেরত দেয় কাউন্টারের ওপরের y।"""
    roof_t, roof_b = 112, 178
    c.rect(cx - 232 * k, roof_b, cx + 232 * k, 500, fill=(204, 172, 134), outline=None)            # পেছনের দেয়াল
    c.rect(cx - 232 * k, roof_b, cx + 232 * k, 226, fill=(120, 164, 160), outline=None)             # ওপরে সবুজাভ পর্দা
    for x in (cx - 232 * k, cx + 218 * k):                                                           # খুঁটি
        c.rect(x, roof_b - 6, x + 14 * k, 640, fill=WOOD, w=4)
    c.poly([(cx - 282 * k, roof_b), (cx - 232 * k, roof_t), (cx + 232 * k, roof_t), (cx + 282 * k, roof_b)], fill=TIN, w=5)
    for i in range(1, 4):
        y = roof_t + i * (roof_b - roof_t) / 4
        c.line([(cx - 282 * k + 12 * i * k, y), (cx + 282 * k - 12 * i * k, y)], 2.5, TIN_L if i % 2 else (110, 118, 126))
    c.line([(cx - 282 * k, roof_b + 4), (cx + 282 * k, roof_b + 4)], 4, (96, 104, 112))
    top = 500
    c.rect(cx - 250 * k, top, cx + 250 * k, top + 22, fill=WOOD_D, w=4)                              # কাউন্টারের মাথা
    c.rect(cx - 240 * k, top + 22, cx + 240 * k, 640, fill=WOOD, w=4)                                # সামনের তক্তা
    n = max(3, int(8 * k))
    for i in range(1, n):
        x = cx - 240 * k + i * 480 * k / n
        c.line([(x, top + 26), (x, 636)], 2.5, WOOD_D)
    if sign:
        w = max(c.text_w(sign, 26) + 30, 120)
        c.rect(cx - w / 2, 214, cx + w / 2, 254, fill=(250, 244, 226), r=6, w=3)
        c.text(cx, 234, sign, 26)
    return top


def shopfront(c, cx=640, sign=None):
    """দোকানের সামনের অংশ: ডোরাকাটা চাঁদোয়া, তাক"""
    c.rect(150, 150, 1130, 560, fill=(214, 196, 164), outline=None)
    n = 12
    for i in range(n):
        col = (210, 96, 80) if i % 2 == 0 else (250, 244, 232)
        x0 = 130 + i * (1020 / n)
        c.poly([(x0, 114), (x0 + 1020 / n, 114), (x0 + 1020 / n + 4, 184), (x0 - 4, 184)], fill=col, w=3)
    for y in (300, 420):
        c.rect(190, y, 1090, y + 14, fill=WOOD, w=3)
    c.rect(150, 540, 1130, 562, fill=WOOD_D, w=4)
    c.rect(170, 562, 1110, 640, fill=WOOD, w=4)
    if sign:
        w = max(c.text_w(sign, 30) + 40, 160)
        c.rect(cx - w / 2, 204, cx + w / 2, 250, fill=(250, 244, 226), r=8, w=3)
        c.text(cx, 227, sign, 30)
    return 540


# ------------------------------------------------------------------ জিনিসপত্র (x, y = নিচের মাঝখান)
def p_kettle(c, x, y, k, label):
    c.rect(x - 38 * k, y - 14 * k, x + 38 * k, y, fill=(70, 70, 76), r=4, w=3)           # চুলা
    c.ell(x - 28 * k, y - 66 * k, x + 28 * k, y - 14 * k, fill=(172, 178, 184), w=4)
    c.ell(x - 10 * k, y - 76 * k, x + 10 * k, y - 62 * k, fill=(150, 156, 162), w=3)
    c.poly([(x + 22 * k, y - 44 * k), (x + 50 * k, y - 62 * k), (x + 46 * k, y - 66 * k), (x + 20 * k, y - 54 * k)], fill=(172, 178, 184), w=3)
    c.arc(x - 38 * k, y - 76 * k, x - 6 * k, y - 36 * k, 180, 330, 4)
    for i in (-1, 0, 1):
        c.line([(x + i * 8 * k, y - 84 * k), (x + i * 8 * k + 5 * k, y - 96 * k), (x + i * 8 * k - 3 * k, y - 108 * k)], 2.5, (150, 150, 160))


def p_cups(c, x, y, k, label, n=4):
    n = max(2, min(n, 6))
    x0 = x - (n - 1) * 15 * k
    for i in range(n):
        cx = x0 + i * 30 * k
        c.rect(cx - 11 * k, y - 36 * k, cx + 11 * k, y, fill=GLASS, w=3)
        c.rect(cx - 9 * k, y - 22 * k, cx + 9 * k, y - 2, fill=TEA, outline=None)


def p_money(c, x, y, k, label):
    for i, (dx, dy) in enumerate(((-6, 0), (4, -8), (-2, -16))):
        c.rect(x - 38 * k + dx * k, y - 22 * k + dy * k, x + 38 * k + dx * k, y + dy * k, fill=GREEN_NOTE, r=3, w=3)
    c.text(x - 2 * k, y - 28 * k, "৳", int(22 * k), (60, 110, 60))


def p_coins(c, x, y, k, label):
    for j, h in enumerate((3, 5, 2)):
        bx = x - 34 * k + j * 34 * k
        for i in range(h):
            c.ell(bx - 14 * k, y - 10 * k - i * 8 * k, bx + 14 * k, y - 2 * k - i * 8 * k, fill=YELLOW, w=3)


def p_ledger(c, x, y, k, label):
    c.poly([(x - 56 * k, y - 8 * k), (x - 4 * k, y - 2 * k), (x - 4 * k, y - 50 * k), (x - 56 * k, y - 56 * k)], fill=(250, 246, 232), w=3)
    c.poly([(x + 56 * k, y - 8 * k), (x + 4 * k, y - 2 * k), (x + 4 * k, y - 50 * k), (x + 56 * k, y - 56 * k)], fill=(250, 246, 232), w=3)
    for i in range(4):
        c.line([(x - 48 * k, y - 16 * k - i * 10 * k), (x - 12 * k, y - 11 * k - i * 10 * k)], 2, (140, 140, 150))
        c.line([(x + 12 * k, y - 11 * k - i * 10 * k), (x + 48 * k, y - 16 * k - i * 10 * k)], 2, (140, 140, 150))


def p_chart(c, x, y, k, label, up=True):
    w, h = 170 * k, 120 * k
    c.rect(x - w / 2, y - h, x + w / 2, y, fill=(255, 255, 255), r=6, w=3)
    hs = [0.25, 0.42, 0.62, 0.9] if up else [0.9, 0.62, 0.42, 0.22]
    col = GREEN if up else RED
    for i, f in enumerate(hs):
        bx = x - w / 2 + 18 * k + i * 36 * k
        c.rect(bx, y - 12 * k - f * (h - 36 * k), bx + 24 * k, y - 12 * k, fill=col, outline=None)
    if up:
        c.line([(x - w / 2 + 14 * k, y - 22 * k), (x + w / 2 - 22 * k, y - h + 22 * k)], 4, INK)
        c.poly([(x + w / 2 - 12 * k, y - h + 14 * k), (x + w / 2 - 30 * k, y - h + 18 * k), (x + w / 2 - 20 * k, y - h + 34 * k)], fill=INK, outline=None)
    else:
        c.line([(x - w / 2 + 14 * k, y - h + 22 * k), (x + w / 2 - 22 * k, y - 22 * k)], 4, INK)
        c.poly([(x + w / 2 - 12 * k, y - 14 * k), (x + w / 2 - 30 * k, y - 18 * k), (x + w / 2 - 20 * k, y - 34 * k)], fill=INK, outline=None)


def p_clock(c, x, y, k, label):
    cy = y - 36 * k
    c.circ(x, cy, 36 * k, fill=(250, 248, 240), w=5)
    for i in range(12):
        a = math.radians(i * 30)
        c.line([(x + math.sin(a) * 29 * k, cy - math.cos(a) * 29 * k), (x + math.sin(a) * 34 * k, cy - math.cos(a) * 34 * k)], 2.5)
    c.line([(x, cy), (x + 3 * k, cy - 22 * k)], 4)
    c.line([(x, cy), (x + 18 * k, cy + 6 * k)], 3.5)
    c.circ(x, cy, 3 * k, fill=INK, outline=None)


def p_box(c, x, y, k, label):
    c.poly([(x - 40 * k, y), (x + 34 * k, y), (x + 34 * k, y - 50 * k), (x - 40 * k, y - 50 * k)], fill=(204, 158, 104), w=4)
    c.poly([(x - 40 * k, y - 50 * k), (x + 34 * k, y - 50 * k), (x + 52 * k, y - 64 * k), (x - 22 * k, y - 64 * k)], fill=(222, 182, 130), w=4)
    c.poly([(x + 34 * k, y), (x + 52 * k, y - 14 * k), (x + 52 * k, y - 64 * k), (x + 34 * k, y - 50 * k)], fill=(176, 134, 86), w=4)
    if label:
        c.text(x - 3 * k, y - 25 * k, label, int(20 * k))


def p_sack(c, x, y, k, label):
    c.poly([(x - 34 * k, y), (x + 34 * k, y), (x + 40 * k, y - 50 * k), (x + 14 * k, y - 74 * k), (x - 14 * k, y - 74 * k), (x - 40 * k, y - 50 * k)], fill=(226, 208, 168), w=4)
    c.line([(x - 14 * k, y - 66 * k), (x + 14 * k, y - 66 * k)], 3)
    if label:
        c.text(x, y - 32 * k, label, int(20 * k))


def p_jar(c, x, y, k, label):
    c.rect(x - 22 * k, y - 58 * k, x + 22 * k, y, fill=GLASS, r=6, w=3)
    c.rect(x - 24 * k, y - 66 * k, x + 24 * k, y - 56 * k, fill=(120, 120, 128), r=3, w=3)
    c.rect(x - 15 * k, y - 38 * k, x + 15 * k, y - 14 * k, fill=(250, 244, 226), w=2)
    if label:
        c.text(x, y - 26 * k, label, int(16 * k))


def p_tag(c, x, y, k, label):
    c.poly([(x - 44 * k, y - 22 * k), (x - 28 * k, y - 46 * k), (x + 44 * k, y - 46 * k), (x + 44 * k, y), (x - 28 * k, y)], fill=(255, 236, 160), w=4)
    c.circ(x - 28 * k, y - 23 * k, 4 * k, fill=BG, w=2)
    c.text(x + 8 * k, y - 23 * k, label or "৳", int(24 * k))


def p_shelf(c, x, y, k, label):
    c.rect(x - 120 * k, y - 8 * k, x + 120 * k, y, fill=WOOD, w=3)
    for i, dx in enumerate((-90, -40, 10, 60, 100)):
        if i % 2 == 0:
            p_jar(c, x + dx * k, y - 8 * k, k * 0.7, "")
        else:
            c.rect(x + dx * k - 16 * k, y - 8 * k - 38 * k, x + dx * k + 16 * k, y - 8 * k, fill=[(210, 120, 100), (110, 150, 200)][i % 2], w=3)


def p_shirts(c, x, y, k, label):
    c.line([(x - 120 * k, y - 140 * k), (x + 120 * k, y - 140 * k)], 5, WOOD_D)
    c.line([(x - 120 * k, y - 140 * k), (x - 120 * k, y)], 5, WOOD_D)
    c.line([(x + 120 * k, y - 140 * k), (x + 120 * k, y)], 5, WOOD_D)
    cols = [(210, 90, 80), (90, 140, 200), (230, 190, 70), (110, 170, 110)]
    for i, col in enumerate(cols):
        sx = x - 90 * k + i * 60 * k
        c.poly([(sx - 8 * k, y - 138 * k), (sx - 28 * k, y - 126 * k), (sx - 36 * k, y - 106 * k), (sx - 24 * k, y - 100 * k), (sx - 20 * k, y - 106 * k),
                (sx - 20 * k, y - 60 * k), (sx + 20 * k, y - 60 * k), (sx + 20 * k, y - 106 * k), (sx + 24 * k, y - 100 * k), (sx + 36 * k, y - 106 * k),
                (sx + 28 * k, y - 126 * k), (sx + 8 * k, y - 138 * k)], fill=col, w=3)


def p_basket(c, x, y, k, label):
    c.poly([(x - 46 * k, y - 30 * k), (x + 46 * k, y - 30 * k), (x + 36 * k, y), (x - 36 * k, y)], fill=(196, 150, 96), w=4)
    for i, (dx, col) in enumerate(((-26, RED), (-6, (226, 96, 60)), (14, RED), (-16, (120, 170, 80)), (8, (236, 190, 60)))):
        c.circ(x + dx * k, y - 38 * k - (i // 3) * 16 * k, 14 * k, fill=col, w=3)


def p_phone(c, x, y, k, label):
    c.rect(x - 22 * k, y - 56 * k, x + 22 * k, y, fill=(60, 62, 70), r=6, w=3)
    c.rect(x - 17 * k, y - 48 * k, x + 17 * k, y - 10 * k, fill=(170, 210, 236), outline=None)
    if label:
        c.text(x, y - 29 * k, label, int(16 * k))


def p_calc(c, x, y, k, label):
    c.rect(x - 28 * k, y - 56 * k, x + 28 * k, y, fill=(110, 114, 122), r=5, w=3)
    c.rect(x - 22 * k, y - 50 * k, x + 22 * k, y - 36 * k, fill=(196, 226, 196), outline=None)
    for i in range(3):
        for j in range(3):
            c.circ(x - 14 * k + i * 14 * k, y - 26 * k + j * 10 * k, 3.5 * k, fill=(230, 230, 236), outline=None)


def p_bucket(c, x, y, k, label):
    c.poly([(x - 28 * k, y - 44 * k), (x + 28 * k, y - 44 * k), (x + 22 * k, y), (x - 22 * k, y)], fill=(150, 190, 220), w=4)
    c.arc(x - 30 * k, y - 66 * k, x + 30 * k, y - 26 * k, 190, 350, 3)


def p_sign(c, x, y, k, label):
    c.line([(x, y), (x, y - 120 * k)], 6, WOOD_D)
    w = max(c.text_w(label or "", int(26 * k)) + 36, 110)
    c.rect(x - w / 2, y - 190 * k, x + w / 2, y - 120 * k, fill=(250, 244, 226), r=8, w=4)
    c.text(x, y - 155 * k, label or "", int(26 * k))


def p_question(c, x, y, k, label):
    c.text(x, y - 40 * k, "?", int(110 * k), (200, 90, 60))


def p_exclaim(c, x, y, k, label):
    c.text(x, y - 40 * k, "!", int(110 * k), (200, 90, 60))


def p_check(c, x, y, k, label):
    c.line([(x - 34 * k, y - 36 * k), (x - 10 * k, y - 10 * k), (x + 38 * k, y - 66 * k)], 12 * k ** 0.5, GREEN)


def p_cross(c, x, y, k, label):
    c.line([(x - 30 * k, y - 66 * k), (x + 30 * k, y - 8 * k)], 12 * k ** 0.5, RED)
    c.line([(x + 30 * k, y - 66 * k), (x - 30 * k, y - 8 * k)], 12 * k ** 0.5, RED)


def p_arrow_up(c, x, y, k, label):
    c.poly([(x, y - 90 * k), (x - 34 * k, y - 52 * k), (x - 12 * k, y - 52 * k), (x - 12 * k, y), (x + 12 * k, y), (x + 12 * k, y - 52 * k), (x + 34 * k, y - 52 * k)], fill=GREEN, w=4)


def p_arrow_down(c, x, y, k, label):
    c.poly([(x, y), (x - 34 * k, y - 38 * k), (x - 12 * k, y - 38 * k), (x - 12 * k, y - 90 * k), (x + 12 * k, y - 90 * k), (x + 12 * k, y - 38 * k), (x + 34 * k, y - 38 * k)], fill=RED, w=4)


def p_bag(c, x, y, k, label):
    c.poly([(x - 30 * k, y), (x + 30 * k, y), (x + 26 * k, y - 56 * k), (x - 26 * k, y - 56 * k)], fill=(230, 200, 150), w=4)
    c.arc(x - 16 * k, y - 82 * k, x + 16 * k, y - 46 * k, 180, 360, 4)
    if label:
        c.text(x, y - 28 * k, label, int(18 * k))


PROPS = {
    "kettle": p_kettle, "cups": p_cups, "money": p_money, "coins": p_coins, "ledger": p_ledger,
    "chart_up": lambda c, x, y, k, l: p_chart(c, x, y, k, l, True),
    "chart_down": lambda c, x, y, k, l: p_chart(c, x, y, k, l, False),
    "clock": p_clock, "box": p_box, "sack": p_sack, "jar": p_jar, "tag": p_tag, "shelf": p_shelf,
    "shirts": p_shirts, "basket": p_basket, "phone": p_phone, "calculator": p_calc, "bucket": p_bucket,
    "sign": p_sign, "question": p_question, "exclaim": p_exclaim, "check": p_check, "cross": p_cross,
    "arrow_up": p_arrow_up, "arrow_down": p_arrow_down, "bag": p_bag,
}

LEVELS_PLAIN = {"ground": 640, "counter": 560, "float": 330, "wall": 250}
XPOS = {"far_left": 0.1, "left": 0.25, "center_left": 0.38, "center": 0.5, "center_right": 0.62, "right": 0.75, "far_right": 0.9}


def _x(v, default=0.5):
    if isinstance(v, (int, float)):
        return max(0.04, min(0.96, float(v)))
    return XPOS.get(str(v), default)


def bubble(c, x, y, text, tail_x=None):
    size = 30
    w = max(c.text_w(text, size) + 44, 90)
    h = 62
    c.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, fill=WHITE, r=26, w=4)
    tx = tail_x if tail_x is not None else x
    c.poly([(tx - 12, y + h / 2 - 2), (tx + 12, y + h / 2 - 2), (tx, y + h / 2 + 26)], fill=WHITE, outline=None)
    c.line([(tx - 12, y + h / 2), (tx, y + h / 2 + 26), (tx + 12, y + h / 2)], 4)
    c.text(x, y, text, size)


def card(c, lines):
    lines = [str(l) for l in lines][:4]
    size = 54 if len(lines) <= 2 else 44
    w = max(c.text_w(l, size) for l in lines) + 90
    h = len(lines) * (size + 22) + 40
    x0, y0 = W0 / 2 - w / 2, 300 - h / 2
    c.rect(x0, y0, x0 + w, y0 + h, fill=WHITE, r=30, w=5)
    for i, l in enumerate(lines):
        col = GREEN if ("লাভ" in l and "=" in l) else INK
        c.text(W0 / 2, y0 + 20 + (size + 22) * i + (size + 22) / 2, l, size, col)


def render(spec, font_path, seed=0):
    """spec -> ১২৮০x৭২০ ছবি। spec ভুল বা অসম্পূর্ণ হলেও নিরাপদে কাজ করে।"""
    spec = spec if isinstance(spec, dict) else {}
    c = Canvas(font_path)
    bg = spec.get("bg", "plain")
    people = [dict(p) for p in (spec.get("people") or []) if isinstance(p, dict)][:6]
    if not people and not spec.get("props") and not spec.get("card"):
        people = [dict(who="rahim", x="left", mood="worried", pose="shrug"), dict(who="karim", x="right", mood="happy", pose="wave", facing="left")]
    if spec.get("card"):  # হিসাবের কার্ড মাঝখানে, মানুষ দুই পাশে
        for i, p in enumerate(people):
            if 0.3 < _x(p.get("x", p.get("pos", "center"))) < 0.7:
                p["x"] = 0.14 if i % 2 == 0 else 0.86
                p["facing"] = "right" if i % 2 == 0 else "left"
    props = [p for p in (spec.get("props") or []) if isinstance(p, dict)][:10]
    counter_top = None

    if bg == "stall":
        counter_top = stall(c, 640, 1.0, spec.get("sign"))
    elif bg == "two_stalls":
        stall(c, 330, 0.74, spec.get("sign"))
        counter_top = stall(c, 950, 0.74, spec.get("sign2"))
    elif bg == "shop":
        counter_top = shopfront(c, 640, spec.get("sign"))

    def place(p, behind):
        who = str(p.get("who", "customer")).lower()
        idx = int(p.get("variant", 0) or 0) + (len(who) if who not in PEOPLE else 0)
        x = _x(p.get("x", p.get("pos", "center"))) * W0
        sc = float(p.get("scale", 1.0) or 1.0)
        sc = max(0.4, min(1.2, sc))
        facing = -1 if str(p.get("facing", "right")).startswith("l") else 1
        base = 628 if behind else 640
        person(c, x, base, who, str(p.get("pose", "stand")), str(p.get("mood", "neutral")), sc, facing, idx, apron=bool(p.get("apron")))

    behind_people = [p for p in people if p.get("behind") and counter_top]
    front_people = [p for p in people if not (p.get("behind") and counter_top)]

    for p in behind_people:
        place(p, True)
    if counter_top is not None and bg in ("stall", "two_stalls"):
        # কাউন্টার আবার ওপরে আঁকা, যাতে পেছনের মানুষ নিচের অংশে ঢাকা পড়ে
        if bg == "stall":
            stall_counter_only(c, 640, 1.0)
        else:
            stall_counter_only(c, 330, 0.74)
            stall_counter_only(c, 950, 0.74)

    if bg == "shop" and counter_top is not None:
        shop_counter_only(c)

    for p in props:
        fn = PROPS.get(str(p.get("type", "")).lower())
        if not fn:
            continue
        x = _x(p.get("x", p.get("pos", "center"))) * W0
        level = str(p.get("level", "counter" if counter_top else "ground"))
        if counter_top is not None and level == "counter":
            y = counter_top + 2
        elif bg == "shop" and level == "wall":
            y = 296
        else:
            y = LEVELS_PLAIN.get(level, 640)
        k = max(0.5, min(2.2, float(p.get("size", 1.0) or 1.0)))
        if str(p.get("type")) == "cups" and p.get("n"):
            p_cups(c, x, y, k, p.get("label", ""), int(p.get("n")))
        else:
            fn(c, x, y, k, str(p.get("label", "") or ""))

    for p in front_people:
        place(p, False)

    for co in (spec.get("callouts") or [])[:2]:
        if isinstance(co, dict) and co.get("text"):
            x = _x(co.get("x", 0.5)) * W0
            bubble(c, x, float(co.get("y", 0.30)) * H0 if float(co.get("y", 0.30)) <= 1 else float(co["y"]), str(co["text"])[:24])
    if spec.get("card"):
        card(c, spec["card"] if isinstance(spec["card"], list) else [spec["card"]])
    return c.done()


def shop_counter_only(c):
    c.rect(150, 540, 1130, 562, fill=WOOD_D, w=4)
    c.rect(170, 562, 1110, 640, fill=WOOD, w=4)


def stall_counter_only(c, cx, k):
    top = 500
    c.rect(cx - 250 * k, top, cx + 250 * k, top + 22, fill=WOOD_D, w=4)
    c.rect(cx - 240 * k, top + 22, cx + 240 * k, 640, fill=WOOD, w=4)
    n = max(3, int(8 * k))
    for i in range(1, n):
        x = cx - 240 * k + i * 480 * k / n
        c.line([(x, top + 26), (x, 636)], 2.5, WOOD_D)


def character_sheet(font_path):
    """সব ভিডিওর জন্য এক চরিত্র-শিট (রেফারেন্স হিসেবেও ব্যবহার করা যায়)।"""
    c = Canvas(font_path)
    for x, who, mood, name in ((250, "rahim", "worried", "রহিম"), (640, "karim", "happy", "করিম"), (1030, "uncle", "neutral", "মামা")):
        person(c, x, 600, who, "stand", mood, 1.0, 1)
        c.text(x, 665, name, 34)
    return c.done()
