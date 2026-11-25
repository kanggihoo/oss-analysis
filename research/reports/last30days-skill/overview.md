---
repo: last30days-skill
sha: 331025e662756ca51e86dfddcf59969f6dba25a0
status: feature-map-ready
---

# last30days-skill 개요

- **저장소**: `https://github.com/mvanhorn/last30days-skill` (`331025e`, MIT) [코드 확인: `SKILL.md`]
- **목적**: 최근 30일간 Reddit·X·YouTube·TikTok·Hacker News·Polymarket·GitHub·웹에서 나온 커뮤니티 여론과 참여 지표를 Python 3.12+ 엔진(`scripts/last30days.py`)으로 수집·클러스터링해 보고서로 종합하는 AI 에이전트 스킬. [코드 확인: `SKILL.md`]
- **질문 기록**:
  - [Q1. 런타임 preflight, 경로 분기(Dispatch), 첫 실행 게이트](questions/q1-preflight-and-dispatch.md)
  - [Q2. 조사·수집 과정, 사용 소스, 세션 쿠키와 차단 대응](questions/q2-collection-sources-and-sessions.md)
  - [Q3. 웹 보강 검색(Step 2)과 출력 전 검증(`PRE-PRESENT SELF-CHECK`)](questions/q3-web-supplement-and-verification.md)
  - [Q4. `last30days-skill`에서 사용하는 외부 소스 정리](questions/q4-external-sources.md)

## Feature Map

| # | 기능 영역 | 주요 파일 | 설명 |
|---|---|---|---|
| 1 | 런타임 부트스트랩·경로 분기 | `SKILL.md`, `references/runtime.md` | stale 클론 점검, Python 3.12+ 탐색(`uv` 폴백), `--resolve-save-dir`, 요청 유형별 사전 분기(Dispatch) |
| 2 | 온보딩·세션 동의·진단 | `references/setup-wizard.md`, `references/reddit-session.md`, `scripts/lib/doctor.py` | 모달/비모달/Grok Bot 첫 실행 설정, X·Reddit 쿠키 동의, ScrapeCreators 가입, `doctor` 상태 점검 |
| 3 | 오프라인 라이브러리·토픽 큐 | `references/library-queue.md`, `scripts/lib/sqlite_snapshot.py` | 과거 리서치 FTS 검색(`library search`), 로컬 HTML/Atom 피드(`library feed`), 트랜스크립트 하베스트, 토픽 큐(`queue list/cover`) |
| 4 | 주제 진단·대상 해석·쿼리 계획 | `references/research-runbook.md`, `references/category-peers.md` | 의도 파싱, 5대 키워드 함정(`Step 0.45`), X/GitHub/Reddit/Trustpilot/Amazon 대상 해석(`Step 0.5~0.55`), `--plan -` JSON 생성 |
| 5 | 다중 소스 수집·클러스터링 엔진 | `scripts/last30days.py`, `scripts/lib/pipeline.py`, `scripts/lib/vendor/bird-search/` | Reddit·X·YouTube·TikTok·IG·HN·Polymarket·GitHub·웹·로컬 코퍼스 수집, 중복 제거, 점수화·클러스터링 |
| 6 | 트렌드 발굴 3단계 프로토콜 | `references/discovery.md`, `scripts/lib/discovery_handoff.py` | `--nominate-only` → 모델 `judgments` → 심층 조사 → 모델 `angles` → `--finalize` |
| 7 | 비교(`vs`)·경쟁사 병렬 조사 | `references/comparison.md`, `references/competitors.md` | 대상별 병렬 `pipeline.run()` 실행, `--competitors-plan` 타겟팅, Head-to-Head 비교 템플릿 |
| 8 | 종합·출력 계약·후속·HTML 내보내기 | `references/synthesis.md`, `references/followups.md`, `references/save-html-brief.md`, `references/agent-mode.md` | `LAW 1~11` 출력 법칙, 레지스터(`exec`/`dev`/`creator`/`eli5`), `--drill`/`--verify-freshness`, 로컬/호스티드 HTML 발급 |
