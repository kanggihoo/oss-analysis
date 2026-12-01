---
sha: "73040e2b0d5d02d143888d010e5ee34c0b8d9e19"
created: 2026-12-01
updated: 2026-12-01
summary: "PR·Jira·일정 등 widget을 조립해 한 화면에 그리는 terminal dashboard이며 herdr plugin으로 overlay pane에 열고 닫는다"
tags: [herdr-plugin, terminal-dashboard, widget-layout, bubble-tea, json-rpc-plugin]
sources:
  - LICENSE
  - README.md
  - go.mod
  - .goreleaser.yaml
  - herdr/herdr-plugin.toml
  - herdr/toggle-visor.sh
  - herdr/install-visor.sh
  - herdr/manifest_test.go
  - skills/visor-configure/SKILL.md
  - skills/skills.go
  - docs/adr/0003-hand-owned-config-machine-owned-layout.md
  - docs/adr/0004-upgrades-go-through-whatever-installed-visor.md
  - cmd/visor/main.go
  - cmd/visor-weather/main.go
  - internal/cli/cli.go
  - internal/cli/plugin.go
  - internal/cli/plugincmd.go
  - internal/cli/skills.go
  - internal/cli/upgrade.go
  - internal/cli/auth.go
  - internal/closekey/closekey.go
  - internal/config/config.go
  - internal/config/edit.go
  - internal/layout/layout.go
  - internal/layout/frame.go
  - internal/layout/store.go
  - internal/host/host.go
  - internal/host/focus.go
  - internal/host/mouse.go
  - internal/host/arrange.go
  - internal/host/actions.go
  - internal/host/schedule.go
  - internal/host/cache.go
  - internal/host/reload.go
  - internal/host/plugins.go
  - internal/host/bundled.go
  - internal/host/builtins.go
  - internal/widget/widget.go
  - internal/render/screen.go
  - internal/render/render.go
  - internal/shell/shell.go
  - internal/paths/paths.go
  - internal/cache/cache.go
  - internal/plugin/plugin.go
  - internal/plugin/conn.go
  - internal/plugin/wire.go
  - internal/plugin/schema.go
  - internal/plugin/manifest.go
  - internal/plugin/secrets.go
  - internal/plugin/check.go
  - internal/plugin/install/install.go
  - internal/widgets/clock/clock.go
  - internal/widgets/cpu/cpu.go
  - internal/widgets/script/script.go
  - internal/widgets/prs/prs.go
  - internal/widgets/prs/token.go
  - internal/widgets/jira/jira.go
  - internal/widgets/tasks/tasks.go
  - internal/widgets/notes/notes.go
  - internal/widgets/meetings/meetings.go
  - internal/widgets/reminders/reminders.go
  - internal/weather/visor-plugin.toml
  - internal/demo/demo.go
  - internal/skills/skills.go
  - internal/upgrade/check.go
  - internal/theme/theme.go
---

# visor Analysis Overview

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/oronbz/visor` (branch `main`, 기준 SHA의 커밋일 2026-11-18, `herdr-plugin/repos.lock.tsv`)
- **작업트리 상태**: Clean (`git status --short` 출력 없음, 2026-12-01)
- **분석 목적**: herdr에서 dashboard 화면을 구성하는 방식 파악. 설치·빌드·실행 없이 코드만 읽었다. 세 plugin 비교는 [dashboard 화면 구성 방식](../dashboard-composition.md)에 있다.
- **라이선스**: MIT License, `Copyright (c) 2026 Oron Ben Zvi` — `LICENSE`. `git ls-files | grep -iE 'licen|copying'` 결과는 이 파일 하나다. 별도로 `internal/weather/zone1970.tab`은 파일 머리에 public domain(tzdb)이라고 적혀 있다. 의존 module의 라이선스는 확인하지 않았다. (코드 확인)
- **분석 대상 제품**: 추적 파일 285개, Go module `github.com/oronbz/visor`. 배포 단위는 (1) `visor` binary(`cmd/visor`), (2) 함께 배포하는 날씨 plugin `visor-weather`(`cmd/visor-weather`), (3) herdr plugin(`herdr/`, manifest version 0.2.0, `min_herdr_version` 0.8.0), (4) binary에 embed되는 agent skill 2개(`skills/`), (5) 홍보 영상 소스(`promo/`, 열지 않음).
- **스펙 범위**: 작성 안 함(주제 폴더 규칙) · 제외: 모든 행

---

## 2. 프로젝트 개요

visor는 일정, 리뷰 대기 PR, Jira issue, task, 시스템 상태, 날씨 등을 **widget** tile로 한 terminal 화면에 모으고, 그 자리에서 행동(PR approve, issue transition, task 완료 등)하게 하는 TUI다. herdr 전용 프로그램이 아니다. herdr 쪽에 있는 것은 설치 script, pane 선언, toggle action, 그리고 binary 안의 우클릭 전환과 `--close-key`뿐이다. (코드 확인)

용어: *host*는 화면·입력·schedule을 가진 visor 본체(`internal/host`), *Widget type*은 widget의 종류, *Payload*는 widget이 "무엇을 보여 줄지" 선언한 데이터, *visor plugin*은 widget type을 추가하는 외부 process다. **visor plugin과 herdr plugin은 서로 다른 것이다.**

### Feature map

| 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|
| 1. herdr 설치와 toggle | `herdr plugin install oronbz/visor/herdr` → brew 설치. `visor.toggle` → 현재 tab에 overlay pane 열기/닫기. 제외: herdr 쪽 실행 | `herdr/herdr-plugin.toml`, `herdr/toggle-visor.sh`, `herdr/install-visor.sh` | 2 | 핵심 | — / 미작성 | 코드 확인(manifest·script). herdr의 해석·화면 동작은 미확인 |
| 2. TUI 실행과 종료 | `visor`, `--config`, `--close-key`, `--version`. herdr pane 안이면 우클릭을 가져왔다가 종료 시 반환. SIGHUP 정리 | `internal/cli/cli.go:Run`, `runTUI`, `herdrRightClick`; `internal/closekey/closekey.go:Parse` | 3 | 핵심 | — / 미작성 | 코드 확인 |
| 3. 화면 조립과 그리기 | 가중치 row/cell(stack 중첩) layout → tile 좌표와 hit zone → Payload를 문자열 layer로 그림. 너무 작으면 안내 문구 | `internal/layout/layout.go:Default`, `Join`; `frame.go:Compute`; `internal/host/host.go:View`, `scene`; `internal/render/render.go:Draw`, `screen.go:Screen.Frame` | 없음 | 핵심 | — / 미작성 | 코드 확인(list·live·image 본문 그리기는 미확인) |
| 4. keyboard·mouse 탐색 | focus 이동, `1`-`9`, item 선택, `?`, `ctrl+k` palette, `.`/우클릭 menu, wheel, double click, hint click | `internal/host/focus.go:keys`, `Model.key`; `mouse.go:mouseMsg`, `press` | 3 | 핵심 | — / 미작성 | 코드 확인(palette·menu 내부는 추론) |
| 5. 배치 편집과 저장 | `m` 이동·크기(`enter` 저장, `esc` 취소), 제목·경계 drag, `w` 숨김, `layout.json` atomic 저장·다른 instance 변경 반영 | `host/arrange.go:arrangeKey`, `saveLayout`; `mouse.go:dragTo`, `release`; `layout/store.go:Save`; `host/reload.go:reloadLayout` | 3 | 핵심 | — / 미작성 | 코드 확인(`layout/arrange.go`의 이동 알고리즘과 picker는 미확인) |
| 6. 설정과 reload | `config.toml`의 `[[widget]]`·`[[plugin]]`·theme, `config default`/`init`, Add/Remove Widget의 text 편집, 저장 시 자동 reload | `internal/config/config.go:Load`, `edit.go:Editor.Edit`; `host/reload.go:reloadConfig`; `cli.go:configInit` | 3 | 핵심 | — / 미작성 | 코드 확인(reference 생성·줄 번호 오류 세부는 미확인) |
| 7. widget 갱신·cache·상태 | 주기 refresh, `ctrl+r`, rate limit pause, sleep 복귀, push update, disk cache를 instance 간 공유 | `host/schedule.go:begin`, `refreshed`, `woke`; `host/cache.go:fetchCached`; `internal/cache/cache.go:Key` | 3 | 핵심 | — / 미작성 | 코드 확인(backoff·jitter·watcher 구현은 추론) |
| 8. Action 실행 | item/widget Action, confirm·text·secret·choice·inline 입력, open·copy, `$EDITOR`, 사용자 `actions` shell template | `host/actions.go:actions`, `run`, `invoke`, `acted`; `internal/shell/shell.go:Run` | 3, 7 | 핵심 | — / 미작성 | 코드 확인(template 치환·editor overlay는 추론) |
| 9. built-in widget 패밀리 | clock, calendar, tasks, notes, cpu, prs, jira, meetings·reminders(macOS만) | `host/host.go:Builtins`, `builtins.go:macOnly`; `internal/widgets/<name>/`의 `Type`, `Refresh`, `Invoke` | 7, 8 | 핵심 | — / 미작성 | 코드 확인(등록, clock·tasks·prs·jira·cpu·meetings·reminders의 주요 함수). calendar·notes 대부분, EventKit adapter는 미확인 |
| 10. script widget | shell command 주기 실행 → JSON 배열은 list, `{"lines":[…]}`·text는 줄. opt-in | `internal/widgets/script/script.go:Type`, `parse`, `items` | 7 | 핵심 | — / 미작성 | 코드 확인 |
| 11. visor plugin runtime (JSON-RPC, 날씨 포함) | manifest 발견 → 상주 process → `initialize`, `widget/*`, `action/*`; crash 재시작; keyring secret | `internal/plugin/plugin.go:provide`, `connect`, `ended`; `conn.go`, `wire.go`; `host/plugins.go:loadConfig`, `bundled.go:bundled`; `internal/weather/visor-plugin.toml` | 7, 8 | 핵심 | — / 미작성 | 코드 확인. 날씨 server 구현(`internal/weather/server.go` 등)은 미확인 |
| 12. plugin 관리·작성 CLI | `plugin install/update/uninstall/list`(trust 확인 후 build), `plugin schema/check` | `internal/cli/plugincmd.go:pluginCommand`, `plugin.go:pluginManage`; `plugin/install/install.go:Install`; `plugin/check.go:Check` | 11 | 부속 | — / 미작성 | 코드 확인(GitHub fetch 구현과 trust prompt 문구는 미확인) |
| 13. 인증 | `auth jira`와 TUI setup flow, GitHub token(env·`gh`·keyring) | `internal/cli/auth.go:authJira`; `widgets/prs/token.go:token` | 8 | 부속 | — / 미작성 | 코드 확인(`jira/setup.go`·`jira/token.go` 흐름은 추론) |
| 14. agent skill 설치 | `skills install/uninstall`, 실행 시 version에 맞춰 갱신 | `internal/cli/skills.go`; `internal/skills/skills.go:Refresh`, `Uninstall` | 6 | 부속 | — / 미작성 | 코드 확인(install 본문은 추론) |
| 15. upgrade | release check, popup·footer pill, `U`, `visor upgrade`; Homebrew면 실행, 아니면 명령·page 안내 | `internal/cli/upgrade.go:upgradeCommand`; `internal/upgrade/check.go:Check`; `host/upgrade.go` | 4 | 부속 | — / 미작성 | 코드 확인(CLI·check). TUI popup 흐름과 설치 방식 판별은 추론 |
| 16. demo | `visor demo`: temp dir, 가짜 GitHub·Jira loopback server, memory keyring·EventKit | `internal/demo/demo.go:New`, `lay`, `serve` | 2 | 부속 | — / 미작성 | 코드 확인(생성·배선). 가짜 데이터와 격리 완전성은 미확인 |

**공유 계약** (기능 개수에 넣지 않음)

| 계약 | 쓰는 기능 | 진입점·처음 읽을 코드 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|
| Widget contract: `Type`, `Payload`(`Lines` 또는 `Columns`+`Items`), `Action`, `Refresh`/`Invoke`/push | 3, 7~11 | `internal/widget/widget.go` | — / 미작성 | 코드 확인 |
| plugin manifest·protocol JSON Schema, 색은 theme token 이름만 | 11, 12 | `internal/plugin/schema/`, `schema.go:Validate`, `theme/theme.go:Token.UnmarshalText` | — / 미작성 | 코드 확인(loader·검증 호출). schema JSON 본문은 미확인 |
| XDG 경로: config·data·cache | 5~7, 11, 12, 15 | `internal/paths/paths.go:Resolve` | — / 미작성 | 코드 확인 |

**대조한 범위와 미탐색 영역**
- 대조: `cli.go`의 `usage`와 `Run` 분기(`--config`, `--close-key`, `--version`, `demo`, `config default|init`, `auth jira`, `plugin install|update|uninstall|list|schema|check`, `skills install|uninstall`, `upgrade`) → 2, 6, 12~16행. `focus.go:keys` → 4, 5, 7, 8, 15행. `host.Builtins`+`macOnly`+script+bundled weather → 9~11행. herdr manifest의 `[[build]]`·`[[panes]]`·`[[actions]]` 각 1개 → 1행. README의 Configure·Plugins·herdr·Update·Agent skills 절. HTTP route를 공개하는 제품 기능은 위 읽기 범위에서 보지 못했다(demo의 loopback server만 확인).
- 문서와 구현의 차이: README 도입부의 "what's playing"은 built-in이 아니다. `nowplaying`은 외부 repo `oronbz/visor-plugins`의 official plugin이고 따로 설치한다(README "Official Plugins", `host.Builtins`에 없음). README의 popup 예시는 `--close-key`를 2개, skill 예시는 1개 준다.
- 미탐색: **`*_test.go`(`manifest_test.go` 앞부분 제외), `internal/hosttest`, `internal/ports`의 OS adapter(EventKit·watcher·system), `internal/render`의 list·live·image·digits, `host/images.go`(terminal image 전송), `internal/weather` Go 코드, `internal/demo` 데이터, `promo/`, `scripts/`, CI, `docs/media`**. 외부 repo `oronbz/visor-plugins`는 clone하지 않았다.

---

## 3. 구조 해설

주제 폴더 규칙에 따라 diagram 없이 글로 쓴다.

**읽는 순서**: `herdr/herdr-plugin.toml` → `toggle-visor.sh` → `cli.go:Run` → `host.go:New`/`View` → `layout/frame.go:Compute` → `widget/widget.go` → `host/schedule.go` → `plugin/plugin.go`.

### 3.1 herdr와의 연동

**manifest** (`herdr/herdr-plugin.toml`, 코드 확인)
- `[[build]]`: `bash install-visor.sh`. PATH에 `visor`가 있으면 끝낸다. 없으면 brew를 PATH와 고정 후보 경로에서 찾아 `brew install oronbz/tap/visor`를 실행한다. upgrade는 하지 않는다. brew가 없으면 안내 후 실패한다.
- `[[panes]]`: id `visor`, `placement = "overlay"`, `command = ["visor"]`. wrapper 없이 binary를 직접 실행한다.
- `[[actions]]`: id `toggle`, `contexts = ["global"]`, `bash toggle-visor.sh`.
- 이 manifest에는 `[[events]]`가 없다. key binding도 없고, 사용자가 herdr의 `config.toml`에 `type = "plugin_action"`, `command = "visor.toggle"`을 직접 넣는다(README, `visor-configure` skill).

**toggle** (`toggle-visor.sh`, 코드 확인)
1. `$HERDR_PLUGIN_STATE_DIR/pane`에 저장된 pane id가 있으면 읽고 파일을 지운다.
2. `herdr pane get <id>`가 성공하면 `herdr plugin pane close <id>`. 응답의 `tab_id`가 `$HERDR_TAB_ID`와 같으면 종료한다(닫기). 다르면 3으로 간다(현재 tab으로 옮기기). `q`로 이미 끝난 pane은 `pane get`이 실패해 바로 3으로 간다.
3. `herdr plugin pane open --plugin "$HERDR_PLUGIN_ID" --entrypoint visor`. `--placement`를 주지 않으므로 manifest의 overlay가 쓰인다고 본다(추론). 출력에서 `sed`로 `pane_id`를 뽑아 저장하고, 없으면 실패한다.

state 파일은 하나라 toggle이 추적하는 visor pane은 한 개다(코드 확인). 여러 herdr session이 이 directory를 공유하는지는 미확인이다.

**CLI·소켓 호출**
- binary가 herdr를 부르는 곳은 `herdr pane input --current --right-click pane|herdr`다(`cli.go:herdrRightClick`, 2초 timeout, 오류 무시). `HERDR_PANE_ID`가 있을 때만 실행하고 종료 시 `defer`로 되돌린다. 실행 파일은 `HERDR_BIN_PATH`, 없으면 `herdr`. (코드 확인)
- 기준 SHA에서 `git grep -nE 'HERDR_[A-Z_]+|herdr\.sock' -- . ':!*_test.go' ':!docs'` 결과는 위 `cli.go`와 `toggle-visor.sh`의 환경변수뿐이다. 이 범위에서 herdr socket 직접 접속이나 agent·pane 상태를 읽어 widget에 쓰는 코드는 찾지 못했다. 사용자의 script·plugin이 실행 중에 부르는 것은 이 검색이 잡지 못한다. (코드 확인, 범위 한정)
- plugin process는 visor의 환경을 상속하고(`plugin.go:spawn`), script와 custom Action도 `sh -c`로 실행되며 환경을 바꾸지 않는다(`shell.go:Run`). 따라서 `HERDR_*`가 있으면 script widget에서 `herdr` CLI를 불러 agent 목록 같은 widget을 만들 수 있을 것이다(추론, 실행 안 함).

**plugin 없이 쓰는 방식**: herdr `type = "popup"` binding으로 `visor --close-key ...`를 실행하거나 일반 tab에서 `visor`를 돌린다. popup은 모든 입력을 가져가므로 visor가 herdr 문법의 닫기 key를 직접 해석한다(`closekey.go`). 코드 주석은 popup에 `HERDR_PANE_ID`가 없다고 가정한다. herdr 쪽 사실 여부는 미확인이다.

### 3.2 화면 구성

herdr는 pane(문자 격자) 하나를 주고, 그 안의 dashboard는 전부 visor process가 그린다. tile 하나하나는 herdr pane이 아니다. (코드 확인)

**두 파일의 결합**
- `config.toml`(사람 소유): 어떤 widget이 있고 어떤 설정인지. 없거나 `[[widget]]`이 없으면 opt-in이 아닌 모든 type을 하나씩 쓴다(`config.Default`, `parse`). visor의 쓰기는 `Editor.Edit`의 text 편집으로, lock → 다시 읽기 → 수정 → 재파싱 검증 → atomic write 순서다.
- `layout.json`(visor 소유): `rows[] → widgets[](cell)`, cell은 widget id 또는 다시 `rows`를 가진 stack. 각각 `weight`가 있고 `hidden[]`이 있다. 파일이 없으면 3행 기본값(`Default`: clock·calendar·meetings / tasks·reminders·notes·cpu / prs·jira·weather).
- `Join`이 둘을 id로 맞춘다. 없는 widget은 버리고, layout에 없는 widget은 마지막 새 row에 붙인다.

**한 frame이 만들어지는 흐름**
1. `tea.WindowSizeMsg`로 terminal 크기를 받는다. footer 1줄을 뺀다.
2. `layout.Compute`가 먼저 필요한 최소 크기를 구한다(tile 최소 16×5). 부족하면 `too small (needs W×H)`만 그린다.
3. row 높이, cell 폭을 weight 비례(`split`: largest remainder, 최소값 미달은 고정 후 재분배)로 나누고 stack은 재귀한다. 같은 pass에서 `Tiles`와 `Body`·`Title`·`WidgetSeam`·`RowSeam` zone이 나온다.
4. `scene`이 tile마다 Payload를 붙이고 `Item`·`Hint` zone을 더한다. fetch하는 widget(`Source`)은 마지막 결과, 화면용 widget(`View`)은 현재 시각·tile 크기로 즉석 생성한다.
5. `render.Draw`가 border·title·상태·hint·본문을 문자열로 만든다. 입력이 같으면 이전 결과를 재사용한다(`Screen.Tile`).
6. tile을 좌표가 있는 lipgloss layer로 놓고 footer, drag ghost, picker, key map, palette, menu, overlay, popup layer를 위에 쌓는다. `Screen.Frame`은 바뀐 layer가 겹치지 않으면 해당 줄만 다시 그린다.

mouse 판정은 같은 `scene`의 zone을 `Hit`으로 조회하므로 그림과 좌표 계산의 원천이 하나다. 설정 `mouse`가 켜지면 `MouseModeAllMotion`을 쓴다.

**widget은 그리지 않는다**: widget은 Payload(줄·큰 숫자·chart·bar·image, 또는 column과 item, 그리고 Action)만 낸다. 폭이 좁으면 column `Priority`가 높은 것부터 빠지고, 색은 theme token 이름으로만 지정한다. 그래서 built-in, script, 외부 plugin이 같은 모양으로 보인다. (column 탈락 알고리즘 본문은 추론)

### 3.3 데이터가 화면에 들어오는 길

- Bubble Tea의 Elm 구조: `New` → `Init`(tick, file watch, push 대기, 시작 refresh 등) → `Update` → `View`. refresh는 `tea.Cmd`로 UI 밖에서 돌고 `refreshedMsg`로 돌아온다(`schedule.go:begin`). (코드 확인)
- fetch형 type은 `~/.cache/visor/widgets/<key>/entry.json`을 쓴다. key는 id와 type·설정·version의 hash다. 한 instance가 lock을 잡고 가져오면 다른 instance는 파일 변경으로 받는다. (코드 확인)
- watcher가 `config.toml`, `layout.json`, plugin directory, upgrade 상태, widget 파일을 감시해 바로 반영한다(`reload.go`). overlay를 닫았다 다시 여는 toggle 방식에서도 배치는 파일에, 데이터는 cache에 남는다. (코드 확인)

### 3.4 확장: script와 visor plugin

| 방식 | 작성물 | 실행 | 화면 | 근거 | 검증 수준 |
|---|---|---|---|---|---|
| script widget | `config.toml`에 command 한 줄 | 주기적 `sh -c`(Windows는 `cmd /C`), 1분 timeout, 기본 간격 1분 | JSON 배열 → key별 column, `lines` JSON·text → 줄 | `script.go`, `shell.go` | 코드 확인 |
| visor plugin | `visor-plugin.toml` + 실행 파일 | 상주 process, stdin/stdout 줄 단위 JSON-RPC 2.0 | Payload를 보내면 host가 그림 | `plugin.go`, `conn.go`, `wire.go` | 코드 확인 |

plugin 흐름: manifest 발견(data directory의 `plugins/`, `[[plugin]] path`, binary 옆의 `visor-weather`) → 필요할 때 spawn → `initialize`(protocol version 확인) → `widget/open`(설정·secret·크기) → `widget/refresh`, plugin의 `widget/update` push, 크기·focus 변화는 `widget/frame` → `action/choices`·`action/invoke` → `widget/close`. crash하면 해당 widget의 데이터를 버리고 점점 늘어나는 간격으로 재시작한다. 설치 때는 trust 확인 후에야 build step을 실행한다. process를 격리하는 코드는 `spawn`에서 보지 못했다. (코드 확인)

### 3.5 모듈별 역할

| 모듈 | 맡은 일 | 주고받는 것 | 근거 (`파일:심볼`) | 검증 수준 |
|---|---|---|---|---|
| `herdr/` | 설치, pane 선언, toggle | herdr CLI, plugin 환경변수, state 파일 | `toggle-visor.sh` | 코드 확인 |
| `internal/cli` | flag·subcommand, TUI 시작, herdr 우클릭 | argv → `host.Options` | `cli.go:Run` | 코드 확인 |
| `internal/host` | 상태, 입력, schedule, 화면 합성 | `tea.Msg` ↔ widget | `host.go:Model` | 코드 확인 |
| `internal/layout` | 배치 계산·편집·저장 | layout+크기 → tiles+zones | `frame.go:Compute` | 코드 확인 |
| `internal/render` | Payload → styled text | tile → 문자열 | `render.go:Draw` | 코드 확인(진입부), 본문 종류별은 미확인 |
| `internal/config` | TOML 읽기·검증·제한적 편집 | `config.toml` | `config.go:Load`, `edit.go:Edit` | 코드 확인 |
| `internal/widget`, `widgets/` | 계약과 구현 | Payload·Action | `widget.go:Type` | 코드 확인 |
| `internal/plugin` | 외부 process adapter | JSON-RPC | `plugin.go:Plugin` | 코드 확인 |
| `internal/cache` | fetch 결과 공유 | `entry.json`, lock | `cache.go:Store` | 코드 확인(앞부분) |

**미확인 영역**
- herdr의 실제 동작: overlay가 sidebar를 남기는지, `--right-click`, `plugin pane open` 출력 형식, 환경변수 주입, build step의 PATH. herdr 원본·실행 확인을 하지 않았다.
- `install-visor.sh`는 brew prefix에만 `visor`가 있어도 성공 처리하는데 pane command는 PATH의 `visor`다. herdr의 pane 환경 PATH에 brew bin이 없으면 실행이 실패할 수 있다(추론).
- terminal image 표시, EventKit, file watcher, 날씨 plugin 내부.

---

## 4. 질문 (Questions)

아직 없음.

---

## 5. 다음 작업 및 연계 링크

- **관련 문서**: [dashboard 화면 구성 방식](../dashboard-composition.md)
- **기능 스펙**: 작성 안 함(주제 폴더 규칙)

- [Q1. visor 화면, 조립·그리기, visor plugin runtime](questions/q1-screen-and-plugin.md)
