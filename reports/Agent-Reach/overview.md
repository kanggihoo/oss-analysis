---
sha: "8d9ecc1f5521fe7d223cde782aaa4005695e2671"
created: 2026-11-29
updated: 2026-11-29
summary: "에이전트가 SNS·영상·커뮤니티·웹 플랫폼을 검색·열람하고 JSON으로 받는 통합 Python CLI"
tags: [web-access, social-scraping, channel-routing, browser-session, transcription, json-cli]
---

# Agent-Reach Analysis Overview

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/Panniantong/Agent-Reach.git`
- **작업트리 상태**: `Clean` (`v1.6.1-66-g8d9ecc1`, `artifacts/Agent-Reach/repo-metadata.txt`)
- **분석 목적**: `미정` — 최신본 기준 overview·feature map만 작성
- **라이선스**: `MIT` — `repos/Agent-Reach/LICENSE`, `pyproject.toml:6` (`코드 확인`)
- **분석 대상 제품**: Python 패키지 `agent-reach` v1.6.1 (`pyproject.toml`, Python `>=3.10`), CLI 엔트리 `agent-reach = agent_reach.cli:main`, 에이전트 스킬(`agent_reach/skill/`)
- **스펙 범위**: `feature map만 (승인 전)`

---

## 2. 프로젝트 개요

AI 에이전트가 X(Twitter), Reddit, YouTube, Bilibili, XiaoHongShu, V2EX, Xueqiu, GitHub, 일반 웹 등 인터넷 플랫폼을 검색·열람할 수 있도록 통합 CLI(`agent-reach`)를 제공하는 Python 도구다. 에이전트 명령은 stdout에 단일 JSON 객체(`{schema_version, ok, action, result, error}`)만 출력하고 로그·대화형 로그인 출력은 stderr로 분리한다(`agent_reach/runtime/cli.py:1-13`, `코드 확인`).

### Feature map

| 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|
| 통합 CLI 및 JSON 엔벨로프 | `channels`, `<channel> <action>`, `read <url>`과 관리 명령을 파싱하고, stdout 단일 JSON(`schema_version`, `meta.update`) 및 종료 코드를 반환 | `agent_reach/cli.py` `main`, `agent_reach/runtime/cli.py`, `agent_reach/runtime/result.py` `envelope` | 없음 | 핵심 | `capabilities/unified-cli.md` · 미작성 | 코드 확인(진입점) |
| 액션 디스패치·백엔드 라우팅 | 인자 타입 검증(`_validate`), 선언된 백엔드 순차 시도(`--backend`), 실패 시 백엔드별 일시 정지(`BACKEND_PAUSE_SECONDS`, `RATE_LIMIT_SECONDS`) 관리 | `agent_reach/runtime/dispatch.py` `find_action`·`run_action`, `agent_reach/runtime/public_web.py` | 1 | 핵심 | `capabilities/action-dispatch.md` · 미작성 | 코드 확인(진입점) |
| 채널 레지스트리 (패밀리 14종) | GitHub, Twitter, YouTube, Reddit, Facebook, Instagram, Bilibili, XiaoHongShu, LinkedIn, Boss, V2EX, Xueqiu, Xiaoyuzhou, Web 채널 등록 및 URL 매칭 | `agent_reach/channels/__init__.py` `ALL_CHANNELS`, `agent_reach/channels/base.py` `Channel`, `agent_reach/channels/*.py` | 2 | 핵심(패밀리) | `capabilities/channel-registry.md` · 미작성 | 코드 확인(목록·base) |
| 백엔드 어댑터 (패밀리) | `boss_native`, `cloak`, `opencli`, `_opencli_site` 등 플랫폼별 실제 수집 백엔드 호출 | `agent_reach/backends/*.py`, `agent_reach/channels/_opencli_site.py` | 2 | 핵심(패밀리) | `capabilities/backend-adapters.md` · 미작성 | 코드 확인(파일 목록) · 미탐색 |
| 전용 브라우저·CDP·세션 재사용 | `~/.agent-reach/browser/profile` 공유 브라우저(CloakBrowser 우선, Chrome 폴백), 600초 유휴 종료 워처, 로컬 브라우저 로그인 복사·슬롯 잠금 | `agent_reach/runtime/browser.py`, `browser_binding.py`, `browser_watcher.py`, `cdp.py`, `sessions.py`, `session_reuse.py` | 5(설정) | 핵심 | `capabilities/browser-and-sessions.md` · 미작성 | 코드 확인(모듈 주석) · 미탐색 |
| 채널 설치·진단·업데이트 관리 | `setup`, `add`, `remove`, `login`/`logout`, `doctor`, `check`, `update`, `uninstall`로 선행 도구(`node`, `uv`, `ffmpeg`, `chrome`)와 채널 상태를 관리 | `agent_reach/runtime/manage.py`, `tools.py`, `onboarding.py`, `state.py`, `update_notice.py` | 1, 3 | 핵심 | `capabilities/channel-management.md` · 미작성 | 코드 확인(진입점) |
| 설정·보안 경로 검증 | `~/.agent-reach/config.yaml` 원자적 읽기·쓰기, 심볼릭 링크 거부(`ConfigSecurityError`), API 키·프록시·브라우저 포트 설정 | `agent_reach/config.py` `Config`, `agent_reach/utils/paths.py` | 없음 | 핵심 | `capabilities/config-and-paths.md` · 미작성 | 코드 확인(진입점) |
| 오디오 음성 전사 | `yt-dlp`로 오디오를 내려받고 `ffmpeg`로 24MB/10분 단위 분할한 뒤 Groq/OpenAI Whisper API로 전사 | `agent_reach/transcribe.py` `transcribe`, `agent_reach/scripts/transcribe_xiaoyuzhou.sh` | 7 | 핵심 | `capabilities/audio-transcription.md` · 미작성 | 코드 확인(진입점) |
| 에이전트 스킬 패키징 | 에이전트가 채널·세션·유지보수 규칙을 참고하도록 `SKILL.md`·`SKILL_en.md`·`references/` 배포 및 `skill link/unlink` | `agent_reach/skill/SKILL.md`, `agent_reach/runtime/cli.py` | 1 | 부속 | `capabilities/agent-skill.md` · 미작성 | 코드 확인(파일 목록) · 미탐색 |

**대조한 범위와 미탐색 영역**
- 대조: `pyproject.toml` 스크립트 엔트리, `agent_reach/cli.py`, `agent_reach/runtime/cli.py` `HELP` 서브커맨드 목록, `agent_reach/channels/__init__.py` `ALL_CHANNELS`(14개 채널).
- 문서와 구현의 차이: 과거 초기 수집(`initial-capture.md`, `v1.5.0`, 13개 채널) 대비 `v1.6.1-66-g8d9ecc1`에서는 `BossChannel`, `FacebookChannel`, `InstagramChannel` 등이 포함된 14개 채널과 `agent_reach/runtime/`·`agent_reach/backends/` 구조로 개편됨.
- 미탐색: 개별 채널(`agent_reach/channels/*.py`), 백엔드 구현(`agent_reach/backends/*.py`), `runtime/browser.py` 내부 CDP/워처 세부 구현, `tests/`.

---

## 3. 핵심 아키텍처 feature map (archify Diagrams)

`미작성` (요청 범위 밖: `overview.md`만 작성)

---

## 4. 질문 (Questions)

없음.

---

## 5. 다음 작업 및 연계 링크

- **초기 수집 기준 (참고)**: `2026-06-26`, `a7c56eb` (현재 최신본 `8d9ecc1`로 대체됨)
- **기능 스펙**: 2절 feature map의 "스펙·상태" 칸 (`feature map만`, 승인 전)
