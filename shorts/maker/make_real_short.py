#!/usr/bin/env python3
"""실사 영상 숏츠 제작 프로그램.

스톡 실사 클립(Pexels, 무료 라이선스)을 잘라 9:16으로 이어 붙이고,
순위 배너, 자막, 효과음, 배경음악을 입혀 유튜브 숏츠 MP4를 만듭니다.

사용법:  python3 make_real_short.py <클립폴더> <출력폴더>
"""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

import make_short as ms
from make_short import P, SS, W, H, FPS, SR, ease_out_back, emoji, font, text_center

# (클립 파일, 시작 초, 길이 초)
SCENES = [
    dict(kind="hook", clips=[("hook.mp4", 0.0, 3.5)],
         title=["외국인들 경악한", "한국 문화 TOP 3"]),
    dict(kind="rank", rank=3, clips=[("cafe.mp4", 1.0, 7.0)],
         head="카페에 노트북 두고 가도", head2="아무도 안 가져감",
         sub="노트북·폰으로 자리 맡는 게 일상"),
    dict(kind="rank", rank=2, clips=[("kimbap.mp4", 32.0, 4.0), ("sandwich.mp4", 2.0, 3.0)],
         head="편의점 음식이", head2="식당 수준",
         sub="편의점 간식 하나에 감동 😋"),
    dict(kind="rank", rank=1, clips=[("subway.mp4", 0.0, 7.0)],
         head="지하철이 깨끗하고", head2="와이파이까지 터짐",
         sub="스크린도어 + 무료 와이파이 + 정시 도착"),
    dict(kind="cta", clips=[("namsan.mp4", 2.0, 4.0)],
         title=["여러분 나라는", "어때요?"], sub="댓글로 알려주세요"),
]

CREDITS = "영상: Pexels (Sherine, Sam Lion, Airam Dato-on, Mizuno K, FREE VIDEO HAPPY)"


def build_base(clipdir, out):
    """클립을 잘라 1080x1920 / 30fps로 맞추고 하나로 이어 붙인다."""
    inputs, filters, labels = [], [], []
    i = 0
    for sc in SCENES:
        for f, ss, dur in sc["clips"]:
            inputs += ["-ss", str(ss), "-t", str(dur), "-i", os.path.join(clipdir, f)]
            filters.append(
                f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"fps={FPS},setsar=1,trim=duration={dur},setpts=PTS-STARTPTS,"
                f"eq=saturation=1.12:contrast=1.04[v{i}]")
            labels.append(f"[v{i}]")
            i += 1
    fc = ";".join(filters) + ";" + "".join(labels) + f"concat=n={i}:v=1:a=0[out]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc,
                    "-map", "[out]", "-an", "-c:v", "libx264", "-crf", "16", "-preset", "fast", out],
                   check=True)


def overlay(sc, lt, gt):
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    k = sc["kind"]
    if k in ("hook", "cta"):
        # 가독성용 어두운 그라데이션
        for y in range(0, 760, 20):
            a = int(170 * (1 - y / 760))
            d.rectangle(P(0, y, W, y + 20), fill=(0, 0, 0, a))
        for i, line in enumerate(sc["title"]):
            s = ease_out_back((lt - i * 0.25) / 0.45)
            if s > 0:
                text_center(d, 540, 200 + i * 150, line, 104,
                            fill=(255, 255, 255) if i == 0 else (255, 225, 0), sw=12, scale=s)
        if k == "cta" and lt > 0.8:
            text_center(d, 540, 520, sc["sub"], 64, sw=8)
            em = emoji("👇", 110)
            bob = 15 * np.sin(gt * 8)
            img.alpha_composite(em, (int(540 * SS - em.width / 2), int((630 + bob) * SS)))
        return img

    # 상단 순위 배너
    d.rectangle(P(0, 0, W, 380), fill=(0, 0, 0, 165))
    s = ease_out_back(lt / 0.45)
    text_center(d, 540, 36, f"{sc['rank']}위", 124, fill=(255, 214, 0), sw=10, scale=max(0.01, s))
    if lt > 0.25:
        p = ease_out_back((lt - 0.25) / 0.4)
        text_center(d, 540, 185, sc["head"], 66, sw=7, scale=max(0.01, p))
        text_center(d, 540, 272, sc["head2"], 76, fill=(255, 235, 120), sw=8, scale=max(0.01, p))
    # 하단 자막
    if lt > 1.2:
        sub = sc["sub"]
        has_emoji = "😋" in sub
        txt = sub.replace(" 😋", "")
        f = font(54)
        bb = d.textbbox((0, 0), txt, font=f)
        tw = (bb[2] - bb[0]) / SS + (80 if has_emoji else 0)
        d.rounded_rectangle(P(540 - tw / 2 - 40, 1600, 540 + tw / 2 + 40, 1710),
                            radius=30 * SS, fill=(0, 0, 0, 170))
        d.text(((540 - tw / 2) * SS, 1622 * SS), txt, font=f, fill="white")
        if has_emoji:
            em = emoji("😋", 64)
            img.alpha_composite(em, (int((540 + tw / 2 - 66) * SS), int(1622 * SS)))
    return img


def main():
    clipdir = sys.argv[1]
    outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    base = os.path.join(outdir, "_base.mp4")
    build_base(clipdir, base)

    tl, t0 = [], 0.0
    for sc in SCENES:
        dur = sum(c[2] for c in sc["clips"])
        tl.append((t0, dur, sc))
        t0 += dur
    total = t0

    wav = os.path.join(outdir, "_music.wav")
    pcm = ms.synth_audio(total, [s for s, _, sc in tl if sc.get("rank")] + [0.15])
    with wave.open(wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    dec = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", base, "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    mp4 = os.path.join(outdir, "short_real.mp4")
    enc = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4,
    ], stdin=subprocess.PIPE)

    fsize = W * H * 3
    n = 0
    while True:
        raw = dec.stdout.read(fsize)
        if len(raw) < fsize:
            break
        gt = n / FPS
        frame = Image.frombytes("RGB", (W, H), raw)
        for start, dur, sc in tl:
            if start <= gt < start + dur:
                ov = overlay(sc, gt - start, gt).reduce(SS)
                frame.paste(ov, (0, 0), ov)
                if start > 0 and gt - start < 0.1:  # 전환 플래시
                    frame = Image.blend(frame, Image.new("RGB", frame.size, "white"),
                                        0.7 * (1 - (gt - start) / 0.1))
                break
        enc.stdin.write(frame.tobytes())
        if n == int(1.8 * FPS):
            frame.save(os.path.join(outdir, "thumbnail_real.png"))
        n += 1
    enc.stdin.close()
    enc.wait()
    dec.wait()
    os.remove(base)
    os.remove(wav)
    print("done:", mp4, f"{n / FPS:.1f}s")


if __name__ == "__main__":
    main()
