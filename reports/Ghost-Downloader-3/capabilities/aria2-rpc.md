---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-27
updated: 2026-11-27
sources:
  - app/services/aria2_rpc.py
  - app/services/port_listener.py
  - app/services/websocket_stream.py
depends:
  - ../capabilities/link-routing.md
  - ../capabilities/task-queue.md
status: ready
---

# aria2 호환 RPC

> HTTP `POST`와 WebSocket(`/jsonrpc`)으로 JSON-RPC 2.0 요청을 받아 토큰 검증과 경로 정제를 거친 뒤 `aria2.getVersion` · `aria2.getGlobalOption` · `aria2.addUri` 및 `system.multicall` · 배치를 처리한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. `PortListener`가 `cfg.aria2RpcPort`(기본 `16800`)에서 연결을 받아 `Aria2RpcService.handle`로 넘긴다.
2. 요청 메서드가 `OPTIONS`면 CORS preflight 헤더와 함께 `200`을 응답하고, 경로가 `/jsonrpc`가 아니면 `404`를 반환한다.
3. `GET` + `Upgrade: websocket`이면 `WebSocketStream.open`(최대 `2 MiB`) 후 메시지마다 `_run()`을 실행한다. `POST`면 `Content-Length`만큼(`MAX_REQUEST_SIZE = 2 MiB` 이하) 읽어 `_run()` 결과를 `application/json-rpc`로 응답한다.
4. `_run()`은 JSON 파싱 실패 시 `-32700`, 배치(`list`)면 각 `dict` 요소를 순회하고, 단일 객체면 `_runRequest()`로 `id`·`method`·`params` 유효성을 검사한 뒤 `system.multicall` 또는 `_runMethod()`를 호출한다.
5. `_runMethod()`는 첫 인자가 `"token:..."`이면 토큰을 분리해 `cfg.aria2RpcToken`과 대조한다(불일치 시 `1초` 대기 후 `Unauthorized`).
6. `aria2.addUri`는 `parseTarget(options, defaultFolder)`로 `dir`/`out` 경로 안전성을 검증한 뒤 `FeatureService.parse`를 비동기 제출하고 즉시 16자리 hex GID(`token_hex(8)`)를 반환한다. 파싱 완료 후 `shouldDraftTakenDownload` 또는 `add` 실패에 따라 `taskDraftRequested`를 방출한다.

### 1.2 범위 · 통합 지점
- 제공: HTTP/WebSocket JSON-RPC 2.0 수신, CORS preflight, 배치·`system.multicall`, 토큰 인증, `aria2.getVersion`/`getGlobalOption`/`addUri` 3개 메서드, `dir`/`out` 경로 정제 및 트래버설 차단.
- 제외: `aria2.tellStatus`·`pause`·`remove` 등 상태 조회·제어 메서드(미지원), 실제 다운로드 실행(→ `task-queue.md`).
- 외부 의존 · 선행 계약:
  - `link-routing.md`: `FeatureService.parse(TaskOptions)`.
  - `task-queue.md`: `TaskService.add(Task)`.
  - `app.config.cfg`: `aria2RpcPort`, `aria2RpcToken`, `aria2RpcEmulateFingerprint`, `downloadFolder`, `shouldDraftTakenDownload`.
- 소유 상태 · 부작용:
  - 영속 상태 없음. 시그널 `taskDraftRequested`, `parseFailed` 방출.

### 1.3 인터페이스와 데이터 의미
| 연산 · 데이터 | 입력 · 출력 / 타입 | 의미 · 제약 |
|---|---|---|
| 엔드포인트 | `POST /jsonrpc`, `GET /jsonrpc` (WS), `OPTIONS *` | `MAX_REQUEST_SIZE = 2 MiB`. 모든 HTTP 응답에 `Access-Control-Allow-Origin: *` 포함 |
| JSON-RPC 오류 코드 | `-32700` (Parse), `-32600` (Invalid Request), `-32602` (Invalid Params), `1` (`ARIA2_ERROR`) | HTTP 상태 코드는 배치·성공 `200`, 코드 `1` 또는 `-32600`이면 `400`, 그 외 오류는 `500` |
| `aria2.getVersion` | `-> {"version": VERSION, "enabledFeatures": ["HTTPS"]}` | 앱 버전 반환 |
| `aria2.getGlobalOption` | `-> {"dir": cfg.downloadFolder.value}` | 기본 다운로드 폴더 반환 |
| `aria2.addUri` | `[uris: list[str], options?: dict] -> str` | `uris[0]`만 사용. `header`, `user-agent`, `referer`, `dir`, `out` 옵션 해석. `aria2RpcEmulateFingerprint`가 거짓이면 `clientProfile="raw"` |

### 1.4 행동 규칙과 남은 질문
| ID | 조건 · 입력 | 반드시 관찰될 결과 · 사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `OPTIONS` 요청 수신 | 경로와 무관하게 `200`과 `Access-Control-Allow-Origin: *` 및 preflight 헤더(`origin`·`access-control-request-method` 존재 시)를 반환한다 | 코드 확인 |
| R-02 | `OPTIONS`가 아니고 `request.path != "/jsonrpc"` | `404`를 반환한다 | 코드 확인 |
| R-03 | `cfg.aria2RpcToken`이 비어 있지 않고 요청 토큰이 불일치 | `await asyncio.sleep(1)`(`UNAUTHORIZED_DELAY`) 후 `code=1, message="Unauthorized"` 오류를 반환한다 | 코드 확인 |
| R-04 | `aria2.getVersion`, `aria2.getGlobalOption`, `aria2.addUri` 외 메서드 호출 | `code=1, message="No such method: <method>"` 오류를 반환한다 | 코드 확인 |
| R-05 | `parseTarget`에서 `out`에 Windows 드라이브 문자(`C:...`) 또는 `..` 세그먼트 포함 | `RpcError("Invalid out path.")` (`code=1`)로 거부한다 | 코드 확인 |
| R-06 | `parseTarget`에서 `out`이 `/`·`\`로 끝나거나 마지막 세그먼트가 `.` | 파일명(`name`)은 `""`로 두고 폴더 경로만 각 세그먼트를 `toSafeFilename(..., fallback="_")`로 정제해 사용한다 | 코드 확인 |
| R-07 | `aria2.addUri`의 `uris`가 비어 있지 않고 유효함 | 실제 `parse` 완료를 기다리지 않고 즉시 `token_hex(8)` GID를 반환한 뒤 백그라운드에서 `parse`를 수행한다 | 코드 확인 |
| R-08 | `_onTaskParsed`에서 `cfg.shouldDraftTakenDownload`가 참이거나 `self._addTask(task)`가 `TaskError` 발생 | `taskDraftRequested` 시그널을 방출한다 | 코드 확인 |
| R-09 | `system.multicall` 호출 중 개별 항목에서 `RpcError` 발생 | 전체 호출을 실패시키지 않고 해당 항목 위치에 `{"code": 1, "message": ...}`를 담아 결과 배열을 반환한다 | 코드 확인 |

- 불변식: `toHeaders(options)`는 `header` 목록에 이미 `User-Agent`나 `Referer`가 대소문자 무관하게 들어 있으면 `user-agent`/`referer` 옵션으로 덮어쓰지 않는다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `app/services/aria2_rpc.py:55-84,152-192` `buildHttpResponse`, `toHttpStatus`, `handle`, `_runHttp`, `_runWebSocket` | CORS 헤더, HTTP 상태 매핑(200/400/500), 2 MiB 제한, HTTP/WS 분기 | R-01, R-02 |
| C-02 | `app/services/aria2_rpc.py:91-135` `toHeaders`, `parseTarget` | 헤더 우선순위, `dir`/`out` 결합, 드라이브/`..` 거부, `toSafeFilename` 폴더 정제 | R-05, R-06 |
| C-03 | `app/services/aria2_rpc.py:193-252` `_run`, `_runRequest`, `_runMulticall`, `_runMethod` | 배치·multicall 오류 격리, 1초 인증 지연, 지원 메서드 3종 | R-03, R-04, R-09 |
| C-04 | `app/services/aria2_rpc.py:253-292` `_addUri`, `_onTaskParsed`, `_onTaskParseFailed` | 즉시 GID 반환, `aria2RpcEmulateFingerprint` 분기, draft/add 시그널 처리 | R-07, R-08 |

### 1.6 수락 사례
출처: 모두 구현에서 도출 (원본 `tests/test_aria2_rpc_service.py`와 동일 계약)

| T-ID | 관련 R-ID | 사전 상태 · 입력 · 동작 | 출력 · 사후 상태 |
|---|---|---|---|
| T-01 | R-03 | `cfg.aria2RpcToken="secret"`일 때 토큰 없이 `aria2.getVersion` 호출 | 약 1초 지연 후 HTTP `400`, JSON-RPC `{"code": 1, "message": "Unauthorized"}` |
| T-02 | R-04 | `aria2.tellStatus` 호출 | HTTP `400`, `{"code": 1, "message": "No such method: aria2.tellStatus"}` |
| T-03 | R-05 | `aria2.addUri([["http://test/f.zip"], {"out": "../evil.zip"}])` 호출 | HTTP `400`, `{"code": 1, "message": "Invalid out path."}` |
| T-04 | R-06 | `aria2.addUri([["http://test/a.mp4"], {"out": "CON/sub/"}])` 호출 | `_CON/sub` 안전 폴더가 생성되고 파일명 오버라이드 없이 파서 결정 이름 사용 |

## 2부. 근거

### 2.1 요구사항별 근거 map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법 · 한계 |
|---|---|---|
| R-01, R-02 | C-01 (`152-169`) | `Aria2RpcService.handle` 전문 열람 |
| R-03, R-04, T-01, T-02 | C-03 (`235-251`) | `_runMethod` 전문 열람 |
| R-05, R-06, T-03, T-04 | C-02 (`108-135`) | `parseTarget` 전문 열람 |
| R-07, R-08 | C-04 (`253-292`) | `_addUri`, `_onTaskParsed` 전문 열람 |
| R-09 | C-03 (`222-233`) | `_runMulticall` 전문 열람 |

### 2.4 검토 기록
- 방식: 메인 점검
- 대조한 R-ID: R-01~R-09 전부 (일치: `aria2_rpc.py`, `port_listener.py`, `websocket_stream.py` 전문 대조)
- 대조하지 않은 R-ID: 없음
- 재구현: 미수행
