---
sha: "1b375941783ff0b1503b91afa079cdf59a966523"
created: 2026-11-24
updated: 2026-11-24
sources:
  - skills/stack-diagram/scripts/fetch_icons.py
  - skills/stack-diagram/scripts/build.py
  - skills/stack-diagram/SKILL.md
depends: []
status: ready
---

# C1. icons 디렉터리와 `manifest.json` 계약

> 로고 수집 단계가 생성하고 빌드·전달 단계가 소비하는 아이콘 디렉터리 파일 이름 규칙과 `manifest.json` 스키마 계약이다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. 로고 수집기가 출력 디렉터리(`<icons-dir>`)에 `<name>.<ext>`와 선택적 `<name>_dark.<ext>` 파일을 저장한다.
2. 같은 디렉터리에 `manifest.json`을 생성하거나 기존 파일과 키 단위로 병합해 기록한다.
3. 빌드기(`build.py`)는 `<icons-dir>`의 이미지 파일을 스캔해 `%%ICON_<stem>%%` 토큰과 1:1로 매칭한다.
4. 에이전트는 `manifest.json`의 `white_fill`, `dark_file`, `source`를 읽어 어두운 타일, 그룹 다크 아이콘, footer 출처 표기를 결정한다.

### 1.2 범위·통합 지점
- 제공: 아이콘 디렉터리 내 파일 명명 규약 및 `manifest.json` JSON 구조.
- 제외: 아이콘 실제 다운로드 로직(행 2·3), HTML 토큰 치환 로직(행 5), 갤러리 업로드 필터링(부속 행 8).
- 외부 의존·선행 계약: 로컬 파일시스템 디렉터리.
- 소유 상태·부작용: `<icons-dir>/manifest.json` 및 이미지 파일 생성·덮어쓰기.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| 아이콘 키 (`name`) | string (`[A-Za-z0-9_-]+`) | 파일명의 stem(`name.svg` → `name`)이자 HTML 토큰 `%%ICON_<name>%%`의 `<name>` 부분 |
| 다크 변형 파일명 | `<name>_dark.<ext>` | 다크 테마 그룹 라벨용. 토큰은 `%%ICON_<name>_dark%%`로 대응 |
| 지원 확장자 (`ext`) | `"svg" \| "png" \| "webp" \| "jpg" \| "jpeg"` | `fetch_icons.py`는 `svg`, `png`, `webp`, `jpg`, `jpeg` 저장; `build.py`는 `MIME` 사전에 있는 확장자만 처리 |
| `manifest.json` 루트 | `map<string, ManifestEntry>` | 키는 `name`. 재실행 시 기존 `manifest.json`을 읽어 새 엔트리만 덮어쓰는 병합 방식 |
| `ManifestEntry.source` | string | 출처 식별자(`"svgl"`, `"devicon"`, `"gilbarbara"`, `"lucide"`, `"aws"`, `"gcp"`, `"azure"`, `"databricks"`, `"k8s"`, `"cncf"`, `"explicit"`) |
| `ManifestEntry.url` | string | 실제 내려받은 원본 URL (또는 `zip_url#member`) |
| `ManifestEntry.file` | string | `<icons-dir>` 기준 상대 파일명 (`<name>.<ext>`) |
| `ManifestEntry.bytes` | int | 저장된 파일 바이트 크기 |
| `ManifestEntry.white_fill` | optional bool (`true`) | 흰색 채움 휴리스틱 감지 시에만 포함 |
| `ManifestEntry.note` | optional string | `white_fill: true`일 때 오탐 가능성과 어두운 타일 사용 안내 문구 |
| `ManifestEntry.dark_file` | optional string | 다크 변형 저장 성공 시 `<name>_dark.<ext>` |
| `ManifestEntry.dark_url` | optional string | 다크 변형 원본 URL |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 아이콘 키 `name` 검증 | `^[A-Za-z0-9_-]+$` 정규식과 전체 일치하지 않으면 파일 저장과 manifest 기록을 건너뛴다 | 코드 확인 |
| R-02 | 동일 `name` 재수집 | 기존 `<name>.*` 및 `<name>_dark.*` 파일(`manifest.json` 제외)을 모두 삭제한 뒤 새 파일을 쓴다 | 코드 확인 |
| R-03 | `manifest.json` 병합 | 출력 디렉터리에 `manifest.json`이 이미 있으면 기존 JSON 객체를 읽은 뒤 이번 실행에서 성공한 `name` 키만 갱신한다 | 코드 확인 |
| R-04 | `build.py`의 아이콘 매칭 | 디렉터리를 이름순(`sorted`)으로 순회해 지원 확장자 파일의 stem으로 `%%ICON_<stem>%%` 토큰을 치환한다 | 코드 확인 |
| R-05 | `white_fill` 플래그 처리 | `white_fill`이 `true`여도 유색 로고 내부 디테일일 수 있으므로, 에이전트가 SVG를 확인한 뒤 전체가 흰색일 때만 `tile dark`를 적용한다 | 코드 확인 |

- 불변식: `manifest.json`의 각 `name`은 `<icons-dir>` 내 `<name>.<ext>` 파일과 1:1로 대응하며, `build.py`는 `manifest.json`을 읽지 않고 디렉터리 내 실제 파일명만 보고 토큰을 치환한다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/stack-diagram/scripts/fetch_icons.py:57` `NAME_RE` | 아이콘 키 허용 문자셋 정규식 | R-01 |
| C-02 | `skills/stack-diagram/scripts/fetch_icons.py:557-582` `main` | 구 파일 삭제, `ManifestEntry` 필드 구성, `manifest.json` 병합·저장 | R-02, R-03 |
| C-03 | `skills/stack-diagram/scripts/build.py:16-17,36-41` `MIME`, `main` | 지원 MIME 확장자 및 `%%ICON_<stem>%%` 매칭 규칙 | R-04 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 아이콘 이름으로 `"my.icon"` 전달 | `NAME_RE` 불일치로 `SKIP` 출력 후 저장·기록 생략 |
| T-02 | R-02, R-03 | 기존 `hono.svg`와 `manifest.json`이 있는 폴더에서 `hono`를 `png`로 재수집 | 기존 `hono.svg` 삭제 후 `hono.png` 저장, 기존 다른 키는 `manifest.json`에 유지 |
| T-03 | R-04 | `icons/aws_dark.svg` 존재, HTML에 `%%ICON_aws_dark%%` 포함 | `build.py`가 stem `aws_dark`로 `%%ICON_aws_dark%%`를 data URI 치환 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@1b37594 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `C-01`, `fetch_icons.py:536-538` `main` | `fetch_icons.py` 직접 열람 |
| R-02 | `C-02` (`fetch_icons.py:557-559`) `main` | `fetch_icons.py` 직접 열람. `manifest.json`은 `if old != mpath`로 보존 |
| R-03 | `C-02` (`fetch_icons.py:526,577,582`) `main` | `fetch_icons.py` 직접 열람 |
| R-04 | `C-03` (`build.py:16-17,36-41`) `main` | `build.py` 전체(51줄) 직접 열람 |
| R-05 | `skills/stack-diagram/SKILL.md:57` `Step 2`, `fetch_icons.py:563-567` | `SKILL.md` 및 `fetch_icons.py` 직접 열람 |
| T-01~T-03 | `C-01`, `C-02`, `C-03` | 코드 경로 추적 (스크립트 미실행) |

### 2.4 검토 기록
- 방식: 메인 점검 (사용자 요청에 따라 독립 검토 서브에이전트 미실행)
- 대조한 R-ID: R-01, R-02, R-04 (모두 일치)
- 대조하지 않은 R-ID: R-03, R-05
- 재구현: 미수행
