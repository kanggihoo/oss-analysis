---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
sources:
  - internal/service/access_controls_service.go
  - internal/service/policy_engine.go
  - internal/service/access_controls_rules.go
  - internal/bootstrap/service_bootstrap.go
  - internal/utils/security_utils.go
  - internal/model/config.go
  - internal/model/context.go
  - internal/model/constants.go
depends:
  - label-providers.md
status: draft
---

# ACL 조회와 정책 엔진

> 요청 host로 app ACL을 찾아 개별 사용자·그룹·경로·IP 규칙을 평가한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. 호출자가 host와 runtime cookie domain을 제공한다.
2. host를 검증·정규화하고 static app 설정에서 명시 domain, 다음으로 이름 접두를 찾는다.
3. static 결과가 없을 때만 label provider에 같은 조회를 한다.
4. 호출자가 ACL, user context, IP, path, trusted proxy 설정 여부를 넣어 이름별 규칙을 평가한다.
5. 규칙의 allow/deny/abstain effect를 bool로 바꾼다. 호출 순서와 HTTP 결과는 proxy 호출자의 책임이다.

### 1.2 범위·통합 지점
- 제공: app 선택, 6개 rule 등록·평가, effect와 기본 policy.
- 제외: Docker label 획득은 선행 스펙, HTTP 판정 순서·헤더와 사용자 인증은 호출자 영역이다.
- 외부 의존·선행 계약: [label provider](label-providers.md)의 `Lookup`; static `Apps`, runtime `CookieDomain`, 글로벌 `Auth.IP`와 `Auth.ACLs.Policy`, 호출자가 만든 user context. Lookup 오류는 조회 오류로 전파한다.
- 소유 상태: engine의 rule map과 policy. 조회 결과 App은 값 복사이며 목록 필드의 내부 배열까지 깊게 복사하지 않는다.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| `GetAccessControls` | host string → optional App, error | 결과 없으면 nil, nil. 조회 중 오류면 오류. |
| App | 구조체 | 설정 필드·타입은 C-01. `response` 필드는 호출자에게 전달하며 여기서 평가하지 않는다. |
| `ACLContext` | optional App·optional UserContext·IP·path string·trusted proxy bool | 규칙별 입력. OAuth provider의 user rule은 OAuth context 포인터가 유효해야 한다. |
| engine | policy `allow` 또는 `deny`; rule name → bool | 다른 policy는 생성 오류. 없는 rule은 deny; 명시 allow/deny는 policy보다 우선하고 abstain은 policy를 따른다. `EvaluateFunc`도 동일 변환을 쓴다. |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | host 조회 | 비 ASCII는 오류. host:port의 port를 제거할 수 있으면 제거, 끝의 점을 모두 제거하고 소문자로 바꾼다. 정규화한 host는 runtime cookie domain과 같거나 `.` + cookie domain으로 끝나야 한다. | 코드 확인 |
| R-02 | source 한 곳에서 app 선택 | 명시 `config.domain`이 있으면 이를 같은 방식으로 정규화해 정확히 비교하고 이름으로는 비교하지 않는다. 명시 domain에 비 ASCII가 있으면 건너뛴다. domain이 없으면 정규화 host가 소문자 `name.`으로 시작할 때 후보. domain 후보가 이름 후보보다 우선하고 선택된 종류의 후보가 둘 이상이면 오류. | 코드 확인 |
| R-03 | static source 결과 | static 결과 또는 오류가 있으면 provider를 조회하지 않는다. 결과가 없을 때 provider를 조회하며 provider가 없으면 nil. static과 provider의 후보를 합치지 않는다. | 코드 확인 |
| R-04 | 규칙·policy | C-02의 이름으로 6개 rule을 등록. rule은 각각 독립 평가되고 effect 변환은 C-03을 따른다. | 코드 확인 |
| R-05 | 사용자 및 그룹 규칙 | C-04와 C-05의 filter·분기를 따른다. user nil은 deny, ACL nil에서 user rule은 abstain, group rule은 allow. OAuth 사용자는 username 목록 대신 이메일 whitelist를 사용한다. OAuth group은 provider ID `google`, `github`일 때 건너뛴다. | 코드 확인 |
| R-06 | path 규칙 `rule-auth-enabled` | C-06을 따른다. 이름과 달리 반환 true는 호출자가 인증을 건너뛰는 데 쓰는 effect다. regex 오류와 ACL nil은 deny; block 비일치 또는 allow 일치는 allow다. block과 allow를 함께 지정해도 block 일치 후 allow를 검사하므로 allow가 일치하면 allow다. | 코드 확인 |
| R-07 | IP 규칙 | C-07과 C-05를 따른다. trusted proxy 미설정 시 IP allowed는 allow, bypass는 deny. 설정된 경우 global과 app 목록을 합치며 block이 allow보다 우선하고 잘못된 IP/CIDR 항목은 건너뛴다. bypass는 일치할 때만 allow. allow 목록의 길이가 0보다 크고 일치 항목이 없으면 deny이므로, 잘못된 항목만 있는 allow 목록도 deny다. | 코드 확인 |

- 미결정: 없음.
- 확인 한계: 원본을 실행하거나 외부 label parser를 검증하지 않았다. 선행 스펙은 draft다.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `internal/model/config.go:297-355` `ACLsConfig`, `Apps`, `App` | 필드와 타입 | R-02, R-05, R-06, R-07 |
| C-02 | `internal/service/access_controls_rules.go:19-28`; `internal/bootstrap/service_bootstrap.go:146-175` | rule 이름과 등록 | R-04 |
| C-03 | `internal/service/policy_engine.go:12-37,52-110,121-123` | effect, context, 정책·변환 | R-04 |
| C-04 | `internal/service/access_controls_rules.go:30-177` | 사용자·그룹 분기 | R-05 |
| C-05 | `internal/utils/security_utils.go:55-108` `CheckIPFilter`, `CheckFilter` | IP/CIDR 및 comma/regex filter | R-05, R-07 |
| C-06 | `internal/service/access_controls_rules.go:179-215` `AuthEnabledRule.Evaluate` | 경로 regex 분기 | R-06 |
| C-07 | `internal/service/access_controls_rules.go:217-299` | IP 허용과 bypass 분기 | R-07 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | cookie domain `example.com`, host `APP.Example.com.:443` | 정규화 host `app.example.com`을 조회 |
| T-02 | R-02, R-03 | static에 같은 domain의 두 app, provider에도 일치 app 존재 | 중복 오류; provider 미조회 |
| T-03 | R-04, R-05 | deny policy, ACL nil, 사용자 존재 | user rule abstain → false; group rule allow → true |
| T-04 | R-05 | 일반 사용자 block `alice`, allow `bob`, 사용자 `bob` | block 비일치로 allow; allow 목록은 검사하지 않는다 |
| T-05 | R-06 | path block `^/private`, path `/public` | allow effect, bool true |
| T-06 | R-07 | trusted proxy 설정, 같은 IP가 block과 bypass에 모두 일치 | 각 rule 독립 평가: IP allowed false, IP bypassed true. 호출 순서는 호출자 책임 |
| T-07 | R-07 | trusted proxy 설정, allow 목록에 잘못된 항목 하나만 있음 | 항목 검사는 건너뛰지만 목록이 비지 않아 deny |
| T-08 | R-06 | block과 allow regex가 모두 path와 일치 | allow effect |

## 2부. 근거

### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01, T-01 | `internal/service/access_controls_service.go:45-71` | 검증·정규화 추적 |
| R-02, T-02 | `internal/service/access_controls_service.go:73-116`; C-01 | 후보 우선·중복 분기 확인 |
| R-03, T-02 | `internal/service/access_controls_service.go:119-150` | 호출 순서와 오류 전파 확인 |
| R-04, T-03 | C-02, C-03 | 등록과 변환 확인 |
| R-05, T-03, T-04 | C-04, C-05; `internal/model/constants.go:16-19`; `internal/model/context.go:69-79,164-203` | helper와 override 확인 |
| R-06, T-05 | C-06; `internal/controller/proxy_controller.go:164-168` | 실제 호출자의 true 의미 확인 |
| R-07, T-06 | C-05, C-07; `internal/model/config.go:188-192` | 글로벌·app 병합 확인 |

### 2.4 검토 기록
- 방식: 독립 검토(읽기 전용 원본 대조) 후 수정.
- 대조한 R-ID: R-01~R-07. R-06의 block·allow 중첩과 R-07의 잘못된 allow 목록 경계를 보완했다.
- 대조하지 않은 R-ID: 없음.
- 재구현: 미수행.
