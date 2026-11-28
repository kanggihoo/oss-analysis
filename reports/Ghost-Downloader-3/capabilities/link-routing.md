---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-27
updated: 2026-11-27
sources:
  - app/services/feature_service.py
  - app/client.py
  - app/config/cfg.py
depends:
  - ../capabilities/feature-pack.md
status: ready
---

# 링크 해석 · Parser 라우팅

> `TaskOptions`를 받아 호스트별 프리셋(`clientProfile` · `userAgent`)을 입히고, `priority` 오름차순으로 정렬된 파서 중 일치하는 후보를 골라 `Task`를 생성한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. 호출자(`TaskDraft`, `BrowserService`, `Aria2RpcService`, `Cli`)가 `FeatureService.parse(options)`를 호출한다.
2. `toHost(options.url)`로 호스트를 추출하고, 호스트가 있으면 호스트당 동시 실행 수를 `PARSE_LIMIT_PER_HOST`(5개)로 제한하는 `asyncio.Semaphore`에 진입한다.
3. `toPresetOptions(options)`가 호스트와 `cfg.identityPresets`를 대조해 `clientProfile`·`userAgent`를 보강한다(이미 `options.clientProfile`이 지정됐으면 건너뜀).
4. `priority` 오름차순으로 정렬된 `_parsers`에 대해 `matchParser(parser, options)`를 실행해 일치 목록 `matched`를 만든다.
5. `options.isProbed`가 거짓이면 최우선 후보 `matched[0].parse(options)`만 실행한다. `isProbed`가 참이면 마지막 후보(`matched[-1]`, 일반 파일 다운로드) 직전까지 순서대로 시도하다 실패 시 로그만 남기고 다음 후보로 폴백하며, 모두 실패하면 `matched[-1].parse(options)`를 호출한다.
6. 실제 HTTP 요청 시 `app/client.py`의 `buildClient()`가 `toEmulation(profile, sourceUa)`으로 `wreq.Emulation` TLS 핑거프린트를 조립한다.

### 1.2 범위 · 통합 지점
- 제공: 호스트별 동시 parse 제한, 호스트 기반 아이덴티티 프리셋 매칭, 사전 probe 전/후 분기 라우팅, 클립보드용 `matchPassive`, `wreq` 브라우저 TLS 에뮬레이션 및 프록시/DNS/SSL 설정 적용.
- 제외: 각 Feature Pack 파서의 내부 프로브·추출 로직, Task 큐 적재(→ `task-queue.md`).
- 외부 의존 · 선행 계약:
  - `feature-pack.md`: `FeatureService._parsers` 등록 및 `priority` 정렬 보장.
  - `app.config.cfg`: `identityPresets`, `clientProfile`, `clipboardIgnoredPacks`, `shouldVerifySsl`, `shouldUseSystemDns`, `proxy()`.
- 소유 상태 · 부작용:
  - `FeatureService._parseSlotsByHost: dict[str, asyncio.Semaphore]`.

### 1.3 인터페이스와 데이터 의미
| 연산 · 데이터 | 입력 · 출력 / 타입 | 의미 · 제약 |
|---|---|---|
| `FeatureService.parse(options)` | `TaskOptions -> Awaitable[Task]` | 호스트가 비어 있지 않으면 호스트별 세마포어(5개) 안에서 `_parse` 실행. 일치 파서 없으면 `TaskError("不支持该链接")` |
| `FeatureService.match(url)` | `str -> bool` | 하나라도 `matchParser`가 참이면 `True` |
| `FeatureService.matchPassive(url)` | `str -> bool` | 스킴이 있고 최우선 일치 파서의 `packId`가 `cfg.clipboardIgnoredPacks`에 없으며 `parser.matchPassive(options)`가 참일 때만 `True` |
| `toPresetOptions(options)` | `TaskOptions -> TaskOptions` | `options.clientProfile`이 비어 있을 때만 `matchIdentityPreset(host)` 적용 |
| `toEmulation(profile, sourceUa)` | `(str, str) -> Emulation \| None` | `"raw"`면 `None`, `"auto"`면 `matchEmulation(sourceUa, host)` 또는 `firefox` 최신 폴백, 패밀리명(`"chrome"` 등)이면 해당 패밀리 최신, 핀 버전(`"Chrome131"` 등)이면 고정 프로필 |
| `buildClient(...)` | `-> wreq.Client` | `certifi` 루트 인증서 사용, `redirect=Policy.limited(10)`, 프록시 미설정 시 `no_proxy=True` |

### 1.4 행동 규칙과 남은 질문
| ID | 조건 · 입력 | 반드시 관찰될 결과 · 사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `FeatureService.parse(options)`에서 `toHost(url)`이 비어 있지 않음 | 호스트별 `Semaphore(5)`를 획득한 뒤 `_parse`를 실행한다 | 코드 확인 |
| R-02 | `matchParser(parser, options)` 중 `parser.match`가 `ValueError` 발생 | 예외를 삼키고 `False`를 반환해 다음 파서 검사로 넘어간다 | 코드 확인 |
| R-03 | `matched`가 비어 있음 | `TaskError("不支持该链接")`를 발생시킨다 | 코드 확인 |
| R-04 | `options.isProbed == False` (사전 probe 전) | `matched[0].parse(options)`만 호출한다(폴백 없음) | 코드 확인 |
| R-05 | `options.isProbed == True` (사전 probe 후) | `matched[:-1]`을 순차 시도하며 예외 시 경고 로그 후 다음 후보로 폴백하고, 앞 후보가 모두 실패하면 `matched[-1].parse(options)`를 호출한다 | 코드 확인 |
| R-06 | `matchPassive(url)` 호출 시 스킴이 없거나 `packId`가 `clipboardIgnoredPacks`에 포함됨 | `False`를 반환한다 | 코드 확인 |
| R-07 | `matchIdentityPreset(host)`에서 `hosts` 패턴이 `"*.example.com"` 형태 | `host == "example.com"` 또는 `host.endswith(".example.com")`일 때 매칭된다(`isEnabled` 기본값 `True`) | 코드 확인 |
| R-08 | `buildClient`에 `emulation`이 있고 `userAgent` 없이 `sourceUserAgent`가 전달됨 | 브라우저 원래 `headers`를 그대로 유지하고, 그 외(에뮬레이션과 다른 UA 지정 시)에는 `user-agent` 및 `sec-ch-ua*` 헤더를 제거한 뒤 `userAgent`를 넣는다 | 코드 확인 |
| R-09 | `proxy()`가 빈 값(`None` 또는 빈 문자열)을 반환함 | `wreq`가 환경변수 프록시를 자동 읽지 않도록 `config["no_proxy"] = True`를 명시한다 | 코드 확인 |

- 불변식: `buildClient`는 `shouldVerifySsl`이 참일 때 `wreq` 내장 인증서 대신 `certifi.where()` 경로를 사용한다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `app/services/feature_service.py:34,101-135` `PARSE_LIMIT_PER_HOST`, `parse`, `_parse`, `matchPassive` | 호스트당 5개 제한, `isProbed` 폴백 체인, 클립보드 무시 목록 검사 | R-01, R-03, R-04, R-05, R-06 |
| C-02 | `app/services/feature_service.py:266-285` `matchParser`, `toPresetOptions` | `ValueError` → `False` 처리, 호스트 프리셋 오버라이드 조건 | R-02, R-07 |
| C-03 | `app/client.py:55-93` `toEmulation`, `matchIdentityPreset` | `"raw"`/`"auto"`/패밀리/핀 버전 해석 및 와일드카드 호스트 매칭 | R-07 |
| C-04 | `app/client.py:96-150` `buildClient` | `certifi` SSL, `no_proxy=True`, `emulation` 유무에 따른 `user-agent`/`sec-ch-ua*` 필터링 | R-08, R-09 |
| C-05 | `app/client.py:191-238` `matchEmulation` | `User-Agent` 정규식 기반 브라우저/OS/메이저 버전 에뮬레이션 매칭 | R-08 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태 · 입력 · 동작 | 출력 · 사후 상태 |
|---|---|---|---|
| T-01 | R-04 | `options.isProbed=False`, `matched=[GitHubParser, HttpParser]`에서 `GitHubParser.parse`가 예외 발생 | 폴백 없이 예외가 호출자에게 전파됨 |
| T-02 | R-05 | `options.isProbed=True`, `matched=[ZipParser, HttpParser]`에서 `ZipParser.parse`가 `BadZipFile` 발생 | 경고 로그 후 `HttpParser.parse`로 폴백해 일반 HTTP 다운로드 `Task` 반환 |
| T-03 | R-07 | `identityPresets`에 `hosts=["*.example.com"]` 프리셋이 활성화된 상태에서 `url="https://example.com/a.zip"`으로 `toPresetOptions` 호출 | `clientProfile`과 `userAgent`가 프리셋 값으로 채워진 새 `TaskOptions` 반환 |
| T-04 | R-08 | `buildClient(emulation=Chrome, headers={"User-Agent": "Custom", "Sec-Ch-Ua": "x"}, userAgent="MyUA")` 호출 | `headers`에서 기존 `Sec-Ch-Ua`가 제거되고 `user-agent: MyUA`만 남음 |

## 2부. 근거

### 2.1 요구사항별 근거 map
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법 · 한계 |
|---|---|---|
| R-01~R-06, T-01, T-02 | C-01, C-02 | `app/services/feature_service.py` 전문 열람 |
| R-07, T-03 | C-02, C-03 | `matchIdentityPreset`, `toPresetOptions` 열람 |
| R-08, R-09, T-04 | C-04, C-05 | `app/client.py` 전문 열람 |

### 2.4 검토 기록
- 방식: 둘 다 (메인 점검 + 독립 검토 `lean-reviewer`)
- 대조한 R-ID: R-01~R-09 전부 (일치; 검토 지적에 따라 R-09 `proxy()` 반환 타입 `None` 포함 보완)
- 대조하지 않은 R-ID: 없음
- 재구현: 미수행
