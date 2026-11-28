---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-27
updated: 2026-11-27
sources:
  - app/models/task.py
  - app/models/serialization.py
  - app/checksum.py
depends: []
status: ready
---

# Task · Step · 옵션 모델

> 모든 Feature Pack이 공유하는 `Task`, `TaskStep`, `TaskOptions` 계열, `TaskError`, 그리고 서브클래스 레지스트리 기반 JSON 직렬화/역직렬화와 체크섬 유틸리티를 정의한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. 파서 입력은 `TaskOptions`(또는 하위 `ResourceTaskOptions`, `PageTaskOptions`, `MergeTaskOptions`)로 구성된다.
2. 파서가 생성한 `Task` 서브클래스 인스턴스는 `__post_init__`에서 `name`을 안전한 파일명으로 정규화하고 각 `TaskStep`에 자신을 바인딩(`_bindTask`)한 뒤 `updateStatus()`로 초기 상태를 집계한다.
3. 실행 시 `Task.run(reportSpeed, waitForSpeedLimit)`이 `pendingSteps()`(`stepIndex` 오름차순, 선택된 파일에 해당하고 미완료인 step)를 순차 실행한다.
4. 각 `TaskStep`이 상태를 변경하거나 오류를 기록하면 `Task.updateStatus()`가 호출되어 `Task.status`와 `Task.files` 진행률을 재계산한다.
5. `Task.status`가 `COMPLETED`에 도달하면 `Task.partPath`(`{outputPath}.ghd`)를 삭제한다.
6. 저장 및 복원 시 `toDict`/`fromDict`가 `__init_subclass__`로 채워진 `_registry`를 조회해 원래 서브클래스 타입으로 복원한다.

### 1.2 범위 · 통합 지점
- 제공: `TaskStatus`(5종), `SpecialFileSize`, `TaskError`/`toTaskError`, `RemoteFile`, `TaskOptions` 계열, `TaskFile`, `TaskStep`, `Task`, `toDict`/`fromDict`/`filterFields`, `toChecksum`/`matchChecksum`.
- 제외: 작업 큐 스케줄링·동시 실행 제한·디바운스 저장(→ `task-queue.md`), 디스크 이름 충돌 처리(→ `name-conflict.md`).
- 외부 의존 · 선행 계약:
  - `app.platform.filesystem` (`deletePath`, `splitStemExt`, `toSafeFilename`), `app.config.cfg`.
- 소유 상태 · 부작용:
  - 클래스 수준 레지스트리 `Task._registry`, `TaskStep._registry` (모듈 로드 시 `__init_subclass__`로 자동 등록).
  - `Task.run()` 완료 시 `{outputPath}.ghd` 삭제, `Task.deleteFiles()`/`deletePlaceholders()` 시 디스크 파일·`.ghd`·Placeholder 정리.

### 1.3 인터페이스와 데이터 의미
| 연산 · 데이터 | 입력 · 출력 / 타입 | 의미 · 제약 |
|---|---|---|
| `TaskStatus` | `WAITING`, `RUNNING`, `PAUSED`, `COMPLETED`, `FAILED` | 직렬화 시 enum `name` 문자열로 저장 |
| `TaskOptions` | `url`, `outputFolder`, `headers`, `clientProfile`, `userAgent`, `sourceUserAgent`, `subworkerCount`, `file: RemoteFile \| None` | `frozen=True`. `isProbed`는 `file is not None` |
| `RemoteFile` | `name`, `fileSize`, `canUseRangeRequests`, `lastModified`, `contentType` | `matchType(suffixes, contentTypes)`: 확장자가 있고 `.asp/.aspx/.cgi/.jsp/.php`가 아니면 확장자 우선, 아니면 `contentType` 비교 |
| `TaskFile` | `index`, `relativePath`, `size`, `selected`, `downloadedBytes`, `completed` | 다중 파일 작업(예: ZIP·BT·재생목록)에서 개별 항목 표현 |
| `TaskStep` | `stepIndex`, `fileIndex`, `stepId` (`stp_<hex>`), `status`, `progress`, `receivedBytes`, `speed`, `error` | `error`는 `init=False, repr=False`라 직렬화에서 제외됨 |
| `Task` | `name`, `url`, `packId`, `taskId` (`tsk_<hex>`), `status`, `steps`, `files`, `outputFolder`, `fileSize`, `category`, `shouldSeed`, `checksums` | `isOutputFolder`는 `len(files or []) > 1`. `partPath`는 `{outputPath}.ghd` |
| `toDict` / `fromDict` | `Task \| TaskStep <-> dict` | 서브클래스면 `"type": "<module>.<class>"` 포함. `fromDict`는 구버전 호환을 위해 모듈 경로 없는 순수 클래스명(`"BilibiliTask"` 등) 일치도 복원(`_typeByName`) |

### 1.4 행동 규칙과 남은 질문
| ID | 조건 · 입력 | 반드시 관찰될 결과 · 사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `Task.__post_init__` 또는 `Task.setName` 호출 | `toSafeFilename`으로 파일명을 정제한다(빈 값이면 `"download"` 또는 기존 `name` 폴백) | 코드 확인 |
| R-02 | `Task.updateStatus()` 호출 시 선택된 step 목록(`selectedIndexes` 기준)이 비어 있지 않음 | 우선순위: 하나라도 `FAILED` → `FAILED`; 모두 `COMPLETED` → `COMPLETED`(`completedAt` 기록, `fileSize <= 0`이면 수신 바이트로 보정); 하나라도 `RUNNING` → `RUNNING`; 모두 `PAUSED` 또는 `COMPLETED` → `PAUSED`; 그 외 → `WAITING` | 코드 확인 |
| R-03 | `Task.setStatus(status)` 호출 | 선택된 step 중 `COMPLETED`가 아닌 step만 대상 상태로 변경한다. `RUNNING` 전환 시 기존 `FAILED` step은 `progress=0, receivedBytes=0, error=None`으로 초기화한 뒤 `RUNNING`으로 둔다 | 코드 확인 |
| R-04 | `Task.pendingSteps()` 순회 중 `Task.status != RUNNING`이 되거나 step이 선택 해제/완료 상태임 | `stepIndex` 오름차순으로 내보내되, `status != RUNNING`이면 즉시 중단하고 비선택·완료 step은 건너뛴다 | 코드 확인 |
| R-05 | `Task.run()` 중 step에서 `CancelledError` 외 예외 발생 | 현재 실행 중이던 `currentStep`에 `setError(toTaskError(e))`를 호출해 `FAILED` 상태로 전이한 뒤 예외를 다시 던진다 | 코드 확인 |
| R-06 | `Task.run()`이 정상 완료되어 `Task.status == COMPLETED` | `self.partPath`(`{outputPath}.ghd`)를 삭제한다 | 코드 확인 |
| R-07 | `fromDict(data, cls)`로 저장된 `Task`/`TaskStep` 역직렬화 | `type` 필드로 `_registry`를 찾고 없으면 기본 `cls`로 폴백하며, `filterFields`로 `init=True`이고 `@property`가 아닌 필드만 추려 생성한다 | 코드 확인 |
| R-08 | `toChecksum(path, algorithm, onProgress)` 실행 | `4 MiB` 청크 단위로 스레드 풀(`asyncio.to_thread`)에서 해시를 계산하고, `shake_128`/`shake_256`은 각각 `32`/`64`바이트 길이를 사용한다 | 코드 확인 |

- 불변식: `Task.__hash__`는 `hash(self.taskId)`로 고정되어 가변 필드 변경 후에도 해시 컬렉션에서 동일성을 유지한다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `app/models/task.py:321-328` `__post_init__`, `setName` | `toSafeFilename` 파일명 정규화 및 폴백 규칙 | R-01 |
| C-02 | `app/models/task.py:376-423` `updateStatus`, `setStatus` | step 상태 → `Task.status` 집계 우선순위 및 `FAILED` 재시작 초기화 규칙 | R-02, R-03 |
| C-03 | `app/models/task.py:458-502` `pendingSteps`, `run` | `stepIndex` 순차 실행, 취소 전파, 예외 → `TaskError` 매핑 및 `.ghd` 삭제 | R-04, R-05, R-06 |
| C-04 | `app/models/serialization.py:11-94` `_typeByName`, `toDict`, `fromDict`, `filterFields` | `_registry` 복원, 구버전 클래스명 호환, `@property` 제외 필드 필터링 | R-07 |
| C-05 | `app/checksum.py:10-33` `SHAKE_LENGTHS`, `toChecksum`, `matchChecksum` | `4 MiB` 청크 해시 계산 및 SHAKE 길이 고정값 | R-08 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태 · 입력 · 동작 | 출력 · 사후 상태 |
|---|---|---|---|
| T-01 | R-02 | step 0=`COMPLETED`, step 1=`PAUSED`인 `Task`에서 `updateStatus()` 호출 | `Task.status`는 `PAUSED`가 된다 |
| T-02 | R-03 | step 0=`COMPLETED`, step 1=`FAILED`(progress=40)인 `Task`에 `setStatus(RUNNING)` 호출 | step 0은 `COMPLETED` 유지, step 1은 `progress=0, receivedBytes=0, error=None, status=RUNNING`이 된다 |
| T-03 | R-05 | `Task.run()` 중 step 0이 `RuntimeError("boom")` 발생 | step 0 `status=FAILED`, `step.error`에 `TaskError` 설정, `Task.status=FAILED`, 예외 재전파 |
| T-04 | R-07 | `"type": "LegacyUnknownTask"`가 들어 있는 dict로 `fromDict(data, Task)` 호출 | `_registry`에 없으므로 `Task`로 폴백 생성되며 알 수 없는 필드는 `filterFields`에서 무시됨 |

## 2부. 근거

### 2.1 요구사항별 근거 map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법 · 한계 |
|---|---|---|
| R-01 | `app/models/task.py:321-328` `__post_init__`, `setName` | `app/models/task.py` 전문 열람 |
| R-02, T-01 | C-02 (`376-399`) | `Task.updateStatus` 전문 열람 |
| R-03, T-02 | C-02 (`401-423`) | `Task.setStatus` 전문 열람 |
| R-04 | C-03 (`458-466`) | `Task.pendingSteps` 전문 열람 |
| R-05, T-03 | C-03 (`480-502`) | `Task.run` 전문 열람 |
| R-06 | C-03 (`493-494`) | `Task.run` 전문 열람 |
| R-07, T-04 | C-04 | `app/models/serialization.py` 전문 열람 |
| R-08 | C-05 | `app/checksum.py` 전문 열람 |

### 2.4 검토 기록
- 방식: 둘 다 (메인 점검 + 독립 검토 `lean-reviewer`)
- 대조한 R-ID: R-01~R-08 전부 (일치; 검토에서 지적된 `C-01` R-01 매핑 및 1.3 `_typeByName` 설명 수정 반영)
- 대조하지 않은 R-ID: 없음
- 재구현: 미수행
