---
sha: "f0ac782cf81c075623195494c6c4c3e81c9de3df"
created: 2026-12-01
updated: 2026-12-01
summary: "로컬 여러 git repo의 상태, GitHub issue, 코딩 에이전트 상태를 카드로 보여 주는 dashboard (TUI, web, Herdr desktop app mod, herdr plugin)"
tags: [herdr-plugin, repo-dashboard, git-status, terminal-ui, agent-monitoring, web-dashboard]
sources:
  - herdr-plugin.toml
  - go.mod
  - main.go
  - desktop.go
  - changelog.go
  - scripts/herdr-build.sh
  - scripts/demo-repos.sh
  - install.sh
  - README.md
  - AGENTS.md
  - repodash.json
  - .github/workflows/release.yml
  - herdr-app/RECIPE.md
  - herdr-app/keys.json
  - herdr-app/mods/repodash/mod.json
  - herdr-app/mods/repodash/main.js
  - herdr-app/mods/repodash/inspector.js
  - herdr-app/mods/repodash/art.js
  - internal/core/default-config.json
  - internal/core/herdr.go
  - internal/core/jump.go
  - internal/core/tmux.go
  - internal/core/open.go
  - internal/core/scan.go
  - internal/core/config.go
  - internal/core/commits.go
  - internal/core/context.go
  - internal/core/work.go
  - internal/core/issues.go
  - internal/core/image.go
  - internal/core/notes.go
  - internal/core/pins.go
  - internal/core/desktop.go
  - internal/core/update.go
  - internal/server/server.go
  - internal/server/hub.go
  - internal/server/openweb.go
  - internal/server/work.go
  - internal/server/issues.go
  - internal/server/update.go
  - internal/server/web/index.html
  - internal/tui/tui.go
  - internal/tui/tui_view.go
---

# RepoDash Analysis Overview

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/ezjones/repodash` (branch `master`, 커밋일 2026-11-16, `herdr-plugin/repos.lock.tsv`)
- **작업트리 상태**: Clean (`git status --porcelain` 출력 없음, 2026-12-01). 설치·빌드·실행은 하지 않았다.
- **분석 목적**: herdr에서 dashboard 화면을 구성하는 방식 파악. feature map은 이 목적에 닿는 영역(plugin 입구, TUI 화면, herdr 호출, desktop app mod)을 나누고 나머지는 묶었다. 비교: [dashboard 화면 구성 방식](../dashboard-composition.md).
- **라이선스**: **없음.** LICENSE 파일이 없고 선언도 찾지 못했다. `git ls-files | grep -iE 'licen|copying|notice'`와 `git grep -niE 'licen[sc]e|SPDX|copyright'`(추적 파일 전체) 모두 결과가 비어 있다. 코드를 가져다 쓸 근거가 없으므로 구조만 참고한다. (코드 확인)
- **분석 대상 제품**: 추적 파일 98개, Go module 하나(`go.mod`: `github.com/ezjones/repodash`, Bubble Tea v2·Lip Gloss v2). 배포 단위는 (1) static binary `repodash`(TUI·web server·CLI 겸용, release는 linux/darwin × amd64/arm64), (2) herdr plugin manifest `herdr-plugin.toml`(version 0.7.14, `min_herdr_version` 0.9.0, linux·macos), (3) binary에 embed되는 Herdr desktop app mod `herdr-app/mods/repodash/`. (코드 확인: manifest, `desktop.go`, `release.yml`)
- **스펙 범위**: 작성 안 함(주제 폴더 규칙). archify 구조도도 만들지 않는다.

---

## 2. 프로젝트 개요

root 폴더(현재 폴더에 repo가 있으면 그곳, 아니면 `~/gitrepos`) 바로 아래의 git repo를 카드 하나씩으로 보여 준다. 카드에는 상태(Needs action / Loose ends / Clean / Quiet), branch, commit, GitHub issue, 그 repo에서 도는 agent 상태가 나오고, Enter로 그 repo의 herdr workspace나 tmux window로 이동한다. 같은 Go core(`internal/core`)를 TUI는 process 안에서 직접 부르고, web page와 desktop app mod는 HTTP API로 읽는다. (코드 확인)

### Feature map

검증 수준은 "진입점과 주요 호출을 읽었는가"의 표시다. 함수 시그니처·머리 주석·README만 본 부분은 `추론`이다. 테스트 실행과 동작 확인은 하지 않았다.

| 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|
| 1. herdr plugin 설치·열기 | `herdr plugin link` → build hook이 plugin root에 `./repodash` 생성 → `repodash.open` action이 기존 RepoDash tab으로 focus하거나 새 tab을 연다. key binding은 사용자 config. 제외: herdr의 manifest 해석 | `herdr-plugin.toml`; `scripts/herdr-build.sh`; `main.go:main`(`-herdr-open`); `internal/core/jump.go:HerdrOpenTUI` | 6 | 핵심 | —/미작성 | 코드 확인. herdr 쪽 실행·placement 동작은 미확인 |
| 2. repo 수집·상태 분류 | root 스캔 → repo별 read-only git → 상태 level과 이유. `-json`은 한 번 스캔해 출력. `git fetch`는 하지 않음(README) | `internal/core/scan.go:ScanAll`, `inspect`, `classify`, `gitRaw`, `DefaultRoot` | 11 | 핵심 | —/미작성 | 코드 확인. `parseStatus`·`worktrees`·`language.go` 본문은 추론 |
| 3. TUI 카드 화면·탐색 | `repodash -tui`: top bar, card grid, inspector, footer. 이동·검색·정렬·filter·hide·pin·appearance·help, 마우스 click/double click/wheel/경계 drag | `internal/tui/tui.go:Run`, `tuiModel.Init`, `update`, `key`; `tui_view.go:gridLayout`, `View`, `cardBody` | 2 | 핵심 | —/미작성 | 코드 확인(loop·layout·View·key 목록). 마우스 handler·`appearance.go` 본문은 추론 |
| 4. inspector·All 작업 요약 | 선택 repo의 commit·issue·worktree·note, All tab은 today/yesterday/week/month의 commit과 uncommitted를 모아 markdown 복사 | `internal/tui/tui_work.go:workCmd`; `internal/core/work.go:Work`; `commits.go:CommitDetail`; `internal/server/work.go:workFeed.get`; `inspector.js:renderInspector` | 2 | 핵심 | —/미작성 | 코드 확인(core·route). 각 화면의 그리기는 추론 |
| 5. agent 상태·context 표시 | herdr `agent_status`나 tmux pane option `@claude`를 repo 경로에 맞춰 busy/waiting/idle 표시. Claude Code status line이 남긴 파일로 context 크기 표시 | `internal/core/herdr.go:herdrPanes`; `scan.go:AgentState`, `tmuxPanes`; `context.go:ClaudeContexts`, `ContextFor`; `hub.go:pollAgents` | 2 | 핵심 | —/미작성 | 코드 확인. `context.go` 파싱 본문은 추론 |
| 6. repo로 이동 | Enter/double click: repo 폴더(우선) 또는 하위 폴더에 pane이 있으면 focus, 없으면 확인 후 workspace(herdr) / window(tmux) 생성. `c`는 바로 생성. web은 `POST /api/open` | `internal/tui/tui.go:jumpTo`; `internal/core/jump.go:pickMux`, `OpenWith`; `herdr.go:openInHerdr`; `tmux.go:openInTmux`, `OpenInTerminal` | 5 | 핵심 | —/미작성 | 코드 확인 |
| 7. lazygit·note·README·cover | `L`: herdr 안이면 plugin popup pane, 실패하거나 밖이면 TUI 화면을 넘겨 lazygit 실행. `n`/`e`: repo 밖 data folder의 note 편집. cover image 탐색·업로드 | `tui.go:lazygit`; `herdr.go:HerdrPopup`; `tui/dialog.go:openDialog`; `core/notes.go:SaveNotes`; `core/image.go:findCover`; `server/image.go:putImage` | 3 | 핵심 | —/미작성 | 코드 확인(lazygit·note 저장·cover 탐색). dialog·image handler는 추론 |
| 8. GitHub issue 표시 | origin이 github.com인 repo의 Done/Next issue를 `gh api`로 5분 간격 조회, cache 파일 공유. 읽기 전용 | `internal/core/issues.go:FetchAllIssues`, `ghIssues`; `tui.go:Run`(goroutine); `server/issues.go:pollIssues` | 2 | 핵심 | —/미작성 | 코드 확인(호출 흐름). `gh` 인자·cache 형식은 추론 |
| 9. web server·HTTP API | `repodash -web`(또는 terminal 없음, TUI의 `w`): JSON API + SSE. watcher가 있을 때만 주기 스캔. Host/Origin 검사, 로그인 없음 | `internal/server/server.go:Serve`, `guard`; `hub.go:run`, `serveSSE`; `openweb.go:OpenWeb` | 2 | 핵심 | —/미작성 | 코드 확인 |
| 10. web page 화면 (Grid·Canvas·Kanban) | browser에서 카드 보기, 자유 배치·group, kanban board. 배치는 `/api/layout`의 JSON 하나 | `internal/server/web/index.html:connect`, `save`, `loadLayout`; `server.go:layoutStore` | 9 | 부속(herdr 밖 화면) | —/미작성 | 코드 확인(live feed·저장). 2023줄 대부분(canvas·kanban·info panel)은 추론 |
| 11. 설정 | `repodash.json` live reload, 기본값 merge, `-config`/`REPODASH_CONFIG`, `-check`, `-print-config` | `main.go:settingsPath`; `internal/core/config.go:LoadConfig`, `ParseSettings`, `validate`; `default-config.json` | 없음 | 핵심 | —/미작성 | 코드 확인(경로 선택·reload). `merge`·`validate` 본문은 추론 |
| 12. desktop app mod 화면 | `mod.open:repodash` dialog 또는 layout 안: cards·inspector·sidebar tile·popup. HTTP API를 읽고 server가 없으면 띄움. double click으로 space 이동, lazygit overlay | `herdr-app/mods/repodash/mod.json`; `main.js:RepoDash.init`, `load`, `startServer`, `open`, `openGit`, `makeLayout` | 9 | 핵심 | —/미작성 | 코드 확인(데이터·이동·layout·key). `renderDash`/`card` 그리기는 추론, app API 동작은 미확인 |
| 13. desktop mod 설치·갱신·제거 | `-install-desktop` / `-uninstall-desktop` / `-force`, `-web` 시작 때 자동 갱신. 사용자가 바꾼 파일은 보호 | `desktop.go:installDesktop`, `refreshDesktop`; `internal/core/desktop.go:InstallDesktop`, `UninstallDesktop`, `RefreshDesktop`, `DesktopHome` | 12 | 부속 | —/미작성 | 코드 확인(CLI·home 탐색). 파일 보호·제거 본문은 추론 |
| 14. 배포·자체 업데이트·What's new | `install.sh`(checksum 검증), 하루 1회 release 확인, `U`/`POST /api/update`로 binary 교체, changelog 상자, `-version` | `install.sh`; `internal/core/update.go:checkUpdate`, `UpdateBlocker`, `ApplyUpdate`; `server/update.go:updater.post`; `core/changelog.go:Changelog` | 없음 | 부속 | —/미작성 | 코드 확인(설치·확인·적용·접근 제한). What's new 화면은 추론 |

**공유 계약** (기능 개수에 넣지 않음)

| 계약 | 쓰는 기능 | 진입점·처음 읽을 코드 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|
| herdr CLI 호출 (`herdr` 실행, 5초 timeout, stdout JSON) | 1, 5, 6, 7 | `internal/core/herdr.go:herdr`, `herdrPane` | —/미작성 | 코드 확인. JSON 형태는 client의 가정 |
| `Repo` JSON (`/api/repos` = `-json`) | 2, 4, 9, 10, 12 | `internal/core/scan.go:Repo` | —/미작성 | 코드 확인 |
| data folder 파일 (`hidden.json`, `pins.json`, notes, images, `layout.json`)과 issue cache | 3, 7, 8, 9, 10, 12 | `main.go:main`(`SetDataDirs`); `core/pins.go:setNameListed`; `core/issues.go:IssueCachePath` | —/미작성 | 코드 확인(경로·쓰기). `tui.json` 형식은 추론 |

**대조한 범위와 미탐색 영역**

- 대조: README의 기능 설명·key 표·Options 표, `AGENTS.md`의 HTTP API·코드 지도.
  - flag 15개(`main.go`): `-root` `-config` `-json` `-addr` `-allow-host` `-check` `-tui` `-web` `-herdr-open` `-no-open` `-version` `-print-config` `-install-desktop` `-uninstall-desktop` `-force` → 행 1, 2, 3, 9, 11, 13, 14.
  - route 21개(`server.go:Serve`): 정적 `/`, `/api/repos`·`refresh`·`config`·`open`·`work`·`changelog`·`update`(GET/POST)·`layout`(GET/PUT)·`info`·`commits`·`commit`·`notes`·`pins`·`hidden`·`image`(PUT/DELETE), `/img`, `/events` → 행 4, 6, 7, 9, 10, 14.
  - manifest: build 1, action 1(`open`), pane 2(`grid`, `lazygit`). `[[events]]`·`[[startup]]`은 없다 → 행 1, 7.
- 문서와 구현의 차이:
  - `AGENTS.md` HTTP API 표는 `POST /api/open`을 "tmux window"로, `GET /events`를 `config`·`repos`로만 적었다. 구현은 `OpenInTerminal`로 herdr도 고르고(`server.go`, `tmux.go`), page는 `agents`·`issues`·`update` event도 받는다(`index.html:connect`). (코드 확인)
  - `AGENTS.md`는 open action이 title이 `RepoDash`인 tab을 찾는다고 적었지만, 코드는 pane의 label 또는 title을 본다(`jump.go:HerdrOpenTUI`). (코드 확인)
- 미탐색: **테스트(`*_test.go`) 전부**, **`index.html` 본문 대부분**, `internal/tui`의 `appearance.go`·`dialog.go`·`news.go`·`tui_color.go`·`tui_data.go` 본문과 `tui_view.go`의 카드·inspector 그리기, `server/notes.go`·`image.go` 본문, `internal/core`의 `language.go`·`tuiprefs.go`·`hidden.go`·`changelog.go`·`update_unix.go`, `inspector.js`·`art.js`·`util.js` 대부분, `docs/superpowers/`(설계·계획 문서), `CHANGELOG.md`. `scripts/demo-repos.sh`는 README screenshot용 repo 생성 script라 머리 부분만 읽었고 행으로 만들지 않았다. herdr와 desktop app의 원본·실제 동작은 확인하지 않았다.

---

## 3. 구조 해설 (herdr와의 연동)

읽는 순서: `herdr-plugin.toml` → `internal/core/jump.go` → `internal/core/herdr.go` → `internal/tui/tui.go:Run` → `tui_view.go:View` → (desktop) `herdr-app/mods/repodash/main.js`.

### 3.1 manifest: 무엇을 어디에 띄우나 (코드 확인: `herdr-plugin.toml`)

| 선언 | 내용 |
|---|---|
| `[[build]]` | `sh scripts/herdr-build.sh` |
| `[[actions]] open` | `contexts = ["global"]`, `./repodash -herdr-open` |
| `[[panes]] grid` | `placement = "tab"`, `./repodash -tui` |
| `[[panes]] lazygit` | `placement = "popup"`, 90% × 90%, `lazygit` |

- build hook은 Go가 있으면 source build, 없으면 `PREFIX="$PWD" sh install.sh`로 **latest release binary**를 받는다. 따라서 Go가 없는 기기에서는 link한 source와 binary version이 다를 수 있다(`추론`). 이 경로는 `install.sh` 끝의 `-install-desktop`까지 실행하므로, `REPODASH_DESKTOP=0`이 아니면 plugin 설치만으로 desktop app 폴더가 있을 때 mod가 복사된다(`코드 확인`: `herdr-build.sh`, `install.sh`).
- event hook이 없다. agent 상태는 dashboard가 떠 있는 동안 polling으로 가져온다. (`코드 확인`)
- key binding은 manifest가 아니라 사용자의 `config.toml` `[[keys.command]]`(`type = "plugin_action"`)로 건다(README).

### 3.2 열기: action → tab 재사용 (코드 확인: `jump.go:HerdrOpenTUI`)

1. `herdr pane list`에서 `label` 또는 `terminal_title_stripped`가 `RepoDash`인 pane을 찾으면 `workspace focus`, `tab focus`로 끝낸다. title은 TUI가 `View`에서 `WindowTitle`로 설정한다.
2. 없으면 `herdr plugin pane open --plugin repodash --entrypoint grid --placement tab --cwd <home> --focus`. cwd를 home으로 두는 이유는 RepoDash tab이 어떤 repo 카드와도 매칭되지 않게 하기 위해서다(주석).
3. `--focus`만으로 tab이 전환되지 않는다는 주석에 따라, 응답의 `result.plugin_pane.pane` id로 다시 focus한다.

### 3.3 herdr 호출: CLI만 사용 (코드 확인: `herdr.go`, `jump.go`)

Go 코드는 `herdr` binary를 `exec`하고(5초 timeout) socket에 직접 붙지 않는다.

| 호출 | 용도 |
|---|---|
| `pane list` | agent 상태·cwd 수집, tab 찾기, server 실행 여부 판정 |
| `workspace focus`, `tab focus` | 기존 pane으로 이동 |
| `workspace create --cwd --label --focus` | repo workspace 생성 |
| `plugin pane open` | `grid` tab 열기, `lazygit` popup 열기(`--cwd` = repo) |

- 상태 매핑: `working`→busy, `blocked`→waiting, `idle`·`done`→idle, 그 외는 표시 없음. 한 repo의 여러 pane은 waiting > busy > idle. `cwd`와 `foreground_cwd`가 repo 폴더 또는 그 아래면 그 repo의 것이다(`herdrPanes`, `AgentState`).
- 환경변수: `HERDR_PANE_ID`나 `HERDR_ENV`가 있으면 "herdr 안"으로 보고, 이동 대상을 herdr로 고정하고 `L`을 popup으로 연다. `HERDR_ENV`만 있으면 popup 안으로 판단해 이동 후 TUI를 종료한다(`InHerdr`, `InHerdrPopup`, `tui.go:Run`). herdr가 이렇게 넣는다는 것은 코드의 가정이다(`미확인`).

### 3.4 pane 안의 화면 구성 (코드 확인: `tui.go`, `tui_view.go`)

herdr는 pane만 제공하고 화면 전체는 Bubble Tea process가 문자열로 그린다(alt screen, `MouseModeCellMotion`).

- `View`: top bar + (hidden view일 때 strip) + body(card grid │ 구분선 │ inspector) + footer. help와 좁은 화면의 inspector는 body를 통째로 바꾸고, note dialog·appearance menu·What's new는 body 위에 겹쳐 그린다.
- `gridLayout`: 폭 → column 수·card 폭·inspector 폭을 계산하는 순수 함수.
- 데이터 흐름: `tuiDeps`에 주입한 함수를 `tea.Cmd`로 돌려 `scanMsg`·`panesMsg`·`issuesMsg`를 받는다. tick은 scan(설정 간격, 기본 15초), panes 1초(설정 reload 겸), issues 30초(화면에 cache 반영. 실제 조회는 별도 goroutine에서 5분 간격), spinner 120 ms(busy repo가 보일 때만).
- TUI는 web server 없이 core를 직접 부른다. [dashboard 구성 비교](../dashboard-composition.md)의 "issue 30초"는 cache 반영 tick이고 GitHub 조회 간격이 아니다.

### 3.5 Herdr desktop app mod: terminal이 아닌 화면

`herdr-plugin.toml`과 별개의 확장 지점이다. mod 코드는 `코드 확인`, app API의 동작은 `미확인`.

- 설치: binary에 embed한 파일을 `$HERDR_APP_HOME` 또는 `~/.config/herdr-app`(WSL은 Windows 사용자 폴더)의 `mods/repodash/`에 복사하고 `config.json`에 `bin`·`args`·`url`을 넣는다.
- 표시: `mod.json`의 dialog overlay(0.94 × 0.92). 하나의 `View` class가 `props().part`로 dash, nav tile, look, notes 등 여러 사본을 겸한다.
- layout: `layout.clone`으로 복사본을 만들고 그 복사본만 `layout.set`. sidebar에 nav block을 넣고, 자체 layout에서는 active tab block을 `view` stack(dash / main)으로 감싸 `layout.select`로 전환한다.
- 데이터: 카드가 보일 때 15초마다 `POST /api/refresh` → `GET /api/repos`, `/api/config`. 응답이 없으면 `hc run --bg … <bin> -web -no-open`(60초 내 중복 시도 없음). agent 상태와 space는 app의 `agents()`·`panes()`·`spaces()`를 쓰고, 없으면 server가 본 상태를 대신 쓴다.
- 조작: 이동은 `run("space.select")` / `run("space.new")`(CLI 아님). lazygit은 `hc run`으로 만든 terminal을 `openOverlay` layout의 `{ terminal: addr }` block에 넣는다.
- issue는 HTTP가 아니라 `exec`로 `issues.json` cache를 읽는다. server는 SSE client가 있을 때만 issue를 조회하고(`hub.go:run`) mod에서는 `/events` 구독을 찾지 못했으므로(`grep -rnE 'EventSource|/events' herdr-app/mods` 결과 없음), mod만 쓰면 cache가 갱신되지 않을 수 있다(`추론`, TUI나 browser가 cache를 써야 갱신).

### 3.6 dashboard를 만들 때 가져갈 구조

core(수집·분류) 하나에 화면 세 개(TUI는 직접 호출, web·mod는 HTTP), herdr에는 "action 하나 + tab pane 하나 + popup pane 하나"만 선언하고 나머지는 CLI 호출로 처리한다.

**미확인 영역**: herdr의 popup·tab 동작, `pane list`·`plugin pane open` 응답의 실제 schema, desktop app mod API, 마우스 조작의 실제 동작.

---

## 5. 다음 작업 및 연계 링크

- **기능 스펙**: 작성 안 함(주제 폴더 규칙).
- **비교**: [dashboard 화면 구성 방식](../dashboard-composition.md), [GUIDE](../../GUIDE.md).

- [Q1. lazygit·note·cover, agent 상태·context, workspace 이동](questions/q1-card-features.md)
