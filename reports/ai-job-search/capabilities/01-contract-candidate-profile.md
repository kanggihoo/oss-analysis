---
sha: "98dbac6ef71d7c7353cd854695d2b393c4179a3e"
created: 2026-12-02
updated: 2026-12-02
sources:
  - CLAUDE.md
  - .claude/skills/job-application-assistant/01-candidate-profile.md
  - .claude/commands/apply.md
  - .claude/commands/setup.md
  - .claude/commands/interview.md
  - .claude/skills/job-application-assistant/04-job-evaluation.md
  - .claude/skills/job-application-assistant/08-application-forms.md
depends: []
status: ready
---

# 공유 계약 C1. 후보자 사실 원본 (3종 합집합)

> 평가·작성·검토·면접 준비가 공통으로 "사실의 근거"로 삼는 세 파일(`01-candidate-profile.md`, `cv/main_example.tex`, `CLAUDE.md`의 Candidate Profile 절)의 역할, 합집합 규칙, 새 사실을 되쓰는 규칙을 정의한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. `/setup`이 세 원본을 채운다(자세한 절차는 `02-profile-setup.md`).
2. 평가·초안·검토·면접 준비는 주장마다 세 원본의 합집합에서 근거를 찾는다. 하나라도 지지하면 근거가 있는 것이다.
3. 세 원본끼리 어긋나면 초안 오류가 아니라 "프로필 일관성 경고"로 사용자에게 알린다.
4. 대화 중 사용자가 확인·정정한 새 사실은 같은 턴에 `01-candidate-profile.md`에 되쓴다. 안 쓰면 다음 세션이 근거 없는 주장으로 보고 지운다.

### 1.2 범위·통합 지점 [필수]
- 제공: "무엇이 사실인가"를 판정하는 단일 기준. 소비 기능은 평가(`06-fit-evaluation.md`), 일괄 점수화(`07-batch-ranking.md`), 초안·검토(`08-application-drafting.md`, `10-application-review-verify.md`), 면접 준비(`11-interview-prep.md`), 역량 분석(`12-upskill-and-expand.md`)이다.
- 제외: 행동 성향 파일(`02-behavioral-profile.md`)은 사실 원본이 아니라 문체·태도 보정용이라 이 계약에 넣지 않는다(근거 감사의 세 원본에 없다).
- 외부 의존: 없음. 전부 작업공간 안의 Markdown·LaTeX 파일이다.
- 소유 상태·부작용: 세 파일을 쓰는 주체는 `/setup`, `/expand`(`01`에 추가만), `/apply`·`/interview`의 되쓰기 규칙이다.

### 1.3 인터페이스와 데이터 의미 [필수]
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| `01-candidate-profile.md` | Markdown, 섹션 고정 | `## Identity`(Name, Location, Phone, Email, LinkedIn, GitHub, Status, Constraints) 아래 `### Work authorization`·`### Languages`, 이어서 `## Education`(표), `## Professional Experience`, `## Independent Projects`, `## Technical Skills`, `## Publications`, `## Awards`, `## References`. 미설정 값은 `[YOUR_...]` 자리표시자 |
| `cv/main_example.tex` | LaTeX | 마스터 CV. 근거 감사의 두 번째 원본. 맞춤 CV(`cv/main_<회사>_<직무>`)는 근거가 아니다 |
| `CLAUDE.md` Candidate Profile 절 | Markdown | Identity, Work authorization, Education, Experience, Skills, Behavioral Profile, Deal-breakers 등. 세 번째 원본 |
| Work authorization 줄 | string | `- **Work authorization:** <나라: 상태>; <나라: 상태>`. 항목마다 나라 이름이 있어야 하고, 항목 구분은 `"; "`. `CLAUDE.md`와 `01`에 같은 값을 쓴다 |
| Languages 표 | `Language | Level | Notes` | 직무에 필요한 언어를 정직한 수준과 함께 적는다. 표에 없는 언어는 "선언하지 않은 언어"로 취급된다 |
| 근거 감사 | 주장(날짜·고용주·직함·수치) → 근거 있음/없음 | 세 원본 중 하나라도 지지하면 근거 있음 |

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 초안의 날짜·고용주·직함·수치를 감사할 때 | `01` + `cv/main_example.tex` + `CLAUDE.md` Candidate Profile 절의 합집합이 기준이다. 하나라도 지지하면 근거가 있다. 강조의 재배열은 허용하고, 사실 변경·수치 부풀리기는 허용하지 않는다 | 코드 확인 |
| R-02 | 세 원본끼리 같은 사실에 대해 서로 다르게 말할 때 | 초안 오류(`reason: grounding`)로 처리하지 않고 사용자에게 "프로필 일관성 경고"로 보고한다. 한쪽에 없는 것은 모순이 아니라 부재로 본다 | 코드 확인 |
| R-03 | 사용자가 `01`에 없는 사실(수치·프로젝트 세부·기술·범위 정정)을 확인하거나 알려줄 때 | 같은 턴에 `01-candidate-profile.md`를 갱신한다. 그 사실이 `CLAUDE.md`나 마스터 CV의 기존 진술을 정정하는 것이면 그쪽도 고친다 | 코드 확인 |
| R-04 | 기존 맞춤 CV·커버레터를 참고할 때 | 구조·문구 참고에만 쓰고 주장의 근거로 쓰지 않는다 | 코드 확인 |
| R-05 | Work authorization 값을 기록할 때 | 나라마다 한 항목. "citizen, no sponsorship needed"라도 나라 이름 없는 항목은 "미상"으로 읽혀 다시 묻는다. `CLAUDE.md`·`01` 두 곳에 같은 값을 쓴다 | 코드 확인 |
| R-06 | 면접 준비 중 새 사실이 나올 때 | 준비 문서뿐 아니라 `01`에도 쓴다(`11-interview-prep.md` R-10과 같은 규칙) | 코드 확인 |
| R-07 | 마스터 파일이 템플릿 상태일 때 | 자리표시자 `[YOUR_...]`가 그대로 남아 있고, 평가·초안 규칙은 이를 사실로 쓰지 않는다. 자리표시자를 채우는 것은 `/setup`뿐이다 | 추론 |

- 불변식: 근거 판정은 세 원본의 합집합에 대해 "하나라도"이다. 근거가 합집합에 없으면, 대화에서 말한 사실이어도 다음 세션에서는 지워진다(R-03이 이를 막는 유일한 수단).
- 미결정: 없음.
- 확인 한계: 합집합 규칙을 에이전트가 실제로 지키는지는 모델 동작이라 실행하지 않았다(추론).

### 1.5 필수 코드 참조 [필수]
없음(규칙은 Markdown 지시문이고, 글로 충분히 옮겼다). 지시문 원문 위치는 2.1에 둔다.

### 1.6 수락 사례 [필수]
출처: 모두 구현(지시문)에서 도출.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 초안 bullet의 수치 "40%"가 `01`에는 없고 `CLAUDE.md`에만 있다 | 근거 있음. 수정 대상 아님 |
| T-02 | R-02 | `01`은 직함 "Data Scientist", `CLAUDE.md`는 "Senior Data Scientist" | 초안 수정이 아니라 일관성 경고로 보고 |
| T-03 | R-03 | `/apply` 중 사용자가 "그 프로젝트 사용자는 3천 명"이라 정정 | 같은 턴에 `01`의 해당 줄이 갱신됨. 안 하면 다음 `/apply`가 이 수치를 지움 |
| T-04 | R-05 | 항목이 `citizen, no sponsorship needed`(나라 없음) | Eligibility Gate가 이 항목을 쓰지 않고 사용자에게 다시 묻는다 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@98dbac6 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `.claude/commands/apply.md:119` (Grounding Audit), `:172` (reviewer 3번 항목), `.claude/skills/job-application-assistant/08-application-forms.md:23` | 지시문 직독 |
| R-02 | `.claude/commands/apply.md:172` ("profile-consistency warning"), `:11` | 지시문 직독 |
| R-03 | `.claude/commands/apply.md:7-11` (Standing rule), `.claude/commands/interview.md:113` | 지시문 직독 |
| R-04 | `.claude/commands/apply.md:104` | 지시문 직독 |
| R-05 | `.claude/commands/setup.md:280`, `:369-379`; `.claude/skills/job-application-assistant/04-job-evaluation.md:13`; `01-candidate-profile.md:20-26` | 지시문 직독 |
| R-06 | `.claude/commands/interview.md:113` | 지시문 직독 |
| R-07 | `CLAUDE.md` 자리표시자, `01-candidate-profile.md:10-81` | 템플릿 상태의 파일을 직접 열람. "평가·초안이 자리표시자를 사실로 쓰지 않는다"는 명시 규칙 없이 구조에서 추론 |
| T-01~T-04 | 각 R-ID 근거와 동일 | 구현에서 도출 |

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검 (작성자가 근거 줄을 다시 열거나 함수를 실행해 주장과 대조. 독립 검토자 서브에이전트는 돌리지 않았다)
- 대조한 R-ID: R-01(apply.md:172 열람), R-02, R-03(interview.md:113 열람). 불일치 없음(문서 줄 번호 1건과 키 사례 1건은 대조 중 고쳤다)
- 대조하지 않은 R-ID: R-04, R-05, R-06, R-07(R-07은 추론)
- 재구현: 미수행
