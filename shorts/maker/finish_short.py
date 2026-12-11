#!/usr/bin/env python3
"""숏츠 마무리 프로그램: 클립 1개 → 업로드용 숏츠.

AI나 스톡 클립의 '너무 깨끗한' 느낌을 줄이고(폰 촬영 질감), 떡상 숏츠 공식의 자막 틀을 입힙니다.
- 폰 촬영 질감: 미세한 손떨림, 필름 그레인, 약간의 색 보정, 가벼운 압축감
- 현장음: 식당이나 카페 웅성임 같은 앰비언스 바닥음(원본 소리 위에 작게)
- 상단 고정 제목(검정 바 + 흰/노랑 볼드), 하단 대사 자막(핵심어만 색 강조)

사용법:
  python3 finish_short.py 입력.mp4 출력.mp4 --title "한국 5년 살다|미국 간 외국인" \
      --sub "0.3-2.0:저기요~!" --sub "3.5-7.5:아… 여기 *미국*이지." [--keep-audio]
  · 제목의 | 는 줄바꿈, 두 번째 줄은 노란색
  · 자막의 *단어*는 노란색 강조
"""
import argparse
import os
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw

import make_short as ms
from make_short import P, SS, W, H, FPS, SR, font, text_center


def probe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return float(out.strip())


def has_audio(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
                          "stream=index", "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return bool(out.strip())


def ambience(total, path):
    """실내 웅성임 비슷한 바닥음: 저역 강조 노이즈 + 아주 작은 식기 소리."""
    n = int(total * SR)
    rng = np.random.default_rng(7)
    x = rng.standard_normal(n)
    # 단순 저역 통과 (이동 평균 두 번)
    k = 60
    x = np.convolve(x, np.ones(k) / k, mode="same")
    x = np.convolve(x, np.ones(k) / k, mode="same")
    x *= 1 + 0.3 * np.sin(2 * np.pi * 0.3 * np.arange(n) / SR)
    for t in rng.uniform(0.5, total - 0.5, size=max(1, int(total / 2.5))):  # 식기 '딸깍'
        s = int(t * SR)
        L = int(0.05 * SR)
        x[s:s + L] += 0.6 * np.sin(2 * np.pi * rng.uniform(2500, 4200) * np.arange(L) / SR) * np.exp(-np.arange(L) / SR * 90)
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.25
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def draw_rich(d, cx, y, s, size):
    """*강조* 단어만 노란색으로 그리는 가운데 정렬 자막."""
    parts, hl = [], False
    for i, chunk in enumerate(s.split("*")):
        if chunk:
            parts.append((chunk, hl))
        hl = not hl
    f = font(size)
    sw = int(7 * SS)
    widths = [d.textbbox((0, 0), c, font=f, stroke_width=sw)[2] for c, _ in parts]
    x = cx * SS - sum(widths) / 2
    for (c, h), wdt in zip(parts, widths):
        d.text((x, y * SS), c, font=f, fill=(255, 221, 0) if h else (255, 255, 255),
               stroke_width=sw, stroke_fill=(0, 0, 0))
        x += wdt


def overlay(title, subs, t):
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    l1, _, l2 = title.partition("|")
    d.rectangle(P(0, 0, W, 330 if l2 else 220), fill=(0, 0, 0, 255))
    text_center(d, 540, 70, l1, 76, sw=2.5, stroke=(255, 255, 255))
    if l2:
        text_center(d, 540, 175, l2, 84, fill=(255, 221, 0), sw=2.5, stroke=(255, 221, 0))
    for (a, b, s) in subs:
        if a <= t < b:
            p = ms.ease_out_back((t - a) / 0.25)
            draw_rich(d, 540, 1330, s, 70 * max(0.3, min(1.0, p)))
    return img.reduce(SS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--title", default="")
    ap.add_argument("--sub", action="append", default=[])
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--dur", type=float, default=0.0)
    ap.add_argument("--keep-audio", action="store_true", help="원본 소리(대사)를 살림")
    a = ap.parse_args()

    subs = []
    for s in a.sub:
        rng, _, text = s.partition(":")
        x, _, y = rng.partition("-")
        subs.append((float(x), float(y), text))

    total = a.dur or (probe_duration(a.inp) - a.start)
    tmp = a.out + ".work"
    os.makedirs(tmp, exist_ok=True)

    # 1) 폰 촬영 질감: 9:16 맞춤 + 미세 손떨림 + 그레인 + 색감
    shaky = os.path.join(tmp, "base.mp4")
    vf = (f"scale={W + 40}:{H + 72}:force_original_aspect_ratio=increase,"
          f"crop={W}:{H}:x='(in_w-{W})/2+6*sin(t*2.1)+3*sin(t*5.3)':y='(in_h-{H})/2+5*sin(t*1.7)+3*cos(t*4.1)',"
          f"fps={FPS},eq=contrast=1.03:saturation=0.94:gamma=1.02,"
          f"noise=alls=9:allf=t,unsharp=3:3:-0.3")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(a.start), "-t", str(total),
                    "-i", a.inp, "-vf", vf, "-an", "-c:v", "libx264", "-crf", "14", "-preset", "fast", shaky],
                   check=True)

    # 2) 자막 합성
    dec = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", shaky, "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    silent = os.path.join(tmp, "silent.mp4")
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                            "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p", silent],
                           stdin=subprocess.PIPE)
    fs, n = W * H * 3, 0
    while True:
        raw = dec.stdout.read(fs)
        if len(raw) < fs:
            break
        fr = Image.frombytes("RGB", (W, H), raw)
        ov = overlay(a.title, subs, n / FPS)
        fr.paste(ov, (0, 0), ov)
        enc.stdin.write(fr.tobytes())
        if n == int(0.8 * FPS):
            fr.save(os.path.splitext(a.out)[0] + "_thumb.png")
        n += 1
    enc.stdin.close()
    enc.wait()
    dec.wait()

    # 3) 소리: 원본 대사 + 현장음 바닥
    amb = os.path.join(tmp, "amb.wav")
    ambience(total, amb)
    if a.keep_audio and has_audio(a.inp):
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-ss", str(a.start), "-t", str(total),
               "-i", a.inp, "-i", amb, "-filter_complex",
               "[1:a]volume=1.0[v];[2:a]volume=0.35[b];[v][b]amix=inputs=2:normalize=0[a]",
               "-map", "0:v", "-map", "[a]"]
    else:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", amb, "-map", "0:v", "-map", "1:a"]
    subprocess.run(cmd + ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                          "-movflags", "+faststart", a.out], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    print("done:", a.out, f"{n / FPS:.1f}s")


if __name__ == "__main__":
    main()
