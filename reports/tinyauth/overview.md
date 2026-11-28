---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
summary: "자체 호스팅 앱 앞단에서 forward_auth/ext_authz 미들웨어와 OIDC SSO·2FA·LDAP를 제공하는 경량 인증 게이트웨이"
tags: [auth-proxy, forward-auth, oidc-provider, sso, ldap, totp]
---

# tinyauth Analysis Overview

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/tinyauthapp/tinyauth`
- **작업트리 상태**: `clean`
- **분석 목적**: 미정 (사용자 확인 대기). feature map 세밀도와 권장 범위의 기준이라 정해지면 여기에 적는다
- **라이선스**: GNU Affero General Public License v3 (Version 3, 19 November 2007) — `LICENSE`. 하위 디렉터리의 다른 LICENSE 없음 (`git ls-files`로 확인)
- **분석 대상 제품**: Go 서버(`cmd/tinyauth`, `internal/`, go.mod 모듈 `github.com/tinyauthapp/tinyauth`)와 React 프론트엔드(`frontend/`), Playwright e2e(`e2e/`). 문서 사이트는 별도 repo(`tinyauthapp/docs`, README 기준, 미확인)
- **스펙 범위**: 사용자 승인 — 1~12행. 4행은 Docker만 포함하고 Kubernetes 제외. 13·14행 제외 (2026-11-20).

---

## 2. 프로젝트 개요

자체 호스팅 앱 앞에 두는 인증·인가 서버. proxy middleware(forward_auth, ext_authz, auth_request)로 앱을 보호하거나 OpenID Connect provider로 SSO를 제공한다. 로컬 사용자(+TOTP), LDAP, OAuth, ACL 지원. README 2026-11-20 기준 v5.1.0이 OpenID Certified(Basic OP)라고 주장한다. 검증 수준: `미확인` (README·AGENTS.md 주장, 코드 확인 전).

초기화 단계에서 `git ls-files`로 본 구조 (`추론`, 본문 미확인): `cmd/tinyauth/`(CLI 서브커맨드 create_user·create_oidc_client·generate_totp·verify_user·healthcheck), `internal/controller/`(proxy·oauth·oidc·user·well_known·context·health·resources), `internal/service/`(auth·ldap·oauth·oidc·access_controls·policy_engine·docker·kubernetes·tailscale), `internal/repository/`·`internal/assets/migrations/{sqlite,postgres}`, `gen/`(docs·sqlc wrapper 생성기), 규모 Go 117파일 약 1.9만 줄(`artifacts/tinyauth/static-analysis/tokei.txt`).

### Feature map

<!--
OSS_ANALYSIS_WORKFLOW.md 2장 4번. 한 행 = 스펙 하나의 작업 단위(디렉터리가 아니라 사용 목적과 검증 경계로 묶은 동작).
- 같은 계약을 구현한 플러그인·추출기류는 한 행(패밀리)으로 묶는다.
- 구분: 핵심 / 부속(라이브러리 본체와 별개인 호스팅 서비스·결제·관리 도구 등). 부속은 스펙으로 쓸지 사용자에게 따로 묻는다.
- 선행: 재구현에 필요한 다른 행의 계약(런타임 호출 관계가 아니다).
- 상태: 미작성(파일 없음, 경로는 코드 표기) / draft / ready. 스펙의 status를 요약하며 스펙을 고칠 때 같이 고친다.
- 분할과 경로는 제안이다. 4장에서 병합·분리하면 고치고 이유를 적는다.
-->

| # | 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|---|
| 1 | 부팅·설정·종료 | 설정(env·flag·file 로더) → DI 컨테이너 → 서비스·라우터 기동, DB 정리·heartbeat 루틴, 종료 순서. 개별 서비스 내부는 제외 | `cmd/tinyauth/tinyauth.go`, `internal/bootstrap/app_bootstrap.go` `Setup`, `service_bootstrap.go`, `internal/utils/loaders/` | 없음 | 핵심 | [스펙](capabilities/bootstrap-config.md) · draft | 코드 확인(Setup 흐름·종료 순서 주석) / 로더 내부 추론 |
| 2 | Proxy 인증 판정 | proxy가 보낸 요청(Traefik·Caddy·Envoy·Nginx) → 200 + `Remote-*` 헤더 / 401·403 / 로그인·unauthorized 리다이렉트. 로그인 UI 제외 | `internal/controller/proxy_controller.go` `proxyHandler`, `getProxyContext`, `setHeaders` | 3, 6 | 핵심 | [스펙](capabilities/proxy-auth-decision.md) · draft | 코드 확인(`proxyHandler` 판정 순서: IP bypass → IP allow → auth disabled → 사용자 → 그룹 → 헤더) / `getProxyContext`·Envoy·Nginx 분기 미확인 |
| 3 | ACL·정책 엔진 | 호스트 → 앱 ACL 조회(정적 config 우선, 이후 label provider; domain·이름 접두 매칭), 규칙 6개(user·OAuth group·LDAP group·auth enabled·IP allowed·IP bypassed) 평가 | `internal/service/access_controls_service.go` `GetAccessControls`, `policy_engine.go` `Evaluate`, `access_controls_rules.go`, `bootstrap/service_bootstrap.go` `setupPolicyEngine` | 4(조회 원천) | 핵심 | [스펙](capabilities/acl-policy.md) · draft | 코드 확인(`getACLs`, 규칙 등록) / 규칙별 `Evaluate` 본문 추론 |
| 4 | 앱 label provider | Docker 컨테이너 label 또는 Kubernetes Ingress·CRD에서 앱 ACL 추출, 변경 감시. `none`·`auto` 선택. **권장안: Docker만(Kubernetes 3파일 약 640줄 제외, 사용자 확인 2026-11-20)** | `internal/service/docker_service.go`, `kubernetes_service.go`, `kubernetes_ingress_extractor.go`, `kubernetes_crd_extractor.go`, `utils/label_utils.go`, `service_bootstrap.go` `getLabelProvider` | 없음 | 핵심 | [스펙](capabilities/label-providers.md) · draft | 코드 확인(`getLabelProvider` 선택 로직) / watch·extractor 본문 추론 |
| 5 | 로컬·LDAP 로그인과 TOTP | 아이디·비밀번호 → 사용자 검색(local/LDAP) → 잠금 확인 → 비밀번호 검증 → TOTP 필요 시 pending 세션 → `/totp`. 계정 생성은 11행 | `internal/controller/user_controller.go` `loginHandler`·`totpHandler`, `service/auth_service.go` `SearchUser`·`CheckUserPassword`·`WithLoginAttempt`, `ldap_service.go` | 6 | 핵심 | [스펙](capabilities/local-ldap-login.md) · draft | 코드 확인(`loginHandler` 앞부분) / TOTP·LDAP 본문 추론 |
| 6 | 세션과 요청 컨텍스트 | 세션 생성·갱신·삭제(DB, 쿠키 속성, TOTP pending 1시간)와 요청마다 사용자 컨텍스트 해석(cookie → Basic auth → Tailscale whois) | `service/auth_service.go` `CreateSession`·`RefreshSession`·`GetSession`, `middleware/context_middleware.go` `Middleware`, `controller/context_controller.go` | 10 | 핵심 | [스펙](capabilities/session-context.md) · draft | 코드 확인(`CreateSession`, `Middleware` 순서) / `RefreshSession`·`basicAuth` 미확인 |
| 7 | OAuth 로그인 (외부 IdP) | provider 선택 → 인증 URL → callback(state·code 교환·userinfo·이메일 whitelist) → 세션 발급 또는 OIDC 요청 재개. Google·GitHub preset과 일반 provider | `controller/oauth_controller.go`, `service/oauth_service.go`, `oauth_broker_service.go`, `oauth_presets.go`, `oauth_extractors.go`, `auth_service.go` `NewOAuthSession` | 6 | 핵심 | [스펙](capabilities/oauth-login.md) · draft | 코드 확인(callback 단계 로그 흐름) / 토큰 교환·extractor 본문 추론 |
| 8 | OIDC provider: authorize·동의 | `/authorize` 요청 검증 → prompt 처리 → 로그인 UI 리다이렉트 → 동의 확인·저장 → code 발급(`authorize-complete`) | `controller/oidc_controller.go` `authorize`·`skipConsent`·`authorizeComplete`, `service/oidc_service.go` `ValidateAuthorizeParams`·`CreateCode`·`UpsertOIDCConsent` | 6, 9(client 설정) | 핵심 | [스펙](capabilities/oidc-authorize-consent.md) · draft | 코드 확인(`authorize`·`skipConsent` 흐름) / 서비스 본문 추론 |
| 9 | OIDC provider: token·userinfo | `/token`(authorization_code + PKCE, refresh_token), ID token·access token 생성, userinfo, 세션·code 재사용 방지, 정리 루틴 | `controller/oidc_controller.go` `Token`·`Userinfo`, `service/oidc_service.go` `generateIDToken`·`GenerateAccessToken`·`RefreshAccessToken`·`ValidatePKCE` | 8, 10 | 핵심 | [스펙](capabilities/oidc-token-userinfo.md) · draft | 코드 확인(`Token` grant 분기) / 토큰 생성 본문 추론 |
| 10 | 저장소 (공유 계약 후보) | SQLite·Postgres·memory store, 마이그레이션(sqlite 11·postgres 3), 세션·OIDC 테이블 | `internal/repository/`, `bootstrap/db_bootstrap.go` `SetupStore`, `internal/assets/migrations/` | 없음 | 핵심 | [스펙](capabilities/storage.md) · draft | 추론(파일 목록·`SetupStore` 시그니처) |
| 11 | Discovery·JWKS·webfinger | `/.well-known/openid-configuration`, `jwks.json`, `webfinger` | `controller/well_known_controller.go`, `oidc_service.go` `GetJWK` | 9 | 핵심 | [스펙](capabilities/oidc-discovery.md) · draft | 추론(라우트 확인, 본문 미확인) |
| 12 | Tailscale 신원 | 요청 IP → Tailscale API whois → 컨텍스트 / 세션. 설정 시에만 활성 | `service/tailscale_service.go` `Whois`, `user_controller.go` `tailscaleHandler`, `context_middleware.go` `tailscaleWhois` | 6 | 핵심 | [스펙](capabilities/tailscale-identity.md) · draft | 코드 확인(middleware 호출) / 서비스 본문 추론 |
| 13 | 관리 CLI | `user create·verify`, `totp generate`, `oidc create-client`(클라이언트 설정 생성), `healthcheck`, `config`, `version` | `cmd/tinyauth/tinyauth.go`(서브커맨드 등록), `create_user.go`, `verify_user.go`, `generate_totp.go`, `create_oidc_client.go` | 5, 8 | 부속 | `capabilities/cli.md` · 미작성 | 코드 확인(등록) / 명령 본문 미확인 |
| 14 | 운영 보조 | `/healthz`, `/resources/*`, UI 정적 서빙 middleware, 요청·audit 로깅, 문서·sqlc 코드 생성기(`gen/`) | `controller/health_controller.go`, `resources_controller.go`, `middleware/ui_middleware.go`, `zerolog_middleware.go`, `utils/logger/`, `gen/` | 없음 | 부속 | `capabilities/ops-support.md` · 미작성 | 추론(파일·라우트 확인) |

**공유 계약** (여러 기능이 실제로 같이 쓰는 데이터·프로토콜)

| 계약 | 쓰는 기능 | 진입점·처음 읽을 코드 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|
| UserContext (사용자 컨텍스트: local·LDAP·OAuth·Tailscale 구분) | 2, 5, 6, 7, 8, 12 | `internal/model/context.go`, `users.go` | 미작성 | 추론(proxy_controller 사용 확인) |
| App ACL 모델과 ACLContext·Effect | 2, 3, 4 | `internal/model/config.go`(App), `service/policy_engine.go` | 미작성 | 추론 |
| 설정 모델·RuntimeConfig (쿠키 도메인, AppURL 등) | 1~12 | `internal/model/config.go`, `runtime.go` | 미작성 | 추론 |
| 로그인 시도 캐시(잠금) | 5 | `service/auth_service.go` `WithLoginAttempt`, `RecordLoginAttempt` | 미작성 | 추론 |

**대조한 범위와 미탐색 영역**
- 대조: 백엔드 Go만(프론트엔드 제외, 사용자 요청). 등록된 HTTP 라우트 전부(`grep`: context·health·oauth·oidc·proxy·resources·well-known·user), 서비스·middleware·bootstrap 함수 시그니처 전부, CLI 서브커맨드 등록, README·AGENTS.md 기능 설명.
- 본문을 읽은 곳: `proxy_controller.go` 1~330줄, `user_controller.go` `loginHandler` 앞부분, `context_middleware.go` `Middleware`, `access_controls_service.go` `getACLs`, `auth_service.go` `CreateSession`, `service_bootstrap.go`, `oidc_controller.go`·`oauth_controller.go`는 흐름 로그·분기만 grep. 나머지 서비스 본문(oidc·ldap·docker·kubernetes·tailscale 등)은 시그니처만 봤다.
- 문서와 구현의 차이: README는 "OpenID Certified"와 LDAP·OAuth·ACL을 주장하며 구현 위치는 각각 8~9·5·7·3행에서 확인했다. Basic OP 인증 범위는 미확인.
- 미탐색: 프론트엔드 전체, 테스트(8,409줄), `getProxyContext`의 proxy 종류별 분기, Envoy 경로(`/api/auth/envoy`), TOTP 검증 로직, repository 생성 코드, e2e.
- 분할은 제안이다: 8·9·11은 OIDC를 3행으로 나눈 것이고 `oidc_service.go`(1,119줄) 때문에 합칠지는 4장에서 판단한다.

---

## 3. 핵심 아키텍처 feature map (archify Diagrams)

archify로 도출한 주요 구조도(필수)와 대표 실행 흐름 다이어그램(선택)입니다.

| 다이어그램 | 원본 JSON | 시각화 HTML | 설명 |
|---|---|---|---|
| 전체 모듈 구조도 | 미작성 | 미작성 | 2장 5번에서 작성 |

### 그림 해설
그림을 열지 않고 이 글만 읽어도 구조와 흐름이 이해되도록 쓴다. 각 설명에 `파일:심볼`과 검증 수준을 붙인다.

**읽는 순서**
1. <처음 볼 영역 또는 진입점>
2. <그다음 따라갈 경로>

**구조도: 모듈별 역할**
| 모듈 | 맡은 일 | 주고받는 것 | 근거 (`파일:심볼`) | 검증 수준 |
|---|---|---|---|---|
| <모듈 A> | <역할과 경계> | <입력·출력, 호출 대상> | `<path>` `<symbol>` | 코드 확인 |

**실행 흐름: <대표 동작 이름>** (흐름도를 그렸을 때)
1. <단계> — 입력 `<...>` → 처리 `<...>` → 출력 `<...>` (`파일:심볼`)
2. <단계> — ...

**미확인 영역**
- <그림에 넣지 않았거나 코드로 확인하지 못한 부분>

---

## 4. 질문 (Questions)

사용자 질문의 답입니다. 확정된 동작은 기능 스펙에 반영하고 여기서는 결론만 적습니다.

- [Q1: <질문 제목>](./questions/q1-<topic>.md) - *간단한 한 줄 결론 요약*
- [Q2: <질문 제목>](./questions/q2-<topic>.md) - *간단한 한 줄 결론 요약*

---

## 5. 다음 작업 및 연계 링크

- **다음 세션 계획**: [next.md](./next.md)
- **기능 스펙**: 2절 feature map의 "스펙·상태" 칸
