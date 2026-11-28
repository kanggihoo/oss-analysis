---
sha: "3f43a2affd9944298104b7bb39d5f241aef85e91"
created: 2026-11-29
updated: 2026-11-29
summary: "세션별 백그라운드 데몬과 접근성 트리(@eN ref)로 브라우저를 제어하는 Rust CLI·MCP 서버"
tags: [browser-automation, cdp, accessibility-tree, daemon, mcp-server, rust-cli]
---

# agent-browser Analysis Overview

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/vercel-labs/agent-browser.git`
- **작업트리 상태**: `Clean` (`v0.45.0-8-g3f43a2af`, `artifacts/agent-browser/repo-metadata.txt`)
- **분석 목적**: `미정` — 최신본 기준 overview·feature map만 작성
- **라이선스**: `Apache-2.0` — `repos/agent-browser/LICENSE`, `package.json:46`, `cli/Cargo.toml:6` (`코드 확인`). 번들된 `axe-core` 라이선스(`cli/src/native/a11y/LICENSE-axe-core*.txt`) 함께 배포
- **분석 대상 제품**:
  - Rust 네이티브 CLI·데몬(`cli/Cargo.toml`, `agent-browser` v0.45.0)
  - npm 런처 패키지(`package.json`, `bin/agent-browser.js`, 플랫폼별 `@agent-browser/cli-*` optionalDependencies)
  - 웹 대시보드(`packages/dashboard`, Next.js 16 + React 19)
  - 문서 사이트(`docs/`) 및 에이전트 스킬(`skills/`, `skill-data/`)
- **스펙 범위**: `feature map만 (승인 전)`

---

## 2. 프로젝트 개요

AI 에이전트가 셸 명령 또는 MCP를 통해 브라우저를 제어할 수 있게 해 주는 네이티브 Rust CLI다. 첫 명령에서 세션별 백그라운드 데몬을 띄워 브라우저(기본 Chrome for Testing, CDP 연결, Lightpanda/Obscura/Firefox BiDi, iOS Simulator, 클라우드 브라우저)를 유지하고, `snapshot`으로 접근성 트리 기반 요소 참조(`@e1` 등)를 반환해 단계별 상호작용을 수행한다(`README.md:13-57`, `cli/src/native/mod.rs`, `코드 확인`).

### Feature map

| 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|
| CLI 파싱·플래그·출력 계약 | 명령·서브명령·플래그(`--session`, `--json`, `--cdp` 등)를 파싱하고 데몬 요청 JSON 생성 및 결과·오류 출력 | `cli/src/main.rs`, `cli/src/commands.rs`, `cli/src/flags.rs`, `cli/src/output.rs`, `cli/src/validation.rs` | 없음 | 핵심 | `capabilities/cli-and-output.md` · 미작성 | 코드 확인(진입점) |
| 세션 데몬·생명주기·연결 | `--session`별 소켓·PID·설정 관리, 데몬 자동 기동/유휴 타임아웃 종료, 상태 자동 저장·복원 | `cli/src/connection.rs`, `cli/src/native/daemon.rs`, `cli/src/session_files.rs`, `cli/src/session_settings.rs` | 1 | 핵심 | `capabilities/daemon-lifecycle.md` · 미작성 | 코드 확인(진입점) |
| 브라우저 실행 및 엔진 어댑터 (패밀리) | Chrome for Testing 실행·기존 CDP 연결(`cdp/`), WebDriver BiDi/Firefox(`bidi/`), WebDriver(`webdriver.rs`), 클라우드 프로바이더(`providers/`) | `cli/src/native/browser.rs`, `cli/src/native/cdp/`, `cli/src/native/bidi/`, `cli/src/native/webdriver.rs`, `cli/src/native/providers/` | 2 | 핵심(패밀리) | `capabilities/browser-engines.md` · 미작성 | 코드 확인(모듈 목록) · 미탐색 |
| 접근성 스냅샷·요소 참조(`@eN`)·상태/diff | 접근성 트리(`a11y`), `@eN` ref 매핑, 요소 탐색·상태 조회 및 페이지 diff 계산 | `cli/src/native/snapshot.rs`, `cli/src/native/a11y/mod.rs`, `cli/src/native/element.rs`, `cli/src/native/state.rs`, `cli/src/native/diff.rs` | 3 | 핵심 | `capabilities/snapshot-and-refs.md` · 미작성 | 코드 확인(모듈 목록) · 미탐색 |
| 페이지 상호작용·폼·네트워크·저장소 | 클릭/입력/포인터/폼 조작, 다운로드·쿠키·스토리지 제어, 네트워크 가로채기·도메인 허용 목록 | `cli/src/native/actions.rs`, `interaction.rs`, `pointer.rs`, `forms.rs`, `network.rs`, `cookies.rs`, `storage.rs`, `downloads.rs` | 3, 4 | 핵심 | `capabilities/page-actions-and-network.md` · 미작성 | 코드 확인(모듈 목록) · 미탐색 |
| 스크린샷·녹화·트레이싱·스트리밍 | 스크린샷, 화면 녹화, 트레이싱, 실시간 스트리밍 및 인스펙트 서버 | `cli/src/native/screenshot.rs`, `recording.rs`, `tracing.rs`, `stream.rs`, `inspect_server.rs` | 3 | 핵심 | `capabilities/capture-and-streaming.md` · 미작성 | 코드 확인(모듈 목록) · 미탐색 |
| 보안 정책·인증·TLS·플러그인 | 액션 허용/거부/확인 정책(`ActionPolicy`), 브라우저 보안, 인증·CA 번들·TLS 설정, 플러그인 로딩 | `cli/src/native/policy.rs`, `cli/src/browser_security.rs`, `cli/src/native/auth.rs`, `cli/src/ca_bundle.rs`, `cli/src/tls.rs`, `cli/src/plugins.rs` | 1, 2 | 핵심 | `capabilities/security-and-policy.md` · 미작성 | 코드 확인(진입점) |
| Stdio MCP 서버 브리지 | MCP JSON-RPC(`2025-11-25` 등) 요청을 받아 현재 바이너리의 `--json` CLI 호출로 위임 | `cli/src/mcp.rs` | 1 | 핵심 | `capabilities/mcp-server.md` · 미작성 | 코드 확인(진입점) |
| 설치·진단·업그레이드·스킬 CLI | 브라우저 바이너리 설치(`install`), 환경 진단(`doctor/*`), 자체 업그레이드(`upgrade`), 내장 스킬(`skills`), 채팅(`chat`) | `cli/src/install.rs`, `cli/src/doctor/`, `cli/src/upgrade.rs`, `cli/src/skills.rs`, `cli/src/chat.rs` | 1 | 부속 | `capabilities/install-doctor-and-skills.md` · 미작성 | 코드 확인(모듈 목록) · 미탐색 |
| npm 런처·대시보드·문서 사이트 | 플랫폼별 네이티브 바이너리 실행 래퍼(`bin/agent-browser.js`), Next.js 대시보드(`packages/dashboard`), 문서(`docs/`) | `bin/agent-browser.js`, `packages/dashboard/`, `docs/` | 없음 | 부속 | `capabilities/packaging-and-dashboard.md` · 미작성 | 코드 확인(패키지 목록) · 미탐색 |

**대조한 범위와 미탐색 영역**
- 대조: `package.json`, `cli/Cargo.toml`, `cli/src/main.rs` 모듈 선언, `cli/src/native/mod.rs` 모듈 목록, `cli/src/mcp.rs` 헤더, `packages/dashboard/package.json`.
- 미탐색: `cli/src/commands.rs`(9,479줄) 세부 명령 전체, `cli/src/native/` 개별 구현 본문, `packages/dashboard/` UI 코드, `skills/` 및 `docs/`.

---

## 3. 핵심 아키텍처 feature map (archify Diagrams)

`미작성` (요청 범위 밖: `overview.md`만 작성)

---

## 4. 질문 (Questions)

없음.

---

## 5. 다음 작업 및 연계 링크

- **초기 수집 기준 (참고)**: `v0.27.3`, `2c7991c` (현재 최신본 `3f43a2a`로 대체됨)
- **기능 스펙**: 2절 feature map의 "스펙·상태" 칸 (`feature map만`, 승인 전)
