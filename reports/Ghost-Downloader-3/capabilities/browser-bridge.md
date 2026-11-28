---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-27
updated: 2026-11-27
sources:
  - app/services/browser_service.py
  - app/services/port_listener.py
  - app/services/websocket_stream.py
depends:
  - ../capabilities/link-routing.md
  - ../capabilities/task-queue.md
status: ready
---

# 브라우저 확장 연동 서버

> `PortListener`와 `WebSocketStream`으로 로컬 WebSocket(`PROTOCOL_VERSION = 2`)을 열고, 브라우저 확장과 페어링·토큰 인증·작업 스냅샷 구독·작업 생성(`create_task`)·작업 제어(`task_action`) 메시지를 주고받는다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. `PortListener`가 `127.0.0.1`(및 가능하면 `[::1]`)에서 설정 포트 또는 `CANDIDATE_PORTS`(14370, 24370, 34370, 44370, 38370) 중 빈 포트에 리스너를 연다.
2. 클라이언트가 WebSocket으로 연결하면 `BrowserService.handle`이 `WebSocketStream.open`(최대 메시지 `1 MiB`)을 수행하고 세션을 등록한다.
3. 미인증 세션이 `pair_request`를 보내면 `pairRequestChanged` 시그널을 방출하고, 사용자가 `approvePair`/`rejectPair`를 호출할 때 `pair_result`와 페어링 토큰을 돌려준다.
4. 세션이 `hello`를 보내면 `protocolVersion == 2`와 `cfg.browserExtensionPairToken` 일치 여부를 검증한 뒤 `hello_ack`를 보내고 인증 상태로 전환한다.
5. 인증된 세션이 `subscribe_tasks`를 보내면 현재 작업 스냅샷(`task_snapshot`)을 전송하고, 이후 `TaskService`·`SpeedMeter` 시그널 변경 시마다 스냅샷 문자열이 달라진 구독자에게만 재전송한다.
6. `create_task`는 `TaskSource` 4종을 `TaskOptions`로 변환해 `parse` → `add`(또는 `taskDraftRequested`)로 연결하고, `task_action`은 6종 동작을 `TaskService`나 파일 열기로 실행한다.

### 1.2 범위 · 통합 지점
- 제공: 후보 포트 자동 선택 리스너(`PortListener`), WebSocket 핸드셰이크/프레임 입출력(`WebSocketStream`), 페어링 요청·토큰 재발급(`regenerateToken`), `hello` 인증, 작업 스냅샷 브로드캐스트, `create_task`/`task_action`, 개발용 CRX 설치·리로드.
- 제외: 브라우저 확장 내부 UI·리소스 스니핑 로직(`browser_extension/app/`), `parse` 내부 라우팅(→ `link-routing.md`), `TaskService.add` 내부(→ `task-queue.md`).
- 외부 의존 · 선행 계약:
  - `link-routing.md`: `FeatureService.parse(TaskOptions)`.
  - `task-queue.md`: `TaskService` 상태 조회/제어 및 시그널, `SpeedMeter.speedChanged`.
  - `app.platform.desktop.openFile`, `revealInFolder`, `loadCrx`.
- 소유 상태 · 부작용:
  - `BrowserService._sessions`, `_pairRequest`, `_pairSession`.
  - 초기화 시 `cfg.browserExtensionPairToken`이 비어 있으면 `token_urlsafe(16)`을 자동 생성해 저장.

### 1.3 인터페이스와 데이터 의미
| 연산 · 데이터 | 입력 · 출력 / 타입 | 의미 · 제약 |
|---|---|---|
| `PortListener` | `isEnabled`, `port`, `shouldAutoSelect`, `fallbackPorts` | `shouldAutoSelect`가 참이고 충돌(`EADDRINUSE`/`EACCES`) 시 후보 포트를 순차 시도하며, 바인딩된 포트를 `cfg`에 저장 |
| `MessageType` | `error`, `hello`, `hello_ack`, `pair_request`, `pair_result`, `subscribe_tasks`, `task_snapshot`, `create_task`, `create_task_result`, `task_action`, `task_action_result`, `reload` | 모든 메시지는 JSON 객체이며 `type` 필수 |
| `TaskSource` | `download`, `resource`, `resource_merge`, `page_media` | `resource_merge`는 `MergeTaskOptions`, `page_media`는 `PageTaskOptions`, `download`/`resource`는 `ResourceTaskOptions`로 변환 |
| `CreateTaskStatus` | `created`, `drafted`, `rejected` | `shouldDraft` 참이거나 `add` 보류/오류 시 `drafted`, 파싱 실패 시 `rejected` |
| `TaskAction` | `toggle_pause`, `cancel`, `remove`, `redownload`, `open_file`, `open_folder` | `cancel`은 파일 포함 삭제, `remove`는 목록에서만 제거 |

### 1.4 행동 규칙과 남은 질문
| ID | 조건 · 입력 | 반드시 관찰될 결과 · 사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `PortListener._open(port)`에서 `shouldAutoSelect=True`이고 `127.0.0.1:port`가 `EADDRINUSE`/`EACCES` | `fallbackPorts` 중 다른 포트를 순차 시도해 바인딩하며, 성공 시 `cfg.set(self._port, boundPort)`로 설정을 갱신한다 | 코드 확인 |
| R-02 | 미인증 세션이 `pair_request`, `hello` 외 메시지(`subscribe_tasks`, `create_task`, `task_action`) 전송 | `code="unauthorized"` 오류를 보내고 즉시 WebSocket 연결을 닫는다 | 코드 확인 |
| R-03 | `pair_request` 수신 시 이미 다른 세션의 `_pairRequest`가 대기 중임 | 새 요청자에게 `ok=False, message="已有配对请求待处理"`로 `pair_result`를 보내고 기존 요청을 유지한다 | 코드 확인 |
| R-04 | `hello` 수신 시 `protocolVersion != 2` 또는 `token != cfg.browserExtensionPairToken` | 각각 `protocol_mismatch`(`protocolMismatched` 방출) 또는 `unauthorized` 오류를 보낸 뒤 연결을 닫는다 | 코드 확인 |
| R-05 | `BrowserService.regenerateToken()` 호출 | 새 토큰을 저장하고 모든 연결을 닫아(`isAuthenticated=False`) 기존 확장의 재인증을 강제한다 | 코드 확인 |
| R-06 | `_sendSnapshots()` 실행 시 구독자 세션의 `lastSnapshot == snapshot` | 동일한 JSON 문자열을 중복 전송하지 않고 건너뛴다 | 코드 확인 |
| R-07 | `_onTaskParsed`에서 `shouldDraft`가 참(`draft` 인자 또는 `cfg.shouldDraftTakenDownload`)이거나 `self._taskService.add(task)`가 `False`/`TaskError` | `taskDraftRequested`를 방출하고 확장에는 `status="drafted"`를 응답한다. 정상 추가 시 `status="created"`와 `taskId` 응답 | 코드 확인 |
| R-08 | `task_action`에서 `TOGGLE_PAUSE` 시 `RUNNING`인데 `not task.canPause`이거나 `COMPLETED` | `ok=False`의 `task_action_result`를 응답하고 상태를 바꾸지 않는다 | 코드 확인 |
| R-09 | `hello` 인증 시 `installType == "development"`이고 `extensionVersion > LATEST_EXTENSION_VERSION` | CRX 압축을 백그라운드로 풀어 `reload` 메시지 및 `extensionUpdated` 시그널을 보낸다 | 코드 확인 |

- 불변식: `BrowserService`는 로컬호스트(`127.0.0.1` / `::1`)에만 바인딩되며, 인증된 세션만 작업 생성·제어·스냅샷 구독이 가능하다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `app/services/port_listener.py:135-182` `_setState`, `_open` | 후보 포트 폴백 및 바인딩 포트 설정 자동 저장 규칙 | R-01 |
| C-02 | `app/services/websocket_stream.py:27-82` `WebSocketStream` | `websockets.ServerProtocol` 프레임 조립 및 송수신 계약 | R-02 |
| C-03 | `app/services/browser_service.py:49-151` `MessageType`, `TaskAction`, `TaskSource`, `toTaskOptions` | 메시지 enum, 4종 `TaskSource` → `TaskOptions` 매핑 규칙 | R-07, R-08 |
| C-04 | `app/services/browser_service.py:340-467` `_sendSnapshots`, `_onMessageReceived`, `_onPairRequested`, `_onHello` | 스냅샷 중복 제거, 인증 게이트, 페어링 경합, 버전·토큰 검증, 개발용 CRX 업데이트 | R-02, R-03, R-04, R-06, R-09 |
| C-05 | `app/services/browser_service.py:468-600` `_onCreateTask`, `_onTaskParsed`, `_onTaskAction` | `decryptionKeys`/제목 접미사 유지, `created`/`drafted`/`rejected` 분기, 6종 액션 처리 | R-07, R-08 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태 · 입력 · 동작 | 출력 · 사후 상태 |
|---|---|---|---|
| T-01 | R-02 | `hello`를 보내지 않은 세션이 `create_task` 메시지 전송 | `{"type": "error", "code": "unauthorized", ...}` 수신 후 연결 종료 |
| T-02 | R-04 | `protocolVersion: 1` 또는 잘못된 `token`으로 `hello` 전송 | `protocol_mismatch` 또는 `unauthorized` 오류 응답 후 연결 종료 |
| T-03 | R-07 | `shouldDraftTakenDownload=False`, 정상 URL로 `create_task` 전송 및 `add` 성공 | `CREATE_TASK_RESULT(status="created", taskId="tsk_...")` 응답 |
| T-04 | R-08 | `COMPLETED` 상태 작업에 `task_action(TOGGLE_PAUSE)` 전송 | `TASK_ACTION_RESULT(ok=False, message="任务已完成")` 응답 |

## 2부. 근거

### 2.1 요구사항별 근거 map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법 · 한계 |
|---|---|---|
| R-01 | C-01 | `PortListener` 전문 열람 |
| R-02, T-01 | C-02, C-04 (`387-390`) | `_onMessageReceived` 전문 열람 |
| R-03 | C-04 (`401-416`) | `_onPairRequested` 전문 열람 |
| R-04, T-02 | C-04 (`418-430`) | `_onHello` 전문 열람 |
| R-05 | `app/services/browser_service.py:229-238` `regenerateToken` | `browser_service.py` 전문 열람 |
| R-06 | C-04 (`340-355`) | `_sendSnapshots` 전문 열람 |
| R-07, T-03 | C-03, C-05 (`468-532`) | `_onCreateTask`, `_onTaskParsed` 전문 열람 |
| R-08, T-04 | C-05 (`534-600`) | `_onTaskAction` 전문 열람 |
| R-09 | C-04 (`447-466`) | `_onHello` 개발용 확장 업데이트 분기 열람 |

### 2.4 검토 기록
- 방식: 메인 점검
- 대조한 R-ID: R-01~R-09 전부 (일치: `browser_service.py`, `port_listener.py`, `websocket_stream.py` 전문 대조)
- 대조하지 않은 R-ID: 없음
- 재구현: 미수행

## 적용 메모
| 관련 R-ID | 원본과 다르게 할 점 | 이유 | 바뀌는 인터페이스 · 흐름 · 사례 |
|---|---|---|---|
| R-03, R-07 | PySide6 없이 자체 웹 UI 백엔드로 이 WebSocket 서버를 쓸 경우, `approvePair`/`rejectPair` 및 `taskDraftRequested` 시그널을 자체 UI 승인/드래프트 엔드포인트에 연결한다 | PySide6 `MainWindow`/`OobeWindow` 제거 목적 | 프로토콜 자체는 PySide6에 의존하지 않으며 `OPEN_FILE`/`OPEN_FOLDER`만 OS 유틸리티에 의존 |
