# 숏츠 제작 플레이북: 찾기 → 만들기 → 게시

vidIQ 도구로 진행합니다. 영상 생성 도구(Kling, ManyMotions)는 이 환경에서 연결되지 않습니다.

## 1단계: 조회수 터지는 숏츠 찾기
- `vidiq_outliers` (contentType=short, language=ko, keyword): 채널 평균보다 몇 배 잘된 영상을 찾습니다(브레이크아웃 배수). 1회 5크레딧.
- `vidiq_trending_videos` (videoFormat=short, sortBy=recentVph): 지금 가장 빠르게 조회수가 오르는 영상을 찾습니다. 1회 5크레딧.
- `vidiq_video_transcript`, `vidiq_video_comments`: 잘된 영상의 구조와 시청자 반응을 분석합니다.
- 고르는 기준: 구독자 수 대비 배수가 크고(작은 채널인데 10배 이상), 최근 3개월 안에 올라온 영상.

### 2026-12 조사 결과 ("외국인 반응" 숏츠, 한국어)
| 영상 | 채널 구독자 | 조회수 | 배수 |
|------|------|------|------|
| 대한독립만세에 해외에서 눈물 파티? (드라마 반응) | 1.2K | 58.9만 | 206배 |
| 외국인들에게도 먹히는 한국노래 레전드 도입부 | 440 | 15만 | 42배 |
| 외국인들 경악하는 한국 레전드 응원문화 | 3.4만 | 200만 | 38배 |
| 재혼황후 무도회 장면에 경악하는 외국인들 | 652 | 4.4만 | 24배 |

공통 패턴
- 제목 공식: "외국인들 **경악하는/눈물 흘린** + 한국 ___"
- 16~59초, 첫 장면에 반응하는 표정부터 보여 줌
- 구독자 1천 명 미만 채널도 수십만 회가 나옴. 주제만 맞으면 신규 채널도 가능
- 주의: 상위권 상당수가 드라마·방송 클립을 쓰기 때문에 저작권 신고 위험이 큼. 우리는 AI로 만든 독자 영상으로 갑니다.

## 2단계: 만들기
- `vidiq_generate_video` (aspectRatio 9:16): 먼저 quoteOnly=true로 가격을 확인하고, 사용자 승인을 받은 뒤 planId로 시작합니다.
  - 견적(2026-12): 30초 영상은 180크레딧, 16초·4장면은 96크레딧
- 추가 도구: `vidiq_voiceover_generate`(내레이션), `vidiq_generate_music`(배경음), `vidiq_compose`(장면을 이어 붙이고 자막 넣기), `vidiq_generate_thumbnail`(썸네일)
- 실사처럼 보이는 AI 영상은 업로드할 때 "변경되거나 합성된 콘텐츠"를 **예**로 표시해야 합니다.

## 3단계: 게시
1. `vidiq_connect_youtube_channel`: 내 YouTube 채널을 한 번 연결합니다(브라우저에서 승인).
2. `vidiq_social_account_list`: 게시할 계정의 platformAccountId를 확인합니다.
3. `vidiq_generate_titles`, `vidiq_score_title`: 제목 후보를 만들고 점수를 매깁니다.
4. `vidiq_social_post_draft_create` → 사용자 확인 → `vidiq_social_post_publish`: 초안을 만들고, 확인받은 뒤 게시합니다.
5. 게시 후 `vidiq_video_stats`로 성과를 확인하고, 다음 주제 선정에 반영합니다.

## 현재 계정 상태 (2026-12-11)
- vidIQ 크레딧 145/150 (2027-01-11 충전)
- 연결된 YouTube 채널: **없음**, 게시하려면 연결 필요
