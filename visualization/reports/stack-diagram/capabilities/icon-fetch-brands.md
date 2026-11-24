---
sha: "1b375941783ff0b1503b91afa079cdf59a966523"
created: 2026-11-24
updated: 2026-11-24
sources:
  - skills/stack-diagram/scripts/fetch_icons.py
  - skills/stack-diagram/SKILL.md
depends:
  - ./icons-manifest.md
status: ready
---

# 2. 로고 수집: 브랜드 체인

> 일반 브랜드·개념 아이콘 spec(`name`, `name:slug`, `name=URL`, `lucide/<icon>`)을 받아 CNCF 기본명(해당 시)과 서드파티 브랜드 체인(svgl → devicon → gilbarbara/logos)을 순회해 아이콘 파일과 `manifest.json`을 저장한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. CLI 인자(`OUTDIR`, `spec...`)를 파싱해 `name`과 시도할 `(source, url, dark_url)` 후보 목록을 만든다.
2. `name=URL`은 명시 URL만, `lucide/<icon>`은 Lucide CDN만, 일반 slug는 (`CNCF_PROJECTS` 포함 시 CNCF 우선 후) `svgl → devicon → gilbarbara` 순서로 후보를 구성한다.
3. 후보 URL을 순서대로 GET 요청해 유효한 SVG/PNG/WEBP(50바이트 이상)가 나오면 첫 성공 결과를 채택한다.
4. `lucide` 출처이면 선 색상을 slate ink(`#3d4660`)로 틴트한다(그 외 브랜드 로고 색상은 수정하지 않음).
5. 파일을 저장하고, SVG의 경우 `white_fill` 여부를 판별하며, `dark_url`이 있으면 `<name>_dark.<ext>`도 받아 `manifest.json`을 갱신한다.
6. 하나라도 실패(`failed`)하거나 잘못된 이름(`bad_names`)이 있으면 종료 코드 1로 종료한다.

### 1.2 범위·통합 지점
- 제공: 브랜드 로고·Lucide 개념 아이콘·명시 URL 다운로드 및 `manifest.json` 기록.
- 제외: 벤더·커뮤니티 공식 세트(`aws/`, `gcp/`, `azure/`, `databricks/`, `k8s/`, `cncf/` prefix 라우팅, 행 3).
- 외부 의존·선행 계약: 네트워크 HTTP(S) GET (`api.svgl.app`, `raw.githubusercontent.com`, `cdn.jsdelivr.net`, 명시 URL), 선행 스펙 [C1 icons-manifest](./icons-manifest.md).
- 소유 상태·부작용: `OUTDIR/<name>.<ext>`, `OUTDIR/<name>_dark.<ext>`, `OUTDIR/manifest.json` 생성·수정.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| CLI 호출 | `python3 fetch_icons.py OUTDIR spec [spec ...]` | 인자가 2개 미만(`len(sys.argv) < 3`)이면 docstring 출력 후 `exit(1)` |
| `spec` 형식 | `"name=URL" \| "name:slug" \| "name"` | `=` 포함 시 명시 URL; `:` 포함 시 `name`과 `slug` 분리; 그 외는 `slug = name.lower().replace(" ", "")` |
| `svgl_lookup(slug)` | `slug: string` → `optional (url, optional dark_url)` | 정규화 제목(`norm`)이 정확히 일치하는 항목만 채택 |
| `white_fill(bytes)` | `bytes` → `bool` | SVG에서 `fill`/`stroke`/`stop-color` 페인트가 흰색(`#fff`, `#ffffff`, `white`)만 있고 유색 페인트가 없을 때만 `true` |
| `ext_of(bytes, url)` | `bytes, string` → `optional string` | `<svg`/`<?xml`/`<!DOC`면 `svg`, PNG 매직바이트면 `png`, RIFF+WEBP면 `webp`, 그 외 URL 확장자 fallback |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `spec`에 `=` 포함 (`name=URL`) | 체인이나 공식 세트를 타지 않고 `source="explicit"`로 해당 URL만 1회 시도한다 | 코드 확인 |
| R-02 | `slug`가 `lucide/`로 시작 | Lucide CDN(`lucide-static/icons/<icon>.svg`)만 시도하고, 성공 시 `stroke="currentColor"`를 `#3d4660`으로, `stroke-width="2"`를 `1.7`로 바꾼다 | 코드 확인 |
| R-03 | 일반 `slug` 체인 순서 | `norm(slug)`가 `CNCF_PROJECTS`에 있으면 CNCF artwork를 먼저 넣고, 이어서 `svgl_lookup(slug)` → `devicon`(`{slug}-original.svg`) → `gilbarbara`(`{slug}-icon.svg` → `{slug}.svg`) 순으로 시도한다 | 코드 확인 |
| R-04 | `svgl` 제목 정확 일치 | `slug`, 구분자를 공백으로 바꾼 문자열, 끝 `js`를 뗀 문자열(길이 4 초과 시)로 검색하되, 응답 항목의 `norm(title)`이 정확히 일치할 때만 채택한다. `route`가 dict이면 `light`를 기본 URL, `dark`를 `dark_url`로 쓴다(`light`가 없으면 `dark`를 기본으로 승격) | 코드 확인 |
| R-05 | 응답 유효성 검증 | 네트워크 오류이거나, `ext_of`가 `None`이거나, 응답 본문이 50바이트 미만이면 실패로 보고 다음 후보로 넘어간다 | 코드 확인 |
| R-06 | `white_fill` 판별 | `none`, `transparent`, `currentcolor`, `url(...)`을 제외한 모든 페인트 중 흰색 계열이 1개 이상이고 유색이 0개일 때만 `true`다 | 코드 확인 |
| R-07 | 다크 변형 저장 실패 | 본 아이콘이 성공했더라도 `dark_url` 요청 실패나 50바이트 미만·확장자 판별 실패 시 전체 실패로 처리하지 않고 `dark_file`만 생략한다 | 코드 확인 |
| R-08 | 종료 코드 | 요청한 `spec` 중 하나라도 모든 후보가 실패(`failed`)하거나 잘못된 `name`(`bad_names`)이 있으면 `manifest.json`은 저장한 뒤 종료 코드 1로 끝낸다 | 코드 확인 |

- 불변식: `lucide`를 제외한 브랜드 로고의 SVG/이미지 바이트는 절대 수정(recolor)하지 않는다. `simple-icons`는 출처에 포함하지 않는다.
- 미결정: 없음.
- 확인 한계: 외부 API(`api.svgl.app`, CDN 등)의 실제 응답 포맷은 네트워크 실행 없이 코드의 파싱 가정만으로 확인했다.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/stack-diagram/scripts/fetch_icons.py:277-323` `looks_svg`, `ext_of`, `white_fill`, `norm`, `svgl_lookup` | 파일 형식 판별, 흰색 로고 휴리스틱, svgl 정확 일치 로직 | R-04, R-05, R-06 |
| C-02 | `skills/stack-diagram/scripts/fetch_icons.py:478-519` `sources` | `lucide/` 분기 및 CNCF·svgl·devicon·gilbarbara 체인 URL 템플릿 | R-02, R-03 |
| C-03 | `skills/stack-diagram/scripts/fetch_icons.py:521-586` `main` | spec 파싱, 후보 순회, lucide 틴트, dark_url 처리, 종료 코드 | R-01, R-05, R-07, R-08 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-04 | `svgl` 검색 결과에 `"Next.js"`(light/dark dict)와 `"NextAuth"` 반환, 입력 `nextjs` | `norm("Next.js") == "nextjs"` 정확 일치로 채택, `<name>.svg`와 `<name>_dark.svg` 저장 |
| T-02 | R-02 | 입력 `"cron:lucide/clock"` | Lucide SVG 다운로드 후 `#3d4660` 및 `1.7`로 치환되어 저장, `manifest["cron"]["source"] == "lucide"` |
| T-03 | R-08 | 입력 `hono nonexistentbrand` (`hono` 성공, 뒤 인자 전 출처 실패) | `hono.svg`와 `manifest.json` 저장 후 `FAIL nonexistentbrand` 출력, exit code 1 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@1b37594 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `C-03` (`fetch_icons.py:530-531`) | `fetch_icons.py` 직접 열람 |
| R-02 | `C-02` (`480-481`), `C-03` (`552-555`) | `fetch_icons.py` 직접 열람 |
| R-03 | `C-02` (`509-519`) | `fetch_icons.py` 직접 열람 |
| R-04 | `C-01` (`302-323`) | `fetch_icons.py` 직접 열람. `api.svgl.app` 실제 JSON 스키마는 미실행 |
| R-05 | `C-01` (`277-283`), `C-03` (`540-548`) | `fetch_icons.py` 직접 열람 |
| R-06 | `C-01` (`285-298`) | `fetch_icons.py` 직접 열람 |
| R-07 | `C-03` (`568-576`) | `fetch_icons.py` 직접 열람 |
| R-08 | `C-03` (`582-586`) | `fetch_icons.py` 직접 열람 |
| T-01~T-03 | `C-01`~`C-03` | 코드 정적 추적 |

### 2.4 검토 기록
- 방식: 메인 점검 (사용자 요청에 따라 독립 검토 서브에이전트 미실행)
- 대조한 R-ID: R-03, R-04, R-06, R-08 (모두 일치)
- 대조하지 않은 R-ID: R-01, R-02, R-05, R-07
- 재구현: 미수행
