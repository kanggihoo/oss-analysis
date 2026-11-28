---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-27
updated: 2026-11-27
sources:
  - app/services/task_service.py
  - app/services/speed_meter.py
depends:
  - ../capabilities/task-model.md
  - ../capabilities/name-conflict.md
status: ready
---

# 실행 큐 · 상태 전이 · 후처리

> `TaskService`와 `TaskQueue`가 작업 추가·시작·일시정지·삭제·재다운로드·편집·선택 변경을 처리하고, `cfg.maxTaskNum`에 맞춰 대기열 디스패치·재배치·완료 파일 감시·체크섬·시딩·디바운스 저장을 수행한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. `TaskService.add(task, autoStart, choice)`가 카테고리로 출력 폴더를 보정하고 `TaskStore.add`에 위임한다. `ASK` 충돌이면 `nameConflicted` 시그널을 내보내고 `False`를 반환한다.
2. `autoStart=True`이고 `task.fileSize > 0`이면 `disk_usage(outputFolder).free`를 확인해 부족 시 `diskSpaceInsufficient`를 방출하고 `autoStart=False`(`PAUSED`)로 전환한다.
3. `autoStart=True`면 `_schedule(task)`가 `TaskQueue.wait`에 넣고 `_pump()`를 호출한다. `_pump()`는 `runningCount() < cfg.maxTaskNum`인 동안 대기열에서 꺼내 `_dispatch()`로 `task.run(...)`을 `CoroutineRunner`에 제출한다.
4. `pause`·`delete`·`redownload`·`edit`는 실행 중인 작업을 `_cancelWork`로 취소한 뒤 상태 전환·파일 정리·재스케줄링을 수행하고 `_pump()`로 빈 슬롯을 채운다.
5. 작업이 정상 완료(`_onRunDone`)되면 200ms 디바운스 저장(`_flushSoon`), `taskCompleted` 방출, 출력 파일 감시(`_watchFile`) 등록, 필요 시 시딩(`_seed`)을 시작하고 `_pump()`를 호출한다.
6. 부팅 시 `resumeSaved()`가 저장 작업을 복원해 비재개 가능(`not step.canPause`) 중단 step을 `FAILED`로 표시하고, `WAITING`/`RUNNING`이던 작업은 `PAUSED`로 안전 전환한다.

### 1.2 범위 · 통합 지점
- 제공: 작업 제어(`add`, `start`, `pause`, `delete`, `redownload`, `edit`, `updateSelection`, `startAll`, `pauseAll`), 대기열 우선순위(`moveToFront`), `maxTaskNum` 동적 리밸런스, 속도 측정/제한(`SpeedMeter`), 체크섬 비동기 계산, 완료 파일 삭제 감시, 디바운스 저장.
- 제외: 디스크 이름 충돌·Placeholder·JSONL 저장 내부(→ `name-conflict.md`), 카테고리 규칙 상세(→ `task-draft.md`).
- 외부 의존 · 선행 계약:
  - `task-model.md`: `Task`, `TaskStep`, `TaskStatus`, `TaskError`.
  - `name-conflict.md`: `TaskStore`, `NameConflictChoice`.
  - `CategoryService.outputFolderOf(task)`, `CoroutineRunner`, `QFileSystemWatcher`, `cfg.maxTaskNum`, `cfg.shouldRemoveMissingTasks`, `cfg.isSpeedLimitEnabled`, `cfg.speedLimitation`.
- 소유 상태 · 부작용:
  - `TaskQueue._waiting`, `TaskQueue._running`.
  - `TaskService._seeding`, `_checksums`, `_watchedPaths`, `_flushWorkId`.
  - `SpeedMeter._bytes`, `_currentSpeed`.

### 1.3 인터페이스와 데이터 의미
| 연산 · 데이터 | 입력 · 출력 / 타입 | 의미 · 제약 |
|---|---|---|
| `TaskService.add(task, autoStart, choice)` | `(Task, bool, NameConflictChoice \| None) -> bool` | 이미 있는 `taskId`면 `True`. `ASK` 충돌 보류 시 `False` |
| `TaskService.delete(task, shouldDeleteFiles)` | `(Task, bool) -> None` | macOS 권한 거부 시 `fileDeleteDenied` 1회 알림 후 Placeholder만 삭제 |
| `TaskService.edit(task, options, newTask)` | `(Task, dict, Task \| None) -> None` | `newTask`가 있으면 먼저 `task.relink(newTask)` 검증 후 취소·옵션 반영·Placeholder 갱신·재실행 |
| `TaskService.updateSelection(task, selectedIndexes)` | `(Task, set[int]) -> None` | 실행 중인 step이 선택 해제됐으면 먼저 취소한 뒤 선택 반영. 완료 작업에 미완료 파일이 새로 선택되면 재실행 |
| `TaskService.moveToFront(taskIds)` | `list[str] -> None` | 대기열(`_waiting`)에 있는 ID만 순서 유지한 채 맨 앞으로 이동 |
| `SpeedMeter` | `addSpeed(int)`, `waitForSpeedLimit()` | 1초마다 `_bytes`를 `speedChanged`로 방출. `isSpeedLimitEnabled`이고 `_bytes > speedLimitation`이면 `0.1s` 대기 |

### 1.4 행동 규칙과 남은 질문
| ID | 조건 · 입력 | 반드시 관찰될 결과 · 사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `TaskService.add`에서 `autoStart=True`이고 `disk_usage(outputFolder).free < task.fileSize` | `diskSpaceInsufficient(free, task.fileSize)` 시그널을 내보내고 작업을 `PAUSED` 상태로 추가한다 | 코드 확인 |
| R-02 | `cfg.maxTaskNum` 값이 줄어들어 `_rebalance` 호출 | `runningIds()[maxTaskNum:]` 중 `task.canPause`가 참인 작업만 취소해 `WAITING`으로 되돌리고 대기열에 넣은 뒤 `_pump()`를 호출한다 | 코드 확인 |
| R-03 | `TaskService._pump()` 실행 | `runningCount() < cfg.maxTaskNum`인 동안 `nextWaiting()`에서 꺼내 `_dispatch`하며, 실행 중 또는 시딩 중인 작업이 하나라도 있으면 `SpeedMeter`를 켠다 | 코드 확인 |
| R-04 | `TaskService.pauseAll()` 호출 | `task.canPause`가 참이고 실행 중 또는 대기 중인 작업만 일시정지한다(`canPause == False`인 작업은 건드리지 않는다) | 코드 확인 |
| R-05 | `TaskService.resumeSaved()` 실행 중 `step.status in {RUNNING, PAUSED}`이고 `not step.canPause`이며 `step.receivedBytes > 0` | `step.setError(TaskError("无法续传，重试将从头开始"))`로 표시해 재시작 시 덮어쓰기 경고를 알린다 | 코드 확인 |
| R-06 | `TaskService.resumeSaved()`에서 이전 상태가 `WAITING` 또는 `RUNNING`이던 작업 | 자동 시작하지 않고 `PAUSED` 상태로 전환한다 | 코드 확인 |
| R-07 | 감시 중인 완료 파일이 디스크에서 사라져 `_onWatchedFileChanged` 호출 | `cfg.shouldRemoveMissingTasks`가 참이면 `delete(task, shouldDeleteFiles=False)`로 목록에서 제거하고, 거짓이면 작업 취소 후 `fileDisappeared`를 방출한다 | 코드 확인 |
| R-08 | `TaskService._flushSoon()` 연속 호출 | 이전 대기 중이던 `_flushWorkId`를 취소하고 `0.2초` 뒤에 `self.flush()`를 실행해 저장 I/O를 디바운스한다 | 코드 확인 |
| R-09 | `_onRunDone` 또는 `_onRunFailed` 후 `_queue.runningCount() == 0` | `tasksAllCompleted` 시그널을 방출한다 | 코드 확인 |

- 불변식: `TaskService.stop()`은 종료 전 모든 `RUNNING`/`WAITING` 작업을 `PAUSED`로 전환해 다음 부팅 시 의도치 않은 상태 잔류를 막는다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `app/services/task_service.py:344-374` `TaskService.add` | 카테고리 보정, 완료 작업 교체, 디스크 여유 공간 체크, 자동 시작 분기 | R-01 |
| C-02 | `app/services/task_service.py:422-511` `delete`, `redownload`, `edit`, `updateSelection`, `pauseAll` | 취소 후 파일/Placeholder 정리, `relink`, 선택 변경 재실행, `canPause` 가드 | R-04 |
| C-03 | `app/services/task_service.py:512-543` `resumeSaved`, `removeMissing`, `stop` | 부팅 복원 시 비재개 step 오류 처리, `PAUSED` 전환, 누락 파일 정리 | R-05, R-06 |
| C-04 | `app/services/task_service.py:551-585,639-683` `flush`, `_flushSoon`, `_rebalance`, `_pump`, `_onRunDone` | 0.2초 디바운스 저장, `maxTaskNum` 리밸런스, 펌핑 및 완료 신호 | R-02, R-03, R-08, R-09 |
| C-05 | `app/services/task_service.py:684-707` `_watchFile`, `_onWatchedFileChanged` | 완료 파일 감시 및 삭제 시 `shouldRemoveMissingTasks` 분기 | R-07 |
| C-06 | `app/services/speed_meter.py:13-60` `SpeedMeter` | 1초 틱 속도 집계 및 `0.1s` 폴링 기반 대역폭 제한 | R-03 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태 · 입력 · 동작 | 출력 · 사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 여유 공간 100B인 폴더에 `fileSize=1000` 작업을 `autoStart=True`로 `add` | `diskSpaceInsufficient(100, 1000)` 방출, 작업은 `PAUSED`로 추가됨 |
| T-02 | R-02 | 3개 작업 실행 중 `cfg.maxTaskNum`을 `1`로 변경 | 2개 작업(단, `canPause=True`)이 취소되어 `WAITING`으로 복귀하고 1개만 `RUNNING` 유지 |
| T-03 | R-05, R-06 | 비정상 종료로 `tasks.jsonl`에 `RUNNING` 상태·`canPause=False`·`receivedBytes=500` step이 저장된 상태에서 `resumeSaved()` | 해당 step은 `FAILED`("无法续传...")로 표시됨 |
| T-04 | R-07 | `shouldRemoveMissingTasks=True` 상태에서 완료 작업 출력 파일을 디스크에서 삭제 | `_onWatchedFileChanged`가 `delete(task, False)`를 호출해 목록에서 자동 제거 |

## 2부. 근거

### 2.1 요구사항별 근거 map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법 · 한계 |
|---|---|---|
| R-01, T-01 | C-01 | `TaskService.add` 전문 열람 |
| R-02, T-02 | C-04 (`639-646`) | `TaskService._rebalance` 전문 열람 |
| R-03 | C-04 (`648-662`), C-06 | `_pump`, `_refreshSpeedMeter`, `SpeedMeter` 전문 열람 |
| R-04 | C-02 (`507-510`) | `TaskService.pauseAll` 전문 열람 |
| R-05, R-06, T-03 | C-03 (`512-527`) | `TaskService.resumeSaved` 전문 열람 |
| R-07, T-04 | C-05 | `_onWatchedFileChanged` 전문 열람 |
| R-08 | C-04 (`551-569`) | `flush`, `_flushSoon`, `_debouncedFlush` 전문 열람 |
| R-09 | C-04 (`664-682`) | `_onRunDone`, `_onRunFailed` 전문 열람 |

### 2.4 검토 기록
- 방식: 둘 다 (메인 점검 + 독립 검토 `lean-reviewer`)
- 대조한 R-ID: R-01~R-09 전부 (일치; `C-06` 줄 범위 `13-60` 보완)
- 대조하지 않은 R-ID: 없음
- 재구현: 미수행

## 적용 메모
| 관련 R-ID | 원본과 다르게 할 점 | 이유 | 바뀌는 인터페이스 · 흐름 · 사례 |
|---|---|---|---|
| R-07 | `QFileSystemWatcher` 대신 표준 파일 감시자(예: `watchdog` 또는 폴링)를 주입하거나 완료 파일 감시를 선택 기능으로 둔다 | PySide6 `QtCore` 의존 제거 목적 | `TaskService.__init__`의 `fileWatcher`는 `addPath`/`removePath`/`fileChanged` 시그니처만 맞추면 교체 가능 |
