---
sha: "2107c767942af0e3b15c387f6ef3509179c5e91d"
created: 2026-11-30
updated: 2026-11-30
sources:
  - skills/last30days/scripts/store.py
  - skills/last30days/scripts/watchlist.py
  - skills/last30days/scripts/briefing.py
  - skills/last30days/scripts/last30days.py
  - skills/last30days/scripts/lib/pipeline.py
  - skills/last30days/scripts/lib/usage.py
  - skills/last30days/scripts/lib/private_files.py
  - skills/last30days/scripts/lib/http.py
  - skills/last30days/scripts/lib/public_host.py
  - skills/last30days/scripts/lib/schema.py
  - skills/last30days/scripts/lib/entity_extract.py
  - skills/last30days/scripts/lib/dedupe.py
  - skills/last30days/scripts/lib/library_index.py
  - skills/last30days/SKILL.md
  - CONFIGURATION.md
depends: []
status: draft
---

# watchlist · briefing · research store

> 토픽 이름과 리서치 report를 입력받아 로컬 SQLite에 실행 이력·finding을 URL 단위로 누적하고, 예산 제한 하의 watchlist 실행, 새 finding webhook 알림, run 간 delta, daily/weekly briefing용 JSON을 제공한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

1. 토픽은 두 경로로 생긴다. `watchlist.py add`, 또는 엔진 `last30days.py`의 저장 실행(`--store` / `LAST30DAYS_STORE`). 뒤 경로로 만든 토픽도 watchlist의 활성 토픽이다.
2. 주기 실행은 외부 스케줄러가 `watchlist.py run-one|run-all`을 부른다. 저장된 `schedule` 문자열은 실행에 쓰이지 않는다.
3. 토픽마다 UTC 하루 예산을 확인하고, 통과하면 `running` run을 만든 뒤 엔진을 subprocess로 실행해 JSON report를 받는다.
4. report를 finding 목록으로 바꿔 URL 기준으로 upsert하고, run별 관측(sighting)을 따로 남긴다. 사용 비용은 임시 journal에서 읽어 run에 기록한다.
5. watchlist run은 새 finding이 있고 webhook이 설정돼 있으면 알림을 보낸다.
6. `briefing.py generate [--weekly]`는 DB만 읽어 JSON을 출력·보관한다. 문장 합성은 이 스크립트 밖(host agent)의 일이다.

### 1.2 범위·통합 지점

- 제공: 토픽 add/remove/list/delta, 예산 설정·검사, webhook 설정·전송, SQLite 스키마·migration·dedup·FTS, `--store` 저장 계약, discovery queue 저장 연산, daily/weekly briefing 데이터, `store.py` 조회 CLI.
- 제외: 소스 수집·랭킹(엔진 subprocess의 stdout JSON만 계약), discovery 파이프라인(queue 저장 연산만 포함), `library search`의 검색·색인(이 DB의 읽기 소비자), briefing 문장 합성. HN·YouTube·Digg·arXiv 수집은 사용자 제외이며, 변환 함수의 source 이름으로만 나온다.
- 외부 의존: Python 3.12 이상, FTS5가 있는 SQLite, 외부 cron류 스케줄러, webhook HTTP(S) endpoint, 시스템 시계(UTC와 local 둘 다 쓴다).
- 소유 상태: `~/.local/share/last30days/research.db`(WAL sidecar 포함), `~/.local/share/last30days/briefs/YYYY-MM-DD[-weekly].json`, watchlist run 동안의 임시 usage journal. 자동 만료는 없다.

### 1.3 인터페이스와 데이터 의미

#### CLI

| 명령 | 입력 | 출력·종료 |
|---|---|---|
| `watchlist.py add <topic>` | `--queries a,b`, `--schedule <str>`, `--weekly` | JSON `{action:"added", topic, schedule, message}` |
| `watchlist.py remove <topic>` | 정확한 이름 | `{action:"removed", topic, message, remaining}`. 없으면 `{action:"not_found",…}`, exit 0 |
| `watchlist.py list` | 없음 | `{topics, budget_used, budget_limit, budget_unknown_runs[, budget_error]}`. topic은 table 행 + `finding_count, last_run, last_status`, 이름순 |
| `watchlist.py delta <topic>` | 이름 | R-17의 객체. 없는 토픽은 `{error}`, exit 1 |
| `watchlist.py run-one <topic>` | 이름 | 결과 1개(R-09~R-12). 없는 토픽 exit 1. run이 `failed`·`skipped`여도 exit 0 |
| `watchlist.py run-all` | 없음 | `{action:"run_all", results, budget_used, budget_limit, budget_unknown_runs[, budget_error]}`. 활성 토픽이 없으면 `{message}` |
| `watchlist.py config budget|delivery <value>` | 숫자 / URL(빈 문자열은 해제) | `{action:"config", key, value|configured}`. 잘못된 값은 오류 문구와 비0 종료, 저장 안 함. delivery 출력에 URL은 싣지 않는다 |
| `briefing.py generate` | `--weekly`, `--since YYYY-MM-DD`(daily만, 형식 검사 없음) | briefing JSON |
| `briefing.py show` | `--date YYYY-MM-DD`(기본 local 오늘) | 보관 JSON, `not_found`(exit 0), `invalid_date`(exit 2) |
| `store.py query <topic>` | `--since Nd` | `{topic, findings, count}` 또는 `{error}`(exit 0) |
| `store.py search <query>` | `--limit`(기본 20) | `{query, results, count}` |
| `store.py trending` | `--days`(기본 7) | `{trending:[{name,id,new_findings,total_engagement}]}` |
| `store.py stats` | 없음 | R-23 |
| `last30days.py <topic> --store` | 또는 env/설정 `LAST30DAYS_STORE`=`1|true|yes`. `--save-dir` / `LAST30DAYS_MEMORY_DIR`가 DB 위치를 바꾼다 | stderr `Stored N new, M updated findings` |
| `last30days.py queue list` / `queue cover <name>` | `--save-dir` | R-25 |

세 스크립트 모두 subcommand가 없으면 help를 출력하고 exit 1이다.

#### DB (schema version 5)

전체 DDL은 C-01, C-02가 기준이다.

| table | 한 행의 의미 |
|---|---|
| `topics` | 토픽. `name` UNIQUE(대소문자 구분), `search_queries` JSON 배열 문자열 또는 NULL, `schedule`, `enabled`(기본 1) |
| `research_runs` | 실행 1회. `run_date`·`created_at`은 UTC `YYYY-MM-DD HH:MM:SS`. `status`: 이 기능이 쓰는 값은 `running|completed|failed|degraded`. `token_cost`(USD, NULL 가능), `cost_unknown` 0/1 |
| `findings` | URL당 1행의 누적 집계. `topic_id`는 대표 소유 토픽, `run_id`는 마지막 관측 run, `sighting_count`, `dismissed` |
| `finding_sightings` | (run, finding)별 관측. 토픽 소속과 최초 관측 시각의 원장. 이관 행은 `run_id` NULL |
| `discovery_topics` | discovery가 노출한 주제 queue. `status`: `surfaced|covered` |
| `removed_run_usage` | 삭제된 run의 id, UTC 날짜, 비용, unknown 여부 |
| `settings` | key/value 문자열. 기본값은 C-01 |
| `findings_fts` | `content, summary, source_title, author`의 FTS5(porter unicode61), trigger로 동기화 |
| `schema_version` | 적용한 version |

토픽 T의 finding 소속은 (a) `findings.topic_id`, (b) sighting의 `topic_id`, (c) `findings.run_id`가 가리키는 run의 `topic_id` 중 하나라도 T인 것이다. T의 `first_seen`은 sighting 최소 시각이고, sighting이 없을 때만 (a)·(c)의 시각 중 최소다(C-03).

#### finding 객체 (저장 입력)

`source, source_url, source_title, author, content, summary`: string. `engagement_score, relevance_score`: number. 저장 함수는 별칭 `url`, `title`, `text`도 받는다. report에서 만드는 규칙은 C-04.

#### 설정

| key | 기본 | 변경·사용 |
|---|---|---|
| `daily_budget` | `"5.00"` | `config budget`. 실행·list·briefing·stats가 읽는다 |
| `delivery_channel` | `""` | `config delivery` |
| `delivery_mode` | `"announce"` | 읽기만 한다. CLI 변경 경로 없음 |
| `briefing_format`, `default_schedule` | `"concise"`, `"0 8 * * *"` | seed만 하고 읽지 않는다 |

### 1.4 행동 규칙

| ID | 조건·입력 | 관찰되는 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | DB를 여는 모든 접근 | 부모 디렉터리를 만들고, POSIX에서는 DB와 `-wal/-shm/-journal`을 0600으로 맞춘다. symlink·비정규 파일, 다른 사용자가 바꿀 수 있는 경로는 `OSError`(C-10). 연결은 WAL, `synchronous=NORMAL`, foreign key ON, busy timeout 5초 | 코드 확인 |
| R-02 | `init_db` | 없는 table·index·trigger를 만들고, 없는 기본 설정만 넣고(기존 값 보존), 현재 version보다 큰 migration을 순서대로 적용한다. migration 전체와 version 기록은 한 `BEGIN IMMEDIATE` transaction이며 잠금 뒤 version을 다시 읽는다. 실패하면 rollback 후 예외. DB version이 5 이상이면 아무것도 적용하지 않는다. v4는 기존 run을 unknown으로 두되 `token_cost > 0`만 known으로 바꾼다(C-02) | 코드 확인 |
| R-03 | `init_db` 후 이관 | 한 번만(settings의 `_topic_sightings_backfilled_v1` marker) finding의 소유 토픽·`first_seen`을 `run_id` NULL sighting으로 복사한다. 같거나 이른 sighting이 있으면 건너뛴다. transaction으로 marker와 함께 기록 | 코드 확인 |
| R-04 | `add` | `--weekly`면 schedule `0 8 * * 1`(`--schedule` 무시), 아니면 `--schedule` 또는 `0 8 * * *`. queries는 쉼표 분리·trim·빈 항목 제거. 같은 이름이면 **queries와 schedule을 덮어쓴다**(`--queries` 생략 시 NULL). `enabled`는 유지. 이름·cron 검증 없음. 비weekly 응답 문구는 custom cron도 `daily (...)` | 코드 확인 |
| R-05 | 토픽 활성/비활성 | 실행과 briefing은 `enabled`가 참인 토픽만 쓴다. 값을 바꾸는 CLI·함수는 찾지 못했다. 새 토픽은 항상 1 | 코드 확인 |
| R-06 | `remove` | 한 transaction. 다른 토픽 소속이 없는 finding은 삭제(FTS·sighting 동반). 공유 finding은 보존하고, 소유자가 삭제 토픽이면 남은 소속 중 최소 topic id로 바꾸며, `run_id`가 삭제 토픽 run이면 남은 토픽의 최신 sighting run(없으면 NULL)으로 바꾼다. run의 비용 정보를 `removed_run_usage`에 옮긴 뒤 run·topic 삭제. discovery queue는 건드리지 않는다 | 코드 확인 |
| R-07 | run id 발급·갱신 | 새 id = max(남은 run id, 삭제 run id) + 1이라 재사용되지 않는다. 비용 없이 만든 run은 `cost_unknown=1`. 갱신은 허용 column만(그 외 `ValueError`). 대상 run이 삭제됐으면 `token_cost, cost_unknown`만 `removed_run_usage`에 반영 | 코드 확인 |
| R-08 | `run-one`/`run-all`의 토픽별 예산 검사 | 토픽 실행 직전마다: budget 해석 불가 → `skipped`; 오늘(UTC) known 합 ≥ limit → `skipped`(limit 0이면 무료 실행도 전부 skip); 오늘 `cost_unknown=1` run이 하나라도 있으면 → `skipped`. 합계는 삭제 run 포함, status 무관. 따라서 **진행 중이거나 비정상 종료로 남은 run, 같은 DB의 `--store` run**도 그날의 후속 watchlist 실행을 막는다. skip은 run 행을 만들지 않는다. 이미 시작한 실행은 중간에 끊지 않으며, 검사와 run 생성 사이에 잠금은 없다 | 코드 확인(동시 실행 시 중복 통과 가능성은 추론) |
| R-09 | 예산 통과 | `running` run 생성(`source_mode="v3"`). 검색어는 저장 queries의 **첫 항목만**, 없으면 이름. 엔진을 `--research-only --emit=json --json-profile=raw --require-local-report --quick --lookback-days 90 --no-browser-cookies -- <검색어>`로 실행, timeout 300초. 자식 env에 `LAST30DAYS_STORE=0`, `LAST30DAYS_SCHEDULED_RUN=1`, engine plan 허용 변수, journal 경로·nonce를 넣어 부모만 저장한다(C-06) | 코드 확인 |
| R-10 | 비용 기록 | 자식의 유료 호출은 시도 행을 unknown으로 먼저 만든다. OpenRouter의 `usage.cost`, Perplexity의 USD `usage.cost.total_cost`만 금액을 확정한다(`queued/in_progress`는 unknown 유지). 그 밖의 유료 provider는 unknown. 종료·실패와 무관하게(`finally`) 합계·token 수를 run에 쓰고 결과 객체에도 합친다. journal을 못 읽거나, 자식이 nonce 붙은 stderr marker를 냈으면 unknown. 유료 시도가 없으면 cost 0·known(C-07) | 코드 확인 |
| R-11 | 실행 실패 | timeout → run `failed`, 결과 `error:"timeout"`. 저장 queries가 JSON이 아님 → `failed`. exit≠0(degraded 제외) → `failed`, DB에 stderr 앞 500자, 결과에 200자. stdout 검증 실패(C-05) → `failed`, finding 저장 없음. `run-all`은 이 실패들 뒤 다음 토픽으로 간다. 그 밖의 예외(DB 오류, subprocess 기동·decode 오류 등)는 비용만 쓰고 전파되어 명령 전체가 중단되며 run status는 `running`에 남을 수 있다 | 코드 확인 |
| R-12 | 실행 성공 | exit 3이면서 stderr에 strict-exit prefix + 비어 있지 않은 목록이 있으면 degraded로 보고 저장을 계속한다. report당 최대 25개(comparison은 entity별 25개, 모두 원 토픽 아래)를 저장하고 run을 `completed` 또는 `degraded`로 바꾼 뒤 알림. 결과 `{topic,status,new,updated,duration}` + 비용 필드 | 코드 확인 |
| R-13 | `store_findings`: URL 처리 | URL(`source_url` 또는 `url`)이 없는 항목은 버린다. batch 안 같은 URL은 첫 항목을 쓰고 두 score만 큰 값. dedup 키는 URL 문자열 그대로(DB 전체에서 UNIQUE, 토픽 공통). 새 URL은 insert. 기존 URL은 `last_seen`, `sighting_count`+1, `engagement_score`=큰 값, `run_id`만 갱신하고 title·content·summary·author·relevance·source·소유 토픽·dismissed는 **첫 값 유지** | 코드 확인 |
| R-14 | `store_findings`: 원장·원자성 | 한 `BEGIN IMMEDIATE`에서 (1) 이전 최신 run이 다른 토픽인데 그 sighting이 없으면 먼저 보충, (2) upsert, (3) 이번 관측값으로 sighting 기록((run,finding) 중복은 갱신), (4) run의 new/updated 기록. 실패하면 전부 rollback. run이 그새 토픽 삭제로 없어져 FK 오류가 나면 `{new:0,updated:0}`로 조용히 끝난다. 빈 입력은 count 0만 기록 | 코드 확인 |
| R-15 | new/updated 집계 | watchlist(`count_by_topic`): 이 토픽이 전에 본 URL이면 updated, 다른 토픽만 본 URL은 new. `--store`: DB 전체에서 처음이면 new. SQLite 3.35 미만은 사전 조회로 같은 값을 센다 | 코드 확인 |
| R-16 | 알림 | 채널이 있고 `new>0`일 때만(updated만 있으면 없음). 문구는 mode별(C-08), degraded면 coverage 문구 추가. 전송 시 URL 재검증, host가 정확히 `hooks.slack.com`이면 `{text}`, 아니면 `{message, source:"last30days", timestamp:epoch초}`. timeout 10초, 시도 1회(DNS 해석 실패만 최대 3회), redirect 거부, 공인 IP에만 직접 연결(proxy 미사용). 전송 실패는 stderr에 상태만 남기고 URL은 출력하지 않으며 run 결과를 바꾸지 않고 재전송 queue도 없다. 설정 읽기의 DB 오류는 전파 | 코드 확인 |
| R-17 | `delta` | status가 정확히 `completed`인 run을 `run_date`, id 내림차순 2개. 부족하면 `{topic,status:"insufficient_history",message}`. 그 두 run의 sighting URL 집합으로 `new/continued/dropped`를 낸다: `{topic,status:"ok",current_run_id,previous_run_id, new,continued,dropped(개수), sources:{source:{new,continued,dropped}}, findings:{각 그룹: sighting 행, URL순}}`. `degraded`·`failed`는 제외. 같은 토픽의 `--store` run도 비교 대상이라 깊이가 다른 run끼리 비교될 수 있다 | 코드 확인 |
| R-18 | `--store` 켜짐, 일반 리서치 | `--no-research-persistence`가 아니면 렌더·출력 **전에** report마다(comparison은 entity별, 각 entity 이름 토픽) 저장한다. 토픽이 없으면 기본 schedule·enabled로 만들고(즉 watchlist `run-all` 대상이 된다), 있으면 설정 보존. run은 `source_mode`=정렬한 source 이름 join(없으면 `v3`), 개수 제한 없이 C-04 변환, 성공 시 `completed`(degraded 구분·duration·비용 없음 → R-07의 unknown). mock 여부는 보지 않는다 | 코드 확인 |
| R-19 | `--store` 실패·drill | run 생성 뒤 `Exception`은 run `failed`(500자) 후 재전파한다. 호출부에 catch가 없어 report 출력 전에 명령이 실패하고, comparison의 앞선 entity 저장은 남는다. drill follow-up도 저장이 켜져 있으면 병합 report 전체를 같은 함수로 저장한다(기존 URL의 sighting 증가). 저장 함수 호출처는 이 둘뿐 | 코드 확인 |
| R-20 | DB 위치 | `--save-dir`(없으면 `LAST30DAYS_MEMORY_DIR`)가 없거나 빈 문자열이면 전역 DB. 기본 memory dir과 다른 경로면 `<dir>/research.db`. 기본 dir이면 거기 파일이 이미 있을 때만 그 파일, 아니면 전역. 공백만 있으면 거부. `watchlist.py`, `briefing.py`, `store.py` CLI는 **항상 전역 DB**라 scoped 저장분을 보지 못한다(C-09) | 코드 확인 |
| R-21 | 토픽 finding 조회·검색 | 토픽 조회: `dismissed=0`, 토픽별 `first_seen`이 `since` 이상·`before` 미만(문자열 비교), 최신순. 검색: 입력에서 문자·숫자 token만 뽑아 각각 인용해 AND. token이 없거나 limit≤0이거나 SQL `OperationalError`면 빈 목록. `dismissed=0`, bm25 오름차순, 소유 토픽 이름 포함 | 코드 확인 |
| R-22 | 숨김·삭제 | `dismiss_finding`은 `dismissed=1`(조회·검색·briefing에서 제외, 재관측해도 유지), `delete_finding`은 행 삭제. 둘과 `update_finding`(허용 column만)을 부르는 CLI는 찾지 못했다 | 코드 확인 |
| R-23 | `stats`, `trending` | stats: `topics_active, total_findings(dismissed 포함), db_size_bytes(본 파일만), runs_7d, successful_7d(completed만), failed_7d, cost_7d, sources, daily_budget`. 7일 기준은 UTC 날짜. trending: 활성 토픽을 기간 내 `first_seen` finding 수 내림차순, engagement 합. dismissed를 거르지 않는다. 외부 트렌드가 아니라 누적 DB의 활동량 순위다 | 코드 확인 |
| R-24 | discovery 기록(`--discover`, mock 아님, `LAST30DAYS_DISCOVERY_QUEUE`≠`off`, 주제 있음) | `--store`와 무관하게 R-20 위치에 기록. 먼저 모든 주제를 기존 queue와 매칭하고 그 뒤 기록한다. 매칭은 정규화 이름 일치, 없으면 entity/anchor overlap 최댓값 ≥0.6의 최선 행(행 병합 없음). 같은 정규화 이름 재노출은 count+1, `last_surfaced`·`last_run_ref` 갱신, 빈 domain으로 덮지 않음, status 유지. `run_ref`가 같으면 변화 없음(재시도). 매칭된 이전 행이 covered면 새 행도 covered. `sqlite3.Error`/`OSError`는 경고만 하고 report는 낸다(C-11) | 코드 확인 |
| R-25 | `queue list` / `queue cover` | list: `surfaced`만 최신 노출순 표. DB 파일이 없으면 만들지 않고 안내. 비어 있으면 전부 covered인지 기록이 없는지 구분. cover: 정규화 이름 **정확 일치**만, `covered`+오늘(local) 날짜(재실행 시 날짜 갱신). 이름 없음·DB 없음·불일치는 exit 2 | 코드 확인 |
| R-26 | daily briefing | 토픽 없음 `no_topics`, 전부 비활성 `no_enabled`(둘 다 보관 안 함). `since` 기본은 **local** 어제 날짜 문자열이고 UTC `first_seen`과 비교하므로 창은 고정 24시간이 아니다. 토픽별 `{name,findings,new_count,last_run,last_status,stale,hours_ago[,top_finding]}`. `stale`은 마지막 run(status 무관) 36시간 초과 또는 시각 해석 실패, run이 없으면 false. top은 engagement 최대(content 300자). 전체 `{status:"ok",date,since,topics,total_new,total_topics,top_finding|null,cost:{daily,budget[,budget_error]},failed_topics}`. finding 객체에는 `_topic`이 붙는다. `failed_topics`는 마지막 status가 `failed`인 것만. `cost.daily`는 known 합이며 **unknown 건수는 없다** | 코드 확인 |
| R-27 | weekly briefing | 활성 토픽별 이번 구간 `first_seen ≥ local(오늘-7일)`, 이전 구간 `[오늘-14일, 오늘-7일)`. 토픽 `{name,this_week_count,last_week_count,this_week_engagement,last_week_engagement,engagement_change_pct,top_findings(engagement순 5)}`. 변화율은 이전 합>0이면 백분율(소수 1자리), 아니면 이번 합>0일 때 100, 그 외 0. engagement는 누적 행의 현재 값이라 과거 구간 합도 재관측으로 커질 수 있다. 전체 `{status:"ok",type:"weekly",week_of,topics}`. 토픽이 없으면 `no_topics`; 전부 비활성이면 빈 topics로 ok·보관. `--since`는 무시 | 코드 확인 |
| R-28 | 보관·조회 | `ok` 결과를 local 날짜 파일로 (POSIX는 owner-only 임시 파일 후 교체해)(같은 날 덮어씀). `show`는 daily 파일, 없거나 거부되면 weekly 파일 순(둘 다 있으면 weekly를 고를 option 없음). symlink·root 밖·비정규 파일·읽기 `OSError`는 건너뛴다. 손상 JSON은 잡지 않아 예외로 끝난다(C-12) | 코드 확인 |
| R-29 | budget 값·설정 | bool/None/빈 문자열/비숫자/음수/비유한은 거부, -0은 0. `config budget`은 10진 문자열로 저장. 저장값이 깨졌으면 list·run-all은 `budget_limit:null`+`budget_error`, 실행은 R-08 skip, briefing은 cost에 error | 코드 확인 |
| R-30 | webhook URL 검증 | `config delivery`와 전송 시 모두: 공백·제어문자 없는 `https`, userinfo 없음, localhost·점 없는 host·`.local/.internal/.localhost/.localdomain/.arpa`·비공인 IP literal 거부. 설정 시에는 DNS 조회를 하지 않는다(C-08) | 코드 확인 |

- 불변식: `findings`는 URL당 1행이다. 토픽 간 공유 finding은 마지막 구독 토픽이 지워질 때까지 남는다. 삭제는 그날의 예산 합계를 줄이지 않는다.
- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-26 | 한 토픽의 run 두 개가 같은 초에 만들어지면 `last_status`는 어느 것인가(`ORDER BY created_at DESC LIMIT 1`, tie-break 없음) | `list`·`failed_topics` 결과가 정해지지 않는다 | 실행 SQLite의 query plan 확인 또는 의도한 tie-break 결정 |

- 확인 한계: 코드를 실행하지 않았다. WAL 동시성, FTS5 가용성, bm25 순위, webhook 수신 측(Slack 포함)의 실제 동작은 미확인.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/last30days/scripts/store.py:69-192` `SCHEMA_V1`, `_DEFAULT_SETTINGS`, 허용 column | v1 DDL, trigger, 기본 설정, 갱신 허용 목록 | R-01, R-02, R-07, R-22 |
| C-02 | `skills/last30days/scripts/store.py:194-348` `MIGRATIONS`, `_connect`, `init_db`, `_run_migrations`, `_backfill_owner_sightings` | v2~v5 DDL과 적용 순서 | R-01~R-03 |
| C-03 | `skills/last30days/scripts/store.py:354-369` `_FINDING_TOPICS_SQL` | 토픽 소속·최초 관측 정의 | R-06, R-21, R-23, R-26, R-27 |
| C-04 | `skills/last30days/scripts/store.py:1386-1466` `finding_from_candidate`, `findings_from_report`; `skills/last30days/scripts/lib/schema.py:735-738` `candidate_sources`; `skills/last30days/scripts/lib/schema.py:815-821` `candidate_primary_item` | ranked candidate 우선, HN·Polymarket 원 item 보충(ranked가 비면 모든 source), URL 병합, 뒤에서 limit 절단 | R-12, R-18 |
| C-05 | `skills/last30days/scripts/watchlist.py:346-379` `_validate_utf8_text`, `_findings_from_output` | 단일/comparison payload 형태, 타입·UTF-8·유한수 검증, report당 25 | R-11, R-12 |
| C-06 | `skills/last30days/scripts/watchlist.py:312-343` `_run_topic`; `skills/last30days/scripts/watchlist.py:382-488` `_research_topic` | env, argv, 상태 분기, 호출 순서 | R-09~R-12 |
| C-07 | `skills/last30days/scripts/lib/usage.py:29-47` `_PAID_HOSTS`; `skills/last30days/scripts/lib/usage.py:85-107` marker; `skills/last30days/scripts/lib/usage.py:164-320` journal 생성·begin·finish·read | 과금 host, 금액 확정 조건, fail-closed | R-10 |
| C-08 | `skills/last30days/scripts/watchlist.py:30-182` 검증·전송·문구 | URL 규칙, mode별 문구, payload | R-16, R-30 |
| C-09 | `skills/last30days/scripts/lib/pipeline.py:2715-2763` `is_blank_save_dir`, `is_scoped_save_dir`, `scoped_store_db_path` | DB 경로 선택 | R-20 |
| C-10 | `skills/last30days/scripts/lib/private_files.py:18-274` `prepare_private_sqlite_files`와 helper | 경로 신뢰 검사, mode | R-01 |
| C-11 | `skills/last30days/scripts/store.py:1012-1205` queue 연산; `skills/last30days/scripts/last30days.py:2399-2501` 2단계 기록·재시도 보정; `skills/last30days/scripts/lib/entity_extract.py:16-51` entity 추출·overlap; `skills/last30days/scripts/lib/dedupe.py:37-39` `normalize_text` | 정규화, 임계값, anchor 규칙 | R-24, R-25 |
| C-12 | `skills/last30days/scripts/briefing.py:222-310` `_read_briefing_json`, `show_briefing`, `_save_briefing`; `skills/last30days/scripts/lib/private_files.py:277-324` `write_private_text` | 날짜 검증, 안전한 읽기·쓰기 | R-28 |
| C-13 | `skills/last30days/scripts/store.py:1273-1308` `parse_budget` | 예산 문법 | R-29 |

### 1.6 수락 사례

출처: 모두 구현에서 도출.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-13, R-15, R-17 | 토픽 A의 run 1이 URL x,y, run 2가 y,z 저장(둘 다 completed) | run 2는 new 1·updated 1. y의 `sighting_count` 2. delta new=z, continued=y, dropped=x |
| T-02 | R-13, R-15 | A가 저장한 x를 B의 watchlist run이 다른 제목·낮은 engagement로 저장 | B 기준 new. 행은 1개, 제목·소유 토픽·engagement 유지, `run_id`는 B의 run |
| T-03 | R-06, R-07 | T-02 뒤 A 삭제 | x는 남고 소유자 B, y 등 A 전용은 삭제. A run 비용은 당일 합계에 남음 |
| T-04 | R-18, R-08, R-05 | 새 DB에서 `--store` 실행 1회 뒤 같은 날 `run-all` | 그 토픽이 목록에 있고 unknown cost 사유로 `skipped` |
| T-05 | R-08 | budget 0, run 없음 | 모든 토픽 `Budget exceeded` skip, run 행 없음 |
| T-06 | R-11, R-16 | 자식 stdout이 JSON이 아님 / 새 finding 있는 성공인데 webhook이 500 | 앞: `failed`, finding 없음. 뒤: `completed`, stderr `Delivery failed` |
| T-07 | R-12, R-17 | strict exit로 degraded인 run | 저장·알림(coverage 문구)되고 delta 비교에서는 제외 |
| T-08 | R-04 | queries 있는 토픽을 `--queries` 없이 다시 add | queries NULL, 다음 실행 검색어는 이름 |
| T-09 | R-20, R-26 | `--store --save-dir <다른 dir>` 저장 뒤 briefing | scoped DB에만 있고 briefing에 없음 |
| T-10 | R-28 | 같은 날 daily·weekly 생성 후 `show` | daily 반환 |
| T-11 | R-24 | 같은 `run_ref`로 기록 2회, 이후 다른 `run_ref` | count 1 유지 후 2 |

## 2부. 근거

### 2.1 요구사항별 근거

줄 번호는 기준 SHA.

| R-ID / T-ID | 근거 | 확인 방법·한계 |
|---|---|---|
| R-01~R-03 | C-01, C-02, C-10 | 구현부 읽음 |
| R-04 | `skills/last30days/scripts/watchlist.py:187-197`; `skills/last30days/scripts/store.py:372-400` `add_topic` | 구현부 읽음 |
| R-05 | `skills/last30days/scripts/watchlist.py:256`; `skills/last30days/scripts/briefing.py:52`; `skills/last30days/scripts/briefing.py:174`; `skills/last30days/scripts/store.py:84` | `rg "set_setting\(|\.enabled|SET +enabled|enabled = 0|UPDATE topics"`를 `skills/last30days/scripts`에서 실행: topics.enabled 쓰기 없음. 동적 SQL·외부 도구의 직접 편집은 못 본다 |
| R-06 | `skills/last30days/scripts/store.py:403-457` `remove_topic`; `skills/last30days/scripts/watchlist.py:200-211` | cascade는 C-01·C-02 DDL |
| R-07 | `skills/last30days/scripts/store.py:496-554` `record_run`, `update_run` | |
| R-08 | `skills/last30days/scripts/watchlist.py:214-297`; `skills/last30days/scripts/store.py:1211-1227` `get_daily_usage` | 동시 실행 결과는 코드 구조에서 추론 |
| R-09, R-11, R-12 | C-05, C-06; `skills/last30days/scripts/last30days.py:3068-3097` `_strict_exit_code`; `skills/last30days/scripts/last30days.py:640-642` | 엔진 내부의 수집은 읽지 않음 |
| R-10 | C-07; `skills/last30days/scripts/watchlist.py:300-343`; `skills/last30days/scripts/lib/http.py:2058-2075` 호출 지점 | provider별 직접 `usage.begin` 호출(x, grok, brightdata, hosted, transcribe, parallel MCP)은 검색 결과로만 확인 |
| R-13~R-15 | `skills/last30days/scripts/store.py:576-806` | |
| R-16, R-30 | C-08; `skills/last30days/scripts/lib/http.py:1682-1709`, `skills/last30days/scripts/lib/http.py:2116-2185` 재시도; `skills/last30days/scripts/lib/http.py:528-541` proxy 미사용; `skills/last30days/scripts/lib/public_host.py:31-106` | DNS pinning handler 내부는 http.py docstring·opener 구성까지만 |
| R-17 | `skills/last30days/scripts/store.py:557-570`, `skills/last30days/scripts/store.py:809-903` | |
| R-18, R-19 | `skills/last30days/scripts/last30days.py:640-642`, `skills/last30days/scripts/last30days.py:708-743`, `skills/last30days/scripts/last30days.py:2354-2364`, `skills/last30days/scripts/last30days.py:4546-4585`, `skills/last30days/scripts/last30days.py:6364-6385` | `rg persist_report`를 `last30days.py`에서: 정의 외 호출 2곳. discovery·hosted 경로는 호출하지 않음. 다른 파일의 동적 호출은 범위 밖 |
| R-20 | C-09; `skills/last30days/scripts/last30days.py:635-637`, `skills/last30days/scripts/last30days.py:4917-4919` | `rg scoped_db scripts`: 호출은 `last30days.py`뿐 |
| R-21, R-22 | `skills/last30days/scripts/store.py:906-1002` | `rg "update_finding|delete_finding|dismiss_finding|search_findings"`를 `scripts`에서: 정의와 `store.py search` 호출 외 없음. 테스트·외부 import 제외 |
| R-23 | `skills/last30days/scripts/store.py:1314-1383`, `skills/last30days/scripts/store.py:1472-1540` | |
| R-24 | C-11; `skills/last30days/scripts/last30days.py:2504-2522`, `skills/last30days/scripts/last30days.py:2773-2774`, `skills/last30days/scripts/last30days.py:3037-3040` | |
| R-25 | `skills/last30days/scripts/last30days.py:2603-2690` | |
| R-26, R-27 | `skills/last30days/scripts/briefing.py:34-219`; `skills/last30days/scripts/store.py:460-477` `list_topics` | |
| R-28 | C-12; `skills/last30days/scripts/briefing.py:313-346` | |
| R-29 | C-13; `skills/last30days/scripts/watchlist.py:214-235`, `skills/last30days/scripts/watchlist.py:491-513`; `skills/last30days/scripts/briefing.py:107-134` | |
| 설정 표 | `skills/last30days/scripts/store.py:158-164`, `skills/last30days/scripts/watchlist.py:102-108` | `briefing_format`·`default_schedule`: `rg`로 `scripts`에서 seed 정의 외 사용 못 찾음 |

문서와 구현의 차이:

- `skills/last30days/SKILL.md:246`은 SQLite 저장을 "watchlist mode only"라 하지만 `--store`/`LAST30DAYS_STORE` 실행과 discovery queue도 저장한다(R-18, R-24). `SKILL.md`와 `references/*.md`를 `watchlist|briefing\.py|--store|research\.db`로 검색했을 때 watchlist·briefing 명령의 호출 지시는 찾지 못했고 `--store` flag 설명과 queue 명령만 있었다.
- briefing의 `no_topics` 안내 `last30days watch add`(`skills/last30days/scripts/briefing.py:48`)에 해당하는 engine `watch` 명령은 `last30days.py` 검색에서 찾지 못했다.
- `CONFIGURATION.md:889`의 "persists every finding"과 달리 ranked candidate가 있으면 HN·Polymarket 외의 비랭크 item은 저장하지 않는다(C-04). 893행의 table 목록은 4개뿐이다.
- `store.py` docstring의 "engagement metric updates"는 `findings`에서는 최댓값 갱신이다(R-13).

### 2.2 코드 읽는 순서

`watchlist.py main` → `_run_topic` → `_research_topic` → `store.store_findings` → `_record_sightings`. 조회는 `_FINDING_TOPICS_SQL` → `get_new_findings` → `briefing.generate_daily`.

### 2.4 검토 기록

- 메인 점검(2026-11-30): R-08, R-11, R-18, R-26을 `watchlist.py`, `store.py`, `last30days.py`, `briefing.py` 해당 줄과 대조 — 일치. 그 외 R-ID는 대조하지 않음. 재구현 미수행.
