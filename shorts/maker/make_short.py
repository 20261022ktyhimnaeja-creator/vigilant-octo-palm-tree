#!/usr/bin/env python3
"""자체 숏츠 제작 프로그램.

외부 영상이나 AI 생성 서비스 없이, 일러스트 캐릭터 애니메이션, 자막, 합성 배경음으로
세로 9:16(1080x1920) 유튜브 숏츠 MP4를 만듭니다.

사용법:  python3 make_short.py [출력폴더]
결과물:  short.mp4, thumbnail.png
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
SS = 2                      # 슈퍼샘플링 배율 (계단 현상 제거)
FPS = 30
SR = 44100
KO_FONT = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

# ---------------------------------------------------------------- 대본 ----
CHARS = {
    "emma":  dict(name="Emma",  flag="🇺🇸", skin=(255, 222, 196), hair=(246, 205, 98),
                  style="long", shirt=(236, 72, 120)),
    "james": dict(name="James", flag="🇬🇧", skin=(250, 214, 186), hair=(120, 72, 40),
                  style="beard", shirt=(52, 110, 220)),
    "lucas": dict(name="Lucas", flag="🇧🇷", skin=(196, 140, 98), hair=(40, 28, 22),
                  style="curly", shirt=(30, 170, 100)),
}

SCENES = [
    dict(kind="hook", dur=3.2, title=["외국인들 경악한", "한국 문화 TOP 3"]),
    dict(kind="cafe", dur=7.0, char="emma", rank=3,
         head="카페에 노트북 두고 가도", head2="아무도 안 훔쳐감",
         en="Wait... nobody steals it?!", ko="우리 나라였으면 5초 만에 사라져요"),
    dict(kind="store", dur=7.0, char="james", rank=2,
         head="편의점 음식이", head2="식당 수준",
         en="This is better than restaurants!", ko="영국 식당보다 맛있어요…"),
    dict(kind="subway", dur=7.0, char="lucas", rank=1,
         head="지하철이 너무 깨끗하고", head2="와이파이까지 터짐",
         en="Spotless AND free Wi-Fi?!", ko="여기 지하철 맞아요?"),
    dict(kind="cta", dur=4.3, title=["여러분 나라는", "어때요?"], sub="댓글로 알려주세요 👇"),
]

# --------------------------------------------------------------- 유틸 ----
_font_cache = {}


def font(size):
    size = max(2, int(size * SS))
    if size not in _font_cache:
        _font_cache[size] = ImageFont.truetype(KO_FONT, size)
    return _font_cache[size]


_emoji_cache = {}


def emoji(ch, size):
    key = (ch, size)
    if key not in _emoji_cache:
        f = ImageFont.truetype(EMOJI_FONT, 109)
        im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((0, 0), ch, font=f, embedded_color=True)
        im = im.crop(im.getbbox())
        s = int(size * SS)
        im = im.resize((s, int(s * im.height / im.width)), Image.LANCZOS)
        _emoji_cache[key] = im
    return _emoji_cache[key]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out_back(x):
    x = clamp(x)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def P(*v):
    """논리 좌표(1080x1920) → 슈퍼샘플 좌표."""
    return [a * SS for a in v]


def text_center(d, cx, y, s, size, fill=(255, 255, 255), stroke=(0, 0, 0), sw=8, scale=1.0):
    f = font(size * scale)
    bb = d.textbbox((0, 0), s, font=f, stroke_width=int(sw * SS))
    tw = bb[2] - bb[0]
    d.text((cx * SS - tw / 2, y * SS), s, font=f, fill=fill,
           stroke_width=int(sw * SS), stroke_fill=stroke)
    return (bb[3] - bb[1]) / SS


def gradient(c1, c2):
    a = np.linspace(0, 1, H * SS)[:, None, None]
    arr = (np.array(c1) * (1 - a) + np.array(c2) * a).astype(np.uint8)
    arr = np.broadcast_to(arr, (H * SS, W * SS, 3)).copy()
    return Image.fromarray(arr, "RGB")


_bg_cache = {}


def cached_bg(key, fn):
    if key not in _bg_cache:
        _bg_cache[key] = fn()
    return _bg_cache[key].copy()


# ----------------------------------------------------------- 캐릭터 ----
def draw_char(img, cx, cy, sc, c, expr, t, wave_arm=False, hold=None):
    """cx,cy = 얼굴 중심(논리 좌표), sc = 크기 배율."""
    d = ImageDraw.Draw(img)
    u = sc * SS
    X = lambda v: cx * SS + v * u
    Y = lambda v: cy * SS + v * u
    skin, hair, shirt = c["skin"], c["hair"], c["shirt"]
    dark = tuple(int(v * 0.75) for v in shirt)

    # 몸통과 팔
    d.rounded_rectangle([X(-95), Y(105), X(95), Y(380)], radius=70 * u, fill=shirt)
    d.ellipse([X(-28), Y(95), X(28), Y(130)], fill=skin)  # 목
    # 왼팔
    d.line([X(-85), Y(160), X(-130), Y(300)], fill=shirt, width=int(46 * u))
    d.ellipse([X(-152), Y(282), X(-108), Y(326)], fill=skin)
    # 오른팔 (흔들기 / 물건 들기)
    if wave_arm:
        ang = math.radians(-55 + 20 * math.sin(t * 12))
        ex, ey = 85 + 170 * math.cos(ang), 160 + 170 * math.sin(ang)
    elif hold:
        ex, ey = 200, 60
    else:
        ex, ey = 130, 300
    d.line([X(85), Y(160), X(ex), Y(ey)], fill=shirt, width=int(46 * u))
    d.ellipse([X(ex - 24), Y(ey - 24), X(ex + 24), Y(ey + 24)], fill=skin)
    # 머리 뒤쪽
    if c["style"] == "long":
        d.rounded_rectangle([X(-118), Y(-110), X(118), Y(150)], radius=90 * u, fill=hair)
    # 얼굴
    d.ellipse([X(-105), Y(-115), X(105), Y(110)], fill=skin)
    d.ellipse([X(-120), Y(-20), X(-90), Y(30)], fill=skin)  # 귀
    d.ellipse([X(90), Y(-20), X(120), Y(30)], fill=skin)
    # 머리 위쪽
    if c["style"] == "long":
        d.chord([X(-112), Y(-128), X(112), Y(40)], 180, 360, fill=hair)
        d.polygon([(X(-112), Y(-44)), (X(-20), Y(-120)), (X(-60), Y(-20))], fill=hair)
    elif c["style"] == "beard":
        d.chord([X(-108), Y(-125), X(108), Y(10)], 180, 360, fill=hair)
        d.chord([X(-100), Y(-10), X(100), Y(125)], 0, 180, fill=hair)
        d.ellipse([X(-55), Y(48), X(55), Y(100)], fill=skin)
    elif c["style"] == "curly":
        for i in range(9):
            a = math.pi + i * math.pi / 8
            px, py = 92 * math.cos(a), -40 + 80 * math.sin(a)
            d.ellipse([X(px - 38), Y(py - 38), X(px + 38), Y(py + 38)], fill=hair)

    # 볼터치
    d.ellipse([X(-80), Y(30), X(-45), Y(52)], fill=(255, 160, 160))
    d.ellipse([X(45), Y(30), X(80), Y(52)], fill=(255, 160, 160))

    # 눈
    blink = (t % 2.7) < 0.12
    shock = expr == "shock"
    ew, eh = (30, 36) if shock else (22, 26)
    for sx in (-42, 42):
        if blink:
            d.line([X(sx - 20), Y(-10), X(sx + 20), Y(-10)], fill=(40, 30, 30), width=int(7 * u))
        else:
            d.ellipse([X(sx - ew), Y(-10 - eh), X(sx + ew), Y(-10 + eh)], fill="white",
                      outline=(40, 30, 30), width=int(4 * u))
            pr = 9 if shock else 13
            d.ellipse([X(sx - pr), Y(-6 - pr), X(sx + pr), Y(-6 + pr)], fill=(40, 30, 30))
            d.ellipse([X(sx - 4 + 4), Y(-14), X(sx + 6), Y(-4)], fill="white")
        by = -62 if shock else -48
        d.line([X(sx - 22), Y(by + 4), X(sx + 22), Y(by - 4 if sx > 0 else by + 4)],
               fill=tuple(int(v * 0.6) for v in hair), width=int(9 * u))

    # 입
    mouth_col = (150, 40, 50)
    if shock:
        h = 34 + 6 * math.sin(t * 9)
        d.ellipse([X(-20), Y(50), X(20), Y(50 + h)], fill=mouth_col)
    elif expr == "talk":
        h = 6 + 22 * abs(math.sin(t * 11))
        d.chord([X(-32), Y(48 - h * 0.3), X(32), Y(56 + h)], 0, 180, fill=mouth_col)
    else:
        d.chord([X(-36), Y(30), X(36), Y(80)], 0, 180, fill=mouth_col)
        d.chord([X(-20), Y(60), X(20), Y(80)], 0, 180, fill=(240, 110, 120))
    if hold or wave_arm:
        d.line([X(85), Y(160), X(ex), Y(ey)], fill=shirt, width=int(46 * u))
        d.ellipse([X(ex - 24), Y(ey - 24), X(ex + 24), Y(ey + 24)], fill=skin)
    if hold == "kimbap":
        tri = [(X(ex - 70), Y(ey - 10)), (X(ex), Y(ey - 130)), (X(ex + 70), Y(ey - 10))]
        d.polygon(tri, fill=(250, 250, 245), outline=(60, 60, 60))
        d.rectangle([X(ex - 32), Y(ey - 60), X(ex + 32), Y(ey - 10)], fill=(30, 50, 35))
        d.rectangle([X(ex - 66), Y(ey - 22), X(ex + 66), Y(ey - 8)], fill=(220, 40, 50))

    del dark


def flag_badge(img, cx, cy, c, size=80):
    em = emoji(c["flag"], size)
    img.paste(em, (int(cx * SS - em.width / 2), int(cy * SS - em.height / 2)), em)


# ---------------------------------------------------------- 배경 ----
def bg_rays(t, c1, c2):
    img = cached_bg(("grad", c1, c2), lambda: gradient(c1, c2))
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = W / 2 * SS, 820 * SS
    R = 2400 * SS
    for i in range(16):
        a0 = t * 0.4 + i * math.tau / 16
        a1 = a0 + math.tau / 32
        d.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)),
                   (cx + R * math.cos(a1), cy + R * math.sin(a1))], fill=(255, 255, 255, 28))
    return img


def bg_cafe():
    img = gradient((255, 236, 210), (196, 140, 96))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(P(90, 420, 990, 980), radius=30 * SS, fill=(190, 225, 245), outline=(120, 80, 50), width=18 * SS)
    d.line(P(540, 420, 540, 980), fill=(120, 80, 50), width=14 * SS)
    for i in range(4):  # 펜던트 조명
        x = 200 + i * 230
        d.line(P(x, 400, x, 520), fill=(80, 60, 40), width=4 * SS)
        d.chord(P(x - 50, 500, x + 50, 580), 180, 360, fill=(250, 200, 80))
    d.rectangle(P(0, 1500, 1080, 1920), fill=(140, 90, 55))
    return img


def bg_store():
    img = gradient((240, 250, 255), (205, 230, 245))
    d = ImageDraw.Draw(img)
    d.rectangle(P(0, 380, 1080, 470), fill=(30, 120, 200))
    d.rectangle(P(0, 470, 1080, 500), fill=(250, 150, 40))
    cols = [(240, 90, 90), (250, 200, 60), (90, 180, 240), (110, 200, 120), (250, 140, 200)]
    for row in range(4):
        y = 560 + row * 210
        d.rectangle(P(60, y + 150, 1020, y + 170), fill=(170, 175, 185))
        for k in range(12):
            x = 75 + k * 78
            hh = 90 + (k * 37 + row * 11) % 50
            d.rounded_rectangle(P(x, y + 150 - hh, x + 62, y + 150), radius=8 * SS, fill=cols[(k + row) % 5])
    d.rectangle(P(0, 1500, 1080, 1920), fill=(220, 225, 232))
    return img


def bg_subway():
    img = gradient((235, 240, 245), (200, 210, 220))
    d = ImageDraw.Draw(img)
    for i in range(3):
        x = 70 + i * 330
        d.rounded_rectangle(P(x, 450, x + 280, 820), radius=40 * SS, fill=(60, 80, 110))
        d.rounded_rectangle(P(x + 16, 466, x + 264, 804), radius=30 * SS, fill=(120, 170, 220))
    d.rectangle(P(0, 380, 1080, 420), fill=(40, 170, 90))  # 노선 색 띠
    for x in (180, 900):
        d.rounded_rectangle(P(x, 380, x + 26, 1500), radius=13 * SS, fill=(210, 215, 220), outline=(150, 155, 165), width=3 * SS)
    d.rectangle(P(0, 1200, 1080, 1340), fill=(70, 130, 200))  # 좌석
    d.rectangle(P(0, 1500, 1080, 1920), fill=(180, 185, 195))
    # 와이파이 표시
    cx, cy = 900, 1060
    for r in (90, 60, 30):
        d.arc(P(cx - r, cy - r, cx + r, cy + r), 225, 315, fill=(40, 170, 90), width=14 * SS)
    d.ellipse(P(cx - 10, cy - 10, cx + 10, cy + 10), fill=(40, 170, 90))
    return img


def props_cafe(img, lt):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(P(60, 1380, 1020, 1430), radius=20 * SS, fill=(110, 70, 40))
    d.rectangle(P(140, 1430, 170, 1700), fill=(90, 55, 30))
    d.rectangle(P(910, 1430, 940, 1700), fill=(90, 55, 30))
    # 아무도 안 지키는 노트북 (반짝임)
    d.polygon([*P(560, 1380), *P(900, 1380), *P(870, 1360), *P(590, 1360)], fill=(160, 165, 175))
    d.rounded_rectangle(P(600, 1150, 860, 1362), radius=12 * SS, fill=(70, 75, 85))
    d.rectangle(P(615, 1165, 845, 1345), fill=(120, 200, 255))
    s = 0.5 + 0.5 * math.sin(lt * 6)
    sx, sy = 880, 1130
    for a in range(4):
        ang = a * math.pi / 2
        d.line(P(sx, sy, sx + (30 + 20 * s) * math.cos(ang), sy + (30 + 20 * s) * math.sin(ang)),
               fill=(255, 230, 80), width=8 * SS)
    # 커피와 폰
    d.rounded_rectangle(P(920, 1290, 990, 1380), radius=10 * SS, fill="white")
    d.rounded_rectangle(P(470, 1350, 540, 1376), radius=6 * SS, fill=(30, 30, 35))


# ------------------------------------------------------- UI 요소 ----
def rank_banner(img, rank, head, head2, lt):
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle(P(0, 0, 1080, 360), fill=(0, 0, 0, 170))
    s = ease_out_back(lt / 0.45)
    text_center(d, 540, 30, f"{rank}위", 120, fill=(255, 214, 0), sw=10, scale=max(0.01, s))
    if lt > 0.25:
        text_center(d, 540, 175, head, 64, sw=7)
        text_center(d, 540, 258, head2, 72, fill=(255, 235, 120), sw=8)


def speech(img, x, y, en, lt):
    p = ease_out_back((lt - 0.8) / 0.4)
    if p <= 0:
        return
    d = ImageDraw.Draw(img)
    f = font(46 * p)
    bb = d.textbbox((0, 0), en, font=f)
    tw, th = (bb[2] - bb[0]) / SS, (bb[3] - bb[1]) / SS
    x0 = max(30, min(W - tw - 90, x - tw / 2 - 30))
    box = [x0, y, x0 + tw + 60, y + th + 60]
    d.rounded_rectangle(P(*box), radius=36 * SS, fill="white", outline=(30, 30, 30), width=6 * SS)
    d.polygon([*P(x - 25, box[3] - 3), *P(x + 25, box[3] - 3), *P(x, box[3] + 50)], fill="white")
    d.line(P(x - 25, box[3], x, box[3] + 50, x + 25, box[3]), fill=(30, 30, 30), width=6 * SS)
    d.text(((x0 + 30) * SS, (y + 30) * SS - bb[1]), en, font=f, fill=(20, 20, 20))


def subtitle(img, ko, lt):
    if lt < 1.4:
        return
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle(P(60, 1720, 1020, 1830), radius=30 * SS, fill=(0, 0, 0, 160))
    text_center(d, 540, 1742, ko, 52, sw=0)


def name_tag(img, cx, y, c):
    d = ImageDraw.Draw(img, "RGBA")
    label = c["name"]
    f = font(44)
    bb = d.textbbox((0, 0), label, font=f)
    tw = (bb[2] - bb[0]) / SS
    d.rounded_rectangle(P(cx - tw / 2 - 80, y, cx + tw / 2 + 30, y + 80), radius=40 * SS, fill=(255, 255, 255, 230))
    d.text(((cx - tw / 2 + 10) * SS, (y + 14) * SS), label, font=f, fill=(30, 30, 30))
    flag_badge(img, cx - tw / 2 - 35, y + 40, c, size=58)


# ---------------------------------------------------------- 장면 ----
def render_scene(sc, lt, gt):
    k = sc["kind"]
    if k in ("hook", "cta"):
        if k == "hook":
            img = bg_rays(gt, (255, 90, 90), (120, 40, 200))
        else:
            img = bg_rays(gt, (40, 140, 255), (20, 200, 160))
        d = ImageDraw.Draw(img)
        for i, line in enumerate(sc["title"]):
            s = ease_out_back((lt - i * 0.25) / 0.45)
            if s > 0:
                text_center(d, 540, 200 + i * 150, line, 104,
                            fill=(255, 255, 255) if i == 0 else (255, 225, 0), sw=12, scale=s)
        if k == "cta" and lt > 0.8:
            text_center(d, 540, 520, sc["sub"].replace(" 👇", ""), 62, sw=8)
            em = emoji("👇", 110)
            bob = 15 * math.sin(gt * 8)
            img.paste(em, (int(540 * SS - em.width / 2), int((620 + bob) * SS)), em)
        keys = ["emma", "james", "lucas"]
        for i, key in enumerate(keys):
            p = ease_out_back((lt - 0.3 - i * 0.15) / 0.5)
            if p <= 0:
                continue
            cx = 200 + i * 340
            cy = 1150 + (1 - p) * 900 + 12 * math.sin(gt * 5 + i)
            expr = "shock" if k == "hook" else "happy"
            draw_char(img, cx, cy, 1.05, CHARS[key], expr, gt + i, wave_arm=(k == "cta"))
            flag_badge(img, cx, cy - 175, CHARS[key], size=72)
        return img

    c = CHARS[sc["char"]]
    if k == "cafe":
        img = cached_bg("cafe", bg_cafe)
        cx = 300
    elif k == "store":
        img = cached_bg("store", bg_store)
        cx = 540
    else:
        img = cached_bg("subway", bg_subway)
        cx = 480

    enter = ease_out((lt) / 0.5)
    cy = 1050 + (1 - enter) * 600
    shake = 10 * math.sin(lt * 50) * clamp(1 - abs(lt - 1.0) / 0.4) if lt < 1.4 else 0
    expr = "shock" if 0.7 < lt < 1.9 else ("talk" if lt < 5.5 else "happy")
    draw_char(img, cx + shake, cy, 1.25, c, expr, lt,
              hold="kimbap" if k == "store" else None)
    if k == "cafe":
        props_cafe(img, lt)
    name_tag(img, cx, cy + 520, c) if cy + 520 < 1640 else None
    speech(img, cx + 60, 400 + 30, sc["en"], lt)
    rank_banner(img, sc["rank"], sc["head"], sc["head2"], lt)
    subtitle(img, sc["ko"], lt)
    return img


def timeline():
    t0 = 0.0
    out = []
    for sc in SCENES:
        out.append((t0, sc))
        t0 += sc["dur"]
    return out, t0


def frame_at(gt, tl):
    for start, sc in reversed(tl):
        if gt >= start:
            img = render_scene(sc, gt - start, gt)
            # 장면 전환 흰색 플래시
            if 0 < start and gt - start < 0.12:
                a = 1 - (gt - start) / 0.12
                img = Image.blend(img, Image.new("RGB", img.size, "white"), a * 0.8)
            return img.reduce(SS)


# ---------------------------------------------------------- 오디오 ----
def synth_audio(total, cue_times):
    n = int(total * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    bpm = 118
    beat = 60 / bpm
    # 코드 진행 C - G - Am - F
    roots = [261.63, 196.00, 220.00, 174.61]
    triads = [[0, 4, 7], [0, 4, 7], [0, 3, 7], [0, 4, 7]]
    bar = beat * 4
    for b in range(int(total / bar) + 1):
        i = b % 4
        s, e = int(b * bar * SR), min(n, int((b + 1) * bar * SR))
        if s >= n:
            break
        tt = t[s:e] - b * bar
        env = np.minimum(1, tt / 0.05) * np.exp(-tt * 0.6)
        for st in triads[i]:
            f = roots[i] * 2 ** (st / 12)
            out[s:e] += 0.05 * env * np.sin(2 * np.pi * f * tt) * (1 + 0.3 * np.sin(2 * np.pi * 5 * tt))
        # 8분음표 베이스
        for q in range(8):
            qs = s + int(q * beat / 2 * SR)
            qe = min(e, qs + int(beat / 2 * SR))
            if qs >= e:
                break
            qt = t[qs:qe] - t[qs]
            out[qs:qe] += 0.12 * np.exp(-qt * 8) * np.sign(np.sin(2 * np.pi * roots[i] / 2 * qt))
        # 플럭 멜로디
        pattern = [0, 2, 4, 2, 7, 4, 2, 4]
        for q, deg in enumerate(pattern):
            qs = s + int(q * beat / 2 * SR)
            qe = min(e, qs + int(0.25 * SR))
            if qs >= e:
                break
            qt = t[qs:qe] - t[qs]
            f = roots[i] * 2 * 2 ** ([0, 2, 4, 5, 7, 9, 11, 12][deg % 8] / 12)
            out[qs:qe] += 0.06 * np.exp(-qt * 14) * np.sin(2 * np.pi * f * qt)
    # 드럼
    rng = np.random.default_rng(1)
    for k in range(int(total / beat) + 1):
        s = int(k * beat * SR)
        if s >= n:
            break
        L = min(n - s, int(0.25 * SR))
        kt = np.arange(L) / SR
        out[s:s + L] += 0.5 * np.exp(-kt * 18) * np.sin(2 * np.pi * (50 + 120 * np.exp(-kt * 35)) * kt)
        hs = s + int(beat / 2 * SR)
        if hs < n:
            L = min(n - hs, int(0.05 * SR))
            out[hs:hs + L] += 0.08 * rng.standard_normal(L) * np.exp(-np.arange(L) / SR * 80)
        if k % 2 == 1:  # 스네어
            L = min(n - s, int(0.15 * SR))
            out[s:s + L] += 0.2 * rng.standard_normal(L) * np.exp(-np.arange(L) / SR * 25)
    # 효과음: 순위 공개 '휙' + '띵'
    for ct in cue_times:
        s = int(ct * SR)
        L = min(n - s, int(0.6 * SR))
        if L <= 0:
            continue
        kt = np.arange(L) / SR
        out[s:s + L] += 0.25 * np.exp(-kt * 6) * (np.sin(2 * np.pi * 1318.5 * kt) + 0.5 * np.sin(2 * np.pi * 1975.5 * kt))
        ws = max(0, s - int(0.25 * SR))
        WL = s - ws
        if WL > 0:
            wn = rng.standard_normal(WL) * np.linspace(0, 1, WL) ** 2
            out[ws:s] += 0.15 * wn
    # 끝부분 페이드아웃
    fade = int(1.0 * SR)
    out[-fade:] *= np.linspace(1, 0, fade)
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.85
    return (out * 32767).astype(np.int16)


# ------------------------------------------------------------ 메인 ----
def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    os.makedirs(outdir, exist_ok=True)
    tl, total = timeline()
    cues = [start for start, sc in tl if sc.get("rank")] + [0.15]

    wav_path = os.path.join(outdir, "music.wav")
    pcm = synth_audio(total, cues)
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    mp4 = os.path.join(outdir, "short.mp4")
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav_path,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4,
    ], stdin=subprocess.PIPE)
    nframes = int(total * FPS)
    for i in range(nframes):
        gt = i / FPS
        img = frame_at(gt, tl)
        ff.stdin.write(img.tobytes())
        if i == int(1.6 * FPS):  # 첫 장면 정점을 썸네일로 사용
            img.save(os.path.join(outdir, "thumbnail.png"))
        if i % 90 == 0:
            print(f"frame {i}/{nframes}", flush=True)
    ff.stdin.close()
    ff.wait()
    os.remove(wav_path)
    print("done:", mp4, f"{total:.1f}s")


if __name__ == "__main__":
    main()
