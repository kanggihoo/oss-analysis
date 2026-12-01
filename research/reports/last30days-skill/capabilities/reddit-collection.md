---
sha: "2107c767942af0e3b15c387f6ef3509179c5e91d"
created: 2026-11-30
updated: 2026-11-30
sources:
  - skills/last30days/scripts/lib/pipeline.py
  - skills/last30days/scripts/lib/reddit.py
  - skills/last30days/scripts/lib/reddit_public.py
  - skills/last30days/scripts/lib/reddit_keyless.py
  - skills/last30days/scripts/lib/reddit_search.py
  - skills/last30days/scripts/lib/reddit_listing.py
  - skills/last30days/scripts/lib/reddit_shreddit.py
  - skills/last30days/scripts/lib/reddit_arctic.py
  - skills/last30days/scripts/lib/reddit_discover.py
  - skills/last30days/scripts/lib/reddit_hydrate.py
  - skills/last30days/scripts/lib/reddit_refs.py
  - skills/last30days/scripts/lib/reddit_enrich.py
  - skills/last30days/scripts/lib/reddit_session.py
  - skills/last30days/scripts/lib/reddit_health.py
  - skills/last30days/scripts/lib/reddit_envelope.py
  - skills/last30days/scripts/lib/http.py
  - skills/last30days/scripts/lib/env.py
  - skills/last30days/scripts/lib/planner.py
  - skills/last30days/scripts/lib/normalize.py
  - skills/last30days/scripts/lib/grounding.py
  - skills/last30days/scripts/lib/web_search_keyless.py
  - skills/last30days/scripts/lib/relevance.py
  - skills/last30days/scripts/lib/rerank.py
  - skills/last30days/scripts/lib/query.py
  - skills/last30days/scripts/lib/categories.py
  - skills/last30days/scripts/lib/snippet.py
  - skills/last30days/scripts/lib/doctor.py
  - skills/last30days/scripts/last30days.py
  - skills/last30days/references/reddit-session.md
depends: []
status: ready
---

# Reddit 수집

> 토픽·기간·depth(`quick`/`default`/`deep`)·subreddit 힌트를 받아, 무료 경로(로그인 세션, host가 넘긴 thread 목록, 비로그인 검색·listing·웹 검색, 공개 아카이브)와 유료 backend(ScrapeCreators)로 Reddit thread와 comment를 모으고, 어느 경로가 성공·실패했는지를 함께 돌려준다.

## 1부. 동작 설명

용어
- **lane**: 한 번의 Reddit stream(subquery 하나)에서 도는 무료 수집 묶음과 그 시간 예산.
- **shreddit**: reddit.com 새 웹이 쓰는 `/svc/shreddit/...` HTML 조각 endpoint.
- **Arctic Shift**: `arctic-shift.photon-reddit.com`의 제3자 Reddit 아카이브 API.
- **hydrate**: thread ID·URL만 있는 후보에 제목·점수·comment를 채우는 단계.
- **web floor**: 일반 웹 검색(`site:reddit.com ...`)으로 thread URL을 찾는 경로.

### 1.1 한눈에 보는 흐름

1. pipeline이 subquery마다 Reddit stream을 연다. 검색어는 사용자의 원래 토픽(`raw_topic`)이고, 없을 때만 planner의 `search_query`다.
2. 기본은 **무료 우선**이다. `LAST30DAYS_REDDIT_BACKEND=scrapecreators`이고 key가 있으면 ScrapeCreators를 먼저 부르고 무료 경로가 fallback이 된다.
3. 무료 lane은 후보를 모은다: host thread 목록 → 로그인 세션 → (세션이 아무것도 못 냈을 때) 비로그인 site search → (세션 결과가 부족할 때) web floor → subreddit listing(+아카이브 보충). 이어 thread 단위로 병합하고 빈 점수를 아카이브에서 채운다.
4. 기간·관련도 필터를 거쳐 일부 thread에 comment를 붙인다.
5. 무료 결과 중 토픽에 맞는 thread가 기준(기본 5)보다 적고 key가 있으면 ScrapeCreators로 보충해 병합한다.
6. stream은 thread 목록과 outcome(실패 상태, 경로별 요약 문장)을 돌려준다. 점수화 뒤 살아남은 thread 중 comment가 없는 것에 한 번 더 comment를 붙인다.
7. 트렌드 발굴(`--discover`)은 위 흐름을 쓰지 않고, subreddit의 `rising`·`top`(week) listing만 훑는다.

### 1.2 범위·통합 지점

- 제공: 토픽 검색, subreddit listing, comment 보강, keyless fallback chain, 동의된 로그인 세션 사용, 경로 health cache, host thread 파일 입력, ScrapeCreators backend, 발굴용 listing.
- 제외(경계만): 점수화·dedupe·cluster·rerank(수집 안의 거친 필터는 포함), 세션 동의 대화와 `setup --reddit-session`, 브라우저 cookie 해독(`cookie_extract`), 일반 웹 검색 구현, 공통 HTTP transport, query planner, `doctor`. Hacker News·Digg·YouTube·arXiv 수집은 사용자 제외.
- 외부 의존(호출자가 제공):
  - HTTP transport: timeout, `retries`, monotonic deadline, 취소, 실패를 호출 context의 목록에 모으는 capture/tee, 429의 header 기반 지연, redirect guard. 실패 객체는 `status_code`와 `outcome_state`(rate-limited, timeout, schema-drift 등)를 가진다.
  - 웹 검색 `keyless_search(query, (from,to), config, count, freshness, accept_result, deadline) -> (items, artifact)`: 예외 없이 `url·title·date`를 가진 items와 `keyless_rungs`(엔진별 상태), `keyless_searxng`를 준다. Reddit 질의의 순서는 brave → ddg → startpage → (설정 시) SearXNG이며 결과가 나오면 멈춘다.
  - 설정(`config`), cookie 읽기, 토픽 텍스트 helper(1.5).
- 소유 상태·부작용:

| 상태 | 수명 | 내용 |
|---|---|---|
| 요청 memo: keyless GET(512개), 세션 GET(128개), Arctic 응답·점수, site search 결과, web 질의, ScrapeCreators 결과 | 한 CLI 실행(시작 때 reset) | 동시 요청은 하나만 실제로 보내고 나머지는 기다린다 |
| 세션 객체(cookie, 요청 수, 상태, 확인한 public subreddit) | 한 실행 | cookie는 `repr`에 안 나오고 fingerprint(SHA-256 앞 16자)만 남긴다 |
| `<CONFIG_DIR>/reddit-health.json` | 파일, 실행 간 유지 | 경로별 `ok`/`blocked`만 저장(1.4 R-27) |
| 전역 keyless rate limiter | 프로세스 | 기본 1 req/s, burst 2 |

### 1.3 인터페이스와 데이터 의미

**입력·설정**

| 이름 | 타입·기본값 | 의미·제약 |
|---|---|---|
| topic | string | 검색어, topic bar의 기준, ScrapeCreators memo key |
| from_date, to_date | `YYYY-MM-DD` | 검색 time filter와 결과 필터에 쓴다 |
| depth | `quick`/`default`/`deep`, 모르면 default | 1.5의 한도표 |
| `--subreddits` | list, 접두 `r/` 제거 | 대상 subreddit(검색·listing·SC subreddit 검색) |
| `--dedicated-subreddits` | list | 토픽 전용 sub. `top·hot·new` listing 전부, 관련도 필터 면제. 비교 실행의 개별 entity에는 넘기지 않는다 |
| `--reddit-threads` | 파일 경로 또는 `-`(stdin) | host가 찾은 thread 목록(아래) |
| `SCRAPECREATORS_API_KEY` | string, 쉼표 목록이면 실행마다 하나를 무작위 선택 | 유료 backend |
| `SCRAPECREATORS_BASE_URL`(`SCRAPE_CREATORS_BASE_URL`) | URL | https(localhost만 http) 아니면 경고 후 기본값 |
| `LAST30DAYS_REDDIT_BACKEND` | `scrapecreators`면 SC 우선 | key가 없으면 무시 |
| `LAST30DAYS_REDDIT_SC_MIN_ITEMS` | int, 미설정 5 | 보충 기준. 0은 "비었을 때만", 해석 불가 값은 0, 음수는 0 |
| `LAST30DAYS_REDDIT_KEYLESS_RATE` | 프로세스 환경변수, req/s, 기본 1.0 | 0 이하·비유한·해석 불가면 1.0 |
| `LAST30DAYS_SEARXNG_URL` | URL | web floor의 마지막 검색 엔진 |
| `REDDIT_BROWSER_CONSENT`, `REDDIT_FROM_BROWSER`, `LAST30DAYS_REDDIT_SESSION_SCHEDULED`, `FROM_BROWSER` | | 세션 gate(R-19) |
| `EXCLUDE_SOURCES` | 쉼표 목록 | `reddit`이면 thread 파일을 무시 |

**host thread 파일** (`last30days-reddit-threads/1`): `{"schema": "last30days-reddit-threads/1", "topic": str, "threads": [{"url"?: str, "id"?: str}]}`. 1 MiB 이하, entry 1~1000개, 앞에서부터 유효·중복 없는 50개만 사용. 검증 규칙은 C-12.

**thread (수집 결과의 한 항목, map)**

| 필드 | 의미 |
|---|---|
| `id` | 목록 안 순번 `R1..`. 영구 ID가 아니다 |
| `title`, `url`, `subreddit`, `date`(`YYYY-MM-DD` 또는 null) | |
| `engagement` | `{score, num_comments, upvote_ratio}`. 아카이브·hydrate 경로는 score·num_comments가 null일 수 있다. 대부분의 경로는 최상위 `score`, `num_comments`도 같이 둔다(SC 항목은 `engagement`만) |
| `engagement_source` | `live` > `arctic` > `arctic-pending`(36시간 미만 아카이브, score=null) > `unknown`. 필드가 없으면 병합 때 score가 0이 아닌 수면 live, 아니면 unknown. listing의 부분 점수 비교(`score_rank(None)`)는 없음을 live로 본다 |
| `relevance`, `why_relevant`, `selftext`, `author`, `created_utc` | 경로에 따라 없을 수 있다. relevance는 대개 토픽-제목 token 겹침 |
| `metadata.post_id` | Reddit base36 ID. SC 항목은 대신 `reddit_id` |
| `provenance` | `session·host·search·web·listing`(+`sc`) 목록. SC 항목과 일부 병합 전 항목에는 없다 |
| `dedicated`, `topic_bar` | 관련도 필터 면제 표시 |
| `top_comments` | comment 목록: `score, date, author, excerpt, url`, 경로에 따라 `id, depth, is_uploader, matched, score_pending, body, permalink, created_utc` |
| `comment_insights` | string 목록(shreddit·SC 보강 경로만) |
| `comments_source` | `session`/`arctic`/`sc`/`+`로 이은 값. shreddit 보강은 쓰지 않는다 |
| `matched_comment` | `{id, date, url}`. 세션 comment 검색에 걸린 댓글. 이 날짜가 기간 안이면 오래된 thread도 남는다 |
| `comment_only_match` | 제목·본문에는 토픽이 없고 matched comment에만 있음 |

downstream 변환(`SourceItem`)에서 `author`는 비우고 OP 이름은 `metadata.post_author`로, `subreddit`은 `container`로 간다(C-15).

**연산**

| 연산 | 반환 |
|---|---|
| `search_reddit_public(topic, from, to, depth, subreddits, dedicated_subreddits, config)` | thread 목록. 이름과 달리 `.json` 검색이 아니라 무료 lane 전체(`reddit_keyless.search_and_enrich`) |
| `search_and_enrich_memo(topic, from, to, depth, token, subreddits)` (SC) | `{items, error?, incomplete?, incomplete_note?, comments_incomplete?, comments_note?}` |
| stream | `(items, artifact)`. artifact의 `_source_outcome{state, detail, attempted}`(실패), `_source_outcome_detail`(설명 문장), `_source_outcome_detail_state`. 예외 `SourceRunError(message, state, lane_notes)` |
| `fetch_discovery_listings(subreddits, query, depth)` | `{items: thread[], errors: string[]}` |
| `enrich_source_items(items, depth, deadline)` | 같은 객체를 제자리에서 보강 |

### 1.4 행동 규칙

모든 규칙의 검증 수준은 `코드 확인`이다(예외는 칸에 표시). 위치는 2.1.

**backend 선택과 결과 상태**

| ID | 조건 | 결과 | 수준 |
|---|---|---|---|
| R-01 | Reddit source | 설정 없이 항상 사용 가능한 source다. 같은 실행에서 Reddit이 rate-limited로 등록되면 이후 stream은 `([], {})`. 취소·시간 초과 뒤 시작한 stream은 `timeout, attempted=false` | 코드 확인 |
| R-02 | 무료 우선(기본) | 남은 시간 rem에서 margin=min(20s, rem×0.15), SC key가 있으면 reserve=min(45s, rem×0.35)를 빼 lane deadline으로 삼는다. deadline이 없으면 무제한 | 코드 확인 |
| R-03 | 무료 lane 결과 처리, key 없음 | 예외 → `SourceRunError`. 결과 없음+시간 초과 → timeout(이미 잡힌 HTTP 실패가 있으면 그쪽에 맡긴다). 결과 없음+요청한 모든 경로가 실패(`web` 요약 항목 제외) → 429만이면 rate-limited, 아니면 unreachable. 그 밖의 빈 결과는 정상 "결과 없음"(단 R-07) | 코드 확인 |
| R-04 | key 있음, 보충 판단 | on-topic 수 < max(min_items,1)이면 SC 보충. min_items>0이면 on-topic은 downstream과 같은 normalize·relevance prune을 통과할 개수(계산 실패 시 원 개수), 0이면 원 개수 | 코드 확인 |
| R-05 | 보충 실행 | 남은 시간(deadline−5s)이 8s 미만이면 시도하지 않고 timeout. 넘기면 취소 신호를 보내고 기다리지 않는다. 실패 시 무료 결과가 있으면 그대로 반환하고 실패는 detail 문장으로만 남긴다(SC 429는 detail state에도 넣지 않는다). 무료 결과가 0건이면(무료 lane이 예외·시간 초과였어도) 예외를 올리지 않고 빈 목록과 SC 실패 상태의 outcome(detail에 무료 경로 실패 목록)을 반환한다. 무료 결과가 있을 때 SC의 HTTP 실패는 stream 실패 목록에 섞지 않는다 | 코드 확인 |
| R-06 | 보충 성공 | post ID로 병합. 겹치면 무료 사본을 남기고 더 높은 등급의 점수, 더 큰 comment 수, comment 합집합(10개)을 흡수. 병합 결과가 비었을 때의 순서: (1) 무료 web 경로가 실제로 잘림 → SC incomplete note가 있고 잡힌 실패가 timeout뿐이면 그 note, 아니면 일반 timeout(잡힌 실패가 있으면 stream에 맡김) → (2) 무료 전 경로 실패 → (3) SC incomplete → (4) lane 남은 시간 부족으로 본 무료 timeout. 그 외에 무료 lane이 예외였으면 병합 결과에 그 실패 상태를 붙인다 | 코드 확인 |
| R-07 | stream 마감 | outcome 후보는 artifact가 선언한 outcome과 잡힌 HTTP 실패 중 가장 구체적인 것이다. 선언 outcome이 없거나 그 상태가 일반 `error`이고 잡힌 실패가 더 구체적이면 잡힌 실패가 대신하고, 그 밖에는 선언 outcome을 유지한다. artifact에 선언 outcome이 있으면(결과가 있어도) 또는 결과가 비었으면 이 값을 stream outcome으로 쓰고 요약은 붙이지 않는다. 선언 outcome 없이 결과가 있으면 outcome은 두지 않고 "N sub-request(s) ..." 요약과 detail state만 덧붙인다. outcome이 rate-limited면 이 실행의 이후 Reddit stream을 건너뛴다. 단 결과를 낸 stream의 detail-state rate-limit은 Reddit에 적용하지 않는다 | 코드 확인 |
| R-08 | SC 우선 pin | SC 결과가 있으면 반환(incomplete note 첨부). 없거나 예외면 무료 lane으로 fallback(세션·thread 파일 없음, dedicated sub 미전달). fallback이 성공하고 SC 실패가 rate-limited면 partial로 바꿔 보고. 둘 다 실패면 `SourceRunError`. 예외·실패 기록 없이 둘 다 비면 R-07과 timeout 판정 | 코드 확인 |
| R-09 | thin retry(quick 제외, Reddit 결과 3개 미만이고 오류 없음) | stream을 다시 돈다. 대상에서 빠지는 경우: 오류가 기록된 source, 호출자의 skip 목록·retry 면제 source(Reddit은 어느 쪽에도 없음), rate-limited로 등록된 source, core subject가 빈 토픽, 취소된 실행. host thread는 retry label이 배정 대상이 아니어서 다시 나오지 않는다(`추론`). core subject로 바꾼 subquery를 만들지만 `raw_topic=topic`을 넘기므로 Reddit 검색어는 처음과 같다 | 코드 확인 |

**무료 lane: 후보 수집**

| ID | 조건 | 결과 | 수준 |
|---|---|---|---|
| R-10 | 순서 | host thread → 세션 → site search → web floor → dedicated listing → targeted listing. 남은 시간이 2s 미만이면 이후 단계를 건너뛴다. 단 dedicated listing은 진입 검사가 없다. 세션이 thread를 하나라도 내면 site search 생략, 세션의 제목 on-topic 수 ≥ max(min_items,1)이면 web floor도 생략 | 코드 확인 |
| R-11 | 단계 deadline | 각 단계는 별도 thread에서 돌고 lane deadline 3s 전(단계 자체)과 deadline(대기)으로 끊는다. 끊긴 단계는 기본값(대개 빈 결과)이고 다른 단계는 계속한다. 예외도 lane을 중단시키지 않는다 | 코드 확인 |
| R-12 | site search | 대상 sub마다 1 page + global 최대 2/4/8 page(cursor), sort=relevance, time filter는 R-30. 결과는 stream별 round-robin 병합 후 10/25/50개. 429는 1.0~1.5s 뒤 한 번 재시도. `HTTP 403: Blocked`나 검색 결과가 아닌 page가 오면 이번 실행의 남은 site search를 멈추고 health에 blocked 기록. 완전하면서 1건 이상인 결과와, 차단이 감지된 실행의 결과(0건 포함)만 run cache에 둔다. 완전한 0건은 cache하지 않는다 | 코드 확인 |
| R-13 | web floor | 질의 최대 2개(`site:reddit.com {topic}`, 첫 sub가 있으면 `... r/{sub} {topic}`), 질의당 20개, 토픽당 실행 전체에서 2개. Reddit thread URL만 채택, hydrate(R-16) 후 **topic bar** 통과분만: 제목이 토픽을 언급하거나, 대상/dedicated sub이면서 본문이 언급. 시간 예산 중 min(8s, 40%)를 hydrate 몫으로 남긴다 | 코드 확인 |
| R-14 | listing | sub×sort(quick `top`, default `top,hot`, deep `top,hot,new`; dedicated는 항상 셋)를 shreddit에서 4개 병렬로 가져온다. `r/all`은 `/r/all/{sort}/` HTML. 차단·challenge page(카드 없음)는 실패다. sub가 있으면 Arctic listing을 **항상** 추가로 가져와 URL/thread 중복을 뺀 것만 보충하고, 36시간 미만 아카이브 점수는 null로 한다 | 코드 확인 |
| R-15 | Arctic listing | `r/all` 제외. 기간이 없으면(발굴 R-36) sub당 요청 하나(`sort=desc`, limit=10/25/50, sort가 둘 이상이면 2배)이고 점수순 정렬·절단을 하지 않는다. 기간이 있으면(from/to 중 하나라도) 최대 4구간(약 7일 이상)으로 나눠 최신 구간부터 limit=100, sub별 점수순으로 10/25/50(sort가 둘 이상이면 2배)만 남김. 요청 간 0.4s, 422는 첫 바퀴 뒤에 한 번 다시 요청, 전체 45s 상한 | 코드 확인 |
| R-16 | hydrate | 같은 post ID의 ref를 합친 뒤: 세션 JSON(있을 때) → Arctic `posts/ids`(100개 묶음) → 검색 결과 정보만 가진 stub(`unknown`). 세션만 찾았고 공개 사본이 없는 thread는 버린다. 기간 밖은 버리되 날짜 없음과 기간 안 matched comment는 남긴다. comment는 `unknown`이 아니고 comment가 없고 수가 0이 아닌 thread를 토론량순 4/8/12개까지, Arctic tree로 최대 10개(36시간 미만 comment는 `score=null`, `score_pending=true`이고 점수 있는 comment 뒤에 정렬), 전체 30s. 성공 없이 2번 실패하면 중단. Arctic이 down/throttled면 comment 단계를 생략 | 코드 확인 |
| R-17 | thread 파일 | 읽기 실패·형식 위반·토픽 불일치·credential 디렉터리 안 파일은 실행 전에 exit 2. 토픽 없음·비교 실행도 exit 2, Reddit을 수집하지 않으면 경고 후 무시, hosted backend와 함께는 거부. hydrate는 실행당 한 번(처음 연 lane의 예산), 제목 없는 unhydrated·기간 밖·off-topic을 버린다. 남은 thread는 제목 token이 가장 많이 겹치는 subquery 하나에 배정하고(동점은 앞) 배정 label당 한 번만 낸다 | 코드 확인 |
| R-18 | 병합·점수 보충 | thread 키(post ID)로 병합. 우선 사본은 dedicated/listing → 세션 → search이고 host·web은 마지막에 합치며 합쳐지면 `topic_bar`. search 항목은 listing의 알려진 점수를 post ID로 받는다. 그 뒤에도 점수가 없고 근거 등급이 없는(또는 web/host/session 출처가 아닌 unknown) thread는 Arctic에서 50개씩 최대 3묶음 점수를 채운다 | 코드 확인 |

**로그인 세션**

| ID | 조건 | 결과 | 수준 |
|---|---|---|---|
| R-19 | gate | 모두 만족해야 세션 사용: `FROM_BROWSER`≠off, 이번 실행의 cookie mode=`read`, `REDDIT_BROWSER_CONSENT` 참, `REDDIT_FROM_BROWSER`가 지원 browser, Grok Bot host 아님, hosted backend 아님, scheduled 실행이면 별도 opt-in. Reddit 동의가 있으면 전역 `BROWSER_CONSENT` 거부는 무시. SC-primary 경로는 세션을 쓰지 않는다 | 코드 확인 |
| R-20 | cookie | 실행당 한 번 `.reddit.com`의 `reddit_session` 하나만 읽는다(Windows는 firefox만). 실패는 `not-logged-in`/`permission-denied`/`unsupported-encryption`/`error`로 로그 후 비로그인으로 진행. cookie는 https reddit.com(하위 domain 포함)에만 보내고 redirect도 같은 조건. fixture 기록에서 가린다 | 코드 확인 |
| R-21 | 예산 | 실행당 60 요청, entity당 60÷entity 수(최소 1). 별도 limiter 1 req/s, burst 2. 성공 응답은 URL memo(재사용은 예산 환불) | 코드 확인 |
| R-22 | 상태 판정 | 검색 page: 200+`user-logged-in` → ok, 200 그 외·403 → session-expired, 429 → 한 번 재요청 후에도면 throttled, 그 외 error. expired/throttled면 이 실행에서 세션 중지(모은 ref의 처리는 R-23), health 기록(expired는 `blocked`+cookie fingerprint라 6시간 유지, throttled는 실행 한정). expired면 재로그인 안내를 lane note로 낸다 | 코드 확인 |
| R-23 | 검색 | post 검색 1/2/3 page → comment 검색(`sort=new`) 1 → community 검색 1 → 허용 community 최대 3곳의 sub 검색. 중간 실패는 그 지점에서 끝낸다. 검색 단계에서 session-expired면 모은 ref를 모두 버리고 세션 결과는 빈 목록이다(hydrate 안 함). throttled·error면 모은 ref를 hydrate해 쓴다(throttled 뒤에는 세션 요청 없이 공개 경로로 hydrate하며 세션의 matched comment 합치기도 하지 않는다). 검색은 성공하고 hydrate 중 expired가 되면 남은 항목은 유지하고 상태·재로그인 note만 남긴다. 완주한 ok/empty 결과만 (토픽, depth, window, 지정 sub) key로 cache | 코드 확인 |
| R-24 | 공개 범위 | over-18은 항상 제외. quarantined·비공개 type은 사용자가 이름을 댄 sub(토픽의 `r/x`, dedicated)만. 자동 발견한 비교 상대 entity는 지정 sub를 빈 집합으로 둔다. thread JSON의 viewer 전용 필드(좋아요·저장·moderator 필드 등)는 버린다. 허용 안 되는 thread는 결과 전체에서 뺀다(DROP) | 코드 확인 |
| R-25 | thread JSON | 8/15/25개까지(세션 검색으로 찾은 것, matched comment 있는 것 우선), `limit=20&depth=1&sort=top`, comment 10개(변환은 C-22: `t1`만, 본문 빈 것과 삭제 작성자 제외, 점수순, `depth=0`, `is_submitter`→`is_uploader`). 비공개 사유 403은 DROP. 그 밖의 403이 연속 2회면 세션 expired로 보고 그 연속분은 DROP하지 않고 다음 경로로 넘김. 성공·확인 이력이 없는 단일 403은 "로그아웃" 문구가 있을 때만 expired, 아니면 DROP. 429는 throttled로 중단. 못 가져온 thread는 public으로 확인한 sub면 검색 결과 정보를 대신 쓴다 | 코드 확인 |
| R-26 | matched comment·topic bar | 확인되지 않은 sub(비공개 가능성)의 matched comment는 붙이지 않는다. 아카이브가 다른 sub라고 하면 제거. 세션 결과는 제목·본문이 토픽을 언급한 것 전부 + comment만 언급한 것은 합계 8개가 될 때까지 | 코드 확인 |

**health, 필터, 보강, 발굴**

| ID | 조건 | 결과 | 수준 |
|---|---|---|---|
| R-27 | 경로 health | 파일에는 `ok`·`blocked`만(0600 원자 교체, file lock 실패 시 저장 생략). 실행 중에는 `blocked`와 `throttled` 경로를 모두 건너뛴다. 실행 간에는 `blocked`만 6시간 건너뛰며 세션은 같은 cookie fingerprint일 때만이다. 실행 중 blocked/throttled는 ok로 덮지 못한다. skip을 확인하는 경로: site search, 세션, web 검색 엔진(brave/ddg/startpage), hydrate의 Arctic. Arctic listing·점수 조회는 확인하지 않는다. `doctor`가 cache를 지울 수 있다 | 코드 확인 |
| R-28 | keyless 최종 필터 | 날짜 없음·기간 안(또는 matched comment 기간 안)만. `dedicated`/`topic_bar`/relevance≥0.1이 5개 이상이면 그것만, 아니면 면제 또는 relevance>0인 것(그것도 없으면 전부). comment slot은 먼저 (score, relevance, date) 내림차순으로 정렬한 뒤 topic 언급 항목 우선, 각 층 안에서 comment 수순(안정 정렬)으로 앞 4/8/12개다. 이미 comment가 있는 항목도 slot을 차지하며 요청만 생략한다. 4병렬, 45s+limiter 대기 여유(lane deadline 이내). 최종 정렬은 relevance + min(0.25, log10(score+comments+1)/20) | 코드 확인 |
| R-29 | shreddit comment | `/svc/shreddit/comments/r/{sub}/t3_{id}?sort=top`, 재시도 없음. 삭제·bot 작성자·본문 없음 제외, 점수순 12개. `total-comments=0`이면 끝, 그 밖에 comment를 못 얻으면(요청 실패·sub 미상 포함) Arctic tree(500행, bot 제외, 점수순 12개). 실패는 빈 값이며 예외를 내지 않는다. 적용 시 comment가 있으면 `top_comments`를 교체하고 `comment_insights`(비어 있지 않을 때)를 넣으며, 응답의 `total-comments`가 있으면 더 작아도 `num_comments`를 덮어쓴다. `is_uploader`는 원본 표시, 없으면 OP 이름 비교 | 코드 확인 |
| R-30 | time filter | span과 "from_date부터 오늘까지" 중 큰 일수+1 → ≤1 day, ≤7 week, ≤31 month, ≤366 year, 그 외 all. 날짜 해석 불가면 month | 코드 확인 |
| R-31 | 점수화 후 보강 | 살아남은 Reddit 항목 앞 6/12/16개 중 comment가 없고 수가 0이 아닌 것에 R-29, 30s(finalization deadline 이내), 4병렬. 예산이 2s 미만이면 생략. comment를 얻은 항목은 `metadata.top_comments`·`comment_insights`(없으면 빈 목록)를 쓰고 `post_author`(없으면 author)로 `is_uploader`를 채운다. `engagement.num_comments`는 값이 오면 comment가 없어도 덮어쓴다 | 코드 확인 |
| R-32 | SC 검색 | 지정 sub 전부에 core 검색(최대 5병렬) → global 질의(1/2/3개; sort는 첫 질의 relevance, 이후 top, product·comparison은 전부 top) → global 결과에서 고른 sub 2/3/5곳 재검색(`how_to`는 0). reddit_id·URL dedupe, 기간(날짜 없음 유지)·relevance 필터(R-28과 같은 문턱, 면제 없음) 후 정렬. dedicated sub는 받지 않는다 | 코드 확인 |
| R-33 | SC comment | engagement(score+comments) 상위 3/5/8개, 4병렬, 60s. `/post/comments` 응답 앞 10개 중 삭제 제외, 점수순. 검색이 incomplete거나 남은 시간이 없으면 생략하고 `comments_incomplete` | 코드 확인 |
| R-34 | SC 오류·비용 제한 | 검색 HTTP 401/402/403은 예외로 올린다. 그 밖의 검색 오류는 빈 목록으로 계속. comment 단계의 예외는 해당 thread만 건너뛴다. deadline·취소 뒤에는 새 유료 요청을 시작하지 않는다. 검색이 중간에 끊기고 모은 것이 없으면 `TimeoutError`, 있으면 `incomplete`. 기대 key(`posts`/`comments`)가 없으면 `data` list를 대신 읽고 schema-drift 기록 | 코드 확인 |
| R-35 | SC memo | key=(topic, 기간, depth, 정렬한 sub). 성공·실패를 실행 동안 재사용(실패 기록도 replay, 결과는 deep copy). 유료 요청을 보내기 전에 취소·timeout 난 것은 저장하지 않는다 | 코드 확인 |
| R-36 | 발굴 listing | `rising`·`top`(t=week)을 shreddit에서, 이어 Arctic listing(날짜 범위 없이 최신순, `r/all` 제외)을 보충한다. domain이 있으면 Arctic 항목은 domain 단어(일반어 제외 anchor 우선, 복수형 s 제거)로 먼저 거른다. pipeline이 domain 모드에서 전체를 제목+본문으로 다시 거른다. 세션·SC·site search·comment·health·deadline을 쓰지 않는다. 호출자의 `from_date`·`to_date`는 listing 요청에 넘기지 않는다(기간 처리는 이후 normalize 단계). 아카이브 항목에 pending/arctic 등급을 붙이지 않는다 | 코드 확인 |
| R-37 | 발굴 대상·실패 | 전역(`--discover` 무토픽): 지정 sub, 없으면 `all`. domain: 지정 sub, 없으면 category peer sub, 그것도 없으면 `all`. `errors`를 `; `로 이어 partial 실패로 기록(항목은 유지). Reddit 대기는 발굴 공통 60s를 넘으면 timeout | 코드 확인 |

- 불변식: 한 실행에서 keyless GET은 같은 URL의 성공 응답을 다시 보내지 않는다. 세션 cookie는 reddit.com 밖으로 보내지 않는다(위 transport 가정).
- 같은 입력이라도 결과는 고정되지 않는다(live 응답, 시간 예산, key 무작위 선택, 경로 health).
- 미결정: 없음. 외부 서비스 동작은 확인 한계에 둔다.
- 확인 한계: 코드를 실행하지 않았다. Reddit HTML 표식(C-04, C-05, C-09), Arctic Shift의 422·응답 형태, ScrapeCreators API 필드는 "client가 그렇게 가정한다"는 것까지만 확인했다(`미확인`). 공통 HTTP transport는 Reddit 전용 함수만 읽었다. web 검색은 `keyless_search` 본문만 읽었다. 1.5 가운데 `relevance.py`, `query.py`, `rerank.py` helper, `categories.py`는 이 스펙에서 줄 위치만 확인했고 내부 규칙은 대조하지 않았다.

### 1.5 필수 코드 참조

경로 접두는 `skills/last30days/scripts/lib/`.

depth 한도 요약

| 항목 | quick | default | deep |
|---|---|---|---|
| site search 결과 / global page | 10 / 2 | 25 / 4 | 50 / 8 |
| 세션 post page / thread JSON | 1 / 8 | 2 / 15 | 3 / 25 |
| lane comment 대상 | 4 | 8 | 12 |
| 최종 보강 대상 | 6 | 12 | 16 |
| SC global / sub 재검색 / comment | 1 / 2 / 3 | 2 / 3 / 5 | 3 / 5 / 8 |

| C-ID | 파일:줄 · 심볼 | 가져올 규칙 | R-ID |
|---|---|---|---|
| C-01 | `skills/last30days/scripts/lib/pipeline.py:8316-8662` | `_retrieve_stream_impl` Reddit 분기: backend 선택, 예산, 결과 상태 분기 전체 | R-02~R-08 |
| C-02 | `skills/last30days/scripts/lib/reddit.py:415-521` | `expand_reddit_queries`, `discover_subreddits`, utility sub·noise word (`NOISE_WORDS`는 `skills/last30days/scripts/lib/reddit.py:208-219`) | R-32 |
| C-03 | `skills/last30days/scripts/lib/reddit.py:546-663` | SC 응답 → thread 필드 매핑, relevance 가중(제목 0.75) | R-32 |
| C-04 | `skills/last30days/scripts/lib/reddit_search.py:46-64` | 결과 marker, page 파싱 정규식. 파싱은 `skills/last30days/scripts/lib/reddit_search.py:194-332` | R-12 |
| C-05 | `skills/last30days/scripts/lib/reddit_listing.py:45-65` | 카드 정규식·차단 표식. 파싱·URL은 `skills/last30days/scripts/lib/reddit_listing.py:155-256` | R-14, R-36 |
| C-06 | `skills/last30days/scripts/lib/reddit_shreddit.py:47-103` | bot 목록·comment 정규식. 본문 추출은 `skills/last30days/scripts/lib/reddit_shreddit.py:208-381` | R-29 |
| C-07 | `skills/last30days/scripts/lib/reddit_refs.py:28-217` | URL·ID 검증과 정규화, 점수 등급, comment 합집합 키·정렬 | R-06, R-16, R-18 |
| C-08 | `skills/last30days/scripts/lib/reddit_hydrate.py:353-374` | `merge_post` 필드별 병합 | R-06, R-18 |
| C-09 | `skills/last30days/scripts/lib/reddit_session.py:445-579` | 세션 comment·community HTML 파서. 상태 판정 상수는 `skills/last30days/scripts/lib/reddit_session.py:58-101` | R-22~R-24 |
| C-10 | `skills/last30days/scripts/lib/reddit_session.py:933-1045` | `hydrator`: 403 판정과 공개 범위 (`DROP`·thread 변환은 `skills/last30days/scripts/lib/reddit_session.py:855-930`) | R-24~R-26 |
| C-11 | `skills/last30days/scripts/lib/reddit_keyless.py:298-389` | listing+아카이브 보충과 상태 분류 (분류 함수 `skills/last30days/scripts/lib/reddit_keyless.py:255-295`) | R-14, R-27 |
| C-12 | `skills/last30days/scripts/lib/reddit_envelope.py:57-107` | thread 파일 상수·보호 경로. 거부 분류·읽기·검증 `skills/last30days/scripts/lib/reddit_envelope.py:433-621` | R-17 |
| C-13 | `skills/last30days/scripts/lib/reddit_health.py:348-420` | served/failure 문장 형식, "전 경로 실패" 판정 | R-03, R-07 |
| C-14 | `skills/last30days/scripts/lib/reddit_enrich.py:355-406` | `extract_comment_insights` (SC 경로의 insight는 `skills/last30days/scripts/lib/reddit.py:1255-1297`) | R-29, R-33 |
| C-15 | `skills/last30days/scripts/lib/normalize.py:365-429` | thread → `SourceItem` 필드 | 1.3 |
| C-16 | `skills/last30days/scripts/lib/reddit_discover.py:394-433` | `names_topic`, `apply_bar`. 의존: `skills/last30days/scripts/lib/rerank.py:206-232`, `skills/last30days/scripts/lib/rerank.py:945-974`, `skills/last30days/scripts/lib/rerank.py:1046-1061`, `skills/last30days/scripts/lib/relevance.py:1-220` | R-10, R-13, R-26, R-28 |
| C-17 | `skills/last30days/scripts/lib/query.py:8-166` | core subject 추출과 intent 판정 | R-09, R-32 |
| C-18 | `skills/last30days/scripts/lib/snippet.py:12-38` | comment 발췌 `cut_quote`(400자 기준) | R-29, R-33 |
| C-19 | `skills/last30days/scripts/lib/reddit_keyless.py:1052-1092` | comment 대상 우선순위 `_slot_priority` | R-28 |
| C-20 | `skills/last30days/scripts/lib/reddit_listing.py:30-34` | 발굴 일반어 목록, domain 매칭 `skills/last30days/scripts/lib/reddit_listing.py:72-89`. pipeline 쪽 매칭 `skills/last30days/scripts/lib/pipeline.py:1126-1142` | R-36 |
| C-21 | `skills/last30days/scripts/lib/categories.py:258-297` | category 판정과 peer sub (표 `skills/last30days/scripts/lib/categories.py:35-255`) | R-37 |
| C-22 | `skills/last30days/scripts/lib/reddit_enrich.py:225-352` | thread JSON 파싱·상위 comment 선택·저장 형식(본문 600자 후 C-18 발췌). 호출부 `skills/last30days/scripts/lib/reddit_session.py:883-888` | R-25 |

### 1.6 수락 사례

출처: 모두 구현에서 도출. 외부 응답은 대체물로 가정하며, 실제 서비스 호환은 검증하지 않는다.

| T-ID | R-ID | 사전 상태·입력 | 기대 결과 |
|---|---|---|---|
| T-01 | R-03 | key 없음, 요청한 모든 무료 경로가 429 | 빈 목록, rate-limited, 이후 Reddit stream 생략 |
| T-02 | R-03, R-07 | key 없음, 모든 경로가 정상 응답·0건 | 빈 목록, 실패 outcome 없음 |
| T-03 | R-04, R-06 | key 있음, on-topic 2개, SC가 겹치는 1개와 새 3개 반환 | thread 중복 없음, 겹친 것은 SC의 live 점수·comment 흡수, detail에 보충 문장 |
| T-04 | R-05 | 무료 결과 있음, SC가 429 | 무료 결과 반환, stream은 실패·rate-limited가 아님 |
| T-05 | R-08 | pin 설정, SC 429, fallback 성공 | fallback 결과, partial |
| T-06 | R-12, R-27 | 첫 site search가 403 Blocked | 남은 검색 중단, listing·web floor는 계속, 다음 실행(6시간 이내)은 site search 생략 |
| T-07 | R-14, R-16 | 36시간 미만 아카이브 thread | score=null, `arctic-pending`; live 사본과 병합하면 live 점수 |
| T-08 | R-17 | thread 파일의 topic이 실행 토픽과 다름 | 수집 전 exit 2 |
| T-09 | R-19 | scheduled 실행, opt-in 없음 | cookie를 읽지 않고 비로그인 수집 |
| T-10 | R-22 | 로그인 표식 없는 200 검색 page | 세션 중지, 재로그인 note, 같은 cookie는 6시간 건너뜀 |
| T-11 | R-24 | 세션 검색 결과에 over-18, 지정하지 않은 quarantined sub | 둘 다 결과에 없음 |
| T-12 | R-34 | SC 검색이 402 | 예외(보충 경로에서는 R-05) |
| T-13 | R-36 | domain 없는 발굴, 지정 sub 없음 | `r/all` rising·top만, Arctic 보충 없음 |
| T-14 | R-09 | default, Reddit 결과 1개, 오류 없음 | 재시도의 Reddit 검색어가 원래 토픽 |

## 2부. 근거

### 2.1 요구사항별 근거

기준 `@2107c76`.

| R-ID | 근거 | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/last30days/scripts/lib/pipeline.py:864-869`, `skills/last30days/scripts/lib/pipeline.py:8295-8314`, `skills/last30days/scripts/lib/pipeline.py:3698-3712`, `skills/last30days/scripts/lib/pipeline.py:7752-7757` | 구현부 읽음 |
| R-02~R-06 | C-01, `skills/last30days/scripts/lib/pipeline.py:183-192`, `skills/last30days/scripts/lib/pipeline.py:6245-6316`, `skills/last30days/scripts/lib/pipeline.py:6420-6426`, `skills/last30days/scripts/lib/pipeline.py:7609-7649`, `skills/last30days/scripts/lib/env.py:2008-2021`, `skills/last30days/scripts/lib/reddit_health.py:373-393` | 구현부 읽음 |
| R-07 | `skills/last30days/scripts/lib/pipeline.py:6544-6571`, `skills/last30days/scripts/lib/pipeline.py:7669-7677`, `skills/last30days/scripts/lib/pipeline.py:7786-7849` | 구현부 읽음 |
| R-08 | `skills/last30days/scripts/lib/pipeline.py:8323-8448`, `skills/last30days/scripts/lib/env.py:1470-1474` | 구현부 읽음 |
| R-09 | `skills/last30days/scripts/lib/pipeline.py:7321-7385`, `skills/last30days/scripts/lib/pipeline.py:8319` | 구현부 읽음 |
| R-10, R-11, R-18 | `skills/last30days/scripts/lib/reddit_keyless.py:145-184`, `skills/last30days/scripts/lib/reddit_keyless.py:720-923`, `skills/last30days/scripts/lib/reddit_keyless.py:207-247`, `skills/last30days/scripts/lib/reddit_arctic.py:314-491` | 구현부 읽음 |
| R-12 | `skills/last30days/scripts/lib/reddit_search.py:38-44`, `skills/last30days/scripts/lib/reddit_search.py:158-233`, `skills/last30days/scripts/lib/reddit_search.py:335-580`, `skills/last30days/scripts/lib/reddit_keyless.py:674-717`, `skills/last30days/scripts/lib/http.py:2675-2745` | 구현부 읽음 |
| R-13 | `skills/last30days/scripts/lib/reddit_discover.py:37-38`, `skills/last30days/scripts/lib/reddit_discover.py:224-391`, `skills/last30days/scripts/lib/reddit_keyless.py:412-508`, `skills/last30days/scripts/lib/web_search_keyless.py:402-503` | 구현부 읽음 |
| R-14, R-15 | C-11, `skills/last30days/scripts/lib/reddit_listing.py:222-356`, `skills/last30days/scripts/lib/reddit_arctic.py:557-727` | 구현부 읽음 |
| R-16 | `skills/last30days/scripts/lib/reddit_hydrate.py:140-308`, `skills/last30days/scripts/lib/reddit_hydrate.py:417-532`, `skills/last30days/scripts/lib/reddit_arctic.py:754-914` | 구현부 읽음 |
| R-17 | C-12, `skills/last30days/scripts/lib/reddit_envelope.py:155-293`, `skills/last30days/scripts/last30days.py:5417-5421`, `skills/last30days/scripts/last30days.py:5531-5556`, `skills/last30days/scripts/lib/pipeline.py:2993-3005`, `skills/last30days/scripts/lib/pipeline.py:3256-3261` | 구현부 읽음 |
| R-19 | `skills/last30days/scripts/lib/env.py:1421-1467`, `skills/last30days/scripts/lib/env.py:1144-1182`, `skills/last30days/scripts/lib/pipeline.py:8474-8487` | 구현부 읽음 |
| R-20 | `skills/last30days/scripts/lib/env.py:1379-1395`, `skills/last30days/scripts/lib/env.py:1485-1513`, `skills/last30days/scripts/lib/reddit_session.py:347-388`, `skills/last30days/scripts/lib/http.py:2769-2826` | 구현부 읽음 |
| R-21 | `skills/last30days/scripts/lib/reddit_session.py:61-71`, `skills/last30days/scripts/lib/reddit_session.py:188-311`, `skills/last30days/scripts/lib/http.py:2756-2826` | 구현부 읽음 |
| R-22, R-23 | `skills/last30days/scripts/lib/reddit_session.py:432-442`, `skills/last30days/scripts/lib/reddit_session.py:598-629`, `skills/last30days/scripts/lib/reddit_session.py:690-852`, `skills/last30days/scripts/lib/reddit_keyless.py:613-671` | 구현부 읽음 |
| R-24 | `skills/last30days/scripts/lib/reddit_session.py:90-101`, `skills/last30days/scripts/lib/reddit_session.py:134-138`, `skills/last30days/scripts/lib/reddit_session.py:632-687`, `skills/last30days/scripts/lib/reddit_session.py:864-882`, `skills/last30days/scripts/last30days.py:6203-6211` | 구현부 읽음 |
| R-25, R-26 | C-10, `skills/last30days/scripts/lib/reddit_session.py:1050-1080`, `skills/last30days/scripts/lib/reddit_hydrate.py:201-215`, `skills/last30days/scripts/lib/reddit_hydrate.py:477-501`, `skills/last30days/scripts/lib/reddit_session.py:883-888`, `skills/last30days/scripts/lib/reddit_enrich.py:225-352` | 구현부 읽음 |
| R-27 | `skills/last30days/scripts/lib/reddit_health.py:49-67`, `skills/last30days/scripts/lib/reddit_health.py:184-343`, `skills/last30days/scripts/lib/reddit_keyless.py:544-573`, `skills/last30days/scripts/lib/reddit_session.py:382-386`, `skills/last30days/scripts/lib/doctor.py:2948` | 구현부 읽음 |
| R-28 | `skills/last30days/scripts/lib/reddit_keyless.py:187-196`, `skills/last30days/scripts/lib/reddit_keyless.py:982-1187`, `skills/last30days/scripts/lib/relevance.py:35-36` | 구현부 읽음 |
| R-29 | `skills/last30days/scripts/lib/reddit_shreddit.py:36-47`, `skills/last30days/scripts/lib/reddit_shreddit.py:383-470`, `skills/last30days/scripts/lib/reddit_arctic.py:935-997` | 구현부 읽음 |
| R-30 | `skills/last30days/scripts/lib/reddit.py:856-898` | 구현부 읽음 |
| R-31 | `skills/last30days/scripts/lib/reddit_keyless.py:1197-1269`, `skills/last30days/scripts/lib/pipeline.py:5125-5137` | 구현부 읽음 |
| R-32 | `skills/last30days/scripts/lib/reddit.py:185-200`, `skills/last30days/scripts/lib/reddit.py:901-1135` | 구현부 읽음 |
| R-33 | `skills/last30days/scripts/lib/reddit.py:1138-1383` | 구현부 읽음 |
| R-34 | `skills/last30days/scripts/lib/reddit.py:39-98`, `skills/last30days/scripts/lib/reddit.py:259-402`, `skills/last30days/scripts/lib/reddit.py:666-833`, `skills/last30days/scripts/lib/reddit.py:1084-1087` | 구현부 읽음 |
| R-35 | `skills/last30days/scripts/lib/reddit.py:1403-1491` | 구현부 읽음 |
| R-36 | `skills/last30days/scripts/lib/reddit_listing.py:359-454`, `skills/last30days/scripts/lib/pipeline.py:1167-1184`, C-20 | 구현부 읽음 |
| R-37 | `skills/last30days/scripts/lib/planner.py:47-107`, `skills/last30days/scripts/lib/pipeline.py:1307-1389`, `skills/last30days/scripts/lib/pipeline.py:182` | 구현부 읽음 |
| 1.2 상태 | `skills/last30days/scripts/lib/http.py:2442-2480`, `skills/last30days/scripts/lib/http.py:2559-2672`, `skills/last30days/scripts/last30days.py:4826-4833` | 구현부 읽음 |
| 1.3 설정 | `skills/last30days/scripts/lib/env.py:177-192`, `skills/last30days/scripts/lib/env.py:1100`, `skills/last30days/scripts/lib/env.py:2575-2602`, `skills/last30days/scripts/lib/reddit_discover.py:167-212`, `skills/last30days/scripts/last30days.py:1017-1018`, `skills/last30days/scripts/last30days.py:5732-5733` | 구현부 읽음 |

부재 주장과 문서·구현 차이
- 아래 코드는 실행 경로에서 호출되지 않는다: `reddit_public.search`(비로그인 `search.json`, 429 재시도 3회)와 그 helper, `reddit_enrich.enrich_reddit_item`·`enrich_reddit_item_sc`·`fetch_thread_data`, `reddit_listing.score_index`, `reddit_hydrate.hydrate`의 `sc_fetch` 인자. 확인: `skills/last30days/scripts/`의 `*.py`(`lib/`, `last30days.py`, `reddit_canary.py` 포함)에서 `rg`/`grep`으로 `reddit_public.search(`, `search_reddit_public`, `enrich_reddit_item`, `fetch_thread_data`, `score_index(` 검색과 `hydrate(` 호출부(`reddit_keyless`, `reddit_envelope`, `grounding`, `skills/last30days/scripts/reddit_canary.py:222`·`skills/last30days/scripts/reddit_canary.py:343`) 확인. `reddit_canary.py`는 별도 진단 script로 `hydrate`를 `sc_fetch` 없이 부른다(이 script 자체는 스펙 범위에서 제외). 동적 호출, tests, 다른 디렉터리는 보지 않았다. `reddit_public.py` 머리 설명의 `.json` 검색은 현재 동작이 아니다.
- `fetch_discovery_listings`의 "성공한 (sub, sort)의 오류 제거" 필터는 같은 job이 오류와 성공을 동시에 가질 수 없어 실제로 지우는 것이 없어 보인다(`추론`, `skills/last30days/scripts/lib/reddit_listing.py:393-453`).
- R-09는 retry용 subquery 설명(core subject로 단순화)과 Reddit의 실제 검색어가 다르다.
- R-24 "비교 상대 entity": `skills/last30days/scripts/last30days.py:6203-6211`의 설정 분기만 확인했고 비교 실행 전체는 읽지 않았다.
- 스펙 경계 밖 연동: web 검색 결과의 Reddit URL도 같은 `hydrate`를 쓴다(`skills/last30days/scripts/lib/grounding.py:585-640`, `EXCLUDE_SOURCES=reddit`이면 호출자가 막는다고 docstring에 있으며 호출 조건은 대조하지 않았다 `미확인`).
- `references/reddit-session.md`의 "reddit_session cookie만 읽고 reddit.com에만 보낸다, 예약 실행은 opt-in 전까지 생략"은 R-19, R-20과 일치한다.

### 2.2 코드 읽는 순서

`pipeline.py` Reddit 분기 → `reddit_keyless.search_and_enrich`/`_discover` → `reddit_session`, `reddit_search`, `reddit_discover`+`reddit_hydrate`, `reddit_listing`+`reddit_arctic` → `reddit_shreddit` → `reddit.py`(SC) → `reddit_health`.

### 2.4 검토 기록

- 방식: 독립 검토 1회(coordinator 전달 결과), 지적된 줄을 작성자가 원본에서 다시 확인해 반영. 메인 점검은 아래.
- 대조한 R-ID(검토에서 불일치·누락이 나와 수정): R-05, R-06, R-07, R-09, R-12, R-15, R-16, R-22, R-23, R-25(thread JSON comment 변환), R-27, R-28, R-29·R-31(comment 적용), R-36(기간 없는 Arctic listing, R-15에 반영), 2.1 부재 주장 검색 범위.
- 대조하지 않은 R-ID: 검토에서 일치로 확인했다고 전달받은 목록은 없다. 위 목록 밖의 R-ID와, 위 R-ID에서도 지적되지 않은 문장은 미대조로 본다. 수정 후 재검토 없음.
- 재구현: 미수행
- 메인 점검(2026-11-30): 독립 검토 반영분 중 R-05, R-06, R-23(`_session_search`의 중단 분기까지)을 해당 줄과 대조 — 일치. 반영 후 재검토는 하지 않음. 재구현 미수행. 이 범위로 `ready`.

## 적용 메모

없음.
