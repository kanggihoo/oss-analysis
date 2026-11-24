---
sha: "1b375941783ff0b1503b91afa079cdf59a966523"
created: 2026-11-24
updated: 2026-11-24
sources:
  - skills/stack-diagram/SKILL.md
  - skills/stack-diagram/references/geometry.md
  - skills/stack-diagram/assets/template.html
  - skills/stack-diagram/scripts/fetch_icons.py
  - skills/stack-diagram/scripts/build.py
---

# Q1. 어떻게 그림을 그리고, 이미지를 어디서 가져와 HTML에 반영하나?

> **결론**: 이 레포에는 다이어그램을 그려 주는 코드 엔진이 없습니다(`코드 확인`). 코딩 에이전트가 `template.html`을 복사해 고정 좌표 규칙(`geometry.md`)에 맞춰 HTML `<div>`와 SVG `<path>` 좌표를 **직접 계산해 적고**, 로고는 `fetch_icons.py`가 공식 세트(6종)와 브랜드 API 체인(`svgl` → `devicon` → `gilbarbara`)에서 내려받은 뒤, `build.py`가 HTML 안의 `%%ICON_<name>%%` 자리를 base64 data URI로 바꿔 넣어 한 장의 HTML을 완성합니다(`코드 확인`).

---

## 1. 어떻게 그림을 그리는가? (자동 엔진 없이 수동 좌표 배치)

이 스킬의 그림 그리기 방식은 **HTML 절대 좌표(`position: absolute`) + SVG 직교 선(`<path>`)** 조합입니다([layout-template](../capabilities/layout-template.md) 참고).

1. **초안 틀 복사**: 에이전트가 `skills/stack-diagram/assets/template.html`을 작업 파일로 복사합니다(`SKILL.md:83`, `코드 확인`). 이 파일 안에 1000×540px 모눈종이 배경(`.canvas`), 노드/그룹 스타일, 화살촉(`<marker id="ar">`)이 이미 들어 있습니다(`template.html:85-212`, `코드 확인`).
2. **고정 상자 크기로 좌표 계산**: `references/geometry.md`가 모든 요소의 크기를 숫자로 고정해 둡니다(`geometry.md:5-25`, `코드 확인`).
   - **노드(`div.node`)**: 항상 **132px × 100px** 상자로 계산합니다(위쪽 60×60px 로고 타일 + 아래쪽 이름·역할 글자). 같은 행 노드는 중심(`centerX`) 간격을 최소 140px 이상 띄웁니다.
   - **그룹(`div.group`)**: 내부 가장 바깥쪽 노드의 132px 상자 기준으로 좌우 24px(`centerX ± 90`), 위쪽 60px(라벨 공간), 아래쪽 150px 이상 여백을 계산해 `left`, `top`, `width`, `height`를 직접 적습니다.
3. **글자를 피하는 SVG 화살표 작성**: `<svg class="edges">` 위에 `<path>`를 직접 적습니다(`geometry.md:26-34`, `코드 확인`).
   - 같은 행(가로) 연결: 양쪽 60×60 타일 중간 높이(`y = topY + 30`)에서 연결.
   - 위아래(세로) 연결: 위 노드의 타일 바닥(`topY + 60`)에서 그으면 아래 글자를 관통하므로, 반드시 **노드 상자 바닥(`topY + 100`)**에서 아래 노드 타일 상단(`topY - 4`)으로 연결합니다.
4. **코드 검사 대신 눈으로 확인**: `build.py`는 이미지가 겹치는지 검사하지 않습니다. 에이전트가 `render_png.py`로 PNG를 찍은 뒤 직접 열어 보고, 화살표가 글자를 지났으면 초안 HTML 좌표를 고쳐 다시 빌드합니다(`SKILL.md:97-114`, `코드 확인`).

---

## 2. 스택에 맞는 이미지는 어디서 가져오는가?

`skills/stack-diagram/scripts/fetch_icons.py`가 입력 인자(`spec`) 형태에 따라 **공식 세트 6종**, **브랜드 체인 3단**, **Lucide 아이콘**, **직접 지정 URL** 중 하나로 라우팅해 가져옵니다([icon-fetch-brands](../capabilities/icon-fetch-brands.md), [icon-fetch-vendors](../capabilities/icon-fetch-vendors.md) 참고).

| 입력 형태 | 어디서 가져오는가 | 특징 | 검증 수준 |
|---|---|---|---|
| `aws/<이름>` | AWS 공식 아키텍처 아이콘 페이지에서 최신 `.zip` 다운로드 | zip을 메모리에 올려 두고 조회. 실패 시 서드파티로 넘어가지 않음 | 코드 확인 (`fetch_icons.py:58-72,325-353`) |
| `gcp/<이름>` | Google Cloud 공식 `core-products-icons.zip`, `category-icons.zip` | 제품명 → 카테고리 아이콘 매핑 포함 | 코드 확인 (`fetch_icons.py:73-139,355-383`) |
| `azure/<이름>` | Microsoft Azure 공식 아이콘 페이지에서 최신 `.zip` 다운로드 | 별칭 및 복수형 생략 매칭 | 코드 확인 (`fetch_icons.py:140-161,385-410`) |
| `databricks/<이름>` | 핀된 커뮤니티 카탈로그(`databricks-architecture-icons`)를 거쳐 `databricks.com` SVG 다운로드 | 공식 zip이 없어 카탈로그의 원본 URL(1차)과 사본(2차) 사용 | 코드 확인 (`fetch_icons.py:164-165,412-442`) |
| `k8s/<리소스>` | `kubernetes/community` 고정 커밋의 SVG 폴더 | 리소스는 무라벨, 컨트롤 플레인은 라벨 버전 사용 | 코드 확인 (`fetch_icons.py:166-212,444-462`) |
| `cncf/<프로젝트>` (또는 `CNCF_PROJECTS` 기본명) | `cncf/artwork` 고정 커밋의 `color`·`white` SVG | 다크 테마 그룹 라벨용 흰색 변형(`_dark`)도 함께 저장 | 코드 확인 (`fetch_icons.py:213-254,464-476`) |
| 일반 이름 (예: `nextjs`, `hono`) | **1순위 `svgl` API**(`api.svgl.app`) → **2순위 `devicon`** → **3순위 `gilbarbara/logos`** | `svgl`은 제목이 정확히 일치할 때만 채택(오매칭 방지). `simple-icons`는 단색 재그림이라 의도적으로 제외 | 코드 확인 (`fetch_icons.py:23-24,302-323,509-519`) |
| `lucide/<아이콘>` | `cdn.jsdelivr.net`의 `lucide-static` SVG | 사용자·큐·크론 같은 개념 아이콘용. 선 색상을 `#3d4660`으로 바꿈 | 코드 확인 (`fetch_icons.py:480-481,552-555`) |
| `이름=URL` | 사용자가 직접 지정한 URL | 앞선 출처에 없을 때 프로젝트 공식 repo나 사이트 URL을 직접 전달 | 코드 확인 (`fetch_icons.py:530-531`) |

- 저장 결과: 지정한 `<icons-dir>` 폴더에 `<이름>.svg`(또는 `.png`/`.webp`)와 다크 변형 `<이름>_dark.svg`, 그리고 출처·흰색 로고 여부(`white_fill`)를 기록한 `manifest.json`을 저장합니다(`fetch_icons.py:560-582`, `코드 확인`).

---

## 3. 가져온 이미지를 HTML에 어떻게 반영하는가?

에이전트가 초안 HTML에 **자리표시자 토큰(`%%ICON_<이름>%%`)**을 적어 두면, `build.py`가 실제 이미지 바이트를 **base64 data URI** 문자열로 통째로 바꿔 넣습니다([build-inline](../capabilities/build-inline.md) 참고).

1. **초안 HTML 작성**: 에이전트가 노드 마크업에 `<img src="%%ICON_hono%%" alt="">`처럼 파일 이름(`hono`)에 맞춘 토큰을 적습니다(`template.html:223-240`, `코드 확인`).
2. **치환 실행**: `python3 scripts/build.py 초안.html <icons-dir> out.html --fonts <폰트폴더>`를 실행합니다(`build.py:21-48`, `코드 확인`).
   - `--fonts`의 `Geist.woff2`, `JetBrainsMono.woff2`를 읽어 `%%FONT_DISPLAY%%`, `%%FONT_JBM%%`을 base64로 치환합니다(`build.py:31-34`).
   - `<icons-dir>` 안의 이미지 파일을 이름순으로 읽어 `%%ICON_<파일명>%%`을 `data:image/svg+xml;base64,...` 같은 문자열로 치환합니다(`build.py:36-41`).
3. **토큰 검사 및 완성**: 치환이 끝난 뒤 `%%...%%` 패턴이 하나라도 남아 있으면 오류를 내고 파일을 쓰지 않습니다(`build.py:43-47`, `코드 확인`). 완성된 `out.html`은 모든 폰트와 로고가 본문에 내장되어 외부 네트워크 없이 오프라인으로 열립니다.
