---
sha: "ddbf68609cb76b0f85736ccbcf5683a2e4b9b442"
created: 2026-11-29
updated: 2026-11-29
summary: "HTTP·TCP·DNS·Ping·DB·Docker 등 다수 모니터와 114개 알림·상태 페이지·REST/MCP API를 제공하는 셀프 호스팅 모니터링 도구"
tags: [uptime-monitoring, status-page, alerting, self-hosted, better-auth, mcp-server]
---

# Uptime Kuma Analysis Overview

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/louislam/uptime-kuma.git`
- **작업트리 상태**: `Clean` (`3.0.0-beta.3-17-gddbf6860`, `artifacts/uptime-kuma/repo-metadata.txt`)
- **분석 목적**: `미정` — 최신본 기준 overview·feature map만 작성
- **라이선스**: `MIT` — `repos/uptime-kuma/LICENSE`, `package.json:4` (`코드 확인`)
- **분석 대상 제품**: `uptime-kuma` v3.0.0-beta.3 (`package.json`, Node.js `>=26.2.0` 명시·`server/server.js` `< 24` 차단) — Express + Socket.IO 백엔드(`server/`), Vue 3 프론트엔드(`src/`), Knex/SQLite·MariaDB 데이터베이스(`db/`), Docker/CLI 유틸(`docker/`, `extra/`)
- **스펙 범위**: `feature map만 (승인 전)`

---

## 2. 프로젝트 개요

셀프 호스팅 가동 시간 모니터링 및 상태 페이지(Status Page) 도구다. `server/server.js`가 Node 버전·환경변수를 확인하고 Express·Socket.IO(`UptimeKumaServer`)를 구동해 HTTP(s)·TCP·DNS·Ping·Docker·DB·Globalping 등 다양한 모니터를 주기 실행하며, 장애 시 114개 이상의 알림 어댑터로 통지하고 공개 상태 페이지·REST API·MCP 서버를 제공한다(`server/server.js`, `server/monitor-types/`, `server/notification-providers/`, `server/routers/mcp-router.ts`, `코드 확인`).

### Feature map

| 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|
| 서버 부트스트랩 및 설정 | `.env`·CLI 인자 로드, Node.js 버전 검사(`< 24` 종료), Express·Socket.IO 서버(`UptimeKumaServer`) 및 정적/API 라우터 초기화 | `server/server.js`, `server/config.js`, `server/uptime-kuma-server.js` | 없음 | 핵심 | `capabilities/server-bootstrap.md` · 미작성 | 코드 확인(진입점) |
| 모니터 생명주기·하트비트·상태 판정 | 모니터 CRUD, 주기적 폴링 스케줄링, UP/DOWN/PENDING/MAINTENANCE 상태 전이, 하트비트 저장 및 통계/응답 캐시 | `server/model/monitor.js`, `server/monitor-types/monitor-type.js` | 1, 7 | 핵심 | `capabilities/monitor-lifecycle.md` · 미작성 | 코드 확인(진입점) |
| 모니터 타입 어댑터 (패밀리 27종) | DNS, TCP, Ping, gRPC, MQTT, Redis, Postgres, MongoDB, MSSQL, OracleDB, SFTP, SNMP, NTP, Docker/Remote Browser, Globalping 등 프로토콜별 체크 | `server/monitor-types/*.js` (28개 파일) | 2 | 핵심(패밀리) | `capabilities/monitor-types.md` · 미작성 | 코드 확인(파일 목록) · 미탐색 |
| 알림 발송·프로바이더 (패밀리 114종) | 상태 전이·인증서 만료 시 알림 규칙 평가 및 Telegram·Slack·Discord·SMTP 등 114개 알림 어댑터 호출 | `server/notification.js`, `server/notification-providers/*.js` (114개 파일) | 2 | 핵심(패밀리) | `capabilities/notifications.md` · 미작성 | 코드 확인(파일 목록) · 미탐색 |
| 인증·권한·API 키 (`better-auth`) | 초기 관리자 생성, 로그인·세션·2FA(잠금·백업 코드 포함), API 키 검증 및 인증 비활성화 모드 | `server/better-auth.ts`, `server/auth.js`, `server/initial-admin.js`, `server/routers/better-auth-router.ts`, `server/socket-handlers/better-auth-socket-handler.ts` | 1, 7 | 핵심 | `capabilities/auth-and-api-keys.md` · 미작성 | 코드 확인(진입점·라우터) |
| 공개 상태 페이지·유지보수 일정 | 도메인 매핑된 공개 상태 페이지, 인시던트 공지, 유지보수 스케줄 관리 및 상태 배지 출력 | `server/routers/status-page-router.js`, `server/socket-handlers/status-page-socket-handler.js`, `maintenance-socket-handler.js` | 2, 5 | 핵심 | `capabilities/status-page-and-maintenance.md` · 미작성 | 코드 확인(라우터·핸들러 목록) · 미탐색 |
| 데이터베이스 스키마·마이그레이션 | SQLite(`better-sqlite3`)·MariaDB 연결, RedBean ORM, `db/knex_migrations/` 기반 v1→v3 스키마 마이그레이션 | `db/knex_migrations/`, `server/database.js`, `server/socket-handlers/database-socket-handler.js` | 없음 | 핵심 | `capabilities/database-and-migrations.md` · 미작성 | 코드 확인(파일 목록) · 미탐색 |
| REST API·MCP 서버·Socket.IO 핸들러 | OpenAPI 기반 REST API 라우터, 파라미터 없는 GET 라우트를 MCP 도구로 노출하는 MCP 서버, 실시간 대시보드 Socket.IO 핸들러 11종 | `server/routers/api-router.js`, `server/routers/mcp-router.ts`, `server/socket-handlers/*.js` | 1, 5 | 핵심 | `capabilities/api-mcp-and-sockets.md` · 미작성 | 코드 확인(라우터·MCP 헤더) |
| 프록시·원격 브라우저·Docker·Cloudflared 연동 | 모니터용 프록시 설정, 원격 브라우저·Docker 호스트·Cloudflared 터널 관리 | `server/proxy.js`, `server/docker.js`, `server/socket-handlers/{proxy,remote-browser,docker,cloudflared}-socket-handler.js` | 1 | 부속 | `capabilities/integrations-and-proxies.md` · 미작성 | 코드 확인(파일 목록) · 미탐색 |
| Vue 3 웹 프론트엔드 및 CLI 유틸 | 대시보드·모니터 편집·상태 페이지 Vue SPA(`src/main.js`), 비밀번호/2FA 초기화·릴리스 스크립트(`extra/`), Docker 빌드(`docker/`) | `src/main.js`, `src/router.js`, `extra/`, `docker/` | 5, 8 | 부속 | `capabilities/frontend-and-ops.md` · 미작성 | 코드 확인(진입점) · 미탐색 |

**대조한 범위와 미탐색 영역**
- 대조: `package.json`, `LICENSE`, `server/server.js`, `server/routers/*`, `server/socket-handlers/*`, `server/monitor-types/*`, `server/notification-providers/*`, `server/model/monitor.js`, `src/main.js`, `db/knex_migrations/` 목록.
- 문서와 구현의 차이: 과거 초기 수집(`initial-capture.md`, `2.4.0`, `b4ce005`) 대비 `3.0.0-beta.3`(`ddbf6860`)에서는 Node.js 요구 버전이 `>= 26.2.0`(서버 코드 `< 24` 차단)으로 올랐고, `better-auth` 인증, `mcp-router.ts`(MCP 서버), `sftp`·`ntp`·`globalping`·`system-service` 등 신규 모니터 타입과 `tsx` 기반 실행이 추가됨.
- 미탐색: `server/uptime-kuma-server.js` 본문, 개별 `monitor-types`/`notification-providers` 구현, `src/` Vue 컴포넌트 세부, `test/`.

---

## 3. 핵심 아키텍처 feature map (archify Diagrams)

`미작성` (요청 범위 밖: `overview.md`만 작성)

---

## 4. 질문 (Questions)

없음.

---

## 5. 다음 작업 및 연계 링크

- **초기 수집 기준 (참고)**: `2.4.0`, `b4ce005` (현재 최신본 `ddbf686`로 대체됨)
- **기능 스펙**: 2절 feature map의 "스펙·상태" 칸 (`feature map만`, 승인 전)
