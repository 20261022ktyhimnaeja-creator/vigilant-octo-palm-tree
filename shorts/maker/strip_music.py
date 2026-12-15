"""저작권 음악이 걸린 구간만 음악을 지우고(목소리만 남김), 원하면 저작권 걱정 없는 배경음악을 깔아준다.

사용법:
  python3 strip_music.py 입력.mp4 출력.mp4 시작초-끝초 [시작초-끝초 ...] [--bgm 배경음악.mp3] [--bgm-db -24]

- 구간을 안 주면 영상 전체에서 음악을 지운다.
- 목소리/음악 분리는 audio-separator(UVR-MDX-NET-Voc_FT 모델)를 쓴다.
- --bgm 은 YouTube 오디오 보관함처럼 사용이 허락된 곡만 넣을 것.
"""
import glob
import os
import subprocess
import sys
import tempfile


def run(*a):
    subprocess.run(a, check=True)


def main():
    args = sys.argv[1:]
    bgm, bgm_db = None, -24
    if "--bgm" in args:
        k = args.index("--bgm")
        bgm = args[k + 1]
        del args[k:k + 2]
    if "--bgm-db" in args:
        k = args.index("--bgm-db")
        bgm_db = float(args[k + 1])
        del args[k:k + 2]
    src, out, ranges = args[0], args[1], [tuple(map(float, r.split("-"))) for r in args[2:]]
    tmp = tempfile.mkdtemp()
    wav = os.path.join(tmp, "a.wav")
    run("ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-ac", "2", "-ar", "44100", wav)
    run("audio-separator", wav, "--model_filename", "UVR-MDX-NET-Voc_FT.onnx",
        "--output_format", "WAV", "--output_dir", tmp, "--log_level", "warning")
    voc = glob.glob(os.path.join(tmp, "*Vocals*"))[0]
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", src]).decode())
    if not ranges:
        ranges = [(0, dur)]
    # 구간 안에서는 목소리만, 밖에서는 원래 소리 (경계 0.15초 페이드)
    cond = "+".join(f"between(t,{a},{b})" for a, b in ranges)
    fc = (f"[0:a]volume='if({cond},0,1)':eval=frame[o];"
          f"[1:a]volume='if({cond},1.15,0)':eval=frame[v];")
    ins = ["-i", wav, "-i", voc]
    if bgm:
        ins += ["-stream_loop", "-1", "-i", bgm]
        fc += (f"[2:a]aresample=44100,volume={bgm_db}dB,volume='if({cond},1,0)':eval=frame,"
               f"atrim=0:{dur}[m];[o][v][m]amix=inputs=3:normalize=0[a]")
    else:
        fc += "[o][v]amix=inputs=2:normalize=0[a]"
    mixed = os.path.join(tmp, "mix.wav")
    run("ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "[a]", "-t", str(dur), mixed)
    run("ffmpeg", "-v", "error", "-y", "-i", src, "-i", mixed, "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out)
    print("done:", out, ranges, "bgm:", bgm)


if __name__ == "__main__":
    main()
