---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
sources:
  - internal/controller/oauth_controller.go
  - internal/service/oauth_service.go
  - internal/service/oauth_broker_service.go
  - internal/service/oauth_presets.go
  - internal/service/oauth_extractors.go
  - internal/service/auth_service.go
  - internal/service/simple_req.go
  - internal/model/config.go
  - pkg/cache/cache_store.go
depends:
  - session-context.md
  - acl-policy.md
status: draft
---

# OAuth 로그인

> 외부 OAuth provider 인증과 userinfo를 검증해 로컬 session을 발급하고 원래 흐름으로 돌려보낸다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. URL endpoint가 provider와 callback 파라미터를 받아 pending session과 state·PKCE verifier를 만든다.
2. authorization URL과 pending session cookie를 반환한다.
3. callback이 cookie와 state를 확인하고 code를 token으로 교환한 뒤 userinfo를 가져온다.
4. provider 일치와 email 및 whitelist를 확인한다.
5. session cookie를 발급하고 OIDC authorize, continue 또는 app URL로 307 redirect한다.

### 1.2 범위·통합 지점
- 제공: provider broker, 외부 인증 요청, callback, userinfo와 whitelist.
- 제외: 일반 session 저장·쿠키는 선행 session 스펙; OIDC authorize 자체는 별도 기능.
- 외부 의존: OAuth provider의 authorize/token/userinfo endpoint, `golang.org/x/oauth2`, callback URL·runtime provider 설정, 일반 session 저장소. 외부 provider 응답은 실행 검증하지 않았다.
- 소유 상태: 최대 256개 pending session의 메모리 cache(state, verifier, token, provider, callback 파라미터). 성공·실패 callback에서 읽은 pending 항목은 defer로 삭제된다.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| `GET /api/oauth/url/:provider` | query `login_for`, `oidc_ticket`, `oidc_scope`, `oidc_name`, `redirect_uri`; JSON `{status,message,url}` | 성공 200, URI/query bind 실패 400, session/URL 실패 500. 비 OIDC의 안전하지 않은 redirect URI는 빈 값으로 교체. |
| `GET /api/oauth/callback/:provider` | cookie, query `state`, `code` | URI bind 실패 400; 나머지 오류는 307 redirect. callback 진입에 cookie가 있으면 즉시 cookie 삭제. |
| pending | UUID key, state·verifier 랜덤, token optional, callback 파라미터 | cache TTL 10분, 구조체 `ExpiresAt`은 생성 시 1시간 후, cookie MaxAge 1시간. cache 조회가 실제 유효성 경계다. 가득 차면 만료 항목 우선, 없으면 가장 이른 만료 항목 축출. |
| provider 설정 | `oauth.providers` map 및 runtime provider map | google·github 이름은 preset, 나머지는 custom; 필드와 claim override는 C-01. 목록 출력은 이름 정렬. |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | URL 요청 | 미등록 provider 또는 UUID 생성 실패는 500. OAuth session 생성 후 state와 S256 PKCE challenge를 넣은 online authorization URL을 만들고 HttpOnly cookie를 설정한다. cookie domain은 subdomains 설정 시 runtime cookie domain, 아니면 빈 값; secure는 `auth.secureCookie`. | 코드 확인 |
| R-02 | redirect 검사 | `login_for=oidc`는 여기서 redirect 검사하지 않는다. 그 외에는 C-02의 validator 분기를 따른다. | 코드 확인 |
| R-03 | callback | cookie 부재·pending 조회 실패·state 불일치·token 교환 실패·userinfo 실패 또는 email 빈 값·provider 불일치는 `/error`로 307. pending 조회 성공 후에는 모든 종료 경로에서 해당 pending session 삭제. provider 비교는 token/userinfo 뒤에 수행한다. | 코드 확인 |
| R-04 | provider 요청 | custom과 preset 설정, claim 매핑, GitHub의 verified email 선택은 C-03. HTTP client timeout 30초, TLS 최소 1.2, insecure 설정이면 인증서 검증 생략. `forceVerified`이고 email_verified가 false면 실패. | 코드 확인 |
| R-05 | email whitelist | provider별 비어 있지 않은 목록이 global 목록을 대체. 쉼표로 합쳐 ACL filter로 검사; 빈 목록은 abstain→기본 policy, 잘못된 filter 또는 불일치는 deny. deny는 `/unauthorized?username=<email>`로 307. | 코드 확인 |
| R-06 | session 및 redirect | username/name fallback은 C-04. session에 provider ID, OAuth display name·sub와 groups 문자열을 저장. session 실패는 `/error`; 성공 후 OIDC 요청이면 `/oidc/authorize`에 callback 파라미터, redirect URI가 있으면 `/continue`에 URI와 `login_for=app`, 아니면 AppURL로 307. session 발급 후 query 인코딩 오류가 생겨도 이미 설정된 cookie는 남는다. | 코드 확인 |

- 미결정: 없음.
- 확인 한계: 외부 provider와 OAuth library의 네트워크 교환 및 runtime 설정 로딩을 실행하지 않았다. 선행 스펙들은 draft다.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `internal/model/config.go:194-199,262-286` | 설정 필드 | R-04, R-05 |
| C-02 | `internal/controller/oauth_controller.go:284-340`; `pkg/validators/domain_validator.go:1-184` | redirect 안전 검사 | R-02 |
| C-03 | `internal/service/oauth_presets.go:10-25`; `internal/service/oauth_service.go:25-54,76-122`; `internal/service/oauth_extractors.go:12-80`; `internal/service/simple_req.go:11-48` | preset, claim 매핑, userinfo GET·오류 | R-04 |
| C-04 | `internal/controller/oauth_controller.go:342-396`; `internal/utils/string_utils.go:7-30` | username/name fallback, groups 문자열 변환 | R-06 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 미등록 provider URL 요청 | 500; cookie 발급 없음 |
| T-02 | R-03 | 유효 pending cookie, state 불일치 | cookie 삭제, pending 삭제, `/error` 307 |
| T-03 | R-04 | GitHub 이메일 두 개 중 첫 것은 unverified, 둘째 verified | 둘째 사용; verified가 하나도 없으면 오류 |
| T-04 | R-05 | provider whitelist 비어 있고 global whitelist 비어 있음, policy deny | abstain이 deny로 변환, unauthorized redirect |
| T-05 | R-06 | 정상 로그인, OIDC도 redirect URI도 없음 | session cookie 설정, AppURL 307 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01, T-01 | `internal/controller/oauth_controller.go:51-120,288-293`; `internal/service/auth_service.go:531-568`; `internal/service/oauth_service.go:69-81`; `pkg/cache/cache_store.go:132-175,208-235` | 생성·TTL·축출 확인 |
| R-02 | C-02; `internal/controller/oauth_controller.go:71-89` | URL 분기 확인 |
| R-03, T-02 | `internal/controller/oauth_controller.go:122-203`; `internal/service/auth_service.go:570-637` | 실패 순서와 defer 확인 |
| R-04, T-03 | C-01, C-03; `internal/service/oauth_broker_service.go:32-77` | preset·extractor 확인 |
| R-05, T-04 | `internal/service/auth_service.go:341-359`; `internal/controller/oauth_controller.go:205-221`; `internal/utils/security_utils.go:85-108`; `internal/service/policy_engine.go:88-97` | filter·effect 확인 |
| R-06, T-05 | `internal/controller/oauth_controller.go:223-282`; C-04 | 저장 필드와 redirect 확인 |

### 2.4 검토 기록
- 방식: 독립 읽기 전용 원본 대조.
- 대조한 R-ID: R-01~R-06의 고위험 분기. 대조 범위에서 불일치 없음.
- 대조하지 않은 범위: 외부 provider·OAuth library 네트워크 실행 및 전체 전수 검토.
- 재구현: 미수행. 선행 스펙들이 draft이므로 draft 유지.
