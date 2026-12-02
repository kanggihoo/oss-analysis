---
sha:
  repodash: "f0ac782cf81c075623195494c6c4c3e81c9de3df"
  visor: "73040e2b0d5d02d143888d010e5ee34c0b8d9e19"
  zoetrope: "b1f31dd26bd4e9e513885e39edb78d0850a5d1fe"
created: 2026-12-01
updated: 2026-12-01
sources:
  - repodash/herdr-plugin.toml
  - repodash/internal/core/herdr.go
  - repodash/internal/core/jump.go
  - repodash/internal/tui/tui_view.go
  - repodash/herdr-app/mods/repodash/main.js
  - visor/herdr/herdr-plugin.toml
  - visor/herdr/toggle-visor.sh
  - visor/internal/layout/layout.go
  - visor/docs/adr/0001-host-drawn-out-of-process-plugins.md
  - zoetrope/herdr-plugin/herdr-plugin.toml
  - zoetrope/herdr-plugin/herdr/pane.sh
  - zoetrope/src/tui.rs
---

# herdr에서 dashboard 화면을 구성하는 방식 (repodash, visor, zoetrope)

코드만 읽었다. 설치·실행은 하지 않았다. 경로는 `herdr-plugin/repos/` 기준.

## 1. 결론

TUI 방식의 세 plugin 모두 **herdr가 화면을 그려 주지 않는다**. plugin은 manifest에 "어떤 명령을 어디에 띄울지"를 선언하고, herdr는 그 위치에 pane(terminal)을 만들어 명령을 실행한다. 카드·표·그래프는 그 process가 자기 TUI library로 terminal에 그린다. `코드 확인`

```text
key / command palette
  └─ [[actions]] command        (headless로 실행)
       └─ herdr plugin pane open --plugin <id> --entrypoint <pane id> [--placement ...]
            └─ [[panes]] command (새 pane 안에서 실행되는 TUI. 화면 전체를 이 process가 그린다)
```

예외는 repodash의 Herdr desktop app mod다(4절). JavaScript로 desktop app의 layout 안에 native UI를 넣는다.

## 2. 어디에 띄우나: placement

| placement | 사용처 | 동작 (각 repo의 주석·README 설명) |
|---|---|---|
| `overlay` | visor, zoetrope 기본 | 현재 tab 위에 덮는 임시 zoomed pane. 닫으면 focus·zoom 복원. visor README: sidebar는 계속 쓸 수 있다 |
| `tab` | repodash `grid`, zoetrope `open-tab` | 전용 tab. 계속 유지 |
| `split` | zoetrope `open-split` | agent pane 옆에 나란히 |
| `popup` | repodash `lazygit`(90%×90%) | 닫기 전까지 모든 입력을 가져가고 sidebar를 덮는다. dashboard 본체에는 쓰지 않았다 |

선언과 호출은 `코드 확인`, placement별 herdr 화면 동작은 herdr 원본을 확인하지 않아 `추론`.

근거: `repodash/herdr-plugin.toml:20-36`, `visor/herdr/herdr-plugin.toml:11-14`, `visor/README.md` "herdr" 절, `zoetrope/herdr-plugin/herdr-plugin.toml:33-60`, `zoetrope/herdr-plugin/README.md:44`.

key binding은 manifest에 넣을 수 없어 사용자 `~/.config/herdr/config.toml`의 `[[keys.command]]`로 건다. visor는 README로 안내하고, zoetrope는 `setup-keys` action이 config에 block을 써 넣고 `herdr config check` 실패 시 되돌린다(`zoetrope/herdr-plugin/herdr/keys.sh`). `코드 확인`

## 3. plugin별 구성

### 3.1 repodash: 전용 tab 하나를 재사용

1. `open` action이 `repodash -herdr-open`을 실행한다.
2. `HerdrOpenTUI`가 `herdr pane list`에서 label이나 title이 RepoDash인 pane을 찾으면 그 workspace·tab으로 focus만 옮긴다. 없으면 `plugin pane open --entrypoint grid --placement tab` 후 반환된 id로 다시 focus한다(`--focus`만으로는 tab이 전환되지 않는다는 주석). cwd는 home이다(repo card와 겹치지 않게). `repodash/internal/core/jump.go:83`
3. pane 안의 `repodash -tui`가 Bubble Tea v2 + Lip Gloss로 그린다. alt screen, mouse 사용.
   - 화면: top bar + (숨긴 repo strip) + card grid │ inspector + footer. dialog는 body 위에 문자열로 덮는다. `tui_view.go:1229`
   - grid: `gridLayout`이 폭에서 column 수·card 폭·inspector 폭을 계산하는 순수 함수다. 좁으면 inspector는 full screen. `tui_view.go:125`
   - 갱신: 종류별 tick. git scan은 설정 간격(기본 15초), herdr pane 상태 1초, issue cache 반영 30초(GitHub 조회는 5분 간격, `internal/core/issues.go:23`). spinner tick은 busy인 agent가 있을 때만 돈다. `tui.go:458`
4. herdr 데이터는 CLI로만 가져온다(`exec herdr ...`, 5초 timeout). `pane list`의 `agent_status`와 `cwd`를 repo 경로에 맞춰 card에 표시하고, Enter는 해당 pane의 workspace·tab으로 focus하거나 `workspace create --cwd`로 새로 만든다. `herdr.go:16-100`

같은 core를 web server(`-web`, JSON API + SSE)도 쓴다. `internal/server/server.go`, `hub.go`

### 3.2 visor: overlay toggle + 자체 widget layout

1. `toggle` action(`toggle-visor.sh`)이 pane id를 `$HERDR_PLUGIN_STATE_DIR/pane`에 저장한다. 현재 tab에 열려 있으면 닫고, 다른 tab에 있으면 닫고 여기에 다시 연다. 결과: key 하나로 열고 닫기. `코드 확인`
2. pane command는 `visor` 그 자체다. herdr 없이도 도는 TUI(Bubble Tea v2)이고, herdr plugin은 설치 script·pane·toggle뿐이다. `HERDR_PANE_ID`가 있으면 `herdr pane input --current --right-click pane`으로 우클릭을 가져오고 종료할 때 되돌린다(`internal/cli/cli.go:197-201`).
3. dashboard 조립:
   - `~/.config/visor/config.toml`(사람이 씀): `[[widget]]` block으로 widget과 설정.
   - `layout.json`(visor가 씀): 가중치를 가진 row → cell, cell은 widget 또는 row를 다시 품는 stack. 기본값은 3행(clock·calendar·meetings / tasks·reminders·notes·cpu / prs·jira·weather). `internal/layout/layout.go:15-70`
   - `layout.Compute`가 (layout, terminal 크기)에서 tile과 hit zone을 함께 계산해 그리기와 mouse 판정이 어긋나지 않게 한다. `internal/layout/frame.go:93`
4. widget 확장 (herdr plugin과는 별개의 visor plugin):
   - `script` widget: shell command를 주기 실행(기본 1분), JSON 배열이나 text 출력이 곧 widget. `internal/widgets/script/script.go`
   - 외부 plugin: `visor-plugin.toml` + 상주 process, stdio JSON-RPC 2.0(`initialize`, `widget/refresh`, `action/invoke`, `action/choices`). **plugin은 데이터만 보내고 그리기는 host가** 한다. sandbox는 없다. `docs/adr/0001-*.md`, `internal/plugin/plugin.go:287`

### 3.3 zoetrope: 호출한 agent pane에 붙는 viewer

1. action(`pane.sh open <placement>`)은 focus된 pane이 label `zoetrope`이고 agent가 없으면 닫고(toggle), 아니면 `plugin pane open --entrypoint graph --placement <overlay|split|tab>`.
2. pane command `open.sh` → `resolve.sh`: `HERDR_PLUGIN_CONTEXT_JSON`의 `focused_pane_id`로 `herdr pane get`을 호출해 `agent_session`(agent, session id)을 얻는다. `HERDR_PANE_ID`는 새로 열린 plugin pane 자신이라 쓰지 않는다. herdr에 session id가 없으면 `herdr integration install` 안내를 pane에 출력하고 Enter를 기다린다.
3. `zoe --provider <agent> --follow <id>`가 transcript를 읽어 ratatui + rataflow로 graph를 그린다. 16ms tick. `src/tui.rs:22`, `src/tailer/`

## 4. 예외: repodash의 Herdr desktop app mod

terminal pane이 아니라 desktop app(`~/.config/herdr-app`)의 mod 폴더에 JavaScript를 복사하는 방식이다(`repodash -install-desktop`). `herdr-plugin.toml`과 무관한 별도 확장 지점이다. mod 코드는 `코드 확인`, desktop app API의 실제 동작과 이 기기에서의 사용 가능 여부는 `미확인`.

- `mod.json`: dialog overlay(폭 0.94, 높이 0.92).
- UI: `gpui-kit`/`gpui-base`의 `div`·`image` 등으로 `View` class의 `render`를 구현. `props().part`로 한 mod가 card 화면, sidebar tile, popup들을 겸한다.
- layout: 기존 layout을 고치지 않고 `layout.clone` → 복사본만 `layout.set`. active tab block을 `stack`(card 화면 / terminal)으로 바꾸고 `layout.select`로 전환, sidebar에는 tile block을 넣는다. `main.js:83-150`
- 데이터: `repodash -web`의 HTTP API를 가져오고, 응답이 없으면 server를 pane 없는 terminal로 띄운다. agent 상태는 app의 `agents()`·`panes()`.
- terminal 끼워 넣기: lazygit을 `openOverlay`의 layout 안 `{ terminal: addr }` block으로 표시. `main.js:486`

## 5. 마우스 조작

세 TUI 모두 terminal mouse event를 받아 처리한다. 아래 동작은 event 처리 코드나 README에 근거하고, herdr pane 안에서의 실제 동작은 `미확인`(실행 안 함).

| | 마우스 동작 | 근거 | 검증 |
|---|---|---|---|
| repodash | card click 선택, double click으로 해당 workspace 이동, wheel scroll, top bar click, inspector click·경계 drag | `internal/tui/tui.go:674-710`, `tui_view.go:474-535` | `코드 확인` |
| visor | widget 제목 drag 이동, 경계 drag resize, wheel scroll, item 우클릭 Action menu, hover 표시 | `internal/host/mouse.go:41-95`, `README.md:127` | `코드 확인` |
| zoetrope | graph의 pan·zoom, agent click 상세, timeline scrubber drag | `src/handler.rs:23-50`, `README.md:146-200` (pan·zoom·click은 rataflow에 위임) | scrubber·위임은 `코드 확인`, 개별 graph 동작은 README |

- TUI 쪽에서 켜야 한다: Bubble Tea는 `MouseMode`(repodash `tui_view.go:1301`), crossterm은 `EnableMouseCapture`(zoetrope `src/tui.rs:41`).
- click 좌표는 문자 cell 단위이고, 어느 요소를 눌렀는지는 app이 직접 계산한다(repodash `cardAt`, visor `Hit`).
- 우클릭은 기본적으로 herdr 자체 menu 몫이다. visor는 `herdr pane input --current --right-click pane`으로 가져오고 종료 시 되돌린다(`internal/cli/cli.go:294`). popup은 `HERDR_PANE_ID`가 없어 이 방법이 안 된다(`cli.go:197` 주석).

## 6. 직접 만들 때

- 최소 구성: `herdr-plugin.toml`에 `[[panes]]` 1개(command = 아무 TUI나 script) + 여는 `[[actions]]` 1개 + 사용자 key binding. visor의 manifest와 toggle script(약 25줄)가 그대로 본보기다.
- 잠깐 보는 화면은 `overlay`, 띄워 두는 화면은 `tab`(repodash의 "있으면 focus" 방식).
- 위젯 조립만 원하면 새 plugin 없이 visor의 `script` widget이나 JSON-RPC plugin으로 충분하다.
- repodash는 license file이 없다(tracked file에 LICENSE 없음). 코드를 가져다 쓰지 말고 구조만 참고한다. visor·zoetrope는 MIT.
