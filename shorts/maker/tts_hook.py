#!/usr/bin/env python3
"""0초 후킹 한 줄 TTS (무료, 이 컴퓨터에서 직접 합성 · Supertonic 3, OpenRAIL-M).

사용법: python3 tts_hook.py "복채 대신 개인기를 시켰더니" out.mp3 [목소리 F1~F5/M1~M5] [속도]
앞뒤 무음을 잘라 1.8초 안팎으로 맞춘다. 모델은 처음 한 번 HF에서 내려받는다(HF_HUB_DISABLE_XET=1).
"""
import os, subprocess, sys, tempfile
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
import supertonic as s

text, out = sys.argv[1], sys.argv[2]
voice = sys.argv[3] if len(sys.argv) > 3 else "F3"
speed = float(sys.argv[4]) if len(sys.argv) > 4 else 1.15
t = s.TTS(model="supertonic-3")
w, d = t.synthesize(text, t.get_voice_style(voice), lang="ko", total_steps=10, speed=speed)
tmp = tempfile.mktemp(suffix=".wav")
t.save_audio(w, tmp)
af = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
      "silenceremove=start_periods=1:start_threshold=-45dB,areverse,loudnorm=I=-14:TP=-1.5")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", af, "-ar", "48000", out], check=True)
os.remove(tmp)
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]))
print(f"{out}  {dur:.2f}s" + ("  ⚠ 1.8초 넘음 → 문장 줄이기 또는 속도 올리기" if dur > 2.0 else ""))
