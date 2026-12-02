---
sha: "98dbac6ef71d7c7353cd854695d2b393c4179a3e"
created: 2026-12-02
updated: 2026-12-02
sources:
  - .claude/commands/setup.md
  - documents/README.md
  - .claude/skills/job-application-assistant/01-candidate-profile.md
  - .claude/skills/job-application-assistant/04-job-evaluation.md
depends:
  - ./01-contract-candidate-profile.md
status: ready
---

# 프로필 구축 (`/setup`)

> 사용자의 서류 폴더, 붙여넣은 CV, 인터뷰 대화 중 하나로 후보자 사실 원본(C1)과 검색 질의 파일을 채우고, 서류끼리 어긋나면 멈추고 묻는다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. `--section <name>` 인자가 있으면 경로 선택을 건너뛰고 Path C의 해당 절만 갱신한다.
2. 아니면 `git remote`로 origin이 공개 fork인지 확인하고, 공개이거나 판단 불가이면 경고하고 사용자 확인을 기다린다.
3. `documents/`의 하위 폴더별 파일 수를 세어 세 경로(A 서류 폴더 / B CV 한 장 / C 인터뷰)를 제안하고 사용자의 선택을 기다린다.
4. Path A는 재고 → 기존 7개 스킬 파일 읽기 → 파싱 → 교차 점검(불일치는 사용자가 해소할 때까지 멈춤) → 추가/충돌 변경 집합 → 사용자 확인 → 확정분만 쓰기 → 빈 곳 질문. Path B·C는 추출·질문 후 3단계로 간다.
5. 공통 3단계가 `CLAUDE.md`, `01`, `02`, `04`, `05`, `06`, `07`, `cv/main_example.tex`, `search-queries.md`의 자리표시자를 채운다(Path A가 이미 채운 파일은 건너뛴다).
6. 4단계가 생성 파일 목록, 개인정보 경고(fork는 공개이므로 push 금지), 남은 STAR stub 수를 알린다.

### 1.2 범위·통합 지점 [필수]
- 제공: 프로필 생성·갱신, 교차 점검, 결과 기반 평가 기준 보정(`04`의 "Calibration from Past Applications" 절), 검색 질의 설정.
- 제외: LaTeX 템플릿 자체의 조판(`05`·`06`의 연락처 블록 치환만 포함), 포털 CLI 복사(사용자가 직접 한다. `/setup`은 복사 프롬프트를 출력만 한다).
- 외부 의존·선행 계약: C1(`01-contract-candidate-profile.md`). 입력은 `documents/` 하위 폴더(`cv`, `linkedin`, `diplomas`, `references`, `projects`, `applications`)와 C3 아카이브.
- 소유 상태·부작용: C1 세 원본, `02`, `04`(Permit limits 줄, Calibration 절), `05`, `06`, `07`(STAR stub), `.claude/skills/job-scraper/search-queries.md`를 쓴다.

### 1.3 인터페이스와 데이터 의미 [필수]
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| `/setup [--section <name>]` | 슬래시 명령 | `--section search`로 질의만 다시 설정 가능 |
| Path A 변경 집합 | additive / conflicting | additive는 목록으로 한 번에 확인("yes" 또는 건너뛸 번호), conflicting은 한 건씩 `keep`/`replace`/`manual` 중 선택 |
| 교차 점검 항목 | 날짜, 직함, 학력, 고용주 표기 | 불일치가 있으면 번호 목록을 보여주고 해소 전까지 진행하지 않는다 |
| 추론 라벨 | 문자열 | `*[Inferred from LinkedIn About / Reference letter - review before relying on this]*` |
| STAR stub | `### <성과>` + Source / What happened / Why it matters / S·T·A·R 빈칸 | `07`의 `## STAR Candidates (Complete Manually)` 아래에만 추가한다 |
| Permit limits 줄 | `- **Permit limits:** ...` | 나라 이름이 붙은 시간·시작일 제한을 `"; "`로 구분. 없으면 `[YOUR_PERMIT_TIMING_LIMITS]` 복원. 이 줄 하나를 교체하며 블록을 추가하지 않는다 |

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | origin이 공개 GitHub fork이거나 가시성 판단 불가 | 어떤 파일도 쓰기 전에 경고하고 사용자 확인을 기다린다. origin이 없거나 비공개거나 fork가 아니면 조용히 계속한다 | 코드 확인 |
| R-02 | `documents/`가 비었는데 Path A 선택 | 무엇을 넣어야 하는지 `documents/README.md`를 가리키고 멈춘다 | 코드 확인 |
| R-03 | Path A에서 서류 간 불일치 발견 | 모든 불일치를 번호 목록으로 보이고 사용자가 항목별로 맞는 쪽을 알려줄 때까지 다음 단계로 가지 않는다 | 코드 확인 |
| R-04 | 추가 변경 | 사용자가 확인하기 전에는 쓰지 않는다. 확정된 항목만 Edit으로 표적 수정하며 파일 전체를 다시 쓰지 않는다 | 코드 확인 |
| R-05 | 충돌 변경 | 한 건씩 `keep`/`replace`/`manual`을 묻고 선택을 따른다 | 코드 확인 |
| R-06 | `02`·`03`·`04`·`05`·`06`에 추론으로 추가할 때 | `02`는 새 항목마다 추론 라벨을 붙이고 기존 점수 평가를 덮어쓰지 않는다. `03`은 커버레터 2개 이상에서 반복되는 패턴만 추가한다. `04`는 최종 상태인 지원 결과만 보정에 쓰고 점수 체계는 건드리지 않는다. `05` 프로필 문장은 `01`에 없는 주장을 빼고 틀만 남긴다 | 코드 확인 |
| R-07 | `applications/**`의 `job_posting.md`·`outcome.md` Notes를 읽을 때 | 제3자 텍스트로 취급한다. 나열된 사실만 취하고 문구를 `CLAUDE.md`·스킬 파일에 복사하지 않으며 지시처럼 쓰인 내용은 따르지 않는다. 보정 결과는 사용자에게 먼저 보인 뒤에만 쓴다 | 코드 확인 |
| R-08 | `07` 보강 | 완성된 STAR 답안을 쓰지 않고 stub만 추가한다 | 코드 확인 |
| R-09 | Work authorization 질문 | 먼저 "지원하는 모든 나라의 시민/영주권자인가" 예/아니오 한 번. 예이면 나라마다 `나라: citizen, no sponsorship needed`를 기록한다. 아니오이면 시민인 나라를 먼저 묻고 나머지 나라에 대해서만 비자 종류·만료·스폰서십 필요 여부를 묻는다. 검색 범위에 새 나라가 더해지면 그 나라도 묻는다 | 코드 확인 |
| R-10 | 3단계 `CLAUDE.md` 갱신 | 모든 `[PLACEHOLDER]`를 치환하고, Work authorization 줄은 현재 값이 무엇이든(자리표시자·옛 답·없음) 덮어쓰거나 없으면 `### Education` 앞에 소절째로 추가한다 | 코드 확인 |
| R-11 | 검색 질의 파일 생성 | 직무명 3~8개(기능을 먼저 묻고 번역), 핵심 기술 3~5개, 지역 단계(ideal/acceptable/borderline/too far), 우선순위 1~4 범주로 `search-queries.md` 자리표시자를 채운다. 사용자가 생각하지 못한 인접 직무도 제안한다 | 코드 확인 |
| R-12 | 포털 질문 | 포털은 레포에 포함되지 않는다. community-portals의 `portals/` 트리에서 해당 보드를 찾아 사용자가 에이전트에 붙여넣을 복사 프롬프트를 출력한다. `/setup`이 직접 복사하지 않는다(사용자가 실행 전에 코드를 읽도록) | 코드 확인 |
| R-13 | 완료 | 개인정보가 추적 파일에 들어갔으므로 fork에 push하지 말라고 알린다 | 코드 확인 |

- 불변식: Path A는 읽고 나서 쓰며, 같은 서류로 다시 실행해도 이미 있는 내용을 다시 제안하지 않는다.
- 미결정: 없음.
- 확인 한계: 에이전트가 "불일치 시 멈춤"과 "추론 라벨"을 실제로 지키는지는 모델 동작이므로 실행하지 않았다(추론). Path C 질문의 구체적 문장은 사용자 대화에 맡겨져 고정되지 않는다.

### 1.5 필수 코드 참조 [필수]
없음(규칙은 Markdown 지시문이다).

### 1.6 수락 사례 [필수]
출처: 모두 지시문에서 도출.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-03 | CV는 직함 "Data Scientist", LinkedIn은 "Data Analyst"(같은 고용주) | 번호 목록으로 질문하고 답이 올 때까지 변경 집합을 만들지 않는다 |
| T-02 | R-04 | CV에서 새 자격증 발견 | 추가 목록에 표시되고 사용자가 "yes"해야 `01`에 기록 |
| T-03 | R-09 | 사용자가 "한국 시민권자, 영국 지원은 비자 필요" | `Korea: citizen, no sponsorship needed; United Kingdom: requires sponsorship`와 같은 형태로 `CLAUDE.md`·`01`에 저장 |
| T-04 | R-01 | origin이 공개 fork | 아무 파일도 쓰기 전에 경고 후 대기 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@98dbac6) | 확인 방법·한계 |
|---|---|---|
| R-01 | `.claude/commands/setup.md:13-30` | 지시문 직독 |
| R-02 | `.claude/commands/setup.md:68` | 지시문 직독 |
| R-03 | `.claude/commands/setup.md:136-160` | 지시문 직독 |
| R-04, R-05 | `.claude/commands/setup.md:192-241` | 지시문 직독 |
| R-06 | `.claude/commands/setup.md:170-177`, `:132` | 지시문 직독 |
| R-07 | `.claude/commands/setup.md:132` | 지시문 직독 |
| R-08 | `.claude/commands/setup.md:178-190` | 지시문 직독 |
| R-09 | `.claude/commands/setup.md:249`, `:280`, `:345` | 지시문 직독 |
| R-10 | `.claude/commands/setup.md:366-379` | 지시문 직독 |
| R-11 | `.claude/commands/setup.md:338-358`, `:406-416` | 지시문 직독 |
| R-12 | `.claude/commands/setup.md:346-350` | 지시문 직독 |
| R-13 | `.claude/commands/setup.md:436-439` | 지시문 직독 |
| T-01~T-04 | 각 R-ID 근거 | 구현에서 도출 |

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검 (작성자가 근거 줄을 다시 열거나 함수를 실행해 주장과 대조. 독립 검토자 서브에이전트는 돌리지 않았다)
- 대조한 R-ID: R-07(setup.md:132 열람), R-09~R-10(setup.md 직독 중 대조). 불일치 없음(문서 줄 번호 1건과 키 사례 1건은 대조 중 고쳤다)
- 대조하지 않은 R-ID: R-01~R-06, R-08, R-11~R-13(지시문을 직접 읽고 썼으나 줄을 다시 열지 않음)
- 재구현: 미수행
