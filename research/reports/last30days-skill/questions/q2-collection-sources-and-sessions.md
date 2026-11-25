---
repo: last30days-skill
sha: 331025e662756ca51e86dfddcf59969f6dba25a0
---

# Q2. 조사·수집 과정, 사용 소스, 세션 쿠키와 차단 대응은 어떻게 되나?

## 1. 조사·수집 과정 (주제 조사 vs 트렌드 3단계) [코드 확인]

- **일반 주제 조사 (`research-runbook.md`)**:
  1. **주제 진단·대상 해석(`preflight`)**: 의도 파싱 → `--diagnose`로 활성 소스(`ACTIVE_SOURCES_LIST`) 확인 → 5가지 키워드 함정(`Step 0.45`) 진단 → 호스트 웹 검색으로 `@handle`·서브레딧·GitHub 등 대상 해석(`Step 0.5~0.55`) → JSON 쿼리 계획(`Step 0.75`) 작성. (`references/research-runbook.md:5-581`)
  2. **엔진 실행(`last30days.py`)**: `--plan -`로 계획을 넘겨(또는 `--auto-resolve`) 각 소스에서 최근 30일 게시물·댓글·참여 지표를 수집하고, 중복 제거·클러스터링·랭킹 후 `*-raw.md`와 `research.db`, `last-report.json` 캐시에 저장한다. (`references/research-runbook.md:585-665`)
- **트렌드 발굴(`discovery.md`)**: 일반 주제 조사의 `preflight`와 `engine` 단계를 거치지 않는 **독립 3단계 경로**다. (`references/discovery.md:1-90`)
  - **Leg 1 (`--discover --nominate-only`)**: 엔진이 r/all·HN·Digg에서 후보 추천 → 모델이 `junk` 여부와 점수(`worthiness`) 판정(`judgments`).
  - **Leg 2 (`--discover --judgments`)**: 살아남은 후보마다 엔진이 심층 조사 실행 → 모델이 팟캐스트·X 아티클 앵글 작성(`angles`).
  - **Leg 3 (`--discover --finalize --angles`)**: 최종 트렌드 브리프 렌더링 및 토픽 큐(`research.db`) 등록.

## 2. 사용 소스와 검색 기반 동작 [코드 확인]

- **무료 기본 소스**: Reddit(공개 검색 + `shreddit`), Hacker News(Algolia), Polymarket(Gamma API), GitHub(`gh` CLI), Web(키리스/호스트), 무료 CLI(`yt-dlp`, `digg-pp-cli`, arXiv, Techmeme, Yahoo Finance), 로컬 파일(`--corpus`). (`SKILL.md:228-255`, `references/research-runbook.md:55`)
- **키·로그인 기반 소스**: X(브라우저 쿠키, `X_BEARER_TOKEN`, `XAI_API_KEY`, `XQUIK_API_KEY`, `grok` CLI), TikTok·Instagram·YouTube 댓글(`SCRAPECREATORS_API_KEY`), Perplexity, Brave/Exa/Serper/Parallel 등. (`SKILL.md:229-240`)
- **구독 피드가 아닌 검색 기반**: 사용자의 개인 구독 피드를 긁어오는 방식이 아니라, `search_query`·`@handle`·`r/subreddit`·`#hashtag`로 각 플랫폼의 검색 API/공개 페이지를 조회한다. X·Reddit 로그인 쿠키는 비로그인 상태의 검색·댓글 제한을 풀기 위해 검색 권한을 빌리는 용도다. (`references/reddit-session.md:5`, `references/research-runbook.md:164-248`)

## 3. Polymarket 차단 및 X·Reddit 세션·Cloudflare 대응 [코드 확인]

- **Polymarket**: 한국 등 사행성 규제로 Cloudflare 엣지에서 차단된 환경에서는 `gamma-api.polymarket.com`이 `unreachable`/`timeout`으로 기록되며, 나머지 소스만으로 조사를 계속한다. (`SKILL.md:181`)
- **세션 요청 구조**: Reddit은 `reddit_session` 쿠키를 HTTP 헤더에 담아 `reddit.com`으로 보내고, X는 `auth_token`·`ct0`(`x-csrf-token` 헤더)·고정 Bearer·GraphQL `queryId`/`features`를 함께 전송한다(`scripts/lib/vendor/bird-search/`). [코드 확인: `SKILL.md:231, 241`; `bird-search` 세부 헤더는 구조 확인]
- **차단 우회 없음**: Cloudflare 챌린지나 봇 차단 우회 기능은 없다. X에서 블록·챌린지·레이트 리밋이 발생하면 **즉시 중단하고 나중에 재시도**하도록 지시한다. (`references/setup-wizard.md:214`)
