---
sha: "2107c767942af0e3b15c387f6ef3509179c5e91d"
created: 2026-11-23
updated: 2026-12-01
summary: "최근 30일의 Reddit·X·웹 등 커뮤니티 반응을 Python 엔진으로 수집·점수화해 보고서로 종합하는 AI 에이전트 스킬"
tags: [social-research, reddit-collection, x-collection, trend-discovery, agent-skill, watchlist]
---

# last30days-skill Analysis Overview

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/mvanhorn/last30days-skill`
- **작업트리 상태**: Clean (2026-11-30 새 clone, `main`, 마지막 커밋 2026-11-28)
- **분석 목적**: X·Reddit 정보 수집, 트렌드 발굴, research store의 동작을 스펙 문서로 남긴다(2026-11-30 사용자 요청). 2026-12-01에 온보딩·진단과 대상 해석·쿼리 계획을 추가로 요청받았다. 스펙의 사용처는 아직 듣지 못했다.
- **라이선스**: MIT — `LICENSE`(Copyright (c) 2026 Matt Van Horn). vendored `skills/last30days/scripts/lib/vendor/bird-search/LICENSE`가 따로 있다.
- **분석 대상 제품**: 스킬 `skills/last30days/`(Python 엔진 포함), Go MCP server `mcp/`, Rust compute core `rust/`.
- **스펙 범위**: 승인(2026-11-30) — 행 5, 6, 8, 11. 추가 승인(2026-12-01) — 행 2, 4. Hacker News·Digg·YouTube·arXiv 수집은 제외(사용자 제외, 8행에서는 경계로만 적는다). 나머지 행은 제외(요청 범위 밖).

### 이전 기준(`331025e`) 대비

| 항목 | 내용 |
|---|---|
| 범위 | 75 commits, 360 files (+96,404 / −6,252) |
| 새 구성 | `rust/` compute core, V2EX·Juejin 소스, `lib/auth_safety.py` |
| feature map | 8행 → 13행. 수집을 Reddit·X·기타로 분리, watchlist·MCP·brief hook 추가(앞의 둘 중 watchlist·MCP는 이전 SHA에도 있었으나 누락) |
| 질문 문서 Q1~Q4 | `331025e` 기준 그대로. 새 SHA에서 재확인하지 않았다 |

---

## 2. 프로젝트 개요

### Feature map

`~`는 `skills/last30days`다.

| # | 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|---|
| 1 | 런타임 부트스트랩·경로 분기 | Python 탐색, 저장 경로 해석, 요청 유형별 Dispatch | `~/SKILL.md`, `~/references/runtime.md` | 없음 | 핵심 | `capabilities/bootstrap-dispatch.md` · 미작성 | 코드 확인(파일 존재) / 동작은 미확인 |
| 2 | 온보딩·세션 동의·진단 | 첫 실행 설정, X·Reddit 쿠키 동의, `doctor` | `~/references/setup-wizard.md`, `~/references/reddit-session.md`, `~/scripts/lib/setup_wizard.py`, `doctor.py` | 없음 | 핵심 | [onboarding-doctor](capabilities/onboarding-doctor.md) · draft | 코드 확인(파일 존재) / 동작은 스펙에서 확인 |
| 3 | 오프라인 라이브러리·토픽 큐 | `library search/feed/harvest`, `queue list/cover` | `~/references/library-queue.md`, `~/scripts/lib/library.py` | 11 | 부속 | `capabilities/library-queue.md` · 미작성 | 코드 확인(파일 존재) / 동작은 미확인 |
| 4 | 대상 해석·쿼리 계획 (채용·특허 signal 포함) | 의도 파싱, handle·subreddit 해석, `--plan` JSON | `~/references/research-runbook.md`, `~/scripts/lib/planner.py`, `resolve.py` | 없음 | 핵심 | [resolve-planning](capabilities/resolve-planning.md) · draft | 코드 확인(파일 존재) / 동작은 스펙에서 확인 |
| 5 | Reddit 수집 | 검색·listing·comment 보강, keyless 경로와 fallback, 세션, 차단 대응. 점수화·클러스터링은 7행 | `~/scripts/lib/pipeline.py`, `reddit*.py` | 2(경계) | 핵심 | [reddit-collection](capabilities/reddit-collection.md) · ready | 코드 확인(파일 존재) / 동작은 스펙에서 확인 |
| 6 | X 수집 | backend chain 선택, 인증, failover, handle 보강 검색. OpenCode browse lane은 host 데이터 입력 경계만 | `~/scripts/lib/pipeline.py`, `backends.py`, `bird_x.py`, `xai_x.py`, `x_api.py`, `xurl_x.py`, `xquik.py`, `grok_x.py`, `x_envelope.py` | 2(경계) | 핵심 | [x-collection](capabilities/x-collection.md) · draft | 코드 확인(파일 존재) / 동작은 스펙에서 확인 |
| 7 | 기타 소스 수집·점수화·클러스터링 | Reddit·X 이외 소스(채용 board adapter 포함), rerank·dedupe·cluster, Rust compute core, 로컬 corpus | `~/scripts/lib/pipeline.py`, `rerank.py`, `cluster.py`, `rust_accel.py`, `rust/` | 4 | 핵심 | `capabilities/sources-ranking.md` · 미작성 | 코드 확인(파일 존재) / 동작은 미확인 |
| 8 | 트렌드 발굴 3단계 | `--discover`: nominate → host `judgments` → 심층 조사 → host `angles` → finalize | `~/references/discovery.md`, `~/scripts/lib/discovery_handoff.py`, `pipeline.py` `run_discover_nominate` | 5, 6, 11 | 핵심 | [trend-discovery](capabilities/trend-discovery.md) · draft | 코드 확인(진입점) / 동작은 스펙에서 확인 |
| 9 | 비교(`vs`)·경쟁사 병렬 조사 | 대상별 병렬 조사, `--competitors-plan` | `~/references/comparison.md`, `competitors.md`, `~/scripts/lib/fanout.py` | 4 | 핵심 | `capabilities/comparison.md` · 미작성 | 코드 확인(파일 존재) / 동작은 미확인 |
| 10 | 종합·출력 계약·후속·HTML (추천 질의 랭킹 포함) | 출력 법칙, 레지스터, `--drill`, HTML 발급 | `~/references/synthesis.md`, `followups.md`, `recommendations.md`, `~/scripts/lib/render.py` | 7 | 핵심 | `capabilities/synthesis-output.md` · 미작성 | 코드 확인(파일 존재) / 동작은 미확인 |
| 11 | watchlist·briefing·research store | 토픽 등록·주기 실행·SQLite 누적·daily/weekly briefing 데이터 | `~/scripts/watchlist.py`, `briefing.py`, `store.py` | 없음 | 핵심 | [research-store](capabilities/research-store.md) · draft | 코드 확인(파일 상단 설명) / 동작은 스펙에서 확인 |
| 12 | MCP server | Claude Desktop용 Go server의 `research` tool | `mcp/README.md`, `mcp/cmd/last30days-pp-mcp/main.go` | 1 | 부속 | `capabilities/mcp-server.md` · 미작성 | 코드 확인(파일 존재, README) / 동작은 미확인 |
| 13 | brief 자동 보관 hook | turn 종료 후 완성된 brief 저장 | `~/scripts/capture_brief_hook.py`, `~/scripts/lib/hook_installer.py` | 3 | 부속 | `capabilities/brief-capture.md` · 미작성 | 코드 확인(파일 docstring) / 동작은 미확인 |

**공유 계약**

| 계약 | 쓰는 기능 | 진입점·처음 읽을 코드 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|
| research DB (`research.db`, discovery topic queue 포함) | 3, 8, 11 | `~/scripts/store.py`, `~/scripts/lib/library_index.py` | [research-store](capabilities/research-store.md) 1.3 (3행의 읽기 쪽은 미작성) | 코드 확인 |

**대표 흐름 (주제 조사)**: 첫 실행이면 동의와 설정을 마치고 설정 로더가 허용된 자격만 읽는다([onboarding-doctor](capabilities/onboarding-doctor.md)) → host와 engine이 대상을 해석해 query plan을 만든다([resolve-planning](capabilities/resolve-planning.md)) → Reddit·X stream이 plan의 검색어로 수집한다([reddit-collection](capabilities/reddit-collection.md), [x-collection](capabilities/x-collection.md)). 점수화와 보고서 출력(7·10행)은 미작성이다.

**대표 흐름 (`--discover`)**: leg 1이 Reddit·X listing(원본은 Hacker News·Digg 포함)으로 후보 bundle을 만든다([reddit-collection](capabilities/reddit-collection.md), [x-collection](capabilities/x-collection.md)) → host가 `judgments` 작성 → 선정된 상위 주제를 심층 조사 → host가 `angles` 작성 → finalize가 report를 내고 topic queue를 DB에 기록한다([trend-discovery](capabilities/trend-discovery.md), [research-store](capabilities/research-store.md)). 문서 사이의 필드 단위 대조는 하지 않았다.

**대조한 범위와 미탐색 영역**
- 대조: `skills/last30days/references/` 파일 목록, `scripts/`·`scripts/lib/` 파일 목록, `mcp/` README.
- 경계 보정(2026-12-01): 4행의 채용 signal은 lane 부착과 분석까지 [resolve-planning](capabilities/resolve-planning.md)에 두었다. 채용 board 수집(`jobs.py`, `job_boards/`)은 source adapter라 7행으로 옮겼다. 특허 signal은 4행 스펙이 수집·선별까지 다룬다.
- 미탐색: 승인 범위 밖 행의 구현부. `lib/` module 전체를 행에 하나씩 대응시키는 대조는 하지 않았다. release script, 평가·테스트 도구, 번역 README는 기능에서 뺐다.

---

## 3. 구조도

아직 그리지 않았다.

---

## 4. 질문 (Questions)

아래 문서는 모두 `331025e` 기준이다.

- [Q1. 런타임 preflight, 경로 분기, 첫 실행 게이트](questions/q1-preflight-and-dispatch.md)
- [Q2. 조사·수집 과정, 사용 소스, 세션 쿠키와 차단 대응](questions/q2-collection-sources-and-sessions.md)
- [Q3. 웹 보강 검색과 출력 전 검증](questions/q3-web-supplement-and-verification.md)
- [Q4. 외부 소스 정리](questions/q4-external-sources.md)

---

## 5. 다음 작업

- [next.md](./next.md)
