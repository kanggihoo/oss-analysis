---
sha: "98dbac6ef71d7c7353cd854695d2b393c4179a3e"
created: 2026-10-21
updated: 2026-12-02
summary: "채용 공고 검색부터 적합도 평가, CV·커버레터 작성, 에코 트랩·서브에이전트 검토, 면접 준비까지 돕는 구직 워크스페이스"
tags: [job-search, resume-tailoring, cover-letter, subagent-review, claude-workflow]
---

# ai-job-search Analysis Overview

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/MadsLorentzen/ai-job-search` (기준 SHA `98dbac6`, `2026-12-01T13:19:59+01:00`)
- **작업트리 상태**: `Clean` (상세: `artifacts/ai-job-search/repo-metadata.txt`)
- **분석 목적**: 설계 참고 — 한국 구직용 마스터 프로필 구축, 채용 사이트 CLI 계약·1차 선별, 적합도 평가, Markdown/텍스트 기반 맞춤 지원서 작성·검토, 역량 분석 설계 참고
- **라이선스**: MIT License (Copyright (c) 2026 Mads Lorentzen) — `LICENSE` (하위 디렉터리 별도 LICENSE 없음, `git ls-files` 확인)
- **분석 대상 제품**: Claude Code 작업공간(`.claude/commands/*.md` 12개, `.claude/skills/` 3개, `.claude/agents/*.md` 3개), Python 보조 도구(`tools/*.py` 18개, `salary_lookup.py`), 테스트(`tests/test_*.py` 69개). 서버·호스팅 없음. 포털 검색 CLI는 `98dbac6` 기준 인트리에서 제거되어 외부 `community-portals` 저장소에서 `.agents/skills/`로 복사해 설치한다(`README.md`, `tools/install_portal_clis.py`).
- **스펙 범위**: `승인 (2026-12-02): 공유 계약 C1·C2·C3 + 행 1, 2, 3, 4, 6, 7, 8, 9, 11 — 행 2는 포털 CLI 계약·중복 제거 중심, 행 7·8은 LaTeX/PDF 조판 제외하고 내용 규칙·검토 에이전트 중심` · 제외: `행 5(공고 수집 무결성 가드 — 필요 시 추가), 행 10(결과 기록 — 후속), 행 12(대시보드·동기화 — 부속), 행 13(워크스페이스 관리·보안 가드 — 부속·포크 운영용), 행 14(급여 벤치마킹 — 부속)`

| 구성 | 위치 | 규모 (코드 확인, `98dbac6`) |
|---|---|---|
| 슬래시 명령 | `.claude/commands/*.md` | 12개: setup, apply, rank, interview, outcome, expand, reset, html-report, notion-sync, gmail-sync, add-portal, add-template |
| 스킬 | `.claude/skills/` | `job-application-assistant`(규칙 `01`~`10`), `job-scraper`(`/scrape`), `upskill` |
| 서브에이전트 | `.claude/agents/*.md` | `posting-fetcher`, `posting-scorer`, `application-reviewer` |
| 포털 검색 CLI | `.agents/skills/*/cli` | 인트리 0개 (외부 `community-portals`에서 복사 설치) |
| Python 도구 | `tools/*.py`, `salary_lookup.py` | 18개 + 루트 1개. 테스트 `tests/test_*.py` 69개 |
| 개인 데이터 | `CLAUDE.md`, `01-candidate-profile.md`, `cv/`, `documents/` | `/setup`이 채움. 템플릿 상태에서는 자리표시자 |

### 이전 기준(`e16acee`) 대비 달라진 점

| 항목 | 변경 내용 | 근거 파일 | 검증 수준 |
|---|---|---|---|
| 포털 CLI 분리 | 인트리에 있던 6개 포털 CLI(`.agents/skills/*-search/`)를 삭제하고 외부 `community-portals` 저장소로 분리. 설치 스크립트는 동적 탐색 유지 | `.claude/skills/job-scraper/SKILL.md`, `tools/install_portal_clis.py`, `README.md` | 코드 확인 |
| Echo Traps 규약 신설 | 공고·회사 웹페이지의 비공식 표현(`voice words`)이나 5단어 이상 문구 복사를 방지하는 `10-echo-traps.md` 추가 및 `/apply` 검토 연동 | `.claude/skills/job-application-assistant/10-echo-traps.md`, `.claude/commands/apply.md` | 코드 확인 |
| `/html-report` 스크립트화 | 에이전트 수작업 HTML 생성에서 `report_data.py`(집계) + `html_report.py`(SVG/CSS 단일 HTML 렌더링) 결정적 스크립트 실행으로 전환 | `.claude/commands/html-report.md`, `tools/report_data.py`, `tools/html_report.py` | 코드 확인 |
| 취업 허가·고용 형태 추적 | `/setup`에서 Eligibility Gate용 `work authorization` 질의 추가. `/scrape`·`/rank`·`seen_jobs.json`에 `employment_type` 기록·전달 추가 | `.claude/commands/setup.md`, `.claude/commands/rank.md`, `tools/rank_state.py` | 코드 확인 |
| 무결성·보안 가드 강화 | `posting_guard.py`의 CSS 은닉·보이지 않는 문자·인젝션 패턴 확장 및 빈 본문 시 exit 1, `upskill` URL fetch에 게이트 적용, `security_guards.py` 포크 로컬 예외 검증·`.npmrc` 차단 추가 | `tools/posting_guard.py`, `.claude/skills/upskill/SKILL.md`, `tools/security_guards.py` | 코드 확인 |

---

## 2. 프로젝트 개요

구직자가 저장소를 포크(비공개 권장)해 프로필을 채우면, Claude Code가 공고 검색 → 적합도 평가 → CV·커버레터 작성 → 면접 준비 → 결과 기록까지 한 작업공간에서 돕는다. 핵심 설계는 두 가지다.

1. **초안 작성자와 검토자를 나눈다.** 메인 Claude가 초안을 쓰고, 별도 읽기 전용 서브에이전트(`application-reviewer`)가 회사를 조사해 수정안 JSON과 Echo Trap 플래그를 돌려준다 (`.claude/commands/apply.md`, 코드 확인).
2. **공고를 신뢰하지 않는다.** 공고 본문은 제3자가 쓴 비신뢰 입력으로 취급해 숨은 텍스트·지시문 모양의 줄을 코드(`tools/posting_guard.py`)로 먼저 걸러내고, 웹을 만지는 에이전트에서 Edit/Write 도구를 뺀다 (코드 확인).

### Feature map

| 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|
| 1. 프로필 구축 (`/setup`) | `documents/` 폴더 읽기·CV 붙여넣기·인터뷰 3경로로 사실 원본 구축. 서류 불일치 시 멈추고 질문, 추론 표시, 확인 후 부분 수정. `work authorization` 포함 | `.claude/commands/setup.md`, `documents/README.md` | `C1` | 핵심 | [capabilities/02-profile-setup.md](./capabilities/02-profile-setup.md) · ready | 코드 확인 |
| 2. 공고 검색·포털 설치 (`/scrape`) | `.agents/skills/`에 설치된 외부 `community-portals` CLI 표준 입출력 계약(`search`·`detail`) 및 WebSearch 폴백, 중복 제거(`scrape_state.py`), `employment_type` 기록, `/scrape health` 진단 | `.claude/skills/job-scraper/SKILL.md`, `tools/scrape_state.py:select`, `tools/install_portal_clis.py:install` | `C2` | 핵심 | [capabilities/04-job-scraping.md](./capabilities/04-job-scraping.md) · ready | 코드 확인 |
| 3. 포털 추가 (`/add-portal`) | 새 채용 사이트(한국 사이트 포함)용 `SKILL.md`·CLI 계약·오프라인 테스트 스캐폴딩 생성 | `.claude/commands/05-add-portal.md` | `C2` | 핵심 | [capabilities/05-add-portal.md](./capabilities/05-add-portal.md) · ready | 코드 확인 |
| 4. 일괄 점수화·정리 (`/rank`) | `seen_jobs.json` 미평가 공고를 `posting-scorer`로 병렬 평가, 위치·언어 게이트 제외, 마감 7일 이내 표시, 만료 공고 정리 | `.claude/commands/rank.md`, `.claude/agents/posting-scorer.md`, `tools/rank_state.py:cmd_candidates`/`:185`, `cmd_apply`/`:316`, `cmd_sweep`/`:240` | `C1`, `C2` | 핵심 | [capabilities/07-batch-ranking.md](./capabilities/07-batch-ranking.md) · ready | 코드 확인 |
| 5. 단건 공고 수집·무결성 검사 | `posting-fetcher` 4단 폴백 수집(`fetch_page.py`, `robots_check.py`) 및 `posting_guard.py`로 숨은 HTML·유니코드·지시문 패턴·숨은 URL 차단·정제(빈 텍스트 시 exit 1) | `.claude/agents/posting-fetcher.md`, `tools/posting_guard.py:guard`/`:548`, `tools/fetch_page.py`, `tools/robots_check.py` | 없음 | 핵심 | `capabilities/posting-ingestion-guard.md` · 미작성 | 코드 확인 |
| 6. 적합도 평가 (게이트 + 가중합) | 시민권·언어 게이트 선행 필터 후 기술 30%·경력 25%·행동 15%·커리어 30% 가중 평균 및 적합도 구간 매핑 | `.claude/skills/job-application-assistant/04-job-evaluation.md`, `tools/rank_state.py:WEIGHTS`/`:56`, `overall_score`/`:292`, `band`/`:309` | `C1` | 핵심 | [capabilities/06-fit-evaluation.md](./capabilities/06-fit-evaluation.md) · ready | 코드 확인 |
| 7. 지원서 초안 작성 (`/apply` 초안) | [내용 규칙] 요건별 일치/격차 작성, 프로필 3원본 합집합 근거 감사, Echo Traps(`10`) 회피, 포털 입력란 문구(`08`) 작성 / [조판·출력] `.tex` 초안 | `.claude/commands/apply.md` Step 2, `03-writing-style.md`, `05-cv-templates.md`, `06-cover-letter-templates.md`, `08-application-forms.md`, `10-echo-traps.md` | `C1` | 핵심 | [capabilities/08-application-drafting.md](./capabilities/08-application-drafting.md) · ready | 코드 확인 |
| 8. 지원서 검토·PDF 검증 (`/apply` 검토·기록) | [검토·기록] 읽기 전용 `application-reviewer`의 회사 조사·JSON 수정안·Echo Trap 플래그, tracker·아카이브 기록 / [조판 검증] LaTeX 컴파일·PDF/레이아웃 검사(`verify_*`) | `.claude/commands/apply.md` Step 3~6b, `.claude/agents/application-reviewer.md`, `tools/verify_pdf.py:verify_pdf`/`:260`, `tools/verify_layout.py:report`/`:385` | `C1`, `C3` | 핵심 | [capabilities/10-application-review-verify.md](./capabilities/10-application-review-verify.md) · ready | 코드 확인 |
| 9. 면접 준비 (`/interview`) | 제출한 공고·CV·커버레터·`outcome.md` 기반 6섹션 준비 문서 생성 및 대화형 모의 면접 | `.claude/commands/interview.md`, `.claude/skills/job-application-assistant/07-interview-prep.md` | `C3` | 핵심 | [capabilities/11-interview-prep.md](./capabilities/11-interview-prep.md) · ready | 코드 확인 |
| 10. 결과 기록·후속 대응 (`/outcome`) | 면접·합격·거절·무응답 기록, 최근 활동 기준 정체 지원서 후속 메일 초안 작성 | `.claude/commands/outcome.md` | `C3` | 핵심 | `capabilities/outcome-tracking.md` · 미작성 | 코드 확인 |
| 11. 역량 분석·확장 (`/upskill`, `/expand`) | `/upskill`: tracker+`seen_jobs.json` gap 가중 집계(veto 제외, URL fetch 시 `posting_guard` 적용)로 학습 계획. `/expand`: 서류·GitHub에서 숨은 역량 발굴 | `.claude/skills/upskill/SKILL.md`, `.claude/commands/expand.md` | `C1`, `C2`, `C3` | 핵심 | [capabilities/12-upskill-and-expand.md](./capabilities/12-upskill-and-expand.md) · ready | 코드 확인 |
| 12. 대시보드·외부 동기화 | `/html-report`(`report_data.py`+`html_report.py` 오프라인 SVG/CSS HTML), `/notion-sync`, `/gmail-sync` | `.claude/commands/html-report.md`, `tools/report_data.py`, `tools/html_report.py`, `.claude/commands/notion-sync.md`, `.claude/commands/gmail-sync.md` | `C3` | 부속 | `capabilities/reporting-and-sync.md` · 미작성 | 코드 확인 |
| 13. 워크스페이스 관리·보안 가드 | `/add-template`, `/reset`(문체 패턴 포함 초기화), 업스트림 변경 분류(`check_upstream_updates.py`), CI 권한·`.gitignore`·매니페스트·도구 상한 검사(`security_guards.py`) | `.claude/commands/add-template.md`, `.claude/commands/reset.md`, `tools/check_upstream_updates.py`, `tools/security_guards.py:main`/`:1197` | 없음 | 부속 | `capabilities/workspace-and-guards.md` · 미작성 | 코드 확인 |
| 14. 급여 벤치마킹 도구 | 급여 통계 Excel 변환 및 도시·직무별 조회 보조 CLI | `salary_lookup.py`, `tools/convert_salary_excel.py`, `tools/README_SALARY_TOOL.md` | 없음 | 부속 | `capabilities/salary-lookup.md` · 미작성 | 코드 확인 |

**공유 계약**

| 계약 | 쓰는 기능 | 진입점·처음 읽을 코드 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|
| `C1`. 후보자 사실 원본 (3종 합집합) | 1, 4, 6, 7, 8, 11 | `.claude/skills/job-application-assistant/01-candidate-profile.md`, `cv/main_example.tex`, `CLAUDE.md` | [capabilities/01-contract-candidate-profile.md](./capabilities/01-contract-candidate-profile.md) · ready | 코드 확인 |
| `C2`. 공고 상태 및 정규 키 | 2, 3, 4, 11 | `tools/job_key.py:make_key`/`:150`, `tools/scrape_state.py`, `tools/rank_state.py` | [capabilities/03-contract-job-state.md](./capabilities/03-contract-job-state.md) · ready | 코드 확인 |
| `C3`. 지원 이력 및 아카이브 | 8, 9, 10, 11, 12 | `documents/README.md`, `tools/report_data.py:folder_name`/`:33`, `job_search_tracker.csv` 스키마 | [capabilities/09-contract-application-archive.md](./capabilities/09-contract-application-archive.md) · ready | 코드 확인 |

**대조한 범위와 미탐색 영역**
- 대조: `.claude/commands/*.md` 12개, `.claude/skills/` 3개, `.claude/agents/*.md` 3개, `tools/*.py` 18개, `salary_lookup.py`, `README.md`, `documents/README.md`.
- 문서와 구현의 차이: `/html-report`가 이전에는 에이전트가 직접 HTML을 작성했으나 `98dbac6`에서는 `tools/report_data.py`와 `tools/html_report.py`가 계산·렌더링을 전담하며 명령 문서는 스크립트 호출 규약으로 축소됨.
- 미탐색: `tests/test_*.py` 69개 전체 본문 및 실행(`pytest` 미실행), `/add-template`·`/notion-sync`·`/gmail-sync`·`/reset` 내부 세부 분기, `tools/convert_salary_excel.py` 및 `salary_lookup.py` 세부 로직, 외부 `community-portals` 저장소.

---

## 3. 핵심 아키텍처 지도 (archify Diagrams)

> 아래 다이어그램은 이전 기준 SHA(`e16acee`) 시점에 작성되었다. `98dbac6` 기준으로는 `.agents/skills/` 내장 포털 CLI 6개가 외부 `community-portals`로 분리됐고, `tools/report_data.py`·`tools/html_report.py` 및 `10-echo-traps.md`가 추가되었다.

| 다이어그램 | 원본 JSON | 시각화 HTML | 설명 |
|---|---|---|---|
| 전체 모듈 구조도 | [structure.json](./diagrams/structure.json) | [structure.html](./diagrams/structure.html) | 명령·에이전트·도구·상태 파일 관계와 권한 가드 (`e16acee` 기준) |
| 대표 실행 흐름: `/apply` | [flow.json](./diagrams/flow.json) | [flow.html](./diagrams/flow.html) | URL 입력부터 최종 결과까지 10단계 (`e16acee` 기준) |

**그림 검증 상태** (`e16acee` 기준)

- 산출물 검증: 두 그림 모두 `deliver --quality showcase`에서 9개 검사 전부 통과 (실행 확인).
- 브라우저 확인: `visual-check`가 1440×900, 1600×1000, 1920×1080, 2048×1320에서 넘침 없이 통과 (실행 확인).
- 시각 검토(사람 또는 이미지 검토자가 보는 단계): **하지 않았다.**

### 그림 해설

**읽는 순서**
1. `.claude/commands/apply.md`(흐름 전체)를 먼저 읽는다. 이 레포의 "코드"는 대부분 이 Markdown이다.
2. 흐름이 호출하는 에이전트 정의 `.claude/agents/*.md` 3개 (도구 목록이 핵심).
3. 그 에이전트가 쓰는 `tools/posting_guard.py`와 상태 도구 `scrape_state.py`, `rank_state.py`, `job_key.py`.
4. 마지막으로 `.claude/settings.json`과 `tools/security_guards.py`(권한을 어떻게 묶는지).

**구조도: 모듈별 역할**

| 모듈 | 맡은 일 | 주고받는 것 | 근거 (`파일:심볼`) | 검증 수준 |
|---|---|---|---|---|
| 슬래시 명령·스킬 | 각 작업의 단계별 지시문. 실행은 Claude Code(메인 모델)가 한다 | 사용자 입력(`$ARGUMENTS`) → 서브에이전트 호출, 도구 실행, 파일 읽기·쓰기 | `.claude/commands/apply.md`, `.claude/skills/job-scraper/SKILL.md` | 코드 확인 |
| 프로필 문서 | 후보자 사실의 원본. 평가·작성 규칙 | 명령이 읽는다. 새로 확인된 사실은 `01-candidate-profile.md`에 되쓴다(`apply.md` 상단 "Standing rule") | `CLAUDE.md`, `.claude/skills/job-application-assistant/01~10-*.md` | 코드 확인 |
| 읽기 전용 서브에이전트 | 웹을 만지는 일(공고 가져오기, 점수화, 회사 조사)을 맡고 쓰기 권한이 없다 | 입력은 프롬프트에 인라인으로 받고 텍스트·JSON으로 돌려준다 | `.claude/agents/posting-fetcher.md`, `posting-scorer.md`, `application-reviewer.md` frontmatter `tools:` (Edit·Write 없음) | 코드 확인 |
| 권한 가드 | Bash 허용 목록·deny 목록, 에이전트 도구 상한을 고정하고 CI에서 확대를 막는다 | `.claude/settings.json` ↔ `tools/security_guards.py`의 허용 목록 | `.claude/settings.json` `permissions.allow/ask/deny`, `tools/security_guards.py:check_permissions`/`:521` | 코드 확인 (CI 실행은 안 함) |
| 포털 CLI | 외부 `community-portals`에서 `.agents/skills/`로 복사해 Bun으로 실행 | 질의·URL → 공고 목록·본문 | `tools/install_portal_clis.py:discover`/`:45`, `.claude/skills/job-scraper/SKILL.md` | 코드 확인 |
| Python 도구 | 결정적 처리: 공고 정제, 중복 제거, 키 생성, 점수 합산, 대시보드, PDF·레이아웃 검사 | 파일·stdin → 판정 줄, JSON, HTML, 종료 코드 | `tools/posting_guard.py`, `scrape_state.py`, `rank_state.py`, `job_key.py`, `verify_pdf.py`, `verify_layout.py`, `html_report.py`, `report_data.py` | 코드 확인 (`e16acee`에서 3개 실행 확인) |
| 상태 파일 | 본 공고 기록과 지원 기록 | `job_scraper/seen_jobs.json`(점수·상태), `job_search_tracker.csv`(지원 행) | `tools/scrape_state.py:select`/`:51`, `tools/rank_state.py:cmd_apply`/`:316`, `apply.md` Step 6b | 코드 확인 |
| CV·커버레터 | LaTeX 원본을 `cv/main_<회사>_<직무>.tex`, `cover_letters/cover_<…>.tex`로 쓰고 PDF로 컴파일 | 초안 → 컴파일 → `verify_*` 검사 | `apply.md` Step 2, Step 5 | 코드 확인 (컴파일 안 함) |
| 채용 포털·웹 | 외부 시스템 | CLI 및 `fetch_page.py`의 HTTP 요청 | `.claude/skills/job-scraper/SKILL.md`, `tools/fetch_page.py` | 코드 확인. 포털 쪽 동작은 `미확인` |

**실행 흐름: `/apply <URL>`**

1. 공고 가져오기 — 입력 `URL` → 처리 `posting-fetcher`가 설치된 포털 CLI `detail` → WebFetch → `fetch_page.py`(robots.txt 확인) → WebSearch 순으로 시도 → 출력 본문 (`apply.md` Step 0, `posting-fetcher.md`, 코드 확인)
2. 무결성 검사 — 입력 본문 → 처리 `posting_guard.py`가 숨은 블록 제거, 지시문 모양 줄 찾기 → 출력 정제 텍스트 + 판정 줄(무텍스트 시 exit 1) (`posting_guard.py:guard`/`:548`, 코드 확인)
3. 적합도 평가 — 입력 정제 텍스트 + `01`·`04` 문서 → 처리 출처 호스트 분류(설치된 포털 / 알려진 ATS 도메인 6개 / 미확인), 평가 기준 적용 → 출력 평가 보고 (`apply.md` Step 1, 코드 확인)
4. 사용자 확인 — "초안을 쓸까요?"에 아니오면 중단 (`apply.md` Step 1 끝, 코드 확인)
5. 초안 작성 — 입력 프로필 3종 + 템플릿 + `10-echo-traps.md` → 처리 근거 감사 후 파일 쓰기 → 출력 `.tex` 2개 (`apply.md` Step 2, 코드 확인)
6. 검토 — 입력 초안 전문을 프롬프트에 인라인 → 처리 `application-reviewer`가 회사를 조사하고 비평 → 출력 `old_string/new_string` JSON + Echo Trap 플래그 표 + 서술 제안 (`apply.md` Step 3, 코드 확인)
7. 수정·PDF 검증 — 처리 Edit으로 수정 적용, `lualatex`/`xelatex` 컴파일, `verify_pdf.py`·`verify_layout.py` 실행, 키워드 커버리지 표 (`apply.md` Step 4~5d, 코드 확인. 실행은 안 함)
8. 최종 결과 — 체크리스트 보고, `job_search_tracker.csv`에 `drafted` 행 추가, 공고를 `documents/applications/…/job_posting.md`에 보관 (`apply.md` Step 6~6b, 코드 확인)

**미확인 영역**
- 실제 `/apply`·`/scrape` 전체 실행(프로필이 템플릿 상태이고 LaTeX·Bun·외부 접속이 필요해 하지 않았다).
- 외부 `community-portals` CLI의 실제 응답과 각 포털의 이용 약관 상태.
- `tests/test_*.py` 69개의 실행 결과.
- 서브에이전트가 프롬프트의 신뢰 경계·Echo Trap 규칙을 실제로 지키는지(모델 동작이라 `추론`).

### 실행으로 확인한 것 (`e16acee` 기준)

`artifacts/ai-job-search/tools-demos/run_demo.sh`가 레포의 `tools/*.py`를 호출해 확인한 출력은 `output-2026-10-21.txt`에 보관되어 있다(`98dbac6`에서 재실행하지 않음).

---

## 4. 질문과 조사 기록 (Questions)

**분석 초점**: 검색·공고 가져오기는 해외 포털 전제라 관심 밖이다. 자신에게 적용할 수 있는 **평가 → 글쓰기 → 면접** 흐름을 본다.

- [Q1: 프로필과 공고로 어떻게 평가하는가](./questions/q1-fit-evaluation.md) - *LLM이 기준표를 보고 4개 차원을 채점하고, 코드는 가중합만 한다. 점수 전에 자격·언어 게이트가 먼저 거른다. 구간 안의 숫자를 고르는 규칙은 없다.*
- [Q2: 지원서 글을 어떻게 쓰는가](./questions/q2-application-writing.md) - *프로필 사실만 쓰는 근거 감사, 요구사항마다 응답, 별도 검토 에이전트, Echo Trap 회피 규약 추가.*
- [Q3: 면접 준비는 어떻게 하는가](./questions/q3-interview-prep.md) - *제출한 지원서 한 건 기준 준비 문서 6섹션과 대화형 모의 면접. 평가의 "부족한 점"이 예상 질문이 된다.*
- [Q4: 프로필은 어떻게 만들어지는가 (`/setup`)](./questions/q4-profile-setup.md) - *서류끼리 어긋나면 멈추고 묻고, 추론은 "검토 전 믿지 말라" 표시, 확인 후에만 쓴다. `work authorization` 질문 추가.*
- [Q5: 지원 결과 기록과 보정 (`/outcome`)](./questions/q5-outcome-calibration.md) - *결과만 기록하고, 평가 기준 보정은 `/setup`이 한다. 보정은 점수식을 바꾸는 게 아니라 `04`에 메모를 추가하는 것.*
- [Q6: 부족한 기술과 숨은 역량 (`/upskill`, `/expand`)](./questions/q6-upskill-expand.md) - *`/upskill`은 저장된 `gaps`를 가중 집계해 학습 계획을(URL fetch 시 `posting_guard` 적용), `/expand`는 서류·GitHub에서 숨은 역량을 찾는다.*

---

## 5. 다음 작업 및 연계 링크

- **다음 세션 계획**: [next.md](./next.md)
- **기능 스펙**: 2절 Feature map의 "스펙·상태" 칸 (승인 범위 12개 `ready`, 나머지 행 5·10·12·13·14는 `미작성`)
