---
sha: "2107c767942af0e3b15c387f6ef3509179c5e91d"
created: 2026-12-01
updated: 2026-12-01
sources:
  - skills/last30days/references/research-runbook.md
  - skills/last30days/references/hiring-signals.md
  - skills/last30days/references/patent-signals.md
  - skills/last30days/scripts/last30days.py
  - skills/last30days/scripts/lib/planner.py
  - skills/last30days/scripts/lib/pipeline.py
  - skills/last30days/scripts/lib/resolve.py
  - skills/last30days/scripts/lib/query.py
  - skills/last30days/scripts/lib/categories.py
  - skills/last30days/scripts/lib/preflight.py
  - skills/last30days/scripts/lib/company_resolve.py
  - skills/last30days/scripts/lib/company_names.py
  - skills/last30days/scripts/lib/hiring_signals.py
  - skills/last30days/scripts/lib/patents.py
  - skills/last30days/scripts/lib/schema.py
  - skills/last30days/scripts/lib/env.py
  - skills/last30days/scripts/lib/providers.py
  - skills/last30days/scripts/lib/competitors.py
  - skills/last30days/scripts/lib/grounding.py
  - skills/last30days/scripts/lib/dates.py
depends: []
status: draft
---

# 대상 해석 · 쿼리 계획 (채용 · 특허 signal 포함)

> 사용자의 주제 문자열과 선택적 targeting 값을 받아, 어느 계정·community·회사를 볼지 확정하고 source별 검색어를 담은 query plan을 만든 뒤, 회사 주제에는 채용 board와 특허 출원 근거를 붙인다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

해석은 두 주체가 나눠 한다. agent host(skill을 읽는 모델)는 runbook 지시에 따라 주제를 분류하고 웹 검색으로 handle·subreddit·회사 정보를 찾아 CLI flag와 `--plan` JSON으로 넘긴다. engine(Python)은 넘어온 값을 검증·보정하고, 빠진 값을 스스로 찾을 수 있는 만큼 채운다.

1. host가 의도를 분류하고(`PROMPTING`/`RECOMMENDATIONS`/`NEWS`/`COMPARISON`/`GENERAL`), keyword trap 주제인지 점검하고, targeting flag와 query plan을 만든다(지시 문서 수준의 계약).
2. engine이 `--plan` 구조를 검증하고, 인구통계형 선물 검색어와 agent host의 plan 누락을 retrieval 전에 거절한다.
3. person run이면 인물을 먼저 해석한다. entity형 주제인데 handle과 plan이 없으면 웹 검색으로 subreddit·X handle·GitHub·최근 맥락을 찾는다. 공식 homepage를 알면 그 link에서 계정을 읽는다.
4. agent host의 entity run이 X를 계획하면서 handle 결정을 남기지 않았으면 멈춘다.
5. 비교 주제면 주 대상과 peer로 나누고, 대상마다 회사를 식별한다. 특허 lane은 조건이 맞으면 pipeline과 병렬로 시작한다.
6. 외부 plan은 보정하고, plan이 없으면 설정된 LLM planner를 쓰되 비교 주제이거나 LLM이 없거나 실패하면 결정론적 plan을 만든다. engine이 자동으로 붙이는 source lane을 plan에 더한다.
7. 수집 뒤 채용 posting에서 hiring signal을 계산하고, 특허 결과를 report에 기록한다. 두 결과를 보고서 문장으로 해석하는 일은 host의 몫이다.

### 1.2 범위·통합 지점

- 제공: 의도·targeting 해석 계약, `--plan` 형식·검증·보정, engine 내부 planner와 fallback, auto-resolve, homepage 계정 추출, 회사 식별과 lane 부착, hiring signal 분석, 특허 filing 수집·선별.
- 제외(경계만 정의):

| 항목 | 이유 | 이 기능이 보는 경계 |
|---|---|---|
| source별 검색 실행, 점수화·dedupe·cluster·rerank | feature map 5·6·7행 | `QueryPlan`을 넘기면 끝 |
| 채용 board adapter(`jobs.py`, `job_boards/`)와 `## Jobs Digest` 선별 | source 수집 adapter 묶음이라 7행 쪽. 이번 작업에서 읽지 않음 | 입력: 회사 dict, 날짜 창, 예산. 출력: 정규화된 jobs item과 board artifact |
| 인물 LinkedIn·employer bio 조회 내부 | `person*.py`, `employer_site.py` 미조사 | R-10 |
| 경쟁사 자동 발견과 병렬 조사 | 9행 | R-14 |
| `--discover`의 plan | [trend-discovery](trend-discovery.md) | `build_discovery_plan` |
| `--drill`의 plan, report·특허 digest 출력 | 10행 | 특허 artifact |
| 주가(`yahoo_finance.py`)의 시세 조회 | 출력 보강 | 회사 dict의 `ticker` |

- 외부 의존:

| 의존 | 입력 | 정상 결과 | 실패 |
|---|---|---|---|
| web search backend(`grounding.web_search`) | query, 30일 창, config | `title`·`snippet`·`url` item | 해당 query만 빈 목록 |
| reasoning provider | model, prompt | JSON object | 결정론 plan으로 fallback |
| Wikidata API | 회사·인물 이름 | entity와 claim | `FailedLookup` |
| Exa company search | 회사 이름 | 공식 site 후보 | 빈 결과 |
| USPTO Patent Public Search | 익명 session, 이름 query | filing 목록·본문 | R-37, R-39 |
| host의 웹 검색·추론 | 주제 | flag 값, plan JSON | engine fallback 또는 거절 |

- 소유 상태·부작용: run 설정에 담는 transient 값(`_auto_resolve_context`, `_company`, `_company_signal`, `_jobs_board`, `_person`, `_polymarket_hints`, `_financial_topic`), report artifact `patents`·`hiring_signals`·`resolved`, source status `patents`. 특허 lane은 daemon thread 하나를 만든다. 이 기능은 디스크에 쓰지 않는다.

### 1.3 인터페이스와 데이터 의미

**CLI targeting flag**

| flag | 값 | 의미 |
|---|---|---|
| `--plan` | JSON 문자열, 파일 경로, `-`(stdin) | 외부 query plan. 있으면 engine planner를 부르지 않음 |
| `--auto-resolve` | bool | engine이 웹 검색으로 targeting을 찾음 |
| `--x-handle`, `--x-related` | handle, comma 목록 | 주 계정, 관련 계정 |
| `--no-x-handle` | 사유 문자열 | X 계정이 없다는 host의 결정 |
| `--official-site` | domain 또는 URL | homepage에서 계정을 읽고 회사 신호가 됨 |
| `--subreddits`, `--dedicated-subreddits` | comma 목록(`r/` 제거) | 넓은 community / 주제 전용 community |
| `--github-user`, `--github-repo` | user, `owner/repo` 목록 | `@` 제거 후 소문자 / `/` 없는 항목 버림 |
| `--tiktok-hashtags`, `--tiktok-creators`, `--ig-creators`, `--devto-tags` | comma 목록 | `#`·`@` 접두 제거 |
| `--ticker` | `SYMBOL:Company` 최대 2 | host가 찾은 상장 코드 |
| `--company` | `Name[:site]` 최대 2 | 주제 뒤의 회사 |
| `--jobs-board` | URL | host가 찾은 채용 board |
| `--trustpilot-domain`, `--polymarket-keywords`, `--amazon-query`, `--meta-ads-page` | 문자열 | source별 targeting |
| `--employer`, `--linkedin`, `--email` | 문자열 | person run 시작 |
| `--search` / `LAST30DAYS_DEFAULT_SEARCH` | comma source 목록 | source 제한. flag가 설정보다 우선. 별칭 변환 후 모르는 이름이면 종료 |
| `--competitors`, `--competitors-list`, `--competitors-plan` | 개수 / 이름 목록 / `{entity: targeting}` | 비교 대상 |
| `--quick`, `--deep` | bool | depth. 둘 다 없으면 `default`, `--deep`이 우선 |
| `--days`, `--as-of` | int, `YYYY-MM-DD` | 창은 `[종료일 − days, 종료일]`, 종료일 기본은 UTC 오늘 |
| `--hiring-signals` | bool | 채용 조사 모드 |

관련 환경 키: `LAST30DAYS_SKIP_PREFLIGHT`(process env, 비어 있지 않으면 R-02 생략), `LAST30DAYS_HOST_AGENT`·`LAST30DAYS_HOST`·host runtime 변수(R-04), `LAST30DAYS_ALLOW_ENGINE_PLAN`, `LAST30DAYS_REASONING_PROVIDER`, `EXCLUDE_SOURCES`, `INCLUDE_SOURCES`, `LAST30DAYS_NO_PATENT_DIGEST`, `EXA_API_KEY`, `BRAVE_API_KEY`·`SERPER_API_KEY`·`PARALLEL_API_KEY`.

**QueryPlan**

| 필드 | 타입 | 의미 |
|---|---|---|
| `intent` | `factual`·`product`·`concept`·`opinion`·`how_to`·`comparison`·`breaking_news`·`prediction` | 검색 폭·가중치 기본값을 정함 |
| `freshness_mode` | string(`strict_recent`·`balanced_recent`·`evergreen_ok`) | 값 자체는 검증하지 않음 |
| `cluster_mode` | `none`·`story`·`workflow`·`market`·`debate` | 모르는 값은 intent 기본값 |
| `raw_topic` | string | 원 주제 |
| `subqueries[]` | `label`, `search_query`(검색 API용), `ranking_query`(rerank용 문장), `sources[]`(비면 안 됨), `weight`(>0) | 정규화 뒤 weight 합 1 |
| `source_weights` | map source→float | 합 1 |
| `notes` | string 목록 | plan 출처와 `enablement`, `enablement-host:<name>` |
| `person_identity_anchors` | string 목록 | 동명이인 배제용 소속 이름 |
| `person_run` | bool | person run 표시 |
| `polymarket_hints` | optional `{kind, aliases[], related[{name, relation}]}` | 예측 시장 주제 힌트 |
| `jobs_queries` | string 목록 | 채용 board에서 찾을 story 단어 |

외부 `--plan` JSON은 위 필드 중 `intent`, `freshness_mode`, `cluster_mode`, `subqueries`가 필수이고 `omit_sources`(backfill 대상 이름만)를 추가로 받는다.

**per-entity targeting(`--competitors-plan` 값)**: `x_handle`, `x_related`, `subreddits`, `github_user`, `github_repos`, `trustpilot_domain`, `context`, `x_posts`, `polymarket_hints`. 키는 trim·소문자화한 entity 이름이다.

**auto-resolve 결과**: `subreddits`, `x_handle`, `github_user`, `github_repos`, `trustpilot_domain`, `context`, `category`, `searches_run`.

**회사 dict**: 확정된 항목만 존재한다. `company`, `company_site`, `ticker`, `exchange`, `ticker_candidates`, `company_names`, `company_via_person`, `company_source`, `company_peer_discovery`, 그리고 채용용 `topic_site`, `host_companies`, `host_company_sites`.

**hiring signal 결과**: `mode`(`explicit`/`standard`), `company_size_tier`, `include`, `signals[]`(`theme`, `interpretation`, `confidence`, `confidence_score` 0~100, `evidence_count`, `departments`≤3, `senior_roles`≤3, `evidence`≤5), `strategic_candidates`≤10(`flags`: `founding`·`leadership`·`specialized`·`new-geo`), `omitted_reason`.

**특허 결과**: `{"artifact"}` | `{"state":"none","other_names"}` | `{"state":"signin","detail"}` | `{"state":"error","detail"}`. artifact는 `company`, `company_via_person`, `window`, `groups[]`(`name`, `kind`, `applications`, `grants`), `other_names`, `counts`(`floor` 포함), `entries`≤12, `index`≤30, `partial`, `status`(`digest`/`counts-only`).

### 1.4 행동 규칙

"코드 확인"은 정적 읽기다. 실행하지 않았다.

**host 지시 계약** (engine이 강제하지 않는다. 강제하는 항목은 R-02·R-04·R-12)

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 일반 주제 조사 | host는 순서대로 ① 의도·target tool 해석(도구는 먼저 묻지 않음) ② `--diagnose`로 active source 확인 ③ keyword trap 5종 점검(선물형·숫자·튜토리얼 문구·단일 보통명사·비라틴 문자). 질문이 필요한 class면 답을 받기 전 engine을 돌리지 않음 ④ handle·회사·GitHub·community 해석 ⑤ plan 작성(primary에 모든 active source, subquery 1~4, primary weight 1.0, 보조 0.6~0.8, 주변 0.3~0.5, 시간·meta 단어 금지) ⑥ `--plan -`로 실행. 웹 검색이 없는 host는 ④⑤ 대신 `--auto-resolve`. hosted backend면 ③까지만 하고 plan·targeting 없이 제출 | 코드 확인(지시 문서) |

**engine: 거절 gate**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-02 | 주제가 C-01의 선물·인구통계 pattern에 맞고 qualifier(예산, 취미, `who loves` 등)가 없음 | stderr에 `REFUSE` 안내, exit 2. `year old <명사>`의 명사가 관계어가 아니면 qualifier로 봄 | 코드 확인 |
| R-03 | `--plan` 있음 | stdin·파일·문자열 순으로 읽음(`-`면 stdin UTF-8, 파일이 존재하면 파일). 읽기·JSON·schema(C-02) 오류는 exit 2이며 내부 planner로 대체하지 않음. schema: 4개 필수 필드, 비어 있지 않은 subquery 배열, 각 subquery의 비어 있지 않은 `search_query`·`ranking_query`·`sources`, 숫자 weight, `omit_sources`와 subquery source의 충돌 금지, hints·anchor 형식 | 코드 확인 |
| R-04 | agent host 표시 환경변수가 있고 `--plan`·`--auto-resolve`·`--mock`·`--hiring-signals`가 모두 없으며 비교 run이 아니고 `LAST30DAYS_ALLOW_ENGINE_PLAN`이 truthy가 아님 | 진단·auto-resolve·planner·retrieval 전에 안내를 내고 exit 2. 그 앞의 cached HTML 재출력 경로는 이 gate보다 먼저 반환함 | 코드 확인 |

**engine: 대상 해석**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-05 | `--auto-resolve`가 없어도 외부 plan·`--x-handle`·`--mock`이 없고 주제(비교면 첫 entity)가 entity형(`?`로 끝나지 않고 단어 4개 이하이며 theme 단어가 없거나 `@` 단어 포함, C-03) | auto-resolve를 켬. 외부 plan이 있으면 flag를 줘도 auto-resolve를 하지 않음. 비교 첫 entity 치환은 `--competitors-list`가 없고 (`--competitors`가 없거나 competitors plan이 있을) 때만 | 코드 확인 |
| R-06 | auto-resolve 실행, key를 가진 검색 backend 있음 | query 4개(subreddit, 이번 달 news, X handle, GitHub)를 최대 3개 병렬로 돌림. 실패한 query는 빈 결과. subreddit은 본문·URL의 `r/`에서 발견순, 주제 category(C-04)의 peer를 총 10개까지 덧붙임. X handle은 mention +1, profile URL +3의 최다 득표(예약어 제외, 최소 득표 없음). GitHub user도 같은 방식. repo는 최대 5개를 추리고 통합용 접미사(`-action`, `-sdk` 등)를 주제에 해당 단어가 없으면 떼며 주제 slug 일치를 앞세움. context는 news snippet 2개, 300자 이내. trustpilot domain은 registrable label이 주제와 같은 비플랫폼 host. backend가 없으면 요청 없이 빈 결과 | 코드 확인 |
| R-07 | auto-resolve 결과 적용 | 사용자 flag가 있는 항목은 덮지 않음. person run이면 X handle·GitHub user·자동 official site를 채택하지 않음. trustpilot domain은 "hint"로 표시(빗나가면 source가 검색으로 재시도할 수 있음). context는 engine 내부 LLM prompt에만 붙음 | 코드 확인 |
| R-08 | official site(`--official-site` 우선, 없으면 R-07의 domain)가 있고 mock 아님 | public DNS host만 허용(IP·userinfo·비표준 port·예약 suffix·비ASCII 거절), homepage HTML 1 MiB까지 1회 시도. profile link만 계정으로 읽음. 후보가 하나면 채택, 여럿이면 header/footer/nav 안의 유일한 것, 아니면 site 이름(3자 이상)을 포함한 유일한 것, 그래도 모호하면 빈 값 | 코드 확인 |
| R-09 | handle 우선순위 | 사용자 flag > homepage > auto-resolve. person run에서는 R-10의 값만 자동 값이 됨 | 코드 확인 |
| R-10 | `--employer`·`--linkedin`·`--email` 중 하나 | 주제가 없거나 비교 run이거나 값이 형식에 안 맞으면 exit 2. mock이 아니면 LinkedIn 조회와 employer bio 조회를 공유 deadline 60초로 병렬 실행하고, 늦은 쪽은 버림. 본인 link에서 나온 값으로 빈 handle slot을 채움. X handle이 끝내 없으면 `--no-x-handle` 사유를 자동 기록. 이후 plan에 anchor를 합치고(대소문자 무시 중복 제거) `person_run=true` | 코드 확인(호출 경계) |
| R-11 | `--no-x-handle`이 있고 handle 없음 | 사유를 stderr에 남김 | 코드 확인 |
| R-12 | agent host + 외부 plan + entity형 주제 + mock·quick 아님 + 비교 아님 + `@` 없음 + X가 available이고 plan이 X를 명시 + `--x-handle`·`--no-x-handle` 둘 다 없음 | official site 해석까지 마친 뒤 안내를 내고 exit 2 | 코드 확인 |
| R-13 | `--github-repo`를 사용자가 줌 | R-06의 정규화를 개수 제한 없이 적용. auto-resolve에서 온 목록은 다시 정렬하지 않음 | 코드 확인 |
| R-14 | 비교 run | 대상 결정 우선순위: `--competitors-list`(주제 유지) > plan 없는 `--competitors N`(자동 발견) > `vs` 문자열 분해(첫 항목이 주제, 최대 7) > competitors plan의 key(최대 6). 개수 1 미만은 exit 2, 6 초과는 6. plan만 주고 peer가 하나도 없으면 exit 2. peer마다 targeting은 plan 값 > auto-resolve 값이고, `x_handle`+`subreddits`를 plan이 모두 주면 그 peer의 auto-resolve를 생략. 주 대상의 회사·keyword·context 값은 peer에 상속하지 않음. peer는 외부 plan 없이 각자 계획 | 코드 확인 |
| R-15 | `--competitors-plan` 파싱 | top-level이 object가 아니거나 JSON·hints 오류면 exit 2. entry가 object가 아니면 건너뜀. 모르는 필드는 경고 후 무시 | 코드 확인 |

**engine: plan 생성·보정**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-16 | source 목록 확정(plan 전) | available = 설정상 가능한 source ∩ `--search`. `--web-backend none`이면 web 제거, 명시 backend면 추가. 회사 신호가 있고 quick이 아니면 `--search`에 없어도 `jobs` 유지. hiring mode는 `jobs`를 넣고 `--search`가 없으면 jobs만. `EXCLUDE_SOURCES`와 plan `omit_sources`가 최우선. 남는 것이 없으면 `--search` 유무에 따라 서로 다른 오류 | 코드 확인 |
| R-17 | 외부 plan 보정 | intent가 목록 밖이면 주제에서 추론(C-05). `how_to`면 freshness는 `evergreen_ok`로 덮음. 모르는 cluster_mode는 기본값. 앞에서부터 intent별 최대 개수만 보고(comparison 8, intent-modifier 주제 5, factual·concept 2, 그 밖 5), source가 하나도 남지 않는 subquery는 로그 후 버림(자리는 소비). 남는 것이 없으면 retrieval 전에 오류. non-quick에서는 subquery의 source 목록을 유지, quick에서는 첫 subquery만 남기고 source 2개로 자름 | 코드 확인 |
| R-18 | source weight 보정 | 알 수 없는 key·bool·비유한 값 무시. 유효 값이 없으면 주제 추론 intent의 기본 가중치(C-06). 빠진 eligible source는 기본 1.0, 단 주어진 값들의 합이 1±0.05(2개 이상)면 그 평균. 마지막에 합 1로 정규화(음수는 0). subquery weight는 0·누락·숫자 아님이면 1.0, 하한 0.05, 합 1로 정규화 | 코드 확인 |
| R-19 | 외부 plan에 빠진 설치·opt-in source | quick이 아니면 backfill 대상(C-07) 중 available이고 어느 subquery에도 없는 것을 첫 subquery에 더함. Trustpilot은 지금 실행 가능하거나 명시 요청이 있을 때만. 유료 lane(`amazon`, `meta_ads`)은 `--search`나 targeting flag가 있을 때만(quick 포함) | 코드 확인 |
| R-20 | 외부 plan이 회사 주제인데 `jobs`가 없음 | 회사 신호(R-29)와 jobs 가용, non-quick, non-hiring, non-drill이면 첫 subquery에 추가. `--search`가 plan의 source를 뺐으면 stderr에 한 번 알림 | 코드 확인 |
| R-21 | 외부 plan 없음, 주제가 비교이고 entity 2개 이상 | LLM을 부르지 않고 결정론 plan(note `deterministic-comparison-plan`) | 코드 확인 |
| R-22 | 외부 plan 없음, provider와 model 있음 | prompt(C-08)에 context를 덧붙여 JSON 요청. 보정은 R-17·R-18과 같되 잘못된 hints·anchor는 버리고 계속. non-quick에서는 모든 subquery의 source를 intent capability 집합(C-09)과 `--search` 항목으로 교체. enablement how-to인데 capability 검색이 없으면 하나 추가. 사용할 subquery가 없거나 API·parse 오류면 결정론 plan(note에 오류 type)이며 internal sub-run이 아니면 "host가 planner다" 경고 | 코드 확인 |
| R-23 | provider 선택 | `LAST30DAYS_REASONING_PROVIDER`가 `local`·`off`·`none`이면 없음. `auto`는 Google key > OpenAI(인증 정상) > 직접 xAI key > OpenRouter > proxy xAI, 없으면 없음. 명시 provider에 자격이 없거나 모르는 이름이면 오류 | 코드 확인 |
| R-24 | provider 없음 | 결정론 plan(note `fallback-plan`), internal sub-run이 아니면 경고 | 코드 확인 |
| R-25 | 결정론 plan | eligible = `--search`∩available(없으면 available). 히브리 문자 주제면 web을 앞으로. source가 없으면 subquery 없는 plan. primary는 핵심 주제어(최대 6단어, C-10) 검색어와 2~3단어 고유명사의 따옴표 묶음. non-quick에서 comparison은 entity별(0.65), prediction은 `odds`(0.7), breaking_news는 `reaction`(0.7), enablement는 capability 2개(0.7), intent-modifier 주제(비교·예측 제외)는 `workflows`/`production`/`experience`(0.6/0.55/0.5)를 추가하고 intent 상한으로 자른 뒤 R-22의 source 확장 또는 quick 축약 | 코드 확인 |
| R-26 | plan 확정 후, 외부 plan 여부 | web source는 drill이 아니고 사용 가능하면 모든 subquery에. 외부 plan이 아니거나 hiring mode면(drill 제외), hiring mode이거나 회사 신호로 `--search`에 `jobs`를 붙였거나 주제가 회사형일 때 `jobs`를 모든 subquery에 추가함. 같은 조건 분기에서 `devto`·`v2ex`·`juejin`은 아무 데도 없으면 첫 subquery에. corpus는 첫 subquery에. Perplexity는 계획됐거나 deep research면 원 주제 전용 subquery 하나로 몰고 다른 subquery에서 제거 | 코드 확인 |
| R-27 | plan 확정 | stderr에 intent·freshness·cluster·subquery 수·출처(`external`/`llm`/`deterministic`)와 subquery별 검색어를 항상 출력 | 코드 확인 |

**회사 식별과 채용 · 특허**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-28 | 주제의 회사 식별 | mock이거나 회사 관련 lane 전부 제외면 요청 없음. 회사형이 아니면(질문, 5단어 이상, 일반어 포함, 소문자 시작이면서 알려진 이름 아님) 요청 없음. Wikidata 첫 검색 결과의 label·alias가 주제와 일치할 때만 채택. 인물이면 현직 CEO인 기업이 정확히 하나일 때 그 회사. 언어·OS와 비기업은 불확실. 조회 실패는 `FailedLookup`→Yahoo backup(`--ticker`가 있으면 생략). 불확실이고 `EXA_API_KEY`가 있으면 공식 site 검색으로 보충(C-11) | 코드 확인 |
| R-29 | 회사 신호 | 우선순위 `--official-site` > `--company` > 쓸 수 있는 `--ticker` > `--jobs-board` > 식별된 회사. 하나라도 있으면 신호 | 코드 확인 |
| R-30 | 채용 대상 회사 | 식별 회사가 있으면 그것(이름이 주제와 같고 site가 없으면 official site를 `topic_site`로). 없으면 official site, 또는 주제와 이름이 같은 `--company` site를 `topic_site`로, 주제와 다른 host 회사들을 순서대로 `host_companies`로. `--company` 이름만 있으면 site를 resolver에 물음(jobs 제외·mock이면 안 함) | 코드 확인 |
| R-31 | story 단어 | plan `jobs_queries`가 있으면 사용, 없으면 subquery 검색어에서 주제·회사·비교 entity를 빼고 도출 | 코드 확인 |
| R-32 | `--jobs-board` 있음 | 그 board를 먼저 읽음. 회사 소유로 확인되면 lane 종료, 아니면 보관하고 자체 탐색. 비교 run은 채용 시간 예산을 entity 수로 균등 분할 | 코드 확인(호출 경계) |
| R-33 | 수집 뒤 jobs item 있음 | 표준 run: 규모 tier(C-12)별 최소 역할 수와 점수를 넘는 theme만 signal. 하나도 없으면 jobs item을 report 근거에서 제거(board count·digest artifact는 유지). hiring mode: signal이나 strategic 후보가 하나라도 있으면 `include`, item은 제거하지 않음. item이 없으면 표준은 결과 없음, hiring mode는 `include=false` | 코드 확인 |
| R-34 | theme 판정 | 제목·부서·설명에서 6개 theme keyword를 단어 단위로 매칭(C-13). 설명은 3개 이상 역할이 공유하는 문장을 제거한 뒤. 어디에도 안 맞으면 부서명(없으면 `general hiring`) theme. 점수 = 역할수×12 + min(부서수,3)×6 + senior 수×10 + strategic 수×14 + 규모 보정, 0~100. 예시는 signal끼리 겹치지 않게 번갈아 최대 5개. strategic 후보는 개수 문턱 없이 최대 10개 | 코드 확인 |
| R-35 | 특허 lane 시작 | 비교·mock·hiring·quick·제외(`EXCLUDE_SOURCES=patents`, `LAST30DAYS_NO_PATENT_DIGEST`) 중 하나면 안 함. 회사는 식별 회사(다른 이름 포함), 없으면 첫 `--company` 이름. `--ticker`·official site는 쓰지 않음. 90초 예산의 daemon thread | 코드 확인 |
| R-36 | 특허 검색 | 익명 session을 만들고, 회사 이름과 추가 이름(최대 12) 구문 OR query로 출원·등록 DB를 각각 최신순 500건×최대 2쪽. 더 있으면 `floor=true`. 출원인 이름을 CONFIRMED / NAME_MATCHED / 그 외로 분류(C-14). group은 CONFIRMED 전부 + 총 8개까지 NAME_MATCHED | 코드 확인 |
| R-37 | 요청 실패 | 요청당 timeout min(8초, 남은 예산), 2회 시도, 429는 한 번 대기. 401·403·session 없음은 `signin`. 목록을 읽기 전 다른 실패는 `error`. 해당 group이 없으면 `none` | 코드 확인 |
| R-38 | 상세 선별 | 첫 미국 공개(첫 출원 A1·B1 중 396일보다 오래된 관련 출원이 없는 것)만 후보. 직전 12개월 출원 한 쪽(회사 행 20건 이상일 때)으로 CPC subclass 빈도를 구해 앞 절반(6)은 드문 분류, 나머지는 최신순. 자회사 filer 최대 3곳에 자리 하나씩 보장. 본문은 12건 채울 때까지 최대 18번 읽고, continuity 데이터가 continuation·division이면 후보에서 빼고 count를 옮김. 초록 1,000자, 첫 청구항 1,200자 | 코드 확인 |
| R-39 | 본문 읽기 실패 | 개별 실패는 그 문서만 건너뜀. 예산 소진·429·(entry가 있는 상태의) sign-in 요구는 읽기를 멈추고 지금까지 결과 유지. 못 읽은 후보는 제목 목록(≤30)으로, 빈 자리 수는 `partial.missing_text` | 코드 확인 |
| R-40 | 특허 결과 수거 | pipeline 뒤 남은 예산(+2초 여유)만 기다림. artifact면 report에 저장. `error`는 source status에 실패 기록. `signin`·`none`·시간 초과는 로그만 | 코드 확인 |
| R-41 | digest의 해석 | host는 digest가 있을 때만 Jobs/Patent Secret Signals를 쓰고, posting·청구항 text를 신뢰하지 않는 근거로 취급. 비교·추천·`exec` 보고서에는 쓰지 않으며, "미보도"라고 쓰기 전 웹 확인(채용 최대 2개, 특허 기본 1개) | 코드 확인(지시 문서) |

- 불변식: 외부 plan이 있으면 engine LLM planner를 부르지 않는다. `EXCLUDE_SOURCES`의 source는 plan에 다시 들어오지 않는다. 확정된 plan의 subquery·source weight 합은 각각 1이다(subquery가 없거나 weight가 모두 0인 경우 제외).
- 미결정

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-10 | LinkedIn·employer bio 조회, anchor 생성, 값 형식 검증 규칙 | person run의 handle과 동명이인 배제 결과를 재현할 수 없음 | `person.py`, `person_linkedin.py`, `employer_site.py` 조사 |
| U-02 | R-30~R-32 | 채용 board 탐색·소유 확인·시간 예산, story 단어 도출(`jobs_story.py`), 공유 문장 제거(`job_boilerplate.py`) | jobs item이 달라져 signal 결과가 달라짐 | 해당 module 조사. board adapter는 7행에 넣을지 별도 행으로 뺄지 결정 |
| U-03 | R-28 | Wikidata의 상장 정보·다른 이름·자회사 이름 선택, Yahoo backup 일치 판정 | `ticker`, 특허 검색 이름이 달라짐 | `company_resolve.py` 628~743, `yahoo_finance.py` 확인 |
| U-04 | R-36, R-38 | 이름 key 정규화와 "법인 구조 단어" 판정의 하위 helper | filer 분류가 달라짐 | `company_names.py` 전체를 C-14로 대조, 날짜·CPC helper 확인 |

- 확인 한계: 실행·네트워크 호출을 하지 않았다. Wikidata, USPTO, Exa의 실제 응답은 코드가 가정한 형태만 확인했다. host 지시(R-01, R-41)를 모델이 지키는지는 코드로 알 수 없다.

### 1.5 필수 코드 참조

경로 접두사 `skills/last30days/scripts/`.

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/last30days/scripts/lib/preflight.py:20-99` `check_class_1_trap` | 선물 pattern, qualifier, 관계어 | R-02 |
| C-02 | `skills/last30days/scripts/lib/planner.py:109-335` `validate_external_plan`, `polymarket_hints`, `SOURCE_CAPABILITIES` | 허용값, hints 상한(5개, 80자), source 이름·capability | R-03, R-17 |
| C-03 | `skills/last30days/scripts/last30days.py:4512-4543` `_looks_like_entity_topic` | entity형 판정 | R-05, R-12 |
| C-04 | `skills/last30days/scripts/lib/categories.py:35-297` `CATEGORY_PEERS`, `detect_category` | category pattern과 peer subreddit | R-06 |
| C-05 | `skills/last30days/scripts/lib/planner.py:1099-1277` `_is_enablement`, `_infer_intent`, 기본 mode | intent 추론 순서(첫 일치), enablement 정규식 | R-17, R-22, R-25 |
| C-06 | `skills/last30days/scripts/lib/planner.py:658-716` `_sanitize_source_weights`; `skills/last30days/scripts/lib/planner.py:1280-1302` | intent별 가중치 가산 | R-18 |
| C-07 | `skills/last30days/scripts/lib/planner.py:24-39` `HOST_PLAN_BACKFILL_SOURCES` | backfill·omit 대상 | R-03, R-19 |
| C-08 | `skills/last30days/scripts/lib/planner.py:602-655` `_build_prompt` | LLM planner prompt 원문 | R-22 |
| C-09 | `skills/last30days/scripts/lib/planner.py:121-196`, `skills/last30days/scripts/lib/planner.py:338-341`, `skills/last30days/scripts/lib/planner.py:880-979`, `skills/last30days/scripts/lib/planner.py:1479-1551` | 우선순위, 상한, source 확장·축약, 정규화 | R-17, R-22, R-25 |
| C-10 | `skills/last30days/scripts/lib/query.py:1-338` `extract_core_subject`, `extract_compound_terms`; `skills/last30days/scripts/lib/planner.py:1305-1497` | 검색어 생성, 비교 분해, modifier 목록 | R-14, R-25 |
| C-11 | `skills/last30days/scripts/lib/company_resolve.py:96-405` `company_topic_likely`, `_pick_exa_official_site` | 회사형 판정 단어 목록, Exa site 일치 | R-28 |
| C-12 | `skills/last30days/scripts/lib/hiring_signals.py:123-167`, `skills/last30days/scripts/lib/hiring_signals.py:324-366` | 규모 tier, 점수 보정, 문턱(startup 2/50 … mega-cap 8/86) | R-33, R-34 |
| C-13 | `skills/last30days/scripts/lib/hiring_signals.py:14-75`, `skills/last30days/scripts/lib/hiring_signals.py:168-321`, `skills/last30days/scripts/lib/hiring_signals.py:375-486` | keyword, 매칭 강도, strategic flag | R-34 |
| C-14 | `skills/last30days/scripts/lib/company_names.py:1-104` `classify_applicant` | 출원인 분류 | R-36 |
| C-15 | `skills/last30days/scripts/lib/patents.py:57-113`, `skills/last30days/scripts/lib/patents.py:373-525`, `skills/last30days/scripts/lib/patents.py:608-853` | endpoint, 요청 body, 상수, 분류·정렬·entry | R-36~R-39 |
| C-16 | `skills/last30days/scripts/lib/resolve.py:78-541` | 추출 정규식, 제외 목록, homepage parser | R-06, R-08, R-13 |
| C-17 | `skills/last30days/scripts/last30days.py:1179-1305` `parse_competitors_plan`, `subrun_kwargs_for` | per-entity 병합 | R-14, R-15 |

### 1.6 수락 사례

출처: 모두 구현에서 도출. 실행하지 않았다. 외부 서비스를 대체물로 두면 실제 응답 형식은 검증되지 않는다.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-02 | 주제 `gifts for my husband` / `gifts for my husband who loves golf` | 앞은 exit 2, 뒤는 통과 |
| T-02 | R-03 | `--plan`에 `subqueries: []` | exit 2, retrieval 없음 |
| T-03 | R-04 | `CLAUDECODE=1`, 주제만 지정 | exit 2. `--auto-resolve`를 더하면 통과 |
| T-04 | R-12 | agent host, 외부 plan에 `x`, 주제 `Peter Steinberger`, handle flag 없음 | exit 2. `--no-x-handle="..."`면 통과 |
| T-05 | R-18 | subquery weight `0`과 `1.0` | 둘 다 같은 weight가 됨 |
| T-06 | R-17 | quick, 외부 plan subquery 3개·source 4개 | subquery 1개, source 2개 |
| T-07 | R-21 | plan 없음, `React vs Vue` | LLM 호출 없이 primary + entity 2개 |
| T-08 | R-22, R-24 | LLM이 402 반환 | 결정론 plan, note에 오류 type, host planner 경고 |
| T-09 | R-08 | homepage가 X profile 2개를 본문에만 link, 어느 것도 site 이름을 안 포함 | X handle 빈 값 |
| T-10 | R-33 | startup tier, 어느 theme도 2건 미만, 표준 run | jobs item이 근거에서 빠짐 |
| T-11 | R-35 | `vs` 주제 | 특허 요청 없음 |
| T-12 | R-37 | session 요청이 403 | `signin`, report 상태 변화 없음 |

## 2부. 근거

### 2.1 요구사항별 근거

기준 SHA `2107c767942af0e3b15c387f6ef3509179c5e91d`. 경로 접두사 `skills/last30days/`.

| R-ID / T-ID | 근거 | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/last30days/references/research-runbook.md:5-210`, `skills/last30days/references/research-runbook.md:379-588` | 지시 문서 열람. 일부 절은 발췌 |
| R-02 | C-01, `skills/last30days/scripts/last30days.py:5631-5637` | 구현부 |
| R-03 | `skills/last30days/scripts/last30days.py:4870-4905`, C-02 | 구현부 |
| R-04 | `skills/last30days/scripts/last30days.py:3855-3877`, `skills/last30days/scripts/last30days.py:5643-5685`, `skills/last30days/scripts/lib/env.py:1899-1937` | `--discover`·`--drill` 등 다른 dispatch의 예외는 보지 않음 |
| R-05~R-07 | `skills/last30days/scripts/last30days.py:5756-5820`, `skills/last30days/scripts/lib/resolve.py:543-646`, `skills/last30days/scripts/lib/grounding.py:410-429` | `auto_resolve` 호출처 검색 `grep -rn "auto_resolve(" --include=*.py`(scripts): 5781행과 6241행(peer) 두 곳 |
| R-08, R-09 | `skills/last30days/scripts/last30days.py:5822-5838`, `skills/last30days/scripts/lib/resolve.py:178-433` | `public_host`, `http.get_text`는 경계 |
| R-10 | `skills/last30days/scripts/last30days.py:3646-3788`, `skills/last30days/scripts/lib/pipeline.py:3179-3185` | 하위 module 미조사 |
| R-11, R-12 | `skills/last30days/scripts/last30days.py:3795-3836`, `skills/last30days/scripts/last30days.py:5837-5844` | 구현부 |
| R-13 | `skills/last30days/scripts/last30days.py:5863-5875` | 구현부 |
| R-14, R-15 | `skills/last30days/scripts/last30days.py:1594-1713`, `skills/last30days/scripts/last30days.py:6174-6266`, `skills/last30days/scripts/lib/competitors.py:23-26`, C-17 | 비교 실행의 나머지는 9행 |
| R-16 | `skills/last30days/scripts/lib/pipeline.py:2910-3115` | `available_sources` 내부는 미조사 |
| R-17, R-18 | `skills/last30days/scripts/lib/planner.py:658-979` | 구현부 |
| R-19, R-20 | `skills/last30days/scripts/lib/pipeline.py:3116-3153`, `skills/last30days/scripts/lib/pipeline.py:5847-6049` | 구현부 |
| R-21, R-22, R-24 | `skills/last30days/scripts/lib/planner.py:513-599`, `skills/last30days/scripts/lib/pipeline.py:3154-3175` | provider의 `generate_json`은 경계 |
| R-23 | `skills/last30days/scripts/lib/providers.py:518-607` | 목록 밖 provider 이름은 `Unsupported reasoning provider` 오류 |
| R-25 | `skills/last30days/scripts/lib/planner.py:982-1096` | 구현부 |
| R-26, R-27 | `skills/last30days/scripts/lib/pipeline.py:3179-3248`, `skills/last30days/scripts/lib/pipeline.py:6066-6128` | 구현부 |
| R-28 | `skills/last30days/scripts/last30days.py:1318-1369`, `skills/last30days/scripts/lib/company_resolve.py:155-238`, `skills/last30days/scripts/lib/company_resolve.py:407-541` | 구현부 |
| R-29, R-30 | `skills/last30days/scripts/last30days.py:1399-1590`, `skills/last30days/scripts/last30days.py:5945-6000` | 구현부 |
| R-31, R-32 | `skills/last30days/scripts/lib/pipeline.py:5295-5400` | `jobs.search_jobs` 내부 미조사 |
| R-33 | `skills/last30days/scripts/lib/pipeline.py:4012-4018`, `skills/last30days/scripts/lib/pipeline.py:5811-5834`, `skills/last30days/scripts/lib/hiring_signals.py:77-121` | 구현부 |
| R-34 | C-13, C-12 | `job_boilerplate`는 상수 `BOILERPLATE_MIN_ROLES=3`만 확인 |
| R-35 | `skills/last30days/scripts/last30days.py:1371-1396`, `skills/last30days/scripts/last30days.py:5959-5975`, `skills/last30days/scripts/lib/patents.py:190-224` | 구현부 |
| R-36~R-39 | `skills/last30days/scripts/lib/patents.py:133-186`, `skills/last30days/scripts/lib/patents.py:276-370`, `skills/last30days/scripts/lib/patents.py:373-606`, C-15 | 429 대기는 `lib.http` 동작을 주석 기준으로 읽음 |
| R-40 | `skills/last30days/scripts/lib/patents.py:226-260`, `skills/last30days/scripts/last30days.py:6054` | peer sub-run에는 lane이 없음(R-35) |
| R-41 | `skills/last30days/references/hiring-signals.md`, `skills/last30days/references/patent-signals.md` | 지시 문서 |

문서와 구현의 차이

- runbook은 plan subquery를 "1 to 4"로 안내하고, engine prompt는 "1 to 5", `_max_subqueries`는 intent에 따라 2·5·8을 허용한다.
- runbook의 "Class 2~5" 점검은 host 지시에만 있고 engine은 Class 1만 구현한다(`preflight.py` module docstring).
- `last30days.py`의 `external_plan = None`(context 주입 분기)은 조건상 이미 `None`이라 효과가 없다.

### 2.2 코드 읽는 순서

`last30days.py` `main`의 해석 구간(4870 → 5611 → 5683 → 5756 → 5937 → 5959) → `pipeline.run`의 source·plan 구간 → `planner.plan_query` / `_sanitize_plan` / `_fallback_plan` → 수집 뒤 `_apply_hiring_signal_gate`, `patents.collect`.

### 2.4 검토 기록

- 방식: 메인 점검(작성한 세션이 인용 줄을 다시 연 것. 독립 검토 아님).
- 대조한 R-ID: R-02, R-12, R-18, R-19, R-33, R-35, R-37 일치. R-26 불일치(`jobs`를 붙이는 조건 누락) → 수정. C-ID 줄 범위 일부가 정의를 중간에서 자름 → 수정.
- 대조하지 않은 R-ID: 그 외 전부.
- 독립 검토: 미수행. 메인 점검에서 불일치가 나와 워크플로 4장 5번의 실행 조건에 해당하지만, 서브에이전트는 사용자 요청이 있을 때 돌린다.
- 재구현: 미수행.
