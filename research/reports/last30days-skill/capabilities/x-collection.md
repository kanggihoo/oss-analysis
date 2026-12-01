---
sha: "2107c767942af0e3b15c387f6ef3509179c5e91d"
created: 2026-11-30
updated: 2026-11-30
sources:
  - skills/last30days/scripts/lib/pipeline.py
  - skills/last30days/scripts/lib/env.py
  - skills/last30days/scripts/lib/x_judge.py
  - skills/last30days/scripts/lib/x_envelope.py
  - skills/last30days/scripts/lib/bird_x.py
  - skills/last30days/scripts/lib/xai_x.py
  - skills/last30days/scripts/lib/x_api.py
  - skills/last30days/scripts/lib/xurl_x.py
  - skills/last30days/scripts/lib/xquik.py
  - skills/last30days/scripts/lib/grok_x.py
  - skills/last30days/scripts/lib/grok_audit.py
  - skills/last30days/scripts/lib/fetch_memo.py
  - skills/last30days/scripts/lib/health.py
  - skills/last30days/scripts/lib/http.py
  - skills/last30days/scripts/lib/normalize.py
  - skills/last30days/scripts/lib/entity_extract.py
  - skills/last30days/scripts/lib/relevance.py
  - skills/last30days/scripts/lib/query.py
  - skills/last30days/scripts/lib/dates.py
  - skills/last30days/scripts/lib/planner.py
  - skills/last30days/scripts/lib/providers.py
  - skills/last30days/scripts/lib/proxy.py
  - skills/last30days/scripts/lib/rerank.py
  - skills/last30days/scripts/lib/vendor/bird-search/bird-search.mjs
  - skills/last30days/scripts/lib/vendor/bird-search/lib/cookies.js
  - skills/last30days/scripts/lib/vendor/bird-search/lib/twitter-client-base.js
  - skills/last30days/scripts/lib/vendor/bird-search/lib/twitter-client-search.js
  - skills/last30days/scripts/lib/vendor/bird-search/lib/twitter-client-utils.js
  - skills/last30days/scripts/lib/vendor/bird-search/lib/runtime-query-ids.js
  - skills/last30days/scripts/last30days.py
  - skills/last30days/scripts/lib/person.py
  - skills/last30days/scripts/lib/signals.py
depends: []
status: draft
---

# X 수집

> 리서치 주제와 날짜 창(선택적으로 X handle, host가 가져온 X 게시물 파일)을 받아, 교체 가능한 6개 backend 중 하나로 X 게시물을 검색하고 handle 보강 검색을 더해 공통 item 형태로 돌려준다.

작성일은 작업 지시가 정한 값(2026-11-30)이다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

1. 설정에서 X backend chain(0개 이상, 순서 있음)을 정한다. 필요하면 browser cookie를 bird client에 넣는다.
2. host가 X 게시물 파일(envelope)을 넘겼으면 chain 대신 그 파일만 쓴다.
3. 아니면 X stream마다 주제 문자열로 chain을 앞에서부터 시도한다. item이 처음 나온 backend에서 멈춘다. stream 전체가 시간 budget 하나를 공유한다.
4. `depth`가 `quick`이 아니면 결과의 주제 일치율을 판정해 한 번 재검색하고 무관한 게시물을 버린다.
5. 게시물을 공통 형태로 정규화하고 날짜 창으로 거른다.
6. 본 수집이 끝난 뒤 handle 보강 검색(해당 계정이 쓴 글, 그 계정을 언급한 글, 이름을 언급한 글, 관련 계정)을 한 번 돌려 URL 중복을 제거해 더한다.
7. 별도 경로인 트렌드 발굴 nominate는 도메인 문자열로 같은 chain을 한 번 돌린다.

### 1.2 범위·통합 지점

- 제공: backend 선택·설정값, backend별 인증, failover·시간 budget, off-topic retry·prune, handle 보강 검색, 응답 정규화, `--x-posts` envelope 검증, nominate의 X 입력.
- 제외:
  - 점수화·dedupe·cluster·rerank(feature map 7행). 이 스펙은 X item이 그 단계에 들어가기까지만 정한다. relevance floor의 판정식, 본 수집·thin retry stream에 미뤄 적용하는 handle 기반 floor(deferred floor), stream별 상한 자르기도 그쪽이다. 보강·envelope lane은 병합할 때 floor와 dedupe를 바로 적용한다(R-22).
  - Hacker News·Digg·YouTube·arXiv 수집(사용자 제외).
  - `doctor`·`--diagnose`의 상태 표시(`backends.py`, `env.get_x_source_status`)와 setup 동의 흐름(2행). research 시점의 routing은 `env.x_backend_chain`이 정하며 `backends.py`는 이를 바꾸지 않는다고 파일에 적혀 있다.
  - mock·fixture record/replay 경로.
- 외부 의존(경계만 정의):

| 의존 | 입력 | 정상 결과 | 실패 |
|---|---|---|---|
| HTTP transport (`lib/http.py`) | method, URL, header, `timeout`(초), `retries`(**총 시도 횟수** 상한, 기본 5; DNS 실패는 더 늘릴 수 있음), `max_429_retries`(기본 2), monotonic deadline, cancel | JSON object | `HTTPError(status_code, body, outcome_state)`. deadline·cancel은 `DeadlineExceeded`. adapter가 삼킨 실패도 stream 단위 수집기에 남는다 |
| 자식 프로세스 실행(`subproc.run_with_timeout`) | argv, timeout, env, deadline, cancel, 출력 상한 | returncode·stdout·stderr | timeout 예외 |
| cookie 읽기(`cookie_extract`, `agentcookie`, `chrome_cdp`) | browser 이름 또는 config | `auth_token`·`ct0` | 없음/None, `PermissionError` |
| 설정 로딩(`env.get_config`) | process env, project `.env`, global `.env`, Keychain, pass | 키-값 config | 2행 소관 |
| API key proxy(`lib/proxy.py`) | `XAI_API_KEY`가 sentinel이면 요청을 proxy로 보냄 | 같은 응답 | transport 실패와 같음 |
| host browse lane | `--x-posts` JSON 파일 | R-38~R-42 | 파일을 만드는 쪽은 범위 밖 |

- 소유 상태·부작용:
  - run 메모리: browser session failover 상태(config의 `_X_SESSION_STATE`), bird client의 process 전역 credential, xurl·grok 가용성의 process 단위 memo, run 단위 fetch memo, envelope의 "이미 제공함" 표시.
  - 디스크: grok audit 판정 cache(config 디렉터리의 `grok-audit.json`), vendored bird의 GraphQL query ID cache. grok 호출마다 임시 디렉터리에 `auth.json` 사본을 만들고 버린다. cookie 값은 이 기능이 `.env`에 쓰지 않는다.
  - 네트워크·비용: xai·xapi·xquik는 호출당 과금, xurl은 X API 사용, grok은 Grok 계정 사용량.

### 1.3 인터페이스와 데이터 의미

**backend**

| 이름 | 접근 방식 | 가용 조건 | 자동 chain |
|---|---|---|---|
| `bird` | vendored node script가 X GraphQL 호출 | `AUTH_TOKEN`·`CT0` 둘 다 + `node`와 script 존재 | 기본 host |
| `xai` | xAI Responses API의 `x_search` tool | `XAI_API_KEY` | 기본·official |
| `xurl` | `xurl` CLI(X API v2 recent) | `xurl auth status` exit 0 + `bearer: ✓` | 기본·official |
| `xquik` | xquik.com REST | `XQUIK_API_KEY` | 기본 host |
| `grok` | `grok` CLI | PATH의 `grok` + `~/.grok/auth.json`에 자격(만료 표시여도 가용) | 없음(pin 전용) |
| `xapi` | X API v2 직접 | `X_BEARER_TOKEN` | official, 또는 opt-in |

**설정**

| 키 | 의미·기본 |
|---|---|
| `LAST30DAYS_X_BACKEND` | pin. trim+lowercase. 위 6개 이름이면 그 하나만(failover 없음), 그 밖의 값·빈 값은 자동 chain |
| `LAST30DAYS_HOST` | `grok-bot`이면 official-only host |
| `LAST30DAYS_X_API_OPT_IN` | process env만 읽음. truthy면 기본 host 자동 chain 끝에 `xapi` 추가 |
| `LAST30DAYS_X_BUDGET_SECONDS` | chain 시간 budget. 빈 값·숫자 아님·비유한·0 이하면 90, 240 초과는 240 |
| `LAST30DAYS_X_MODEL`, `XAI_MODEL_PIN`, `XAI_BASE_URL` | xai 모델(앞이 우선, 둘 다 없으면 `grok-4.20-0309-non-reasoning`)과 endpoint |
| `AUTH_TOKEN`, `CT0` | X session cookie |
| `FROM_BROWSER`, `BROWSER_CONSENT`, `AGENTCOOKIE` | cookie 탐색 제어(R-04) |
| `LAST30DAYS_X_HOST_LANE` | process env만. truthy면 host가 envelope를 넘기겠다는 선언 |
| CLI `--x-handle`, `--x-related`(comma 구분), `--x-posts <file>`, `--max-source-fetches` | 주 계정(비면 R-47), 관련 계정, envelope, 본 수집 stream 상한 override |

**raw X item**(모든 backend와 envelope가 만드는 중간 형태)

| 필드 | 타입 | 의미 |
|---|---|---|
| `id` | string | run 안 표시용. 접두사 `X`(bird·xai), `GK`(grok), `XAPI`/`XF`/`XA`(xapi), `XURL`, `XQ`/`XF`/`XA`(xquik), `XHOST`(envelope). run 전체 유일성은 보장하지 않는다 |
| `text` | string | backend는 앞 500자, envelope는 10,000자 |
| `url` | string | 게시물 permalink. dedupe 키 |
| `author_handle` | string | `@` 없음. 작성자를 확인 못 하면 빈 값 |
| `date` | optional `YYYY-MM-DD` | |
| `engagement` | optional map | `likes`, `reposts`, `replies`, `quotes`(값은 optional int). xapi·xurl·xquik는 `views`·`bookmarks` 추가 |
| `mentioned_handles` | list, optional | 본문 선두에 연속된 @mention(lowercase). bird·xapi·xurl·xquik·envelope만 만든다 |
| `relevance` | float | xai는 모델 값(0~1 clamp, 없으면 0.5), 나머지는 token overlap |
| `why_relevant` | string | xai만 채움 |
| `post_id` | string, optional | xapi·xurl·envelope |

**정규화 결과**: source는 backend와 무관하게 항상 `x`. `title`=정화한 본문 앞 140자(비면 `X post N`), `body`=정화한 본문, `author`, `published_at`=`date`, `date_confidence`, `engagement`(없으면 빈 map), `relevance_hint`(기본 0.5), `metadata.mentioned_handles`(있을 때만).

**stream 결과**: `(raw item 목록, artifact map)`. artifact는 실패·부분 실패 상태, receipt(`x_receipts`), 경고를 싣는다. 상태 우선순위(앞이 우선): auth_failed > payment_required > rate_limited > schema_drift > timeout > unreachable > error.

### 1.4 행동 규칙

"코드 확인"은 정적 읽기다. 실행·네트워크 확인은 하지 않았다.

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 자동 chain(pin 없음 또는 모르는 pin 값) | 기본 host는 `bird → xai → xurl → xquik` 순(`xapi` opt-in이면 맨 끝 추가), official-only host는 `xapi → xai → xurl`. 가용한 것만 남긴다. `grok`은 자동 선택되지 않는다. `xai` key가 proxy sentinel이면 `xai`를 맨 뒤로 보낸다 | 코드 확인 |
| R-02 | pin | 가용하면 `[pin]`, 아니면 빈 chain(다른 backend로 대체하지 않음). official-only host에서도 아무 backend나 pin할 수 있고, `bird` pin만 cookie 탐색을 되살린다 | 코드 확인 |
| R-03 | chain에 `bird` 포함 | chain 계산의 부작용으로 현재 session cookie를 bird client에 주입한다. browser 출처면 실패 시 다음 session을 뽑는 callback도 등록하며, run 공유 상태의 pair가 config 사본의 값보다 우선한다 | 코드 확인 |
| R-04 | config load가 browser cookie "read" 모드 | official-only(bird pin 제외), `FROM_BROWSER=off`, `BROWSER_CONSENT`가 있는데 truthy가 아니면 어떤 탐색도 안 한다(명시적 `AUTH_TOKEN`/`CT0`는 영향 없음). 기록된 동의를 요구하는 정책인데 동의가 없으면 모드를 off로 바꾼다. 아니면 순서: 이미 있는 pair → agentcookie → Chrome CDP → native browser 추출. 앞 두 개는 extra host(`AGENTCOOKIE=on`, Linux, Mac mini, agentcookie sink)에서만이고 CDP는 추가 동의 판정이 있다. Mac mini에서 `FROM_BROWSER`가 있으면 native를 CDP보다 먼저 한다. agentcookie·CDP는 완전한 pair만 두 값을 함께 덮어쓴다. native는 `FROM_BROWSER`가 지정한 browser만 읽고, 한 browser의 완전한 pair를 우선하며 없으면 첫 부분 값을 쓴다. 값이 하나만 이미 있으면 native는 **빠진 쪽만 채우므로** 서로 다른 출처의 pair가 될 수 있다 | 코드 확인 |
| R-05 | bird topic 검색의 오류가 session 의심(`could not authenticate`, `http 401`, `"code":32`, `internal server error`) | browser 출처 session이면 거절 token을 기록하고 남은 browser에서 아직 거절 안 된 완전한 pair를 찾아 주입한 뒤 같은 query를 다시 실행한다(동시 검색이 이미 바꿨으면 그 session으로 재시도). 남은 시간이 부족하면 새 browser를 읽지 않는다. 대안이 없으면 가장 많은 item을 가진 부분 응답을 유지하고, 실패한 browser 이름과 재로그인 안내를 오류에 붙인다. agentcookie·CDP·env 출처 session에는 대체가 없다 | 코드 확인 |
| R-06 | bird 자식 프로세스 | env는 allowlist + `BIRD_*` + 주입 cookie만 전달하고 `BIRD_DISABLE_BROWSER_COOKIES=1`을 강제한다. stderr·오류·로그의 cookie 값은 `<redacted>`로 바꾼다 | 코드 확인 |
| R-07 | 시간 budget | topic stream마다, nominate마다 chain deadline = min(지금+설정 budget, 상속한 research deadline, run finalization cutoff). 보강 검색은 지금+150초를 같은 방식으로 clamp. `LAST30DAYS_X_BUDGET_SECONDS`가 유효하고 X stream이 실제 예약되면 stream 대기를 max(180, budget+10)초로 늘리되 finalization cutoff를 넘지 않으며, run이 그 cutoff를 config에 기록한다. cutoff 자체는 budget 설정과 무관하게, config에 있으면 chain·nominate·보강 deadline에 적용된다. CLI research 경로는 항상 넣는다(명령 시작+280초, deep research는 Perplexity timeout+1초를 더함). budget 설정이 없으면 stream 대기에는 이 clamp를 하지 않는다 | 코드 확인 |
| R-08 | topic stream, envelope·host lane 선언 없음 | 검색어는 원 주제(`raw_topic`, 없으면 topic, 없으면 planner `search_query`)이고 planner의 검색 문자열보다 우선한다. chain이 비면 오류 `No X backend is available (not configured).`(상태 skipped-unconfigured). runtime이 미리 고른 backend가 있으면 맨 앞에 두고 중복을 제거한다 | 코드 확인 |
| R-09 | chain 순회 | backend를 하나씩 순차 호출(병렬 없음). 예외는 잡아 `([], 설명, 상태)`로 바꾼다. item이 하나라도 있으면 오류가 함께 와도 그 backend로 확정하고 중단. item이 없으면(오류든 정상 0건이든) 다음으로. deadline·cancel이면 남은 backend를 건너뛰고 timeout 오류를 기록 | 코드 확인 |
| R-10 | item을 받은 backend의 상태(implementation 단계; 최종 값은 R-46). **앞 backend에 오류가 있었으면**(정상 0건은 제외) 가장 우선하는 이전 오류 P로 `X served via <b> after P`를 만들고(현재 오류·rate limit이 있으면 덧붙임) ⓐ P가 auth_failed: outcome=auth_failed(P가 `grok:`/`bird:`면 재로그인 안내). 현재 backend가 rate limit도 겪었으면 detail `<b> also rate-limited`(상태 rate_limited)를 추가 ⓑ P는 auth가 아니고 현재 오류가 auth_failed: outcome=auth_failed `X served N items via <b> but also errored` ⓒ 그 밖: outcome 없이 detail만(상태: 현재 backend가 rate limit이면 rate_limited, 아니면 P의 상태). 현재 오류가 있어도 문구로만 남고, rate limit이 아니었다는 표시(`_x_backup_not_rate_limited`)를 단다. **앞 오류가 없고** 현재 오류가 있으면 outcome=그 오류 상태, 둘 다 없으면 표시 없음. fallback이 `xapi`면 stderr에 크레딧 사용을 알린다 | 코드 확인 |
| R-11 | 모든 backend가 item 0 | 오류가 하나라도 있었으면(마지막 backend가 정상 0건이어도) 우선순위가 가장 높은 오류로 `All X backends failed — …`를 raise. 전부 정상 0건이면 implementation은 빈 목록을 오류 없이 반환한다. 다만 adapter가 삼킨 HTTP 실패가 수집돼 있으면 R-46에 따라 source 실패가 된다. deadline이 지났고 timeout 후보가 없으면 timeout 후보를 더한다 | 코드 확인 |
| R-12 | backend가 `warning` 반환 | 실패가 아닌 receipt `X: <b> <warning>`로 report 경고에 올라간다. judge 재검색(R-14)은 receipt를 받지 않아 재검색 결과로 교체해도 그 warning은 없다. R-11에서 raise하면 receipt는 전달되지 않는다 | 코드 확인 |
| R-13 | 같은 run에서 (backend, query, from, to, depth)가 같은 호출 | 오류 문자열도 삼켜진 HTTP 실패도 없는 결과(0건 포함)만 cache해 재사용(사본, 최대 512개 LRU). 동시 호출은 하나가 실행하고 대기자는 **오류 결과까지 같은 결과를** 받으며 실행자가 삼킨 HTTP 실패도 대기자의 수집기에 복제된다. 대기는 chain deadline+5초까지이고, 초과하거나 cancel이 걸리면(cache 조회 전 포함) `MemoWaitTimeout`이 timeout 오류가 된다. judge는 stream마다 따로 돈다 | 코드 확인 |
| R-14 | topic stream에 item이 있고 `depth != quick`, mock 아님 | 주제 일치 판정: ranking query(없으면 검색어) 토큰 중 text와 겹치는 비율 ≥ 0.1이면 on-topic. 일치율 < 0.4이거나, 게시 수 상위 3 작성자가 모두 일치율 < 0.5이면서 on-topic이 2건 미만이면 flood. flood이고 사용한 backend가 auth 실패가 아니고 시간이 남으면, 같은 backend에 core subject 검색어로 1회 재검색해 일치율이 **엄격히 높을 때만** 결과를 교체한다. 재검색이 반환한 오류 문자열은 **교체한 경우에만** detail/outcome에 반영된다(0건이거나 개선이 없으면 버림). 단 삼켜진 HTTP 실패는 교체 여부와 무관하게 R-46이 반영한다. 이어서 text 있는 item 중 off-topic을 버리고(text 없는 것은 유지) 개수를 stream artifact `_warnings`에 적는다. 전부 버려지면 implementation은 오류 없이 0건이며, 수집된 HTTP 실패가 있으면 R-46에 따라 source 실패가 된다 | 코드 확인 |
| R-15 | X subquery가 여러 개일 때 상한은 **본 수집 fan-out에만** 적용한다: 계획 순서상 앞의 2개 stream(`--max-source-fetches`가 덮어씀), envelope run은 min(1, cap). 0이면 본 수집 stream만 없다. thin retry(R-16③)는 cap을 보지 않고, 보강 검색(R-17)도 계획에 X가 있으면 실행하므로 0이어도 X 호출이 생길 수 있다 | 코드 확인 |
| R-16 | run 차원의 재시도·차단. ① stream 예외가 5xx 형태면 3초 뒤 1회 재시도(시간이 부족하면 안 함). ② X가 rate limit으로 표시되면(R-46) 이후 X stream·thin retry·보강 검색을 건너뛴다. ③ `depth != quick`에서 계획에 X가 있고 item이 3개 미만이며 오류 기록이 없으면 X fetch cap과 무관하게 thin retry stream(label `retry`)이 돈다. 검색어는 원 주제 그대로라서 앞선 깨끗한 호출이 있으면 R-13 cache를 다시 받아 달라지는 것은 재시도용 ranking query의 judge·prune뿐이다. 앞선 호출이 없었으면(cap 0) 실제 backend를 호출한다 | ①② 코드 확인, ③ 실행 조건은 코드 확인, cache 재사용 효과는 추론 |
| R-17 | 본 수집 후 보강 검색 | 취소됐거나 계획에 X가 없으면 안 함. host lane 선언·envelope면 R-42로 대체. `quick`·mock이면 안 함. 후보 handle = X item(인물 identity 조건 통과분)의 작성자와 본문 @mention 빈도 상위 3개(범용 계정 제외). X·Reddit item과 handle 인자가 모두 없으면 종료, `--x-handle`이 없던 것이면 맨 앞에 삽입. 관련 handle = `--x-related` 중 주 handle과 같지 않고 **후보 목록에 없는** 것. 명시했거나 주제 이름과 닮은 handle만 "resolved handle"로 점수화 단계에 넘긴다 | 코드 확인 |
| R-18 | FROM lane 승격 | `--x-handle`은 항상 승격(주제 AND 없음). 추출 handle은 on-topic 게시 ≥2이고 그 작성자의 on-topic 비율 ≥0.5일 때만 승격. 따라서 `--x-related` 계정이 상위 3 후보에 들면 관련 lane에서 빠지고 이 조건을 통과해야만 검색된다 | 코드 확인 |
| R-19 | lane backend | chain(R-08과 같은 선두 처리)에서 처음 나오는 `grok`·`bird`·`xapi`·`xquik`. 없으면(`xai`·`xurl`만) 보강 없음. topic 검색에 실제 성공한 backend와 달라도 된다. X가 rate limit 상태면 없음 | 코드 확인 |
| R-20 | lane 순서(순차) | ① 명시 handle FROM(handle당 8) → ② 추출 handle FROM(8, 주제 AND는 `grok`만 적용) → ③ 승격 handle 전체의 mention(5) → ④ `grok`만: 주제에서 뽑은 이름의 평문 검색(해당 handle 제외, `min_faves:2`, 5) → ⑤ 관련 handle FROM(3, AND 없음; ①~④ 대상이 없어도 실행). auth 철회가 감지되면 이후 lane을 모두 건너뛰되 이미 받은 item은 유지. lane 하나의 예외는 기록하고 다음 lane 계속. `grok`에서 ①②·③·④ 중 일부만 비면 partial coverage 경고(실패 아님) | 코드 확인 |
| R-21 | lane의 query와 실패 | 모든 FROM은 `from:h`, mention은 `@h`이며 본인 글 제외. **bird**: handle별 node 호출(최대 5 병렬, 각 15초, Latest tab, JSON 재시도·session 교체 없음). 실패 문자열에 `auth failed`/`key unpaid`가 없으면 timeout 또는 unreachable로 기록하므로 bird의 인증 거절도 unreachable이 된다. **xquik**: handle 순차, 401/402/403이면 그 lane 중단 → 파이프라인은 402도 auth_failed 메시지로 기록. 그 밖은 handle별 기록 후 계속. **xapi**: 최대 5 병렬, `-is:retweet`, 401/402/403이면 새 handle 예약 중단. auth는 철회 처리, payment는 기록하고 남은 lane 중단, 시간 초과는 경고. **grok**: handle 순차, query당 1회 시도, 철회만 알리고 **다른 호출 실패는 기록 없이 빈 결과**. lane 시작 전 deadline 초과·cancel이면 xapi는 경고, 나머지는 timeout 실패 기록 | 코드 확인 |
| R-22 | lane 결과 병합 | ①~④를 합쳐 정규화하면서 relevance floor와 근접 중복 제거를 **병합 시점에** 적용한다(본 수집처럼 미루지 않음). floor 면제 handle은 `--x-handle`(R-47의 유효값)과 그 batch에서 본문 @mention이 가장 많은 2개다. 그 뒤 기존 모든 source의 URL과 겹치는 것을 빼고 첫 subquery label에 추가. ⑤는 면제를 관련 handle+batch 상위 @mention 2개로 해 같은 방식으로 정규화해 label `supplemental-related`에 넣고 계획에 weight 0.3 subquery를 등록 | 코드 확인 |
| R-23 | bird query 구성 | 따옴표 구는 보존(짝이 안 맞으면 따옴표 무시), 괄호류는 공백, `:` 포함·`-` 시작·`AND`/`OR` 토큰 제거, core subject 최대 5단어, `since:from`, `until:to+1일`, 전체 ≤512자(단어 단위로 자름). 검색어가 안 남으면 오류 | 코드 확인 |
| R-24 | bird topic 검색 | Top tab, 요청 수 12/30/60(quick/default/deep), 시도당 timeout 30/45/60초(deadline clamp). 파싱 결과 0건이면(오류 응답 포함) 순서대로: 구/compound ≤3개의 OR(core가 2단어 이상) → 앞 키워드 2개(3개 이상일 때) → 첫 식별 토큰 + 가장 긴 비저신호 토큰. 시간이 없으면 남은 재시도 생략: 앞선 정상 0건이 있으면 그것에 partial coverage 경고. 마지막이 오류·0건이고 정상 0건이 있었으면 정상 0건 반환 | 코드 확인 |
| R-25 | bird subprocess 한 번 | `node bird-search.mjs --count N --timeout-ms M --json [--top] -- query`. M은 Python timeout보다 짧게 잡는다. exit code가 0이 아니어도 stdout이 있으면 파싱, 없으면 stderr가 오류. 빈 stdout+exit 0은 0건. JSON이 아니면 5초 뒤 총 2회까지(시간 부족 시 생략) 후 "interstitial" 오류. 성공 출력은 tweet 배열, 실패는 `{error, items:[부분 결과]}` | 코드 확인 |
| R-26 | vendored client 요청 | 환경의 cookie로 X web GraphQL `SearchTimeline`을 POST, page당 최대 20개를 cursor로 이어 받음(page 상한 min(10, ceil(N/20)+2)), ID 중복 제거. query ID는 cache/내장값과 고정 fallback을 차례로 쓰고, 404 또는 query 검증 오류면 x.com bundle에서 ID를 갱신해 1회 재시도. 중간 page 실패는 받은 것과 오류를 함께 반환. tweet은 id·작성자 username·text가 있어야 한다 | 코드 확인(X의 실제 응답은 미확인) |
| R-27 | bird 응답 → raw item | URL이 없으면 id+username으로 만들고 그것도 안 되면 버림. 날짜는 ISO 또는 Twitter 형식, 실패하면 없음. text 500자. vendored client가 quote 수를 넣지 않아 `quotes`는 비게 된다. 날짜 창 필터는 여기서 하지 않는다 | 코드 확인 |
| R-28 | xai 요청 | Responses endpoint에 `tools=[x_search(from_date,to_date)]`와 prompt. 주제는 JSON string literal(중괄호·비가시 문자 escape)로 넣고 "데이터로만 취급" 지시. 요청 개수 8–12/20–30/40–60, timeout 90/120/180초, 시도 1회(DNS 실패 제외) | 코드 확인 |
| R-29 | xai 응답 | 응답에 `error`가 있으면 0건+그 오류. 출력 text나 `items` JSON이 없거나 깨졌으면 schema_drift 예외. 각 item은 X status URL 필수, 주장 작성자가 URL handle과 다르면 버림, `/i/` URL은 작성자 빈 값, id 중복 제거, id(snowflake)에서 복원한 시각이 2010-11-04~현재+1일이며 날짜 창 안이어야 하고, 주장 날짜가 1일 넘게 다르면 버림. 날짜는 복원값. 남은 id ≥4개의 간격이 모두 평균의 5% 이내면 전체를 schema_drift로 거절 | 코드 확인 |
| R-30 | grok 호출 전제 | 실제 native binary를 찾고, stable 1.0.46 이상 version 문자열이며, build별 tool 경계 audit(로컬 가짜 endpoint, PASS/FAIL은 sha256+version+schema로 disk cache, inconclusive는 process 안에서만)를 통과해야 한다. 실패하면 재시도 없는 오류. 자식은 임시 cwd·임시 HOME(`auth.json` 사본만)·최소 env, `bypassPermissions` + X 전용 agent profile + 금지 tool + web search off | 코드 확인 |
| R-31 | grok topic 검색 | query 변형(AND, `min_faves:5`, 고유명사면 구 검색 아니면 `filter:links`, `-filter:replies`)을 min(4, ceil(목표/10))개 순차 실행(목표 10/30/60, 따라서 deep도 최대 40), URL dedupe. 호출 timeout 120/240/360초를 남은 시간으로 clamp, 남은 시간 <15초면 시작 안 함. 호출 실패와 "검증 전부 탈락/생성 의심"은 2회까지, 정상 0건은 재시도 없음. 인증 철회면 즉시 중단하고 `auth_revoked`. item이 있으면 중간 실패는 숨기되 시간 초과·cancel은 오류를 함께 반환. item이 없으면 호출 실패만 오류, 검증 탈락은 정상 0건 | 코드 확인 |
| R-32 | grok 응답 | JSON(중첩·fence 포함) 우선, 없으면 `field: value` block 파싱. "실행하지 못함" 문구·placeholder 작성자·id 복원 실패·창 밖은 버림. 전부 탈락 또는 균일 id 수열이면 전체 거절. 같은 id는 병합(긴 text, 큰 count). `39K`·`1.2M` 표기를 정수로 | 코드 확인 |
| R-33 | xapi topic 검색 | query는 주제 전체를 하나의 정확한 구 + `-is:retweet`(≤512자, operator 토큰 제거), 창은 `start_time`/`end_time` 파라미터(end는 지금−30초 상한), `sort_order=recency`, 목표 10/30/60. 먼저 `search/all`, 403이면서 미가입 marker면 `search/recent`로 1회(시작을 최근 7일로 올림; 잘렸으면 `window truncated to 7 days` 경고, 창 전체가 7일보다 오래면 0건+경고). page당 10–100, `next_token`, 요청당 timeout 30초·시도 2, chain deadline(없으면 90초). 중간 timeout은 받은 것 유지+경고. 오류는 고정 문자열만(응답 본문·token 노출 없음) | 코드 확인(X API 요금·권한은 미확인) |
| R-34 | xurl | query는 keyword AND(operator 제거, 단어 끝 `:`는 유지), `xurl search <q> -n N --auth app`, N 10/30/60, timeout 30초(deadline clamp), 1회, cancel 미전달. **날짜 창을 보내지 않는다**(창 필터는 R-43). 실패는 CLI 출력 대신 고정 문자열(payment/401/403/429/invalid request/기타) | 코드 확인 |
| R-35 | X API v2 응답(xapi·xurl) | 숫자 id만, URL은 id+`includes.users`의 username으로 재구성(없으면 `/i/status/`, 작성자 빈 값), `note_tweet` 본문 우선, `public_metrics`를 engagement로, 창이 주어지면(xapi) 창 밖 제거 | 코드 확인 |
| R-36 | xquik topic 검색 | query 변형 1/2/3개(core subject; 원 주제; compound OR)를 sanitize하고 `since/until`을 붙여 `GET /x/tweets/search`(`queryType=Top`, limit 10/20/40, header `X-Api-Key`, timeout 30, 시도 2, 429 재시도 1). 401/402/403은 즉시 **앞 query에서 받은 item도 버리고** 오류. 429는 남은 query 중단. 그 밖의 실패는 다음 query. item이 하나라도 있으면 앞선 비치명 실패는 결과 `error`에 싣지 않는다(시간 초과·cancel은 item과 함께 오류). 0건이고 실패가 있으면 우선순위 최고 오류 | 코드 확인 |
| R-37 | xquik tweet | 문법에 맞는 username과 숫자 id 필수, URL 재구성, 날짜 UTC, 창 밖 제거 | 코드 확인 |
| R-38 | envelope 수용 | `--x-posts`는 파일 경로만(비교 run은 entity별 `x_posts`), 주제 필수, hosted backend에서는 거부. 계약 위반이면 exit 2. X가 제외된 run이면 사유를 알리고 무시. 수용하면 backend를 하나도 호출하지 않는다. host lane을 선언했는데 파일이 없고(mock·local corpus·suppress 아님) topic stream은 error `connector result not passed`만 기록하며 backend·보강 검색을 쓰지 않는다 | 코드 확인 |
| R-39 | envelope 파일 검증(하나라도 위반하면 전체 거절) | realpath 기준 일반 `.json` 파일, 설정·credential 디렉터리 밖, ≤8 MiB, UTF-8 JSON object(NaN 류 거절), `schema="last30days-x-posts/1"`, `status` ∈ ok/partial/error, `generated_at`이 6시간 이내이고 5분 넘게 미래가 아님, `topic`이 run 주제와 정규화 일치, `window.from/to`가 날짜이며 to ≥ run 시작(좁으면 경고만), `error`는 optional 한 줄 string, `calls` list ≤20(ok면 비면 안 됨), call당 `posts` object list ≤500, 합계 ≤1000 | 코드 확인 |
| R-40 | call의 lane | `topic`/`from`/`mention`/`related`. 모르는 lane, 또는 handle이 비었거나 `--x-handle`∪`--x-related` 밖(related는 related 안)이면 topic으로 강등하고 note. from/related는 작성자가 call handle이 아니면 버림, mention은 본인 글을 버림 | 코드 확인 |
| R-41 | envelope row | 숫자 id(≤20자)와 정화 후 비지 않은 text 필수. id에서 복원한 날짜가 run 창 안이어야 하고 `created_at`이 1일 넘게 다르면 버림, 중복 id 제거. 날짜는 복원값. URL은 항상 엔진이 생성(`x.com/<handle>/status/<id>`, 작성자 없으면 `/i/`). 제공 `url`이 id·handle과 어긋나면 handle을 비움. 허용 필드(`id, author_handle, created_at, text, likes, reposts, replies, quotes`) 밖의 키는 count만(`url`도 해당). count는 0~1e12 int 아니면 없음. 수용 item ≥4의 id가 균일 수열이면 envelope 전체를 error(`generated`)로 | 코드 확인 |
| R-42 | envelope 제공 | topic row는 처음 실행되는 X stream에 1회(본 수집 cap이 0이면 thin retry가 첫 stream이 될 수 있음), 이후 호출은 0건·오류 없음. judge·retry 없음, 이 stream의 게시물 상한은 평소 stream 상한 × X fetch cap. `status=error`면 item 0; error category `credits`는 payment_required, 나머지는 error. `partial`은 partial 상태. 상세 문구는 엔진 고정 문자열이며 파일의 error 원문은 쓰지 않는다. lane call은 보강 단계에서 depth와 무관하게 1회: from은 작성자당 8, mention은 5×handle 수, related는 작성자당 3, 병합(floor·dedupe 포함, 면제는 from·mention이 `--x-handle` 유효값, related가 관련 handle, 각각 batch 상위 @mention 2개 추가)은 R-22와 같은 방식이다. 추출 handle 승격 없음 | 코드 확인 |
| R-43 | 정규화·날짜 창 | text는 HTML entity 해제(최대 3회), C0/C1 제어문자 제거, `](`→`]\\(`, `<!--`→`<! --`. `published_at`이 창 밖이면 제거(문자열 비교), **날짜 없는 item은 유지** | 코드 확인 |
| R-44 | nominate의 X(`--discover <domain>`) | X는 discovery source 후보이고 domain이 빈 global trending에서는 계획에서 빠진다. 검색어는 domain 그대로, window는 호출자 값, chain deadline은 R-07 규칙에 stage 대기 60초 상한. 앞 backend부터 item이 나오면 중단(그 backend의 오류만 부분 실패로 함께 반환, 이전 오류는 stderr). judge·prune·envelope·memo·보강 검색 없음. 결과는 `breaking` freshness로 정규화·주석·dedupe해 label `discovery-listings`에 담는다 | 코드 확인 |
| R-45 | nominate의 X 실패 | 예외로 올리지 않는다. item이 없고 오류가 있었으면(뒤 backend가 정상 0건이어도) 마지막 오류를 bundle의 source 실패로 기록(bird는 bird 분류, 나머지는 공통 분류). receipt는 `x_partial_coverage`에, X가 제시간에 끝난 경우만. host lane 선언만 있고 backend가 없으면 X가 후보에 들지만 chain이 비어 **0건·오류 없음**이 된다 | 코드 확인 |
| R-46 | 모든 X stream(본 수집·transient retry·thin retry)을 감싸는 outcome 처리 | stream 동안의 최종 HTTP 실패(adapter가 삼킨 것 포함, 선언된 예상 실패 제외)를 모은다. **예외**: 예외에 상태가 없으면 수집한 실패 중 최우선 상태를 붙이고, 있으면 유지(R-11의 chain 상태는 유지). **정상 반환**: outcome 후보는 artifact의 outcome이 없으면 수집 실패 최우선, artifact가 일반 error이고 수집 실패가 더 구체적이면 수집 실패, 아니면 artifact. 후보가 있고 artifact에 명시 outcome이 있거나 item이 0이면 source outcome이 된다. item이 있고 삼켜진 실패뿐이면 성공을 유지하고 실패 요약을 detail에 붙이며 detail 상태는 기존 값과 수집 실패 중 최우선. outcome이 rate_limited이거나, detail 상태가 rate_limited이고 R-10의 `_x_backup_not_rate_limited`가 참이 아니면 X 전체를 차단(R-16②). 따라서 xquik의 뒤 query 429는 item이 남아도 X를 차단할 수 있다. 보강 검색과 nominate는 이 처리를 거치지 않고 각자 규칙(R-21, R-45)을 쓴다 | 코드 확인 |
| R-47 | 단일 주제 CLI run의 유효 `x_handle` | `--x-handle`이 우선. 비면 인물 run은 본인 profile·bio 링크에서 파생. 그래도 비고 entity형 주제·외부 plan 없음·mock 아님이면 auto-resolve가 켜지며(`--auto-resolve` 명시도 가능, 외부 plan이 없어야 함) 인물 run이 아닐 때만 그 handle을 채운다. 이어 official site(`--official-site` 또는 비인물 run의 auto-resolve 도메인, mock 아님)의 X 계정이 있으면 빈 값이나 auto-resolve 값을 덮는다. 이 유효값이 R-17·R-18·R-22의 "`--x-handle`"이다. envelope의 lane 허용 목록(R-40)은 이 해석 전에 검증하므로 CLI에 직접 준 handle만 쓴다 | 코드 확인 |

- 불변식
  - 한 topic stream의 item은 한 backend(재검색 포함)에서만 온다. backend를 병합하지 않는다.
  - source slug는 항상 `x`다.
- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-04, R-05 | browser·sidecar·CDP에서 cookie를 읽는 내부 절차와 Chrome CDP의 동의 판정 | 이 스펙은 "pair 또는 없음/권한 오류" 경계만 정한다. cookie 읽기를 재구현하려면 부족하다 | `cookie_extract.py`, `agentcookie.py`, `chrome_cdp.py`를 2행(onboarding·동의) 또는 별도 스펙에서 읽기 |
| U-02 | R-30 | audit fixture의 세부 판정(요청 tool 목록, canary·leak 검사, proxy 차단) | C-ID로만 넘겼고 줄 단위 대조는 `run_audit`·`verdict_for`까지다 | `grok_audit.py:434-619` 대조 |

- 확인 한계: 원본을 실행하지 않았다. X GraphQL·X API·xAI·xquik·xurl·grok CLI의 실제 응답, 요금, rate limit은 클라이언트의 가정일 뿐 `미확인`이다. bird의 query ID와 header 값은 X 변경에 따라 낡는다.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/last30days/scripts/lib/env.py:1859-1883` _X_BACKEND_ORDER 등 | backend 이름 집합과 자동·opt-in·official 순서 | R-01 |
| C-02 | `skills/last30days/scripts/lib/env.py:1973-1983` x_api_opt_in<br>`skills/last30days/scripts/lib/env.py:2035-2085` x_policy | host별 auto chain, cookie discovery 허용 여부 | R-01, R-02 |
| C-03 | `skills/last30days/scripts/lib/env.py:2105-2188` x_backend_chain<br>`skills/last30days/scripts/lib/env.py:2828-2838` get_xquik_token | pin, 가용성 판정, proxy 후순위, bird 자격 주입 | R-01~R-03 |
| C-04 | `skills/last30days/scripts/lib/env.py:1177-1187` get_config<br>`skills/last30days/scripts/lib/env.py:1289-1343` _discover_and_apply_x_credentials<br>`skills/last30days/scripts/lib/env.py:1235-1262` x_extras_enabled | 쿠키 탐색 진입 조건과 순서 | R-04 |
| C-05 | `skills/last30days/scripts/lib/env.py:1515-1596` cookie_extraction_browsers<br>`skills/last30days/scripts/lib/env.py:1600-1683` extract_browser_credentials | 동의 거부 판정, FROM_BROWSER 문법, browser별 pair 선택, failover 상태 생성 | R-04, R-05 |
| C-06 | `skills/last30days/scripts/lib/env.py:1693-1802` next_x_browser_pair·_inject_bird_credentials<br>`skills/last30days/scripts/lib/bird_x.py:550-663` _run_bird_search | browser session failover, partial 보존, 오류 문구 | R-05 |
| C-07 | `skills/last30days/scripts/lib/bird_x.py:90-104` _SUBPROCESS_ENV_ALLOWLIST<br>`skills/last30days/scripts/lib/bird_x.py:180-237` _subprocess_env·_scrub_credentials | node child 환경과 secret 제거 | R-06 |
| C-08 | `skills/last30days/scripts/lib/pipeline.py:199-290` X budget 상수·deadline helper<br>`skills/last30days/scripts/lib/pipeline.py:3527-3552` run | budget 값, clamp, stream wait 확대 | R-07 |
| C-09 | `skills/last30days/scripts/lib/pipeline.py:8663-8814` _retrieve_stream_impl(x) | envelope 우선, chain 순회, 성공/실패 artifact, 전체 실패 오류 | R-08~R-12 |
| C-10 | `skills/last30days/scripts/lib/pipeline.py:7505-7606` _fetch_x_backend·_attempt_x_backend | backend별 호출 인자와 오류를 (items, error, state)로 바꾸는 규칙 | R-09 |
| C-11 | `skills/last30days/scripts/lib/pipeline.py:8003-8040` _attempt_x_backend_memo<br>`skills/last30days/scripts/lib/fetch_memo.py:98-188` _deliver_shared·fetch_once | memo key, 성공만 cache, 대기 timeout | R-13 |
| C-12 | `skills/last30days/scripts/lib/health.py:51-59` FAILURE_SPECIFICITY<br>`skills/last30days/scripts/lib/http.py:1542-1613` classify_failure<br>`skills/last30days/scripts/lib/pipeline.py:6218-6242` _classify_source_failure<br>`skills/last30days/scripts/lib/bird_x.py:240-253` classify_run_failure | 오류 문자열에서 상태를 정하고 우선순위를 고르는 규칙 | R-09, R-11 |
| C-13 | `skills/last30days/scripts/lib/pipeline.py:8815-8922` _retrieve_stream_impl(x) | judge retry와 prune | R-14 |
| C-14 | `skills/last30days/scripts/lib/x_judge.py:15-173` judge_x_corpus<br>`skills/last30days/scripts/lib/x_judge.py:249-276` should_retry_x_search<br>`skills/last30days/scripts/lib/relevance.py:15-108` STOPWORDS·LOW_SIGNAL_QUERY_TOKENS·RELEVANCE_FLOOR·tokenize | on-topic 판정 임계값과 토큰화(cjk.segment는 외부 의존) | R-14, R-18 |
| C-15 | `skills/last30days/scripts/lib/query.py:8-168` extract_core_subject<br>`skills/last30days/scripts/lib/query.py:269-338` extract_compound_terms·leading_mentions | 검색어 축약, compound 추출, 선두 mention 추출 | R-14, R-24, R-27 |
| C-16 | `skills/last30days/scripts/lib/pipeline.py:144-148` MAX_SOURCE_FETCHES<br>`skills/last30days/scripts/lib/pipeline.py:701-705` _source_fetch_cap<br>`skills/last30days/scripts/lib/pipeline.py:3583-3591` run | X stream 수 상한과 envelope 1회 | R-15 |
| C-17 | `skills/last30days/scripts/lib/pipeline.py:7321-7393` _retry_thin_sources<br>`skills/last30days/scripts/lib/pipeline.py:3713-3770` run<br>`skills/last30days/scripts/lib/pipeline.py:8284-8292` _retrieve_stream_impl<br>`skills/last30days/scripts/lib/pipeline.py:7669-7677` _detail_rate_limits_source | thin retry, 5xx 재시도, rate limit skip | R-16 |
| C-18 | `skills/last30days/scripts/lib/pipeline.py:6732-6849` _run_supplemental_searches | 실행 조건, handle 수집, resolved handle 확정 | R-17 |
| C-19 | `skills/last30days/scripts/lib/x_judge.py:176-246` promotable_handles<br>`skills/last30days/scripts/lib/entity_extract.py:9-15` GENERIC_HANDLES<br>`skills/last30days/scripts/lib/entity_extract.py:54-113` extract_entities<br>`skills/last30days/scripts/lib/entity_extract.py:167-210` matches_person_identity | 추출·승격 규칙 | R-17, R-18 |
| C-20 | `skills/last30days/scripts/lib/pipeline.py:6852-7064` _run_supplemental_searches | lane backend 선택, backend별 lane 함수와 오류 기록, guard | R-19, R-21 |
| C-21 | `skills/last30days/scripts/lib/pipeline.py:7066-7290` _run_supplemental_searches<br>`skills/last30days/scripts/lib/pipeline.py:6675-6712` _handle_contains_topic_word·_name_lane_subject<br>`skills/last30days/scripts/lib/pipeline.py:734-736` lane 개수 상수 | lane 순서, revoke 중단, 병합·dedupe·weight | R-20, R-22 |
| C-22 | `skills/last30days/scripts/lib/bird_x.py:49-53` DEPTH_CONFIG<br>`skills/last30days/scripts/lib/bird_x.py:267-341` query compiler<br>`skills/last30days/scripts/lib/bird_x.py:785-948` search_x | bird query 문법, count·timeout, 0건 재시도 | R-23, R-24 |
| C-23 | `skills/last30days/scripts/lib/bird_x.py:463-523` _invoke_bird_subprocess·_invalid_json_error<br>`skills/last30days/scripts/lib/bird_x.py:666-782` _run_bird_search_once<br>`skills/last30days/scripts/lib/bird_x.py:444-460` _bird_timeout_ms | subprocess argv, 종료 코드와 stdout 해석, JSON 재시도 | R-25 |
| C-24 | `skills/last30days/scripts/lib/vendor/bird-search/bird-search.mjs:43-200` main<br>`skills/last30days/scripts/lib/vendor/bird-search/lib/cookies.js:235-276` resolveCredentials | node CLI 옵션과 출력 형태 | R-25 |
| C-25 | `skills/last30days/scripts/lib/vendor/bird-search/lib/twitter-client-search.js:6-239` searchPaged<br>`skills/last30days/scripts/lib/vendor/bird-search/lib/twitter-client-base.js:134-203` query ID·headers<br>`skills/last30days/scripts/lib/vendor/bird-search/lib/twitter-client-utils.js:383-460` mapTweetResult | GraphQL 요청, pagination, query ID 갱신, tweet 필드 | R-26 |
| C-26 | `skills/last30days/scripts/lib/bird_x.py:951-1194` search_handles·search_mentions | bird handle lane | R-21 |
| C-27 | `skills/last30days/scripts/lib/bird_x.py:1197-1292` parse_bird_response | bird 응답 정규화 | R-27 |
| C-28 | `skills/last30days/scripts/lib/xai_x.py:35-39` DEPTH_CONFIG<br>`skills/last30days/scripts/lib/xai_x.py:62-78` _topic_literal<br>`skills/last30days/scripts/lib/xai_x.py:142-261` X_SEARCH_PROMPT·search_x<br>`skills/last30days/scripts/lib/providers.py:22` XAI_DEFAULT | xAI 요청 payload·prompt | R-28 |
| C-29 | `skills/last30days/scripts/lib/xai_x.py:81-135` _safe_int·_safe_relevance<br>`skills/last30days/scripts/lib/xai_x.py:264-482` parse_x_response<br>`skills/last30days/scripts/lib/x_api.py:138-184` snowflake·generated·handle | xAI 응답 검증 | R-29 |
| C-30 | `skills/last30days/scripts/lib/grok_x.py:241-322` stored_auth_status·is_available<br>`skills/last30days/scripts/lib/grok_x.py:325-372` child HOME<br>`skills/last30days/scripts/lib/grok_x.py:810-857` tool·prompt<br>`skills/last30days/scripts/lib/grok_x.py:908-960` profile·argv·version<br>`skills/last30days/scripts/lib/grok_x.py:1051-1166` _invoke | grok 인증과 격리 실행 | R-30 |
| C-31 | `skills/last30days/scripts/lib/grok_audit.py:131-283` resolve_native·verdict_for<br>`skills/last30days/scripts/lib/grok_audit.py:434-637` audit fixture·run_audit | build별 audit 게이트 | R-30 |
| C-32 | `skills/last30days/scripts/lib/grok_x.py:76-158` 상수·_fanout_queries<br>`skills/last30days/scripts/lib/grok_x.py:1169-1325` _run_query·search_x | fan-out, 재시도, 오류 노출 | R-31 |
| C-33 | `skills/last30days/scripts/lib/grok_x.py:375-440` _validate_items<br>`skills/last30days/scripts/lib/grok_x.py:480-789` parser | grok 응답 파싱·검증 | R-32 |
| C-34 | `skills/last30days/scripts/lib/grok_x.py:1328-1463` search_handles·search_mentions·search_name | grok 3개 lane | R-20, R-21 |
| C-35 | `skills/last30days/scripts/lib/x_api.py:38-101` 상수<br>`skills/last30days/scripts/lib/x_api.py:317-430` query·window<br>`skills/last30days/scripts/lib/x_api.py:451-690` transport·search | xapi 요청, fallback, deadline, 오류 문자열 | R-33 |
| C-36 | `skills/last30days/scripts/lib/x_api.py:693-851` handle lanes | xapi handle lane | R-21 |
| C-37 | `skills/last30days/scripts/lib/xurl_x.py:55-87` is_available<br>`skills/last30days/scripts/lib/xurl_x.py:260-330` stored_auth_status<br>`skills/last30days/scripts/lib/xurl_x.py:337-467` search_x·parse<br>`skills/last30days/scripts/lib/x_api.py:375-388` build_keyword_query | xurl 인증·호출·오류 | R-34 |
| C-38 | `skills/last30days/scripts/lib/x_api.py:192-309` parse_v2_response | X API v2 응답 정규화(xapi·xurl 공용) | R-35 |
| C-39 | `skills/last30days/scripts/lib/xquik.py:25-31` DEPTH_CONFIG<br>`skills/last30days/scripts/lib/xquik.py:48-315` query·search_xquik<br>`skills/last30days/scripts/lib/dates.py:9-15` x_date_filters | xquik query와 실패 정책 | R-36 |
| C-40 | `skills/last30days/scripts/lib/xquik.py:318-478` _execute_search<br>`skills/last30days/scripts/lib/xquik.py:497-619` handle lanes | xquik HTTP 오류 매핑과 lane | R-21, R-36 |
| C-41 | `skills/last30days/scripts/lib/xquik.py:700-769` _parse_tweet | xquik 응답 정규화 | R-37 |
| C-42 | `skills/last30days/scripts/lib/pipeline.py:2961-2989` run<br>`skills/last30days/scripts/last30days.py:3877-3920` _read_x_envelope<br>`skills/last30days/scripts/last30days.py:5506-5528` main | envelope 수용·무시·누락 판정과 exit code | R-38 |
| C-43 | `skills/last30days/scripts/lib/x_envelope.py:58-101` 상수<br>`skills/last30days/scripts/lib/x_envelope.py:134-163` 보호 경로·패턴<br>`skills/last30days/scripts/lib/x_envelope.py:476-716` read<br>`skills/last30days/scripts/lib/env.py:212-229` is_timestamp_fresh | envelope 파일·call 검증 | R-39, R-40 |
| C-44 | `skills/last30days/scripts/lib/x_envelope.py:355-463` _clean_text·handle 검증<br>`skills/last30days/scripts/lib/x_envelope.py:719-805` _ingest_row | text 정화, row 검증, URL 생성 | R-41, R-43 |
| C-45 | `skills/last30days/scripts/lib/x_envelope.py:186-283` Envelope<br>`skills/last30days/scripts/lib/pipeline.py:7852-7965` _serve_envelope_topic·lanes | 1회 제공, outcome, lane 병합 | R-42 |
| C-46 | `skills/last30days/scripts/lib/normalize.py:48-73` filter_by_date_range<br>`skills/last30days/scripts/lib/normalize.py:77-176` normalize_source_items<br>`skills/last30days/scripts/lib/normalize.py:255-263` _date_confidence<br>`skills/last30days/scripts/lib/normalize.py:432-458` _normalize_x | raw item에서 SourceItem으로 바꾸는 규칙과 날짜 필터 | R-43 |
| C-47 | `skills/last30days/scripts/lib/pipeline.py:1219-1249` _fetch_discovery_source<br>`skills/last30days/scripts/lib/pipeline.py:1286-1401` nominate_candidates<br>`skills/last30days/scripts/lib/pipeline.py:1897-1915` _run_discovery_sweep<br>`skills/last30days/scripts/lib/planner.py:62-76` build_discovery_plan | nominate의 X 입력 | R-44, R-45 |
| C-48 | `skills/last30days/scripts/lib/pipeline.py:7747-7850` _retrieve_stream<br>`skills/last30days/scripts/lib/pipeline.py:6454-6573` _legacy_artifact_outcome·_summarize_lane_failures·_resolve_stream_outcome<br>`skills/last30days/scripts/lib/pipeline.py:7669-7677` _detail_rate_limits_source<br>`skills/last30days/scripts/lib/http.py:1368-1411` capture_failures·tee_failures<br>`skills/last30days/scripts/lib/http.py:1525-1539` _record_failure·_raise | stream outcome 결정과 rate limit 차단 | R-46 |
| C-49 | `skills/last30days/scripts/last30days.py:3763-3783` _person_resolve_step<br>`skills/last30days/scripts/lib/person.py:307-325` apply_derived_handles<br>`skills/last30days/scripts/last30days.py:5756-5836` main | 유효 x_handle 채우기. entity 판정·auto_resolve·official_site_socials 내부는 경계 | R-47 |
| C-50 | `skills/last30days/scripts/last30days.py:4692` main<br>`skills/last30days/scripts/last30days.py:5700-5710` main<br>`skills/last30days/scripts/lib/pipeline.py:292-309` _finalization_deadline | finalization cutoff 값 | R-07 |
| C-51 | `skills/last30days/scripts/lib/pipeline.py:4694-4711` _batch_subject_handles<br>`skills/last30days/scripts/lib/pipeline.py:4964-5014` _normalize_score_dedupe<br>`skills/last30days/scripts/lib/signals.py:625-715` prune_low_relevance | 병합 시 floor 면제와 dedupe(판정식은 7행 경계) | R-22, R-42 |

### 1.6 수락 사례

출처: 모두 구현에서 도출(원본 테스트는 열지 않았다). 외부 서비스를 대체물로 바꾸므로 실제 API 호환성은 검증하지 않는다.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | pin 없음, cookie pair와 `XAI_API_KEY`, `X_BEARER_TOKEN` 있음 | chain은 bird, xai 순. xapi·grok 없음 |
| T-02 | R-02 | `LAST30DAYS_X_BACKEND=xquik`, key 없음, 다른 key 있음 | 빈 chain |
| T-03 | R-09, R-10 | 1번 backend 401, 2번이 3건 | 3건 사용, source 상태 auth_failed, detail에 served via |
| T-04 | R-11 | 1번 429, 2번 정상 0건 | "All X backends failed", rate_limited. X가 이후 차단 대상 |
| T-05 | R-11 | 전부 정상 0건 | 빈 결과, 오류 없음 |
| T-06 | R-09 | 1번이 item과 오류를 함께 반환 | 2번 호출 없음, 부분 실패 표시 |
| T-07 | R-07 | budget 설정 `abc` / `1000` | 90 / 240 |
| T-08 | R-14 | default depth, 10건 중 2건만 on-topic | 같은 backend 재검색 1회, off-topic 제거 |
| T-09 | R-18 | `--x-related=bob`, bob이 상위 3 후보이고 on-topic 1건 | bob의 lane 검색 없음 |
| T-10 | R-19 | chain이 xai뿐 | 보강 검색 없음 |
| T-11 | R-33 | search/all이 403 + 미가입 marker | recent 1회, 7일로 잘리면 경고 receipt |
| T-12 | R-36 | 2번째 query가 401 | item 0, 인증 오류 |
| T-13 | R-39 | 7시간 전 `generated_at` | exit 2, 수집 시작 안 함 |
| T-14 | R-40, R-41 | from lane의 handle이 `--x-handle`에 없음 | topic으로 강등, note |
| T-15 | R-38 | host lane 선언, 파일 없음, bird 가용 | backend 호출 0, X 상태 error |
| T-16 | R-43 | 날짜 없는 item과 창 밖 item | 전자만 남음 |
| T-17 | R-44 | domain 빈 discovery | X 요청 없음 |
| T-18 | R-15, R-16 | `--max-source-fetches 0`, default depth, 계획에 X | 본 수집 호출 0, thin retry가 backend 호출 |
| T-19 | R-46 | xquik 1번째 query 성공, 2번째 429 | item 유지, detail rate_limited, 이후 X 호출 차단 |

## 2부. 근거

### 2.1 요구사항별 근거

C-ID의 위치를 재사용한다. 모든 항목은 `last30days-skill@2107c76` 정적 읽기다.

| R-ID | 근거 | 확인 방법·한계 |
|---|---|---|
| R-01 | C-01, C-02, C-03 | 구현부 읽기 |
| R-02 | C-02, C-03 | 구현부 읽기 |
| R-03 | C-03 | 구현부 읽기 |
| R-04 | C-04, C-05 | 구현부 읽기 |
| R-05 | C-05, C-06 | 호출부 검색: `_run_bird_search`는 topic 검색과 probe에서 쓰고, `search_handles`·`search_mentions`는 `subproc`를 직접 부른다(`bird_x.py` 안에서 확인) |
| R-06 | C-07 | 구현부 읽기 |
| R-07 | C-08, C-50 | 구현부 읽기 |
| R-08 | C-09 | 구현부 읽기 |
| R-09 | C-09, C-10, C-12 | 구현부 읽기 |
| R-10 | C-09 | 구현부 읽기 |
| R-11 | C-09, C-12 | 구현부 읽기 |
| R-12 | C-09 | 구현부 읽기 |
| R-13 | C-11 | 구현부 읽기 |
| R-14 | C-13, C-14, C-15 | `_warnings` 소비자: `skills/last30days/scripts`에서 `"_warnings"`·`_warnings'` 문자열 검색, 쓰는 곳(`pipeline.py:8918`) 외 읽는 곳을 찾지 못함. artifact 통째로 순회하는 코드는 놓칠 수 있다. `x_judge.prune_off_topic_items` 호출처도 같은 범위에서 정의 외 없음 |
| R-15 | C-16 | 구현부 읽기 |
| R-16 | C-17 | `fetch_memo` 설명(파일 머리말)도 thin retry의 반복을 전제한다. 실행 확인 없음 |
| R-17 | C-18, C-19 | 구현부 읽기 |
| R-18 | C-14, C-19 | 구현부 읽기 |
| R-19 | C-20 | 구현부 읽기 |
| R-20 | C-21, C-34 | 구현부 읽기 |
| R-21 | C-20, C-26, C-34, C-36, C-40 | bird lane의 상태 분류는 `pipeline.py:6879-6891`의 문자열 조건에서 도출. 주석은 bird 실패가 모두 transport라고 적지만 `bird_x.py:1055-1058`은 응답 `error`(인증 문구 가능)를 그대로 넘긴다 |
| R-22 | C-21, C-51 | 구현부 읽기 |
| R-23 | C-22 | 구현부 읽기 |
| R-24 | C-15, C-22 | 구현부 읽기 |
| R-25 | C-23, C-24 | 구현부 읽기 |
| R-26 | C-25 | 구현부 읽기 |
| R-27 | C-15, C-27 | `quoteCount`: `vendor/bird-search/lib/twitter-client-utils.js`에서 `quoteCount` 검색 결과 없음. 다른 키 이름 가능성은 `mapTweetResult` 반환 객체 확인으로 배제 |
| R-28 | C-28 | 구현부 읽기 |
| R-29 | C-29 | 구현부 읽기 |
| R-30 | C-30, C-31 | 구현부 읽기 |
| R-31 | C-32 | 구현부 읽기 |
| R-32 | C-33 | 구현부 읽기 |
| R-33 | C-35 | 구현부 읽기 |
| R-34 | C-37 | 구현부 읽기 |
| R-35 | C-38 | 구현부 읽기 |
| R-36 | C-39, C-40 | `xquik.py:293-297` |
| R-37 | C-41 | 구현부 읽기 |
| R-38 | C-42 | 구현부 읽기 |
| R-39 | C-43 | 구현부 읽기 |
| R-40 | C-43 | 구현부 읽기 |
| R-41 | C-44 | 구현부 읽기 |
| R-42 | C-45, C-51 | 구현부 읽기 |
| R-43 | C-44, C-46 | 구현부 읽기 |
| R-44 | C-47 | 구현부 읽기 |
| R-45 | C-47 | `pipeline.py:1905-1908`의 `suppress_x_host_lane` 기본값 False와 `pipeline.py:880-887`, `1228-1249`에서 도출. 실행 확인 없음 |
| R-46 | C-48 | 구현부 읽기. 보강 검색이 wrapper 밖이라는 것은 `_run_supplemental_searches`가 adapter를 직접 부르는 데서 확인. 실행 확인 없음 |
| R-47 | C-49 | 구현부 읽기. comparison·drill 경로의 handle 해석(`last30days.py:2282`, `:6240-6250`)은 이 규칙 밖 |

문서와 구현의 차이(구현을 사실로 썼다):

- `skills/last30days/scripts/lib/xurl_x.py:1-12`의 "Priority: xAI API > Bird/GraphQL > xurl"은 실제 순서(`skills/last30days/scripts/lib/env.py:1867`, bird 먼저)와 다르다.
- `skills/last30days/scripts/lib/pipeline.py:6852-6858` 주석의 "from:/mentions lanes … grok, bird, xapi, or xquik" 중 주제 AND는 grok만 적용한다(`:6946`, `:7007`, `:7032`).
- `skills/last30days/scripts/lib/pipeline.py:1899-1904`의 discovery 오류 문구는 지원 source에 x를 빠뜨리지만 `DISCOVERY_SOURCES`에는 x가 있다(`:110`).
- `env._apply_x_pair` 주석(`skills/last30days/scripts/lib/env.py:1265-1271`)의 "half-pair를 섞지 않는다"는 native 추출 경로(`:1619-1682`)에는 적용되지 않는다(R-04).

### 2.4 검토 기록

- 방식: 독립 검토 1회(coordinator가 전달한 불일치 목록)와 작성자의 원본 줄 재확인. `ready` 판정용 전체 대조는 끝나지 않아 `draft`다.
- 대조한 R-ID와 결과(모두 불일치 확인 → 수정): R-15(cap은 본 수집에만), R-14(재검색 오류 반영 조건), R-12(재검색 warning 미전달), R-10(상태 분기), R-22와 1.2(병합 시 floor·dedupe, 면제 handle), R-13(대기자 공유·LRU·cancel), R-07(CLI cutoff). 연쇄 수정: R-11, R-16, R-42.
- 누락 보완: R-46(stream wrapper outcome), R-47(x_handle 자동 채움), C-48~C-51, T-18~T-19.
- 대조하지 않은 R-ID: 위에 적은 것 외 전부(R-01~R-06, R-08, R-09, R-17~R-21, R-23~R-41, R-43~R-45). 검토자가 보고 문제없다고 확인한 범위는 전달받지 않았다.
- 재구현: 미수행.
- 메인 점검(2026-11-30): R-15의 thin retry 부분(`pipeline.py:7325-7442`)을 대조 — 일치. U-01·U-02가 남아 `draft`.
