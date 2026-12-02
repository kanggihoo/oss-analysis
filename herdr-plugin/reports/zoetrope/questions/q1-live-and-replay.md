---
sha: "b1f31dd26bd4e9e513885e39edb78d0850a5d1fe"
created: 2026-12-01
updated: 2026-12-01
sources:
  - src/tailer/live.rs
  - src/tailer/bytes.rs
  - src/tailer/replay.rs
---

# [Q] 실시간 화면은 log를 실시간으로 읽는가

- **상위 개요**: [overview.md](../overview.md)
- **검증 수준**: `코드 확인`(실행 안 함)

## 1. 결론

그렇다. agent가 쓰는 transcript 파일을 200ms마다 확인해 새로 붙은 부분만 읽는다. file watcher가 아니라 polling이며 agent process에는 연결하지 않는다.

## 2. 동작

- `tail_loop`: 200ms마다 root 파일과 추적 파일의 크기를 확인한다. `read_appended`는 이전 offset부터 읽고, 완성된 줄만 넘기며 덜 써진 줄은 buffer에 둔다. 파일이 줄거나 교체되면 처음부터 다시 읽는다. 새로 생긴 파일(subagent 등)도 추가한다.
- replay: 전체를 먼저 읽고(`run_replay`, `build_replay`) timeline으로 재생한다. 읽은 offset을 넘겨받아 계속 tail하므로 live로 이어진다.
- directory 대상이면 현재 session이 약 30초 조용할 때 더 새 session으로 전환한다.
- 지연은 agent가 파일에 쓰는 시점에 좌우된다(`추론`: 생성 중인 token 단위 표시는 파일에 쓰이기 전에는 보이지 않는다).

## 3. 코드 근거

| 구분 | 파일 | 식별자 |
|---|---|---|
| polling | `src/tailer/live.rs:27` | `POLL_INTERVAL`, `tail_loop` |
| 증분 읽기 | `src/tailer/bytes.rs:49` | `read_appended`, `consume_bytes` |
| replay | `src/tailer/replay.rs:26` | `run_replay` |
