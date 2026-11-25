---
repo: last30days-skill
sha: 331025e662756ca51e86dfddcf59969f6dba25a0
---

# Q4. `last30days-skill`에서 사용하는 외부 소스는 무엇인가?

`SKILL.md:226-261`, `references/research-runbook.md:55`, `references/setup-wizard.md:189-241` 기준으로 정리한 외부 소스 목록이다. [코드 확인]

| 구분 | 소스 | 접근 방식 / 필요 조건 | 비고 |
|---|---|---|---|
| **무료·키리스 기본** | **Reddit** | 공개 검색 + `shreddit` 댓글 | 선택적으로 브라우저 `reddit_session` 쿠키(1회 동의) 또는 ScrapeCreators 백필(`SCRAPECREATORS_API_KEY`) 사용 |
| **무료·키리스 기본** | **Hacker News** | Algolia HN Search (`hn.algolia.com`) | API 키·바이너리 불필요, 항상 활성 |
| **무료·키리스 기본** | **Polymarket** | Polymarket Gamma (`gamma-api.polymarket.com`) | 배당률(%)만 조회. 한국 등 지역 차단 시 `unreachable`/`timeout` 처리 |
| **무료·키리스 기본** | **Web (일반 웹)** | 키리스 웹 폴백 또는 호스트 자체 웹 검색 | 호스트 웹 검색이 있으면 `LAST30DAYS_NATIVE_SEARCH=1`로 대체 |
| **무료 CLI** | **GitHub** | `gh` CLI (설치·인증 시 자동) | 이슈·PR·저장소·사용자 프로필 조회 |
| **무료 CLI** | **YouTube** | `yt-dlp` 로컬 실행 | 영상 검색·자막 추출. 댓글·백필은 `SCRAPECREATORS_API_KEY` 사용 |
| **무료 CLI** | **Digg / arXiv / Techmeme / Yahoo Finance** | 각 CLI(`digg-pp-cli` 등) 설치 시 | 온보딩 `setup` 시 best-effort 설치 |
| **키·로그인 기반** | **X (Twitter)** | 브라우저 쿠키(`FROM_BROWSER`), `X_BEARER_TOKEN`, `XAI_API_KEY`, `XQUIK_API_KEY`, `grok` CLI, 호스트 커넥터 | `bird-search` 벤더 클라이언트로 GraphQL 요청. 차단·챌린지 시 우회 없이 중단 |
| **키 기반 (유료/크레딧)** | **TikTok · Instagram** (+ Threads·Pinterest·LinkedIn·Meta Ads) | `SCRAPECREATORS_API_KEY` (`api.scrapecreators.com`) | 10,000회 무료 후 종량제. 키 없으면 공개 페이지 `yt-dlp` 폴백 |
| **키 기반 (선택)** | **Perplexity** | `PERPLEXITY_API_KEY` 또는 `OPENROUTER_API_KEY` | `--search`/`INCLUDE_SOURCES` 또는 `--deep-research` 요청 시 사용 |
| **키 기반 (선택)** | **웹 검색 API** | Brave / Exa / Serper / Parallel (`PARALLEL_API_KEY` 등) | 설정 시 키리스 웹 폴백 대신 사용 |
| **선택·옵트인** | **Trustpilot / Amazon / Deepline / Xiaohongshu / Telegram / DripStack** | `--trustpilot-domain`, `brightdata`, `DEEPLINE_API_KEY`, `XIAOHONGSHU_API_BASE`, `--telegram-sources`, `--search dripstack` | 명시적 플래그나 옵트인 설정 시에만 활성 |
| **로컬(외부 아님)** | **사용자 파일 (`--corpus`)** | `LAST30DAYS_CORPUS_DIRS` 또는 `--corpus <dir>` | 오프라인 전용, 외부 전송·호스티드 업로드 제외 |
