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

from PIL import Image, ImageDraw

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
                  (445.0, 453.0),   # 연주 + 어떤 고등학생이 이렇게 쳐.. / (입시생이라고?)
                  (821.0, 837.0)],  # 급현타 → 몰래카메라였습니다 → 자동 기립 → 속았어
        crop_w=1100,
        title=("세계 탑 피아니스트가", "입시생인 척 했더니"),
        notes=[(0.0, 6.0, "교수님들 *단체 멘붕* 온 이유"),
               (6.0, 14.5, "입시생들에게 *매서운* 심사평"),
               (14.5, 22.5, "그런데 이 입시생의 *정체*는…"),
               (22.5, 27.5, "세계 *탑 클래스* 피아니스트 ㅋㅋ"),
               (27.5, 35.5, "*몰래카메라* 공개 → 자동 기립"),
               (35.5, 38.5, "여러분도 속았을까요? 👇")],
        credit="원본: 또모TOWMOO (CC BY) youtu.be/WTPlp90DvM0",
    ),
}


def build_base(c, path):
    segs = c["segments"]
    cw = c["crop_w"]
    vh = int(round(720 * W / cw / 2) * 2)          # 전경 높이
    # 구간마다 따로 잘라 만든 뒤 이어 붙인다 (긴 원본을 통째로 버퍼링하지 않도록)
    pieces = []
    for i, (a, b) in enumerate(segs):
        d = b - a
        fc = (f"[0:v]crop={cw}:720,split[f][g];"
              f"[g]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"boxblur=30:2,eq=brightness=-0.12[bg];"
              f"[f]scale={W}:{vh}[fg];"
              f"[bg][fg]overlay=0:(H-h)/2-40,fps={FPS},setsar=1[v];"
              f"[0:a]afade=t=in:d=0.04,afade=t=out:st={d - 0.05:.2f}:d=0.05,aresample=48000[a]")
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


def overlay(c, t):
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    l1, l2 = c["title"]
    d.rectangle(P(0, 0, W, 330), fill=(0, 0, 0, 255))
    text_center(d, 540, 70, l1, 76, sw=2.5, stroke=(255, 255, 255))
    text_center(d, 540, 175, l2, 84, fill=(255, 221, 0), sw=2.5, stroke=(255, 221, 0))
    for a, b, s in c["notes"]:
        if a <= t < b:
            p = ms.ease_out_back((t - a) / 0.25)
            emo = None
            for e in ("👍", "👇"):
                if e in s:
                    emo, s = e, s.replace(" " + e, "")
            draw_rich(d, 540, 1450, s, 66 * max(0.3, min(1.0, p)))
            if emo and p > 0.9:
                em = ms.emoji(emo, 90)
                img.alpha_composite(em, (int(540 * SS - em.width / 2), int(1560 * SS)))
    text_center(d, 540, 1850, c["credit"], 26, fill=(220, 220, 220), sw=0)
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
