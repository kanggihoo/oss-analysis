---
sha: "f0ac782cf81c075623195494c6c4c3e81c9de3df"
created: 2026-12-01
updated: 2026-12-01
sources:
  - internal/tui/tui.go
  - internal/tui/tui_view.go
  - internal/core/notes.go
  - internal/core/image.go
  - internal/core/context.go
  - internal/core/herdr.go
  - internal/core/scan.go
  - README.md
---

# [Q] lazygit·note·cover, agent 상태·context, workspace 이동은 무엇인가

- **상위 개요**: [overview.md](../overview.md) feature map 5·6·7행
- **검증 수준**: `코드 확인`(실행 안 함)

## 1. 결론

- lazygit: 선택한 repo에서 외부 git TUI를 여는 `L` key. note: repo 밖에 저장하는 개인 메모. cover: card 위의 대표 이미지.
- agent 상태는 working / waiting for you / idle 셋이고, context는 Claude Code session의 context window 사용량이다.
- "workspace로 이동"은 directory 변경이 아니라 herdr의 화면 focus 전환이다. 해당 repo의 pane이 없으면 workspace를 새로 만든다.

## 2. 동작

### lazygit, note, cover
- `L`: lazygit이 PATH에 없으면 안내만 한다. herdr 안에서는 plugin의 `lazygit` popup pane, popup 열기가 실패하면 TUI 화면을 넘겨 실행한다.
- note: repo당 markdown 파일 하나. data folder(`~/.local/share/repodash/notes/`, `XDG_DATA_HOME` 우선)에 저장하며 repo 안에는 쓰지 않는다.
- cover: 사용자 추가 이미지 → `repodash.json` 지정 → repo root → 지정 하위 폴더 → README의 local 이미지 순으로 찾는다.

### agent 상태와 context
- herdr `agent_status`: working → busy(노란 spinner), blocked → waiting(빨간 점), idle·done → idle(초록 점). repo 폴더나 그 하위의 pane이 대상이고, 여럿이면 waiting > busy > idle.
- context: inspector에 `82k of 1M (8%)`, 70%부터 노랑, 90%부터 빨강. input + cache creation + cache read token. Claude Code status line script가 session별 JSON을 `~/.cache/repodash/claude/`에 써야 나온다(README의 snippet). 한 repo에 session이 여럿이면 마지막에 쓴 것.

### workspace 이동
- Enter / double click → `herdr pane list`에서 cwd 또는 foreground cwd가 repo(정확 일치 우선, 다음 하위 폴더)인 pane을 찾는다.
- 있으면 `herdr workspace focus` + `herdr tab focus`. 없으면 `Create a workspace for <repo>? y/n` 확인 후 `herdr workspace create --cwd <repo> --focus`. shell에 `cd`를 보내지 않는다.

## 3. 코드 근거

| 구분 | 파일 | 식별자 |
|---|---|---|
| lazygit | `internal/tui/tui.go:614` | `lazygit`, `execGit` |
| note | `internal/core/notes.go` | `NotesPath` |
| cover | `internal/core/image.go:173` | `findCover` |
| 상태 | `internal/core/herdr.go:50`, `internal/core/scan.go:102` | `herdrPanes`, `AgentState` |
| context | `internal/core/context.go` | `ClaudeContexts`, `ContextFor` |
| 표시 | `internal/tui/tui_view.go:187` | `agentIcon`, `contextColor`, `contextText` |
| 이동 | `internal/tui/tui.go:1095`, `internal/core/herdr.go:69` | `jumpTo`, `openInHerdr` |
