#!/usr/bin/env python3
"""무료 유튜브 조사 도구 (크레딧 0).

유튜브 검색 결과 페이지를 직접 읽어 영상 제목, 조회수, 채널, 길이를 표로 보여 줍니다.

사용법:
  python3 yt_research.py "외국인 저기요" "외국인 역문화충격" ...
  옵션: --shorts  (숏츠 위주 검색 필터)
        --json 파일명 (결과 저장)
"""
import json
import re
import sys
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def initial_data(html):
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", html, re.S)
    if not m:
        m = re.search(r'ytInitialData"\]\s*=\s*(\{.*?\});', html, re.S)
    return json.loads(m.group(1)) if m else {}


def walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)


def txt(x):
    if not x:
        return ""
    if isinstance(x, str):
        return x
    if "simpleText" in x:
        return x["simpleText"]
    if "runs" in x:
        return "".join(r.get("text", "") for r in x["runs"])
    if "content" in x:
        return x["content"]
    return ""


def parse_views(s):
    """'조회수 2.1만회' / '1.2M views' / '조회수 123,456회' → 정수."""
    if not s:
        return None
    s = s.replace(",", "")
    m = re.search(r"([\d.]+)\s*(천|만|억|K|M|B)?", s)
    if not m:
        return None
    n = float(m.group(1))
    mult = {"천": 1e3, "만": 1e4, "억": 1e8, "K": 1e3, "M": 1e6, "B": 1e9}.get(m.group(2), 1)
    return int(n * mult)


def search(query, shorts=False, cc=False):
    if cc:
        sp = "&sp=EgIwAQ%253D%253D"  # 크리에이티브 커먼즈 필터
    else:
        sp = "&sp=EgIYAQ%253D%253D" if shorts else ""  # 4분 미만 필터
    url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query) + sp
    data = initial_data(fetch(url))
    out, seen = [], set()
    for d in walk(data):
        if "videoRenderer" in d:
            v = d["videoRenderer"]
            vid = v.get("videoId")
            if vid in seen:
                continue
            seen.add(vid)
            out.append(dict(
                id=vid, title=txt(v.get("title")),
                views=parse_views(txt(v.get("viewCountText"))),
                channel=txt(v.get("ownerText")), length=txt(v.get("lengthText")),
                age=txt(v.get("publishedTimeText")), kind="video",
                snippet=" ".join(txt(x.get("snippetText")) for x in v.get("detailedMetadataSnippets", [])),
                badges=[b.get("metadataBadgeRenderer", {}).get("label", "") for b in v.get("badges", [])]))
        elif "shortsLockupViewModel" in d:
            v = d["shortsLockupViewModel"]
            ep = v.get("onTap", {}).get("innertubeCommand", {}).get("reelWatchEndpoint", {})
            vid = ep.get("videoId")
            if not vid or vid in seen:
                continue
            seen.add(vid)
            ov = v.get("overlayMetadata", {})
            acc = v.get("accessibilityText", "")
            vm = re.search(r"조회수 ([\d.,]+\s*[천만억]?)회", acc) or re.search(r"([\d.,]+[KMB]?) views", acc)
            am = re.search(r"(\d+\s*(?:초|분|시간|일|주|개월|년) 전)", acc)
            out.append(dict(
                id=vid, title=txt(ov.get("primaryText")),
                views=parse_views(vm.group(1)) if vm else None,
                channel="", length="short", age=am.group(1) if am else "", kind="short"))
    return out


def fmt(n):
    if n is None:
        return "-"
    if n >= 1e4:
        return f"{n / 1e4:.1f}만"
    return str(n)


def main():
    args = sys.argv[1:]
    shorts = "--shorts" in args
    cc = "--cc" in args
    jpath = None
    if "--json" in args:
        jpath = args[args.index("--json") + 1]
    queries = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--json")]
    allres = {}
    for q in queries:
        res = search(q, shorts, cc)
        allres[q] = res
        views = sorted([r["views"] for r in res if r["views"]], reverse=True)
        top = views[:10]
        med = top[len(top) // 2] if top else 0
        print(f"\n## '{q}'  결과 {len(res)}개 · 상위10 중앙값 {fmt(med)} · 최고 {fmt(views[0] if views else None)}")
        for r in sorted(res, key=lambda r: r["views"] or 0, reverse=True)[:10]:
            print(f"  {fmt(r['views']):>8}  {r['length']:>6}  {r['title'][:60]}  | {r['channel'][:16]} {r['age']}  [{r['id']}] {' '.join(r.get('badges') or [])}")
    if jpath:
        with open(jpath, "w") as f:
            json.dump(allres, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
