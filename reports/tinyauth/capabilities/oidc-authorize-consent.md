---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
sources:
  - internal/controller/oidc_controller.go
  - internal/service/oidc_service.go
  - internal/model/config.go
  - internal/utils/security_utils.go
depends: [session-context.md, storage.md]
status: draft
---

# OIDC authorize와 동의

> client의 authorize 요청을 검증하고 로그인·동의를 거쳐 일회용 authorization code를 발급한다.

## 1부. 동작 설명
### 1.1 한눈에 보는 흐름
1. client가 GET 또는 POST `/authorize`로 요청한다.
2. request object 또는 일반 파라미터를 해석하고 client와 redirect URI, scope 등을 검증한다.
3. prompt 및 현재 사용자 상태를 확인한 뒤 요청 ticket을 만들어 로그인·동의 화면으로 보낸다.
4. 화면은 `/api/oidc/skip-consent`로 기존 동의 또는 trusted client를 확인한다.
5. 인증된 사용자의 `/api/oidc/authorize-complete` 요청이 ticket을 조회·삭제하고 이전 OIDC 세션을 지운다.
6. code를 만들고 동의를 저장하려 시도한 후 client redirect URI를 반환한다.

### 1.2 범위·통합 지점
- 제공: authorize 요청 검증, ticket, 동의 조회·저장, code 발급.
- 제외: 로그인 UI·사용자 인증은 session-context, code 교환은 oidc-token-userinfo. frontend 자체는 분석 범위 밖.
- 의존: 사용자 컨텍스트, 설정된 client, consent·OIDC session 저장소, 임의 문자열 및 시계. 저장소 실패 정책은 R-05.
- 상태: 프로세스 cache의 ticket(10분)·code(1분), DB consent와 기존 OIDC session. ticket·code cache는 각각 최대 256개이며 만료 전에도 용량에 따라 축출될 수 있다.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| GET/POST `/authorize` | scope, response_type, client_id, redirect_uri, state, nonce, code_challenge, code_challenge_method, prompt, max_age 문자열 | GET query 또는 POST form. `request`가 있으면 unsigned JWT의 문자열 claim만 사용하고 다른 입력을 무시. JWT 경로는 max_age를 읽지 않는다 |
| GET `/api/oidc/skip-consent` | `oidc_ticket` query → `{skipConsent: bool}` | 인증 필요. no-store/no-cache |
| POST `/api/oidc/authorize-complete` | JSON `{ticket: string}` → `{status: 200, redirect_uri: string}` | 인증 필요. 오류도 일반적으로 이 JSON으로 오류 화면 또는 client callback URL 반환 |
| client 설정 | client ID, secret, 이름, trusted redirect URI 목록, trusted flag | 이름이 비면 설정 key를 capitalize; client ID로 조회. 같은 client ID의 충돌 순서는 미결정 U-01 |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | authorize 요청 | service 미설정, request 해석 실패, client 미존재, 신뢰되지 않은 redirect URI는 서비스 error 화면으로 redirect. 신뢰된 URI에서 다른 검증이 실패하면 해당 URI에 error·설명·선택적 state를 붙여 302 | 코드 확인 |
| R-02 | 검증 | redirect URI는 설정 목록과 정확히 일치. scope는 비지 않고 공백 분리 항목이 비지 않아야 한다. 미지원 scope는 경고만 하고 code 생성 때 제거한다. response_type은 `code`만 허용. challenge와 method 둘 다 있으면 method는 `plain` 또는 `S256` | 코드 확인 |
| R-03 | prompt·max_age | 지원 prompt는 login·none만; 알 수 없는 값은 무시. none과 다른 지원 prompt가 함께 있으면 invalid_request, 미인증이면 login_required. max_age는 context가 있을 때만 정수로 파싱하며 인증 시간이 경과하면 화면 prompt를 login으로 설정. ticket은 max_age 파싱과 화면 query 인코딩 전에 생성되므로 이후 오류에서도 남는다 | 코드 확인 |
| R-04 | 동의 확인 | 미인증 401, ticket 바인딩 실패 400, 없는 ticket은 false. 원 요청 prompt가 정확히 `login`이면 false. trusted client이면 true; 그 외 저장 동의가 요청 scope를 모두 포함해야 true. 조회 오류는 false | 코드 확인 |
| R-05 | 완료 | 인증·JSON·ticket 검증 후 ticket을 먼저 삭제. 조회와 삭제는 별도 연산이어서 동시 요청의 일회 소비는 보장되지 않는다. client 미존재 또는 이전 subject 세션 삭제 실패는 오류 URL. code 생성 후 동의 저장 실패는 로그만 남기고 성공 URL 반환. 성공 URL은 기존 query에 code와 비어 있지 않은 state를 설정 | 코드 확인 |
| R-06 | code·subject | 임의 32자 code의 SHA-256 hash를 1분 cache에 둔다. subject는 provider ID·username·client ID에 따라 생성하며 legacy 설정 시 username·client ID만 사용(C-03). PKCE plain은 먼저 SHA-256/base64url 변환하여 저장 | 코드 확인 |
| R-07 | request object | JWT를 서명 검증 없이 파싱하되 alg `none`과 빈 signature만 허용. 허용 필드는 C-02의 문자열 claim뿐 | 코드 확인 |
| R-08 | OIDC 서비스 초기화 | 저장된 consent를 열거해 설정에서 제거된 client별로 삭제를 시도한다. 열거·삭제 실패는 경고하고 초기화를 계속하며 일부 삭제가 성공했을 수 있다. | 코드 확인 |

- 미결정:
| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-01 | 설정에 client ID가 중복될 때 어느 client가 선택되는가? | Go map 순회 중 마지막 값이 선택되어 안정적 우선순위가 없다 | 배포 설정에서 중복을 금지할지 결정하거나 설정 검증 코드를 추가 확인 |
- 확인 한계: 실제 브라우저·외부 client 실행은 하지 않았다.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `internal/service/oidc_service.go:402-478` | 검증, scope 필터, code와 PKCE 저장 | R-02, R-06 |
| C-02 | `internal/service/oidc_service.go:937-1008` | ticket 수명, JWT·prompt 파싱 | R-03, R-07 |
| C-03 | `internal/service/oidc_service.go:888-914`, `internal/utils/security_utils.go:110-119` | PKCE와 subject·임의 문자열 생성 | R-06 |
| C-04 | `internal/controller/oidc_controller.go:762-829` | 오류 URL 및 JSON 응답 구성 | R-01, R-05 |
| C-05 | `internal/service/oidc_service.go:1026-1063,1095-1119` | consent upsert와 정렬된 scope 합집합 | R-05 |

### 1.6 수락 사례
출처: 모두 구현에서 도출.
| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 등록되지 않은 redirect URI | client URI로 보내지 않고 서비스 오류 화면으로 302 |
| T-02 | R-02 | scope `openid custom`, response_type `code` | 요청 수락; code에 저장된 scope는 `openid` |
| T-03 | R-03 | 미인증 상태 prompt=none | client callback에 login_required |
| T-04 | R-04 | 저장 scope가 `openid`이고 요청은 `openid email` | skipConsent=false |
| T-05 | R-05 | 유효 ticket, 이전 세션 삭제 성공, consent 저장 실패 | ticket 삭제와 code 발급 후 성공 redirect URI 반환 |

## 2부. 근거
### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@SHA) | 확인 방법·한계 |
|---|---|---|
| R-01, T-01 | `internal/controller/oidc_controller.go:125-190`, C-04 | 신뢰 URI별 분기 확인 |
| R-02, T-02 | C-01, `internal/service/oidc_service.go:35-39` | validation과 code 필터 추적 |
| R-03, T-03 | `internal/controller/oidc_controller.go:192-267`, C-02 | prompt 및 max_age 분기 확인 |
| R-04, T-04 | `internal/controller/oidc_controller.go:270-362,881-896` | 동의 범위 비교 확인 |
| R-05, T-05 | `internal/controller/oidc_controller.go:364-490`, C-04, C-05 | 삭제·발급·저장 순서 확인 |
| R-06 | C-01, C-03 | code 및 subject 생성 확인 |
| R-07 | C-02, `internal/controller/oidc_controller.go:831-879` | request object 우선순위 확인 |
| R-08 | `internal/service/oidc_service.go:356-359,1065-1093` | 초기화 시 consent 정리·실패 정책 확인 |
| R-03, R-05, R-06 | `internal/controller/oidc_controller.go:215-263,410-423`; `internal/service/oidc_service.go:364-371,937-956`; `pkg/cache/cache_store.go:132-135,208-234` | ticket 잔존·비원자 조회와 cache 축출 확인 |

### 2.4 검토 기록

- 방식: 독립 교차 검토(읽기 전용), 주요 보안·상태·실패 분기 대조.
- 대조한 R-ID: R-01~R-07 일치. ticket 동시성·오류 후 잔존과 cache 용량을 보완하고 R-08을 추가했다.
- 대조하지 않은 R-ID: 추가된 R-08은 작성 시 원본과 대조. 실제 client·DB 실행은 하지 않았다.
- 재구현: 미수행.
