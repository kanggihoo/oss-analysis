---
sha: "b1f31dd26bd4e9e513885e39edb78d0850a5d1fe"
created: 2026-12-01
updated: 2026-12-01
summary: "Claude Code와 Codex 세션 transcript를 터미널이나 브라우저에서 live flow graph로 보여 주는 뷰어이며 herdr plugin으로 focus한 agent pane의 세션을 바로 연다"
tags: [herdr-plugin, session-viewer, flow-graph, tui-dashboard, transcript-replay, claude-code, codex-sessions, wasm]
sources:
  - Cargo.toml
  - LICENSE
  - README.md
  - docs/HERDR-PLUGIN.md
  - herdr-plugin/herdr-plugin.toml
  - herdr-plugin/README.md
  - herdr-plugin/herdr/ensure-zoe.sh
  - herdr-plugin/herdr/keys.sh
  - herdr-plugin/herdr/open.sh
  - herdr-plugin/herdr/pane.sh
  - herdr-plugin/herdr/resolve.sh
  - src/lib.rs
  - src/main.rs
  - src/tui.rs
  - src/handler.rs
  - src/autopilot.rs
  - src/fact.rs
  - src/provider/mod.rs
  - src/provider/harness.rs
  - src/provider/claude/discovery.rs
  - src/provider/codex/discovery.rs
  - src/provider/codex/mod.rs
  - src/provider/codex/wire.rs
  - src/tailer/mod.rs
  - src/tailer/live.rs
  - src/tailer/replay.rs
  - src/tailer/bytes.rs
  - src/state/mod.rs
  - src/state/session.rs
  - src/state/timeline.rs
  - src/state/graph.rs
  - src/ui/mod.rs
  - src/ui/nodes.rs
  - src/ui/panel.rs
  - src/ui/chips.rs
  - web/wasm/src/main.rs
  - web/src/pages/app.astro
  - web/src/components/Analytics.astro
  - web/src/content/docs/guides/usage.md
  - web/scripts/build-wasm.sh
  - web/package.json
  - .github/workflows/cd.yml
---

# zoetrope Analysis Overview

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/furkankly/zoetrope` (branch `main`, 기준 SHA의 커밋일 2026-09-11, `herdr-plugin/repos.lock.tsv`)
- **작업트리 상태**: Clean (`git status --short` 출력 없음, 2026-12-01)
- **분석 목적**: 학습 — herdr에서 dashboard 화면을 구성하는 방식 파악. 비교 문서: [dashboard 화면 구성 방식](../dashboard-composition.md)
- **라이선스**: The MIT License (MIT), Copyright (c) 2026 Furkan Kalaycioglu — `LICENSE`. 추적 파일과 작업트리에서 찾은 license 파일은 루트의 이 하나다(`git ls-files | grep -iE 'licen|copying'`, `find . -name 'LICENSE*'`). `Cargo.toml`의 `license = "MIT"`와 같다. `assets/fonts/`의 JetBrains Mono font에 대한 별도 license 파일은 이 검색에 나오지 않았다.
- **분석 대상 제품**: 추적 파일 170개. 배포 단위는 (1) Rust crate `zoetrope` 0.2.0(library + binary `zoe`), (2) herdr plugin `herdr-plugin/`(manifest version 0.1.0), (3) browser frontend crate `zoetrope-web`(`web/wasm/`, root workspace에서 제외), (4) Astro 사이트 `web/`
- **스펙 범위**: 작성 안 함(주제 폴더 규칙) · 제외: 해당 없음

---

## 2. 프로젝트 개요

Claude Code와 Codex는 세션마다 transcript 파일을 남긴다. zoetrope는 이 파일을 읽어 main agent, spawn된 subagent, workflow group을 node로, 부모-자식 관계를 edge로 그리고, tool 호출을 node 아래 chip으로 보여 준다. 끝난 세션은 재생하고, 진행 중인 세션은 파일에 붙는 내용을 따라간다. 화면은 ratatui와 외부 crate `rataflow`(node graph widget)로 그린다. herdr plugin은 "focus한 pane의 agent와 session id를 herdr에 물어 `zoe`에 넘기는" 얇은 연결부다.

### Feature map

| 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|
| herdr에서 세션 graph 열기·닫기 | action `open`·`open-split`·`open-tab`이 graph pane을 overlay·split·tab으로 열고, graph pane이 focus된 상태에서 다시 실행하면 닫는다. pane은 focus했던 pane의 세션을 해석해 `zoe`를 실행하고, 실패 이유를 pane에 출력한 뒤 Enter를 기다린다. 제외: herdr의 pane 배치 구현 | `herdr-plugin/herdr-plugin.toml`, `herdr-plugin/herdr/pane.sh`, `open.sh`, `resolve.sh` | 세션 대상 해석 | 핵심 | — / 미작성 | 코드 확인(manifest·script). herdr 화면 동작은 미확인 |
| plugin 설치와 key binding | `[[build]]`가 `--provider`를 받는 `zoe`가 PATH에 있는지 확인하고 없으면 brew·cargo로 설치. `setup-keys`·`remove-keys`가 herdr config에 marker block을 쓰고 지움 | `herdr-plugin/herdr/ensure-zoe.sh` `check`, `keys.sh` `strip_block`, `config_path` | 없음 | 핵심 | — / 미작성 | 코드 확인 |
| CLI 실행과 세션 대상 해석 | `zoe [file\|id\|dir] [--follow] [--speed N] [--provider claude\|codex]`. file·id는 그 세션에 고정, dir·생략은 해당 project의 최신 세션 | `src/main.rs` `parse_cli`, `resolve_target`, `run_tui`, `src/provider/mod.rs` `open`, `sweep`, `assemble` | transcript provider | 핵심 | — / 미작성 | 코드 확인 |
| transcript 읽기 (provider 패밀리: Claude, Codex) | 파일 위치·역할 판별과 JSONL 한 줄을 공통 `Fact`로 변환. Claude는 subagent·workflow sidecar 포함, Codex는 thread별 rollout | `src/provider/mod.rs` `provider_of`, `Stream`, `claude/discovery.rs`, `codex/discovery.rs`, `codex/mod.rs` `Stream` | 없음 | 핵심 | — / 미작성 | 코드 확인(판별·조립·경로 일부). 레코드별 변환 규칙(`claude/mod.rs`, `wire.rs`, `codex` 본문)은 미확인 |
| live tail과 replay 공급 | 200ms polling으로 추가 byte를 읽어 batch 전송. replay는 전체를 먼저 읽고 이후에도 tail. dir 대상은 현재 세션이 조용하면 더 새 세션으로 전환, truncate·교체 시 다시 attach | `src/tailer/mod.rs` `run`, `live.rs` `run_live`, `tail_loop`, `poll_live`, `replay.rs` `run_replay`, `bytes.rs` `read_appended` | transcript provider | 핵심 | — / 미작성 | 코드 확인 |
| flow graph 화면과 탐색 | agent card, edge animation, tool chip, minimap, 상태 줄. pan·zoom·선택·detail panel, Overview/Follow camera, `?`·`i` overlay | `src/ui/mod.rs` `draw`, `src/state/graph.rs` `sync`, `src/handler.rs` `handle_event`, `src/ui/panel.rs` `render`, `src/ui/chips.rs` `ChipTray::reconcile` | 세션 model | 핵심 | — / 미작성 | 코드 확인(`draw`·`sync`·입력 routing). chip·panel·node 그리기 본문은 추론(머리 주석·시그니처) |
| timeline 재생과 시간 이동 | play/pause, scrubber click·drag, prompt 단위 이동, live edge 복귀, 공백 압축 `s`. 뒤로 가면 그 시점의 graph를 다시 만든다 | `src/state/timeline.rs` `Timeline::advance`, `append_live`, `src/state/mod.rs` `tick_timeline`, `seek`, `rebuild_to`, `transport` | 세션 model | 핵심 | — / 미작성 | 코드 확인(`advance` 앞부분·`rebuild_to`·`transport`·입력). 압축 계산과 `append_live` 본문은 미확인 |
| headless 출력 `zoe inspect` | 세션 tree와 info를 출력하고 종료(TUI 없음) | `src/main.rs` `run_inspect`, `parse_session_fully`, `src/state/render.rs` `report` | transcript provider, 세션 model | 부속 | — / 미작성 | 코드 확인(`render.rs` 본문은 미확인) |
| browser 앱 (WASM) | 내장 demo, 폴더 선택·drag and drop, File System Access API가 있으면 live follow. 입력은 JS가 읽어 wasm에 전달 | `web/wasm/src/main.rs` `zoetrope_load`, `zoetrope_append`, `zoetrope_session_file`, `web/src/pages/app.astro` `pollLive` | transcript provider, 세션 model | 부속 | — / 미작성 | 코드 확인(wasm load·append, 1초 polling). picker·drop 처리 본문은 미확인 |
| 사이트·녹화·배포 | landing·docs 사이트, demo GIF 녹화(`ZOETROPE_DEMO`), release binary·Homebrew 배포 workflow | `web/`, `assets/build.sh`, `src/autopilot.rs`, `.github/workflows/` | 없음 | 부속 | — / 미작성 | 추론(파일 이름·머리 주석·일부 grep) |

**공유 계약**

| 계약 | 쓰는 기능 | 진입점·처음 읽을 코드 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|
| `Fact`·`Statement` | provider, tailer, `inspect`, browser | `src/fact.rs` `Fact`, `FactKind` | — / 미작성 | 코드 확인(머리 주석·타입 위치) |
| `SessionModel` (순서와 무관한 fold) | graph, timeline, panel, `inspect` | `src/state/session.rs` `SessionModel::apply_fact`, `recompute_liveness` | — / 미작성 | 코드 확인(두 함수). 순서 불변 보장 전체는 추론(`provider/harness.rs`의 test를 실행하지 않음) |

**대조한 범위와 미탐색 영역**
- 대조: README의 Usage·Features·Keys, `web/src/content/docs/guides/usage.md`, `src/main.rs`의 `USAGE`·`parse_cli`(위치 인자, `--follow`, `--speed`, `--provider`, `-h`, `-V`, `inspect`), `src/handler.rs`의 key 분기, manifest의 `[[build]]` 1개·`[[panes]]` 1개·`[[actions]]` 5개(`open`, `open-split`, `open-tab`, `setup-keys`, `remove-keys`), wasm export 3개, `web/src/pages/`의 `index`·`app`. HTTP server route는 대조 범위에서 찾지 못했다.
- 문서와 구현의 차이
  - `zoe inspect`: `USAGE`는 `<file|id>`지만 `resolve_target`이 directory도 받는다(오류 문구도 directory를 언급).
  - `pane.sh`의 usage 문구는 `popup`·`zoomed`도 나열하지만 manifest action은 기본(overlay)·split·tab만 넘긴다. script는 두 번째 인자를 검사 없이 `--placement`에 전달한다.
  - `pane.sh`는 `jq`가 없으면 닫기 판정을 건너뛰고 새 pane을 연다. 그 pane에서 `resolve.sh`가 `jq` 없음을 알린다.
  - README의 "no network" 설명은 native crate에 대한 것이다. 호스팅 사이트의 `/app` page는 Vercel Analytics와 Umami script를 불러온다(`Analytics.astro`). `app.astro`에서 `fetch(`·`sendBeacon`·`umami`·`.track(` 검색 결과가 없어 transcript를 보내는 호출은 찾지 못했다(외부 script의 동작은 미확인).
  - `resync`의 주석은 `o`·`f`로 camera를 다시 켤 때도 정렬한다고 적었지만, `handler.rs`의 `o`·`f` 분기는 `request_fit_view`·`track_activity`만 부르고 정렬하지 않는다(`track_activity` 경로는 `center_node` 앞부분까지만 확인).
- 미탐색: `src/provider/claude/`의 `mod.rs`·`wire.rs`와 `codex/wire.rs`·`mod.rs`의 변환 본문, `provider/summary.rs`, `state/info.rs`·`render.rs` 본문, `ui/edges.rs`, `tailer/item.rs` 본문, `web/`의 대부분, `docs/ARCHITECTURE.md`·`DESIGN.md`·`DISCOVERY.md`·`DEMO-ASSETS.md`, `benches/`, test와 fixture, CI 설정. 외부 crate `rataflow` 원본은 이 레포에 없어 보지 않았다.

---

## 3. 구조 해설

archify 구조도는 주제 폴더 규칙에 따라 만들지 않는다.

### 3.1 전체 흐름

```text
herdr key / plugin action invoke
  └─ [[actions]] bash herdr/pane.sh open [split|tab]
       └─ herdr plugin pane open --plugin furkankly.zoetrope --entrypoint graph --placement <p>
            └─ [[panes]] bash herdr/open.sh
                 ├─ resolve.sh: HERDR_PLUGIN_CONTEXT_JSON.focused_pane_id → herdr pane get → (agent, session id)
                 └─ zoe --provider <agent> --follow <id>
                      tailer task ──UiEvent──> App(SessionModel, Timeline, Flow) ──ui::draw──> pane terminal
```

### 3.2 herdr와의 연동

**manifest** (`herdr-plugin/herdr-plugin.toml`, 코드 확인): `id = "furkankly.zoetrope"`, `min_herdr_version = "0.8.2"`, `platforms = ["macos", "linux"]`. `[[build]]`는 `ensure-zoe.sh`, `[[panes]]`는 `graph`(기본 `placement = "overlay"`, command `bash herdr/open.sh`), `[[actions]]`는 5개다. 이 manifest에 `[[events]]` 같은 event hook 선언은 없다.

**CLI 호출** (코드 확인): herdr와의 통신은 `${HERDR_BIN_PATH:-herdr}` 실행뿐이다.

| 호출 | 위치 | 용도 |
|---|---|---|
| `pane get <id>` | `pane.sh`, `resolve.sh` | 닫기 판정(`label`, `agent`), 세션 해석(`agent_session`) |
| `plugin pane open` / `plugin pane close` | `pane.sh` | graph pane 열기·닫기 |
| `config check`, `server reload-config` | `keys.sh` | config 검증과 반영 |
| `notification show` | `keys.sh` `say`, `fail` | action 결과 알림(실패해도 무시) |

`src/`와 `web/wasm/src`에서 `HERDR`, `UnixStream`, `TcpStream`, `Command::new`를 검색한 결과는 없다. 즉 `zoe`는 herdr socket이나 CLI를 모르고, plugin script도 socket에 직접 연결하지 않는다(검색 범위 밖의 의존 crate 동작은 확인하지 않음). `Cargo.toml`의 `tokio` feature에는 `net`이 없다.

**세션 해석** (`resolve.sh`, 코드 확인)
- pane id는 `HERDR_PLUGIN_CONTEXT_JSON`의 `focused_pane_id`에서 가져온다. pane command 안의 `HERDR_PANE_ID`는 새로 열린 plugin pane을 가리킨다는 것이 script의 가정이다.
- 응답의 `.result.pane.agent_session`에서 `agent`(`claude`·`codex`만 허용)와 `value`를 쓰고, `kind`가 `id`가 아니면 실패한다. 값이 비면 `herdr integration install <agent>` 후 agent 재시작을 안내한다. working directory로 추측하는 fallback은 없다.
- herdr integration의 `SessionStart` hook이 session id를 보고한다는 설명은 script 주석과 `docs/HERDR-PLUGIN.md`의 주장이며 herdr 원본은 확인하지 않았다(미확인).

**닫기(toggle)** (`pane.sh`, 코드 확인): focus된 pane의 `label`이 `zoetrope`이고 `agent`가 비어 있으면 `plugin pane close`한다. 상태 파일을 두지 않는다. 그래서 graph pane이 focus되어 있지 않으면(예: split에서 agent pane에 focus) 같은 action은 pane을 하나 더 연다(추론: script 분기상). herdr가 plugin pane의 label을 manifest `title`로 붙인다는 전제는 미확인.

**key binding** (`keys.sh`, 코드 확인): config 경로는 `HERDR_CONFIG_PATH` → `$XDG_CONFIG_HOME/herdr/config.toml` → `~/.config/herdr/config.toml`. 기존 config가 `config check`를 통과해야 쓰고, 백업(`.zoetrope-backup`) 후 `prefix+shift+z`(`open`)만 실제로 bind하며 split·tab key는 주석으로 넣는다. 같은 key 문자열이 block 밖에 있으면 건드리지 않고, 쓴 뒤 검증에 실패하면 되돌린다.

### 3.3 화면 구성

herdr는 pane만 만들고, 화면 전체는 `zoe` process가 terminal에 그린다. `zoe`는 herdr 없이도 같은 화면으로 동작한다(코드 확인: `src/`에 herdr 의존 없음).

**event loop** (`src/tui.rs` `run`, 코드 확인): `ratatui::init` 후 mouse capture를 켠다. loop마다 animation·camera·timeline을 진행하고 한 frame을 그린 뒤 16ms tick, tailer의 `UiEvent`, crossterm 입력 중 하나를 기다리고 남은 channel을 비운다. 1초마다 `status_tick`으로 시간 기반 상태(running/idle)를 다시 계산한다. 종료 시 mouse capture와 화면을 복원한다.

**layout** (`src/ui/mod.rs` `draw`, 코드 확인): 위에서 아래로

| 영역 | 크기 | 내용 |
|---|---|---|
| canvas | 남는 높이 전부 | rataflow `Background` → `Flow` → chip → 우상단 `MiniMap`. agent를 선택하면 가로 30:70으로 나눠 오른쪽에 detail panel(minimap은 숨김) |
| timeline panel | 시간 폭이 있을 때 6행, prompt가 있으면 8행 | scrubber(marker·bar·info), event log 줄 |
| status bar | 1행 | 이름, transport badge(LIVE/PLAY/PAUSE/PAST/IDLE), 제목, agent·tool 수, camera, 오류, key hint |

help(`?`)와 session info(`i`)는 전체 화면 위에 popup으로 덮는다.

**데이터에서 화면까지** (코드 확인)
1. `main.rs` `run_tui`가 크기 32의 channel 두 개를 만들고 tailer task를 띄운다. plugin이 쓰는 id 대상은 `replay` feeder(전체 로드 후 tail)이며 `--follow`가 `Mode::Live`로 만들어 playhead를 끝에 둔다(`state/mod.rs` `handle_ui_event`의 `ReplayLoaded`).
2. `App::handle_ui_event`가 fact를 `SessionModel`에 fold한다. session metadata는 timeline에 넣지 않고 `SessionInfo`에 둔다.
3. `graph::sync`가 model을 `Flow`에 증분 반영한다. 있는 node는 내용만 고치고, 새 node는 부모 아래에 임시 배치한다. `src/`의 두 호출(`resync`, `status_tick`)은 모두 `relayout=false`라서 Sugiyama 정렬은 자동으로 돌지 않고 `r`(`relayout_now`)로 실행한다. graph는 읽기 전용이다(삭제·연결 불가).
4. 뒤로 seek하면 1024 item 간격의 model snapshot 중 가장 가까운 것에서 다시 fold하고, 사라진 agent node만 지운다(`rebuild_to`).

**입력** (`src/handler.rs`, 코드 확인): scrubber 영역의 좌클릭·drag는 가로 위치를 비율로 바꿔 `pending_seek`에 넣고 frame당 한 번 적용한다. 그 밖의 mouse와 탐색·zoom key는 rataflow에 넘기며, 허용 목록에 없는 key는 넘기지 않는다. herdr pane 안에서 mouse가 실제로 전달되는지는 실행하지 않아 미확인이다.

### 3.4 dashboard를 만들 때 참고할 점 (추론)

- herdr 쪽 코드는 manifest와 shell script로 끝나고, 화면 프로그램은 herdr와 무관한 독립 binary다. 연결 계약은 `zoe --provider <agent> --follow <id>` 한 줄이다.
- 세션 식별을 action이 아니라 pane command에서 해서, 실패 메시지가 사용자가 보는 pane에 남는다.
- 한 pane은 열 때 정한 세션 하나에 고정된다. 여러 agent를 한 화면에 모으거나 herdr focus를 따라 바꾸는 코드는 plugin script와 `zoe`의 id 대상 경로에서 찾지 못했다.

**미확인 영역**
- 설치·빌드·실행을 하지 않았다. 화면 모습, overlay 복원, toggle, key binding의 실제 동작
- herdr의 manifest 해석, `pane get` 응답 형식, plugin 환경 변수
- Claude Code·Codex의 현재 transcript 형식과의 호환

---

## 4. 질문 (Questions)

없음.

---

## 5. 다음 작업 및 연계 링크

- **비교 문서**: [dashboard 화면 구성 방식](../dashboard-composition.md)
- **기능 스펙**: 작성 안 함(주제 폴더 규칙)

- [Q1. 실시간 표시와 replay의 log 읽기](questions/q1-live-and-replay.md)
