#!/usr/bin/env python3
"""크리스마스 캐럴 모음 롱폼(1920x1080) 만들기.

퍼블릭 도메인 캐럴 멜로디(carol_songs.py)를 직접 편곡해 MIDI로 만들고 fluidsynth로 연주(피아노/오르골/스트링).
화면: 밤하늘 배경 + 트리 + 곡 제목/가사 + 눈 내리는 애니메이션.
사용법: python3 make_carol.py [audio|video|all]
"""
import math
import os
import random
import subprocess
import sys

import mido
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carol_songs import SONGS  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(ROOT, "fonts")
WORK = os.path.join(ROOT, "../output/carol_work")
OUT = os.path.join(ROOT, "../output/long_carol.mp4")
SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
W, H, FPS = 1920, 1080, 24
TPB = 480
CYCLES = 2  # 같은 순서로 두 번 → 약 1시간

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi_num(tok):
    name, octv = tok[:-1], int(tok[-1])
    n = NOTE[name[0]] + (1 if "#" in name else 0) - (1 if "b" in name[1:] else 0)
    return 12 * (octv + 1) + n


def chord_notes(sym):
    root = sym[0]
    rest = sym[1:]
    acc = 0
    if rest.startswith("#"):
        acc, rest = 1, rest[1:]
    elif rest.startswith("b"):
        acc, rest = -1, rest[1:]
    r = NOTE[root] + acc
    minor = rest.startswith("m")
    seventh = "7" in rest
    ivs = [0, 3 if minor else 4, 7] + ([10] if seventh else [])
    return r, ivs


def voicing(sym, tr):
    r, ivs = chord_notes(sym)
    r = (r + tr) % 12
    notes = []
    for iv in ivs:
        n = 48 + (r + iv) % 12  # C3..B3
        if n < 52:
            n += 12  # E3..D#4 범위로
        notes.append(n)
    bass = 36 + r if 36 + r >= 40 else 48 + r  # E2..D#3
    return bass, sorted(notes)


def parse_bar(s, tr):
    out = []
    for tok in s.split():
        n, d = tok.split(":")
        out.append((None if n == "R" else midi_num(n) + tr, float(d)))
    return out


ARR = [
    # 1회차: 피아노 솔로 / 2회차: 오르골+스트링 / 3회차: 피아노+스트링+첼레스타, 이후 반복
    dict(name="piano", mel=[(0, 0, 92)], pad=None, lh=True),
    dict(name="musicbox", mel=[(10, 12, 88)], pad=(48, 46), lh=False, bass=(32, 60)),
    dict(name="full", mel=[(0, 0, 90), (8, 12, 52)], pad=(48, 50), lh=True),
]


def build_midi(song, path):
    tr = song["transpose"]
    meter = song["meter"]
    bars = [parse_bar(b, tr) for b in song["bars"]]
    for i, b in enumerate(bars):
        tot = sum(d for _, d in b)
        assert abs(tot - meter) < 1e-6, (song["key"], i, tot)
    assert len(bars) == len(song["chords"]), song["key"]
    events = []  # (tick, type, ch, note, vel)

    def note(ch, t0, dur, n, vel):
        events.append((int(t0 * TPB), 1, ch, n, vel))
        events.append((int((t0 + dur) * TPB) - 2, 0, ch, n, 0))

    programs = {}
    chan_of = {}

    def chan(prog):
        if prog not in chan_of:
            c = len(chan_of)
            if c >= 9:
                c += 1
            chan_of[prog] = c
            programs[c] = prog
        return chan_of[prog]

    rnd = random.Random(song["key"])
    t = 0.0
    # 인트로: 첫 코드 한 마디
    first = next(c for c in song["chords"] if c)
    bass, vc = voicing(first.split()[0], tr)
    pc = chan(0)
    note(pc, t, meter, bass, 60)
    for k, n in enumerate(vc):
        note(pc, t + 0.12 * k, meter - 0.12 * k, n, 50)
    t += meter
    npass = song["passes"]
    for p in range(npass):
        arr = ARR[p % len(ARR)]
        last_pass = p == npass - 1
        for bi, (bar, csym) in enumerate(zip(bars, song["chords"])):
            # 멜로디
            bt = t
            for n, d in bar:
                if n is not None:
                    for prog, octv, vel in arr["mel"]:
                        v = max(30, min(120, vel + rnd.randint(-6, 6) + (6 if abs(bt - t) < 1e-6 else 0)))
                        dur = d * (0.95 if prog != 10 else 1.6)
                        note(chan(prog), bt, dur, n + octv, v)
                bt += d
            # 반주
            if csym:
                parts = csym.split()
                seg = meter / len(parts)
                for si, sym in enumerate(parts):
                    s0 = t + si * seg
                    bass, vc = voicing(sym, tr)
                    if arr.get("lh"):
                        pc = chan(0)
                        note(pc, s0, seg if seg <= 1 else min(seg, 1.5), bass, 58)
                        if meter == 3 and seg == 3:
                            for b in (1, 2):
                                for n in vc:
                                    note(pc, s0 + b, 0.9, n, 42)
                        elif seg >= 2:
                            # 분산화음
                            steps = [vc[0], vc[1 % len(vc)], vc[2 % len(vc)], vc[1 % len(vc)]]
                            k = 0
                            x = 1.0 if seg >= 4 else 0.5
                            while x < seg - 1e-6:
                                note(pc, s0 + x, 0.5, steps[k % 4] + (12 if k % 4 == 2 else 0), 40)
                                k += 1
                                x += 0.5
                        else:
                            for n in vc:
                                note(pc, s0 + 0.5 * (seg > 0.5), seg / 2, n, 40)
                    if arr.get("pad"):
                        prog, vel = arr["pad"]
                        for n in vc:
                            note(chan(prog), s0, seg, n + 12, vel)
                    if arr.get("bass"):
                        prog, vel = arr["bass"]
                        note(chan(prog), s0, seg * 0.9, bass, vel)
            t += meter
            if last_pass and bi == len(bars) - 1:
                pass
    # 엔딩: 마지막 코드 길게
    lastc = song["chords"][-1].split()[-1]
    bass, vc = voicing(lastc, tr)
    pc = chan(0)
    note(pc, t, meter * 2, bass, 55)
    for k, n in enumerate(vc + [vc[0] + 12]):
        note(pc, t + 0.15 * k, meter * 2 - 0.15 * k, n, 45)
    t += meter * 2 + 1.5

    mid = mido.MidiFile(ticks_per_beat=TPB)
    tr0 = mido.MidiTrack()
    mid.tracks.append(tr0)
    tr0.append(mido.MetaMessage("set_tempo", tempo=int(60_000_000 / song["tempo"]), time=0))
    for c, prog in programs.items():
        tr0.append(mido.Message("program_change", channel=c, program=prog, time=0))
        tr0.append(mido.Message("control_change", channel=c, control=91, value=70, time=0))
        tr0.append(mido.Message("control_change", channel=c, control=7, value=100, time=0))
    events.sort(key=lambda e: (e[0], e[1]))
    now = 0
    for tick, typ, ch, n, vel in events:
        dt = max(0, tick - now)
        now += dt
        tr0.append(mido.Message("note_on" if typ else "note_off", channel=ch, note=n, velocity=vel, time=dt))
    tr0.append(mido.MetaMessage("end_of_track", time=int(1.5 * TPB)))
    mid.save(path)
    return t * 60.0 / song["tempo"]


def render_audio():
    os.makedirs(WORK, exist_ok=True)
    total = 0
    for i, s in enumerate(SONGS):
        mp = os.path.join(WORK, f"{i:02d}_{s['key']}.mid")
        raw = mp[:-4] + "_raw.wav"
        wav = mp[:-4] + ".wav"
        build_midi(s, mp)
        subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.5", "-r", "44100", "-F", raw, SF2, mp], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
                        "silenceremove=start_periods=1:start_threshold=-60dB,areverse,"
                        "silenceremove=start_periods=1:start_threshold=-55dB,areverse,"
                        "loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=in:d=0.3,apad=pad_dur=1.2",
                        "-ar", "44100", "-ac", "2", wav], check=True)
        os.remove(raw)
        d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                           "-of", "csv=p=0", wav]).decode())
        s["_dur"] = d
        print(f"{i+1:2d} {s['kr']:<22} {d:6.1f}s")
        total += d
    print("cycle", round(total, 1), "s =", round(total / 60, 1), "min")


# ---------------- 화면 ----------------

def font(size, w="Black"):
    return ImageFont.truetype(os.path.join(FONTS, f"Pretendard-{w}.otf"), size)


BG_DIR = os.path.join(ROOT, "carol_bg")


def base_bg(kind="video"):
    f = os.path.join(BG_DIR, f"{kind}_bg.png")
    if os.path.exists(f):
        img = Image.open(f).convert("RGB").resize((W, H))
        # 왼쪽 글자 영역을 살짝 어둡게
        sh = Image.new("L", (W, H))
        sd = ImageDraw.Draw(sh)
        for x in range(W):
            sd.line([(x, 0), (x, H)], fill=int(110 * max(0.0, 1 - x / (W * 0.55))))
        return Image.composite(Image.new("RGB", (W, H), (5, 10, 35)), img, sh)
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=(int(10 + 18 * k), int(18 + 22 * k), int(48 + 30 * k)))
    rnd = random.Random(7)
    # 보케 불빛
    glow = Image.new("RGB", (W, H))
    g = ImageDraw.Draw(glow)
    cols = [(255, 190, 90), (255, 90, 90), (120, 220, 140), (255, 230, 160)]
    for _ in range(40):
        x, y, r = rnd.randint(0, W), rnd.randint(int(H * 0.45), H), rnd.randint(18, 60)
        c = rnd.choice(cols)
        g.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(v * 0.45) for v in c))
    glow = glow.filter(ImageFilter.GaussianBlur(22))
    img = _add(img, glow)
    # 별
    d = ImageDraw.Draw(img)
    for _ in range(160):
        x, y = rnd.randint(0, W), rnd.randint(0, int(H * 0.55))
        b = rnd.randint(120, 255)
        d.point((x, y), fill=(b, b, b))
    # 눈 언덕
    d.ellipse([-300, H - 150, 1100, H + 400], fill=(225, 232, 245))
    d.ellipse([700, H - 110, W + 400, H + 400], fill=(210, 220, 238))
    # 트리
    tx, ty = 1500, 230
    d.rectangle([tx - 28, ty + 640, tx + 28, ty + 730], fill=(90, 55, 30))
    for k, (w2, y0, y1) in enumerate([(330, 420, 680), (270, 270, 520), (200, 140, 370), (130, 40, 230)]):
        d.polygon([(tx, ty + y0 - (y1 - y0) * 0.55), (tx - w2, ty + y1), (tx + w2, ty + y1)],
                  fill=(22 + 6 * k, 110 + 10 * k, 60 + 4 * k))
    # 오너먼트
    for _ in range(38):
        yy = rnd.randint(ty + 60, ty + 670)
        half = (yy - ty) * 0.46
        xx = rnd.randint(int(tx - half + 20), int(tx + half - 20))
        c = rnd.choice(cols)
        r = rnd.randint(8, 14)
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=c)
    # 별(트리 꼭대기)
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = 46 if k % 2 == 0 else 19
        pts.append((tx + rr * math.cos(a), ty - 40 + rr * math.sin(a)))
    d.polygon(pts, fill=(255, 215, 80))
    return img


def _add(a, b):
    from PIL import ImageChops
    return ImageChops.add(a, b)


def song_card(bg, i, s, path):
    img = bg.copy()
    d = ImageDraw.Draw(img)
    # 상단 헤더
    d.text((90, 60), "크리스마스 캐럴 모음 1시간", font=font(54), fill=(255, 225, 120))
    d.text((92, 132), "피아노 · 오르골 · 스트링 연주  |  웃음더하기", font=font(30, "Bold"), fill=(200, 210, 235))
    # 곡 정보
    d.text((90, 300), f"♪ {i+1:02d}", font=font(56, "ExtraBold"), fill=(255, 120, 140))
    d.text((90, 370), s["kr"], font=font(96 if len(s["kr"]) <= 10 else 74), fill=(255, 255, 255),
           stroke_width=3, stroke_fill=(10, 20, 50))
    d.text((94, 490), s["en"], font=font(46, "Bold"), fill=(255, 225, 120))
    d.text((94, 552), s["year"], font=font(28, "Bold"), fill=(170, 185, 215))
    y = 640
    for line in s["lyrics"]:
        d.text((96, y), line, font=font(40, "Bold"), fill=(235, 240, 255), stroke_width=2, stroke_fill=(10, 20, 50))
        y += 62
    # 다음 곡
    nxt = SONGS[(i + 1) % len(SONGS)]
    d.text((96, H - 70), f"다음 곡  ›  {nxt['kr']}", font=font(30, "Bold"), fill=(190, 205, 235))
    img.save(path)


def snow_loop(path, secs=12):
    import numpy as np
    rnd = random.Random(3)
    n = secs * FPS
    flakes = []
    for _ in range(260):
        k = rnd.choice([1, 1, 2])
        flakes.append(dict(x=rnd.uniform(0, W), y=rnd.uniform(0, H + 60), k=k, r=rnd.uniform(1.5, 4.5) * (1.3 if k == 1 else 0.8),
                           amp=rnd.uniform(8, 30), ph=rnd.uniform(0, 6.28), m=rnd.choice([1, 2])))
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", path],
                         stdin=subprocess.PIPE)
    for f in range(n):
        tt = f / n
        im = Image.new("L", (W, H))
        d = ImageDraw.Draw(im)
        for fl in flakes:
            y = (fl["y"] + tt * fl["k"] * (H + 60)) % (H + 60) - 30
            x = fl["x"] + fl["amp"] * math.sin(2 * math.pi * fl["m"] * tt + fl["ph"])
            r = fl["r"]
            d.ellipse([x - r, y - r, x + r, y + r], fill=230 if r > 3 else 180)
        im = im.filter(ImageFilter.GaussianBlur(0.8))
        p.stdin.write(np.asarray(im).tobytes())
    p.stdin.close()
    p.wait()


def render_video():
    os.makedirs(WORK, exist_ok=True)
    bg = base_bg()
    snow = os.path.join(WORK, "snow.mp4")
    if not os.path.exists(snow):
        snow_loop(snow)
    parts = []
    for i, s in enumerate(SONGS):
        wav = os.path.join(WORK, f"{i:02d}_{s['key']}.wav")
        card = os.path.join(WORK, f"{i:02d}_{s['key']}.png")
        seg = os.path.join(WORK, f"{i:02d}_{s['key']}.mp4")
        song_card(bg, i, s, card)
        d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                           "-of", "csv=p=0", wav]).decode())
        if not os.path.exists(seg):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-r", str(FPS), "-i", card,
                            "-stream_loop", "-1", "-i", snow, "-i", wav, "-filter_complex",
                            "[0:v]format=gbrp[b];[1:v]format=gbrp[s];[b][s]blend=all_mode=screen,"
                            f"fade=t=in:d=0.6,fade=t=out:st={d-0.6:.2f}:d=0.6,format=yuv420p[v]",
                            "-map", "[v]", "-map", "2:a", "-t", f"{d:.3f}", "-r", str(FPS),
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-g", "240",
                            "-c:a", "aac", "-b:a", "160k", "-ar", "44100", seg], check=True)
        parts.append((seg, d))
        print("seg", i + 1, s["kr"], round(d, 1), flush=True)
    lst = os.path.join(WORK, "list.txt")
    with open(lst, "w") as f:
        for _ in range(CYCLES):
            for seg, _d in parts:
                f.write(f"file '{os.path.abspath(seg)}'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    "-movflags", "+faststart", OUT], check=True)
    # 타임스탬프
    t = 0.0
    lines = []
    for c in range(CYCLES):
        for i, (s, (_seg, d)) in enumerate(zip(SONGS, parts)):
            m, sec = divmod(int(t), 60)
            hh, m = divmod(m, 60)
            stamp = f"{hh}:{m:02d}:{sec:02d}" if hh else f"{m:02d}:{sec:02d}"
            lines.append(f"{stamp} {s['kr']} ({s['en']})")
            t += d
    with open(os.path.join(WORK, "timestamps.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("done:", OUT, round(t, 1))


def thumbnail(path):
    bg = base_bg("thumb").resize((1280, 720))
    d = ImageDraw.Draw(bg)
    d.text((60, 120), "크리스마스", font=font(120), fill=(255, 255, 255), stroke_width=6, stroke_fill=(150, 20, 40))
    d.text((60, 260), "캐럴 1시간", font=font(140), fill=(255, 220, 90), stroke_width=6, stroke_fill=(150, 20, 40))
    d.text((66, 440), "피아노 · 오르골 연주", font=font(54, "ExtraBold"), fill=(255, 255, 255), stroke_width=4,
           stroke_fill=(10, 20, 50))
    d.text((66, 520), "고요한 밤 · 징글벨 · 기쁘다 구주 오셨네", font=font(36, "Bold"), fill=(220, 230, 250),
           stroke_width=3, stroke_fill=(10, 20, 50))
    bg.save(path)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("audio", "all"):
        render_audio()
    if what in ("video", "all"):
        render_video()
    if what == "thumb":
        thumbnail(os.path.join(WORK, "thumb.png"))
