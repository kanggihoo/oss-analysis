---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-27
updated: 2026-11-27
sources:
  - app/loader.py
  - app/models/pack.py
  - app/services/feature_service.py
  - app/services/runtime_status.py
  - app/startup.py
depends: []
status: ready
---

# Feature Pack 시스템

> 번들 pack을 사용자 디렉터리로 시드하고 `manifest.toml` 검증 · 버전 필터 · 의존성 위상 정렬을 거쳐 동적 로드한 뒤, `FeatureService`에 파서·설정·런타임·OS 연결을 등록한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. `loadPacks()`가 실행되면 먼저 `installPendingPacks`(업데이트 적용)와 `seedPacks(SEED_FEATURES_DIR, FEATURES_DIR)`를 호출해 번들 pack 버전이 더 높을 때만 사용자 폴더로 복사한다.
2. `loadPacks(featuresDir, services)`가 각 하위 디렉터리의 `manifest.toml`을 `PackManifest.fromDir`로 파싱하고, `gdMinVersion`이 현재 앱 `VERSION`보다 크면 건너뛴다.
3. `orderedByDependency`가 DFS 기반 위상 정렬을 수행해 순환 의존, 존재하지 않는 의존, 이미 스킵된 의존이 있는 pack을 걸러낸다.
4. `loadManifest`가 `importlib.util.spec_from_file_location`으로 모듈을 로드하고 `className(services)`로 인스턴스화한다.
5. `FeatureService.load`가 `PackConfig.load()`로 설정을 먼저 읽은 뒤 각 pack에 `register(pack)`을 호출해 `parse`·`addTask`·`submit` 콜백을 주입하고 `parsers`를 `priority` 오름차순으로 정렬한다.
6. `Engine.start()` 시 `activate()`가 모든 pack의 `await pack.activate()`를 실행하고, 종료 시 `deactivate()`가 역순이 아닌 등록 순으로 `await pack.deactivate()` 완료까지 대기한다.

### 1.2 범위 · 통합 지점
- 제공: pack 시딩, 매니페스트 검증, 의존 정렬 및 동적 로드, `FeaturePack` / `PackConfig` / `BinaryRuntime` 확장 계약, `RuntimeStatusService`를 통한 외부 바이너리 버전 조회·설치 상태 관리.
- 제외: 개별 pack(`http_pack`, `yt_dlp_pack` 등) 내부 다운로드 로직, 링크 매칭/폴백 라우팅 알고리즘(→ `link-routing.md`), UI 카드 위젯 렌더링 상세.
- 외부 의존 · 선행 계약:
  - `app.update.parseVersion`, `app.config.constants.VERSION`, `app.platform.file_association`.
  - `PackServices(coroutineRunner, speedMeter)`.
- 소유 상태 · 부작용:
  - `sys.modules[manifest.name]` 동적 등록(실패 시 제거).
  - `FeatureService._packs`, `_packByPackId`, `_parsers`, `_pagePackMap`.
  - `PackConfig._items` 전역 클래스 맵 및 `cfg` 클래스 속성 동적 바인딩(`pack_<ClassName>_<attr>`).

### 1.3 인터페이스와 데이터 의미
| 연산 · 데이터 | 입력 · 출력 / 타입 | 의미 · 제약 |
|---|---|---|
| `manifest.toml` `[pack]` | `entry: str = "pack.py"`, `class: str`(필수), `dependencies: list[str]`, `version: str`, `gdMinVersion: str` | `entry`가 `.py`이고 파일이 없으면 `.pyc`도 탐색(컴파일 배포 대응). `name`은 디렉터리 이름으로 결정 |
| `seedPacks(seedDir, targetDir)` | `(Path, Path) -> None` | `.` 시작 또는 `_pending` 접미사 폴더 제외. 대상에 유효한 `version`이 있고 `>= seed.version`이면 유지, 아니면 덮어쓰기 |
| `FeaturePack` | `packId`, `parsers`, `config`, `runtimes()`, `fileTypes()`, `uriSchemes()`, `pages()` | `register` 시 `parse`, `addTask`, `submit` 콜백이 주입됨 |
| `PackConfig` | `ConfigItem` 서브클래스 필드 선언 | `__init_subclass__`가 `PackConfig._items`에 키 등록. `PackConfig.load()`가 `UserConfig.json`에서 일괄 역직렬화 |
| `BinaryRuntime` | `name`, `binaryName`, `canInstall`, `path()`, `probeVersion()`, `install(version, onProgress)`, `delete()` | `runtimeId`는 `<module>.<qualname>`. `RuntimeStatusService`가 상태 조회·설치 중복 방지·진행률 시그널 방출 |

### 1.4 행동 규칙과 남은 질문
| ID | 조건 · 입력 | 반드시 관찰될 결과 · 사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `seedPacks` 실행 시 `targetDir/<pack>`에 이미 `manifest.toml`이 있고 `user.version >= seed.version` | 사용자 폴더의 pack을 덮어쓰지 않고 유지한다 | 코드 확인 |
| R-02 | `PackManifest.fromDir` 실행 시 `[pack]` 섹션 없음, `class` 누락, 진입 파일(`.py`/`.pyc`) 부재, `dependencies` 타입 오류 중 하나 발생 | 경고를 기록하고 `None`을 반환해 해당 pack을 로드 대상에서 제외한다 | 코드 확인 |
| R-03 | `m.gdMinVersion`이 존재하고 `parseVersion(VERSION) < parseVersion(m.gdMinVersion)` | 경고를 기록하고 해당 pack을 건너뛴다 | 코드 확인 |
| R-04 | `orderedByDependency`에서 순환 의존, 미존재 의존, 스킵된 의존 발견 | 오류를 로그에 남기고 해당 pack을 `skipped`에 넣어 제외하며 다른 독립 pack 로딩은 계속한다 | 코드 확인 |
| R-05 | `loadManifest`에서 모듈 실행 중 예외 발생 또는 `className` 속성 없음 | `sys.modules`에서 `moduleName`을 제거(예외 시)하고 `None`을 반환한다 | 코드 확인 |
| R-06 | `FeatureService.load` 실행 | `loadPacks` 후 `PackConfig.load()`를 먼저 호출해 설정값을 복원한 뒤 각 pack에 `register(pack)`을 실행한다(초기 로드 중 토글 시그널로 OS 연결이 중복 실행되지 않도록 함) | 코드 확인 |
| R-07 | `FeatureService.register(pack)` 호출 | `pack.parse`/`addTask`/`submit` 주입, `parsers`를 `priority` 오름차순 정렬, `pack.config`가 있으면 `createRuntimeCard`/`submit` 주입 및 파일/URI 연결 토글 시그널을 `_registerAssociations`에 연결한다 | 코드 확인 |
| R-08 | `RuntimeStatusService.install(runtime)` 중복 호출 | 이미 `_installingIds`에 포함된 `runtimeId`면 아무 동작 없이 즉시 반환한다. 설치 완료 후 `runtime.isAppManaged()`가 거짓이면 `TaskError`로 실패 처리한다 | 코드 확인 |

- 불변식: `FeatureService._parsers`는 항상 `priority` 오름차순 정렬 상태를 유지한다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `app/loader.py:17-69` `seedPacks`, `loadPacks` | 시딩 버전 비교, `.`/`_pending` 필터, `gdMinVersion` 비교 규칙 | R-01, R-03 |
| C-02 | `app/loader.py:71-104` `orderedByDependency` | DFS 방문(`visiting`/`visited`/`skipped`) 위상 정렬 및 순환/누락 스킵 | R-04 |
| C-03 | `app/loader.py:107-140` `loadManifest` | `spec_from_file_location` 동적 로딩 및 실패 시 `sys.modules` 정리 | R-05 |
| C-04 | `app/models/pack.py:203-270` `PackManifest` | `manifest.toml` 스키마·`.pyc` 폴백·필드 검증 규칙 | R-02 |
| C-05 | `app/services/feature_service.py:59-100` `load`, `register` | `PackConfig.load()` 선행 순서, 콜백 주입, `priority` 정렬, OS 연결 시그널 바인딩 | R-06, R-07 |
| C-06 | `app/services/runtime_status.py:63-134` `install`, `_runInstall` | `BinaryRuntime` 설치 중복 방지, 진행률 전파, `isAppManaged` 검증 | R-08 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태 · 입력 · 동작 | 출력 · 사후 상태 |
|---|---|---|---|
| T-01 | R-01 | `seedDir/http_pack` 버전 `1.0.0`, `targetDir/http_pack` 버전 `1.1.0` 상태에서 `seedPacks` 호출 | `targetDir/http_pack`은 `1.1.0`으로 유지됨 |
| T-02 | R-04 | pack A가 B에 의존하고 B가 A에 의존, pack C는 독립인 상태에서 `orderedByDependency` 호출 | A·B는 스킵되고 C만 반환됨 |
| T-03 | R-07 | `priority=96` 파서와 `priority=10` 파서를 가진 두 pack을 순서대로 `register` | `FeatureService._parsers`는 `[priority 10, priority 96]` 순서로 정렬됨 |
| T-04 | R-08 | `runtime.install` 진행 중 동일 `runtimeId`로 `install` 재호출 | 두 번째 호출은 무시되며 작업이 중복 시작되지 않음 |

## 2부. 근거

### 2.1 요구사항별 근거 map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법 · 한계 |
|---|---|---|
| R-01, T-01 | C-01 | `app/loader.py` 전문 열람 |
| R-02 | C-04 | `PackManifest.fromDir` 열람 |
| R-03 | C-01 | `loadPacks` 전문 열람 |
| R-04, T-02 | C-02 | `orderedByDependency` 전문 열람 |
| R-05 | C-03 | `loadManifest` 전문 열람 |
| R-06, R-07, T-03 | C-05 | `FeatureService.load`, `register` 열람 |
| R-08, T-04 | C-06 | `RuntimeStatusService` 1~150줄 열람 |

### 2.4 검토 기록
- 방식: 둘 다 (메인 점검 + 독립 검토 `lean-reviewer`)
- 대조한 R-ID: R-01~R-08 전부 (일치)
- 대조하지 않은 R-ID: 없음
- 재구현: 미수행

## 적용 메모
| 관련 R-ID | 원본과 다르게 할 점 | 이유 | 바뀌는 인터페이스 · 흐름 · 사례 |
|---|---|---|---|
| R-07 | UI 카드 없이 pack을 재사용하려면 `FeatureService`의 `taskCard`/`draftCard`/`optionCards`/`editCards`/`detailCards`/`settingGroups` 호출을 생략하거나 스텁 처리하고, `PackConfig.tr`의 `QCoreApplication` 의존을 제거한다 | PySide6 UI 의존 분리 목적 | pack의 `cards.py`/`setting_cards.py` import가 최상단에 있는 경우 지연 import 또는 더미 Qt 스텁 필요 여부 추가 확인 필요 |
