---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
sources:
  - internal/controller/oidc_controller.go
  - internal/service/oidc_service.go
  - internal/model/config.go
  - internal/utils/security_utils.go
depends: [oidc-authorize-consent.md, storage.md]
status: draft
---

# OIDC token과 userinfo

> authorization code 또는 refresh token을 교환하고 access token으로 범위에 맞는 사용자 정보를 제공한다.

## 1부. 동작 설명
### 1.1 한눈에 보는 흐름
1. client가 `/api/oidc/token`에 grant와 client credentials를 제출한다.
2. grant 및 client secret을 확인한다.
3. authorization code를 일회 소비하고 redirect URI와 PKCE를 검증하거나 refresh token을 확인한다.
4. ID token과 새 access·refresh token을 만들고 hash와 userinfo를 저장한다.
5. userinfo 요청의 bearer access token을 조회하고 scope에 맞는 claim을 반환한다.
6. 정리 작업은 만료된 OIDC 세션을 주기적으로 삭제한다.

### 1.2 범위·통합 지점
- 제공: token endpoint, token rotation, userinfo, code 재사용 탐지 및 세션 정리.
- 제외: authorize·동의 및 최초 code 생성은 선행 스펙, key 설정·discovery는 oidc-discovery.
- 의존: client 설정, RSA 키, 시계, session 저장소 및 authorize code cache. 저장된 userinfo는 발급 시점 snapshot이다.
- 상태: DB OIDC session의 access/refresh hash·만료·scope·userinfo, 프로세스 used-code cache. code와 used-code cache는 각각 최대 256개이며 TTL 전에 용량에 따라 축출될 수 있다.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| POST `/api/oidc/token` | form `grant_type`, `code`, `redirect_uri`, `refresh_token`, `client_id`, `client_secret`, `code_verifier` | grant는 `authorization_code` 또는 `refresh_token`. 성공 JSON의 필드는 C-01; no-store/no-cache |
| GET/POST `/api/oidc/userinfo` | Authorization Bearer 또는 POST form `access_token` | header가 있으면 우선. 성공 JSON은 scope별 필터(C-04) |
| token | 임의 32자 access·refresh, RS256 ID token | 기본 access/ID 수명 SessionExpiry=86400초, refresh 수명 두 배. DB에는 token SHA-256 hex hash만 저장 |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | token request | 서비스 없음 500 server_error, 바인딩 또는 grant 오류 400. form의 ID·secret 중 하나라도 비면 Basic credentials로 둘 다 대체; Basic 부재 시 400 invalid_client와 WWW-Authenticate. 미등록 client 또는 secret 불일치도 400 invalid_client | 코드 확인 |
| R-02 | code grant | hash로 client에 속한 code를 cache에서 원자적으로 꺼내 삭제. 없으면 400 invalid_grant; used cache에 있으면 해당 subject의 DB session 삭제도 시도. 찾은 code는 redirect URI와 PKCE 확인 전에 used cache에 2분 기록되므로 이 검증 실패도 code를 소비한다 | 코드 확인 |
| R-03 | PKCE | challenge가 비어 있으면 통과. 있으면 verifier의 SHA-256 base64url 무패딩 값을 저장 challenge와 constant-time 비교. URI 불일치·PKCE 실패는 400 invalid_grant | 코드 확인 |
| R-04 | 신규 발급 | 새 ID·access·refresh token과 expiry·scope·userinfo snapshot을 생성하고 DB 저장 성공 시에만 반환. 생성·저장 실패는 400 server_error. ID token은 RS256이며 C-02의 claim과 header 사용 | 코드 확인 |
| R-05 | refresh | hash로 세션 조회, 만료 또는 client 불일치는 400 invalid_grant. 조회 결과 없음은 service의 ErrTokenNotFound이나 controller는 이를 server_error로 매핑한다. 성공 시 access·refresh를 모두 교체하고 만료를 현재부터 다시 계산하며 ID token의 auth_time은 생략한다. 저장 실패는 400 server_error | 코드 확인 |
| R-06 | userinfo | Authorization은 대소문자 무관 bearer만; 없으면 POST form content type에서 access_token을 받는다. 형식 오류는 401 invalid_request(POST content type 오류는 400). token 없음은 401 invalid_grant, 만료를 포함한 다른 조회 오류는 401 server_error. `openid` scope가 없으면 401 invalid_scope | 코드 확인 |
| R-07 | claim | sub와 updated_at은 항상 포함. profile/email/groups/phone/address 별로 C-04에 따라 필터하며 email이 비지 않으면 email_verified=true, phone도 유사하게 표시. ID token은 이 중 일부만 싣는다(C-02) | 코드 확인 |
| R-08 | 만료·정리 | access expiry가 현재 초보다 작으면 오류. refresh도 만료됐다면 subject 기준 삭제를 시도한다. 30분마다 양쪽 만료 기준을 현재 시각으로 삭제 요청하며 실패는 로그만 기록 | 코드 확인 |

- 미결정: 없음.
- 확인 한계: 실제 client·DB 및 암호 서명 실행은 하지 않았다. 저장소별 삭제 조건은 선행 storage 스펙에 따른다.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `internal/service/oidc_service.go:74-146` | token·userinfo·요청 JSON 필드 | R-04, R-07 |
| C-02 | `internal/service/oidc_service.go:552-620,867-885` | RS256 ID token claims·header 및 kid 구성 | R-04, R-07 |
| C-03 | `internal/service/oidc_service.go:517-550,888-902,916-931` | code 소비, PKCE 및 재사용 cache | R-02, R-03 |
| C-04 | `internal/service/oidc_service.go:480-515,772-821` | 사용자 snapshot 및 scope별 claim | R-07 |
| C-05 | `internal/service/oidc_service.go:622-743,823-827` | 발급·rotation·hash와 저장 필드 | R-04, R-05 |

### 1.6 수락 사례
출처: 모두 구현에서 도출.
| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-02, R-03 | 유효 code에 잘못된 redirect URI 제출 후 재시도 | 첫 요청 400; code 소비, 두 번째도 400이고 subject session 삭제 시도 |
| T-02 | R-05 | 존재하지 않는 refresh token | 400 server_error |
| T-03 | R-05 | 유효 refresh | 두 token 회전, 새 ID token에 auth_time 없음 |
| T-04 | R-06 | 만료 access token, 유효 refresh | userinfo 401 server_error |
| T-05 | R-07 | openid email scope와 비어 있지 않은 email | userinfo에 email 및 email_verified=true, profile 필드 제외 |

## 2부. 근거
### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@SHA) | 확인 방법·한계 |
|---|---|---|
| R-01 | `internal/controller/oidc_controller.go:492-565`, `internal/service/oidc_service.go:517-523` | 입력·credential 순서 확인 |
| R-02, R-03, T-01 | `internal/controller/oidc_controller.go:570-620`, C-03 | 소비·검증·재사용 순서 확인 |
| R-04 | C-01, C-02, C-05, `internal/controller/oidc_controller.go:621-632`, `internal/model/config.go:46` | 발급과 실패 매핑 확인 |
| R-05, T-02, T-03 | C-05, `internal/controller/oidc_controller.go:634-656` | not found 매핑과 rotation 확인 |
| R-06, T-04 | `internal/controller/oidc_controller.go:665-760`, `internal/service/oidc_service.go:745-770` | 오류 매핑 확인 |
| R-07, T-05 | C-01, C-02, C-04 | scope·ID token 필드 대조 |
| R-08 | `internal/service/oidc_service.go:745-770,837-865` | 만료 비교 및 cleanup 호출 확인 |
| R-02 | `internal/service/oidc_service.go:364-371`; `pkg/cache/cache_store.go:132-135,208-234` | cache 용량 및 축출 확인 |

### 2.4 검토 기록

- 방식: 독립 교차 검토(읽기 전용), 주요 보안·상태·실패 분기 대조.
- 대조한 R-ID: R-01~R-08 일치. cache 용량과 축출 경계를 보완했다.
- 대조하지 않은 R-ID: 없음. 실제 client·DB 및 암호 서명 실행은 하지 않았다.
- 재구현: 미수행.
