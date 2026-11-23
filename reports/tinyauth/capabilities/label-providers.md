---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
sources:
  - internal/service/docker_service.go
  - internal/service/access_controls_service.go
  - internal/bootstrap/service_bootstrap.go
  - internal/utils/decoders/label_decoder.go
  - internal/model/config.go
  - go.mod
depends: []
status: draft
---

# 앱 label provider: Docker

> Docker container label을 app ACL map으로 디코딩하고 이벤트에 따라 갱신하여 조회한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. 설정에서 provider를 선택하고 Docker client를 연결한다.
2. 실행 중인 container 목록의 label을 디코딩해 app map을 만든다.
3. event stream을 열고 다시 전체 동기화한다.
4. container 상태 이벤트마다 inspect하여 해당 app을 갱신하거나 삭제한다.
5. 조회자는 현재 map을 callback으로 순회한다. 오류나 연결 끊김 시 재동기화·재연결한다.

### 1.2 범위·통합 지점
- 제공: `none`, Docker 및 Docker로 향하는 `auto` 선택, Docker 동기화와 조회.
- 제외: Kubernetes provider 내부. 사용자 승인 범위가 Docker다. `auto`가 Kubernetes로 갈 수 있다는 선택 경계만 기록한다.
- 외부 의존: Docker API의 list, inspect, events, ping 및 지정 버전 `paerser`의 `parser.Decode`; 종료 context와 lifecycle runner. Docker API 실제 동작과 parser 세부 문법은 외부 계약이며 확인한 범위는 R-07이다.
- 소유 상태: 프로세스 내 app 이름→App map. 동기화는 write lock, 조회는 read lock을 잡는다. 재시작 시 재구축한다.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| `labelProvider` | string, 기본 `auto` | `none`, `docker`, `kubernetes`, `auto`; 이 밖은 오류. `auto`에서 `KUBERNETES_SERVICE_HOST`가 비어 있지 않으면 Kubernetes, 아니면 Docker. |
| `Lookup(locator)` | callback(name string, App), error | lock을 잡은 채 현재 map을 순회. 순서는 map 순서이며 보장되지 않는다. Docker 구현은 nil error를 반환한다. |
| label decode | map<string,string> → Apps map | `parser.Decode(labels, &result, "tinyauth", "tinyauth.apps")`; 모델 필드는 C-01. parser 버전은 C-02. |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | provider 선택 | `none`은 nil. Docker 생성·DI 오류는 경고 후 nil provider로 계속한다. ping 실패 등으로 nil service면 명시 `docker` 선택에서만 경고하고 `auto`에서는 경고 없이 계속한다. invalid 값은 오류다. | 코드 확인 |
| R-02 | Docker 생성 | `DOCKER_HOST`가 있으면 최대 3회 exponential backoff(초기 3초, randomization 0.1, multiplier 1.5), 없으면 한 번 연결한다. ping 실패는 nil service, 다른 연결 오류와 최초 sync 오류는 오류다. client는 환경 설정과 API version negotiation을 사용한다. 최초 sync 실패 시 연결된 client를 닫지 않고 오류를 반환하며 monitor도 등록하지 않는다. | 코드 확인 |
| R-03 | 전체 sync | 기본 list 옵션으로 조회해 새 map을 만든다. label decode 오류 container는 건너뛰고, 같은 app 이름은 나중에 순회된 값이 덮는다. decode 실패만으로 sync는 실패하지 않으므로 해당 container의 기존 app은 새 map에 없으면 사라진다. list 오류면 기존 map 유지. | 코드 확인 |
| R-04 | start/restart/stop/kill/die | inspect 후 디코딩된 각 app을 running이면 설정하고 아니면 삭제한다. inspect 또는 decode 오류면 전체 sync를 시도하며 그마저 실패하면 기존 상태를 유지한다. event에 없는 app의 오래된 항목은 부분 sync가 지우지 않는다. 실행 중이 아닌 container의 app 삭제는 이름만 사용하므로 다른 실행 container의 같은 이름 항목도 삭제할 수 있다. | 코드 확인 |
| R-05 | monitor 시작·stream 종료·오류 | stream을 연 직후 전체 sync. sync 실패 또는 stream 종료·오류 시 stream을 취소하고 연결을 회복할 때까지 5초 간격으로 재시도한 뒤 다시 stream과 sync를 시작한다. 종료 context가 취소되면 종료하고 client를 닫는다. | 코드 확인 |
| R-07 | label 파싱 | `tinyauth.apps` prefix는 대소문자 무시하여 선별하되 root 이름은 정확히 `tinyauth`여야 한다. 점으로 나눈 빈 구성요소와 `[`로 시작하는 구성요소는 오류다. 키는 정렬하고 자식 이름과 struct 필드는 대소문자 무시 비교하며 미지 필드는 오류다. 기본형 slice의 비어 있지 않은 값은 쉼표로 나눠 각 항목을 trim하고, 빈 값은 기존 slice를 유지한다. bool·숫자 변환 실패는 오류다. 더 복잡한 문법은 U-01. | 코드 확인 |
| R-06 | Lookup | read lock 중 callback을 각 항목에 호출한다. app map 순회 및 중복 이름 승자의 순서는 보장하지 않는다. | 코드 확인 |

- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-03, R-04 | label의 중첩·배열·잘못된 bracket 등 전체 경계와 오류 또는 panic 조건은 무엇인가? | label에서 App으로의 변환을 독립 구현할 때 필요하다. | 고정 dependency의 label tree, metadata 및 fill을 전부 추적하고 경계 사례를 실행한다. |

- 확인 한계: Docker daemon 및 외부 parser 실행은 하지 않았다. 고정 dependency parser는 일부만 읽었다. `]`로 끝나지만 `[`가 없는 구성요소는 slice index -1로 panic할 가능성이 있다(추론, 실행 미확인).

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `internal/model/config.go:303-355` `Apps`, `App` | app 필드와 타입 | R-03, R-04 |
| C-02 | `go.mod:23` | parser 고정 버전 | R-03, R-04 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | `labelProvider=none` | nil provider |
| T-02 | R-03 | 기존 map 보유 중 list 실패 | 오류; 기존 map 유지 |
| T-03 | R-04 | running이 아닌 container inspect에서 app `web` 디코딩 | `web` 삭제 |
| T-04 | R-04 | inspect 실패, 이후 full sync 성공 | 전체 목록으로 map 교체 |
| T-05 | R-03 | 기존 app의 container label decode 실패, list 성공 | sync 성공 후 새 map에 해당 app이 없으면 기존 항목 삭제 |
| T-07 | R-07 | `tinyauth.apps.web.ip.allow=10.0.0.1, 10.0.0.2` | app `web`의 IP allow는 공백을 제거한 두 문자열. |
| T-08 | R-07 | `tinyauth.apps.web.unknown=value` | 알 수 없는 struct 필드 오류. |
| T-06 | R-04 | 두 container가 `web`을 공유하고 하나가 중지됨 | 중지된 container의 부분 sync가 map의 `web` 삭제 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01, T-01 | `internal/bootstrap/service_bootstrap.go:72-143` `getLabelProvider`; `internal/model/config.go:92` | 분기·기본값 확인 |
| R-02 | `internal/service/docker_service.go:45-124` | 생성·연결 추적 |
| R-03, T-02 | `internal/service/docker_service.go:126-159`; `internal/utils/decoders/label_decoder.go:7-16`; C-01, C-02 | list와 교체 경계 확인 |
| R-04, T-03, T-04 | `internal/service/docker_service.go:161-197` | 부분 갱신·오류 fallback 확인 |
| R-05 | `internal/service/docker_service.go:199-277` | stream·재연결 루프 확인 |
| R-06 | `internal/service/docker_service.go:279-285` | lock 범위 확인 |

### 외부 dependency 근거

`github.com/tinyauthapp/paerser`는 `go.mod:23`의 `v0.0.0-20260410140347-85c3740d6298`, 원본 commit `85c3740d6298b452646ce740268e187a160693cb`다. `go mod download`의 checksum이 `go.sum:324`와 일치했다. 로컬 Go module cache의 `parser/labels_decode.go:11-46,70-96`, `parser/nodes_metadata.go:145-176`, `parser/element_fill.go:62-112,147-180`을 읽었다. 이는 대상 repo 밖 외부 dependency 소스다.

### 2.4 검토 기록
- 방식: 독립 검토(읽기 전용 원본 대조) 후 수정.
- 대조한 R-ID: R-01~R-06. R-01의 경고 조건, R-02의 초기 sync 실패 후 client, R-03·R-04의 map 부분 실패 경계를 보완했다.
- 대조하지 않은 R-ID: R-07은 작성자가 외부 dependency 소스를 확인했으나 독립 대조 전이다. 전체 parser 경계는 U-01로 남는다.
- 재구현: 미수행.
