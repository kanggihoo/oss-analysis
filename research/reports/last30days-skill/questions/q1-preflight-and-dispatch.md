---
repo: last30days-skill
sha: 331025e662756ca51e86dfddcf59969f6dba25a0
---

# Q1. 런타임 preflight, 경로 분기(Dispatch), 첫 실행 게이트는 어떻게 동작하나?

## 1. Runtime Preflight (`references/runtime.md`) [코드 확인]

- 처음 1회 세팅이 아니라, `last30days.py`를 실행하기 전마다 Python 3.12+ 인터프리터를 찾아 `LAST30DAYS_PYTHON`으로 고정하는 부트스트랩 단계다. (`references/runtime.md:33-121`)
- **탐색 순서**:
  1. Windows 설치 경로(`%LOCALAPPDATA%\Programs\Python`, `%ProgramFiles%` 등)에서 `python.exe` 탐색 (`runtime.md:63-77`)
  2. `PATH`의 `python3.14` → `python3.13` → `python3.12` → `python3` → `python` 확인 (`runtime.md:79-83`)
  3. 미발견 시 `uv python find '>=3.12'` 또는 `uv python install 3.12`로 관리형 CPython 3.12 설치 (`runtime.md:88-99`)
- **버전 게이트**: 끝내 Python 3.12+를 찾지 못하면 `exit 1`로 종료하며, OS별 설치 명령만 안내하고 **즉시 중단**한다(웹 검색만으로 보고서를 대체하는 것은 금지). (`runtime.md:101-136`)

## 2. 경로 분기 (`SKILL.md` — `Dispatch before research`) [코드 확인]

- `Dispatch`는 본격적인 리서치나 초기 설정에 들어가기 **전에** 요청 의도와 호스트 환경을 분류해 알맞은 실행 경로로 보내는 단계다. (`SKILL.md:116-154`)
- **분기 순서**:
  1. **오프라인·기존 조사 빠른 경로 우선**: `library`(검색·피드·하베스트), `queue`(목록·커버), 기존 조사 후속 질의(`followups.md`)는 초기 설정 게이트·웹 검색 확인·새 리서치를 건너뛰고 즉시 실행한다. (`SKILL.md:118-122`)
  2. **호스트 웹 검색 도구 확인**: 자체 웹 검색이 있으면 `LAST30DAYS_NATIVE_SEARCH=1`을 설정하고, 없으면 엔진에 `--auto-resolve`를 넘긴다. (`SKILL.md:124-126`)
  3. **첫 실행 게이트(`FIRST-RUN GATE`)** 통과 (`SKILL.md:130-146`)
  4. **최종 목적지 분기**: 트렌드(`discovery.md`) / 일반 주제(`research-runbook.md`) / 주제 없음(짧은 질문 1개 후 대기) / 상태 점검(`doctor`). (`SKILL.md:148-153`)

## 3. 첫 실행 게이트 (`FIRST_RUN_DETECTED` vs `REDDIT_OFFER`) [코드 확인]

- **`FIRST_RUN_DETECTED`**: `~/.config/last30days/.env`에 `SETUP_COMPLETE=true`가 없을 때 `setup-wizard.md`로 이동한다. 먼저 모든 자격 증명 출처(환경 변수, `.claude/last30days.env`, macOS Keychain 등)를 확인하고, 진짜 첫 실행이면 호스트별 플로우(Claude Code 모달 / 비모달 / Grok Bot)로 X 쿠키 동의·무료 CLI(`yt-dlp`, Digg 등) 설치·ScrapeCreators 가입 제안을 진행한 뒤 원래 요청으로 복귀한다. (`SKILL.md:133-146`, `references/setup-wizard.md:9-30`)
- **`REDDIT_OFFER`**: `SETUP_COMPLETE=true`는 있으나 Reddit 로그인 쿠키(`reddit_session`) 사용 여부를 아직 묻지 않았을 때 `reddit-session.md`로 이동해 **딱 1회** 묻는다(Grok Bot 제외). 응답 후 `REDDIT_SESSION_OFFERED=true`를 기록해 이후에는 다시 묻지 않는다. (`SKILL.md:134-141`, `references/reddit-session.md:1-28`)
