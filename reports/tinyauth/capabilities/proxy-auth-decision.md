---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
sources:
  - internal/controller/proxy_controller.go
  - internal/controller/controller.go
  - internal/model/context.go
  - internal/model/config.go
  - internal/utils/label_utils.go
  - internal/utils/security_utils.go
depends:
  - acl-policy.md
  - session-context.md
status: draft
---

# Proxy 인증 판정

> proxy 인증 요청에서 원래 요청을 복원하고 ACL·사용자 컨텍스트를 평가해 허용, 거부 또는 로그인 응답을 반환한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

1. 모든 HTTP method를 받는 `/api/auth/:proxy`에서 proxy 종류와 원래 요청을 해석한다.
2. 원래 host로 ACL을 조회하고 client IP와 정규화된 path를 정책 엔진에 전달한다.
3. IP bypass, IP 허용, 인증 비활성 순으로 평가한다.
4. 인증이 필요하면 요청의 사용자 컨텍스트를 읽고 사용자와 해당 provider의 그룹을 평가한다.
5. 허용이면 사용자·설정 응답 헤더와 200을 반환한다.
6. 인증이 없거나 권한이 없으면 browser 여부에 따라 redirect 또는 JSON 상태와 위치 헤더를 반환한다.

### 1.2 범위·통합 지점

- 제공: Traefik, Caddy, Envoy, Nginx의 인증 요청 해석 및 판정 결과.
- 제외: 사용자 인증과 컨텍스트 생성은 [session-context](session-context.md), ACL 조회·정책별 의미는 [acl-policy](acl-policy.md)의 책임이다.
- 외부 의존: proxy가 원 요청 헤더를 전달하고 middleware가 사용자 컨텍스트를 주입한다. client IP는 Gin의 `ClientIP()`와 trusted proxy 설정에 의존한다. ACL 조회 실패는 오류 응답으로 변환한다.
- 소유 상태·부작용: 요청별 컨텍스트와 HTTP 응답만 생성한다. 인증 세션이나 ACL은 변경하지 않는다.

### 1.3 인터페이스와 데이터 의미

| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| `/api/auth/:proxy` | 임의 HTTP method; proxy는 `traefik`, `caddy`, `envoy`, `nginx` | 이외의 이름 또는 원 요청 해석 실패는 400 JSON. |
| 원 요청 | host, proto, PathRaw, method, 정규화된 Path | ForwardAuth는 `x-forwarded-host`, `x-forwarded-uri`, `x-forwarded-proto`; AuthRequest는 `x-original-url`; ExtAuthz는 request host, `x-forwarded-proto`, `/api/auth/envoy?path=` 뒤 원문. C-01 참조. |
| browser 판정 | `User-Agent` string | 대소문자 구분 정규식 `Chrome|Gecko|AppleWebKit|Opera|Edge` 일치. Nginx는 일치해도 JSON 응답을 사용한다. |
| 성공 | 200 JSON `{status:200,message:"Authenticated"}` | 사용자 인증 성공이면 `Remote-User`, `Remote-Name`, `Remote-Email`, provider에 따라 `Remote-Groups`, `Remote-Sub`; bypass와 인증 비활성 경로는 사용자 헤더를 만들지 않는다. |
| 위치 응답 | browser 302 `Location`, 그 외 401/403/500 JSON 및 `x-tinyauth-location` | URL은 각각 `AppURL/login`, `AppURL/unauthorized`, `AppURL/error`에 생성. 400은 항상 JSON이다. |

### 1.4 행동 규칙과 남은 질문

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | proxy context 해석 | C-01에 따라 모듈을 선택해 각각 추출한다. 추출 성공 수와 요청에 포함된 지원 모듈 수가 다르거나, 성공한 컨텍스트의 host·proto·raw path·method가 서로 다르면 실패한다. 지원하지 않는 모듈의 헤더는 비교 대상이 아니다. | 코드 확인 |
| R-02 | 원 path | raw path를 URL로 파싱해 host가 있거나 path가 `/`로 시작하지 않으면 400. ACL path는 `path.Clean`한 URL path이고 로그인 복귀 URL은 query를 포함할 수 있는 raw path를 쓴다. | 코드 확인 |
| R-03 | ACL 조회·IP | ACL 조회 오류는 error 응답. IP bypass가 참이면 즉시 성공하며, 아니면 IP allowed가 거짓일 때 인증 여부에 관계없이 unauthorized 응답. IP allowed 후 auth enabled 규칙이 참이면 인증 없이 성공한다. | 코드 확인 |
| R-04 | 사용자 컨텍스트 | Gin context에서 읽지 못하거나 유효하지 않으면 미인증으로 취급한다. 인증된 사용자는 user allowed를 먼저, OAuth 또는 LDAP이면 각 그룹 규칙을 다음에 검사한다. 실패 시 unauthorized, 둘 다 통과하면 성공한다. | 코드 확인 |
| R-05 | 미인증 또는 거부 | 미인증 login URL은 `redirect_uri=proto://host+PathRaw`, `login_for=app`. 거부 URL은 resource에 host의 첫 점 앞 부분을 사용한다. IP 거부는 ip, 사용자 거부는 username, 그룹 거부는 추가로 `groupErr=true`; OAuth username은 email이다. query 필드의 실제 인코딩은 C-02의 태그와 외부 query encoder를 따른다. | 코드 확인 |
| R-06 | 응답 모드 | Nginx와 browser가 아닌 요청은 각각 401 Unauthorized, 403 Forbidden 또는 500 Internal Server Error JSON과 `x-tinyauth-location`을 받는다. 나머지 browser는 해당 URL로 302. context 오류는 모두 400 Bad request JSON. login 또는 unauthorized query 인코딩 오류는 error 응답으로 전환한다. | 코드 확인 |
| R-07 | 성공 헤더 | 사용자 필드·그룹은 printable ASCII와 탭만 남긴다. OAuth는 Sub도 보낸다. 모든 성공은 요청 Authorization을 복사하고 ACL response headers를 적용한 다음 사용자명과 비밀번호가 모두 있으면 Basic Authorization으로 덮어쓴다. 따라서 설정 헤더는 앞서 설정한 사용자 헤더도 덮어쓸 수 있다. | 코드 확인 |
| R-08 | response header·secret 설정 | header 문자열은 첫 `=`로 나누고 양끝 공백 제거 후 key/value가 비면 무시한다. key를 sanitize한 후 내부 공백·탭이 있으면 무시하고 이름은 canonicalize한다. sanitize 후 빈 key/value는 재검사하지 않는다. 동일 key는 마지막 값. secret은 직접 설정값 우선, 없으면 파일의 첫 비어 있지 않은 줄을 trim하여 쓴다. 파일 읽기 오류는 빈 secret으로 취급한다. | 코드 확인 |

- 미결정: 없음.
- 확인 한계: proxy와 실제 HTTP 서버를 실행하지 않았다. ACL 규칙의 세부 조건 및 사용자 컨텍스트 획득은 선행 스펙을 따른다.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `internal/controller/proxy_controller.go:371-384,388-513,539-649` | proxy별 필수 헤더, fallback·포함 판정과 컨텍스트 비교·path 정리 | R-01, R-02 |
| C-02 | `internal/controller/controller.go:3-20` | redirect query 필드명과 login_for 값 | R-05 |
| C-03 | `internal/utils/label_utils.go:8-34` `ParseHeaders`, `SanitizeHeader`; `internal/utils/security_utils.go:20-52` `GetSecret`, `ParseSecretFile`, `EncodeBasicAuth` | 헤더와 secret 변환 | R-07, R-08 |

### 1.6 수락 사례

출처: 모두 구현에서 도출.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | Envoy에서 ext_authz와 forward_auth 모두 포함하지만 host가 다름 | 400 JSON. |
| T-02 | R-02 | forward URI `/a/../b?x=1` | ACL path `/b`; login redirect URI에는 원래 `/a/../b?x=1`을 사용. |
| T-03 | R-03 | IP bypass 참, IP allowed 거짓 | bypass가 먼저 성공하므로 200. |
| T-04 | R-04, R-06 | Nginx에서 browser User-Agent, 미인증 | 302 대신 401 JSON과 `x-tinyauth-location`. |
| T-05 | R-07 | 인증 성공, ACL response에 Basic username/password 존재 | 사용자 응답 헤더를 낸 뒤 Authorization은 설정된 Basic 자격증명으로 교체. |

## 2부. 근거

### 2.1 요구사항별 근거

| R-ID / T-ID | 근거 (repo@SHA) | 확인 방법·한계 |
|---|---|---|
| R-01, T-01 | C-01; `internal/model/config.go:249` | 지원 모듈 선택·포함 수·비교 분기 대조. |
| R-02, T-02 | `internal/controller/proxy_controller.go:624-635,290-293` | 정규화 path와 원문 사용처 대조. |
| R-03, T-03 | `internal/controller/proxy_controller.go:110-172` | 정책 호출·조기 반환 순서 확인. |
| R-04 | `internal/controller/proxy_controller.go:174-266`; `internal/model/context.go:65-107` | 컨텍스트 오류와 provider별 분기 확인. |
| R-05 | `internal/controller/proxy_controller.go:137-160,188-263,290-312`; C-02 | query 구조와 각 대입 확인. encoder 내부 동작은 라이브러리에 의존한다. |
| R-06, T-04 | `internal/controller/proxy_controller.go:97-108,149-160,210-219,254-263,301-312,336-369,637-648`; `internal/controller/proxy_controller.go:41` | browser 및 Nginx 분기 확인. |
| R-07, T-05 | `internal/controller/proxy_controller.go:268-286,315-334`; C-03 | 헤더 설정 순서 확인. |
| R-08 | C-03 | 변환 및 secret 실패 경로 확인. |

### 2.4 검토 기록

- 방식: 독립 교차 검토(읽기 전용), 원본 호출 경로와 실패·우선순위·헤더 처리 대조.
- 대조한 R-ID: R-01~R-07 일치. R-08 header 양끝 공백 및 sanitize 후 검사 경계를 수정했고 R-06 query 인코딩 실패를 명시했다.
- 대조하지 않은 R-ID: 없음. proxy 및 HTTP 서버 실행은 하지 않았다.
- 재구현: 미수행.
