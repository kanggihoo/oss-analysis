---
sha: "2107c767942af0e3b15c387f6ef3509179c5e91d"
created: 2026-12-01
updated: 2026-12-01
sources:
  - skills/last30days/SKILL.md
  - skills/last30days/references/setup-wizard.md
  - skills/last30days/references/reddit-session.md
  - skills/last30days/references/research-runbook.md
  - skills/last30days/scripts/last30days.py
  - skills/last30days/scripts/lib/setup_wizard.py
  - skills/last30days/scripts/lib/env.py
  - skills/last30days/scripts/lib/cookie_extract.py
  - skills/last30days/scripts/lib/chrome_cookies.py
  - skills/last30days/scripts/lib/safari_cookies.py
  - skills/last30days/scripts/lib/sqlite_snapshot.py
  - skills/last30days/scripts/lib/agentcookie.py
  - skills/last30days/scripts/lib/chrome_cdp.py
  - skills/last30days/scripts/lib/doctor.py
  - skills/last30days/scripts/lib/health.py
  - skills/last30days/scripts/lib/permission_preflight.py
  - skills/last30days/scripts/lib/pipeline.py
  - skills/last30days/scripts/lib/backends.py
  - skills/last30days/scripts/lib/prescriptions.py
  - skills/last30days/scripts/lib/rust_accel.py
  - skills/last30days/scripts/lib/trustpilot.py
  - skills/last30days/scripts/lib/digg.py
  - skills/last30days/scripts/lib/brightdata.py
  - skills/last30days/scripts/lib/telegram.py
  - skills/last30days/scripts/lib/reddit_health.py
  - skills/last30days/scripts/lib/grok_x.py
  - skills/last30days/scripts/lib/xurl_x.py
  - skills/last30days/scripts/lib/grok_audit.py
  - skills/last30days/scripts/box_chrome_login.py
depends: []
status: draft
---

# 온보딩 · 세션 동의 · 진단

> 첫 실행 사용자에게 동의를 받아 설정 파일과 외부 CLI를 준비하고, 동의가 있을 때만 browser login cookie를 읽으며, source별 설정·실행 상태를 `doctor`·`--diagnose`·`--preflight`로 보여 준다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

1. skill이 전역 설정 파일을 grep해 첫 실행, Reddit session 질문 필요, 완료 중 하나로 분기한다.
2. 첫 실행이면 host(모델)가 환영 문구와 설정 방식을 제시하고, browser cookie를 읽기 전에 X 동의를 묻는다. Reddit login은 별도 질문이다.
3. host가 답에 맞는 `setup` subcommand를 실행한다. engine은 질문하지 않고 cookie 탐색, CLI 설치, 설정 기록만 한다.
4. ScrapeCreators key를 원하면 `--github-start` / `--github-poll` device flow로 받아 저장하고, 유료 source를 `INCLUDE_SOURCES`로 켠다.
5. 이후 조사 run마다 설정 로더가 동의 상태에 따라 cookie를 메모리에만 읽는다.
6. `doctor`는 source별 설정 상태에 직전 run 결과와 제한된 live probe를 겹쳐 4상태로 보고한다.

### 1.2 범위·통합 지점

- 제공: 첫 실행 판정과 대화 절차, 설정 계층 로딩, secret 안전 저장, X·Truth Social·Reddit cookie 동의와 탐색 순서, extra host의 X login 보조, GitHub device 가입, 자동 설치, `doctor`·`--diagnose`·`--preflight`.
- 제외(경계만 정의):

| 항목 | 이유 | 경계 |
|---|---|---|
| X backend 선택·failover | [x-collection](x-collection.md) | 이 기능은 `AUTH_TOKEN`·`CT0`와 출처 label, browser failover 상태를 config에 채움 |
| Reddit session을 쓰는 요청 | [reddit-collection](reddit-collection.md) | 이 기능은 gate와 cookie 읽기까지 |
| source 수집 module이 소유한 상태 판정(trustpilot·digg·brightdata·grok·xurl·reddit_health)의 내부 | 각 source 기능 | 이 기능은 R-40~R-43에 적은 반환값만 씀 |
| X backend 가용성(`x_backend_chain`) | [x-collection](x-collection.md) | 순서 있는 backend 목록. 비면 X 자격 없음 |
| brief 자동 보관 hook 설치(`--install-hooks`) | 13행 | `setup`의 하위 flag로 dispatch만 |
| 조사 실행의 plan·handle 해석 | [resolve-planning](resolve-planning.md) | |
| API-key proxy, hosted backend | 별도 실행 경로 | hosted면 cookie를 읽지 않음 |

- 외부 의존: browser의 cookie 저장소(SQLite, Safari binary), macOS Keychain(`security`), `pass`, `agentcookie` CLI, Chrome DevTools Protocol endpoint, ScrapeCreators device API, `brew`·`npx`, 각 source의 CLI. 실패하면 대체로 "그 경로 없음"으로 내려간다.
- 소유 상태·부작용:
  - 파일: 전역 `.env`(`~/.config/last30days/.env`, `LAST30DAYS_CONFIG_DIR`로 변경, 빈 문자열이면 파일 없음), device flow handle, `doctor-cache.json`. 모두 소유자 전용 권한.
  - 설치: yt-dlp, Printing Press CLI 4종, Rust core binary.
  - 메모리: cookie 값. engine은 cookie 값을 파일에 쓰지 않는다.
  - 기타: macOS clipboard, 기본 browser 열기, cookie DB의 임시 사본(읽은 뒤 삭제).

### 1.3 인터페이스와 데이터 의미

**subcommand** (topic 단어가 정확히 `setup`/`doctor`일 때. 같은 단어를 조사하려면 `--research-only`)

| 명령 | 동작 |
|---|---|
| `--welcome` | engine 소유 환영 문구 출력 |
| `--resolve-browser-consent` | `granted` / `not-granted` 한 줄 |
| `setup [--allow-browser-cookies \| --use-recorded-browser-consent]` | 자동 설정 |
| `setup --reddit-session` / `--no-reddit-session` | Reddit 답 기록(+탐색). JSON |
| `setup --github-start` / `--github-poll` / `--github` / `--device-auth` | ScrapeCreators 가입. JSON |
| `setup --store-key <NAME>` | stdin 한 줄을 해당 key로 저장 |
| `setup --openclaw` | 도구·key 유무 JSON (cookie 안 읽음) |
| `doctor [--json] [--cached] [--postmortem] [--probe]` | 상태 보고. 항상 exit 0 |
| `--diagnose` | provider·source 가용성 JSON |
| `--preflight` | 이 설정이 읽고 쓰고 접속할 것의 보고 |
| `--no-browser-cookies` | 이번 호출의 모든 cookie 읽기 차단 |

**설정 키**

| 키 | 의미 |
|---|---|
| `SETUP_COMPLETE` | 온보딩 완료 표시 |
| `BROWSER_CONSENT` | cookie 동의. 없음(미정)과 거절은 다름. 값이 있는데 truthy(`1`/`true`/`yes`/`on`)가 아니면 거절 |
| `FROM_BROWSER` | 없음·`off`: 읽지 않음. browser 이름, comma 목록, `auto` |
| `LAST30DAYS_X_COOKIE_ACCESS_DENIED` | 직전 setup에서 거부당한 browser 목록 또는 `none` |
| `REDDIT_BROWSER_CONSENT`, `REDDIT_FROM_BROWSER`, `REDDIT_SESSION_OFFERED` | Reddit session 동의·browser·질문 여부 |
| `LAST30DAYS_SCHEDULED_RUN`(process env만), `LAST30DAYS_REDDIT_SESSION_SCHEDULED` | 예약 실행과 그 허용 |
| `AGENTCOOKIE`, `AGENTCOOKIE_CONFIG`, `BROWSER_CDP_URL` | 추가 cookie 경로 |
| `LAST30DAYS_HOST=grok-bot` | cookie를 읽지 않는 official-only host |
| `INCLUDE_SOURCES` / `EXCLUDE_SOURCES` | source opt-in / 제외 |
| `LAST30DAYS_TRUST_PROJECT_CONFIG` | 프로젝트 `.claude/last30days.env` 신뢰 |
| `LAST30DAYS_DOCTOR_TTL`(기본 900), `LAST30DAYS_DOCTOR_PROBE_TIMEOUT`(기본 10) | 초 단위 |
| `LAST30DAYS_SKIP_KEYCHAIN`, `LAST30DAYS_KEYCHAIN_ALIASES`, `LAST30DAYS_PASS_PREFIX` | secret store 제어 |

**browser 이름**: `firefox`, `safari`, `chrome`, `brave`, `edge`, `vivaldi`, `opera`, `arc`, `dia`, `chromium`. Safari와 Chromium 계열의 직접 추출은 macOS만, Firefox는 macOS·Linux·Windows(+WSL의 Windows Firefox).

**cookie 대상**: X `.x.com`의 `auth_token`·`ct0`, Truth Social `_session_id`, Reddit `.reddit.com`의 `reddit_session`(전용 동의).

**doctor source record**: `tier`(`ok`/`warn`/`error`/`off`), `status`, `mode`, `backends`, `active_backend`, `fix`, `requires`, `note`, `detail`, `pin_var`, `pin_flag`, `pinned`, `run_outcome`, `audit_state`(`working`/`unverified`/`not-working`/`could-be-on`), optional `cli`, `backups`, `comments`, `probe`, `paths`.

**doctor report**: `engine_version`, `config`, `setup`(`setup_complete`, key별 존재 bool — 값은 없음), `rust_core`, `brief_capture_hooks`, `permissions`, `sources`, `mode`(`config`/`probe`), `run_evidence`, `generated_at`, `from_cache`.

### 1.4 행동 규칙

"코드 확인"은 정적 읽기다. 실행·browser·네트워크 확인은 하지 않았다.

**대화 절차 (지시 문서. engine이 강제하지 않음)**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 새 조사·discovery 전 | 전역 `.env`만 보고 `FIRST_RUN_DETECTED`(`SETUP_COMPLETE=true` 없음) / `1`(Grok Bot이거나 Reddit 관련 key·`FROM_BROWSER=off` 있음) / `REDDIT_OFFER`. 첫 실행 표시가 나와도 wizard는 process env·project·Keychain·pass·host 자격까지 보고 설정이 필요한지 정함. library·queue·기존 결과 후속 요청은 건너뜀 | 코드 확인(지시 문서) |
| R-02 | 첫 실행 | host 종류별 한 흐름: 질문 modal이 있는 host(환영 문구를 질문 안에 넣고 Auto/Manual/Skip), modal 없는 host(`--welcome` 원문 전달 후 대화), Grok Bot(X 도구 확인 → 없을 때만 backup key → 평범한 `setup`). Manual은 기존 `.env`를 덮지 않고 append하며 마지막에 `SETUP_COMPLETE=true` | 코드 확인(지시 문서) |
| R-03 | X cookie 동의 | 먼저 `--resolve-browser-consent`. `granted`면 `setup --use-recorded-browser-consent`로 재사용. 아니면 질문하고, yes → `setup --allow-browser-cookies`, no → `FROM_BROWSER=off`를 붙인 `setup`. 무응답·skip은 동의가 아님. Modal의 "Skip for now"는 `setup` 없이 `SETUP_COMPLETE=true`, `BROWSER_CONSENT=false`를 직접 씀 | 코드 확인(지시 문서) |
| R-04 | 조사 주제가 대기 중인데 cookie를 거절하거나 skip | 같은 run에서 cookie 없이 조사를 먼저 끝내고, 미룬 ScrapeCreators 제안과 source 선택을 이어서 함. 첫 주제 선택은 생략 | 코드 확인(지시 문서) |
| R-05 | Reddit 질문 | X 답 뒤 또는 `REDDIT_OFFER`에서 정해진 문구로 한 번. 어느 답이든 `setup --(no-)reddit-session`. Grok Bot에서는 묻지 않음 | 코드 확인(지시 문서) |
| R-06 | key 저장 후 | 권장(TikTok·Instagram과 댓글, YouTube 댓글) 또는 전체(+Threads, Pinterest)를 `INCLUDE_SOURCES`에 append | 코드 확인(지시 문서) |
| R-07 | 수리 요청 | 해당 수동 안내만 수행. 진단 결과는 설치·browser 실행·cookie 읽기·설정 쓰기의 승인이 아님. `SETUP_COMPLETE`를 새로 쓰지 않음 | 코드 확인(지시 문서) |

**설정 로딩과 cookie 정책**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-08 | 설정 로딩 | 우선순위: process env > 신뢰된 project `.env` > 전역 `.env` > Keychain > pass. 대부분의 key에서 빈 env 값은 없는 것으로 봄. project 파일은 process env, 전역 파일, 호출자 정책 중 하나가 신뢰를 줄 때만 읽고 자기 자신은 신뢰를 줄 수 없음. project 탐색은 cwd부터 git root·home까지, symlink 거절. `${user_config.*}` 미치환 값은 없는 것으로 하고 이름을 보고. 256 KiB 초과·일반 파일 아님·읽기 실패는 빈 설정 | 코드 확인 |
| R-09 | `.env` 줄 | `#` 주석·빈 줄 무시, `export ` 접두 허용, 값 뒤 공백+`#` 주석 제거, 한 겹 따옴표 제거. 빈 값은 두 key를 빼고 버림. POSIX에서 타인이 읽을 수 있으면 경고 | 코드 확인 |
| R-10 | CLI 호출의 cookie mode | `--no-browser-cookies` → `off`. `--diagnose`·`--preflight`·`doctor`·cached report·library·queue → `plan_only`(안 읽음). `setup`은 자동 설정이고 새 동의 flag 또는 기록 재사용일 때만 `read`. mock·finalize·잘못된 조합·hosted → `off`. plan 없는 agent run(곧 거절됨) → `plan_only`. 그 밖의 조사 → `read` | 코드 확인 |
| R-11 | secret store(Keychain·pass) | mock·cached·library·queue·hosted·잘못된 호출, `setup`의 GitHub·Reddit flag에서는 읽지 않음. 진단 계열과 `--openclaw`는 읽음. `--store-key`와 hook flag는 설정 로딩 전에 처리 | 코드 확인 |
| R-12 | 거절 | `FROM_BROWSER=off` 또는 truthy가 아닌 `BROWSER_CONSENT`가 있으면 native·CDP·sidecar 탐색을 전부 막음. 직접 준 `AUTH_TOKEN`·`CT0`·API key는 그대로 사용. Grok Bot host는 `LAST30DAYS_X_BACKEND=bird` pin이 없으면 모든 domain 탐색 안 함 | 코드 확인 |
| R-13 | 읽을 browser | `FROM_BROWSER` 없음·`off`·모르는 값 → 없음(모르는 값은 경고). 목록은 아는 이름만 주어진 순서로. `auto`는 firefox, safari 뒤에 Chromium 계열 | 코드 확인 |
| R-14 | `read` mode의 X 자격 | 순서: 이미 있는 완전한 pair 유지 → (extra host) agentcookie → (Mac mini + browser 선택) native → (extra host, CDP 허용) CDP → native(앞에서 안 했을 때). extra host는 `AGENTCOOKIE=on`, Linux, Mac mini, agentcookie role이 `sink`인 macOS. 기록 동의 요구 정책에서 동의가 없으면 mode를 `off`로. 읽은 값은 config에만 두고 출처 label을 남김 | 코드 확인 |
| R-15 | native 추출 | domain별로 이미 있는 값은 건너뜀. browser 순서대로 시도해 완전한 pair에서 멈추고, 없으면 첫 부분 결과. 서로 다른 browser 값은 섞지 않음. 비어 있는 key만 채움. 권한 거부 때 일부만 필요하면 빠진 이름만 재시도. X pair가 끝내 불완전하고 거부가 있었으면 해결 안내 출력. X pair를 browser에서 얻으면 남은 browser 목록을 failover 상태로 저장 | 코드 확인 |
| R-16 | X가 session 거절(failover 요청) | 현재 token을 거절 목록에 넣고 남은 browser를 하나씩 읽어 거절된 적 없는 완전한 pair로 교체. deadline 2초 미만·cancel이면 중단. deadline이 있으면 읽기를 별도 thread로 하고 초과 시 포기 | 코드 확인 |
| R-17 | Firefox 읽기 | `profiles.ini`의 `Install*` Default → `Default=1` → 첫 존재 profile → directory scan. 기본 profile이 불완전하면 다른 profile 탐색. DB는 WAL 포함 snapshot 사본에서 읽고 만료 cookie 제외(schema 16 이상이거나 값이 10^11 이상이면 millisecond), 한 scope(host·path·partition) 안에서만 pair 구성. 같은 이름의 후보는 secure → httponly → 요청 host 일치 → 만료 없음 또는 가장 늦은 만료 순, scope는 완전함 → 비partition → path `/` → 전부 secure → 전부 httponly 순. Linux WSL은 native에 없으면 Windows Firefox | 코드 확인 |
| R-18 | macOS Chromium | profile 후보는 `Default` → base directory → `Profile N`(최근 수정 순), 각각 `Network/Cookies` → `Cookies`. 모든 이름이 나온 첫 profile을 채택. 하나도 완전하지 않으면 권한 거부가 있었을 때 `PermissionError`, 없으면 첫 부분 결과. profile 안에서는 만료되지 않은 두 host(`x.com`, `.x.com`)만 보고, scope(host·path·partition)별로 완전함 → 비partition → cross-site 아님 → path `/` → 전부 secure → 전부 httponly 순. 평문 `value`가 있으면 사용, `v10`은 Keychain의 `<browser> Safe Storage` 암호(10초 timeout, 필요할 때 한 번)로 복호(C-05). 그 밖의 암호 형식은 건너뜀. Windows·Linux의 Chromium은 지원 안 함 | 코드 확인 |
| R-35 | Safari | sandbox 경로 → 구 경로의 `Cookies.binarycookies`를 읽음. magic과 page 수를 검사해 parse. 만료·path를 보지 않고, 요청 domain과 그 subdomain의 같은 이름은 뒤에 나온 값이 덮음. 모든 이름이 있는 파일을 우선하고, 거부가 있었으면 안내 후 `PermissionError`, 아니면 첫 부분 결과 | 코드 확인 |
| R-19 | agentcookie | `off`나 거절이면 안 씀. `AGENTCOOKIE=on`이면 사용, 아니면 browser pin이 없고 `BROWSER_CONSENT` truthy일 때만. `agentcookie cookies --domain .x.com --json`(10초). 완전한 pair만 | 코드 확인 |
| R-20 | CDP | 거절이 없고, `BROWSER_CONSENT` truthy 또는 (동의 미기록이면서) `FROM_BROWSER`에 `auto`/Chromium 이름. endpoint는 `BROWSER_CDP_URL`만, 없으면 loopback 18800 → 9222+`DISPLAY` 번호. loopback만, redirect·proxy 금지, Chrome page target 필요. `Network.getAllCookies`에서 x.com 우선의 같은 scope pair만 | 코드 확인 |
| R-48 | extra host(R-14)의 X login 보조 script `box_chrome_login.py` | engine의 `setup`과 별개다. official-only host와 extra가 아닌 host에서는 아무것도 띄우지 않는다. extra host에서 `box-chrome`이 PATH에 있고 `--exec`이면 소유자 전용(POSIX 0700) profile directory를 확인한 뒤 debug port 18800으로 x.com login 창을 띄운다. `--exec`이 없으면 실행 방법만 출력한다. `box-chrome`이 없으면 띄우지 않고 직접 띄운 debugging Chrome을 `BROWSER_CDP_URL`로 지정하라고 안내한다. script는 cookie를 읽지 않고 `.env`를 쓰지 않는다. 지시 문서는 host가 로그인 화면을 조작하지 않고 사람에게 넘긴 뒤 CDP(R-20)로 읽게 한다 | 코드 확인(지시 문서 부분 포함) |
| R-21 | Reddit session gate | 순서: 전역 거절(단 Reddit yes가 있으면 `BROWSER_CONSENT` 거절은 무시, `FROM_BROWSER=off`와 non-read mode는 차단) → Grok Bot → hosted → 예약 실행(허용 key 없으면) → Reddit 동의 → 기록된 browser. 통과해야 `reddit_session`을 그 browser 하나에서 읽음. Windows는 Firefox만(`unsupported-encryption`) | 코드 확인 |

**setup 명령**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-22 | `setup`(자동) | `--use-recorded-browser-consent`인데 기록 동의가 없으면 `not-granted`만 출력하고 exit 0, 설치·쓰기 없음. cookie scan은 허용됐을 때만, `FROM_BROWSER`가 없으면 Chromium 계열 → firefox → safari 순, Reddit 제외, 완전한 pair만 "찾음". yt-dlp는 있으면 유지, Windows는 안내만, `brew`가 있으면 설치(120초). Digg·arXiv·Techmeme·Yahoo Finance CLI는 `npx` 설치(300초), PATH에 보일 때만 active. 어느 설치 실패도 setup을 중단하지 않음 | 코드 확인 |
| R-23 | `setup` 결과 저장 | `SETUP_COMPLETE=true`와, 성공한 browser가 있고 `FROM_BROWSER`가 없을 때 그 목록(`firefox-wsl`→`firefox`)을 추가. **`BROWSER_CONSENT`는 이번 호출의 새 동의 flag 여부로 덮어씀(평범한 `setup`은 `false`)**. 기록 재사용 호출은 보존. scan을 시도했으면 거부 browser 표시 갱신. 저장 실패는 exit 1 | 코드 확인 |
| R-24 | Reddit setup | Grok Bot이면 `unavailable`(쓰기 없음). 아니면 `REDDIT_SESSION_OFFERED=true`와 동의 값을 교체 저장. no → `declined`. yes → `FROM_BROWSER=off`면 `vetoed`. 기록 browser → chrome … safari 순으로 첫 `reddit_session`에서 browser 이름 저장 후 `found`, 없으면 `not-found`+browser별 상태. `--no-browser-cookies`와 yes, 두 flag 동시 지정은 exit 2 | 코드 확인 |
| R-25 | secret 쓰기 | 새 파일은 0600, symlink·비정규 파일 거절. 같은 key에 값이 있으면 기본은 보존, `replace`면 원자적 교체(중복 줄 병합, `export` 유지), 빈 값 줄은 채움. 줄바꿈·NUL이 든 값, 잘못된 key 이름 거절. `--store-key`는 허용 key만, stdin 한 줄(64 KiB), 값은 출력 안 함, exit 0/1/2 | 코드 확인 |
| R-26 | GitHub device flow | 저장된 ScrapeCreators key가 있으면 `already_registered`. 코드 요청 → user code `XXXX-XXXX` 형식과 `https://github.com/login/device` URI 검증 → macOS면 clipboard → handle(0600) 저장 → code 출력 → browser 열기. poll은 interval 1~30초, 최대 300초, `slow_down`은 +2초, `expired_token`·`access_denied`는 실패. 성공 후 profile을 5xx만 3회 재시도. 실패 reason은 `no_api_key`·`upstream_error`·`http_error`·`request_failed`로 구분. poll 종료 시 handle 삭제. redirect 거절. 출력의 key는 성공·실패 모두 mask하고 성공이면 저장해 `persisted`를 보고 | 코드 확인 |

| R-36 | `setup`의 사람용 요약(stderr) | 찾은 cookie의 source와 browser, X 거부 browser와 해결 안내, X를 못 찾으면 로그인·수동 key 안내(Firefox를 봤으면 private mode 주의). yt-dlp·Digg·arXiv·Techmeme·Yahoo Finance는 설치 action별 한 줄(off-PATH면 추가할 directory, 낡은 CLI면 upgrade 명령). Bright Data, Rust core 상태. official-only host는 중립 note만 쓰고 browser 언급 안 함 | 코드 확인 |
| R-37 | Bright Data 상태 | `already_installed`·`installed_off_path`·`not_installed`. 설치하지 않음. `engine_active`는 PATH에 있고 API key나 credential 파일이 있을 때만 | 코드 확인 |
| R-38 | Rust core 설치(`setup`, `--openclaw`) | `LAST30DAYS_ENGINE=python`이면 `disabled`. managed 위치가 아닌 binary가 있으면 그대로 `already_installed`, managed는 version stamp가 맞을 때 유지. 지원 platform이 아니면 `unsupported_platform`. skill version의 release에서 checksum 파일과 binary를 HTTPS로 받아 SHA-256과 실행 handshake를 확인한 뒤 원자적으로 교체. 실패는 `install_failed`이며 기존 binary 유지, 예외를 올리지 않음 | 코드 확인 |

**진단**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-27 | `doctor` report | source별 builder를 최대 8개 병렬, 순서는 고정. builder 예외는 그 source만 `error`. `EXCLUDE_SOURCES`는 `excluded`(off). status→tier: ok→ok, degraded→warn, opt-in·unconfigured·excluded→off, missing·broken·timeout·error→error | 코드 확인 |
| R-28 | audit 상태 | tier error·warn → `not-working`, off → `could-be-on`. tier ok는 1시간 이내 직전 run 결과 우선(`ok`·`no-results`→`working`, `partial`·`skipped-unconfigured`→`unverified`, 그 외 `not-working`), 다음 probe(부분·일시 거절→`unverified`, 성공→`working`, 실패→`not-working`), 다음 keyless 상시(`hackernews`·`polymarket`·`github`·`library`)→`working`, 나머지 `unverified` | 코드 확인 |
| R-29 | live probe | `--probe`이거나 신선한 run이 없을 때. 무료 HTTP(reddit·hackernews·polymarket·github)와 CLI 의존 source만. 유료·session source는 안 함. source당 deadline. HTTP 5xx·연결 실패는 실패, 그 밖의 4xx는 도달로 봄. Reddit은 403·429도 거절이고 429는 2초 뒤 1회 재시도, 본문 검사와 Arctic Shift 후속 확인 | 코드 확인 |
| R-30 | CLI 의존 probe | PATH에 없으면 `missing`(다른 위치에 있으면 PATH 안내), 실행 실패 `broken`, 시간 초과 `timeout`, exit 0이면 `ok`(낡은 version은 ok + `outdated`) | 코드 확인 |
| R-31 | cache | `--cached`는 schema·설정 fingerprint(비밀 값 없는 존재 bool·pin·switch의 hash)·형태·TTL이 모두 맞을 때만 재사용, 아니면 live. live 결과는 secret 값이 문자열에 없을 때만 저장. 쓰기 실패는 경고 | 코드 확인 |
| R-32 | `--cached` 없는 `doctor` | grok audit 실패 cache와 Reddit 경로 skip을 지움(이번 report에는 그대로 표시) | 코드 확인 |
| R-33 | `--postmortem` | live 점검 없이 마지막 report의 source 결과를 나이와 무관하게 Failed/Partial/Succeeded/Skipped로. 없으면 안내 | 코드 확인 |
| R-34 | `--diagnose`·`--preflight` | cookie 값을 읽지 않고 X probe 없이 가용 source와 provider 존재를 계산. preflight는 설정 출처, secret store, 읽을 browser(조건부 Reddit·extra 경로 포함), 쓰기 위치, 외부 명령, credential 존재, endpoint override(거부된 것 구분)를 내며 할 일이 있으면 `action_needed` | 코드 확인 |

| R-39 | chain source(`reddit`·`x`·`youtube`·`web`)의 backend 선택 | backend마다 probe(유료는 key 존재만. probe 예외는 그 backend만 `error`). pin이 chain에 있으면 그 하나(ok→ok, degraded→warn, 그 외 error). pin이 없으면 opt-in 제외하고 첫 `ok`, 다음 첫 `degraded`, 없으면 error와 첫 backend의 수리 문구. proxy key backend는 뒤로. Reddit은 승자를 정하지 않고 항상 ok이며 조건 설명만(ScrapeCreators key·pin·floor에 따라) | 코드 확인 |
| R-40 | chain 결과를 record로 | ok → `ok`, warn → `degraded`+수리. `web`이 ok가 아니고 host native search(`LAST30DAYS_NATIVE_SEARCH` 또는 `CLAUDECODE`)면 `unconfigured`. error: pin이면 그 backend의 status, 전부 missing이면 `unconfigured`, 아니면 broken → timeout → error 순의 첫 실패 backend. backend probe 조건은 C-14 | 코드 확인 |
| R-41 | X record 보정(순서대로, 해당하면 반환) | active backend가 있으면 "will use". host lane 선언이면 `ok`/`connector`. browser 인증 대기(cookie를 읽지 않고 bird 설치 + `FROM_BROWSER` browser 또는 extra host의 agentcookie) 또는 직전 setup의 거부가 있고 pin 없이 자동 backend가 전부 missing(또는 bird pin이 missing)이면: 거부 → `error`, node 불량 → node 상태, 아니면 `ok`(실행 전 미검증). 다른 backend pin에는 거부 관찰만 덧붙임. agentcookie가 PATH에 있으나 동의 전인 extra host → `opt-in`. 자동 backend가 전부 missing인데 error면 grok·xapi가 있어도 `unconfigured`(off). 설정됐으나 고장난 자동 backend는 error 유지 | 코드 확인 |
| R-42 | 단일 source record | keyless(`hackernews`·`polymarket`·`github`) → ok. `devto`·`v2ex`·`juejin` → `INCLUDE_SOURCES`에 있으면 ok, 아니면 opt-in. ScrapeCreators: `tiktok`·`instagram`은 key면 ok, 없어도 yt-dlp와 discovery가 있으면 ok. `threads`·`pinterest`·`linkedin`·`meta_ads`는 key+opt-in(key 없으면 unconfigured). `telegram`은 channel 목록까지. `perplexity`는 key+opt-in. `bluesky`·`truthsocial`·`deepline`은 자격 유무로 ok/unconfigured. `jobs`·`patents`는 항상 opt-in. `xiaohongshu`는 base 설정+opt-in이면 ok, 아니면 opt-in. `library`는 항상 ok(brief 수 note). youtube는 ok일 때 댓글 불가면 안내를 덧붙임 | 코드 확인 |
| R-43 | CLI source record | 설치 전(PATH·디스크 모두 없음) → opt-in, off-PATH·broken·timeout → 그 status. `digg`: 낡아서 호출 불가면 degraded, 전 주제 검색을 못 하는 version은 ok+upgrade 안내. `amazon`: 설치+credential+opt-in이어야 ok(credential 없으면 unconfigured). `trustpilot`: CLI ok여도 opt-in 필요, browser 금지 설정이면 excluded, 신선한 session(만료 임박 제외)이나 cache된 회사가 없으면 degraded | 코드 확인 |
| R-44 | sub-lane과 Reddit 경로 | `reddit`·`youtube`·`x`·`tiktok`·`instagram`에 backup 무장 여부(와 댓글 가능 여부). Reddit은 session 행(동의·browser·이번 조건에서 실행될지·skip 해제 시각, cookie는 안 읽음)과 `search`·`brave`·`ddg`·`startpage`·`arctic` 행. skip은 `blocked` 기록 후 6시간 | 코드 확인 |
| R-45 | 가용 source(`available_sources`) | `reddit`·`hackernews`·`polymarket`·`github`은 항상. 그 밖은 C-15의 자격·CLI·opt-in 조건. X는 backend가 있거나 envelope·host lane 선언이 있거나 browser 인증 대기+node 정상. 마지막에 `EXCLUDE_SOURCES`(`web`↔`grounding` 별칭) 제거 | 코드 확인 |
| R-46 | `--diagnose` JSON | `providers`, `local_mode`, `reasoning_provider`, `x_backend`, `bird_installed`·`bird_authenticated`·`bird_username`, `x_pending_browser_auth`, `xquik_available`·`xquik_working`·`xquik_status`, `native_web_backend`, `native_search`, `has_scrapecreators`, `has_github`, `brightdata_installed`·`brightdata_authenticated`, `trustpilot_can_run`, `available_sources`, `safe`, `config_source`, `ignored_project_config`·`_keys`, `ignored_endpoint_overrides`, `browser_cookies`(`mode`·`browsers`·`reads_values`), `external_commands`, `credential_destinations`, `local_writes`, `permission_preflight`, 요청 시 `research_backend` | 코드 확인 |
| R-47 | `--preflight`의 쓰기 목록 | 기본은 memory dir의 `report`(계획된 save dir이 있으면 교체, 빈 값이면 제거). persistence를 쓰는 local run이면 `research_cache`(`last-run.json`·`last-report.json`), corpus cache, library index, store가 켜졌으면 DB, 자동 설치가 예정되면 Rust binary(조건부). engine cache dir을 준 호출은 조건부 목록에 `_on_save`로 | 코드 확인 |

- 불변식: cookie 값과 key 원문은 report·doctor cache·setup 출력에 나오지 않는다(R-25, R-26, R-31 범위). `--diagnose`·`--preflight`·`doctor`는 cookie를 읽지 않는다. 네트워크를 전혀 안 쓰는 것은 아니다(doctor의 live probe, Xiaohongshu를 opt-in한 경우의 가용성 확인).
- 미결정: 없음

- 확인 한계: macOS Keychain·browser DB·CDP·ScrapeCreators의 실제 동작은 실행하지 않았다. Windows에서 secret 파일 권한은 POSIX mode로 보장되지 않는다(NTFS ACL 미확인). host 지시 준수는 코드로 알 수 없다.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/last30days/scripts/lib/env.py:152-210`, `skills/last30days/scripts/lib/env.py:237-441`, `skills/last30days/scripts/lib/env.py:629-671` | template 판정, `.env` parser, project 탐색 | R-08, R-09 |
| C-02 | `skills/last30days/scripts/lib/env.py:732-1200` `get_config` | key 목록·기본값·병합·legacy 별칭 | R-08 |
| C-03 | `skills/last30days/scripts/lib/env.py:1235-1375`, `skills/last30days/scripts/lib/env.py:1379-1801` | cookie 순서, 거절, Reddit gate, failover | R-12~R-16, R-21 |
| C-04 | `skills/last30days/scripts/lib/cookie_extract.py:57-512`, `skills/last30days/scripts/lib/cookie_extract.py:660-835`, `skills/last30days/scripts/lib/sqlite_snapshot.py:22-117` | Firefox profile·scope 선택, snapshot | R-17 |
| C-05 | `skills/last30days/scripts/lib/chrome_cookies.py:60-813` | profile 경로, `saltysalt`/1003회/16바이트 PBKDF2-SHA1, IV 공백 16, DB version 24 이상 32바이트 제거 | R-18 |
| C-06 | `skills/last30days/scripts/lib/safari_cookies.py:25-220` | binary cookie parse, host 일치 | R-18 |
| C-07 | `skills/last30days/scripts/lib/agentcookie.py:58-241`, `skills/last30days/scripts/lib/chrome_cdp.py:97-274`, `skills/last30days/scripts/lib/chrome_cdp.py:442-600` | 동의 판정, endpoint 검증, pair 선택 | R-19, R-20 |
| C-08 | `skills/last30days/scripts/last30days.py:4078-4159` `_config_policy_for_args` | mode·secret store 분기 | R-10, R-11 |
| C-09 | `skills/last30days/scripts/lib/setup_wizard.py:50-68` | 환영 문구 원문 | R-02 |
| C-10 | `skills/last30days/references/reddit-session.md:11-29` | 질문 원문과 상태별 안내 | R-05 |
| C-11 | `skills/last30days/scripts/lib/setup_wizard.py:614-877` | secret 저장 | R-23, R-25 |
| C-12 | `skills/last30days/scripts/lib/setup_wizard.py:1174-1630` | endpoint, 검증, redaction | R-26 |
| C-13 | `skills/last30days/scripts/lib/doctor.py:76-133`, `skills/last30days/scripts/lib/doctor.py:2277-2396`, `skills/last30days/scripts/lib/doctor.py:2561-2641` | 상태 상수, fingerprint, probe URL·header | R-27~R-31 |
| C-14 | `skills/last30days/scripts/lib/backends.py:57-908` | backend 순서, probe 조건·문구, 선택 | R-39, R-40 |
| C-15 | `skills/last30days/scripts/lib/pipeline.py:844-1055`, `skills/last30days/scripts/lib/env.py:2202-2259`, `skills/last30days/scripts/lib/env.py:2418-2460` | source별 가용 조건, browser 인증 대기, shortform discovery | R-41, R-45 |
| C-16 | `skills/last30days/scripts/lib/doctor.py:300-1334`, `skills/last30days/scripts/lib/doctor.py:1420-1642` | record 문구, X 보정, sub-lane | R-40~R-44 |
| C-17 | `skills/last30days/scripts/lib/prescriptions.py:39-433` | 수리 문구, official-only 치환 | R-39~R-43 |
| C-18 | `skills/last30days/scripts/lib/setup_wizard.py:489-532`, `skills/last30days/scripts/lib/setup_wizard.py:890-1110`, `skills/last30days/scripts/lib/rust_accel.py:332-540` | 요약문, Bright Data, Rust 설치 | R-36~R-38 |
| C-19 | `skills/last30days/scripts/lib/pipeline.py:2577-2700`, `skills/last30days/scripts/lib/permission_preflight.py:17-522`, `skills/last30days/scripts/last30days.py:645-705` | JSON 필드, preflight 구성·출력 | R-34, R-46, R-47 |
| C-20 | `skills/last30days/scripts/box_chrome_login.py:284-368`, `skills/last30days/scripts/box_chrome_login.py:424-459` | host gate, 실행 recipe, `--exec` 조건 | R-48 |

### 1.6 수락 사례

출처: 모두 구현에서 도출. 실행하지 않았다. browser·네트워크를 대체물로 두면 실제 저장소 형식과 서버 응답은 검증되지 않는다.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-08 | project `.env`에 `LAST30DAYS_TRUST_PROJECT_CONFIG=1`만 있음 | project 파일 무시 |
| T-02 | R-12, R-14 | `BROWSER_CONSENT=false`, `AGENTCOOKIE=on`, Linux | 어떤 cookie 경로도 실행 안 함 |
| T-03 | R-15 | 첫 browser에 `ct0`만, 둘째에 완전한 pair | 둘째의 두 값 사용 |
| T-04 | R-22 | 기록 동의 없이 `--use-recorded-browser-consent` | `not-granted`, 파일 변화 없음 |
| T-05 | R-23 | `BROWSER_CONSENT=true` 상태에서 flag 없는 `setup` | `BROWSER_CONSENT=false`로 바뀜 |
| T-06 | R-21 | `BROWSER_CONSENT=false`, `REDDIT_BROWSER_CONSENT=true`, browser 기록 있음, read mode | gate 통과 |
| T-07 | R-21 | 위 상태 + `FROM_BROWSER=off` | 차단 |
| T-08 | R-25 | 기존 key 값이 있는데 replace 없이 저장 | 기존 값 유지 |
| T-09 | R-26 | profile이 503을 3회 | `upstream_error`, key 저장 없음 |
| T-10 | R-28 | source tier ok, 직전 run `auth-failed`(1시간 이내) | `not-working` |
| T-11 | R-31 | `--cached` 직전에 API key 추가 | live 재실행 |
| T-12 | R-34 | `FROM_BROWSER=auto`에서 `--preflight` | browser 목록은 보이고 값 읽기는 없음 |
| T-13 | R-39 | `XAI_API_KEY`만 있고 pin 없음 | x의 active backend는 `xai`, tier ok |
| T-14 | R-42 | ScrapeCreators key 있음, `threads` opt-in 없음 | `opt-in` |
| T-15 | R-35 | Safari 파일에 `api.x.com`의 `ct0`가 `.x.com` 것 뒤에 있음 | 뒤의 값이 선택됨 |

## 2부. 근거

### 2.1 요구사항별 근거

기준 SHA `2107c767942af0e3b15c387f6ef3509179c5e91d`.

| R-ID / T-ID | 근거 | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/last30days/SKILL.md:118-150` | 지시 문서 |
| R-02~R-04, R-06, R-07 | `skills/last30days/references/setup-wizard.md:1-254` | 지시 문서 |
| R-05 | C-10, `skills/last30days/references/reddit-session.md:1-10` | 지시 문서 |
| R-08, R-09 | C-01, C-02 | `get_config`의 key 목록 일부 구간은 읽지 않음 |
| R-10, R-11 | C-08, `skills/last30days/scripts/last30days.py:4798-4806` | 구현부 |
| R-12, R-13 | `skills/last30days/scripts/lib/env.py:1520-1598` | `x_policy` 본문은 docstring·호출부 기준 |
| R-14 | `skills/last30days/scripts/lib/env.py:1235-1343`, `skills/last30days/scripts/lib/env.py:1185-1189` | 구현부 |
| R-15, R-16 | `skills/last30days/scripts/lib/env.py:1600-1782` | 구현부 |
| R-17 | C-04 | 구현부 |
| R-18 | C-05, `skills/last30days/scripts/lib/safari_cookies.py:96-153`, `skills/last30days/scripts/lib/cookie_extract.py:536-657` | 순수 Python AES fallback 본문은 미열람(표준 AES-128-CBC) |
| R-35 | `skills/last30days/scripts/lib/safari_cookies.py:25-220` | 구현부 |
| R-36~R-38 | C-18, `skills/last30days/scripts/lib/brightdata.py:141-171` | `_verify_binary_executable`, `platform_asset_name` 본문 미열람(C-18 밖) |
| R-39, R-40 | C-14, `skills/last30days/scripts/lib/doctor.py:339-437`, `skills/last30days/scripts/lib/grok_x.py:241-286`, `skills/last30days/scripts/lib/xurl_x.py:260-318`, `skills/last30days/scripts/lib/grok_audit.py:224-256` | 구현부 |
| R-41 | `skills/last30days/scripts/lib/doctor.py:539-791`, `skills/last30days/scripts/lib/env.py:2202-2259` | 구현부 |
| R-42, R-43 | `skills/last30days/scripts/lib/doctor.py:794-1318`, `skills/last30days/scripts/lib/digg.py:295-323`, `skills/last30days/scripts/lib/trustpilot.py:365-395`, `skills/last30days/scripts/lib/trustpilot.py:617-635`, `skills/last30days/scripts/lib/telegram.py:121-126` | 구현부 |
| R-44 | `skills/last30days/scripts/lib/doctor.py:1420-1642`, `skills/last30days/scripts/lib/reddit_health.py:209-225` | 구현부 |
| R-45, R-46 | C-15, C-19 | `diagnose`의 앞 구간과 반환 dict 열람 |
| R-47 | `skills/last30days/scripts/last30days.py:645-705`, `skills/last30days/scripts/lib/permission_preflight.py:180-205` | `render_text`는 미열람 |
| R-19, R-20 | C-07 | 파일 전체 열람 |
| R-48 | C-20, `skills/last30days/references/setup-wizard.md:201-213` | 구현부와 지시 문서. profile directory 검증 함수는 `skills/last30days/scripts/box_chrome_login.py:152-281`까지 열람, 그 앞 helper 일부는 미열람. 실행하지 않음 |
| R-21 | `skills/last30days/scripts/lib/env.py:1421-1513` | 구현부 |
| R-22 | `skills/last30days/scripts/lib/setup_wizard.py:87-242`, `skills/last30days/scripts/lib/setup_wizard.py:301-458`, `skills/last30days/scripts/lib/setup_wizard.py:561-612`, `skills/last30days/scripts/last30days.py:5039-5047` | `health.add_managed_bin_dir_to_path` 미열람 |
| R-23 | `skills/last30days/scripts/last30days.py:5039-5078`, `skills/last30days/scripts/lib/setup_wizard.py:729-807` | `browser_consent=None if args.diagnose or reuse_browser_consent else fresh_browser_consent` |
| R-24 | `skills/last30days/scripts/lib/setup_wizard.py:2157-2220`, `skills/last30days/scripts/last30days.py:5003-5013` | 구현부 |
| R-25 | C-11, `skills/last30days/scripts/last30days.py:3535-3612` | `private_files` 미열람 |
| R-26 | `skills/last30days/scripts/lib/setup_wizard.py:1218-2135`, `skills/last30days/scripts/last30days.py:5014-5038` | 구현부 |
| R-27, R-28 | `skills/last30days/scripts/lib/doctor.py:135-175`, `skills/last30days/scripts/lib/doctor.py:1743-1867`, `skills/last30days/scripts/lib/doctor.py:1351-1417` | 구현부 |
| R-29 | `skills/last30days/scripts/lib/doctor.py:2561-2879` | `skills/last30days/scripts/lib/reddit_health.py:447-486`의 probe URL·본문 검사 포함 |
| R-30 | `skills/last30days/scripts/lib/health.py:550-637` | 구현부 |
| R-31~R-33 | `skills/last30days/scripts/lib/doctor.py:2295-2558`, `skills/last30days/scripts/lib/doctor.py:2882-2981`, `skills/last30days/scripts/lib/doctor.py:2183-2240` | 구현부 |
| R-34 | `skills/last30days/scripts/lib/pipeline.py:2577-2660`, `skills/last30days/scripts/lib/permission_preflight.py:180-405`, `skills/last30days/scripts/last30days.py:4935-4969`, `skills/last30days/scripts/last30days.py:5596-5601` | `diagnose` 후반부는 발췌 |

문서와 구현의 차이

- `diagnose`의 주석은 safe mode가 네트워크를 쓰지 않아야 한다고 하고 doctor의 Xiaohongshu 설명은 "doctor makes no network calls"라고 쓴다. `xiaohongshu`를 opt-in하면 `available_sources`가 `env.is_xiaohongshu_available`을 불러 `/health`와 로그인 상태를 HTTP로 확인한다(`skills/last30days/scripts/lib/pipeline.py:1020-1028`, `skills/last30days/scripts/lib/env.py:2638-2660`). `doctor`도 permissions block에서 `diagnose(safe=True)`를 부른다.

- `setup-wizard.md`의 Manual Setup Guide는 `FROM_BROWSER=auto`의 macOS 순서를 "Firefox·Safari 먼저"라고 쓰고, 동의 질문 문구는 "Chrome 계열 먼저"라고 쓴다. 구현은 둘 다 맞는 상황이 다르다. `FROM_BROWSER=auto`는 firefox·safari 먼저(`env.cookie_extraction_browsers`), `FROM_BROWSER`가 없는 동의 setup은 Chromium 먼저(`run_auto_setup`).
- 환영 문구와 자동 설치 설명에는 StockTwits·Trustpilot이 있으나 `setup`이 설치하는 CLI에는 Trustpilot이 없다(opt-in).
- `setup_wizard.is_first_run`은 `scripts/` 아래 `.py`에서 호출처를 찾지 못했다. `grep -rn "is_first_run" --include=*.py scripts` 결과가 정의뿐이다. 동적 호출과 `scripts/` 밖은 보지 않았다.

기존 스펙과의 관계: [x-collection](x-collection.md)의 U-01(browser·sidecar·CDP cookie 읽기 절차)에 해당하는 규칙은 R-14~R-20이다. 그 스펙은 이번에 고치지 않았다.

### 2.2 코드 읽는 순서

`SKILL.md` gate → `setup-wizard.md` → `last30days.py`의 `_config_policy_for_args`와 `setup`·`doctor` dispatch → `env.get_config` → cookie module → `setup_wizard.py` → `doctor.run`.

### 2.4 검토 기록

- 방식: 메인 점검(작성한 세션이 인용 줄을 다시 연 것. 독립 검토 아님).
- 대조한 R-ID: R-08, R-10, R-12, R-14, R-23, R-24, R-28 일치(R-08은 병합 구간만). 인용 줄 범위 3건이 파일 끝을 넘음, 일부가 정의를 중간에서 자름 → 수정.
- 대조하지 않은 R-ID: 그 외 전부(2026-12-01에 추가한 R-48 포함). 2026-12-01에 추가한 R-35~R-47과 고친 R-17·R-18은 작성할 때 읽은 것이 전부이며 다시 대조하지 않았다.
- 독립 검토: 미수행. 인용 범위 불일치가 있었으므로 필요하면 사용자 요청으로 돌린다.
- 재구현: 미수행.
