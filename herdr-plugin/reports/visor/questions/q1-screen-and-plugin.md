---
sha: "73040e2b0d5d02d143888d010e5ee34c0b8d9e19"
created: 2026-12-01
updated: 2026-12-01
sources:
  - README.md
  - internal/layout/layout.go
  - internal/layout/frame.go
  - internal/host/host.go
  - internal/render/render.go
  - internal/widget/widget.go
  - internal/plugin/plugin.go
  - internal/weather/visor-plugin.toml
---

# [Q] visor는 무엇을 보여 주고, 화면 조립·그리기와 visor plugin runtime은 무엇인가

- **상위 개요**: [overview.md](../overview.md) feature map 3·9·11행
- **검증 수준**: `코드 확인`(실행 안 함)

## 1. 결론

visor는 개인 업무 현황(시계, 달력, 회의, task, reminder, note, system, PR, Jira, 날씨)을 tile로 모은 terminal dashboard다. 3행은 데이터를 화면의 tile로 배치해 그리는 부분이고, 11행은 외부 process가 widget 데이터를 공급하는 확장 방식이다.

## 2. 동작

기본 배치(`layout.Default`, 칸 안의 글은 설명):

```text
┌─ Clock ──┐┌ Calendar ┐┌─ Meetings ───┐
│  12:30   ││ 달력     ││ 오늘 회의    │
└──────────┘└──────────┘└──────────────┘
┌ Tasks ──┐┌ Reminders ┐┌ Notes ┐┌ System ┐
│ 할 일   ││ 알림      ││ 메모  ││ CPU    │
└─────────┘└───────────┘└───────┘└────────┘
┌─ Review requests ───┐┌─ Jira ───┐┌ Weather ┐
│ 내 review 대기 PR   ││ 내 issue ││ 날씨    │
└─────────────────────┘└──────────┘└─────────┘
```

meetings·reminders는 macOS 전용이고 script widget은 opt-in이다.

### 화면 조립·그리기
1. widget은 그릴 내용만 `Payload`(줄 `Lines` 또는 `Columns`+`Items`)로 선언한다.
2. `layout.Compute`가 row·cell 가중치와 terminal 크기로 각 tile의 위치와 mouse hit zone을 계산한다. 최소 크기보다 작으면 `too small` 안내.
3. `render.Draw`가 둥근 테두리와 제목이 있는 tile을 그리고, `Model.View`가 tile·footer·popup layer를 한 frame으로 합친다.

### visor plugin runtime
- `visor-plugin.toml`로 선언한 실행 파일을 상주 child process로 띄우고 stdio JSON-RPC 2.0으로 통신한다(`initialize`, `widget/open`, `widget/refresh`, `action/*`).
- plugin은 데이터만 보내고 그리기·선택·menu는 host가 한다.
- process가 죽으면 backoff 뒤에 다시 시작한다(`Plugin.ended`, `connect`).
- 동봉된 날씨가 이 방식의 plugin이다. herdr plugin과는 별개다.

### 직접 fork한다면 built-in 추가도 된다
- `internal/widgets/<name>/`에 `widget.Type`을 만들고(가장 작은 예: `clock`) `internal/host/host.go:145`의 `Builtins`에 등록한다.
- 대가: upstream 갱신 때 fork를 계속 맞춰야 하고, Homebrew binary 대신 직접 build한 `visor`가 PATH에 있어야 한다. herdr 설치 script는 PATH에 `visor`가 있으면 그대로 쓴다(`herdr/install-visor.sh`).
- JSON-RPC plugin과 script widget은 visor 원본을 고치지 않는 방법이다.

## 3. 코드 근거

| 구분 | 파일 | 식별자 |
|---|---|---|
| 기본 배치 | `internal/layout/layout.go:59` | `Default` |
| 좌표 계산 | `internal/layout/frame.go:93` | `Compute` |
| 그리기 | `internal/render/render.go:50`, `internal/host/host.go:361` | `Draw`, `Model.View` |
| 데이터 계약 | `internal/widget/widget.go` | `Payload` |
| plugin | `internal/plugin/plugin.go:244`, `:287`, `:355` | `connect`, `spawn`, `ended` |
