---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
sources:
  - internal/service/auth_service.go
  - internal/middleware/context_middleware.go
  - internal/model/context.go
  - internal/controller/context_controller.go
  - internal/controller/user_controller.go
  - internal/model/config.go
depends: [storage.md]
status: draft
---

# 세션과 요청 컨텍스트

> 저장된 세션과 요청 자격 증명을 사용자 컨텍스트로 해석하고 세션 cookie의 수명을 관리한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. 인증 호출자가 사용자 정보로 세션 생성을 요청한다.
2. UUID와 만료 시각을 저장하고 cookie를 반환한다.
3. 요청 middleware는 제외 경로를 건너뛰고 cookie를 우선 해석한다.
4. cookie가 실패하면 Basic header를 시도하고, header가 없을 때 Tailscale whois를 시도한다.
5. 성공한 컨텍스트를 요청에 붙이고 필요하면 cookie를 갱신한다.
6. 사용자 컨텍스트 API는 인증 상태를 응답하고 logout은 세션 삭제를 요청한다.

### 1.2 범위·통합 지점
- 제공: 세션 저장·조회·갱신·삭제, cookie 및 요청별 UserContext, context API와 logout.
- 제외: 비밀번호·TOTP 검증은 [local-ldap-login](local-ldap-login.md), 외부 OAuth 및 Tailscale 서비스 구현은 해당 기능. 저장소 구현은 선행 계약.
- 의존: session CRUD 저장소, 설정·시계·UUID 생성기, local 사용자·LDAP·OAuth broker 및 선택적 Tailscale 서비스. 실패 시 middleware는 일반적으로 인증 없이 다음 handler로 진행한다.
- 상태: DB 세션과 client cookie, 요청 수명의 컨텍스트, LDAP group cache.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| CreateSession | username, name, email, provider, totpPending, OAuth groups/name/sub → cookie 또는 error | UUID, 생성·만료 Unix 초를 저장. 일반 만료 기본 86400초, pending 3600초 |
| UserContext | authenticated bool, provider, authTime 초, local/OAuth/LDAP/Tailscale 하위 정보 | session 생성시각이 authTime. pending은 local이고 authenticated=false. OAuth groups는 저장 문자열을 쉼표로 나눈다 |
| GET `/api/context/user` | context → JSON | HTTP 200. context가 없거나 유효하지 않으면 본문 status 401, authenticated false; 있으면 status 200 및 auth, oauth, totp, tailscale 필드(C-04) |
| GET `/api/context/app` | 설정 → JSON | providers, autoRedirect, UI와 app 설정을 반환(C-04) |
| POST `/api/user/logout` | session cookie | cookie 없으면 성공; 있으면 삭제 cookie 반환. 응답은 status/message JSON |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 세션 생성 | pending 3600초, 그 외 SessionExpiry 초. 저장 실패면 cookie를 반환하지 않는다. Tailscale 서비스 미설정인데 provider가 tailscale이면 실패 | 코드 확인 |
| R-02 | cookie | 이름은 runtime 설정, path `/`, HttpOnly, SameSite=Lax, Secure는 설정, subdomains 활성 시에만 runtime CookieDomain 사용. 삭제 cookie는 빈 값, MaxAge=-1 | 코드 확인 |
| R-03 | 조회 | 현재 Unix 초가 expiry보다 크거나, max lifetime이 0이 아니고 createdAt도 0이 아닌 상태에서 경과가 max lifetime보다 크면 삭제 후 오류. 삭제 실패도 오류 | 코드 확인 |
| R-04 | 갱신 | 잔여 시간이 threshold 이하일 때 기존 expiry에 threshold를 더한다. threshold는 설정 SessionExpiry가 3600 이하이면 그 절반(정수 나눗셈), 아니면 3600초. 업데이트 실패는 오류. pending은 middleware에서 갱신하지 않는다 | 코드 확인 |
| R-05 | middleware | C-01의 method+path prefix는 제외. cookie 성공이 먼저이고 실패 시 Basic을 시도. `x-tinyauth-authorization` 우선, 없으면 `Authorization`. header가 존재하지만 잘못되거나 인증 실패하면 Tailscale로 넘어가지 않는다 | 코드 확인 |
| R-06 | cookie context | pending local은 사용자 재조회·갱신 없이 반환. 일반 local은 현재 사용자 Attributes만 갱신하고 세션의 BaseContext 이름·email은 유지한다. LDAP는 재검색과 group 조회, OAuth는 provider 존재와 email whitelist, Tailscale은 IP whois 및 이메일 일치를 확인한다. 오류면 cookie 인증 실패; whitelist 실패는 삭제도 요청 | 코드 확인 |
| R-07 | Basic auth | 로그인 잠금·검색·비밀번호 확인을 거치며 local TOTP 설정 사용자는 거부한다. 성공 시 local 또는 LDAP authenticated context; LDAP 그룹 조회 전에 성공 기록을 초기화하므로 그룹 조회 실패로 인증을 거부해도 초기화는 남는다. 잠금은 helper가 nil context와 lock headers를 오류 없이 반환하므로 middleware는 headers와 nil context를 설정하고 종료한다 | 코드 확인 |
| R-08 | Tailscale fallback | header가 없고 서비스가 설정된 경우 whois 결과를 authenticated=false 컨텍스트로 넣는다. 실패 또는 결과 없음은 컨텍스트 없이 진행한다. username 변환은 C-02 | 코드 확인 |
| R-09 | logout | cookie 부재는 200. 삭제 DB 오류는 기록만 하고 삭제 cookie와 성공을 반환한다 | 코드 확인 |

- 미결정: 없음.
- 확인 한계: 실제 DB·LDAP·Tailscale 및 HTTP 실행은 하지 않았다. 선행 storage 스펙은 draft 작성 중이다.

LDAP 사용자 bind와 service rebind는 각각 연결 mutex를 잡지만 두 호출 전체가 하나의 임계 구간은 아니다. 그 사이에 다른 검색이나 bind가 실행될 수 있다 (R-07).

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `internal/middleware/context_middleware.go:23-39,356-363` `contextSkipPathsPrefix`, `isIgnorePath` | 제외 prefix 목록과 매칭 | R-05 |
| C-02 | `internal/middleware/context_middleware.go:365-395` `tailscaleWhois` | whois 변환 및 username 구성 | R-08 |
| C-03 | `internal/model/context.go:15-63,89-168,170-254` | 컨텍스트 필드·세션 변환·getter | R-06, R-07, R-08 |
| C-04 | `internal/controller/context_controller.go:15-75,111-173` | context 응답 필드 및 분기 | R-05 |
| C-05 | `internal/utils/security_utils.go:121-127` `ParseBasicAuth` | Basic header 파싱 | R-05 |

### 1.6 수락 사례
출처: 모두 구현에서 도출.
| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01, R-04, R-06 | pending 세션 생성 후 유효 cookie로 요청 | 만료 3600초; 미인증 pending context, 갱신 없음 |
| T-02 | R-03 | expiry보다 현재 초가 1 큰 세션 조회 | 저장소 삭제 호출 후 만료 오류 |
| T-03 | R-04 | SessionExpiry=7200, 잔여 3600초인 유효 세션 | expiry에 3600초 추가, 갱신 cookie 반환 |
| T-04 | R-05, R-08 | cookie 없고 잘못된 Authorization, 유효한 Tailscale IP | Tailscale 조회 없이 다음 handler |
| T-05 | R-07 | Basic 사용자 잠금 상태 | lock headers 설정, nil context; 이후 NewFromGin은 유효하지 않은 context 오류 |
| T-06 | R-09 | logout 시 DB 삭제 오류 | 삭제 cookie 및 HTTP 200 성공 |

## 2부. 근거
### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@SHA) | 확인 방법·한계 |
|---|---|---|
| R-01, R-02, T-01 | `internal/service/auth_service.go:362-413,673-678` | 생성과 domain 분기 확인 |
| R-03, T-02 | `internal/service/auth_service.go:490-520` | 비교 연산과 삭제 오류 확인 |
| R-04, T-03 | `internal/service/auth_service.go:416-466`, `internal/middleware/context_middleware.go:164-167,244-250` | 호출 순서 확인 |
| R-05, T-04 | C-01, C-05, `internal/middleware/context_middleware.go:72-149`; C-04 | 분기 확인 |
| R-06 | C-03, `internal/middleware/context_middleware.go:151-250`, `internal/service/auth_service.go:242-267` | LDAP cache 및 provider 재검증 확인 |
| R-07, T-05 | `internal/middleware/context_middleware.go:104-127,255-354`, `internal/service/auth_service.go:204-220`, `internal/service/ldap_service.go:275-288`, C-03 | 잠금 시 nil 전달, 성공 기록 후 그룹 조회와 별도 bind 잠금 확인 |
| R-08 | C-02, `internal/middleware/context_middleware.go:130-145` | fallback 분기 확인 |
| R-09, T-06 | `internal/controller/user_controller.go:241-288`, `internal/service/auth_service.go:470-487` | 삭제 오류 삼킴 확인 |

### 2.4 검토 기록
- 방식: 독립 검토(읽기 전용 원본 대조) 후 수정.
- 대조한 R-ID: R-03~R-09. R-06의 local BaseContext 유지와 R-07의 성공 기록 초기화·LDAP bind 잠금 경계를 보완했다.
- 대조하지 않은 R-ID: R-01, R-02.
- 재구현: 미수행.
