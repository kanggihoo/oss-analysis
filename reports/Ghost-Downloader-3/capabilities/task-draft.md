---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-27
updated: 2026-11-27
sources:
  - app/services/task_draft.py
  - app/services/category_service.py
depends:
  - ../capabilities/link-routing.md
  - ../capabilities/task-queue.md
status: ready
---

# Task Draft · 카테고리 · 출력 폴더

> 여러 URL을 받아 병렬로 `parse`하고 실패 항목 재시도 및 옵션·카테고리 편집을 거친 뒤 일괄 확정(`confirm`)해 `TaskService.add`로 넘기며, `CategoryService`가 확장자 규칙에 따라 카테고리 ID와 출력 폴더를 결정한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. 호출자가 `TaskDraft.setUrls(urls)`를 호출하면 중복 URL을 순서 유지하며 제거한 뒤, `SequenceMatcher`로 이전 목록과 비교해 빠진 항목의 진행 중인 parse를 취소하고 새로 추가된 URL마다 `FeatureService.parse`를 비동기 제출한다.
2. 각 URL의 parse가 끝나면 `_onParsed`가 `DraftItem.task`에 저장하고 `parseSucceeded`를 방출한다. 실패 시 `item.error`를 기록하고 `parseFailed`를 방출한다.
3. 사용자는 완료 전에 `setBaseOptions`, `setUrlCategory`, `update(url, mutate)`, `refreshFailed`로 옵션·카테고리를 수정하거나 실패 항목을 재시도할 수 있다.
4. `confirm(autoStart)` 호출 시 이미 parse가 끝난 항목은 즉시 `add(task, autoStart)`로 넘긴다. 아직 parse 중인 항목은 `confirmedOptions`·`confirmedAutoStart`를 예약해 두어, 나중에 `_onParsed`가 도착하는 즉시 자동 추가한다.
5. `confirm` 이후 `TaskDraft` 목록에는 실패(`error is not None`)한 항목만 남아 재시도할 수 있다.
6. `TaskService.add` 시 `CategoryService.outputFolderOf(task)`가 작업 이름 확장자(이중 압축 확장자 우선)를 `CATEGORY_PRESETS`/사용자 규칙과 대조해 카테고리 ID와 최종 `outputFolder`를 계산한다.

### 1.2 범위 · 통합 지점
- 제공: 다중 URL 증분 diff 파싱, 실패 항목 재파싱, 백그라운드 확정 대기(`confirmedOptions`), 외부 기파싱 작업 병합(`addParsedTasks`), 카테고리 CRUD·재정렬·확장자 기반 출력 폴더 계산.
- 제외: 파서 매칭 알고리즘(→ `link-routing.md`), 작업 추가 후 큐 적재·이름 충돌(→ `name-conflict.md`, `task-queue.md`).
- 외부 의존 · 선행 계약:
  - `link-routing.md`: `FeatureService.parse(TaskOptions)`.
  - `task-queue.md`: `add(Task, bool) -> bool` 콜백.
  - `app.config.cfg`: `isCategoryEnabled`, `categoryRules`, `downloadFolder`.
- 소유 상태 · 부작용:
  - `TaskDraft._items: list[DraftItem]`, `_baseOptions`.
  - `CategoryService._categories: list[Category]` (변경 시 `cfg.categoryRules` 저장 및 `categoriesChanged` 방출).

### 1.3 인터페이스와 데이터 의미
| 연산 · 데이터 | 입력 · 출력 / 타입 | 의미 · 제약 |
|---|---|---|
| `DraftItem` | `url`, `parseId`, `task`, `error`, `categoryOverride`, `confirmedOptions`, `confirmedAutoStart` | URL당 1개 항목. `parseId != ""`이면 현재 비동기 parse 진행 중 |
| `TaskDraft.setUrls(urls)` | `list[str] -> None` | 중복 제거 후 `SequenceMatcher` diff로 변경분만 취소·제출 |
| `TaskDraft.addParsedTasks(tasks)` | `list[Task] -> list[str]` | 브라우저 확장 등에서 이미 parse된 `Task`를 Draft에 주입. 새로 추가된 URL 목록 반환 |
| `TaskDraft.confirm(autoStart)` | `bool -> None` | 완료 항목 즉시 추가, 진행 중 항목은 백그라운드 확정 예약, 오류 항목만 `_items`에 유지 |
| `CategoryService.matchByName(filename)` | `str -> str` | `Path(filename).suffixes`에서 마지막 2개 조합(예: `tar.gz`)을 먼저 검사한 뒤 마지막 1개 검사. 없으면 `""` |
| `CategoryService.outputFolderOf(task)` | `Task -> tuple[str \| None, Path]` | `isCategoryEnabled`가 거짓이면 원본 유지. 카테고리가 있고 현재 `outputFolder == downloadFolder`일 때만 카테고리 폴더로 치환 |

### 1.4 행동 규칙과 남은 질문
| ID | 조건 · 입력 | 반드시 관찰될 결과 · 사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `TaskDraft.setUrls(urls)`에 중복 URL 포함 | 첫 등장 순서를 유지한 채 중복을 제거하고, 이전 목록과 같은 구간(`equal`)의 진행 중/완료 `DraftItem`은 유지하며 제거된 구간의 `parseId`만 취소한다 | 코드 확인 |
| R-02 | `TaskDraft.confirm()` 호출 시 `item.parseId`가 비어 있지 않고(`parse` 진행 중) `item.task is None` | 해당 항목에 `confirmedOptions`와 `confirmedAutoStart`를 설정해 `_onParsed` 완료 시 자동으로 `add`되게 한다(미예약 항목만 취소됨) | 코드 확인 |
| R-03 | `confirm()` 중 `confirmedOptions`로 백그라운드 대기하던 항목의 `_onParseFailed` 발생 | 목록에서 이미 제거된 상태면 `item.error`를 채워 `_items`에 다시 넣고 `parseFailed`·`itemsChanged`를 방출해 사용자가 볼 수 있게 복구한다 | 코드 확인 |
| R-04 | `TaskDraft.confirm()` 실행 중 `self._add(task, autoStart)`가 `TaskError` 발생 | 예외를 잡아 `failures`에 모았다가 루프 종료 후 `addFailed([task], error)` 시그널로 방출한다 | 코드 확인 |
| R-05 | `TaskDraft.addParsedTasks(tasks)` 호출 시 동일 `url` 항목에 이미 `item.task`가 있음 | 기존 항목을 덮어쓰지 않고 건너뛴다. `parseId`가 진행 중이었다면 취소하고 새 `task`로 대체한다 | 코드 확인 |
| R-06 | `CategoryService.categoryOf(task)` 호출 시 `task.category is not None` 또는 `task.isOutputFolder` | `task.category`가 지정됐으면 그대로 반환하고, 다중 파일 폴더 작업(`isOutputFolder`)이면 자동 매칭하지 않고 `""`를 반환한다 | 코드 확인 |
| R-07 | `CategoryService.outputFolderOf(task)` 호출 시 사용자가 이미 기본 `downloadFolder`가 아닌 다른 폴더를 지정함 | `task.outputFolder != Path(cfg.downloadFolder.value)`이므로 카테고리 폴더로 덮어쓰지 않고 사용자 지정 폴더를 유지한다 | 코드 확인 |
| R-08 | `CategoryService.reorder(categoryIds)`에 전체 카테고리 수와 다른 개수의 ID 전달 | 아무 변경 없이 즉시 반환한다 | 코드 확인 |

- 불변식: `CategoryService._load()` 시 `cfg.categoryRules`가 비어 있으면 8개 기본 프리셋(`CATEGORY_PRESETS`)으로 초기화해 저장한다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `app/services/task_draft.py:88-118` `TaskDraft.setUrls` | 중복 제거 및 `SequenceMatcher` 기반 증분 parse 취소/제출 규칙 | R-01 |
| C-02 | `app/services/task_draft.py:151-205` `addParsedTasks`, `confirm` | 기파싱 작업 병합, 진행 중 항목 백그라운드 확정 예약, 오류 항목 잔류 규칙 | R-02, R-04, R-05 |
| C-03 | `app/services/task_draft.py:224-264` `_onParsed`, `_onParseFailed` | 예약 확정 자동 추가 및 백그라운드 확정 실패 시 `_items` 복구 규칙 | R-02, R-03 |
| C-04 | `app/services/category_service.py:157-194` `matchByName`, `categoryOf`, `outputFolderOf` | 이중 확장자 우선 매칭, 폴더 작업 제외, 사용자 지정 폴더 보존 규칙 | R-06, R-07 |
| C-05 | `app/services/category_service.py:16-98,216-222` `CATEGORY_PRESETS`, `reorder` | 기본 카테고리 8종 및 전체 길이 일치 시 재정렬 규칙 | R-08 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태 · 입력 · 동작 | 출력 · 사후 상태 |
|---|---|---|---|
| T-01 | R-01 | `["u1", "u2"]`가 parse 중인 상태에서 `setUrls(["u1", "u3", "u1"])` 호출 | `"u1"`은 재사용, `"u2"` parse는 취소, `"u3"`만 새로 제출되며 중복 `"u1"` 제거 |
| T-02 | R-02, R-03 | `"u1"` parse 진행 중 `confirm()` 호출 후 `_onParseFailed` 발생 | `"u1"`이 오류 상태로 `_items`에 복구되고 `parseFailed` 방출 |
| T-03 | R-06, R-07 | `isCategoryEnabled=True`, `name="a.tar.gz"`, `outputFolder=downloadFolder`인 단일 파일 작업으로 `outputFolderOf` 호출 | `("cat_archive", Path(f"{downloadFolder}/Archives"))` 반환 |
| T-04 | R-07 | `name="a.mp4"`, `outputFolder=Path("/custom/dir")`인 작업으로 `outputFolderOf` 호출 | `("cat_video", Path("/custom/dir"))` 반환(폴더 유지) |

## 2부. 근거

### 2.1 요구사항별 근거 map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법 · 한계 |
|---|---|---|
| R-01, T-01 | C-01 | `TaskDraft.setUrls` 전문 열람 |
| R-02~R-05, T-02 | C-02, C-03 | `TaskDraft.confirm`, `_onParsed`, `_onParseFailed` 전문 열람 |
| R-06~R-08, T-03, T-04 | C-04, C-05 | `CategoryService` 전문 열람 |

### 2.4 검토 기록
- 방식: 메인 점검
- 대조한 R-ID: R-01~R-08 전부 (일치: `app/services/task_draft.py`, `app/services/category_service.py` 전문 대조)
- 대조하지 않은 R-ID: 없음
- 재구현: 미수행
