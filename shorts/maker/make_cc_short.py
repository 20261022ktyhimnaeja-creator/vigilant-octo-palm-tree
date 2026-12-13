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
    "pringles_picnic": dict(
        src=os.path.join(ROOT, "../clips/pringles/source.mp4"),
        out=os.path.join(ROOT, "../output/cc_pringles_picnic.mp4"),
        # 원본 자막(한/일)이 이미 크게 있어서 우리 자막은 넣지 않는다
        segments=[(320.0, 330.0),   # ? 습기제거제야? 바닥에 제습제가 있는데? 물기가 있어
                  (336.8, 346.5),   # 에? … 뭐여 이거!!!! 어떻게 된거?
                  (359.3, 368.0),   # 후레쉬를 켰다ㅋㅋ 뭐야!!? 무서워
                  (373.4, 381.5),   # 접혀있어서 잘 모르겠어 / 달팽이같은데? / 달팽이ㅋㅋ
                  (396.3, 409.0)],  # 이게 뭐야 자기? 새로운 프링글스야 / 매운 맛이야? ㅋㅋ / 엄청 무서웠어
        xfade=0.3,
        crop_w=1840, crop_y=0, crop_h=1080, video_top=640,
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("여친 프링글스 통에", "몰래 장난감 넣어놨더니ㅋㅋ"),
        video_by="쿠키커플",
        thumb_at=16.4,
        credit="원본: 쿠키커플 (CC BY) youtu.be/L3wujHsWQC4",
    ),
    "icecream_picnic": dict(
        src=os.path.join(ROOT, "../clips/icecream/source.mp4"),
        out=os.path.join(ROOT, "../output/cc_icecream_picnic.mp4"),
        # 원본 예능 자막이 커서 우리 자막은 넣지 않는다
        segments=[(112.0, 147.2),   # 뺨 맞음 → 정적 → 형 아이스크림 먹을래? → 현타 → 빨리 잡아 → 아 말렸다
                  (147.8, 159.6),   # 여기 뭐 묻었는데? → 눈 뜨고 콘 베임 → 뽕~
                  (162.0, 172.5)],  # 사실 촬영한거라서 → 장난이었어요 → 확실히 걸렸습니다
        xfade=0.3,
        crop_w=1840, crop_y=0, crop_h=1080, video_top=640,
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("여친한테 뺨 맞은 사람한테도", "터키아이스크림 장난칠까?ㅋㅋ"),
        video_by="채널주인 부재중",
        thumb_at=1.5,
        credit="원본: 채널주인 부재중 (CC BY) youtu.be/ckTHSO6LIE4",
    ),
    "bss_picnic": dict(
        src=os.path.join(ROOT, "../clips/bss/source.mp4"),
        out=os.path.join(ROOT, "../output/cc_bss_picnic.mp4"),
        segments=[(503.5, 536.5),   # 영지 등장 → 김치 피자 탕수육? → 5년 만의 컴백 → 피처링
                  (547.0, 566.3)],  # 파이팅 해야지 주제 → 할 수 있는 사람 몇 없다 → 그 중에 제가 있다
        xfade=0.3,
        crop_w=1240, crop_y=0, crop_h=620, video_top=640,   # 원본 작은 자막 띠는 잘라내고 큰 자막으로
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("부석순이 이영지 부른 이유", "본인 피셜 레전드ㅋㅋ"),
        cap_y=1085,
        # 영지 대사 = 노란색, 멤버 대사 = 흰색 (원본 자막 그대로)
        src_captions=[(504.0, 506.9, "뮤직비디오 촬영장에 영지 씨가 나와주셨습니다"),
                      (511.3, 513.2, "그렇게 서 있을까?"),
                      (517.3, 519.2, "*김치 피자 탕수육?*"),
                      (520.3, 523.1, "5년 만에 컴백을 하는데 5년 만의 컴백에"),
                      (523.3, 524.9, "영지 씨가 이렇게 지원 사격을"),
                      (524.9, 526.3, "*5년이라고요?*"),
                      (526.3, 528.0, "'거침없이'가 2018년도 3월인데"),
                      (529.3, 532.1, "그 창대한 컴백에"),
                      (532.3, 534.2, "영지 씨가 피처링을 또"),
                      (547.3, 550.3, "*사실은 이게 '파이팅 해야지'라는 주제가*"),
                      (550.3, 552.6, "*부석순이랑 너무 잘 맞는 주제라고*"),
                      (552.6, 554.8, "*저는 개인적으로 생각을 하는데*"),
                      (554.8, 556.3, "*저를 불러 주신 이유가*"),
                      (556.3, 557.9, "*저는 곡을 듣자마자 바로 납득이 됐거든요*"),
                      (557.9, 560.2, "*'파이팅 해야지'라는 주제를*"),
                      (560.2, 562.6, "*대한민국에서 할 수 있는 사람이 몇 없다*"),
                      (563.4, 566.3, "*그 중에 제가 있다*")],
        video_by="SEVENTEEN",
        thumb_at=40.0,
        credit="원본: SEVENTEEN (CC BY) youtu.be/mA8O4AOILjA",
    ),
    "jiyeeun_picnic": dict(
        src=os.path.join(ROOT, "../clips/jiyeeun/source.mp4"),
        out=os.path.join(ROOT, "../output/cc_jiyeeun_picnic.mp4"),
        segments=[(104.6, 131.4),   # 사탕 소개 → 마이크 켜진 거 알고 난리 → 꺼져 있는 줄 알았네
                  (210.5, 217.0),   # 역시 배우 딕션 → 이게 뭐라고 이렇게 떨려
                  (246.4, 259.0)],  # 치킨마루 신메뉴 버벅 → 아 미쳤나봐 → 왜 호들갑이야
        xfade=0.3,
        crop_x=0, crop_w=1650, crop_y=0, crop_h=1080, video_top=620,   # 오른쪽 채팅창은 잘라냄
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("마이크 꺼진 줄 알았던 지예은", "방송 중인 거 알고 난리남ㅋㅋ"),
        cap_y=1215,
        # 대사는 음성 인식으로 받아 적은 것
        src_captions=[(104.9, 106.8, "이거 운전할 때 직빵인데"),
                      (106.8, 109.0, "혼자 드시지 마시기 바랍니다"),
                      (110.1, 111.9, "나눠 먹을 사람 많아요"),
                      (112.4, 114.0, "나눠 먹을 사람 많다고"),
                      (117.9, 119.4, "어 이거 들리나 봐"),
                      (119.4, 121.2, "*어떡해*"),
                      (121.8, 123.3, "와 봤잖아"),
                      (124.2, 125.8, "들리는지 몰랐어요"),
                      (125.8, 128.0, "*어머 어떡해*"),
                      (129.3, 131.4, "*나 이거 꺼져 있는 줄 알았네*"),
                      (210.6, 212.2, "역시 배우 딕션"),
                      (212.3, 214.9, "그 주말 거였구요 평일 거"),
                      (215.0, 217.0, "*이게 뭐라고 이렇게 떨려*"),
                      (246.5, 248.7, "잘 시킬 치킨마루에서 신메뉴"),
                      (248.8, 252.9, "잘… 시킬… 치킨마루에서 신메뉴 식…"),
                      (253.0, 253.9, "에이"),
                      (254.0, 255.8, "*아 미쳤나봐*"),
                      (255.9, 257.9, "이거 붙여서 하면 돼"),
                      (258.0, 259.0, "왜 호들갑이야")],
        video_by="배성재의 텐 (SBS)",
        thumb_at=20.0,
        credit="원본: 배성재의 텐 (CC BY) youtu.be/C5pPuxrJ3c4",
    ),
    # ── 김연경 시리즈 (KOVO 공식 채널 CC BY 영상) ──
    "kyk1_picnic": dict(
        src=os.path.join(ROOT, "../clips/kovo2/source.mp4"),
        out=os.path.join(ROOT, "../output/cc_kyk1_picnic.mp4"),
        # 원본 예능 자막이 커서 우리 자막은 넣지 않는다
        segments=[(72.8, 79.8),     # 유 퀴즈? → 컵대회 초대 MVP는? → 저 이거 안 할래요 ㅋㅋ
                  (80.0, 93.5),     # 흥국생명-김연경 → ❌ → 정답이 누구길래 이렇게 놀래?
                  (234.5, 245.9),   # 김연경 등판: 아이고~ → 마니 써먹네 나를?ㅋㅋ → 김희진/이소영?/설마 황연주?
                  (338.1, 355.8),   # 김해란 언니 아니야? → 맞아요? → 김연경 퀴즈 맞히다! → 현타옴
                  (361.0, 366.0)],  # 근데 이거 퀴즈 왜 하는 거야? → 아~ 그렇구나 → 맞는 말이다(고분고분)
        xfade=0.3,
        crop_w=1840, crop_y=0, crop_h=1080, video_top=640,
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("배구 퀴즈 정답은 무조건 김연경?", "결국 본인 등판ㅋㅋ"),
        video_by="KOVO 코보티비",
        thumb_at=22.0,
        credit="원본: KOVO (CC BY) youtu.be/kvcTDe5D4mg",
    ),
    "kyk2_picnic": dict(
        src=os.path.join(ROOT, "../clips/kovo4/source.mp4"),
        out=os.path.join(ROOT, "../output/cc_kyk2_picnic.mp4"),
        segments=[(44.4, 53.0),     # 딱 하나만 고치면 → 내 심장 → 뭔 말이야 이게?
                  (55.2, 64.7),     # 우주 대스타 → 팬들의 사랑입니다 → 죄송합니다
                  (64.9, 78.5),     # 식빵 보여주십시오 → 하면 한다고 난리 → 외국어 욕
                  (125.3, 133.2),   # 왜 맨날 같은 티만? → 큐티 → 33살에 큐티 쉽지 않은데
                  (136.2, 142.3)],  # 냉동실에서 보는 중 → 얼어 죽지 않기를
        xfade=0.3,
        crop_w=1380, crop_y=0, crop_h=920, video_top=600,   # 원본 작은 자막 띠는 잘라내고 큰 자막으로
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("주접 댓글 읽은 김연경", "반응이 더 웃김ㅋㅋ"),
        cap_y=1190,
        # 노란색 = 팬 댓글, 흰색 = 김연경 대답 (음성 인식 + 원본 자막 대조)
        src_captions=[(44.6, 48.8, "*연경 선수 다 좋은데 딱 하나만 고치면 좋을 것 같아*"),
                      (49.6, 51.0, "*내 심장*"),
                      (51.9, 53.0, "이거 뭔 말이야, 이게?"),
                      (55.4, 57.6, "*우주 대스타 김연경 님*"),
                      (57.6, 60.4, "*뭘 먹고 그렇게 배구도 잘하고 예쁘고 사랑스럽나요?*"),
                      (60.8, 62.8, "팬들의 사랑입니다"),
                      (63.6, 64.7, "죄송합니다ㅋㅋ"),
                      (65.0, 68.3, "*요즘 식빵이 안 보여요. 보여주십시오*"),
                      (68.5, 71.6, "하면 한다고 난리, 안 하면 안 한다고 난리~"),
                      (71.8, 74.6, "그래서 요즘 저는 해외… 영어 욕이나"),
                      (74.6, 78.5, "포어(?) 욕이나 스페인 욕을 하고 있습니다"),
                      (125.5, 127.8, "*언니 왜 맨날 같은 티만 입어요?*"),
                      (127.9, 129.5, "큐티"),
                      (129.7, 131.7, "33살에 큐티 쉽지 않은데"),
                      (131.8, 133.2, "큐티하죠?"),
                      (136.4, 139.9, "*언니 보다가 심장 녹을까 봐 냉동실에서 보는 중입니다*"),
                      (140.1, 142.3, "얼어 죽지 않기를 바라겠습니다")],
        video_by="KOVO 코보티비",
        thumb_at=30.0,
        credit="원본: KOVO (CC BY) youtu.be/gpZWYVFBSS8",
    ),
    "kyk3_picnic": dict(
        src=os.path.join(ROOT, "../clips/kovo3/source.mp4"),
        out=os.path.join(ROOT, "../output/cc_kyk3_picnic.mp4"),
        # 원본 예능 자막이 커서 우리 자막은 넣지 않는다 (사이사이 컬러바 화면은 빼고 자름)
        segments=[(82.0, 88.8),     # 수상 소감 → 32살에 개인상을 주셔서 감사하고요^^
                  (100.1, 113.8),   # MVP 발표 앞두고 장난치는 식빵언니 → 몰려가는 일본 선수들 → 인기스타 김연경
                  (164.1, 167.9),   # 코보티비… 구독 좋아요
                  (168.9, 173.8),   # 코보티비 구도~옥! 좋아요! → (구독자) 많아요? 코보티비?
                  (175.0, 188.9)],  # 3만이라구요… → 나 10만! → 부럽다 → 더 열심히 해야겠네 → 콜라보 한 번 해요
        xfade=0.3,
        crop_w=1840, crop_y=0, crop_h=1080, video_top=640,
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("구독자 3만 배구연맹 채널에", "김연경 \"나 10만!\"ㅋㅋ"),
        video_by="KOVO 코보티비",
        thumb_at=34.0,
        credit="원본: KOVO (CC BY) youtu.be/Q8fTk9N17lI",
    ),
    "kb1_picnic": dict(
        src=os.path.join(ROOT, "../clips/kb_interview/src.mp4"),
        out=os.path.join(ROOT, "../output/cc_kb1_picnic.mp4"),
        # 질문형 오프닝(책 원칙): 펀치라인(감사합니다)은 뒤로
        segments=[(79.3, 88.3),     # 곽준빈이랑 사촌? → 곽튜브 말씀이시죠? → 에피소드 얘기해도 되나요?
                  (91.1, 122.7)],   # 엘리베이터 → 곽튜브 잘 보고 있어요 → 감사합니다 → 사칭 팩트체크
        xfade=0.3,
        crop_w=1380, crop_y=0, crop_h=830, video_top=610,   # 원본 자막 띠 잘라내고 큰 자막
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("엘리베이터에서 곽튜브 팬 만난", "곽범의 대처ㅋㅋ"),
        cap_y=1140,
        # 노란색 = 앵커 질문, 흰색 = 곽범
        src_captions=[(79.4, 83.2, "*혹시 곽준빈 씨랑은 사촌 사이입니까?*"),
                      (83.4, 84.6, "곽튜브 말씀이시죠?"),
                      (84.7, 86.4, "정확히 따지자면 친척은 아닌데"),
                      (86.4, 88.2, "제 에피소드 얘기해도 되나요?"),
                      (91.2, 92.6, "엘리베이터를 얼마 전에 탔는데"),
                      (92.6, 94.2, "*엘리베이터 처음 타봤습니까?*"),
                      (95.2, 96.6, "*여러 번 타봤겠죠?*"),
                      (96.8, 97.3, "네"),
                      (97.5, 100.6, "엘리베이터 타고 집으로 올라가는데"),
                      (100.7, 101.8, "어떤 애기 어머니께서"),
                      (101.9, 103.6, "\"어? 맞으시죠?\""),
                      (103.8, 104.9, "\"아 예, 안녕하세요\""),
                      (105.2, 107.1, "\"곽튜브 잘 보고 있어요\""),
                      (107.3, 108.9, "해명하기가 애매해서"),
                      (109.1, 110.6, "\"감사합니다\" 했거든요ㅋㅋ"),
                      (110.7, 111.9, "*사칭을 하신 겁니다*"),
                      (112.0, 115.5, "그걸 다 설명하기에는"),
                      (115.6, 118.2, "그분 집까지 따라가야 될까 봐"),
                      (118.3, 122.7, "*[팩트체크] 곽범, 여행 유튜버 사칭*")],
        video_by="장르가 머니?",
        thumb_at=12.0,
        credit="원본: 장르가 머니? (CC BY) youtu.be/DiL0kcH61XM",
    ),
    "jye2_picnic": dict(
        src=os.path.join(ROOT, "../clips/jye_horror/src.mp4"),
        out=os.path.join(ROOT, "../output/cc_jye2_picnic.mp4"),
        # 퀴즈(질문형)로 시작 → 시청자도 같이 맞혀 보게. 정답·반응은 뒤로
        segments=[(1200.2, 1211.1),   # 지루해진 선생님, 미술실 거울 보며 춤
                  (1213.3, 1226.3),   # 학생들: 귀신 보셨어요? → 거울 앞에서 혼자 춤췄는데
                  (1227.1, 1233.6),   # 학생들은 뭐라고 말했을까요?
                  (1241.8, 1246.3),   # 지예은: 혼자 추신 게 아니라 같이 추셨잖아요
                  (1292.7, 1310.0),   # 정답: 미술실엔 거울이 없어요 → 이해 못하는 게 공포
                  (1316.6, 1322.0)],  # 문해력이 공포다
        xfade=0.3,
        crop_x=0, crop_w=550, crop_y=30, crop_h=330, video_top=600,   # 채팅창 제거, 두 사람 리액션 유지
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("미술실 거울 공포 퀴즈", "정답 들은 지예은 반응ㅋㅋ"),
        cap_y=1150,
        # 노란색 = 배성재(퀴즈), 흰색 = 지예은
        src_captions=[(1200.3, 1205.5, "*귀신이 안 나타나자 지루해진 선생님은*"),
                      (1205.5, 1211.0, "*미술실 거울을 보며 밤새 춤을 췄습니다*"),
                      (1213.3, 1217.0, "*다음 날 학생들: \"선생님 귀신 보셨어요?\"*"),
                      (1217.1, 1222.4, "*\"귀신은 무슨~ 기다리다 지쳐서\"*"),
                      (1222.4, 1226.3, "*\"미술실 거울 앞에서 혼자 춤추고 놀았는데\"*"),
                      (1227.1, 1230.8, "*그러자 안색이 창백해진 학생들은*"),
                      (1230.8, 1233.6, "*뭐라고 말했을까요?*"),
                      (1241.8, 1246.3, "선생님 혼자 추신 게 아니라 같이 추셨잖아요!"),
                      (1292.7, 1294.4, "*이거 너무 쉬운 얘기예요*"),
                      (1294.4, 1298.7, "*\"선생님 거울 보면서 춤추셨다고요?\"*"),
                      (1298.7, 1302.6, "*\"미술실엔 거울이 없어요\"*"),
                      (1302.8, 1304.0, "...?"),
                      (1304.0, 1307.5, "*이해를 못 하는 게 공포야*"),
                      (1308.0, 1310.0, "*텅 빈 표정이 공포다*"),
                      (1316.6, 1318.4, "아 무서워ㅋㅋ"),
                      (1318.4, 1322.0, "*문해력이 공포다*")],
        video_by="배성재의 텐",
        thumb_at=38.0,
        credit="원본: 배성재의 텐 (CC BY) youtu.be/leyLUimqHGA",
    ),
    "kb4_picnic": dict(
        src=os.path.join(ROOT, "../clips/kb_cultwo2/src.mp4"),
        out=os.path.join(ROOT, "../output/cc_kb4_picnic.mp4"),
        # 리액션형 오프닝(곽범 비명 연기, 짧게) → 문자 질문 → 테토남 해명 → 땀
        segments=[(1152.4, 1157.6),   # [사연 연기] 조용한 영화관에서 으아악!
                  (1412.2, 1420.0),   # 문자: 저런 겁쟁이가 정관수술은 어떻게 했을꼬 → 제 사연 아닙니다
                  (1423.4, 1444.0),   # 연기한 겁니다 → 테토남, 해병대 → 흉가에서 잠 → 겁이 없는 사람
                  (1445.5, 1454.1),   # 땀 나시는 것 같은데 → 긴장하면 땀이 나는 편
                  (1464.9, 1479.8)],  # 번지점프는 괜찮은데 균디 없으면 땀
        xfade=0.3,
        crop_x=280, crop_w=1000, crop_y=153, crop_h=520, video_top=600,
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("겁쟁이 남친 연기한 곽범", "해명할수록 더 수상함ㅋㅋ"),
        cap_y=1100,
        src_captions=[(1152.4, 1154.1, "*[사연] 겁 많은 남친, 조용한 영화관에서*"),
                      (1154.1, 1157.6, "으아아악!! 아!! 아!!"),
                      (1412.2, 1418.0, "*[문자] 저런 겁쟁이가 정관수술은 어떻게 했을꼬*"),
                      (1418.0, 1420.0, "제 사연이 아닙니다"),
                      (1423.4, 1424.5, "저는 연기를 한 겁니다"),
                      (1424.6, 1426.6, "*너무 몰입하셨네요*"),
                      (1427.0, 1429.0, "저는 완전 테토남입니다"),
                      (1429.7, 1434.4, "해병대 출신이라 겁이 아예 없습니다"),
                      (1434.4, 1437.2, "저수지 물속에 들어가서 잠을 잡니다"),
                      (1437.8, 1439.4, "흉가에서도 잠을 자요"),
                      (1440.0, 1441.2, "귀신을 아예 안 믿고"),
                      (1441.2, 1442.2, "*안 무서우세요?*"),
                      (1442.3, 1444.0, "저는 겁이 아예 없는 사람입니다"),
                      (1445.5, 1448.8, "*근데 지금 구레나룻에 땀 나시는데?*"),
                      (1448.8, 1450.1, "*여기 물 떨어지는데요ㅋㅋ*"),
                      (1451.5, 1454.1, "긴장하면 좀 땀이 나는 편이지…"),
                      (1464.9, 1469.7, "번지점프, 스카이다이빙은 겁이 전혀 없는데"),
                      (1469.7, 1473.8, "균디(김태균)가 옆에 없으니까 땀이 나더라고요"),
                      (1473.8, 1479.8, "그게 세상에서 제일 무서워요ㅋㅋ")],
        video_by="SBS 컬투쇼",
        thumb_at=2.0,
        credit="원본: SBS Radio 에라오 (CC BY) youtu.be/YWGQu3AIFMw",
    ),
    "kb5_picnic": dict(
        src=os.path.join(ROOT, "../clips/kb_cultwo1/src.mp4"),
        out=os.path.join(ROOT, "../output/cc_kb5_picnic.mp4"),
        # 질문형(문자 경고) → 따라하다 고장 → 초등학생 팬 쟁탈전
        segments=[(1606.0, 1625.6),   # 문자: 윙 따라 가래 소리 내면 가만 안 둔다 → 죄송합니다 → 팬심
                  (1640.9, 1669.5),   # 동시에 나오는 소리 시범 → 따라하다 고장
                  (1704.2, 1719.4)],  # 윙 보러 왔어? 나 보러 왔었냐? → 6학년 4명은 나 보러 왔어
        xfade=0.3,
        crop_x=120, crop_w=960, crop_y=140, crop_h=440, video_top=620,
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("윙 비트박스 따라하다", "고장난 곽범ㅋㅋ"),
        cap_y=1030,
        src_captions=[(1606.0, 1609.0, "*[문자] 곽범 씨 괜히 윙 따라한다고*"),
                      (1609.0, 1613.2, "*가래 끓는 소리 내면 가만 안 둡니다*"),
                      (1613.2, 1614.7, "죄송합니다"),
                      (1621.0, 1623.0, "따라 하는 건 팬심이잖아요"),
                      (1623.0, 1625.6, "하고 싶은데 안 되는 걸 어떡해"),
                      (1640.9, 1644.2, "*(윙) 동시에 나오는 소리는 이렇게*"),
                      (1646.6, 1649.4, "*뒤에다 이렇게 찍어주는 거예요*"),
                      (1657.0, 1658.0, "*이런 식으로*"),
                      (1658.0, 1663.2, "(따라 해 보는 중…)"),
                      (1663.2, 1664.6, "*사람이 고장나네요ㅋㅋ*"),
                      (1665.5, 1667.0, "따라 하려다 고장난 사람이에요"),
                      (1667.0, 1669.5, "*보니까 더 신기하네 이게*"),
                      (1704.2, 1707.4, "*오늘 초등학생 팬들 엄청 왔어요*"),
                      (1707.4, 1711.1, "*앞에도 윙! 윙! 윙!*"),
                      (1711.1, 1712.8, "윙 보러 왔어 너네?"),
                      (1712.8, 1715.2, "나 보러 왔었냐?? 뭐야 뭐야"),
                      (1715.8, 1719.4, "여기 6학년 4명은 나 보러 왔어ㅋㅋ")],
        video_by="SBS 컬투쇼",
        thumb_at=52.0,
        credit="원본: SBS Radio 에라오 (CC BY) youtu.be/v11fZ9ANLKA",
    ),
    "kb6_picnic": dict(
        src=os.path.join(ROOT, "../clips/kb_dindin/src.mp4"),
        out=os.path.join(ROOT, "../output/cc_kb6_picnic.mp4"),
        # 질문으로 시작 → 성대모사 → 반전(시킨 사람이 영화를 안 봄)
        segments=[(1189.9, 1234.7)],
        crop_x=0, crop_w=1720, crop_y=0, crop_h=1000, video_top=620, cap_y=1130,
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("엄태구 성대모사 시킨 딘딘", "시킨 이유가 황당ㅋㅋ"),
        src_captions=[(1190.0, 1191.3, "*낙원의 밤 어떻게 보셨어요?*"),
                      (1192.5, 1196.0, "엄태구 님 성대모사 연습 시작했습니다"),
                      (1196.6, 1197.5, "*좋습니다*"),
                      (1197.7, 1199.3, "*아직 공개는 안 되나요?*"),
                      (1199.5, 1201.5, "안 비슷한데 한번 해보겠습니다"),
                      (1203.6, 1206.0, "\"안녕하십니까… 엄태구입니다\""),
                      (1209.0, 1211.3, "*느낌 있다*"),
                      (1211.4, 1213.5, "\"찬물 좀 끼얹고 오겠습니다\""),
                      (1214.6, 1216.6, "*사실 왜 시켰냐면*"),
                      (1216.6, 1219.2, "*낙원의 밤 안 봤어요 제가*"),
                      (1219.4, 1222.5, "*그래서 몰라서 그냥 시켰어요ㅋㅋ*"),
                      (1223.5, 1225.5, "\"찬물 좀 끼얹고 오겠습니다\""),
                      (1227.1, 1228.9, "*이게 난리 나는 파트구나?*"),
                      (1229.1, 1230.0, "아니요"),
                      (1230.4, 1232.6, "아는 사람들만 아는 파트"),
                      (1232.8, 1234.7, "*몰라서 이거 봐야겠네ㅋㅋ*")],
        video_by="SBS 딘딘의 뮤직하이",
        thumb_at=14.0,
        credit="원본: SBS Radio 에라오 (CC BY) youtu.be/StzNcsBkme0",
    ),
    "kb7_picnic": dict(
        src=os.path.join(ROOT, "../clips/kb_dindin/src.mp4"),
        out=os.path.join(ROOT, "../output/cc_kb7_picnic.mp4"),
        # 이창호 썰(밑밥) → 곽범 썰 → 펀치라인 맨 끝
        segments=[(491.9, 504.7), (513.6, 557.4)],
        xfade=0.3,
        crop_x=0, crop_w=1720, crop_y=0, crop_h=1000, video_top=620, cap_y=1130,
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("삥 뜯긴 썰 풀다가", "곽범 썰이 레전드ㅋㅋ"),
        src_captions=[(492.0, 494.1, "[이창호] 14살 때 삥을 뜯겼는데"),
                      (494.1, 499.0, "어묵 먹는 데서 형들 4명이…"),
                      (500.1, 503.6, "\"이거 엄마 약값이에요\" 거짓말까지 했는데"),
                      (503.6, 504.7, "[곽범] 저랑 겹치네요"),
                      (513.6, 517.3, "*그럼 곽범 씨도 삥 뜯기신 적이?*"),
                      (518.2, 521.4, "*BBING ㅋㅋ*"),
                      (521.5, 524.4, "저도 대형 옷가게에 갔는데"),
                      (524.5, 525.9, "*동대문 쪽?*"),
                      (526.0, 528.5, "전주에서 제일 크다는 데 갔는데"),
                      (528.5, 531.2, "화장실로 들어가라 해서 갔더니"),
                      (531.2, 534.3, "친구랑 칸을 나눠 들어가게 하더니"),
                      (534.3, 538.6, "옷을 다 벗겨서 밖에다 던져놓더라고요"),
                      (538.9, 541.8, "옷 입는 동안 도망가려고"),
                      (542.2, 546.5, "저도 그때 \"이거 어머니 약값이에요\""),
                      (547.2, 550.4, "*되게 지능범이시네요*"),
                      (550.5, 553.8, "근데 깜짝 놀란 게 \"이 정도면 드려야 된다\""),
                      (553.9, 557.4, "이 정도 노력하는 거면 드리는 게 맞다 해서 드렸습니다ㅋㅋ")],
        video_by="SBS 딘딘의 뮤직하이",
        thumb_at=34.0,
        credit="원본: SBS Radio 에라오 (CC BY) youtu.be/StzNcsBkme0",
    ),
    "kb8_picnic": dict(
        # 성대모사 랭킹: 가장 센 것(본인 앞에서 한 신구)을 마지막에
        sources=dict(dd=dict(src=os.path.join(ROOT, "../clips/kb_dindin/src.mp4"),
                             crop_x=0, crop_w=1720, crop_y=0, crop_h=1000),
                     iv=dict(src=os.path.join(ROOT, "../clips/kb_interview/src.mp4"),
                             crop_w=1428, crop_y=0, crop_h=830)),
        src=os.path.join(ROOT, "../clips/kb_dindin/src.mp4"),
        out=os.path.join(ROOT, "../output/cc_kb8_picnic.mp4"),
        segments=[(1199.4, 1213.6, "dd"), (1063.3, 1079.2, "dd"), (328.9, 336.5, "iv"), (306.1, 328.4, "iv")],
        seg_badges=["4위 엄태구", "3위 이경영", "2위 최민식", "1위 신구"],
        xfade=0.3,
        crop_x=0, crop_w=1720, crop_y=0, crop_h=1000, video_top=620, cap_y=1130,
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("곽범 성대모사 랭킹", "1위는 본인 앞에서 함ㅋㅋ"),
        src_captions=[(1199.5, 1201.5, "안 비슷한데 한번 해보겠습니다", "dd"),
                      (1203.6, 1206.0, "\"안녕하십니까… 엄태구입니다\"", "dd"),
                      (1209.0, 1211.3, "*느낌 있다*", "dd"),
                      (1211.4, 1213.6, "\"찬물 좀 끼얹고 오겠습니다\"", "dd"),
                      (1063.4, 1068.6, "*이경영 씨 성대모사 한번 해주시면*", "dd"),
                      (1069.8, 1071.6, "\"재밌구만, 재밌어\"", "dd"),
                      (1072.6, 1075.3, "\"내가 오죽하면 딘딘 라디오까지 나왔겠어\"", "dd"),
                      (1076.6, 1079.2, "\"매주 이 시간에 고정, 진행시켜\"", "dd"),
                      (329.0, 330.0, "*또 다른 거?*", "iv"),
                      (330.0, 331.6, "최민식 선생님", "iv"),
                      (331.7, 332.5, "*얼마든지 하시죠*", "iv"),
                      (332.5, 336.5, "(최민식 성대모사)", "iv"),
                      (306.2, 308.9, "*곽범 씨 하면 루머가 돌았죠?*", "iv"),
                      (309.0, 311.5, "*사람을 집어삼킨 것 아니냐는 소문*", "iv"),
                      (311.5, 317.2, "*어떤 사람을 집어삼켰는지 들어보고 싶어요*", "iv"),
                      (317.2, 318.5, "신구 선생님이요", "iv"),
                      (318.5, 319.8, "*어? 신구 선생님?*", "iv"),
                      (319.9, 321.8, "실제로 신구 선생님 앞에서 했었습니다", "iv"),
                      (321.8, 324.8, "(신구 성대모사)", "iv"),
                      (324.8, 326.7, "이걸 했더니 신구 선생님께서", "iv"),
                      (326.7, 328.4, "\"뭐라고?\" ㅋㅋ", "iv")],
        video_by="SBS 딘딘의 뮤직하이 · 장르가 머니?",
        thumb_at=56.0,
        credit="원본: SBS Radio 에라오 youtu.be/StzNcsBkme0 · 장르가 머니? youtu.be/DiL0kcH61XM (CC BY)",
    ),
    "kb2_picnic": dict(
        src=os.path.join(ROOT, "../clips/kb_cultwo2/src.mp4"),
        out=os.path.join(ROOT, "../output/cc_kb2_picnic.mp4"),
        # 질문형 오프닝: "곽범 첫사랑?" → 와이프가 듣고 있음 → 식은땀
        segments=[(533.2, 537.2),   # 곽범 첫사랑? → 고등학교 때
                  (546.6, 556.7),   # 이성의 감정? → 대시했어?
                  (557.0, 566.0),   # 예? → 목요일은 와이프가 다 듣고 있습니다
                  (566.8, 595.6),   # 질문 가려야겠네 → 뽀뽀? → 엄마한테 볼 뽀뽀 → 와이프죠 → 식은땀
                  (596.9, 599.7)],  # 심지어 와이프는 방송 안 들음
        xfade=0.3,
        crop_x=280, crop_w=1000, crop_y=153, crop_h=520, video_top=600,   # 스튜디오 전체 리액션 유지
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("아내가 생방송 듣는 중인데", "첫사랑 질문 받은 곽범ㅋㅋ"),
        cap_y=1100,
        # 노란색 = 질문(진행자·게스트), 흰색 = 곽범
        src_captions=[(533.2, 535.0, "*곽범 첫사랑은?*"),
                      (535.0, 537.2, "저는 이제 고등학교 때…"),
                      (546.6, 548.7, "*이성의 감정이 고등학교 때 생긴 거야?*"),
                      (548.8, 550.4, "네?"),
                      (550.6, 554.3, "초등학교 때 좋아하던 친구를 우연히 다시 봐서"),
                      (555.0, 556.7, "*그래서 대시했어?*"),
                      (557.0, 558.3, "예?"),
                      (558.3, 560.2, "*내 말 안 들리니?*"),
                      (560.2, 563.4, "정확히 컬투쇼 목요일은"),
                      (563.4, 566.0, "저희 와이프가 다 듣고 있습니다"),
                      (566.8, 568.1, "*그럼 질문을 좀 가려야겠네요*"),
                      (568.1, 571.3, "2시부터 4시 광고까지 다 듣고 있습니다"),
                      (571.3, 573.7, "*그럼 뽀뽀는 하셨어요 그때?*"),
                      (573.8, 575.5, "어떤 누구요?"),
                      (575.6, 579.2, "고등학교 때는 엄마한테 볼 뽀뽀를…"),
                      (579.2, 581.8, "*역시 프로야ㅋㅋ*"),
                      (582.3, 585.3, "*아니 첫사랑 말이에요*"),
                      (585.3, 587.1, "아 와이프죠!"),
                      (587.2, 589.4, "*처음부터 그렇게 얘기하면 되는데*"),
                      (590.4, 592.4, "*왜 이렇게 돌려 얘기하냐고*"),
                      (593.2, 595.6, "아 미치겠네… 식은땀 나요 지금"),
                      (596.9, 599.7, "심지어 와이프는 제 방송 안 들어요ㅋㅋ")],
        video_by="SBS 컬투쇼",
        thumb_at=40.0,
        credit="원본: SBS Radio 에라오 (CC BY) youtu.be/YWGQu3AIFMw",
    ),
    "kb3_picnic": dict(
        src=os.path.join(ROOT, "../clips/kb_cultwo2/src.mp4"),
        out=os.path.join(ROOT, "../output/cc_kb3_picnic.mp4"),
        # 분장형 오프닝 + 질문(공룡한테 맞으셨나요?)
        segments=[(959.2, 966.8),     # 분장 사진 등장 → 공룡 안에서 나온 거 아니야 → 곽범이네 이준이랑
                  (984.1, 1022.2),    # 옷부터 머리 → 저는 여자 구석기인 → 미인형 → 팜므파탈 → 맞은 거 아님
                  (1041.2, 1047.7)],  # 얼마나 더 성공하시려고 → 야망이 보이네요
        xfade=0.3,
        crop_w=1066, crop_y=26, crop_h=666, video_top=580,
        style="picnic", bg="white", accent=(255, 40, 120),
        title=("축제에서 포착된 곽범", "여자 구석기인이랍니다ㅋㅋ"),
        cap_y=1180,
        src_captions=[(959.2, 960.8, "*[문자] 곽범 씨 공룡한테 맞으신 건가요?*"),
                      (960.8, 963.6, "*저 정도면 공룡 안에서 나온 거 아니야?*"),
                      (964.9, 966.8, "*곽범이네! 이준이랑*"),
                      (984.1, 985.8, "자세히 보세요. 옷부터 머리"),
                      (986.4, 992.6, "옆에는 이준 씨, 남자 구석기인이고요"),
                      (993.0, 994.9, "저는 여자 구석기인입니다"),
                      (995.7, 1000.0, "그 당시 미의 기준이 저런…"),
                      (1001.3, 1002.7, "*구석기에선 미인형이에요?*"),
                      (1002.8, 1004.1, "완전 미인형이고"),
                      (1004.8, 1008.3, "투지 있게 살았다는 증거로 얼굴이 이런 거고"),
                      (1008.8, 1014.5, "화장품이 없으니 돌을 부숴서 돌가루로…"),
                      (1014.5, 1016.0, "*구석기 시대 팜므파탈 느낌?*"),
                      (1016.1, 1016.7, "완전"),
                      (1016.9, 1020.3, "*파란 섀도우 너무 킹받네요 진짜ㅋㅋ*"),
                      (1020.4, 1022.2, "두드려 맞은 상황 아닙니다 지금"),
                      (1041.3, 1043.7, "*두 분 다 얼마나 더 성공하시려고*"),
                      (1043.9, 1044.9, "모르겠어요 저도"),
                      (1046.4, 1047.7, "*야망이 보이네요 얼굴에서*")],
        video_by="SBS 컬투쇼",
        thumb_at=10.0,
        credit="원본: SBS Radio 에라오 (CC BY) youtu.be/YWGQu3AIFMw",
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
    for i, seg in enumerate(segs):
        a, b = seg[0], seg[1]
        d = b - a
        sc = dict(c, **c["sources"][seg[2]]) if len(seg) > 2 else c   # 구간마다 다른 원본(랭킹 모음)
        cw, cy, ch = sc["crop_w"], sc.get("crop_y", 0), sc.get("crop_h", 720)
        top = c.get("video_top", 520)
        xf = xf_at(c, 1)
        fin = 0.12 if (i == 0 or not xf) else 0.01
        fout = 0.8 if i == len(segs) - 1 else (0.12 if not xf else 0.01)
        fc = (f"[0:v]crop={cw}:{ch}:{sc.get('crop_x', '(in_w-' + str(cw) + ')/2')}:{cy},scale={W}:{vh},pad={W}:{H}:0:{top}:{c.get('bg', 'black')},fps={FPS},setsar=1[v];"
              f"[0:a]afade=t=in:d={fin},afade=t=out:st={d - fout:.2f}:d={fout},aresample=48000[a]")
        piece = f"{path}.{i}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(a), "-t", f"{d:.3f}",
                        "-i", sc["src"], "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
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
    return sum(sg[1] - sg[0] for sg in segs)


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
        for i, seg in enumerate(c["segments"]):
            sa, sb = seg[0], seg[1]
            key = seg[2] if len(seg) > 2 else None
            st = off + (xf_at(c, i) / 2 if i else 0)        # 겹치는 구간 가운데에서 자막이 바뀌도록
            if i < len(c.get("seg_badges", [])):
                c.setdefault("_badges", []).append((off, off + sb - sa, c["seg_badges"][i]))
            for cap in c.get("src_captions", []):
                a, b, s = cap[:3]
                if len(cap) > 3 and cap[3] != key:
                    continue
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
    for a, b, s in c.get("_badges", []):
        if a <= t < b and s:                       # 랭킹 순위 배지 (영상 왼쪽 위)
            f = pfont(64)
            bb = d.textbbox((0, 0), s, font=f)
            x0, y0 = 30 * SS, (top + 24) * SS
            d.rounded_rectangle((x0, y0, x0 + bb[2] + 56 * SS, y0 + 100 * SS), radius=22 * SS,
                                fill=c.get("accent", (255, 40, 120)), outline=(255, 255, 255), width=5 * SS)
            d.text((x0 + 28 * SS - bb[0], y0 + 50 * SS - (bb[1] + bb[3]) / 2), s, font=f, fill=(255, 255, 255))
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
