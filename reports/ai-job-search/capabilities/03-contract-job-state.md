---
sha: "98dbac6ef71d7c7353cd854695d2b393c4179a3e"
created: 2026-12-02
updated: 2026-12-02
sources:
  - tools/job_key.py
  - tools/scrape_state.py
  - tools/rank_state.py
  - .claude/skills/job-scraper/SKILL.md
  - .claude/commands/rank.md
depends: []
status: ready
---

# 공유 계약 C2. 공고 상태와 정규 키 (`seen_jobs.json`)

> 스크래퍼와 랭커가 공유하는 `job_scraper/seen_jobs.json`의 키 규칙, 항목 스키마, status 어휘, 쓰기 방식(원자적 교체)과 "이미 지원한 공고" 제외 규칙을 정의한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. `/scrape`가 찾은 공고 후보를 `scrape_state.py candidates`에 넣어, 이미 본 것·이미 지원한 것·배치 내 중복을 걸러낸다(`04-job-scraping.md`).
2. 남은 공고의 상세를 가져온 뒤 `scrape_state.py store`가 `make_key`로 키를 만들어 `seen_jobs.json`에 새 항목만 추가한다.
3. `/rank`는 `rank_state.py candidates`로 점수화 대상을 고르고, 결과는 `rank_state.py apply`가 같은 파일에 덧붙여 쓴다(`07-batch-ranking.md`).
4. 어느 쪽도 상태 파일 전체를 대화 context에 읽어 들이지 않는다. 모든 읽기·쓰기는 도구가 한다.

### 1.2 범위·통합 지점 [필수]
- 제공: 키 생성(`make_key`), 항목 스키마와 status 값, 중복 판정 3종, 원자적 저장, 키 감사·이전(`--audit --migrate`).
- 제외: 점수 계산(`07-batch-ranking.md`), 포털 CLI 호출(`04-job-scraping.md`).
- 외부 의존: 지원 이력 `job_search_tracker.csv`(스키마는 C3).
- 소유 상태·부작용: `job_scraper/seen_jobs.json`(`{"seen": {<key>: <entry>}}`, 맨 위 객체 없이 평평한 dict도 읽는다). 저장은 같은 디렉터리의 임시 파일에 쓴 뒤 `os.replace`로 바꾼다.

### 1.3 인터페이스와 데이터 의미 [필수]
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| `make_key(company, title, url="")` | string × 3 → string | `<company-slug>_<title-slug>`. 순수 함수이며 같은 입력은 항상 같은 키 |
| 키 형식 | 정규식 `^[a-z0-9][a-z0-9-]*_[a-z0-9][a-z0-9-]*$` | `/`·`,`·`(` 같은 문자가 없어야 아카이브 폴더명에도 쓸 수 있다 |
| 항목 | object | `title, company, url, first_seen, posted_date, deadline, employment_type, fit, status, portal, source` + `/rank`가 덧붙이는 필드 |
| 항목 `status` | enum | `new` / `skipped` / `ranked` / `expired` / `unreachable`. `store`는 `new`·`skipped`·`expired`만 허용한다 |
| 항목 `fit` | enum | `high` / `medium` / `low` |
| 항목 `source` | enum | `cli` / `websearch` |
| `identity(job)` | job → (정규화 URL, (company, title)) | title·url은 비어 있으면 안 되고 URL은 http/https여야 한다. `company: null`은 허용 |
| `select(jobs, seen, tracker)` | → (선택된 job 목록, 카운트) | 카운트는 `already_seen`, `already_applied`, `repeated_in_batch`, `invalid[]` |
| `norm(text)` | string → string | casefold + NFC 후 영숫자·`+`·`#`·결합 기호만 남긴다 |
| `tracker_pairs(path)` | CSV → set of (company, role) | UTF-8(BOM 허용). 아니면 "re-save it as CSV UTF-8"로 종료 |
| `load_state` / `save_state` | path ↔ doc | 파일이 없으면 종료(메시지 "run /scrape first"). 저장은 원자적 교체, `indent=2`, `ensure_ascii=False` |

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 같은 회사·제목·URL | 항상 같은 키. 긴 제목은 길이 상한(회사 40, 제목 60)으로 자르되 전체 slug의 SHA-1 앞 6자를 붙여 결정적이고 충돌하지 않게 한다 | 코드 확인 |
| R-02 | 회사나 제목이 비 Latin 문자라 slug가 비거나 글자가 손실될 때 | 회사: 이름 hash를 붙이고(이름이 아예 없으면 `unknown-company`). 제목: URL의 6자리 이상 숫자 id, 없으면 URL(없으면 제목)의 hash를 붙인다. slug 조각은 가독용 접두사로만 남는다 | 코드 확인 |
| R-03 | `+`, `#`가 제목에 있을 때 | 각각 `plus`, `sharp`로 풀어 "C++"/"C#"/"C"가 서로 다른 키가 된다 | 코드 확인 |
| R-04 | `candidates`/`store`의 중복 판정 | URL(끝 `/` 제거) 일치, (company,title) 쌍 일치, 또는 `make_key` 결과가 기존 키와 일치하면 `already_seen`. 그 다음에야 트래커 쌍 일치는 `already_applied`, 배치 내 반복은 `repeated_in_batch` | 코드 확인 |
| R-05 | 입력 job이 객체가 아니거나 title/url이 비었을 때 | `candidates`는 `invalid[]`에 모으고 계속한다. `store`(strict)는 오류로 종료한다 | 코드 확인 |
| R-06 | `store` | 항목에 `first_seen, posted_date, deadline, fit, status, portal, source`가 모두 있어야 하고 값 범위가 맞아야 한다. 키가 이미 있으면 건너뛴다. 추가된 키가 있을 때만 파일을 쓴다 | 코드 확인 |
| R-07 | 상태 파일이 있어도 `seen`이 없는 평평한 dict | `load_state`가 그대로 읽는다. 어떤 값이 객체가 아니면 종료한다 | 코드 확인 |
| R-08 | `rank_state`가 같은 파일을 쓸 때 | 필드는 추가만 하고 구조를 바꾸지 않는다. 스크래퍼 중복 판정이 계속 동작해야 하기 때문이다(상세 R은 `07-batch-ranking.md`) | 코드 확인 |
| R-09 | `job_key.py --audit` | 비정규 키(`malformed`), 3부 키(`legacy_three_part`), URL 중복, 현재 규칙과 다른 키 수를 보고. `malformed` 또는 URL 중복이 있으면 exit 1. `--migrate`는 백업 후 현재 규칙으로 이름을 바꾸되 이미 있는 키는 덮어쓰지 않고 충돌로 보고한다 | 코드 확인 |

- 불변식: 한 공고는 키 하나로만 존재한다. 키는 파일명에 안전한 문자만 쓴다.
- 미결정: 없음.
- 확인 한계: 테스트(`tests/`)는 열지 않았다. `--migrate`는 읽기만 했고 실행하지 않았다.

### 1.5 필수 코드 참조 [필수]
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `tools/job_key.py:65-97` 상수, `_LATIN_FOLD` | 길이 상한, hash 길이, Latin 접기 표(ø→o, æ→ae, ß→ss, ł→l 등. å는 일부러 제외) | R-01, R-02 |
| C-02 | `tools/job_key.py:100-111` `slugify` | NFKD → 접기 → ASCII → `+`/`#` 치환 → 비영숫자는 `-` | R-01, R-03 |
| C-03 | `tools/job_key.py:114-147` `_lost_letters`, `_cap` | 글자 손실 판정, 자르기+hash | R-01, R-02 |
| C-04 | `tools/job_key.py:150-191` `make_key` | 전체 키 조립과 비 Latin 대체 규칙 | R-01~R-03 |
| C-05 | `tools/scrape_state.py:31-91` `identity`, `select` | 중복 판정 순서와 카운트 | R-04, R-05 |
| C-06 | `tools/scrape_state.py:127-148` `store` 본문 | 필수 필드·enum 검사, 키 충돌 건너뜀, 쓰기 조건 | R-06 |
| C-07 | `tools/rank_state.py:84-111` `load_state`, `save_state` | 읽기 형식과 원자적 교체 | R-07 |
| C-08 | `tools/rank_state.py:143-171` `norm`, `tracker_pairs` | 정규화와 트래커 쌍 | R-04 |
| C-09 | `tools/job_key.py:200-216`, `323-358` | `is_canonical`, 레거시 형태, audit 출력과 exit code | R-09 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출(실행하지 않음).

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 같은 120자 제목을 두 번 `make_key` | 두 번 모두 같은 키. 제목 부분이 잘렸고 끝에 6자 hash가 있다 |
| T-02 | R-03 | 회사 "Acme", 제목 "C++ Developer" / "C Developer" / "C# Developer" | `acme_cplusplus-developer`, `acme_c-developer`, `acme_csharp-developer`로 서로 다르다(`make_key`를 실행해 확인) |
| T-03 | R-02 | 회사 "Acme", 제목 "Программист 1С", URL `https://x.com/jobs/1234567/` | `acme_1-1234567`(slug 조각 `1`에 숫자 id가 붙어 다른 러시아어 제목과 구분된다. `make_key`를 실행해 확인) |
| T-04 | R-04 | URL이 같고 회사 표기만 다른 두 번째 hit | `already_seen`으로 집계, `selected`에는 없다 |
| T-05 | R-04 | 트래커에 (acme, ml engineer)가 있고 `seen`에는 없다 | `already_applied`로 집계 |
| T-06 | R-06 | `store` 입력에 `fit: "great"` | 오류 종료. 파일은 바뀌지 않는다 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@98dbac6) | 확인 방법·한계 |
|---|---|---|
| R-01 | C-01, C-03, C-04 | 코드 직독. 해시 입력은 slug 전체 |
| R-02 | C-03, C-04 | `job_key.py:153-162`(회사), `:164-190`(제목) |
| R-03 | `tools/job_key.py:109-110` | 코드 직독 |
| R-04 | C-05, `tools/scrape_state.py:80-86` | `select`의 if/elif 순서가 판정 우선순위 |
| R-05 | `tools/scrape_state.py:69-78` | `strict=args.command == "store"`는 `:122` |
| R-06 | C-06 | 코드 직독 |
| R-07 | `tools/rank_state.py:84-98` | 코드 직독 |
| R-08 | `.claude/commands/rank.md:216` (Important Rules 7) | 지시문 직독. 추가 전용은 `rank_state.py:apply`에서도 확인(`07-batch-ranking.md`) |
| R-09 | C-09, `tools/job_key.py:277-320` `migrate` | 코드 직독. 실행하지 않음 |
| T-01~T-06 | 각 R-ID 근거 | 구현에서 도출, 미실행 |

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검 (작성자가 근거 줄을 다시 열거나 함수를 실행해 주장과 대조. 독립 검토자 서브에이전트는 돌리지 않았다)
- 대조한 R-ID: R-01~R-03(`make_key`를 직접 실행해 T-01~T-03 확인), R-06(scrape_state.py:132 열람), R-08(rank.md:216 열람). 불일치 없음(문서 줄 번호 1건과 키 사례 1건은 대조 중 고쳤다)
- 대조하지 않은 R-ID: R-04, R-05, R-07, R-09(코드를 읽었으나 줄을 다시 열지 않음)
- 재구현: 미수행
