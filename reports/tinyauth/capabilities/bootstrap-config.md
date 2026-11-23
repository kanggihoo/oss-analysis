---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
sources:
  - cmd/tinyauth/tinyauth.go
  - internal/model/config.go
  - internal/model/constants.go
  - internal/model/runtime.go
  - internal/utils/app_utils.go
  - internal/utils/user_utils.go
  - internal/utils/string_utils.go
  - internal/utils/security_utils.go
  - internal/utils/fs_utils.go
  - internal/utils/loaders/loader_env.go
  - internal/utils/loaders/loader_file.go
  - internal/utils/loaders/loader_flag.go
  - internal/bootstrap/app_bootstrap.go
  - internal/bootstrap/service_bootstrap.go
  - internal/bootstrap/router_bootstrap.go
  - go.mod
depends: []
status: draft
---

# 부팅·설정·종료

> 기본값과 설정 입력으로 runtime을 구성하고 서비스·라우터를 기동한 뒤 종료 신호를 처리한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

1. `RUNTIME_ENV`를 감지하여 기본 Config를 만들고 file, flag, env loader를 등록한다.
2. root 실행 시 설정을 검증하고 경고를 출력한다.
3. URL, 사용자, whitelist, provider, cookie 등 runtime 값을 준비한다.
4. store와 DI container를 만들고 서비스와 라우터를 구성한다.
5. 정리·선택적 heartbeat routine과 HTTP 또는 Unix listener를 시작한다.
6. 종료 신호에서는 routine과 listener, provider, DB 순서로 종료를 기다린다.

### 1.2 범위·통합 지점

- 제공: 설정 로딩 진입, runtime 파생, 기동과 종료 관리.
- 제외: 각 서비스의 인증·인가 동작, 관리 CLI, 저장소 내부 구현. 저장소는 [storage](storage.md) 참조.
- 외부 의존: paerser의 CLI·file·flag·env decoder, dig, ding, DB 및 네트워크. 로더 오류와 기동 오류는 호출자에게 전달된다.
- 소유 상태·부작용: signal context, runtime 설정, DI 객체, DB 연결, listener, 정리 및 heartbeat goroutine.

### 1.3 인터페이스와 데이터 의미

| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| 기본 Config | `RUNTIME_ENV` string → Config | `docker`인 경우에만 경로 기본값 변경. 나머지 기본값·설정 필드와 YAML 이름은 C-01. |
| 설정 소스 | file, flag, 환경변수 | file 경로는 flag `traefik.configfile` 우선, 없으면 `TINYAUTH_CONFIGFILE`. env prefix는 `TINYAUTH_`. 지원 파일 확장자와 확인된 flag·env 변환은 R-01. 전체 decoder 경계는 U-01. |
| RuntimeConfig | 파생 객체 | AppURL, CookieDomain, UUID, cookie 이름, local users, OAuth whitelist/providers와 표시용 provider 목록. cookie 이름은 hostname에서 만든 UUID 앞 8자 접미사. |
| listener | server address/port 또는 socketPath | socketPath가 비어 있지 않으면 Unix socket, 아니면 TCP. 기본 TCP 주소 `0.0.0.0:3000`. |

### 1.4 행동 규칙과 남은 질문

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 프로세스 시작 | 기본값에 file → flag → env 순으로 loader를 시도하되 처음 적용된 loader에서 멈춘다. 따라서 여러 소스를 병합하지 않는다. file 경로가 있으면 `.toml`, `.yml`, `.yaml`, `.json`을 해석하고 다른 확장자는 오류다. file 경로가 없으면 flag를 시도하며 인자가 없으면 건너뛴다. flag도 적용되지 않으면 env를 시도한다. loader 오류는 즉시 반환한다. flag는 `-`/`--` 이름에 `=값` 또는 다음 인자를 받으며 bool/pointer는 값 생략 시 true다. 반복된 slice flag는 쉼표로 연결하고 다른 중복은 마지막 값을 사용한다. env 후보는 Config의 root 필드명에 `TINYAUTH_`를 붙인 대문자 prefix로 대소문자 구분해 선별하고, decoder는 key를 소문자로 바꾼 뒤 `_`를 `.`으로 바꾼다. | 코드 확인 |
| R-02 | root 실행 | Validate 오류가 있으면 시작하지 않고, 경고는 출력 후 계속한다. 현재 Validate는 experimental 변경, subdomains 비활성, legacy sub 활성에 경고한다. | 코드 확인 |
| R-03 | runtime 준비 | AppURL 파싱 오류, session max lifetime이 0이 아니고 expiry보다 작음, 사용자·whitelist 로딩 오류, 예약된 OAuth provider ID, cookie domain 계산 오류는 기동을 중단한다. 사용자와 whitelist는 설정값 뒤에 파일의 비어 있지 않은 줄을 순서대로 추가하며 파일 읽기 실패는 오류다. 사용자 문자열은 `username:password[:totpSecret]`이며 각 부분을 trim하고 빈 부분이나 추가 구분자는 거부한다. 각 OAuth provider의 secret은 직접 값 우선, 그 외 파일의 첫 비어 있지 않은 줄이며 읽기 실패는 빈 값이다. 이름이 비면 google/GitHub 고정 이름 또는 ID 첫 글자를 대문자로 쓰고 redirect URL이 비면 정규화 AppURL에 `/api/oauth/callback/`과 ID를 붙인다. 상세는 C-04~C-06. | 코드 확인 |
| R-04 | 서비스 구성 | store와 logger/config/runtime/context를 DI에 제공하고 policy, label provider 및 서비스들을 구성한다. label provider는 `none`, `docker`, `kubernetes`, `auto`를 받으며 auto는 Kubernetes 환경변수가 있으면 Kubernetes, 없으면 Docker다. provider 초기화 실패는 경고 후 provider 없이 계속하지만 잘못된 선택은 오류다. | 코드 확인 |
| R-05 | 인증 provider 목록 구성 | OAuth provider를 이름순 정렬하고 사용 가능한 Local, LDAP를 그 순서로 뒤에 추가한다. 목록이 비면 오류다. 라우터는 recovery, context, UI, logging middleware와 controller들을 설치한다. | 코드 확인 |
| R-06 | 기동 후 | 일반 세션 만료 정리는 30분마다 수행하며 실패해도 기록 후 계속한다. analytics enabled면 12시간마다 UUID와 version을 heartbeat endpoint로 POST한다. 30초 timeout이며 실패는 기록 후 다음 주기를 기다린다. | 코드 확인 |
| R-07 | listener | socketPath가 있으면 기존 경로가 존재할 때 제거 후 Unix listen, 그 외 TCP listen. 오류는 Setup에서 반환한다. | 코드 확인 |
| R-08 | SIGINT 또는 SIGTERM | context 취소 후 ding이 종료를 기다린다. listener shutdown은 새 context에 5초 제한을 두고 실패를 기록한 다음 listener를 닫는다. DB는 마지막 단계에서 닫고 실패를 기록한다. | 코드 확인 |
| R-09 | DB 생성 후 DI·서비스·provider 목록·router 초기화 오류 또는 listener 오류 | Setup이 오류를 즉시 반환한다. 이 분기에는 명시적 cancel 또는 ding.Wait 호출이 없어 등록된 종료 작업을 기다리지 않는다. | 코드 확인 |

- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-01 | paerser의 모든 복합 구조, 충돌·잘못된 입력과 파일별 형 변환 경계는 무엇인가? | 확인한 기본 문법 외의 복합 설정을 독립 구현할 때 결과가 달라질 수 있다. | 고정 dependency의 parser metadata/fill과 file node 변환 전체를 추적하고 경계 사례를 실행한다. |

- 확인 한계: 서버와 외부 provider, paerser decoder를 실행하지 않았다. paerser 고정 버전 소스는 일부만 추적했다. 종료 순서의 ring 의미는 ding 라이브러리 내부를 확인하지 않고 원본 주석을 따른다.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `internal/model/config.go:9-360` `DetectRuntimeEnv`, `NewDefaultConfiguration`, `Config` | 기본값·설정 필드와 YAML tag | R-01 |
| C-02 | `internal/bootstrap/service_bootstrap.go:72-143` `getLabelProvider` | 선택과 실패 처리 분기 | R-04 |
| C-03 | `internal/model/constants.go:3-26` | prefix, heartbeat host, cookie 이름, shutdown timeout 상수 | R-01, R-03, R-06, R-08 |
| C-04 | `internal/utils/app_utils.go:17-103` `SafeParseAppURL`, `GetCookieDomain` | URL 정규화와 public suffix 검증·cookie domain | R-03 |
| C-05 | `internal/utils/user_utils.go:12-74`, `internal/utils/string_utils.go:32-68`, `internal/utils/fs_utils.go:5-16` | 사용자 및 목록 파싱과 파일 오류 | R-03 |
| C-06 | `internal/utils/security_utils.go:20-48,110-113`, `internal/utils/string_utils.go:7-12` | secret·UUID·이름 변환 | R-03 |

### 1.6 수락 사례

출처: 모두 구현에서 도출.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | `RUNTIME_ENV=docker` | 기본 DB 경로는 `/data/tinyauth.db`, resources는 `/data/resources`다. |
| T-08 | R-01 | 유효한 config file과 상충하는 환경변수가 함께 주어짐 | file 적용 후 loader 순회 중단; 환경변수는 적용하지 않는다. |
| T-02 | R-03 | session expiry 100, max lifetime 50 | 서비스 시작 전 오류를 반환한다. |
| T-03 | R-04 | label provider `auto`, `KUBERNETES_SERVICE_HOST` 비어 있음 | Docker provider를 선택한다. |
| T-04 | R-07 | socketPath가 지정되고 기존 경로 제거 실패 | listener 생성 전에 오류를 반환한다. |
| T-05 | R-03 | 직접 whitelist `[" a "]`, 파일에 `b`와 빈 줄 | `a`, `b` 순으로 추가하고 빈 줄은 무시한다. |
| T-06 | R-03 | provider secret 직접값은 비어 있고 파일을 읽을 수 없음 | 오류 없이 빈 secret을 사용한다. |
| T-07 | R-03 | AppURL `https://Login.Example.com:8443/path`, subdomains 활성 | 정규화 AppURL은 `https://login.example.com:8443`, cookie domain은 `example.com`이다. |

## 2부. 근거

### 2.1 요구사항별 근거

| R-ID / T-ID | 근거 (repo@SHA) | 확인 방법·한계 |
|---|---|---|
| R-01, T-01 | `cmd/tinyauth/tinyauth.go:18-33`; `internal/utils/loaders/loader_file.go:13-38`, `loader_flag.go:12-21`, `loader_env.go:14-24`; C-01, C-03 | 로더 등록·본문과 아래 고정 dependency의 CLI·decoder 코드를 확인했다. |
| R-02 | `cmd/tinyauth/tinyauth.go:33-42`; `internal/model/config.go:364-386` | 경고·오류 분기 확인. |
| R-03, T-02, T-05, T-06, T-07 | `internal/bootstrap/app_bootstrap.go:90-181`; C-03~C-06 | 호출 순서와 helper의 파싱·파일 오류를 대조했다. URL은 IDNA와 public suffix 라이브러리의 고정 의존성을 사용한다. |
| R-04, T-03 | `internal/bootstrap/app_bootstrap.go:183-237`; `internal/bootstrap/service_bootstrap.go:11-69`; C-02 | DI 구성·provider 분기 확인. |
| R-05 | `internal/bootstrap/app_bootstrap.go:239-285`; `internal/bootstrap/router_bootstrap.go:20-135` | 등록 및 목록 조립 확인. |
| R-06 | `internal/bootstrap/app_bootstrap.go:287-295,326-408`; C-03 | ticker와 실패 분기 확인. |
| R-07, T-04 | `internal/bootstrap/router_bootstrap.go:141-193`; `internal/bootstrap/app_bootstrap.go:297-321` | listener 선택·오류 경로 확인. |
| R-08 | `internal/bootstrap/app_bootstrap.go:31-35,69-81,190-200,311-317`; `internal/bootstrap/router_bootstrap.go:195-219`; C-03 | 종료 단계 주석과 구현 확인. 외부 ding 내부 미확인. |
| R-09 | `internal/bootstrap/app_bootstrap.go:183-200,217-237,270-285,311-323` | DB 종료 작업 등록 이후 오류 반환과 listener error 분기 확인. |

### 외부 dependency 근거

`github.com/tinyauthapp/paerser`는 `go.mod:23`의 `v0.0.0-20260410140347-85c3740d6298`, 원본 commit `85c3740d6298b452646ce740268e187a160693cb`다. `go mod download` 결과 checksum이 `go.sum:324`와 일치했다. 로컬 Go module cache의 `cli/commands.go:104-133`(첫 성공 후 중단), `file/file.go:19-37,45-64`(파일 형식), `flag/flagparser.go:43-120`(flag), `env/filter.go:11-23,36-62` 및 `env/env.go:21-36`(환경변수)을 읽었다. 해당 소스는 대상 repo 내부가 아닌 외부 dependency다.

### 2.4 검토 기록

- 방식: 독립 교차 검토(읽기 전용). 상태 변경·오류 관련 주장과 호출자·기본값을 대조했다.
- 대조한 R-ID: R-02~R-07 일치, R-09 초기화 실패 경로 누락을 수정.
- 대조하지 않은 R-ID: R-01의 외부 decoder 전체 경계는 U-01로 남음. R-08의 종료 순서는 외부 ding 구현 미확인으로 판단 불가.
- U-02 후속 확인: C-04~C-06의 repo helper 및 호출 경계를 추적해 해소했다.
- 재구현: 미수행.
