---
sha: "98dbac6ef71d7c7353cd854695d2b393c4179a3e"
created: 2026-10-21
updated: 2026-12-02
---

# Next Session Plan: ai-job-search

- **상위 개요**: [overview.md](./overview.md)

---

## 1. 이번 세션에서 확인한 범위

- [x] README, `CLAUDE.md`, `AGENTS.md`, 명령·스킬·에이전트 구성 파악
- [x] `/apply` 전체 단계(`apply.md`)와 `/rank`, `/scrape` 단계 목록
- [x] `posting_guard`, `job_key`, `scrape_state.select`, `rank_state`(점수·구간), 권한 가드의 구조
- [x] 도구 3개 실행 확인 (`artifacts/ai-job-search/tools-demos/`)
- [x] archify 그림 2개 (산출물·브라우저 검증 통과, 시각 검토 안 함)
- [x] Q1 평가, Q2 글쓰기, Q3 면접 (규칙 문서 읽음, 실행 안 함)
- [x] `98dbac6` 기준 최신화: `overview.md` feature map(14행 + 공유 계약 3개) 재작성, `q1`~`q6` 변경분 반영
- [ ] `10-echo-traps.md`·`tools/report_data.py`·`tools/html_report.py` 상세 동작 및 `tests/test_*.py`(69개) 확인
- [ ] `diagrams/structure.*`·`flow.*`를 `98dbac6` 기준(포털 CLI 외부 분리, `report_data.py`/`html_report.py`, `10-echo-traps.md`)으로 재작성할지 결정

---

## 2. 해결되지 않은 남은 질문 (Unresolved Questions)

- [ ] `/upskill`의 가중 집계식은 코드가 아니라 `SKILL.md` 글이다. 실제 실행에서 지켜지는지는 미확인
- [ ] `/expand`의 방법 B(추론) 항목을 `01`에 넣으면 근거 감사가 사실로 취급한다는 위험 (q6 3-3). 내 도구에 옮길 때 표시 규칙 필요
- [ ] **사용자 관심 순서**: 평가·글쓰기·면접이 우선이고 검색·공고 가져오기는 제외. 아래 질문 중 포털·가드 관련은 우선순위 낮음
- [ ] `/rank`의 `posting-scorer`용 compact rubric이 `04`에서 어떻게 압축되는가 (`rank.md` Step 1~2)
- [ ] `outcome.md` 기록 형식과 `/setup` 보정(Calibration)이 실제로 무엇을 쓰는가
- [ ] `posting_guard`가 못 잡는 우회는 무엇인가 (`INSTRUCTION_PATTERNS`가 영어 위주인지, 한국어·덴마크어 지시문은?)
- [ ] `/scrape` Step 1~2의 포털 CLI 출력 계약(`date` 필드 등)과 CLI 한 개의 `search`·`detail` 흐름
- [ ] `rank_state.cmd_apply`가 점수·veto를 `seen_jobs.json`에 쓰는 규칙과 `cmd_sweep`의 만료 처리
- [ ] 서브에이전트의 "Edit/Write 없음"이 settings 허용 목록과 어떻게 함께 작동하는가
- [ ] `tests/` 실행 (`pytest` 설치가 필요하므로 사용자에게 먼저 묻기)

---

## 3. 기능 스펙 (범위 승인 2026-12-02, 12개 ready)

승인 범위: 공유 계약 `C1`·`C2`·`C3` + 행 `1, 2, 3, 4, 6, 7, 8, 9, 11`. 행 2는 포털 CLI 계약·중복 제거 중심, 행 7·8은 LaTeX/PDF 조판 제외.

| 기능 | 스펙 | 상태 |
|---|---|---|
| `C1`·`C2`·`C3` | [C1](./capabilities/01-contract-candidate-profile.md), [C2](./capabilities/03-contract-job-state.md), [C3](./capabilities/09-contract-application-archive.md) | ready |
| 행 1 프로필 구축 | [profile-setup](./capabilities/02-profile-setup.md) | ready |
| 행 2 공고 검색 | [job-scraping](./capabilities/04-job-scraping.md) | ready |
| 행 3 포털 추가 | [add-portal](./capabilities/05-add-portal.md) | ready |
| 행 4 일괄 점수화 | [batch-ranking](./capabilities/07-batch-ranking.md) | ready |
| 행 6 적합도 평가 | [fit-evaluation](./capabilities/06-fit-evaluation.md) | ready |
| 행 7 지원서 초안 | [application-drafting](./capabilities/08-application-drafting.md) | ready |
| 행 8 지원서 검토·기록 | [application-review-verify](./capabilities/10-application-review-verify.md) | ready |
| 행 9 면접 준비 | [interview-prep](./capabilities/11-interview-prep.md) | ready |
| 행 11 역량 분석·확장 | [upskill-and-expand](./capabilities/12-upskill-and-expand.md) | ready |

- 검토 범위: 메인 점검만(인용 줄 표본 열람과 `make_key`·`overall_score`·`band` 실행). 독립 검토, `/apply`·`/rank`·`/scrape` 실행, 재구현은 하지 않았다. 각 스펙 2.4에 대조한 R-ID와 하지 않은 R-ID가 있다.
- 미작성: 행 5(공고 무결성 가드, 행 7 R-01·R-02가 경계만 다룸), 행 10(결과 기록, C3가 `outcome.md` 형식을 다룸), 행 12·13·14.
- 후속 후보: 행 5(`posting_guard` 우회 범위. 한국어 지시문 패턴 포함), 행 10, 독립 검토(특히 다른 스펙이 `depends`로 쓰는 C1·C2·C3, `fit-evaluation`).

---

## 4. 다음에 볼 파일 및 함수 (Next Entry Points)

| 대상 파일 경로 | 함수 / 클래스 | 확인 목적 |
|---|---|---|
| `tools/posting_guard.py` | `clean_html`, `scan`, `INSTRUCTION_PATTERNS` | 정제·탐지 규칙 전체와 한계 |
| `tools/rank_state.py` | `cmd_candidates`, `cmd_apply`, `cmd_sweep` | `/rank` 상태 갱신 규칙 |
| 외부 `community-portals` 레포 `portals/global/linkedin-search/cli/src/` | `cli.ts`, `commands/search.ts`, `helpers.ts` | 포털 CLI 한 개를 끝까지 (`98dbac6`에서 인트리 CLI는 제거되어 외부 레포를 열어야 한다) |
| `.claude/commands/setup.md` | Step 1~4 | 프로필이 파일로 만들어지는 과정 |

---

## 5. 참고 사항 및 후속 제안

- 이 레포의 "코드"는 대부분 Markdown 지시문이라, 동작 근거는 코드보다 프롬프트 문구가 된다. 지시문이 실제로 지켜지는지는 `추론`으로만 남는다.
- 전체 `/apply` 실행에는 Bun, LaTeX, 외부 접속, 채워진 프로필이 필요하다. 하려면 사용자에게 먼저 묻는다(9장).
