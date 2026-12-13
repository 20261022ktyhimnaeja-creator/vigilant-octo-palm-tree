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
    "wedding": dict(
        src=os.path.join(ROOT, "../clips/wedding/source.mp4"),
        out=os.path.join(ROOT, "../output/cc_wedding.mp4"),
        # 끊김 없이: 웃긴 고백 한 덩어리 + 아빠에게 하는 말 한 덩어리, 사이만 부드럽게 크로스페이드
        segments=[(169.4, 171.3),   # (훅) 아 그리고 혜린아
                  (183.0, 195.5),   # 파란색 돼지저금통… 뚜껑이 너무 잘 열려… ㅋㅋ 거기서 많이 뺐어… 사과할게
                  (231.3, 255.8),   # 아 그리고 아빠…! … 하늘에서 많이 도와줘요
                  (288.0, 294.0)],  # 축사 끝 → 하객 박수 + 눈물 머금은 신부 (말 없음)
        xfade=[0.15, 0.5, 0.5],   # 장면 사이 겹침 길이 (첫 연결은 짧게: "혜린아" 끝이 묻히지 않도록)
        # 원본 아래쪽 자막 줄은 잘라내고(y 0~850만 사용) 같은 말을 큰 자막 하나로만 보여준다
        crop_w=1280, crop_y=0, crop_h=850, video_top=560,
        title=("웃기다가 갑자기 울리는", "친오빠의 결혼식 축사"),
        # 원본에 박힌 자막 그대로 (말한 그대로, 새 문장 없음) – 원본 기준 시간
        src_captions=[(169.4, 171.6, "아 그리고 혜린아"),
                      (171.6, 174.2, "이제 우리 같이 안 사니까"),
                      (174.2, 176.0, "두 가지만 고백할게"),
                      (176.0, 180.5, "넌 어릴 적부터 저축을 참 잘했어"),
                      (180.5, 183.3, "저금통도 많이 모으고"),
                      (183.3, 188.1, "니 방 피아노 위에 *파란색 돼지저금통*…"),
                      (188.1, 190.2, "그거 뚜껑이 너무 잘 열려…"),
                      (190.2, 191.2, "*ㅋㅋㅋㅋㅋㅋㅋ*"),
                      (191.2, 195.5, "거기서 *많이 뺐어…* 사과할게"),
                      (231.3, 234.5, "아 그리고 *아빠*…!"),
                      (234.5, 237.5, "오늘 아빠가 가장 아끼고,"),
                      (237.5, 239.8, "예뻐했고,"),
                      (239.8, 242.4, "누구보다 사랑했던"),
                      (242.4, 245.5, "아빠 딸 혜린이가 *결혼을 해요*"),
                      (245.5, 248.1, "나한테는 안 해줘도 되니까"),
                      (248.1, 252.3, "아빠 딸 혜린이, 행복하게 잘 살 수 있도록"),
                      (252.3, 255.8, "*하늘에서* 많이 도와줘요")],
        cap_y=1330,
        note_y=1560,
        thumb_at=30.0,
        credit="원본: Hyerin Cho (CC BY) youtu.be/A2SzVDHF5YE",
    ),
    "momref": dict(
        src=os.path.join(ROOT, "../clips/momref/source.mp4"),
        out=os.path.join(ROOT, "../output/cc_momref.mp4"),
        # 원본 예능 자막이 이미 크고 화려해서 우리 자막은 따로 넣지 않는다 (중복 방지)
        segments=[(491.5, 529.9),   # 어머니 의견은? → 게임중독 진짜 위험해요 → 하..어무니 → PC방 한 달
                                    # → 와이프도 애도 없는데 → 진짜 말랐어 남자가 → 얜 너무 잘 먹는데요?
                  (543.95, 556.9)], # 제희씨는 어머니랑 술 먹고 잠들었잖아요 → 나.도.잤.는.데 → 알.겠.씁.니.다
        xfade=0.3,
        crop_w=1840, crop_y=0, crop_h=1080, video_top=760,
        title=("여친이랑 싸우다가", "엄마를 판사로 불렀더니"),
        thumb_at=34.8,
        credit="원본: 채널주인 부재중 (CC BY) youtu.be/JXed8Z17QXA",
    ),
    "momref_picnic": dict(
        src=os.path.join(ROOT, "../clips/momref/source.mp4"),
        out=os.path.join(ROOT, "../output/cc_momref_picnic.mp4"),
        segments=[(491.5, 529.9), (543.95, 556.9)],
        xfade=0.3,
        crop_w=1840, crop_y=0, crop_h=1080, video_top=640,
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("여친이랑 싸우다가", "엄마를 판사로 불렀더니ㅋㅋ"),
        comment=None,                 # 원본 영상의 실제 댓글을 받으면 (좋아요, "내용")으로 넣는다
        video_by="채널주인 부재중",
        thumb_at=34.8,
        credit="원본: 채널주인 부재중 (CC BY) youtu.be/JXed8Z17QXA",
    ),
    "grandma_picnic": dict(
        src=os.path.join(ROOT, "../clips/grandma/source.mp4"),
        out=os.path.join(ROOT, "../output/cc_grandma_picnic.mp4"),
        segments=[(396.8, 409.3),   # 고등학교 때 학교 안 간다고 문 걸어잠그고… 배 아프대 … 지금 안 아파..
                  (427.7, 434.8),   # 핫도그 하면서 제일 힘든 게 얘 때문에 힘든 거야 나는 / 허허허
                  (448.8, 461.0)],  # 저 어머니를 제일 존경해요… 어떻게 애를 키우셨는지… 나두.. 대단하다고… ㅋㅋ
        xfade=0.3,
        # 원본 아래쪽 작은 자막 줄은 잘라내고(y 0~590) 같은 말을 큰 자막으로
        crop_w=1040, crop_y=0, crop_h=590, video_top=640,
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("친구 엄마 앞에서", "친구 흑역사 폭로ㅋㅋ"),
        src_captions=[(396.8, 397.9, "얘.."),
                      (397.9, 399.1, "고등학교 때.."),
                      (399.1, 400.8, "학교 안 간다고 집 문.."),
                      (400.8, 402.0, "걸어잠그고 *안 나왔죠?*"),
                      (402.0, 403.0, "그런 적 많지.."),
                      (403.0, 404.4, "우리 막 어디만 가면은"),
                      (404.4, 405.5, "*배 아프대*"),
                      (405.5, 407.0, "지금도 배 아프니? 지금도?"),
                      (407.0, 409.3, "지금 *안 아파..*"),
                      (427.7, 429.9, "핫도그 하면서 안 힘들었겠냐?"),
                      (429.9, 431.0, "핫도그 하면서 제일 힘든 게"),
                      (431.0, 433.4, "*얘 때문에* 힘든 거야 나는"),
                      (433.4, 434.8, "허허허허"),
                      (448.8, 450.1, "너가 재열아~"),
                      (450.1, 453.5, "저 어머니를 *제일 존경해요…*"),
                      (453.5, 455.1, "어머니 *어떻게 애를 키우셨는지…*"),
                      (455.1, 457.0, "나두.. 사람들이 다 그래"),
                      (457.0, 458.5, "*대단하다고…*"),
                      (458.5, 461.0, "*ㅋㅋㅋㅋㅋㅋㅋ*")],
        cap_y=1140,
        video_by="채널주인 부재중",
        thumb_at=29.0,
        credit="원본: 채널주인 부재중 (CC BY) youtu.be/gXAnMjSCs0A",
    ),
}


def xf_at(c, i):
    """i번째 구간 앞 연결부의 크로스페이드 길이 (xfade는 숫자 하나 또는 연결부별 목록)."""
    xf = c.get("xfade", 0)
    if isinstance(xf, (list, tuple)):
        return xf[i - 1] if 0 < i <= len(xf) else 0
    return xf


def build_base(c, path):
    segs = c["segments"]
    cw = c["crop_w"]
    cy, ch = c.get("crop_y", 0), c.get("crop_h", 720)   # 원본의 레터박스 띠 제거
    vh = int(round(ch * W / cw / 2) * 2)          # 전경 높이
    c["_vh"] = vh
    # 구간마다 따로 잘라 만든 뒤 이어 붙인다 (긴 원본을 통째로 버퍼링하지 않도록)
    pieces = []
    for i, (a, b) in enumerate(segs):
        d = b - a
        top = c.get("video_top", 520)
        xf = xf_at(c, 1)
        fin = 0.12 if (i == 0 or not xf) else 0.01
        fout = 0.8 if i == len(segs) - 1 else (0.12 if not xf else 0.01)
        fc = (f"[0:v]crop={cw}:{ch}:(in_w-{cw})/2:{cy},scale={W}:{vh},pad={W}:{H}:0:{top}:{c.get('bg', 'black')},fps={FPS},setsar=1[v];"
              f"[0:a]afade=t=in:d={fin},afade=t=out:st={d - fout:.2f}:d={fout},aresample=48000[a]")
        piece = f"{path}.{i}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(a), "-t", f"{d:.3f}",
                        "-i", c["src"], "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                        "-c:v", "libx264", "-crf", "15", "-preset", "fast",
                        "-c:a", "aac", "-b:a", "192k", piece], check=True)
        pieces.append(piece)
    lst = path + ".txt"
    xf = xf_at(c, 1)
    if xf and len(pieces) > 1:
        # 장면 사이를 화면·소리 모두 부드럽게 겹쳐서 이어 붙인다
        ins, fc, vprev, aprev, off = [], [], "[0:v]", "[0:a]", 0.0
        for i, p in enumerate(pieces):
            ins += ["-i", p]
        for i in range(1, len(pieces)):
            xf = xf_at(c, i)
            off += (segs[i - 1][1] - segs[i - 1][0]) - xf
            fc.append(f"{vprev}[{i}:v]xfade=transition=fade:duration={xf}:offset={off:.3f}[v{i}]")
            fc.append(f"{aprev}[{i}:a]acrossfade=d={xf}[a{i}]")
            vprev, aprev = f"[v{i}]", f"[a{i}]"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(fc),
                        "-map", vprev, "-map", aprev, "-c:v", "libx264", "-crf", "15", "-preset", "fast",
                        "-c:a", "aac", "-b:a", "192k", path], check=True)
        open(lst, "w").close()
    else:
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


def center_text(d, y, s, size, fill, stroke=(0, 0, 0), sw=0, weight="Black", maxw=1010):
    f = pfont(size, weight)
    bb = d.textbbox((0, 0), s, font=f, stroke_width=int(sw * SS))
    if bb[2] - bb[0] > maxw * SS:                 # 화면 폭을 넘으면 줄인다
        size = size * maxw * SS / (bb[2] - bb[0])
        f = pfont(round(size), weight)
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
    if sum(ws) > 1000 * SS:                       # 화면 폭을 넘으면 글자 크기를 줄인다
        size = size * 1000 * SS / sum(ws)
        f = pfont(round(size))
        ws = [d.textbbox((0, 0), c, font=f, stroke_width=int(sw * SS))[2] for c, _ in parts]
    x = W * SS / 2 - sum(ws) / 2
    for (c, h), w in zip(parts, ws):
        d.text((x, y * SS), c, font=f, fill=(255, 226, 0) if h else (255, 255, 255),
               stroke_width=int(sw * SS), stroke_fill=(0, 0, 0))
        x += w


def src_to_out(c):
    """원본 기준 자막 시간을 결과 영상 시간으로 바꾼다 (크로스페이드 겹침 반영)."""
    if "_caps" not in c:
        out, off = [], 0.0
        for i, (sa, sb) in enumerate(c["segments"]):
            st = off + (xf_at(c, i) / 2 if i else 0)        # 겹치는 구간 가운데에서 자막이 바뀌도록
            for a, b, s in c.get("src_captions", []):
                if sa - 0.05 <= a < sb:
                    out.append((max(st, off + a - sa if a > sa else st), off + min(b, sb) - sa, s))
            off += (sb - sa) - xf_at(c, i + 1)
        out.sort()
        for k in range(len(out) - 1):              # 다음 자막이 나오면 이전 자막은 바로 사라짐
            out[k] = (out[k][0], min(out[k][1], out[k + 1][0]), out[k][2])
        c["_caps"] = out
    return c["_caps"]


def overlay(c, t):
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    l1, l2 = c["title"]
    top = c.get("video_top", 520)
    if c.get("style") == "picnic":
        # 예능 클립 채널 스타일: 흰 배경 + 검정 첫 줄 + 컬러(두꺼운 테두리) 둘째 줄, ㅋㅋ로 끝
        center_text(d, top - 300, l1, 88, (17, 17, 17))
        center_text(d, top - 185, l2, 100, c.get("accent", (255, 40, 120)), sw=7)
        picnic_bottom(c, d)
    else:
        # 잘나가는 예능 숏츠 제목: 검정 배경 위 흰 줄 + 노란 줄, 아주 두꺼운 고딕
        center_text(d, top - 330, l1, 92, (255, 255, 255))
        center_text(d, top - 205, l2, 104, (255, 226, 0))
    for a, b, s in c.get("captions", []) + src_to_out(c):
        if a <= t < b:
            p = min(1.0, (t - a) / 0.08)           # 짧게 톡 튀어나오는 정도만
            rich_line(d, c.get("cap_y", 1450), s, 70 * (0.9 + 0.1 * p), sw=8)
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


def picnic_bottom(c, d):
    """영상 아래: (있으면) 원본 영상의 실제 댓글 캡처 박스 + 'video by 원본채널'."""
    y = c.get("video_top", 520) + c["_vh"] + 40
    cm = c.get("comment")                         # (좋아요 수, 댓글 내용) – 원본 영상의 실제 댓글만
    if cm:
        likes, text = cm
        x0, x1, h = 60, 1020, 210
        d.rounded_rectangle((x0 * SS, y * SS, x1 * SS, (y + h) * SS), radius=28 * SS, fill=(242, 242, 242))
        d.ellipse(((x0 + 30) * SS, (y + 30) * SS, (x0 + 90) * SS, (y + 90) * SS), fill=(190, 190, 190))
        d.rounded_rectangle(((x0 + 110) * SS, (y + 42) * SS, (x0 + 330) * SS, (y + 74) * SS),
                            radius=10 * SS, fill=(205, 205, 205))   # 작성자 이름은 가림
        f = pfont(42, "Bold")
        d.text(((x0 + 110) * SS, (y + 100) * SS), text, font=f, fill=(25, 25, 25))
        d.text(((x0 + 110) * SS, (y + 160) * SS), f"👍 {likes}", font=pfont(30, "Bold"), fill=(110, 110, 110))
        y += h + 50
    center_text(d, y + 10, f"video by {c['video_by']}", 40, (120, 120, 120), weight="ExtraBold")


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
