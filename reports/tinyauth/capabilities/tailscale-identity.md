---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
sources:
  - internal/service/tailscale_service.go
  - internal/service/simple_req.go
  - internal/middleware/context_middleware.go
  - internal/controller/user_controller.go
  - internal/model/config.go
  - pkg/cache/cache_store.go
depends:
  - session-context.md
status: draft
---

# Tailscale 신원

> client IP를 Tailscale device와 user 목록에 대조해 사용자 context를 만들고 로그인 세션에 연결한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. 활성 설정과 tailnet·API token을 확인하고 API device·user 목록을 최초 로드한다.
2. middleware가 client IP를 Whois에 전달한다.
3. 캐시 또는 API 목록에서 tag 없는 device와 소유 user를 찾는다.
4. 결과로 인증 전 context를 만들거나, 기존 Tailscale session의 소유자를 다시 확인한다.
5. `/user/tailscale` 요청은 이 context로 일반 session을 발급한다.

### 1.2 범위·통합 지점
- 제공: Tailscale API 목록 조회·캐시·신원 매핑 및 Tailscale 로그인.
- 제외: cookie 및 일반 session 저장은 선행 스펙. API 자체의 정확성과 최신성은 외부 의존이다.
- 외부 의존: API Bearer token과 tailnet, HTTP GET 및 시간·client IP. API 오류는 Whois 호출자에게 전달된다.
- 소유 상태: device·user 각 목록의 메모리 캐시; 종료 시 소멸.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| 설정 | `tailscale.enabled`, `tailnet`, `apiToken`, `apiTokenFile`, `cacheDuration` | cacheDuration 초, 기본 300. secret 해석은 C-01. 비활성은 nil service; 활성인데 tailnet 또는 token 빈 값이면 오류. |
| `Whois(addr)` | IP 문자열 → optional `{LoginName, DisplayName, NodeName}`, error | address 문자열 그대로 비교. 미일치 device/user는 nil, nil. |
| `POST /api/user/tailscale` | middleware context → JSON | Tailscale context 부재 401; session 생성 실패 500; 성공 cookie와 200 `Login successful`. |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 활성화 및 초기화 | token과 tailnet 검사 후 두 목록을 순차 로드. 하나라도 오류면 생성 실패. HTTP timeout 10초. | 코드 확인 |
| R-02 | 목록 읽기 | C-02의 URL로 Bearer GET, 2xx JSON만 성공. 각 목록 별 캐시 TTL은 설정 초, 0 이하이면 만료 없음. 매 1분 만료 항목 sweep; 실패한 새 요청은 오류를 반환한다. | 코드 확인 |
| R-03 | Whois | tag가 하나라도 있는 device는 제외. 주소가 같은 device를 순회하며 마지막 일치 device를 선택, 그 `user`와 loginName이 같은 첫 user를 찾는다. 둘 다 있을 때만 이름·로그인명·node 이름을 반환한다. | 코드 확인 |
| R-04 | 요청 context | cookie 인증이 성공하면 종료하고, cookie가 없거나 실패했더라도 Authorization 또는 x-tinyauth-authorization header가 있으면 Basic 인증 결과와 관계없이 Whois를 호출하지 않는다. 두 header가 모두 없고 서비스가 설정된 경우 Whois를 시도해 성공 시 `Authenticated=false` Tailscale context 생성. 로그인명은 email, displayName은 name. username 변환은 C-03. 기존 Tailscale session은 현재 IP Whois 결과 email이 저장 email과 일치해야 한다. | 코드 확인 |
| R-05 | Tailscale 로그인 | context의 Tailscale 값으로 username/name/email 및 provider `tailscale` session 생성. session cookie 설정 후 성공 JSON. | 코드 확인 |

- 미결정: 없음.
- 확인 한계: Tailscale API 호출과 실제 cache 만료는 실행하지 않았다. 선행 스펙은 draft다.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `internal/utils/security_utils.go:14-48` `GetSecret` | token/file 우선순위와 오류 | R-01 |
| C-02 | `internal/service/tailscale_service.go:17-46,148-189`; `internal/service/simple_req.go:11-48`; `pkg/cache/cache_store.go:132-175,198-205` | API 포맷, GET 오류, TTL | R-02 |
| C-03 | `internal/middleware/context_middleware.go:365-396` | Whois 결과 context 변환 | R-04 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | enabled이고 token 빈 값 | 생성 오류 |
| T-02 | R-03 | 동일 주소의 device에 tag 존재 | 해당 device는 무시 |
| T-03 | R-04 | 저장된 session email과 현재 device 소유자 email 다름 | context 재검증 오류 |
| T-04 | R-05 | Tailscale context 없음 | 401 |
| T-05 | R-04 | cookie 없고 잘못된 Authorization header가 있으며 IP는 Tailscale device와 일치 | Whois 호출 없이 다음 handler로 진행 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01, T-01 | `internal/service/tailscale_service.go:82-145`; C-01; `internal/model/config.go:89-90,251-258` | 초기화 확인 |
| R-02 | C-02; `internal/service/tailscale_service.go:104-129` | 캐시와 HTTP 확인 |
| R-03, T-02 | `internal/service/tailscale_service.go:192-245` | 반복문과 반환 확인 |
| R-04, T-03 | `internal/middleware/context_middleware.go:130-145,186-201`; C-03 | context 생성과 session 재검증 확인 |
| R-05, T-04 | `internal/controller/user_controller.go:431-486` | 응답 분기 확인 |

### 2.4 검토 기록
- 방식: 독립 읽기 전용 원본 대조.
- 대조한 R-ID: R-01~R-05. R-04의 header 존재 시 Whois 생략 조건 누락을 수정하고 T-05를 추가; 그 외 대조 범위에서 불일치 없음.
- 대조하지 않은 범위: 외부 API·cache 만료 실행 및 전체 전수 검토.
- 재구현: 미수행. 선행 스펙이 draft이므로 draft 유지.
