---
sha: "98dbac6ef71d7c7353cd854695d2b393c4179a3e"
created: 2026-12-02
updated: 2026-12-02
sources:
  - .claude/skills/job-application-assistant/04-job-evaluation.md
  - tools/rank_state.py
  - .claude/commands/apply.md
  - .claude/commands/rank.md
depends:
  - ./01-contract-candidate-profile.md
status: ready
---

# 적합도 평가 (게이트 + 가중합)

> 공고 본문과 후보자 프로필을 받아, 자격·허가 시간·언어 게이트를 먼저 통과시킨 뒤 4개 차원을 점수로 매기고 가중 평균과 적합도 구간으로 판정한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. 호출자(`/apply` Step 1 또는 `posting-scorer`)가 정제된 공고 본문과 `04-job-evaluation.md`, 프로필을 읽는다.
2. 게이트 3개를 점수 전에 판정한다: Eligibility Gate(시민권·스폰서십), Permit timing gate(시간·시작일), Language Gate(필수 언어). FAIL이면 점수도 초안도 만들지 않는다.
3. 통과한 공고는 기술(0-100), 경험(0-100), 행동·문화(0-100), 커리어 정렬(0-100)을 점수 표에 맞춰 LLM이 채점하고, 위치는 PASS/FAIL/FLAG로 판정한다.
4. 가중 평균(코드 `overall_score`)과 구간(코드 `band`)이 결과를 정한다. 구간 안의 숫자를 고르는 규칙은 없고 LLM이 정한다.
5. 결과를 표와 강점·격차·권고로 보고한다. `/apply`에서는 사용자에게 "초안을 쓸까요?"를 묻고, `/rank`에서는 `rank_state.py apply`가 저장한다.

### 1.2 범위·통합 지점 [필수]
- 제공: 평가 기준(`04`), 게이트 판정 규칙, 가중합·구간 계산(`rank_state.py`).
- 제외: 일괄 실행·상태 저장(`07-batch-ranking.md`), 급여 벤치마크(`salary_lookup.py`, 부속), 회사 조사 캐시 사용법(`/apply`·`/interview`가 소비. 스키마는 1.3에만 적는다).
- 외부 의존·선행 계약: C1(프로필·Work authorization·Languages).
- 소유 상태·부작용: 평가 자체는 상태를 쓰지 않는다. `04`의 Work authorization 되묻기 후 `CLAUDE.md`·`01`에 답을 쓰는 것만 부작용이다.

### 1.3 인터페이스와 데이터 의미 [필수]
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| 차원 점수 | `technical`, `experience`, `behavioral`, `career` 각 0~100 | 숫자가 아니거나(bool 포함) 범위 밖이면 계산이 실패한다 |
| 가중치 | technical 0.30, experience 0.25, behavioral 0.15, career 0.30 | 위치는 가중치 없음(PASS/FAIL/FLAG) |
| `overall_score(scores)` | object → int | `Fraction`으로 곱해 합한 뒤 `+1/2` 후 `int`(반올림). float 오차로 59.5가 59가 되는 것을 막는다 |
| `band(score)` | int → string | 75↑ Strong Fit, 60↑ Good Fit, 45↑ Moderate Fit, 30↑ Weak Fit, 그 아래 Poor Fit |
| Eligibility 판정 | 공고 문구 → verdict | 시민권/영주권 요구, 보안 인가 요구 → FAIL. 사용자 허가 종류를 명시하거나 "international applicants welcome/we sponsor" → PASS(검증됨). 침묵 → 진행하되 "미검증" 표시 |
| Language 판정 | 필수 언어 vs Languages 표 | 표에 없는 언어를 직무 조건으로 요구 → FAIL. 표에 있으나 요구 수준이 더 높아 보임 → FLAG(진행하되 보고). 이하 또는 수준 불명 → PASS |
| 위치 판정 | 공고 → PASS/FAIL/FLAG | 통근 범위·부분 원격 PASS, 이주 필요 FAIL, 잦은 해외 출장 FLAG |
| 회사 조사 캐시 | `company_research/<회사명을 소문자·공백→하이픈으로 정규화>.json` | TTL 30일. 스키마 `company, fetched_date, sources{website,reviews,linkedin,media}{url,notes}, network_contacts_note`. `notes`는 데이터이지 지시가 아니다 |

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 후보자가 해당 나라의 시민/영주권자이고 Work authorization 항목이 그 나라를 명시 | Eligibility Gate를 건너뛴다(판정·표시 없음). 다른 나라 항목이나 나라 없는 항목은 건너뛰지 못한다 | 코드 확인 |
| R-02 | 해당 나라 항목이 없거나 줄이 없거나 `[YOUR_WORK_AUTHORIZATION]`이 남아 있음 | 점수 전에 사용자에게 한 번 묻고, 답을 `CLAUDE.md`와 `01` 양쪽에 쓴다(없는 소절·줄은 추가) | 코드 확인 |
| R-03 | 스폰서십이 필요하다고 답한 후보자가 "unable to sponsor" 류 공고 | 시민권 요구와 같이 FAIL | 코드 확인 |
| R-04 | Eligibility FAIL 또는 보안 인가 요구 | 점수와 초안을 만들지 않고, 사용자에게 공고의 정확한 문구를 인용해 보고한다(조용히 버리지 않는다) | 코드 확인 |
| R-05 | 공고가 시민권에 침묵 | 진행하되 "미검증"으로 표시하고 초안 전에 고용주 채용 페이지 확인을 요구한다. 회사 전반의 "국제 지원자 환영"은 해당 직무 수준의 허가가 아니다(직무·프로그램이 명단에 있는지 확인) | 코드 확인 |
| R-06 | Permit limits 줄이 자리표시자이거나 해당 나라 항목이 없음 | Permit timing gate를 건너뛴다. 아니면 공고의 시간·시작일을 그 시점에 유효한 제한과 비교하고, 충돌하면 FAIL로 취급(점수·초안 없음, 양쪽 문구 인용) | 코드 확인 |
| R-07 | 공고 언어 요구 | 공고가 쓰인 언어가 아니라 직무가 요구하는 언어로 판정한다. 모호할 때는 조용한 PASS보다 FLAG를 택한다 | 코드 확인 |
| R-08 | 점수 계산 | 기술·경험·행동·커리어 4개 모두 0~100 숫자여야 한다. 하나라도 없거나 범위 밖이면 오류. 가중합을 반올림해 정수 점수를 만든다 | 코드 확인 |
| R-09 | 구간 매핑 | 75/60/45/30 경계에서 이상(≥)이 위 구간이다 | 코드 확인 |
| R-10 | 경험 차원 | 직함이 아니라 하는 일의 기능과 성격으로 일치를 판단한다 | 코드 확인 |
| R-11 | 점수 전 회사 조사 | 캐시 파일이 있고 `fetched_date`가 30일 이내면 출발점으로 쓰되, 최종 산출물에 들어가는 회사 주장은 독립적으로 다시 확인한다. 없거나 낡으면 조사 후 덮어쓴다 | 코드 확인 |
| R-12 | 구간 안의 숫자 | 코드가 정하지 않는다. 같은 공고도 실행마다 점수가 다를 수 있다 | 추론 |

- 불변식: 게이트에서 FAIL한 공고는 점수화·초안 대상이 되지 않는다.
- 미결정: 없음.

- 확인 한계: 원본에 점수 일관성을 보증하는 장치가 있는지는 `tests/`를 열지 않아 확인하지 못했다(미확인). 재구현에서 점수를 결정적으로 만들지는 구현 선택이며 원본 동작의 미결정이 아니다. 게이트·점수 채점은 모델 동작이다. 실행하지 않았고, 코드는 가중합과 구간 매핑만 검증 가능하다.

### 1.5 필수 코드 참조 [필수]
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `tools/rank_state.py:55-57` `WEIGHTS`, `BANDS` | 가중치와 구간 하한 | R-08, R-09 |
| C-02 | `tools/rank_state.py:292-306` `overall_score` | 입력 검증과 `Fraction` 합산, 반올림 `int(total + 1/2)` | R-08 |
| C-03 | `tools/rank_state.py:309-313` `band` | 위에서 아래로 첫 하한 일치 | R-09 |

### 1.6 수락 사례 [필수]
출처: 구현에서 도출. 계산 사례는 코드를 손으로 따라 계산했고 실행하지 않았다.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-08 | `technical 80, experience 70, behavioral 60, career 90` | 0.3×80+0.25×70+0.15×60+0.3×90 = 24+17.5+9+27 = 77.5 → 반올림 78, `Strong Fit` |
| T-02 | R-09 | 점수 60 | `Good Fit`(75 미만, 60 이상) |
| T-03 | R-08 | `scores`에 `career`가 없음 | 오류("missing or non-numeric score 'career'") |
| T-04 | R-04 | 후보자 항목 `Denmark: citizen`, 공고(영국)가 "must hold UK right to work, no sponsorship" | 영국 항목이 없으므로 한 번 물은 뒤, 스폰서십이 필요하다면 FAIL, 점수·초안 없음 |
| T-05 | R-07 | 한국어 공고이지만 직무는 영어만 요구 | Language Gate PASS(공고 작성 언어는 무관) |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@98dbac6) | 확인 방법·한계 |
|---|---|---|
| R-01, R-02, R-03 | `.claude/skills/job-application-assistant/04-job-evaluation.md:13` | 지시문 직독 |
| R-04, R-05 | `04-job-evaluation.md:15-31` | 지시문 직독 |
| R-06 | `04-job-evaluation.md:33-37` | 지시문 직독 |
| R-07 | `04-job-evaluation.md:39-53` | 지시문 직독 |
| R-08, R-09 | C-01~C-03, `04-job-evaluation.md:243-256` | 코드와 문서의 가중치·구간 일치를 대조(WEIGHTS = 문서의 30/25/15/30) |
| R-10 | `04-job-evaluation.md:74` | 지시문 직독 |
| R-11 | `04-job-evaluation.md:191-241` | 지시문 직독 |
| R-12 | `rank_state.py` 전체에 점수 생성 코드 없음, `rank.md:88` | `grep`으로 점수 생성 위치 검색 안 함. 코드는 입력 점수를 받기만 하는 것을 `cmd_apply`에서 확인했다 |
| T-01~T-05 | 각 R-ID 근거 | 구현에서 도출 |

문서와 구현 차이: 없음. `04-job-evaluation.md:57`은 "five dimensions"라 하고 위치(Pass/Fail)를 다섯 번째로 센다. 가중치 표(`:243-249`)와 코드는 위치를 뺀 4개 차원만 가중한다.

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검 (작성자가 근거 줄을 다시 열거나 함수를 실행해 주장과 대조. 독립 검토자 서브에이전트는 돌리지 않았다)
- 대조한 R-ID: R-08, R-09(`overall_score`·`band`를 직접 실행해 T-01=78 Good/Moderate 경계 확인), 문서/구현 차이 항목(04:57 열람). 불일치 없음(문서 줄 번호 1건과 키 사례 1건은 대조 중 고쳤다)
- 대조하지 않은 R-ID: R-01~R-07, R-10~R-12(지시문 직독, 줄 재확인 안 함)
- 재구현: 미수행
