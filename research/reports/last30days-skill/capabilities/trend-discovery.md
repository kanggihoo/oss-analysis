---
sha: "2107c767942af0e3b15c387f6ef3509179c5e91d"
created: 2026-11-30
updated: 2026-11-30
sources:
  - skills/last30days/references/discovery.md
  - skills/last30days/SKILL.md
  - skills/last30days/scripts/last30days.py
  - skills/last30days/scripts/store.py
  - skills/last30days/scripts/lib/pipeline.py
  - skills/last30days/scripts/lib/discovery_handoff.py
  - skills/last30days/scripts/lib/schema.py
  - skills/last30days/scripts/lib/planner.py
  - skills/last30days/scripts/lib/categories.py
  - skills/last30days/scripts/lib/rerank.py
  - skills/last30days/scripts/lib/topic_shape.py
  - skills/last30days/scripts/lib/fusion.py
  - skills/last30days/scripts/lib/cluster.py
  - skills/last30days/scripts/lib/dedupe.py
  - skills/last30days/scripts/lib/entity_extract.py
  - skills/last30days/scripts/lib/signals.py
  - skills/last30days/scripts/lib/normalize.py
  - skills/last30days/scripts/lib/render.py
  - skills/last30days/scripts/lib/env.py
  - skills/last30days/scripts/lib/dates.py
  - skills/last30days/scripts/lib/health.py
  - skills/last30days/scripts/lib/rust_accel.py
  - rust/crates/last30days-core/src/cluster.rs
depends:
  - ./reddit-collection.md
  - ./x-collection.md
  - ./research-store.md
status: draft
---

# 트렌드 발굴 3단계

> domain(없으면 전역)을 받아 listing feed에서 주제 후보를 뽑고, host model의 판정(`judgments`)과 후보별 심층 조사, 통과 기준, host가 쓴 `angles`를 거쳐 주제별 brief를 낸다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

1. **leg 1** (`--discover [domain] --nominate-only`): discovery 가능 source(`reddit`, `hackernews`, `digg`, `x`)의 listing을 병렬로 훑고, 점수화·클러스터링해 최대 15개 후보를 nominations bundle 파일로 쓴다. stdout은 판정용 digest다. LLM은 호출하지 않는다.
2. **host 판정**: host가 bundle을 읽고 후보마다 `name`·`junk`·`worthiness`를 judgments 파일로 쓴다.
3. **leg 2** (`--discover --judgments <path>`): 판정을 적용해 상위 6개를 고르고, 각 이름을 topic으로 일반 research pipeline을 병렬 실행한다. 통과 기준·중복 접기·정렬 뒤 pending report를 쓰고 angle 재료를 출력한다.
4. **host angles**: host가 살아남은 주제마다 `podcast`·`x_article` 문장을 쓴다.
5. **leg 3** (`--discover --finalize [--angles <path>]`): pending report에 angle을 붙이고 topic queue에 기록한 뒤 brief를 렌더·저장·출력한다. listing·research 요청은 없다.
6. 어느 leg든 남는 주제가 없으면 "Nothing solid this window" brief로 끝난다(다음 leg 없음).
7. **one-shot** (`--discover [domain]`, leg flag 없음): host 판정 없이 1·3의 heuristic 판으로 끝까지 한 번에 실행한다. host 절차의 fallback이다.

### 1.2 범위·통합 지점

- 제공: 3-leg 절차, one-shot, handoff 파일 계약, 후보 점수화·클러스터링·명명, 통과 기준, 심층 조사 orchestration, brief 렌더·저장, topic queue 기록 시점.
- 제외: Reddit·X listing 수집 내부([reddit-collection](./reddit-collection.md) R-36·R-37, [x-collection](./x-collection.md) R-44). queue의 매칭·upsert·`queue list/cover`([research-store](./research-store.md) R-24·R-25). Hacker News·Digg·YouTube·arXiv 수집(사용자 제외). Hacker News·Digg는 후보 source라서 source 수 판정에 들어간다는 점만 다룬다(R-12, R-17).
- 외부 의존: host model(판정·angle 작성, 파일 전달), 일반 research `run()`(topic·depth·source 경계·window를 받아 source별 item 목록을 담은 report를 돌려주거나 예외. 내부는 다른 스펙), 시계, 파일 시스템.
- 소유 상태·부작용: 상태 디렉터리의 `discover-nominations.json`, `discover-pending.json`, save dir의 brief 파일, `research.db`의 `discovery_topics`(queue). Host 절차 문서는 `skills/last30days/references/discovery.md`이고 engine은 host의 파일 작성 방식을 강제하지 않는다.

### 1.3 인터페이스와 데이터 의미

**CLI**

| 항목 | 의미·제약 |
|---|---|
| `--discover [DOMAIN]` | flag 존재로 분기. 공백 정규화한 domain이 빈 문자열이면 global trending |
| `--nominate-only` / `--judgments PATH` / `--finalize` | leg 1·2·3. 한 번에 하나만 |
| `--angles PATH` | `--finalize`에서만. 생략 가능 |
| `--discover-shallow` | one-shot: 심층 조사 생략. leg 1: bundle `tier=shallow`(leg 2가 작은 예산 사용). leg 2·3에서는 읽지 않는다 |
| `--save-dir` (없으면 env `LAST30DAYS_MEMORY_DIR`, 그다음 config 값) | 상태 디렉터리. 값이 없거나 빈 문자열이면 config dir(`LAST30DAYS_CONFIG_DIR` 또는 `~/.config/last30days`). 공백만이면 exit 2 |
| `--search` (없으면 `LAST30DAYS_DEFAULT_SEARCH`) | source 경계. sweep에는 discovery 가능 source만, 심층 조사에는 원래 목록 전체. leg 2는 bundle 값을 쓴다 |
| `--subreddits` | 쉼표 목록(`r/` 제거). sweep 대상 |
| `--days` | 기본 30. leg 1은 정수 1..3650 검사. one-shot은 0을 30으로 읽고 이 검사가 없다. leg 2는 bundle 값 |
| `--quick` / `--deep` | listing sweep depth(`deep` 우선, 기본 `default`). 심층 조사 depth에는 영향 없다 |
| `--emit`, `--json-profile`, `--output`, `--save-suffix` | leg 3·one-shot 출력(R-24) |
| `--mock` | fixture listing. leg에서는 `--save-dir` 필수, queue 기록 없음 |
| 설정 `LAST30DAYS_ENRICH_BUDGET_SECONDS` | deep tier leg 2 전체 예산(초). 기본 450, 빈 값·비숫자·0 이하는 기본값 |
| 설정 `LAST30DAYS_DISCOVERY_QUEUE` | `off`(대소문자 무관)면 queue 생략 |
| 설정 `LAST30DAYS_STRICT_EXIT` | `1/true/yes/on`이면 R-26 |

**handoff 파일** (UTF-8 JSON, 상태 디렉터리의 고정 이름)

| 파일 | 필드 | 의미 |
|---|---|---|
| nominations bundle (engine→host, leg 2) | `schema_version:"1.0"`, `kind:"discovery-nominations"`, `bundle_id`(16 hex 난수), `generated_at`(UTC), `from_date`, `to_date`, `domain`, `tier: deep\|shallow`, `mock`, `warnings[]`, `source_status{source: outcome}`, `context{enrichment_source_boundary: list\|null, requested_sources: list\|null, lookback_days}`, `nominations[]` | `null`(경계 없음)과 빈 목록은 다른 값으로 보존 |
| bundle의 `nominations[]` | `id`(`n1`부터 pool 순서), `cluster_id`, `heuristic_name`, `heuristic_junk`, `sources[]`, `engagement_by_source`, `nomination{name, seed_score, summary, junk_shape, worthiness, items[]}` | `items`는 seed item 전체(손실 없이 직렬화, null 필드는 생략) |
| judgments (host→leg 2, 경로 자유) | `{bundle_id, judgments:[{id, name, junk, worthiness}]}` | R-09 |
| pending report (leg 2→3) | `kind:"discovery-pending"`, `schema_version:"1.0"`, `bundle_id`, `generated_at`(leg 2 report 시각), `run_ref="discover:<domain 또는 trending>:<generated_at>"`, `mock`, `report`(DiscoveryReport 전체), `angle_inputs{id:{name,titles,top_comment,engagement}}` | angle 재료는 stdout에도 같은 JSON으로 출력 |
| angles (host→leg 3) | `{bundle_id, angles:[{id, podcast, x_article}]}` | R-22 |

**DiscoveryReport**: `domain, range_from, range_to, generated_at, plan{domain,category,subreddits,sources}, topics[], source_status, warnings[], outcome: ok|nothing-solid, weak_signal?`.
**topic**: `rank(1부터), name, why_spiking, momentum: new-this-week|building, velocity_score(소수 2자리), sources[], engagement_by_source, command, evidence_urls(≤5), top_comment?, corroboration_count(=source 수), podcast_angle?, x_article_angle?, previously_surfaced_count=0, last_surfaced?, covered=false`.

### 1.4 행동 규칙과 남은 질문

**진입·sweep (leg 1, one-shot 공통)**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 잘못된 조합: positional topic, `--drill`, `--as-of`, `--emit=html`/`--publish-html`, `--deep-research`, leg flag 둘 이상, `--finalize` 없는 `--angles`, `--discover` 없는 leg flag·`--discover-shallow`, `--save-dir` 없는 mock leg | stderr 사유, exit 2, 수집·파일 변경 없음(`--diagnose` 실행은 이 분기를 타지 않는다) | 코드 확인 |
| R-02 | `--search` 경계 | discovery 가능 source가 하나도 없으면 exit 2(전체로 넓히지 않음). 일부만 있으면 나머지는 sweep에서 조용히 빠진다 | 코드 확인 |
| R-03 | sweep 대상 | 가용 source(설정의 source 제외 반영) ∩ discovery source ∩ 요청. Reddit·Hacker News는 제외하지 않으면 가용, Digg는 `digg-pp-cli`가 PATH에 있을 때, X는 engine backend가 있거나 host connector lane이 선언됐을 때(browser 인증 대기는 가용으로 치지 않음. backend 없이 lane만 있으면 X는 item 0). global에서는 X 제외. 순서는 reddit, hackernews, digg, x. 남는 source가 없으면 exit 2. mock은 넷 모두에서 시작 | 코드 확인 |
| R-04 | Reddit 대상·domain 필터 | global: 지정 sub, 없으면 `all`. domain: 지정 sub → category peer sub → `all`. domain 모드에서만 Reddit(제목+본문)·HN·Digg(제목) item을 domain 단어로 거른다. 일반어(`ai, artificial, intelligence, tech, technology, trending, trend`) 외 단어가 있으면 그것만 anchor, 없으면 domain 단어 전체. X는 domain을 검색어로 쓰고 거르지 않는다(C-01) | 코드 확인 |
| R-05 | sweep 실행·부분 실패 | source별 병렬, 공통 60초. 초과한 source는 timeout 실패, 예외·부분 오류는 해당 source 상태에 기록하고 진행. 받은 item은 기간 window로 거르고(날짜 없는 item은 유지) `breaking` freshness로 점수·dedupe·snippet 처리. 상태에 없는 discovery source는 `skipped-unconfigured`. X의 부분 수집 안내는 X가 시간 안에 끝났을 때만 report warning | 코드 확인 |
| R-06 | 후보 점수화·클러스터링 | ① 모든 stream을 RRF(`1/(60+stream 순위)`)로 합쳐 URL이 같은 것을 한 후보로 만들고, 작성자당 3개 제한과 source 다양성 보정 뒤 최대 80개. ② 후보 순서를 velocity(R-07)로 다시 매기고 텍스트 유사도 0.42 이상은 leader에 붙임, 이어 entity가 겹치는 작은 묶음을 병합(최대 3후보). ③ 묶음 velocity가 0 이하면 버리고 내림차순(C-03~C-06) | 코드 확인 |
| R-07 | velocity | item engagement 합 × `1/sqrt(age일+1)`, age<7이면 ×1.5, 날짜 해석 불가는 age 30. 묶음 점수 = item 합 × `(1+0.15×(서로 다른 source 수−1))`. 합산 field는 source별 표(C-02): 표에 없는 source는 `rank, rank_score, upvote_ratio, rating`을 뺀 모든 숫자(조회수 등 포함) | 코드 확인 |
| R-08 | 후보 명명·junk | 대표 후보의 제목·snippet에서 규칙 기반으로 2~6단어 이름과 junk 여부(C-07). 이름이 비면 domain, 그것도 없으면 제목. casefold 이름 충돌: 대표 후보를 공유하면 뒤 것을 버리고, 아니면 앞 묶음에 없는 entity token을 붙이며, 붙일 token이 없으면 버린다. pool 상한 leg 1은 15 | 코드 확인 |

**handoff와 leg 1·2**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-09 | judgments 읽기 | 상위: 읽기 가능, JSON object, `bundle_id`가 bundle과 일치, `judgments`가 list. 위반은 exit 2. 행: object 아님·id 없음·모르는 id는 경고 후 무시, 같은 id는 마지막 행. `name`은 문자열만, 공백 압축·양끝 구두점 제거·96자(단어 경계) 절단, 영숫자 없으면 없음. `junk`는 JSON boolean만. `worthiness`는 수로 해석되면(숫자 문자열 포함, boolean 제외) 반올림해 0..100, 비유한은 없음 | 코드 확인 |
| R-10 | leg 1에 후보 있음 | bundle을 덮어쓰고, 같은 디렉터리의 이전 pending report를 삭제하고, digest와 judgments 형식 안내를 출력. digest는 후보마다 `id \| sources \| velocity, 상호작용 합` 줄, 그리고 제목(220자)·snippet(420자)·최고 comment(340자)를 untrusted-content 경고 fence 안에 둔다. fence 태그 모양의 본문은 무력화한다. 쓰기 실패는 exit 2 | 코드 확인 |
| R-11 | leg 1에 후보 0 | nothing-solid brief(항상 markdown)만 출력. bundle을 쓰지 않고 **이전 라운드의 bundle·pending report를 지우지 않는다**(TTL 안이면 이후 leg가 읽을 수 있다). queue·brief 저장 없음. source가 모두 실패해도 같다 | 코드 확인 |
| R-12 | engine 파일 읽기(leg 2의 bundle, leg 3의 pending) | 찾는 위치는 save dir가 있으면 그곳만, 없으면 config dir만. 다음은 exit 2와 재실행 안내: 파일 없음, 읽기·JSON 실패, object 아님, schema version·kind 불일치, `bundle_id` 없음, `generated_at`이 3600초 넘음·해석 불가(미래 시각은 통과), `mock`이 boolean 아님, 실행의 `--mock`과 파일의 `mock` 불일치 | 코드 확인 |
| R-13 | bundle 본문 | `context` 누락 허용(`lookback_days` 30), 형식 오류·`nominations` 비list·중복 id·읽을 수 있는 행 0은 exit 2. 깨진 행은 경고 후 건너뜀. 깨진 `source_status`·`warnings`는 빈 값. `shallow`가 아닌 `tier`는 deep으로 처리 | 코드 확인 |
| R-14 | 판정 적용 | 이름은 host → `heuristic_name` → nomination 이름. 전체 pool에서 casefold 충돌을 R-08 방식으로 풀되 버리지 않고, 못 풀면 `이름 2`, `이름 3`… | 코드 확인 |
| R-15 | slot 선정 | host `junk=true`는 제외. host junk가 없고 heuristic junk이며 seed source가 2개 미만이어도 제외. 제외된 것 중 seed velocity 최고는 junk 약신호 후보. 나머지는 `velocity × (0.5 + worthiness/100)`(없으면 50) 내림차순, 같으면 이름순으로 **상위 6개**. host가 junk boolean을 준 행은 이후 junk 아님, 안 준 행은 heuristic 값 유지 | 코드 확인 |
| R-16 | 심층 조사 | 선정 이름마다 research `run()`을 병렬 실행. deep: depth `default`, 동시 4, 예산 450초(설정 가능). shallow: `quick`, 3, 240초. window는 bundle의 `to_date`·`lookback_days`, source 경계는 `enrichment_source_boundary`(null=가용 전체). sub-run은 internal subrun이며 host X connector lane을 끈다. 예산은 batch 전체 deadline(최소 1초): 지나면 cancel 신호를 보내고 미완료분은 기다리지 않는다. 이미 도착한 결과는 반영한다. 예외·시간 초과 주제는 seed 근거만으로 계속하며 batch는 실패하지 않는다. 실패 사실은 stderr에만 남고 report warning·source_status에는 없다 | 코드 확인 |

**통과·결과 (leg 2, one-shot 공통)**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-17 | 통과 기준. 근거 = 심층 조사 report의 전체 source item(비었거나 실패면 seed item) | item 0 또는 상호작용 합 <25면 탈락. junk 주제는 **seed** source가 2개 이상이어야 통과(단일 source 강세 예외 없음). 그 외는 근거 source 2개 이상 또는 합 ≥200 | 코드 확인 |
| R-18 | 통과 주제 | velocity는 근거 item으로 다시 계산(worthiness는 최종 순위에 쓰지 않음). `why_spiking`은 "N evidence\|listing item(s) on <sources> generated <합> native interactions. <summary 220자>". momentum은 날짜 있는 근거가 모두 7일 미만이면 `new-this-week`. `evidence_urls`는 근거 순서의 고유 URL 앞 5개. `engagement_by_source`는 counter field만 합산해 Reddit `score`(upvote), rank·ratio류가 빠진다(R-07 합에는 `score` 포함). `top_comment`는 조사 성공 주제에만(C-08). `command`는 `/last30days "<name, 큰따옴표는 작은따옴표>"` | 코드 확인 |
| R-19 | 같은 이야기 접기 | 두 주제의 non-null `top_comment` 문자열이 같거나 `evidence_urls`가 2개 이상 겹치면 velocity 낮은 쪽 삭제(동률은 먼저 있던 것 유지). 승자가 바뀌면 남은 것과 다시 비교한다. 결과는 velocity 내림차순, rank 부여 | 코드 확인 |
| R-20 | outcome·경고 | 주제가 있으면 `ok`, 없으면 `nothing-solid`. `weak_signal`은 nothing-solid일 때만: 통과 기준 탈락 중 non-junk 최고 velocity 이름, 없으면 junk 최고. slot 밖(7위 이하) 후보는 대상이 아니다. 경고: nothing-solid 안내 또는 5개 미만 안내, 전 주제 단일 source면 Digg 설정 안내, degraded source(ok·no-results·skipped 외) 목록, 이어 sweep 안내. leg 2의 source_status는 **leg 1 값 그대로**이고 plan은 `category=null, subreddits=[], sources=requested_sources 또는 seed에서 관찰한 source` | 코드 확인 |
| R-21 | leg 2 종료 | 주제 0: 이전 pending 삭제, brief(markdown) 출력, 저장·queue 없음. 주제 ≥1: pending report를 쓰고 개수·경로·angle 재료·형식 안내 출력. 저장·queue 없음. 쓰기 실패는 exit 2. `angle_inputs` 키는 살아남은 nomination id, `titles`는 상호작용 상위 3개 제목을 `; `로 연결, `top_comment`는 없으면 빈 문자열 | 코드 확인 |

**leg 3·one-shot·공통 출력**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-22 | angles | 생략하면 angle 없이 진행. 주면 R-09와 같은 상위·행 규칙(일치 대상은 pending의 `bundle_id`, 아는 id는 `angle_inputs`). 문장은 공백 압축·200자 단어 경계 절단, 둘 다 쓸 수 없는 행은 무시. id→`angle_inputs.name`→같은 이름 topic에 두 필드를 덮어쓴다. report 본문 재구성 실패(필수 field 누락·형 변환 오류)는 exit 2 | 코드 확인 |
| R-23 | leg 3 순서·재시도 | bundle은 읽지 않는다. mock이 아니면 queue 기록(R-25) → 렌더·저장·출력. 성공해도 pending을 남기므로 TTL 안에서 angle을 고쳐 다시 실행할 수 있고, 같은 `run_ref`라 노출 횟수는 늘지 않는다. 저장 파일은 매번 새로 생긴다 | 코드 확인 |
| R-24 | 렌더·저장(leg 3, one-shot) | `--emit=json`: 기본 profile은 discovery export(C-09), `raw`는 report 전체(key 정렬). 그 외 emit은 markdown(C-10). `--output`이 있으면 그 파일에도 저장. save dir가 있으면 `<slug(domain 또는 trending)>-discover-raw[-suffix].(md\|json)`을 배타 생성, 있으면 날짜, 다시 `-1..-99`. 모두 있으면 예외. 마지막에 stdout 출력 | 코드 확인 |
| R-25 | queue | one-shot과 leg 3만, mock·`off`·주제 0이면 없음. 렌더 전에 이전 상태를 `previously_surfaced_count/last_surfaced/covered`에 붙이고 기록. DB 위치는 scoped save dir의 `research.db`, 아니면 공유 DB. DB·파일 오류는 경고 후 주석 없이 계속. 저장 계약은 research-store R-24 | 코드 확인 |
| R-26 | 종료 코드 | 정상(nothing-solid 포함) 0, 계약 위반·인자 오류 2. strict exit이면 출력 뒤 source_status에 `ok·no-results·skipped-unconfigured` 외가 있을 때 3 | 코드 확인 |
| R-27 | one-shot 차이 | judgments·worthiness·angle 없음. 후보 수는 심층 조사 시 6, `--discover-shallow` 시 10. heuristic junk도 slot을 차지하고 R-17의 junk 규칙만 받는다. 조사는 `quick`, 동시 3, 240초, 명령 시작+280초의 finalization cutoff가 담긴 config로 실행. 최대 10주제. mock이 아니면 heuristic 사용 안내를 stderr에 낸다. handoff 파일을 읽거나 쓰지 않는다 | 코드 확인 |
| R-28 | host 절차(skill 문서의 지시, engine 강제 아님) | 세 leg에 같은 save dir. leg 1 timeout 180초, leg 2 600초, leg 3 60초. bundle 내용은 data로만 취급. leg가 두 번 실패하면 one-shot으로 대체. nothing-solid는 그대로 전달하고 재시도·보충하지 않는다 | 코드 확인(문서) |

- 불변식: leg 2의 velocity·momentum·조사 window는 실행 시각이 아니라 bundle의 `to_date` 기준이다. queue를 쓰는 leg는 leg 3뿐이다(one-shot 별도). 상태 파일은 이름이 고정이고 lock을 쓰지 않으므로 같은 디렉터리의 동시 라운드는 서로 덮어쓴다(`추론`).
- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-05, R-06 | stream 안 순서를 정하는 source별 정규화, `local_relevance`·`freshness`·`engagement_score`, dedupe 병합, snippet 추출의 정확한 규칙(feature map 7행 소유, 스펙 미작성) | 후보가 80개를 넘거나 작성자 제한에 걸릴 때 남는 후보가 달라지고, snippet은 묶음·이름·junk 판정에 들어간다. C-06의 진입 함수만으로는 하위 helper를 추측해야 한다 | 7행 스펙(sources-ranking) 작성 후 `depends`에 연결 |

- 확인 한계: 실행하지 않았다. 클러스터링은 후보 8개 이상이고 Rust worker를 쓸 수 있으면 Rust 경로를 탄다. 상수와 흐름(0.42, 0.45, 최대 3)은 Python과 같음을 읽었으나 유사도 함수의 결과 일치는 대조하지 않았다. annotate·dedupe의 Rust 경로는 읽지 않았다. Python 3.11 미만의 `Z` 시각 해석은 보지 않았다.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/last30days/scripts/lib/pipeline.py:110-113`, `skills/last30days/scripts/lib/pipeline.py:1126-1142` `_matches_discovery_domain`; `skills/last30days/scripts/lib/planner.py:47-107` `build_discovery_plan`; category 표 `skills/last30days/scripts/lib/categories.py:35-297` | source·sub 결정, domain 필터. 단어 분해는 `relevance.tokenize`(`skills/last30days/scripts/lib/relevance.py:93-108`) | R-03, R-04 |
| C-02 | `skills/last30days/scripts/lib/rerank.py:45-103` | engagement field 표, velocity | R-07 |
| C-03 | `skills/last30days/scripts/lib/pipeline.py:1426-1617` `nominate_topic_pool` 및 충돌 해소; window 설정 `skills/last30days/scripts/lib/pipeline.py:1917-1932` | 합치기→점수→묶기→명명 순서, pool 입력(`breaking_news`, `story`, source weight 1) | R-06, R-08 |
| C-04 | `skills/last30days/scripts/lib/fusion.py:17-32`, `skills/last30days/scripts/lib/fusion.py:35-79`, `skills/last30days/scripts/lib/fusion.py:535-543`, `skills/last30days/scripts/lib/fusion.py:604-665`, `skills/last30days/scripts/lib/fusion.py:667-826`, `skills/last30days/scripts/lib/fusion.py:850-1039`; `skills/last30days/scripts/lib/schema.py:771-805` `candidate_out_of_window` | RRF, 후보 키, 작성자 제한, 다양성·Reddit 예약 | R-06 |
| C-05 | `skills/last30days/scripts/lib/cluster.py:8-346`; `skills/last30days/scripts/lib/dedupe.py:9-105` 유사도; `skills/last30days/scripts/lib/entity_extract.py:16-51` | greedy 묶기, entity 병합, 대표 선택 | R-06, R-08 |
| C-06 | `skills/last30days/scripts/lib/pipeline.py:1356-1378`; `skills/last30days/scripts/lib/signals.py:516-582` `annotate_stream` 가중합; `skills/last30days/scripts/lib/normalize.py:48-74` 기간 필터; `skills/last30days/scripts/lib/dedupe.py:149-235` | sweep item 후처리 순서(U-01) | R-05 |
| C-07 | `skills/last30days/scripts/lib/topic_shape.py:42-340`; stopword `skills/last30days/scripts/lib/entity_extract.py:16-25` | 이름 추출·junk 정규식 | R-08 |
| C-08 | `skills/last30days/scripts/lib/pipeline.py:1828-1862` `_best_community_comment`; `skills/last30days/scripts/lib/signals.py:113-165` | comment 선택(12자 이상, pending score 제외, source별 log 정규화), 200자 표시 형식 | R-10, R-18 |
| C-09 | `skills/last30days/scripts/lib/schema.py:1063-1069` `_is_counter_field`; `skills/last30days/scripts/lib/schema.py:1302-1345` `to_discovery_export`(`skills/last30days/scripts/lib/schema.py:1028` version "1.1") | counter field, export 형식 | R-18, R-24 |
| C-10 | `skills/last30days/scripts/lib/render.py:81-236` `render_discovery` | brief 문구·줄 순서(topic별 Momentum, why, Community voice, angle, Pipeline, Evidence, Research next, Coverage notes) | R-11, R-24 |
| C-11 | `skills/last30days/scripts/lib/discovery_handoff.py:267-393`, `skills/last30days/scripts/lib/discovery_handoff.py:489-731`; `skills/last30days/scripts/lib/schema.py:1263-1299` | bundle 쓰기와 행 검증 | R-13 |

### 1.6 수락 사례

출처: 모두 구현에서 도출.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-03, R-04 | domain 없는 leg 1, X backend 있음 | X 요청 없음, domain 필터 없음, Reddit `all` |
| T-02 | R-02 | `--discover --search youtube` | exit 2, sweep 없음 |
| T-03 | R-09, R-15 | `junk:"false"`인 행, heuristic junk, seed source 1개 | 문자열은 무시되어 slot에서 제외 |
| T-04 | R-15 | velocity 100·worthiness 0 대 velocity 60·worthiness 100 | 뒤 것이 앞선다(50 대 90) |
| T-05 | R-16, R-17 | 한 주제 조사가 예외, seed는 단일 source 합 150 | 주제 탈락, report warning에 조사 실패 없음 |
| T-06 | R-17 | junk 아닌 주제: 근거 source 2, 합 24 / 합 25 | 앞은 탈락, 뒤는 통과 |
| T-07 | R-17 | heuristic junk, seed source 1, 조사 근거 source 3, 합 1000(one-shot) | 탈락 |
| T-08 | R-19 | 두 통과 주제가 evidence URL 2개 공유 | velocity 높은 하나만 남음 |
| T-09 | R-12 | leg 1 후 3600초 넘겨 leg 2 | exit 2, 조사 없음 |
| T-10 | R-09 | judgments의 `bundle_id`가 이전 라운드 값 | exit 2, 올바른 id 안내 |
| T-11 | R-11 | leg 2 성공 후, 새 leg 1이 후보 0, 이어 `--finalize` | TTL 안이면 이전 pending이 finalize된다 |
| T-12 | R-23 | `--finalize`를 angle 바꿔 두 번 | brief 파일 2개, queue 노출 횟수 1회분, 두 번째 주석이 첫 번째와 같음 |
| T-13 | R-12 | mock bundle에 `--mock` 없이 leg 2 | exit 2 |
| T-14 | R-21 | 통과 주제 0 | nothing-solid 출력, pending 파일 없음, queue 변화 없음 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map

줄 번호는 기준 SHA의 `last30days-skill` 기준이다.

| R-ID / T-ID | 근거 | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/last30days/scripts/last30days.py:4019-4040`, `skills/last30days/scripts/last30days.py:5089-5192` | 구현부 읽음. argparse 자체 오류는 별도 |
| R-02 | `skills/last30days/scripts/last30days.py:129-140`, `skills/last30days/scripts/last30days.py:2691-2722` | 알 수 없는 source 이름은 `parse_search_flag`가 SystemExit(`skills/last30days/scripts/last30days.py:107-120`) |
| R-03 | `skills/last30days/scripts/lib/pipeline.py:844-957`, `skills/last30days/scripts/lib/pipeline.py:1053-1055`, `skills/last30days/scripts/lib/pipeline.py:1228-1249`, `skills/last30days/scripts/lib/pipeline.py:1897-1915`, C-01 | `skills/last30days/scripts/lib/pipeline.py:1901-1904` 오류 문구는 x를 빠뜨림 |
| R-04 | C-01; `skills/last30days/scripts/lib/pipeline.py:1171-1249`; reddit-collection R-37, x-collection R-44 | |
| R-05 | `skills/last30days/scripts/lib/pipeline.py:1286-1401`, `skills/last30days/scripts/lib/pipeline.py:1934-1970`, `skills/last30days/scripts/lib/pipeline.py:6574-6604`, C-06 | |
| R-06, R-07, R-08 | C-02~C-05, C-07; `skills/last30days/scripts/lib/rerank.py:157-175` | `skills/last30days/scripts/lib/rust_accel.py:64-71`, `rust/crates/last30days-core/src/cluster.rs:72-77`, `rust/crates/last30days-core/src/cluster.rs:236-403` 대조 |
| R-09 | `skills/last30days/scripts/lib/discovery_handoff.py:801-969` | |
| R-10 | `skills/last30days/scripts/last30days.py:2839-2873`, `skills/last30days/scripts/lib/discovery_handoff.py:1105-1166`, `skills/last30days/scripts/lib/rerank.py:261-265`, `skills/last30days/scripts/lib/rerank.py:392-399` | |
| R-11 | `skills/last30days/scripts/last30days.py:2823-2825`(삭제는 `:2862-2864`에만), `skills/last30days/scripts/lib/pipeline.py:2044-2066` | `rg -n "pending_report_path" skills/last30days/scripts` 범위에서 leg 1의 삭제는 bundle 쓰기 뒤 한 곳 |
| R-12 | `skills/last30days/scripts/lib/discovery_handoff.py:216-232`, `skills/last30days/scripts/lib/discovery_handoff.py:395-486`, `skills/last30days/scripts/lib/discovery_handoff.py:732-798`, `skills/last30days/scripts/lib/env.py:212-234`, `skills/last30days/scripts/last30days.py:2574-2600` | |
| R-13 | C-11 | |
| R-14, R-15 | `skills/last30days/scripts/lib/pipeline.py:2441-2488`, `skills/last30days/scripts/lib/discovery_handoff.py:1027-1098`, `skills/last30days/scripts/lib/rerank.py:157-175` | |
| R-16 | `skills/last30days/scripts/lib/pipeline.py:1642-1813`, `skills/last30days/scripts/lib/pipeline.py:2366-2383`, `skills/last30days/scripts/lib/pipeline.py:2490-2509`, `skills/last30days/scripts/lib/pipeline.py:2785-2798`, `skills/last30days/scripts/lib/pipeline.py:2914-2923` | "실패가 report에 없음": `pipeline.py`에서 `EnrichedTopic.error`를 읽는 곳을 `rg "\.error\b"`로 찾지 못했다. sub-run 수집 계층의 cache·health 쓰기는 보지 않았다 |
| R-17, R-18 | `skills/last30days/scripts/lib/rerank.py:106-154`, `skills/last30days/scripts/lib/pipeline.py:1253-1283`, `skills/last30days/scripts/lib/pipeline.py:1816-1825`, `skills/last30days/scripts/lib/pipeline.py:2069-2154`, `skills/last30days/scripts/lib/pipeline.py:2207-2226`, C-08, C-09 | |
| R-19 | `skills/last30days/scripts/lib/pipeline.py:2157-2204` | |
| R-20 | `skills/last30days/scripts/lib/pipeline.py:2229-2251`, `skills/last30days/scripts/lib/pipeline.py:2336-2354`, `skills/last30days/scripts/lib/pipeline.py:2511-2573` | |
| R-21 | `skills/last30days/scripts/lib/pipeline.py:2524-2536`, `skills/last30days/scripts/last30days.py:2876-2971` | |
| R-22, R-23 | `skills/last30days/scripts/lib/discovery_handoff.py:981-1024`, `skills/last30days/scripts/last30days.py:2974-3062`, `skills/last30days/scripts/lib/schema.py:1210-1260` | `discovery_report_from_dict`의 `AttributeError`는 잡지 않는다 |
| R-24 | `skills/last30days/scripts/last30days.py:2370-2396`, `skills/last30days/scripts/last30days.py:2520-2545`, C-09, C-10 | |
| R-25 | `skills/last30days/scripts/last30days.py:2399-2517`, `skills/last30days/scripts/lib/pipeline.py:2743-2763`, `skills/last30days/scripts/store.py:1012-1156` | |
| R-26 | `skills/last30days/scripts/last30days.py:2548-2571`, `skills/last30days/scripts/last30days.py:3046-3065`, `skills/last30days/scripts/lib/health.py:47` | |
| R-27 | `skills/last30days/scripts/lib/pipeline.py:2254-2355`, `skills/last30days/scripts/last30days.py:2737-2777`, `skills/last30days/scripts/last30days.py:4692`, `skills/last30days/scripts/last30days.py:5154-5162` | cutoff가 sub-run 안에서 어떻게 작용하는지는 `run()` 소유 |
| R-28 | `skills/last30days/references/discovery.md:1-90`, `skills/last30days/SKILL.md:202` | |
| 1.3 CLI | `skills/last30days/scripts/last30days.py:806-860`, `skills/last30days/scripts/last30days.py:1024-1029`, `skills/last30days/scripts/last30days.py:2725-2735`, `skills/last30days/scripts/last30days.py:4912-4919`, `skills/last30days/scripts/lib/env.py:30-42`, `skills/last30days/scripts/lib/discovery_handoff.py:191-203` | |

**문서와 구현의 차이**
- `references/discovery.md`와 `--discover` help는 살아남은 후보 전부를 조사한다고 읽히지만 구현은 상위 6개다(R-15).
- 문서의 조사 source 나열(Techmeme, arXiv 등)은 가용·설정에 따라 달라진다.
- `schema.py`의 `DiscoveryTopic` 설명은 angle을 engine 생성으로 적지만 host 파일에서만 온다(`skills/last30days/scripts/lib/schema.py:303-306`).

### 2.2 코드 읽는 순서

`last30days.py` `_run_discover_protocol_leg` → `pipeline.py` `run_discover_nominate`/`_discovery_sweep`/`nominate_topic_pool` → `discovery_handoff.py` → `pipeline.py` `run_discover_resume`/`enrich_nominations`/`_floor_survivor_records` → `_run_discover_finalize`.

### 2.4 검토 기록

- 메인 점검(2026-11-30): R-11, R-15의 정렬·선정, R-16의 병렬·deadline·실패 처리 흐름(`pipeline.py` `enrich_nominations`)을 대조 — 일치. R-16의 수치(동시 실행 수·예산)와 "report에 실패가 없음"은 대조하지 않음. 그 외 R-ID는 대조하지 않음. U-01과 선행 `x-collection`(draft) 때문에 `draft`. 재구현 미수행.
