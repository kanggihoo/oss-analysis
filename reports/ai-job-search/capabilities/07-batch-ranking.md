---
sha: "98dbac6ef71d7c7353cd854695d2b393c4179a3e"
created: 2026-12-02
updated: 2026-12-02
sources:
  - .claude/commands/rank.md
  - .claude/agents/posting-scorer.md
  - tools/rank_state.py
depends:
  - ./01-contract-candidate-profile.md
  - ./03-contract-job-state.md
  - ./06-fit-evaluation.md
status: ready
---

# 일괄 점수화·정리 (`/rank`)

> `seen_jobs.json`에서 아직 평가하지 않은 공고를 골라 병렬 서브에이전트로 가져와 점수화하고, 결과를 상태 파일에 덧붙여 쓴 뒤 순위표를 보여 준다. 마감이 지난 공고는 가져오지 않고 날짜 비교만으로 정리한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. `rank_state.py candidates`가 대상(`new`·`unreachable`, `--all`이면 `skipped` 외 전부)을 고른다. 트래커에 이미 있는 회사+직무는 제외, `--focus`·`--limit`을 적용한다.
2. 후보가 없어도 `sweep --write`로 이미 `ranked`인 항목의 만료를 정리하고, 요약만 내고 끝낸다.
3. 후보가 있으면 `04`와 `01`을 한 번만 읽어 압축 rubric을 만든다.
4. `posting-scorer` 서브에이전트를 병렬로(에이전트당 약 5건) 띄운다. 각자 공고를 가져와 `posting_guard`로 정제하고 JSON을 돌려준다.
5. 메인이 JSON을 임시 파일로 모아 `rank_state.py apply`로 쓴다. 도구가 점수·구간을 계산하고 `ranked`/`vetoed`/`expired`/`unreachable`/`gave_up`/`errors` 행을 돌려준다.
6. 메인이 제외한 키를 빼고 `sweep --write --exclude ...`를 한 번 더 돌리고, 순위표(상위 N), 마감 임박, 기준 미달, 제외, 재시도, 포기 목록을 낸다.

### 1.2 범위·통합 지점 [필수]
- 제공: 후보 선택, 점수 합산과 상태 기록, 만료 정리, 순위 보고.
- 제외: 점수 채점 기준(`06-fit-evaluation.md`), 키·스키마(`03-contract-job-state.md`), 포털 호출(`04-job-scraping.md`), 회사 조사·급여 조회(triage 깊이에서 의도적으로 제외).
- 외부 의존·선행 계약: C1(rubric 원천), C2(`seen_jobs.json`, 트래커 쌍), `posting-scorer` 에이전트(Read, Glob, WebFetch, WebSearch, Bash만. Edit·Write 없음).
- 소유 상태·부작용: `seen_jobs.json`의 `status`, `rank_*`, 게이트 필드, `deadline`, `strengths`, `gaps`, `guard`, 재시도 필드. 트래커는 읽기만 한다.

### 1.3 인터페이스와 데이터 의미 [필수]
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| `/rank [포커스] [--all] [--limit N] [--top N]` | 슬래시 명령 | 기본 `--limit 10`, `--top 5` |
| `rank_state.py candidates` | `--all`, `--focus`, `--limit`(0이면 상한 없음) → JSON | `eligible`, `selected[]`(key,title,company,url,portal,deadline,posted_date,employment_type), `deferred`, `excluded_by_tracker`, `total_entries` |
| `rank_state.py sweep` | `--write`, `--exclude k1,k2` → JSON | `swept`, `newly_expired[]`, `closing_soon[]`(마감순), `unparseable_deadlines[]`, `written` |
| `rank_state.py apply` | `--results <file>`, `--dry-run`, `--now` → JSON | `ranked`, `vetoed`, `expired`, `unreachable`, `gave_up`, `errors`, `written`. `errors`가 있으면 exit 1 |
| 에이전트 결과 | 객체 배열 | `key`(그대로 되돌림), `status`(`scored`/`expired`/`unreachable`), `fetch_error`, `scores{technical,experience,behavioral,career}`, `location_verdict`, `language_gate`, `language_note`, `deadline`, `strengths`, `gaps`, `language`, `guard` |
| 신규 상태 필드 | entry | `rank_score`(int), `rank_verdict`, `rank_date`, `location_verdict`, `language_gate`, `language_note`, `guard`, `fetch_attempts`, `first_unreachable`, `last_fetch_error`, `expired_reason` |
| 재시도 상수 | `UNREACHABLE_MAX_ATTEMPTS=3`, `UNREACHABLE_MIN_SPAN=48h`, `FETCH_ERROR_MAX=200` | 포기 조건 |

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 상태 파일이 없음 | "run /scrape first" 메시지로 종료. 상태 파일은 대화에 읽어 넣지 않는다 | 코드 확인 |
| R-02 | 후보 선택 | 상태가 `new`/`unreachable`(또는 `--all`이고 `skipped`가 아님)이고 (회사,제목) 쌍이 트래커에 없는 것. `--focus`는 제목·회사·저장된 `strengths`/`gaps`에 대한 대소문자 무시 부분 문자열. 상한을 넘는 것은 `deferred`로 세고 상태는 그대로 둔다 | 코드 확인 |
| R-03 | 후보가 0건 | 점수 단계는 건너뛰지만 만료 sweep은 항상 돈다. 포커스·트래커 제외로 0건이어도 마찬가지 | 코드 확인 |
| R-04 | 서브에이전트가 공고를 가져옴 | 가져온 본문이 있어야만 채점한다. 제목만으로 채점하지 않는다. 실패는 두 가지로 구분한다. `expired`는 닫혔다는 증거(페이지 문구, 410, 목록으로의 리다이렉트), `unreachable`은 읽기 실패(401/403, 로그인 벽, 404, 타임아웃, 5xx, 빈 페이지)이며 404는 `unreachable`이다 | 코드 확인 |
| R-05 | 가져온 모든 본문 | `posting_guard`를 거친 정제 텍스트로만 채점한다. 플래그가 붙은 공고도 채점하되 `guard`에 판정 줄을 담아 사용자에게 알린다. 게이트가 "텍스트 없음"(exit 1)이면 그 방법은 실패로 보고 다음 방법으로 간다 | 코드 확인 |
| R-06 | `apply`, `status=scored` | 점수 = 4차원 가중합(반올림), 구간 = 하한 비교. 상태를 `ranked`로, `rank_score`, `rank_verdict`, `rank_date`(오늘)를 쓴다. `location_verdict`·`language_gate`는 값이 없으면 기존값 또는 `PASS`. `language_gate`가 `PASS`면 `language_note`를 지운다 | 코드 확인 |
| R-07 | `apply`, 마감일 | 새 마감일이 있으면 교체, 에이전트가 `null`이면 기존 값을 지우지 않는다. 새 값 또는 저장된 값이 오늘보다 앞이면 `expired`로 만들고 재시도 필드를 지운다 | 코드 확인 |
| R-08 | `apply`, 복사 필드 | `strengths`·`gaps`는 에이전트 목록을 최대 3개로 잘라 문자열로 저장한다(다시 실행하면 누적되지 않고 교체). `guard`가 "clean…"이면 `clean`으로, 아니면 `posting_guard:` 접두를 떼고 200자 이내로 저장한다. 에이전트가 `guard`를 안 주면 기존 값을 지운다 | 코드 확인 |
| R-09 | `apply`, 허용되지 않은 `status`나 게이트 값 | 해당 건을 오류로 모으고(상태 변경 없음) 나머지를 계속한다. 하나라도 오류면 exit 1이고 보고는 "미채점"으로 한다 | 코드 확인 |
| R-10 | `apply`, `unreachable` | 저장된 마감일이 이미 지났으면 `expired`. 아니면 `fetch_attempts`를 올리고 `first_unreachable`(최초 시각 유지)과 `last_fetch_error`(공백 정리, 200자)를 기록한다. 시도 3회 이상이고 최초 시도로부터 48시간 이상이면 `expired`+`expired_reason=unreachable`로 포기한다(재시도 필드는 이력으로 남긴다). 성공적으로 다시 가져오면 재시도 필드를 지운다 | 코드 확인 |
| R-11 | 보고 | `location_verdict==FAIL` 또는 `language_gate==FAIL`은 점수와 무관하게 순위표에서 빼고 제외 목록에 사유와 함께 둔다. `FLAG`는 순위에 남기고 ⚠를 붙인다. 마감 7일 이내는 🔥, 동점일 때 우선 | 코드 확인 |
| R-12 | `sweep` | `ranked` 항목 중 `--exclude`에 없는 것만 본다. 마감일이 없거나 `YYYY-MM-DD`가 아니면 추측하지 않고 그냥 두며(형식 불량은 `unparseable_deadlines`로 보고), 마감일이 오늘보다 앞이면 `expired`(`--write`일 때만 저장), 7일 이내면 `closing_soon`에 올린다 | 코드 확인 |
| R-13 | 게시 후 30일 초과 | 순위에 남기고 ⚠와 경과 기간만 표시한다. `posted_date`가 없거나 형식 불량이면 표시도 추측도 하지 않는다 | 코드 확인 |
| R-14 | 이미 `ranked`인 항목 | `--all` 없이는 다시 채점하지 않는다(멱등). 단 sweep은 항상 돌아 만료시킬 수 있다 | 코드 확인 |
| R-15 | 점수는 triage용 | 회사 조사·급여 조회·검토 에이전트를 쓰지 않는다. `/apply`가 다시 전체 평가를 한다 | 코드 확인 |

- 불변식: 상태 파일의 기존 필드는 구조가 바뀌지 않고 필드만 추가된다. `ranked` 항목은 `rank_score`와 구간이 같은 가중치 표로 계산된다.
- 미결정: 없음.
- 확인 한계: `posting-scorer`의 실제 채점·공고 가져오기는 모델·네트워크 동작이라 실행하지 않았다. `rank.md`의 compact rubric이 `04`에서 어떻게 압축되는지는 모델이 결정하며 고정 형식이 없다(추론).

### 1.5 필수 코드 참조 [필수]
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `tools/rank_state.py:185-237` `cmd_candidates` | 후보 선택·투영·`deferred` 계산 | R-02 |
| C-02 | `tools/rank_state.py:240-289` `cmd_sweep` | 마감 비교, `closing_soon`, `unparseable` | R-12 |
| C-03 | `tools/rank_state.py:316-519` `cmd_apply` | 상태 전이, 마감 만료, 재시도·포기, 게이트 값 검증, 필드 쓰기, 정렬·veto 분리 | R-06~R-11 |
| C-04 | `tools/rank_state.py:59-80` 상수, `:132-140` `parse_iso` | 기본 한도, 긴급 일수 7, 재시도 상수, 엄격한 날짜 파싱 | R-10, R-12 |
| C-05 | `tools/rank_state.py:292-313` | 점수·구간(`06-fit-evaluation.md` C-02·C-03과 같다) | R-06 |

### 1.6 수락 사례 [필수]
출처: 구현에서 도출. 도구 호출은 실행하지 않았다.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-10 | 항목이 `unreachable`이고 `fetch_attempts=2`, `first_unreachable`이 50시간 전이며 또 `unreachable` 결과 | `fetch_attempts=3`, `status=expired`, `expired_reason=unreachable`, `gave_up`에 포함 |
| T-02 | R-10 | 같은 상황이지만 `first_unreachable`이 10시간 전 | `status=unreachable` 유지, `unreachable`에 포함(48시간 미충족) |
| T-03 | R-07 | 저장된 `deadline`이 어제이고 에이전트가 `scored`로 돌려줌 | `expired`, `ranked`에 없다 |
| T-04 | R-07 | 저장된 `deadline=2026-12-20`, 에이전트 `deadline: null` | 마감일 유지, 정상 `ranked` |
| T-05 | R-11 | 점수 90이지만 `language_gate=FAIL` | `vetoed`에 담기고 `ranked`에는 없다 |
| T-06 | R-09 | 결과에 `status: "pending"` | `errors`에 한 건, exit 1, 그 항목은 변경되지 않음 |
| T-07 | R-12 | `ranked` 항목의 `deadline: "ASAP"` | 비교하지 않고 `unparseable_deadlines`에 보고 |
| T-08 | R-14 | `--all` 없이 이미 `ranked`인 항목 | 후보에 없다. 단 sweep 대상 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@98dbac6) | 확인 방법·한계 |
|---|---|---|
| R-01 | `tools/rank_state.py:84-88` | 코드 직독 |
| R-02, R-03 | C-01, `.claude/commands/rank.md:13-51` | 코드와 지시문 대조 |
| R-04 | `.claude/commands/rank.md:57-63` | 지시문 직독. `AGENT_STATUSES`는 `rank_state.py:66` |
| R-05 | `.claude/commands/rank.md:65`, `.claude/agents/posting-scorer.md:13` | 지시문 직독 |
| R-06 | C-03 중 `:402-455`, `:437-446` | 코드 직독 |
| R-07 | `rank_state.py:417-430`, `:450-451`; `rank.md:139` | 코드 직독 |
| R-08 | `rank_state.py:452-473` | 코드 직독 |
| R-09 | `rank_state.py:342-347`, `:407-415`, `:519` | 코드 직독 |
| R-10 | `rank_state.py:349-391`, `:77-80` | 코드 직독 |
| R-11 | `rank_state.py:500-503`; `rank.md:98-100` | 코드와 지시문 대조 |
| R-12 | C-02, `rank.md:101-107` | 코드와 지시문 대조 |
| R-13 | `rank.md:109-123` | 지시문 직독. 코드(`rank_state.py`)에는 `posted_date` 비교가 없고 표시는 지시문 몫(`grep posted_date`로 `rank_state.py`의 투영·출력만 확인) |
| R-14 | `rank.md:148` | 지시문 직독 |
| R-15 | `rank.md:5`, `:64`, `:212` | 지시문 직독 |
| T-01~T-08 | 각 R-ID 근거 | 구현에서 도출. 상수와 분기를 손으로 따라감 |

문서와 구현 차이: 없음. `rank.md:5`의 "하지 않는다"는 모델 지시이고 도구가 강제하지 않는다.

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검 (작성자가 근거 줄을 다시 열거나 함수를 실행해 주장과 대조. 독립 검토자 서브에이전트는 돌리지 않았다)
- 대조한 R-ID: R-13(`posted_date`는 rank_state.py에서 투영·출력만 한다는 것을 grep으로 확인), R-14(rank.md:148 열람), R-02·R-06·R-10·R-12(코드를 직독하며 T-01~T-08을 손으로 추적). 불일치 없음(문서 줄 번호 1건과 키 사례 1건은 대조 중 고쳤다)
- 대조하지 않은 R-ID: R-01, R-03~R-05, R-07~R-09, R-11, R-15(`apply`를 실제로 실행하지는 않음)
- 재구현: 미수행
