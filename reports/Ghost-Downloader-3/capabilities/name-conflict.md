---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-27
updated: 2026-11-27
sources:
  - app/services/task_service.py
  - app/services/name_conflict_queue.py
  - app/platform/filesystem.py
  - app/models/task.py
depends:
  - ../capabilities/task-model.md
status: ready
---

# 이름 충돌 · Placeholder · 저장 복원

> 작업을 추가·이동할 때 디스크 기준 이름 충돌을 판정하고(둘 다 유지 · 휴지통 덮어쓰기 · 묻기), Placeholder 파일/폴더로 경로를 선점하며, `tasks.jsonl`에 작업 목록을 원자적으로 저장·복원한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. `TaskStore.add(task, choice)`가 `task.placeholderPaths`에 대해 `_createPlaceholders`를 시도해 디스크에 이미 존재하는 경로(`takenPath`)가 있는지 검사한다.
2. 경로가 비어 있으면 즉시 빈 Placeholder 파일(또는 폴더)을 만들고 기존 `.ghd` 잔여 파일을 지워 경로를 선점한다.
3. 이미 점유된 경로(`takenPath`)가 있고 미완료 작업의 Placeholder가 아니면:
   - `ASK`이면 `None`을 반환한다(호출자 `TaskService`가 `nameConflicted` 시그널로 `NameConflictQueue`에 넘김).
   - `OVERWRITE`이면 `deleteRecoverably(takenPath)`로 휴지통 삭제를 시도하고, 실패 시 `isOverwriteFailed=True`로 표시하고 `KEEP_BOTH`로 전환한다.
   - `KEEP_BOTH`(또는 미완료 Placeholder 점유)이면 `이름(1).확장자`, `이름(2).확장자` 순으로 바꿔 재시도한다.
4. 경로를 확보한 뒤 해당 경로를 점유하고 있던 완료 작업(`replacedTasks`)이 있으면 `TaskStore.remove`로 제거하고 새 작업을 등록한다.
5. `NameConflictQueue`는 `ASK`로 보류된 작업들을 순차적으로 하나씩 꺼내 `conflictChanged`로 사용자 선택을 받아 `add(..., choice)`로 재투입한다.
6. 저장 시 `TaskStore.flush()`가 `tasks.jsonl.tmp`에 JSONL을 쓴 뒤 `replace()`로 원자적 교체하며, 부팅 시 `loadSaved()`가 줄마다 복원하고 Placeholder 맵을 재구축한다.

### 1.2 범위 · 통합 지점
- 제공: `TaskStore`(`add`, `updatePlaceholders`, `remove`, `probeConflict`, `flush`, `loadSaved`), `NameConflictQueue`, `NameConflictChoice`(`keepBoth`, `overwrite`, `ask`).
- 제외: 다운로드 큐 스케줄링·속도계·체크섬·완료 파일 감시(→ `task-queue.md`), OS별 휴지통 삭제(`deleteRecoverably`) 내부 구현.
- 외부 의존 · 선행 계약:
  - `task-model.md`: `Task.placeholderPaths`, `Task.placeholderPathsAt`, `Task.isOutputFolder`, `Task.toDict`/`fromDict`, `deletePlaceholder`.
  - `deleteRecoverably: (Path) -> bool` 콜백.
- 소유 상태 · 부작용:
  - `APP_DATA_DIR / "tasks.jsonl"` 및 임시 파일 `tasks.jsonl.tmp`.
  - 디스크 상의 0바이트 Placeholder 파일/빈 폴더 생성 및 `.ghd` Part Path 정리.
  - `TaskStore._tasks`, `_placeholders`, `_taskByPlaceholder` 역인덱스.

### 1.3 인터페이스와 데이터 의미
| 연산 · 데이터 | 입력 · 출력 / 타입 | 의미 · 제약 |
|---|---|---|
| `NameConflictChoice` | `"keepBoth" \| "overwrite" \| "ask"` | 충돌 시 기본 정책 |
| `TaskStore.add(task, choice)` | `(Task, NameConflictChoice) -> AddResult \| None` | `ASK` 충돌로 보류 시 `None`. 성공 시 교체된 완료 작업 목록과 덮어쓰기 실패 여부 반환 |
| `TaskStore.updatePlaceholders(task)` | `Task -> None` | 작업 이름/폴더 편집 시 새 경로 선점, 기존 파일·`.ghd` 이동(`move`), 옛 Placeholder 삭제. 실패 시 원래 `outputFolder`·`name` 복구 후 `TaskError` |
| `TaskStore.probeConflict(task, folder)` | `(Task, Path) -> Path \| None` | 대상 폴더 기준 디스크 충돌 경로 탐색(미완료 Placeholder는 제외) |
| `TaskStore.flush()` / `loadSaved()` | `None -> None` / `None -> list[Task]` | `_loaded == True`일 때만 `flush` 수행. 줄 단위 JSON 파싱 실패 시 해당 줄만 로그 후 건너뜀 |
| `NameConflictQueue.setChoice(taskId, choice, isAppliedToRest)` | `(str, NameConflictChoice, bool) -> None` | `isAppliedToRest=True`면 대기 큐의 `restCount`개 작업에도 같은 선택 일괄 적용 |

### 1.4 행동 규칙과 남은 질문
| ID | 조건 · 입력 | 반드시 관찰될 결과 · 사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `_createPlaceholders(task)` 실행 중 `newPaths` 중 하나가 디스크에 이미 존재(`isExisting(path)`) | 파일을 만들지 않고 해당 `takenPath`를 즉시 반환한다 | 코드 확인 |
| R-02 | `_createPlaceholders(task)`에서 파일/폴더 생성 중 `OSError` 발생 | 이번 호출에서 이미 만든 `created` 경로들을 모두 롤백 삭제하고 `TaskError("无法写入文件夹 ...")`를 발생시킨다 | 코드 확인 |
| R-03 | `TaskStore.add`에서 충돌 경로가 미완료 작업의 Placeholder임 (`_isUnfinishedPlaceholder` 참) | `choice`가 `OVERWRITE`나 `ASK`여도 기존 미완료 작업을 덮어쓰거나 묻지 않고 `KEEP_BOTH`처럼 `stem(N)ext`로 번호를 붙여 추가한다 | 코드 확인 |
| R-04 | `TaskStore.add`에서 `choice == OVERWRITE`이고 `deleteRecoverably(takenPath)`가 `False` 반환 | `isOverwriteFailed = True`로 설정하고 `KEEP_BOTH`로 전환해 번호를 붙여 추가한다 | 코드 확인 |
| R-05 | `TaskStore.add` 성공 시 `task.placeholderPaths`가 기존 완료 작업의 Placeholder와 겹침 | 해당 기존 작업을 `replacedTasks`에 모아 `TaskStore.remove`로 목록에서 제거한 뒤 새 작업을 등록한다 | 코드 확인 |
| R-06 | `TaskStore.flush()` 호출 시 `loadSaved()`가 아직 한 번도 실행되지 않음(`_loaded == False`) | 아무것도 쓰지 않고 즉시 반환해 빈 메모리 상태로 기존 `tasks.jsonl`을 덮어쓰는 사고를 방지한다 | 코드 확인 |
| R-07 | `TaskStore.flush()` 정상 실행 | 직렬화 실패 작업은 로그 후 건너뛰고, `tasks.jsonl.tmp`에 기록한 뒤 `replace(self._path)`로 원자적 교체한다 | 코드 확인 |
| R-08 | `NameConflictQueue._refresh()` 실행 중 이전에 충돌이었던 작업이 이제는 디스크에 없음(`probeConflict is None`) | 사용자에게 묻지 않고 `KEEP_BOTH`로 자동 `add`한 뒤 다음 대기 작업으로 넘어간다 | 코드 확인 |

- 불변식: `_loaded`가 `False`인 동안 `flush()`는 절대 `tasks.jsonl`을 덮어쓰지 않는다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `app/services/task_service.py:64-88` `TaskStore.add` | 미완료 보호, `ASK`/`OVERWRITE`/`KEEP_BOTH` 분기, 완료 작업 교체 규칙 | R-03, R-04, R-05 |
| C-02 | `app/services/task_service.py:131-153` `_createPlaceholders` | Placeholder 선점, `.ghd` 정리, `OSError` 롤백 규칙 | R-01, R-02 |
| C-03 | `app/services/task_service.py:178-219` `flush`, `loadSaved` | `_loaded` 가드, `.tmp` 원자적 교체, 줄 단위 복원 | R-06, R-07 |
| C-04 | `app/services/name_conflict_queue.py:41-80` `NameConflictQueue` | 지연 `_refresh`, 일괄 적용(`isAppliedToRest`), 자동 통과 규칙 | R-08 |
| C-05 | `app/platform/filesystem.py:57-64` `splitStemExt` | 이중 압축 확장자(`.tar.gz`, `.tar.zst` 등) 분리 규칙 | R-03 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태 · 입력 · 동작 | 출력 · 사후 상태 |
|---|---|---|---|
| T-01 | R-03 | 미완료(`RUNNING`) 작업 A가 `a.zip`을 점유 중일 때, `choice=OVERWRITE`로 `a.zip` 작업 B `add` | A는 유지되고 B는 `a(1).zip`으로 추가됨 |
| T-02 | R-04 | 디스크에 `a.tar.gz`가 있고 `deleteRecoverably`가 `False`를 반환할 때 `choice=OVERWRITE`로 `add` | `AddResult.isOverwriteFailed=True`, 작업 이름은 `a(1).tar.gz`가 됨 |
| T-03 | R-06 | `loadSaved()` 호출 전 상태에서 `flush()` 호출 | 기존 `tasks.jsonl`이 변경되거나 삭제되지 않음 |
| T-04 | R-08 | `NameConflictQueue` 대기 중 사용자가 디스크의 기존 파일을 직접 삭제한 뒤 `_refresh()` 실행 | 충돌 창을 띄우지 않고 해당 작업을 `KEEP_BOTH`로 자동 추가 |

## 2부. 근거

### 2.1 요구사항별 근거 map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법 · 한계 |
|---|---|---|
| R-01, R-02 | C-02 | `TaskStore._createPlaceholders` 전문 열람 |
| R-03~R-05, T-01, T-02 | C-01, C-05 | `TaskStore.add`, `splitStemExt` 전문 열람 |
| R-06, R-07, T-03 | C-03 | `TaskStore.flush`, `loadSaved` 전문 열람 |
| R-08, T-04 | C-04 | `NameConflictQueue` 전문 열람 |

### 2.4 검토 기록
- 방식: 둘 다 (메인 점검 + 독립 검토 `lean-reviewer`)
- 대조한 R-ID: R-01~R-08 전부 (일치)
- 대조하지 않은 R-ID: 없음
- 재구현: 미수행
