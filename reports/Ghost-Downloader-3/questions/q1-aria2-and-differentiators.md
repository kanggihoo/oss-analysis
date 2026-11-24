---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-25
updated: 2026-11-25
sources:
  - pyproject.toml
  - README.md
  - app/services/aria2_rpc.py
  - app/client.py
  - features/http_pack/task.py
  - features/zip_pack/pack.py
---

# [Q] aria2 기반인지 여부 및 Ghost-Downloader-3만의 차별점

- **상위 개요**: [overview.md](../overview.md)
- **검증 수준**: 주장마다 표기(`코드 확인` / `추론` / `미확인`)

---

## 1. 질문 및 결론

- **질문**: Ghost-Downloader-3는 단순히 aria2를 이용해 다운로드하는 앱인가? 다른 다운로더 대비 어떤 차별점이 있고, 왜 GitHub Star가 많은가?
- **핵심 결론**: aria2를 다운로드 백엔드로 쓰지 않는다(`코드 확인`). `wreq` 기반 자체 HTTP 엔진과 13개 Feature Pack을 통합한 앱이며, `aria2_rpc.py`는 반대로 외부 도구가 이 앱을 aria2처럼 호출할 수 있게 열어둔 호환 RPC 서버다(`코드 확인`).

---

## 2. 동작 설명 및 차별점

### 2.1 aria2와의 실제 관계 (`코드 확인`)

- `pyproject.toml`과 전체 Python 소스에서 `aria2c` 바이너리 실행이나 aria2 바인딩 의존성은 발견되지 않았다.
- `app/services/aria2_rpc.py`는 외부 도구(예: 서드파티 브라우저 확장·스크립트)가 보내는 JSON-RPC 요청을 받아 내부 `FeatureService.parse` → `TaskService.add`로 연결하는 **수신 서버** 역할만 한다.
- 구현된 메서드는 `aria2.getVersion`, `aria2.getGlobalOption`, `aria2.addUri` 3종뿐이며(`app/services/aria2_rpc.py:244-249`), `aria2.tellStatus` 같은 상태 조회 메서드는 미구현으로 오류를 반환한다(`app/services/aria2_rpc.py:250-251`).

### 2.2 코드로 확인된 기술적 차별점 (`코드 확인`)

1. **브라우저 TLS 핑거프린트 에뮬레이션 (`app/client.py`)**
   - `wreq` 클라이언트의 `Emulation`/`Profile`을 조합해 Chrome·Edge·Firefox·Safari·OkHttp 등 실제 브라우저·OS 조합의 TLS/HTTP 핑거프린트를 흉내 낸다(`app/client.py:24-80`).
   - 호스트별 `identityPresets` 매칭과 시스템 DNS·프록시·`certifi` 인증서 검증을 `buildClient()`에서 일괄 적용한다(`app/client.py:82-120`).

2. **병합 없는 분할 다운로드·동적 재분할·자동 가속 (`features/http_pack/task.py`)**
   - `pwrite(fd, chunk, subworker.position)`로 각 분할 워커가 단일 출력 파일의 오프셋에 직접 써서 완료 후 파일 병합 단계가 없다(`features/http_pack/task.py:320, 355`).
   - 진행 기록은 `{outputPath}.ghd` 파일에 워커당 24바이트(`<QQQ`: `start`, `position`, `end`) 바이너리 구조로 1초마다 기록해 이어받기를 복원한다(`features/http_pack/task.py:152-166, 273-282`).
   - `_splitSlowest` / `_reassignSubworker`가 남은 바이트가 가장 많은 느린 워커의 구간을 동적으로 쪼개 새 워커를 투입하고, `_autoSpeedUp`은 5초 평균 속도의 편차가 15% 이내로 안정되면 워커를 늘린 뒤 5초 후 속도 향상비가 워커 증가비의 80% 미만이면 자동 가속을 중단한다(`features/http_pack/task.py:188-265`).

3. **진행률 유지 링크 교체 (`HttpTask.relink`)**
   - 만료된 다운로드 링크를 새 링크로 바꾸더라도 `fileSize`가 같고 Range를 지원하면 기존 `progress`와 `receivedBytes`를 유지한 채 URL·헤더·프로필만 갈아끼운다(`features/http_pack/task.py:64-90`).

4. **원격 ZIP 부분 추출 및 프로토콜별 Feature Pack 통합**
   - `zip_pack`은 원격 `.zip`의 끝부분(central directory)만 Range 요청으로 읽어 내부 파일 목록을 파싱한 뒤, 사용자가 고른 항목의 오프셋 구간(`localHeaderOffset` ~ `windowEnd`)만 받아 압축을 푼다(`features/zip_pack/pack.py:32-80`).
   - 이 외에도 HTTP(`http_pack`), BitTorrent(`libtorrent`), FTP(`aioftp`), 자체 eD2k 구현(`kelpie`), M3U8/DASH, YouTube(`yt-dlp`), Bilibili, GitHub/HuggingFace 미러 등이 모두 `FeaturePack` 플러그인 구조 아래 통합돼 있다.

### 2.3 Star가 많은 제품·생태계 요인 (`추론`, 실제 유입·설문 데이터는 `미확인`)

- **대체재 포지셔닝**: 유료 클로즈드 소스인 IDM이나 개발이 정체된 aria2 GUI(Motrix 등)를 대신하는 무료 오픈소스 + Fluent Design 기반 PySide6 네이티브 UI, 4개 플랫폼(Windows·macOS·Linux·Android) 지원(`README.md:48-53`).
- **실사용 수요 집중**: Bilibili 영상/다중 파트, GitHub·HuggingFace 미러 가속, eD2k·thunder 감싼 링크, `cat-catch` 기반 브라우저 확장 리소스 스니핑, Crowdin 17개 언어 번역 등 중국권과 글로벌 사용자가 바로 쓰는 기능을 한 앱에 모았다(`README.md:37-42, 86-90`).
- **도구 통합**: 일반 다운로더 + 토렌트 + `yt-dlp` GUI + 스트림 스니퍼 역할을 단일 앱으로 묶었다(`README.md:38-39`).

---

## 3. 코드 근거 (Source Evidence)

| 구분 | 파일 경로 | 식별자 (함수 / 클래스 / 구조체) | 설명 |
|---|---|---|---|
| 의존성 | `pyproject.toml` | `dependencies` | `wreq`, `libtorrent`, `aioftp`, `m3u8`, `mpegdash`, `pyside6-fluent-widgets` 등 사용 (`aria2` 없음) |
| RPC 서버 | `app/services/aria2_rpc.py` | `Aria2RpcService._runMethod` | `getVersion`·`getGlobalOption`·`addUri` 3개만 구현한 호환 서버 |
| TLS 에뮬레이션 | `app/client.py` | `buildRegistry`, `toEmulation`, `buildClient` | `wreq` 브라우저·OS 프로필 에뮬레이션 및 프리셋 |
| HTTP 엔진 | `features/http_pack/task.py` | `HttpTask.relink`, `HttpTaskStep._splitSlowest`, `_autoSpeedUp`, `_supervise`, `_runSubworker` | 링크 교체, 동적 재분할, 자동 가속, `.ghd` 기록, `pwrite` 직접 쓰기 |
| 원격 ZIP | `features/zip_pack/pack.py` | `parseCentralOffset`, `parseInfos`, `buildEntries` | Range 기반 central directory 파싱 및 선택 항목 범위 추출 |
| 제품 소개 | `README.md` | `Features`, `About The Project`, `Translation` | 4플랫폼 지원, 주요 기능 및 번역/커뮤니티 현황 |

---

## 4. 검증 과정 및 실행 결과

- **수행한 명령**:
  ```bash
  git -C repos/Ghost-Downloader-3 grep -n "aria2" -- "*.py" "*.toml"
  ```
- **실행 결과 및 로그**:
  - `aria2` 문자열은 `app/services/aria2_rpc.py`, `app/engine.py`, `app/config/cfg.py`, UI 설정/OOBE, 테스트(`tests/test_aria2_rpc_service.py`, `tests/test_port_listener.py`)에서만 나타났으며 외부 `aria2c` 프로세스 호출이나 의존성은 없었다.
- **판단 근거**: `pyproject.toml`과 `aria2_rpc.py`, `http_pack/task.py`, `client.py`, `zip_pack/pack.py` 본문을 직접 읽어 확인했다.

---

## 5. 남은 질문 및 추가 조사 사항

- [ ] `HttpTaskStep.run` 전체 흐름과 `.ghd` 복원 실패 시 폴백 동작(후속 스펙 `capabilities/http-download.md` 작성 시 확인)
- [ ] `browser_extension/app/`의 `cat-catch` 연동 범위와 리소스 스니핑 상세
