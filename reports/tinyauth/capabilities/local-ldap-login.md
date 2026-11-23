---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
sources:
  - internal/controller/user_controller.go
  - internal/service/auth_service.go
  - internal/service/ldap_service.go
  - internal/model/config.go
  - internal/utils/user_utils.go
  - internal/utils/string_utils.go
depends: [session-context.md]
status: draft
---

# 로컬·LDAP 로그인과 TOTP

> username과 password를 local 또는 LDAP에서 검증하고 필요한 경우 TOTP를 거쳐 세션을 발급한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. `/api/user/login`이 JSON username과 password를 받는다.
2. username별 잠금 안에서 local을 먼저 검색하고 없으면 LDAP를 검색한다.
3. 잠금 여부와 password를 확인하고 실패를 기록한다.
4. local 사용자가 TOTP secret을 가지면 pending 세션을 발급한다.
5. pending 사용자가 `/api/user/totp`로 code를 제출하면 잠금과 code를 검증한다.
6. 최종 세션을 생성하고 cookie와 성공 응답을 반환한다.

### 1.2 범위·통합 지점
- 제공: local bcrypt 및 LDAP bind 기반 로그인, username별 잠금, local TOTP 단계.
- 제외: 사용자 생성·설정 로딩, 세션 저장·cookie 수명은 선행 스펙, LDAP group의 요청별 사용은 선행 스펙.
- 의존: runtime local 사용자 목록, bcrypt, LDAP 서버·service bind, TOTP 라이브러리 및 시계, session CRUD.
- 상태: 프로세스 내 username별 실패 횟수·잠금 cache, DB의 pending 및 최종 세션. 성공적인 TOTP는 기존 pending 삭제를 시도하고 새 세션을 만든다.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| POST `/api/user/login` | JSON `{username: string, password: string}` | 바인딩 실패 400. 응답은 status/message; pending이면 `totpPending: true`와 cookie |
| POST `/api/user/totp` | JSON `{code: string}` | pending local context 필요. 응답은 status/message 및 성공 시 새 cookie |
| 로그인 잠금 설정 | `auth.loginMaxRetries` 정수 기본 3, `auth.loginTimeout` 초 기본 300 | 둘 다 양수일 때만 활성. key는 입력 username이며 Basic auth와 공유 |
| LDAP 검색 | `LDAP.BaseDN`, `LDAP.SearchFilter` | username을 LDAP filter escaping하고 첫 `%s`에 치환; subtree 검색 후 정확히 한 entry의 DN, mail, cn 사용 |
| 사용자 이름·email | local 속성 또는 LDAP cn/mail | 비어 있으면 username의 capitalize와 CookieDomain으로 만든 email을 사용(C-03) |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 검색 | local username 정확 일치가 LDAP보다 우선. LDAP 결과 0 또는 2개 이상은 사용자 없음. 사용자 없음은 dummy bcrypt 후 401이며 실패 횟수는 기록하지 않는다; 다른 검색 오류는 500 | 코드 확인 |
| R-02 | 암호 검증 | local은 bcrypt hash 비교; LDAP는 검색 DN으로 bind 후 성공·실패 모두 service account 재bind를 시도한다. bind 또는 재bind 오류는 login에서 401 및 실패 횟수 기록 | 코드 확인 |
| R-03 | lock | login은 검색 후 lock 확인. 활성 시 username별 keyed lock 안에서 횟수를 갱신한다. password 검사 후 lock을 놓으며, TOTP 불필요 시 세션 생성 후 별도로 lock을 잡아 성공 기록을 초기화한다. 실패가 최대 횟수 이상이면 현재 시각 + timeout까지 잠금, cache TTL은 timeout초로 재설정. 성공은 횟수와 lock을 지운 항목으로 재설정한다. 잠긴 요청은 429와 `x-tinyauth-lock-locked: true`, `x-tinyauth-lock-reset` RFC3339를 반환 | 코드 확인 |
| R-04 | password 성공, local TOTP secret 비어 있지 않음 | local pending 세션 생성 후 200 `TOTP required`, `totpPending: true`; 이 단계에서는 성공 시도 기록을 지우지 않는다. 세션 생성 실패는 500 | 코드 확인 |
| R-05 | password 성공, TOTP 불필요 | local 또는 LDAP provider 세션 생성 후 cookie와 200 `Login successful`, 성공 기록. 세션 생성 실패는 500이며 성공 기록은 하지 않는다 | 코드 확인 |
| R-06 | TOTP | context 누락 또는 pending 아님, local 사용자 누락, code 검증 실패는 401; context 타입 오류는 500. 실패 code만 실패 횟수에 기록. 잠긴 경우 429 및 lock headers | 코드 확인 |
| R-07 | TOTP 성공 | pending cookie가 있으면 DB 삭제 시도하고 삭제 실패도 계속한다. 성공 기록을 먼저 지운 다음 새 local 세션 생성. 생성 실패는 500이며 이전 세션 삭제·성공 기록은 되돌리지 않는다 | 코드 확인 |
| R-08 | LDAP 연결 | address가 비면 비활성. 설정된 주소를 그대로 DialURL에 넘기고 TLS 설정 또는 client certificate 설정을 제공한 후 service bind한다. STARTTLS는 구현되지 않았으므로 `ldap://`에서 TLS가 보장되지 않는다. 검색과 개별 bind는 공유 연결 mutex로 보호하지만 사용자 bind부터 service rebind까지 전체를 잠그지는 않는다. 최초 connect 실패 시 재연결을 시도하나 재연결 성공 여부와 관계없이 생성자는 오류를 반환한다. 구체 연결과 bind 선택은 C-04 | 코드 확인 |

- 미결정: 없음.
- 확인 한계: 실제 LDAP 서버·TOTP 라이브러리·HTTP 실행은 하지 않았다. TOTP 알고리즘의 세부 기본값은 고정된 외부 라이브러리에 위임된다.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `internal/service/auth_service.go:270-337` | 잠금 시각·횟수·TTL 및 keyed lock | R-03 |
| C-02 | `internal/service/ldap_service.go:166-197,262-288` | 검색 filter·결과 개수·bind | R-01, R-02 |
| C-03 | `internal/utils/string_utils.go:7-17`, `internal/utils/user_utils.go:76-84` | fallback 이름·email 생성 | R-04, R-05, R-07 |
| C-04 | `internal/service/ldap_service.go:52-96,125-164,262-288` | 연결·인증 방식, 개별 bind 잠금 및 초기 오류 | R-08 |

### 1.6 수락 사례
출처: 모두 구현에서 도출.
| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 같은 username이 local과 LDAP에 존재 | local password만 확인 |
| T-02 | R-01 | LDAP 검색 결과 두 건 | dummy bcrypt 후 401, 실패 횟수 추가 없음 |
| T-03 | R-02, R-03 | 기본 설정에서 잘못된 password 세 번 | 세 번째는 401, 다음 요청은 잠금 중이면 429와 reset header |
| T-04 | R-04, R-06 | local password 성공, TOTP secret 존재, 잘못된 code | pending cookie와 200 이후 401; 실패 기록 추가 |
| T-05 | R-07 | 유효 code, pending 삭제 성공, 새 세션 생성 실패 | 500; pending 삭제와 성공 기록 초기화는 유지 |
| T-06 | R-02 | LDAP 사용자 bind 성공, service rebind 실패 | 401 및 실패 횟수 추가 |

## 2부. 근거
### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@SHA) | 확인 방법·한계 |
|---|---|---|
| R-01, T-01, T-02 | `internal/service/auth_service.go:163-194,230-240`, C-02, `internal/controller/user_controller.go:61-98` | local 우선·검색 오류 분기 확인 |
| R-02, T-06 | `internal/service/auth_service.go:196-228`, C-02, `internal/controller/user_controller.go:114-123` | deferred rebind 오류까지 추적 |
| R-03, T-03 | C-01, `internal/controller/user_controller.go:78-126,336-349`, `internal/model/config.go:46-49` | lock 순서와 기본값 확인; 세션 생성은 keyed lock 밖에서 진행 |
| R-04 | `internal/controller/user_controller.go:132-185`, C-03, `internal/service/auth_service.go:362-413` | pending 생성 후 조기 반환 확인 |
| R-05 | `internal/controller/user_controller.go:187-238`, C-03 | 성공 기록과 생성 순서 확인 |
| R-06, T-04 | `internal/controller/user_controller.go:291-373` | 오류별 응답과 기록 확인 |
| R-07, T-05 | `internal/controller/user_controller.go:375-428`, `internal/service/auth_service.go:470-487` | 부분 실패 순서 확인. DeleteSession은 DB 오류를 반환하지 않음 |
| R-08 | C-04 | 설정 및 연결 구현 확인 |

### 2.4 검토 기록
- 방식: 독립 검토(읽기 전용 원본 대조) 후 수정.
- 대조한 R-ID: R-01~R-08. R-03의 잠금 범위와 R-08의 TLS·재연결 실패·bind 동시성 경계를 보완했다.
- 대조하지 않은 R-ID: 없음.
- 재구현: 미수행.
