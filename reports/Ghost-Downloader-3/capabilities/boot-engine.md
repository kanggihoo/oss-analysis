---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-27
updated: 2026-11-27
sources:
  - Ghost-Downloader-3.py
  - app/startup.py
  - app/engine.py
  - app/platform/instance.py
  - app/services/coroutine_runner.py
depends: []
status: ready
---

# 부팅 · 엔진 조립 · 단일 인스턴스

> 앱 실행 시 이미 동작 중인 인스턴스로 인자를 전달하거나 단일 인스턴스를 확보한 뒤, `Engine`의 8개 핵심 서비스와 비동기 실행기(`CoroutineRunner`)를 조립해 시작·종료한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. 프로세스가 시작되면 `instance.request(argv, cwd)`가 로컬 IPC(`QLocalSocket`)로 기존 인스턴스에 실행 인자를 전달한다. 기존 인스턴스가 응답하면 그 `exitCode`로 즉시 종료한다.
2. 응답이 없으면(또는 `ghd` 호출이 새 인스턴스를 띄워 재시도한 뒤에도 본 프로세스이면) `setupEnvironment()`로 로그·설정·플랫폼 패치를 초기화한다.
3. `instance.open(app, argv, cwd)`가 `QSharedMemory` 잠금을 획득하고 `PrimaryInstance` 로컬 서버를 열어 단일 인스턴스를 확정한다.
4. `startApp()`이 `createEngine(application)`을 호출해 전용 백그라운드 스레드 `asyncio` 루프를 도는 `CoroutineRunner`와 `Engine` 내부 서비스 8개를 조립한다.
5. `loadPacks()`가 Feature Pack을 시드·로드하고, `engine.start()`가 저장 작업 복원 → pack 활성화 → 브라우저 확장 리스너 → aria2 RPC 리스너 순으로 가동한 뒤 `primaryInstance.start(cli.run)`으로 대기 중인 인자를 처리한다.
6. 종료 시(`aboutToQuit`) `engine.stop()`이 작업·저장·속도계·리스너·pack 비활성화·최종 저장을 순서대로 수행하고, `updateService.apply()` 후 `coroutineRunner.stop()` 및 `primaryInstance.close()`로 정리한다.

### 1.2 범위 · 통합 지점
- 제공: 단일 인스턴스 보장, 실행 중 인스턴스로의 `argv`/`cwd` IPC 전달, 비동기 코루틴 브리지(`CoroutineRunner`), `Engine` 서비스 조립 및 시작/종료 수명주기.
- 제외: 개별 서비스(`TaskService`, `FeatureService`, `BrowserService`, `Aria2RpcService`, `Cli`)의 내부 비즈니스 로직, OOBE/메인 윈도우 UI 세부 동작.
- 외부 의존 · 선행 계약:
  - `Application`: Qt 이벤트 루프, `aboutToQuit`, `openRequested`, `activated` 시그널 제공.
  - OS 플랫폼 이벤트 루프: Windows `winloop`, 그 외 `uvloop`.
- 소유 상태 · 부작용:
  - `QSharedMemory` 및 `QLocalServer` 이름 `GhostDownloader-<USER_ID>` 점유(Linux는 D-Bus `org.freedesktop.Application` 등록).
  - 전용 데몬 스레드의 `asyncio` 이벤트 루프 수명 관리.

### 1.3 인터페이스와 데이터 의미
| 연산 · 데이터 | 입력 · 출력 / 타입 | 의미 · 제약 |
|---|---|---|
| `instance.request(argv, cwd)` | `(list[str], str) -> int \| None` | 기존 인스턴스에 전달 성공 시 `exitCode`, 없으면 `None`. `ghd` 호출이면 백그라운드 `--silence` 프로세스를 띄우고 최대 30초(`1500 * 0.02s`) 폴링 |
| `instance.open(app, argv, cwd)` | `(Application, list[str], str) -> PrimaryInstance \| None` | 잠금 경합 해소 구간을 위해 최대 50회(`50 * 0.02s`) 재시도. 획득 실패 시 `None` |
| `Invocation` | `argv: list[str]`, `cwd: str`, `reply: Callable[[Reply], None]` | IPC 또는 최초 실행으로 들어온 명령 단위. `PrimaryInstance.start` 전까지 `_pending`에 적재 |
| `Reply` | `output: str`, `exitCode: int` | IPC 응답 페이로드. JSON 한 줄(`\n` 구분)로 직렬화 |
| `CoroutineRunner.submit(work, done, failed, *, owner)` | `Coroutine -> str` (`wrk_<hex>`) | 백그라운드 `asyncio` 루프에 태스크 예약. 완료/실패 콜백은 `dispatcher`를 통해 메인 스레드로 전달. `owner` 지정 시 `destroyed`에 취소 연결 |
| `Engine.start()` / `Engine.stop()` | `None -> None` | 서비스 8개 일괄 기동 및 안전 종료 |

### 1.4 행동 규칙과 남은 질문
| ID | 조건 · 입력 | 반드시 관찰될 결과 · 사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 이미 실행 중인 인스턴스가 `QLocalServer`에서 응답함 | `instance.request`가 출력을 인쇄하고 `Reply.exitCode`를 반환하며 새 앱을 띄우지 않는다 | 코드 확인 |
| R-02 | `ghd`로 시작했으나 실행 중인 인스턴스가 없음 | `create()`가 `--silence` 플래그로 백그라운드 프로세스를 분리 실행하고, 최대 1500회(0.02s 간격) 연결을 재시도한다. 시간 초과 또는 조기 종료 시 `UNAVAILABLE`(exitCode 1) 반환 | 코드 확인 |
| R-03 | `PrimaryInstance`가 `start(run)` 호출 전에 IPC/초기 인자를 수신함 | `_pending` 리스트에 보관했다가 `start(run)` 호출 시 순서대로 `run(invocation)`을 실행하고 비운다 | 코드 확인 |
| R-04 | `CoroutineRunner.submit`에 `owner`를 전달함 | 완료/실패 콜백은 `isAlive(owner)`가 참일 때만 호출되며, `owner.destroyed` 발생 시 해당 `workId`를 취소한다 | 코드 확인 |
| R-05 | `Engine` 조립 시 서비스 연결 | `CategoryService`, `SpeedMeter`, `TaskService`, `NameConflictQueue`, `RuntimeStatusService`, `FeatureService`, `BrowserService`, `Aria2RpcService` 및 두 `PortListener`를 생성하고 `taskService.nameConflicted`를 `nameConflictQueue.add`에 연결한다 | 코드 확인 |
| R-06 | `Engine.start()` 호출 | `taskService.resumeSaved()` → `featureService.activate()` → `browserListener.start()` → `aria2RpcListener.start()` 순서로 실행한다 | 코드 확인 |
| R-07 | `Engine.stop()` 호출 | `taskService.stop()` → `taskService.flush()` → `speedMeter.stop()` → `browserListener.stop()` → `aria2RpcListener.stop()` → `featureService.deactivate()` → `taskService.flush()` 순서로 실행한다 | 코드 확인 |

- 불변식: `Engine.stop()`은 종료 직전과 `deactivate()` 이후 총 두 번 `taskService.flush()`를 호출해 작업 상태 유실을 막는다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `app/platform/instance.py:80-112` `request`, `open` | `ghd` 분기, 1500회/50회 재시도, `QSharedMemory` + `QLocalSocket` 단일 인스턴스 프로토콜 | R-01, R-02 |
| C-02 | `app/platform/instance.py:115-192` `PrimaryInstance` | `QLocalServer` 수신/응답 JSON 포맷 및 `_pending` 지연 실행 규칙 | R-03 |
| C-03 | `app/services/coroutine_runner.py:38-124` `CoroutineRunner` | `submit`·`cancel`·`post`·`stop`의 스레드 간 디스패치 및 `owner` 수명 가드 | R-04 |
| C-04 | `app/engine.py:23-67` `Engine` | 서비스 8개 생성자 주입 그래프와 `start`/`stop` 호출 순서 | R-05, R-06, R-07 |
| C-05 | `app/startup.py:62-82` `createEngine` | `winloop`/`uvloop` 선택 및 `CoroutineRunner`·`Engine` 바인딩 | R-05 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태 · 입력 · 동작 | 출력 · 사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 인스턴스 A가 `GhostDownloader-<UID>`로 대기 중일 때, 인스턴스 B가 `argv=["app", "https://example.com/a.zip"]`로 실행됨 | B가 JSON 요청을 보내고 `exitCode` 수신 후 종료. A의 `run`이 해당 인자를 처리 |
| T-02 | R-02 | 실행 중인 인스턴스 없이 `ghd tasks` 실행 | 백그라운드 `--silence` 인스턴스를 띄운 뒤 IPC 응답을 받아 JSON 출력 후 종료 |
| T-03 | R-04 | `CoroutineRunner.submit(coro, done=cb, owner=obj)` 실행 중 `obj.destroyed` 발생 | 백그라운드 태스크가 `cancel()`되고 `cb`는 호출되지 않음 |
| T-04 | R-06, R-07 | `Engine.start()` 후 `Engine.stop()` 호출 | `resumeSaved` → `activate` → 리스너 시작 순서 후, 종료 시 정지 → `flush` → 비활성화 → 재`flush` 실행 |

## 2부. 근거

### 2.1 요구사항별 근거 map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법 · 한계 |
|---|---|---|
| R-01, T-01 | C-01, `Ghost-Downloader-3.py:393-394` | `instance.request`와 `instance.py` 본문 직접 열람 |
| R-02, T-02 | C-01, `app/platform/instance.py:72-98` `create`, `request` | `instance.py` 전문 열람 |
| R-03 | C-02 | `PrimaryInstance.__init__`, `start`, `_receive` 열람 |
| R-04, T-03 | C-03 | `CoroutineRunner` 전문 열람 |
| R-05 | C-04, C-05 | `Engine.__init__`, `createEngine` 전문 열람 |
| R-06, R-07, T-04 | C-04 | `Engine.start`, `Engine.stop` 전문 열람 |

### 2.4 검토 기록
- 방식: 메인 점검
- 대조한 R-ID: R-01~R-07 전부 (일치: `instance.py`, `coroutine_runner.py`, `engine.py`, `startup.py`, `Ghost-Downloader-3.py` 전문 대조)
- 대조하지 않은 R-ID: 없음
- 재구현: 미수행

## 적용 메모
| 관련 R-ID | 원본과 다르게 할 점 | 이유 | 바뀌는 인터페이스 · 흐름 · 사례 |
|---|---|---|---|
| R-01~R-05 | PySide6 UI(`Ghost-Downloader-3.py`의 `setupEnvironment`·`startApp` UI 결선)를 제거하고 헤드리스 데몬으로 구동할 경우, `createEngine`의 `QTimer.singleShot`·`QFileSystemWatcher`와 `PrimaryInstance`의 `QLocalServer`/`QSharedMemory`를 표준 Python `asyncio`/소켓·`watchdog` 등으로 대체한다 | PySide6 런타임 의존 제거 목적 | `CoroutineRunner`의 `dispatcher`는 메인 스레드 루프(또는 동기 콜백)로 바뀌고, `TaskService` 파일 감시자는 `QFileSystemWatcher` 호환 어댑터가 필요 |
