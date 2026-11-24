---
sha: "1b375941783ff0b1503b91afa079cdf59a966523"
created: 2026-11-24
updated: 2026-11-24
sources:
  - skills/stack-diagram/scripts/fetch_icons.py
  - skills/stack-diagram/SKILL.md
depends:
  - ./icons-manifest.md
  - ./icon-fetch-brands.md
status: ready
---

# 3. 로고 수집: 벤더·커뮤니티 공식 세트

> `aws/`, `gcp/`, `azure/`, `databricks/`, `k8s/`, `cncf/` prefix나 벤더 slug를 받아 공식 아이콘 패키지 zip(메모리 캐시), 카탈로그 JSON, 고정 커밋 SVG에서 정확 일치로 아이콘을 조회한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. `sources(slug)`가 prefix나 예약 slug(`aws`, `azure`, `k8s`, `gcp-*` 등)를 감지해 벤더·커뮤니티 전용 조회 함수로 라우팅한다.
2. AWS·GCP·Azure는 공식 zip 패키지를 프로세스 메모리에 1회 다운로드해 `PACKAGES[zip_url]`에 보관하고 `zip_url#member` 가상 URL을 반환한다.
3. Databricks는 핀된 커뮤니티 카탈로그 JSON을 받아 `databricks.com` URL(1차)과 카탈로그 사본(2차)을 후보로 반환한다.
4. Kubernetes와 CNCF는 고정 커밋 GitHub raw URL(CNCF는 color + white 다크 쌍)을 반환한다.
5. 조회에 실패해도 서드파티 브랜드 체인으로 fallback하지 않고 사용 가능한 전체 이름 목록을 출력한 뒤 빈 목록을 반환한다.

### 1.2 범위·통합 지점
- 제공: 6개 공식·커뮤니티 아이콘 세트(AWS, GCP, Azure, Databricks, Kubernetes, CNCF)의 색인·별칭 매칭 및 가상 zip URL 읽기.
- 제외: 일반 브랜드 체인 및 `manifest.json` 저장 공통 루프(행 2, C1).
- 외부 의존·선행 계약: 공식 페이지 HTML·zip·카탈로그 JSON 네트워크 접근, 선행 스펙 [C1 icons-manifest](./icons-manifest.md), [2. 로고 수집: 브랜드 체인](./icon-fetch-brands.md).
- 소유 상태·부작용: 전역 메모리 딕셔너리 `PACKAGES` 및 `lru_cache(maxsize=1)` 색인 캐시. 디스크에 zip을 남기지 않음.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| `PACKAGES` | `map<string, ZipFile>` | 다운로드한 공식 zip을 메모리에 유지. `read(url)`이 `#` 구분자로 `PACKAGES[zip_url].read(member)` 호출 |
| AWS 라우팅 | `aws/*`, `aws-*`, `aws`, `amazonwebservices` | `aws`/`amazonwebservices`는 `AWS-Cloud-logo`로 치환 |
| GCP 라우팅 | `gcp/*`, `gcp-*`, `google-cloud-*` | 주의: bare `gcp`, `google-cloud`는 공식 패키지가 아니라 일반 브랜드 체인으로 감(`gcp:google-cloud` → 그룹 라벨용) |
| Azure 라우팅 | `azure/*`, `azure-*`, `azure`, `microsoftazure` | `azure`/`microsoftazure`는 `Azure-A`로 치환 |
| Databricks 라우팅 | `databricks/*`, `databricks-*` | bare `databricks`는 일반 브랜드 체인 |
| Kubernetes 라우팅 | `k8s/*`, `k8s-*`, `kubernetes/*`, `kubernetes-*` | bare `k8s`, `kubernetes`, `k8s/k8s`, `k8s/kubernetes`는 `sources("kubernetes")`로 위임해 일반 브랜드 체인 사용 |
| CNCF 라우팅 | `cncf/*`, `cncf-*` | 명시 `cncf/` 외에 `CNCF_PROJECTS`에 있는 bare slug도 `cncf_sources`를 먼저 시도함(행 2) |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 공식 세트 조회 실패(miss) | 서드파티 체인(svgl 등)으로 fallback하지 않고, 사용 가능한 전체 이름/슬러그 목록을 stdout에 출력한 뒤 `[]`를 반환해 `FAIL` 처리되게 한다 | 코드 확인 |
| R-02 | AWS·Azure·GCP 패키지 다운로드 | `package_from_page` 또는 고정 zip URL에서 `ZipFile(BytesIO(...))`를 실행당 1회만 받아 메모리에 캐시한다(`lru_cache`). 네트워크/zip 오류 시 안내 출력 후 `[]` 반환 | 코드 확인 |
| R-03 | AWS 매칭 규칙 | `AWS_ALIASES` 변환 후 `norm` 정확 일치, 없으면 `aws`/`amazon` 접두어를 뗀 `norm` 정확 일치를 찾는다. `_Dark` 파일이 zip에 있으면 `dark_url`로 함께 반환 | 코드 확인 |
| R-04 | GCP 매칭 규칙 | `GCP_PRODUCTS`(카테고리 폴더 → 제품 목록)를 펼쳐 `cloud`/`google` 접두어를 뗀 `norm` 정확 일치로 해당 제품 또는 카테고리 아이콘을 반환한다 | 코드 확인 |
| R-05 | Azure 매칭 규칙 | `AZURE_ALIASES` 변환 후 `norm` 정확 일치, 없으면 `azure`/`microsoft` 접두어와 끝 복수형 `s`를 뗀 `norm` 정확 일치를 찾는다 | 코드 확인 |
| R-06 | Databricks 매칭 규칙 | 핀된 `catalog.json`의 `slug`, `name`, `aka`(구 명칭 분리)로 색인하고 `databricks`/`mosaicai` 접두어 생략을 허용한다(단, 접두어만 떼어 빈 문자열이 되는 경우는 제외). `sourceUrl`(databricks.com)을 1순위, 카탈로그 사본을 2순위로 시도한다 | 코드 확인 |
| R-07 | Kubernetes 매칭 규칙 | `K8S_ALIASES` 변환 후 `resources/unlabeled/`, `infrastructure_components/unlabeled/`, `control_plane_components/labeled/` 경로에서 고정 커밋 SVG URL을 반환한다 | 코드 확인 |
| R-08 | CNCF 매칭 규칙 | `CNCF_PROJECTS`에서 조회해 고정 커밋 `cncf/artwork`의 `icon/color/...-color.svg`를 기본 URL로, `icon/white/...-white.svg`를 `dark_url`로 반환한다 | 코드 확인 |

- 불변식: `aws/`, `gcp/`, `azure/`, `databricks/`, `k8s/<resource>`, `cncf/` prefix 요청은 절대 서드파티 브랜드 체인으로 fallback하지 않는다.
- 미결정: 없음.
- 확인 한계: 벤더 공식 웹페이지 HTML 정규식(`AWS_PACKAGE_RE`, `AZURE_PACKAGE_RE`) 및 zip 내부 경로(`AWS_ICON_RE`, `GCP_ICON_RE`, `AZURE_ICON_RE`)는 네트워크를 실행하지 않아 현재 외부 서버 응답과의 일치 여부는 미확인이다.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/stack-diagram/scripts/fetch_icons.py:58-255` 상수·별칭 표 | 6개 세트 URL/정규식 및 `AWS_ALIASES`, `GCP_PRODUCTS`, `AZURE_ALIASES`, `K8S_*`, `CNCF_PROJECTS` | R-02~R-08 |
| C-02 | `skills/stack-diagram/scripts/fetch_icons.py:262-275` `read`, `package_from_page` | `zip_url#member` 메모리 zip 읽기 | R-02 |
| C-03 | `skills/stack-diagram/scripts/fetch_icons.py:325-476` `aws_*`, `gcp_*`, `azure_*`, `databricks_*`, `k8s_*`, `cncf_sources` | 6개 세트 색인·매칭·오류 출력 전체 로직 | R-01~R-08 |
| C-04 | `skills/stack-diagram/scripts/fetch_icons.py:482-508` `sources` | prefix 및 예약 slug 라우팅 분기 | R-01, R-03~R-08 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 입력 `"x:aws/nonexistent-service"` | svgl 등으로 fallback하지 않고 사용 가능한 AWS 이름 목록 출력 후 exit 1 |
| T-02 | R-06 | 입력 `"ai:databricks/mosaic-ai"` | `short("mosaicai")`가 빈 문자열이므로 `and` 가드에 의해 Databricks 로고로 오매칭되지 않고 miss 처리 |
| T-03 | R-08 | 입력 `"otel:cncf/opentelemetry"` | `color` URL을 기본 파일, `white` URL을 `otel_dark.svg`로 저장 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@1b37594 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `C-03`, `C-04` (`fetch_icons.py:352,382,409,441,461,475,482-508`) | `fetch_icons.py` 직접 열람 |
| R-02 | `C-02`, `C-03` (`262-275,325-410`) | `fetch_icons.py` 직접 열람. 실제 외부 zip/HTML 응답은 미실행 |
| R-03 | `C-01` (`58-72`), `C-03` (`325-353`) | `fetch_icons.py` 직접 열람 |
| R-04 | `C-01` (`73-139`), `C-03` (`355-383`) | `fetch_icons.py` 직접 열람 |
| R-05 | `C-01` (`140-161`), `C-03` (`385-410`) | `fetch_icons.py` 직접 열람 |
| R-06 | `C-01` (`164-165`), `C-03` (`412-442`) | `fetch_icons.py` 직접 열람 |
| R-07 | `C-01` (`166-212`), `C-03` (`444-462`), `C-04` (`496-500`) | `fetch_icons.py` 직접 열람 |
| R-08 | `C-01` (`213-254`), `C-03` (`464-476`), `C-04` (`501-503`) | `fetch_icons.py` 직접 열람 |
| T-01~T-03 | `C-01`~`C-04` | 코드 정적 추적 (`438`행 `short(q) and ...` 확인) |

### 2.4 검토 기록
- 방식: 메인 점검 (사용자 요청에 따라 독립 검토 서브에이전트 미실행)
- 대조한 R-ID: R-01, R-06, R-08 (모두 일치)
- 대조하지 않은 R-ID: R-02, R-03, R-04, R-05, R-07
- 재구현: 미수행
