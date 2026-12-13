#!/usr/bin/env python3
"""롱폼(가로 16:9) 모음 영상 만들기: 인트로 카드 → 챕터 카드 + 원본 구간들 → 아웃트로(출처 목록).

사용법:  python3 make_longform.py kyk_long
원본은 모두 재사용 허용(CC BY) 영상만 쓴다. 각 구간 화면 오른쪽 아래에 출처를 계속 표시한다.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(ROOT, "fonts")
W, H, FPS = 1920, 1080, 30
ACCENT = (255, 40, 120)

CONFIGS = {
    "kyk_long": dict(
        out=os.path.join(ROOT, "../output/long_kyk.mp4"),
        title=("식빵언니 김연경", "웃긴 비하인드 모음ㅋㅋ"),
        chapters=[
            dict(name="1. 주접 댓글 읽은 김연경",
                 src="../clips/kovo4/source.mp4", credit="KOVO 코보티비 (CC BY) youtu.be/gpZWYVFBSS8",
                 segments=[(0.0, 199.5)]),
            dict(name="2. 배구 퀴즈 정답은 무조건 김연경?",
                 src="../clips/kovo2/source.mp4", credit="KOVO 코보티비 (CC BY) youtu.be/kvcTDe5D4mg",
                 segments=[(60.0, 100.0), (228.0, 246.0), (334.0, 382.5)]),
            dict(name="3. 아시아선수권 비하인드: \"나 10만!\"",
                 src="../clips/kovo3/source.mp4", credit="KOVO 코보티비 (CC BY) youtu.be/Q8fTk9N17lI",
                 segments=[(0.0, 188.9)]),
            dict(name="4. 국대 주장 신영석 × 김연경 인터뷰",
                 src="../clips/kovo5/source.mp4", credit="KOVO 코보티비 (CC BY) youtu.be/SGkqPVKABto",
                 segments=[(0.0, 239.5)]),
        ],
    ),
}


def font(size, weight="Black"):
    return ImageFont.truetype(os.path.join(FONTS, f"Pretendard-{weight}.otf"), size)


def center(d, y, text, size, fill, weight="Black", sw=0):
    f = font(size, weight)
    w = d.textbbox((0, 0), text, font=f, stroke_width=sw)[2]
    d.text(((W - w) / 2, y), text, font=f, fill=fill, stroke_width=sw, stroke_fill=(0, 0, 0))


def card_png(path, lines):
    """흰 배경 카드: [(text, size, color, stroke), ...]를 세로 가운데 정렬."""
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    total = sum(s + 30 for _, s, _, _ in lines)
    y = (H - total) / 2
    for text, size, color, sw in lines:
        center(d, y, text, size, color, sw=sw)
        y += size + 30
    img.save(path)


def credit_png(path, text):
    """구간 위에 얹는 투명 출처 표시 (오른쪽 아래)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(26, "Bold")
    w = d.textbbox((0, 0), text, font=f)[2]
    d.rounded_rectangle((W - w - 44, H - 66, W - 16, H - 20), 10, fill=(0, 0, 0, 140))
    d.text((W - w - 30, H - 62), text, font=f, fill=(255, 255, 255, 230))
    img.save(path)


ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]


def render_card(png, dur, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", str(dur), "-i", png,
                    "-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=48000:cl=stereo",
                    "-vf", f"fade=t=in:d=0.3,fade=t=out:st={dur - 0.3}:d=0.3,format=yuv420p",
                    *ENC, "-shortest", out], check=True)


def render_seg(src, a, b, credit, out):
    d = b - a
    fc = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,"
          f"setsar=1,fps={FPS}[v0];[v0][1:v]overlay=0:0,"
          f"fade=t=in:d=0.3,fade=t=out:st={d - 0.3:.2f}:d=0.3[v];"
          f"[0:a]afade=t=in:d=0.3,afade=t=out:st={d - 0.3:.2f}:d=0.3,aresample=48000[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(a), "-t", f"{d:.3f}", "-i", src,
                    "-i", credit, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", *ENC, out], check=True)


def main(name):
    c = CONFIGS[name]
    tmp = c["out"] + ".parts"
    os.makedirs(tmp, exist_ok=True)
    parts = []

    p = os.path.join(tmp, "intro.png")
    card_png(p, [(c["title"][0], 110, (17, 17, 17), 0), (c["title"][1], 130, ACCENT, 8)])
    parts.append(os.path.join(tmp, "intro.mp4"))
    render_card(p, 3.5, parts[-1])

    chapter_starts, t = [], 0.0
    t += 3.5
    for i, ch in enumerate(c["chapters"]):
        chapter_starts.append((t, ch["name"]))
        p = os.path.join(tmp, f"ch{i}.png")
        card_png(p, [(ch["name"], 96, (17, 17, 17), 0)])
        parts.append(os.path.join(tmp, f"ch{i}.mp4"))
        render_card(p, 2.5, parts[-1])
        t += 2.5
        cp = os.path.join(tmp, f"credit{i}.png")
        credit_png(cp, "영상: " + ch["credit"])
        for j, (a, b) in enumerate(ch["segments"]):
            parts.append(os.path.join(tmp, f"ch{i}_{j}.mp4"))
            render_seg(os.path.join(ROOT, ch["src"]), a, b, cp, parts[-1])
            t += b - a

    p = os.path.join(tmp, "outro.png")
    lines = [("영상 출처 (크리에이티브 커먼즈 저작자 표시)", 54, (17, 17, 17), 0)]
    lines += [(ch["credit"], 40, (80, 80, 80), 0) for ch in c["chapters"]]
    card_png(p, lines)
    parts.append(os.path.join(tmp, "outro.mp4"))
    render_card(p, 5.0, parts[-1])

    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{q}'\n" for q in parts)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", "-movflags", "+faststart", c["out"]], check=True)

    # 유튜브 설명란용 챕터(타임스탬프) 목록
    chap = c["out"].replace(".mp4", "_chapters.txt")
    with open(chap, "w") as f:
        pass  # 유튜브 챕터는 00:00 시작 + 10초 이상이어야 해서 인트로는 첫 챕터에 포함
        for k, (s, n) in enumerate(chapter_starts):
            s = 0 if k == 0 else s
            f.write(f"{int(s // 60):02d}:{int(s % 60):02d} {n[3:] if n[1] == '.' else n}\n")
        f.write("\n영상 출처 (CC BY):\n")
        f.writelines(f"- {ch['credit']}\n" for ch in c["chapters"])
    print("done:", c["out"], f"{t + 5.0:.1f}s")


if __name__ == "__main__":
    main(sys.argv[1])
