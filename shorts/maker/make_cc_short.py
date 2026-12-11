#!/usr/bin/env python3
"""CC BY(재사용 허용) 원본 영상으로 숏츠를 만드는 프로그램.

- 가로 원본의 구간들을 잘라 이어 붙이고(원본 소리 유지), 9:16 화면 가운데에 크게 배치
- 배경은 같은 영상을 흐리게 확대해서 채움
- 상단 고정 제목, 하단 우리 해설 자막(인물이 하지 않은 말은 넣지 않음), 출처 표기

사용법: python3 make_cc_short.py [설정이름]   (아래 CONFIGS에 추가)
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

import make_short as ms
from make_short import P, SS, W, H, FPS, font, text_center
from finish_short import draw_rich

ROOT = os.path.dirname(os.path.abspath(__file__))
CONFIG = dict(
    src=os.path.join(ROOT, "../clips/serbia/source.mp4"),
    out=os.path.join(ROOT, "../output/cc_gejang.mp4"),
    # (시작초, 끝초) 원본 기준
    segments=[(232.0, 236.6), (216.5, 223.2), (226.4, 232.0), (251.4, 261.0)],
    crop_w=760,                     # 원본 1280x720에서 가운데 가로 몇 px만 쓸지
    title=("간장게장 처음 먹어본", "세르비아 아내 반응"),
    # (시작, 끝, 문장) 결과 영상 기준 / *강조*
    notes=[(0.0, 4.6, "외국인 *호불호* 끝판왕 간장게장"),
           (4.6, 11.3, "과연 첫 입 반응은?"),
           (11.3, 16.9, "처음 맛보는 *낯선 맛*"),
           (16.9, 24.0, "결과는… *호* 👍"),
           (24.0, 26.6, "여러분은 *호*? *불호*? 👇")],
    credit="원본: 발칸여자 한국남자 (CC BY) youtu.be/YgJgppeehCg",
)

CONFIGS = {
    "gejang": CONFIG,
    "towmoo": dict(
        src=os.path.join(ROOT, "../clips/towmoo/source.mp4"),
        out=os.path.join(ROOT, "../output/cc_towmoo.mp4"),
        segments=[(439.0, 445.0),   # 학회에 보고해야하나.. / 단체로 멘붕온 교수님들
                  (142.0, 147.5),   # 입시생에게: 너무 빠르게 느껴졌어요 / 그렇게까지 빨리 안 쳐도
                  (155.0, 158.0),   # 예상 못한 혹평에 당황한 스미노
                  (445.0, 457.5),   # 연주 + 어떤 고등학생이 이렇게 쳐.. / (입시생이라고?) / 사실 대학원도 이렇게 못 칩니다
                  (821.0, 837.0)],  # 급현타 → 몰래카메라였습니다 → 자동 기립 → 속았어
        crop_w=1180, crop_y=54, crop_h=610, video_top=690, note_y=1330,
        title=("세계 탑 피아니스트가", "입시생인 척 했더니"),
        notes=[(39.5, 43.0, "여러분도 *속았을까요?* 👇")],
        thumb_at=29.5,
        credit="원본: 또모TOWMOO (CC BY) youtu.be/WTPlp90DvM0",
    ),
}


def build_base(c, path):
    segs = c["segments"]
    cw = c["crop_w"]
    cy, ch = c.get("crop_y", 0), c.get("crop_h", 720)   # 원본의 레터박스 띠 제거
    vh = int(round(ch * W / cw / 2) * 2)          # 전경 높이
    # 구간마다 따로 잘라 만든 뒤 이어 붙인다 (긴 원본을 통째로 버퍼링하지 않도록)
    pieces = []
    for i, (a, b) in enumerate(segs):
        d = b - a
        top = c.get("video_top", 520)
        fc = (f"[0:v]crop={cw}:{ch}:(in_w-{cw})/2:{cy},scale={W}:{vh},pad={W}:{H}:0:{top}:black,fps={FPS},setsar=1[v];"
              f"[0:a]afade=t=in:d=0.12,afade=t=out:st={d - 0.12:.2f}:d=0.12,aresample=48000[a]")
        piece = f"{path}.{i}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(a), "-t", f"{d:.3f}",
                        "-i", c["src"], "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                        "-c:v", "libx264", "-crf", "15", "-preset", "fast",
                        "-c:a", "aac", "-b:a", "192k", piece], check=True)
        pieces.append(piece)
    lst = path + ".txt"
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in pieces)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", path], check=True)
    for p in pieces + [lst]:
        os.remove(p)
    return sum(b - a for a, b in segs)


FONT_DIR = os.path.join(ROOT, "fonts")
_fc = {}


def pfont(size, weight="Black"):
    key = (size, weight)
    if key not in _fc:
        _fc[key] = ImageFont.truetype(os.path.join(FONT_DIR, f"Pretendard-{weight}.otf"), int(size * SS))
    return _fc[key]


def center_text(d, y, s, size, fill, stroke=(0, 0, 0), sw=0, weight="Black"):
    f = pfont(size, weight)
    bb = d.textbbox((0, 0), s, font=f, stroke_width=int(sw * SS))
    d.text((W * SS / 2 - (bb[2] - bb[0]) / 2 - bb[0], y * SS), s, font=f, fill=fill,
           stroke_width=int(sw * SS), stroke_fill=stroke)


def rich_line(d, y, s, size, sw=7):
    """*강조*만 노란색, 나머지 흰색 + 검은 외곽선 (숏츠 대사 자막 스타일)."""
    parts, hl = [], False
    for chunk in s.split("*"):
        if chunk:
            parts.append((chunk, hl))
        hl = not hl
    f = pfont(size)
    ws = [d.textbbox((0, 0), c, font=f, stroke_width=int(sw * SS))[2] for c, _ in parts]
    x = W * SS / 2 - sum(ws) / 2
    for (c, h), w in zip(parts, ws):
        d.text((x, y * SS), c, font=f, fill=(255, 226, 0) if h else (255, 255, 255),
               stroke_width=int(sw * SS), stroke_fill=(0, 0, 0))
        x += w


def overlay(c, t):
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    l1, l2 = c["title"]
    top = c.get("video_top", 520)
    # 잘나가는 예능 숏츠 제목: 검정 배경 위 흰 줄 + 노란 줄, 아주 두꺼운 고딕
    center_text(d, top - 330, l1, 92, (255, 255, 255))
    center_text(d, top - 205, l2, 104, (255, 226, 0))
    for a, b, s in c.get("notes", []):
        if a <= t < b:
            p = ms.ease_out_back((t - a) / 0.25)
            emo = None
            for e in ("👍", "👇"):
                if e in s:
                    emo, s = e, s.replace(" " + e, "")
            rich_line(d, c.get("note_y", 1390), s, 72 * max(0.3, min(1.0, p)))
            if emo and p > 0.9:
                em = ms.emoji(emo, 100)
                img.alpha_composite(em, (int(540 * SS - em.width / 2), int((c.get("note_y", 1390) + 110) * SS)))
    center_text(d, 1855, c["credit"], 26, (150, 150, 150), weight="Bold")
    return img.reduce(SS)


def main():
    c = CONFIGS[sys.argv[1]] if len(sys.argv) > 1 else CONFIG
    os.makedirs(os.path.dirname(c["out"]), exist_ok=True)
    base = c["out"] + ".base.mp4"
    build_base(c, base)
    dec = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", base, "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", base,
                            "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "19",
                            "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-shortest", "-movflags", "+faststart", c["out"]], stdin=subprocess.PIPE)
    fs, n = W * H * 3, 0
    while True:
        raw = dec.stdout.read(fs)
        if len(raw) < fs:
            break
        fr = Image.frombytes("RGB", (W, H), raw)
        ov = overlay(c, n / FPS)
        fr.paste(ov, (0, 0), ov)
        enc.stdin.write(fr.tobytes())
        if n == int(c.get("thumb_at", 6.5) * FPS):
            fr.save(os.path.splitext(c["out"])[0] + "_thumb.png")
        n += 1
    enc.stdin.close()
    enc.wait()
    dec.wait()
    os.remove(base)
    print("done:", c["out"], f"{n / FPS:.1f}s")


if __name__ == "__main__":
    main()
