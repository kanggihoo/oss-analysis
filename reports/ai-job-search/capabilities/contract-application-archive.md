---
sha: "98dbac6ef71d7c7353cd854695d2b393c4179a3e"
created: 2026-12-02
updated: 2026-12-02
sources:
  - documents/README.md
  - .claude/commands/outcome.md
  - .claude/commands/apply.md
  - .claude/commands/interview.md
  - tools/report_data.py
depends: []
status: ready
---

# 공유 계약 C3. 지원 이력(tracker)과 지원서 아카이브

> `job_search_tracker.csv`의 열과 status 어휘, `documents/applications/<company>_<role>/` 폴더 이름 규칙과 파일 구성, 그리고 두 곳을 읽고 쓰는 기능들이 지켜야 하는 불변 규칙을 정의한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. `/apply`가 초안을 끝내면 tracker에 `drafted` 행을 쓰고, 정제된 공고 원문을 아카이브 폴더의 `job_posting.md`로 보관한다.
2. 사용자가 지원하면 `/outcome`이 행의 `status`를 `applied`로 올리고 `date`를 실제 제출일로 바꾸며, 제출본 CV·커버레터를 `cv_draft.*`·`cover_letter.*`로 복사하고 `outcome.md`를 만든다.
3. 이후 면접·결과·무응답을 `/outcome`이 같은 행과 `outcome.md`에 덧붙인다. `/interview`는 이 폴더를 읽어 단계별 준비 문서를 쓴다.
4. 결과가 3건 이상 쌓이면 `/setup`(Path A)이 `outcome.md`와 `job_posting.md`에서 평가 기준 보정과 STAR 후보를 뽑는다.

### 1.2 범위·통합 지점 [필수]
- 제공: tracker 열·status 어휘, 폴더 이름 규칙, `outcome.md` 형식, 파일별 쓰기 주체와 덮어쓰기 규칙.
- 제외: 대시보드 집계(`report_data.py`의 통계, 행 12)와 `/notion-sync`·`/gmail-sync`는 이 계약을 읽는 부속 기능이라 스펙 범위 밖이다.
- 외부 의존: 없음(전부 로컬 파일. `documents/applications/**`는 gitignore된 개인 데이터).
- 소유 상태·부작용: `job_search_tracker.csv`(쓰기 주체 `/apply` 6b, `/outcome`), 아카이브 폴더(쓰기 주체 `/apply` 6b, `/outcome` 3단계, `/interview` 준비 파일, `/outcome` 후속 메일).

### 1.3 인터페이스와 데이터 의미 [필수]
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| tracker 헤더 | CSV, 14열 | `date,company,sector,role,role_type,channel,status,contact_person,fit_rating,notes,cv_file,cover_letter_file,source,deadline`. 헤더가 `,deadline`로 안 끝나면 헤더 줄에만 `,deadline`을 덧붙인다 |
| tracker `status` | enum | `drafted, applied, interview, offer, hired, rejected, no_response, offer_declined, withdrawn`. 끝 5개(`hired, rejected, no_response, offer_declined, withdrawn`)는 final, 나머지는 open. 공백 표기 `no response`·`offer declined`는 읽을 때만 허용하고 쓰지 않는다 |
| `fit_rating` | 0~100 숫자 | `XX/100`이나 등급 단어를 쓰지 않는다. `/upskill`이 산술에 쓴다 |
| `notes` | string | 쉼표·큰따옴표·줄바꿈을 넣지 않는다(CSV가 밀린다). 날짜 있는 항목은 "마지막 접촉일"로 읽힌다. `redrafted` 표식은 날짜 없이 쓴다 |
| `deadline` | `YYYY-MM-DD` 또는 빈 값 | 공고가 밝힌 마감일만. 추정 금지 |
| `folder_name(company, role)` | string × 2 → string | NFC → 소문자 → 공백을 `_` → 글자·숫자·`_` 외 제거 → 연속 `_` 하나로 → 양끝 `_` 제거. 빈 결과면 파일을 만들지 않고 사용자에게 다시 묻는다 |
| 아카이브 폴더 | `documents/applications/<folder_name>/` | 파일: `job_posting.md`, `cv_draft.<ext>`, `cover_letter.<ext>`, `outcome.md`. 추가 파일 `interview_prep_<stage>.md`, `followup_YYYY-MM-DD.md`는 `/setup`이 읽지 않는다 |
| `outcome.md` | Markdown | `**Status:**` (`in_progress | hired | offer_declined | rejected | no_response | interview_only`), `**Date resolved:**`, `## Interview stages reached` 체크리스트(5단계), `## Notes`. tracker `status`와는 다른 enum이다 |

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 회사·직무로 폴더 이름을 만들 때 | 모든 기능이 같은 `folder_name` 규칙을 쓴다. `/`나 경로 문자가 있어도 한 경로 요소가 된다. 파생 이름이 비면 파일을 만들지 않는다 | 코드 확인 |
| R-02 | `/apply`가 tracker에 쓸 때 | 회사+직무가 대소문자 무시로 일치하는 행 중 open이 있으면 갱신, 없거나 전부 final이면 새 행 추가. 새 행은 `status=drafted`, `date`=오늘 | 코드 확인 |
| R-03 | open 행을 갱신할 때 | `cv_file, cover_letter_file, fit_rating, source`를 갱신하고, 이번 실행이 마감일을 못 찾았으면 기존 `deadline`은 둔다. `status`는 올리지 않는다. `date`는 `drafted`일 때만 오늘로 바꾼다. `notes`에 날짜 없는 `redrafted`를 덧붙인다 | 코드 확인 |
| R-04 | `/outcome`이 행을 `drafted`에서 다른 상태로 올릴 때 | `date`를 실제 제출일로 덮어쓴다. `status`와 `notes`만 바꾸고 다른 열은 그대로 둔다 | 코드 확인 |
| R-05 | 아카이브에 `cv_draft.*`·`cover_letter.*`·`job_posting.md`가 이미 있을 때 | 덮어쓰지 않는다. 보관본이 실제 제출본이다 | 코드 확인 |
| R-06 | `/outcome`이 제출본을 찾을 때 | tracker의 `cv_file`·`cover_letter_file`, 비었으면 `cv/main_<company>_<role>.*`, `cover_letters/cover_<company>_<role>.*`만 본다. 회사 이름만으로 glob을 넓히지 않는다. 못 찾으면 건너뛰고 사유를 말한다 | 코드 확인 |
| R-07 | 공고 원문을 아카이브할 때 | `posting_guard`가 정제한 텍스트와 `## posting_guard` 절(판정 줄과 건수만, 발췌 없음). 원문을 기억으로 재구성하지 않는다. 구할 수 없으면 "unavailable" stub | 코드 확인 |
| R-08 | `outcome.md`를 갱신할 때 | 단계 체크박스에 날짜를 붙여 체크하고 `## Notes`에는 날짜 있는 항목을 덧붙인다. 같은 호출을 되풀이해도 중복되지 않는다. `Status`는 resolution 때만 `in_progress`에서 바뀐다 | 코드 확인 |
| R-09 | 행 상태가 final일 때 | `/outcome`의 후속·stale 후보와 `/interview` 후보에서 빠진다. `drafted`는 open이지만 후속 대상은 아니다(보낸 적이 없으므로) | 코드 확인 |

- 불변식: 아카이브 폴더 이름은 모든 읽기·쓰기에서 같은 규칙으로 파생된다. tracker는 행을 재정렬·재구성하지 않는다.
- 미결정: 없음.
- 확인 한계: `/gmail-sync`·`/notion-sync`가 같은 열을 쓰는 방식은 읽지 않았다. 실제 CSV 파일(사용자 데이터)은 레포에 없다.

### 1.5 필수 코드 참조 [필수]
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `tools/report_data.py:33-39` `folder_name` | 폴더 이름 파생 알고리즘 전체 | R-01 |

### 1.6 수락 사례 [필수]
출처: 지시문과 코드에서 도출(미실행).

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 회사 "Novo Nordisk A/S", 직무 "ML Engineer" | `novo_nordisk_as_ml_engineer` (README는 회사 부분 예시로 `novo_nordisk_as`) |
| T-02 | R-02 | 같은 회사·직무의 `rejected` 행만 있는 상태에서 `/apply` | 기존 행을 건드리지 않고 새 `drafted` 행 추가 |
| T-03 | R-04 | `drafted` 행(`date`=초안 작성일)에 사용자가 "어제 제출했다" | `status=applied`, `date`=어제. 다른 열 불변 |
| T-04 | R-05 | 아카이브에 `cover_letter.tex`가 있는데 새 초안이 만들어짐 | 보관본 유지 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@98dbac6) | 확인 방법·한계 |
|---|---|---|
| R-01 | `documents/README.md:138-143`, C-01 | README 규칙과 코드의 일치를 직접 대조. 예시 이름은 회사 부분만 적힌 것으로 읽음 |
| R-02 | `.claude/commands/apply.md:395-401` | 지시문 직독 |
| R-03 | `.claude/commands/apply.md:414` | 지시문 직독 |
| R-04 | `.claude/commands/outcome.md:197-199` | 지시문 직독 |
| R-05 | `.claude/commands/outcome.md:166`, `:238`; `.claude/commands/apply.md:417` | 지시문 직독 |
| R-06 | `.claude/commands/outcome.md:166`; `.claude/commands/interview.md:30` | 지시문 직독 |
| R-07 | `.claude/commands/apply.md:417`; `.claude/commands/outcome.md:167` | 지시문 직독 |
| R-08 | `.claude/commands/outcome.md:168-189`, `:240-241` | 지시문 직독 |
| R-09 | `.claude/commands/outcome.md:42`, `:52-59` | 지시문 직독 |
| T-01~T-04 | 각 R-ID 근거 | 구현에서 도출 |

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검 (작성자가 근거 줄을 다시 열거나 함수를 실행해 주장과 대조. 독립 검토자 서브에이전트는 돌리지 않았다)
- 대조한 R-ID: R-01(`folder_name`을 손으로 따라 T-01 확인, README:138 열람), R-03(apply.md:414 열람), R-04(outcome.md:199 열람), R-07(apply.md:417 열람). 불일치 없음(문서 줄 번호 1건과 키 사례 1건은 대조 중 고쳤다)
- 대조하지 않은 R-ID: R-02, R-05, R-06, R-08, R-09
- 재구현: 미수행
