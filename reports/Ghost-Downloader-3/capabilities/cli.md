---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-27
updated: 2026-11-27
sources:
  - app/cli.py
  - app/platform/cli_install.py
  - tools/ghd/ghd.c
depends:
  - ../capabilities/boot-engine.md
  - ../capabilities/link-routing.md
  - ../capabilities/task-queue.md
status: ready
---

# CLI `ghd`

> `PrimaryInstance` 로컬 IPC로 전달된 `argv`를 받아 `ghd` 8개 서브명령(`probe`, `add`, `tasks`, `task`, `pause`, `start`, `remove`, `wait`)의 JSON 응답을 돌려주거나, 일반 URI 실행·창 활성화를 처리하며, Windows 전달용 래퍼(`ghd.c`)와 PATH/심볼릭 링크 설치를 제공한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. 사용자가 터미널에서 `ghd <command> ...`를 실행하면(Windows는 `bin/ghd.exe`가 상위 `Ghost-Downloader-3.exe ghd ...`를 호출), `instance.request(argv, cwd)`가 `invocation = ["ghd", *argv[1:]]`를 만들어 기존 인스턴스에 보낸다.
2. 기존 인스턴스가 없으면 `instance.create()`가 `--silence` 플래그로 백그라운드 인스턴스를 띄운 뒤 응답을 받아 JSON을 출력한다.
3. 주 인스턴스의 `Cli.run(invocation)`은 `argv[0] != "ghd"`면 `_open(argv, cwd)`로 URI 열기 또는 창 활성화를 수행하고 빈 성공 응답(`exitCode=0`)을 돌려준다.
4. `argv[0] == "ghd"`면 `CommandParser`(프로세스 종료 대신 `UsageError`/`TextRequested` 예외 발생)로 인자를 파싱한 뒤 8개 핸들러 중 하나를 실행한다.
5. `probe`·`add`는 `FeatureService.parse`를 비동기 제출해 콜백에서 `Reply`를 보내고, `wait`는 `TaskService` 완료·실패·일시정지·삭제 시그널을 구독하다 대상 작업이 모두 종료되면 결과를 돌려준다.
6. 모든 `ghd` 명령 출력은 `{"result": ...}` 또는 `{"error": {"code", "message"}}` 단일 JSON 객체이며, 종료 코드는 성공 `0` · 작업 실패 `1` · 사용법 오류 `2`다.

### 1.2 범위 · 통합 지점
- 제공: `ghd` 8개 서브명령 파싱 및 핸들러(`Cli`), `--silence`/URI 오픈 분기, `ghd.c` Windows 콘솔 래퍼, OS별 CLI 설치/제거(`cli_install.py`).
- 제외: 로컬 IPC 소켓 전송 프로토콜(→ `boot-engine.md`), URL 파싱(→ `link-routing.md`), 작업 실행·삭제(→ `task-queue.md`).
- 외부 의존 · 선행 계약:
  - `boot-engine.md`: `PrimaryInstance`, `Invocation`, `Reply`, `CoroutineRunner.submit`.
  - `link-routing.md`: `FeatureService.parse`.
  - `task-queue.md`: `TaskService` 조회/추가/시작/일시정지/삭제 및 시그널.
- 소유 상태 · 부작용:
  - `cli_install.py`: macOS `/usr/local/bin/ghd`, Linux `~/.local/bin/ghd` 심볼릭 링크 생성/삭제, Windows 사용자 환경변수 `Path`에 `bin` 폴더 추가/제거.

### 1.3 인터페이스와 데이터 의미
| 연산 · 데이터 | 입력 · 출력 / 타입 | 의미 · 제약 |
|---|---|---|
| 종료 코드 규약 | `0` (성공) · `1` (실행 실패) · `2` (사용법/파싱 오류) | `--help`/`--version`은 `TextRequested`로 잡아 `exitCode=0` 반환 |
| `ghd probe <url>` | `[-H 'K: V'] -> {"name", "fileSize", "files"}` | 작업 추가 없이 메타데이터·파일 목록 미리보기 |
| `ghd add <url>...` | `[-o dir] [--name N] [--select idx,...] [-H] [--conflict keep\|overwrite]` | URL별 `{"url", "taskId", "name"}` 또는 `{"url", "error"}` 배열 반환. 하나라도 실패 시 `exitCode=1` |
| `ghd tasks` / `task <id>` | `[-s status]` / `<taskId>` | 요약 목록 또는 단건 + `files` 목록 반환 |
| `ghd pause` / `start` / `remove` | `<taskId>...` (`remove`는 `--delete-files` 지원) | 대상 중 하나라도 없으면 전체 거절(`taskNotFound`, `exitCode=1`) |
| `ghd wait <taskId>...` | `<taskId>... -> list[summary \| error]` | 모든 대상이 `WAITING`/`RUNNING`이 아니게 될 때 반환. 모두 `completed`일 때만 `exitCode=0` |

### 1.4 행동 규칙과 남은 질문
| ID | 조건 · 입력 | 반드시 관찰될 결과 · 사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `CommandParser`에서 잘못된 옵션 입력 또는 `--help`/`--version` 호출 | `sys.exit`로 주 인스턴스를 죽이지 않고 `UsageError`(`exitCode=2`) 또는 `TextRequested`(`exitCode=0`) 예외를 던져 IPC 응답으로만 돌려준다 | 코드 확인 |
| R-02 | `Cli.run`에 `argv[0] != "ghd"`로 전달됨 | 웨이크 URI(`isWakeUri`)면 무시하고, 일반 URI/존재하는 로컬 파일 경로면 `openUris`를 호출하며, 인자 없고 `--silence`도 아니면 `activate()`로 창을 띄운다 | 코드 확인 |
| R-03 | `toUrl(arg, cwd)`에서 `arg.find(":") > 1`이 거짓이고 `cwd/arg`가 실제 파일 | `Path(cwd, arg).resolve().as_uri()`(`file://...`)로 변환한다(예: 로컬 `.torrent` 파일 경로) | 코드 확인 |
| R-04 | `ghd add`에 여러 URL을 주면서 `--name` 또는 `--select` 지정 | `code="usage"`, `exitCode=2`로 즉시 거절한다 | 코드 확인 |
| R-05 | `ghd add`에 `--conflict` 지정 | `"overwrite"`면 `NameConflictChoice.OVERWRITE`, 기본 `"keep"`이면 `KEEP_BOTH`를 쓴다(`ASK` 미사용) | 코드 확인 |
| R-06 | `_tasksOf(taskIds)`에서 하나라도 `taskById` 결과가 `None` | 아무 작업도 변경하지 않고 첫 누락 ID로 `code="taskNotFound"`, `exitCode=1`을 반환한다 | 코드 확인 |
| R-07 | `ghd pause` 대상 중 `WAITING`/`RUNNING` 상태이면서 `not task.canPause`인 작업이 있음 | 어떤 작업도 일시정지하지 않고 `code="cannotPause"`, `exitCode=1`을 반환한다 | 코드 확인 |
| R-08 | `ghd wait` 대기 중 대상 작업이 외부에서 삭제됨 | 해당 항목을 `{"taskId": ..., "error": {"code": "taskRemoved", ...}}`로 기록하고 전체 종료 코드를 `1`로 반환한다 | 코드 확인 |
| R-09 | Windows `tools/ghd/ghd.c` 실행 | 자신의 상위 폴더 `..\Ghost-Downloader-3.exe`에 `ghd <원본인자>`를 붙여 동기 실행하고 표준입출력·종료코드를 그대로 전달한다 | 코드 확인 |

- 불변식: `CommandParser`는 `allow_abbrev=False`로 축약 플래그 오인식을 막으며, 절대 `sys.exit()`를 호출하지 않는다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `app/cli.py:45-98` `CommandParser`, `buildParser` | 8개 서브명령 문법 및 `sys.exit` 방지 래핑 규칙 | R-01 |
| C-02 | `app/cli.py:131-196` `toUrl`, `Cli.run`, `_open`, `_tasksOf` | 로컬 파일 URI 변환, 비-`ghd` 분기, 다건 ID 일괄 검증 규칙 | R-02, R-03, R-06 |
| C-03 | `app/cli.py:198-307` `_probe`, `_add`, `_pause`, `_wait` | 비동기 parse 수집, `--conflict` 매핑, `canPause` 사전 검증, 시그널 기반 대기 종료 | R-04, R-05, R-07, R-08 |
| C-04 | `tools/ghd/ghd.c:10-48` `skipProgram`, `wmain` | Windows 콘솔 래퍼 인자 전달 및 표준 핸들 상속 규칙 | R-09 |
| C-05 | `app/platform/cli_install.py:15-54` `isInstalled`, `install`, `delete` | OS별 심볼릭 링크/`Path` 등록 및 macOS 관리자 권한 승격 설치 | R-09 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태 · 입력 · 동작 | 출력 · 사후 상태 |
|---|---|---|---|
| T-01 | R-01 | `ghd --unknown-flag` 실행 | 주 인스턴스는 살아 있고, 클라이언트에 `{"error": {"code": "usage", ...}}`, `exitCode=2` 반환 |
| T-02 | R-04 | `ghd add https://a/1 https://a/2 --name foo` 실행 | `{"error": {"code": "usage", "message": "--name and --select take a single URL."}}`, `exitCode=2` |
| T-03 | R-07 | `[일시정지 가능 task1, 불가 task2]`에 대해 `ghd pause task1 task2` 실행 | `cannotPause` 오류 반환, `task1`도 일시정지되지 않음 |
| T-04 | R-08 | `ghd wait tsk_1` 대기 중 `ghd remove tsk_1`로 삭제됨 | `wait`가 `taskRemoved` 오류 항목과 함께 `exitCode=1`로 즉시 종료 |

## 2부. 근거

### 2.1 요구사항별 근거 map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법 · 한계 |
|---|---|---|
| R-01, T-01 | C-01 | `CommandParser`, `buildParser` 전문 열람 |
| R-02, R-03, R-06 | C-02 | `toUrl`, `Cli.run`, `_open`, `_tasksOf` 전문 열람 |
| R-04, R-05, T-02 | C-03 (`208-245`) | `Cli._add` 전문 열람 |
| R-07, T-03 | C-03 (`257-267`) | `Cli._pause` 전문 열람 |
| R-08, T-04 | C-03 (`286-307`) | `Cli._wait` 전문 열람 |
| R-09 | C-04, C-05 | `ghd.c`, `cli_install.py` 전문 열람 |

### 2.4 검토 기록
- 방식: 메인 점검
- 대조한 R-ID: R-01~R-09 전부 (일치: `app/cli.py`, `app/platform/cli_install.py`, `tools/ghd/ghd.c` 전문 대조)
- 대조하지 않은 R-ID: 없음
- 재구현: 미수행
