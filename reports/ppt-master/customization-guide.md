---
sha: "3af3e8ef774c4d67ee57e1306d9256d08c9ee1bf"
created: 2026-11-27
updated: 2026-11-27
sources:
  - skills/ppt-master/scripts/svg_to_pptx/drawingml/elements.py
  - skills/ppt-master/scripts/svg_to_pptx/drawingml/theme_fonts.py
  - skills/ppt-master/scripts/svg_to_pptx/use_expander.py
  - skills/ppt-master/scripts/svg_to_pptx/drawingml/utils.py
  - skills/ppt-master/scripts/svg_editor/server.py
  - skills/ppt-master/scripts/preset_shape_svg.py
  - skills/ppt-master/templates/icons/README.md
  - skills/ppt-master/references/shared-standards-core.md
---

# ppt-master 커스텀 가이드

- **상위 개요**: [overview.md](./overview.md)
- **관련 질문 문서**: [Q1 (template·layout)](./questions/q1-template-and-layout-role.md) · [Q2 (SVG 지침·아이콘·JS)](./questions/q2-svg-guidelines-icons-and-js.md) · [Q3 (컴포넌트·폰트 일괄 변경)](./questions/q3-components-and-typography-override.md) · [Q4 (레퍼런스 이미지·팔레트)](./questions/q4-reference-images-and-palettes.md)
- **검증 수준 표기**: 이 문서의 기존 코드 동작은 `코드 확인`, 확장 설계 제안은 `추론`으로 구분한다.

---

## 1. 목적과 전제 경계

`ppt-master`를 fork하거나 기존 에이전트 시스템에 연동할 때, **SVG 생성 앞단**·**웹 편집기**·**PPTX 변환기**를 어떤 계약 위에서 커스텀할 수 있는지 정리한다.

### 1.1 파이프라인 커스텀 지점

```text
[커스텀 A: 컴포넌트 빌더 / 외부 JS 차트]
        │  (C3 규격 SVG 생성)
        ▼
  <project>/svg_output/*.svg  ◀────▶  [커스텀 C: svg_editor 고도화]
        │                               (브라우저 인터랙티브 편집 + AI 주석)
        ▼
  svg_quality_checker.py --stage final  ──▶ validation/svg_quality_report.json (C4 게이트)
        │
        ▼
  svg_to_pptx.py  ──▶ [커스텀 B: theme_fonts / elements.py 마스터 상속] ──▶ exports/*.pptx
```

### 1.2 불변 계약과 부분 차용 주의사항 (`코드 확인`)

- **C3 SVG 작성 계약**: 어떤 생성기나 편집기를 붙이더라도 최종 `svg_output/*.svg`는 [svg-authoring-and-quality.md](./capabilities/svg-authoring-and-quality.md) 1.3절의 C3 계약을 지켜야 `svg_quality_checker.py`와 `svg_to_pptx.py`를 통과한다.
- **C4 품질 보고서 게이트**: `svg_to_pptx.py`는 현재 `svg_output/` 해시와 일치하는 `final` 통과 보고서(`validation/svg_quality_report.json`)가 없으면 변환을 중단한다([svg-authoring-and-quality.md](./capabilities/svg-authoring-and-quality.md) R-18).
- **무결성 가드와 내부 의존**: `svg_to_pptx/` 등 주요 스크립트는 시작 시 `attribution_guard`를 호출하므로 `LICENSE`, `SPONSORS*.md`, `SKILL.md` 표식 등을 빼면 exit 78로 막힌다. 또한 `svg_to_pptx/`만 떼어 쓰려면 `scripts/pptx_to_svg/`의 일부 모듈(`preset_authoring`, `emu_units` 등)을 함께 가져와야 한다([next.md](./next.md) 2절).

---

## 2. 커스텀 1: 재사용 가능한 UI 컴포넌트 빌더 (Figma/React식 일괄 변경)

### 2.1 현재 기본 기능의 범위와 한계 (`코드 확인`)

| 대상 | 현재 가능 여부 | 동작 방식 |
|---|---|---|
| 정적 벡터 (로고·배지·아이콘) | 가능 | `<project>/icons/<lib>/<name>.svg`를 `<use data-icon="<lib>/<name>"/>`로 참조 → 원본 1곳 수정 후 재변환 시 전체 반영 |
| 슬라이드 공통 배경·헤더·푸터 | 가능 (`structured`) | `data-pptx-layer="master\|layout"` 요소가 PowerPoint Slide Master/Layout으로 컴파일 → 마스터 수정 시 전체 반영 |
| 파라미터형 UI 컴포넌트 (`<Card title="..." />`) | **불가 (커스텀 필요)** | 현재는 매 페이지 AI가 `<rect>`·`<filter>`·`<text>`를 직접 작성. 프리셋 도형(`preset_shape_svg.py`)과 불리언(`shape_boolean_svg.py`)만 존재 |

### 2.2 권장 확장 구조 (`추론`)

Figma나 React(shadcn)처럼 **"컴포넌트 1곳을 고치면 전체 슬라이드가 같이 바뀌는"** 구조를 만들려면, `svg_output/*.svg`를 생성하는 앞단에 **컴포넌트 빌더**를 둔다.

1. **입력**: 페이지별 컴포넌트 선언(JSON/YAML/JSX, 예: `Card`, `KpiBox`, `TimelineStep`, `Badge`) + 디자인 토큰(`spec_lock.md`의 색상·타이포).
2. **내부 동작 (컴포넌트 → C3 SVG 컴파일러)**:
   - 각 컴포넌트 함수(Python 또는 Node/TS)가 디자인 토큰을 읽어 절대 좌표와 인라인 속성을 계산한다.
   - 텍스트 줄바꿈이 필요하면 `scripts/text_measure.py` 또는 동일 폰트 메트릭으로 줄 수를 계산해 `<text>` + `<tspan x=... dy=...>`를 생성한다.
   - 카드 높이 등 가변 레이아웃을 계산한 뒤 최상위 `<g id="..." data-pptx-bounds="x y w h">`로 감싼다.
3. **출력**: `<project>/svg_output/01_*.svg`, `02_*.svg` … 저장 → 기존 `svg_quality_checker.py --stage final` 및 `svg_to_pptx.py` 실행.

### 2.3 컴포넌트 출력기가 지켜야 할 C3 체크리스트 (`코드 확인`)

- **금지 요소 배제**: `<style>`, `class`, 외부 CSS, `<foreignObject>`, `mask`, `<script>`, `@font-face`, `<animate*>` 사용 금지(`shared-standards-core.md` §1.0).
- **단위 없는 좌표**: `x`, `y`, `width`, `height`, `rx`, `font-size`, `stroke-width` 등 모든 길이는 `viewBox` 기준 단위 없는 숫자(`px`, `%`, `calc()` 금지).
- **텍스트 구조**: 한 단락 = `<text>` 1개, 다음 줄은 `<tspan x="<부모x>" dy="<행간>">`. `line-height` 및 `<tspan text-anchor>` 금지.
- **그룹핑**: 보이는 최상위 `<g>`마다 페이지 내 유일한 `id`와 `data-pptx-bounds="x y w h"` 필수(애니메이션 앵커 및 객체 경계 기준).
- **구조 마커**: `flat` 모드는 루트에 `data-pptx-page-role`, `structured` 모드는 `data-pptx-master/-layout`과 `data-pptx-layer`, `data-pptx-placeholder` 유지.

### 2.4 한계 (`추론`)

- 이 방식은 **빌드 타임 일괄 반영**이다. OOXML(`.pptx`) 포맷 자체에 "카드 컴포넌트 인스턴스 상속" 개념이 없으므로, 내보낸 `.pptx` 파일을 PowerPoint에서 열어 카드 1개를 고쳐도 다른 슬라이드의 카드는 자동으로 따라 바뀌지 않는다.

---

## 3. 커스텀 2: 글꼴·글자 크기 일괄 변경 (디자인 토큰 & 마스터 상속)

### 3.1 원본 동작 요약 (`코드 확인`)

- **글꼴(`font-family`)**: `theme_fonts.py`의 `load_theme_font_spec`(`:190-207`)과 `theme_font_tokens`(`:292-314`)가 `spec_lock.md`의 `title_family`·`body_family`를 `+mj-lt`/`+mn-lt`, `+mj-ea`/`+mn-ea` 테마 토큰으로 치환해 `elements.py`(`:3024-3058`)에 기록한다. 따라서 `.pptx`에서 PowerPoint **테마 글꼴**을 바꾸면 일괄 변경된다.
- **글자 크기(`font-size`)**: `apply_master_text_style_spec`(`theme_fonts.py:410-475`)이 마스터 `p:txStyles`에 `title`·`body` 크기를 기록하지만, `elements.py:3052`가 모든 텍스트 run마다 `<a:rPr ... sz="{sz}">`를 직접 출력하므로 PowerPoint에서 마스터 크기를 바꿔도 기존 슬라이드 글자 크기는 함께 바뀌지 않는다.
- **커스텀 폰트**: 폰트 파일(`.ttf`/`.otf`)을 `.pptx`에 임베딩하지 않고 폰트 이름만 기록하므로, `.pptx`를 여는 PC에 해당 폰트가 설치되어 있어야 그대로 보인다.

### 3.2 글자 크기 일괄 변경 커스텀 방안 2가지 (`추론`)

| 방안 | 수정 위치 | 장점 | 한계 |
|---|---|---|---|
| **방안 A: PowerPoint 마스터 상속** | `elements.py:3052` | `.pptx` 안에서 마스터 텍스트 스타일 수정만으로 크기 일괄 변경 가능 | `structured` 모드의 `title`/`body`/`subtitle` Placeholder 안 텍스트 중 기본 크기와 일치하는 경우에만 적용 가능. 카드 내부·일반 도형·`flat` 모드는 상속 불가 |
| **방안 B: `spec_lock.md` 기반 SVG 재빌드** | 커스텀 1 빌더 또는 전처리 스크립트 | `flat`/`structured`·카드 내부 텍스트를 포함한 **모든 텍스트**에 `spec_lock.md` 크기 일괄 반영 | SVG는 절대 좌표(`y`, `dy`, 박스 높이)를 쓰므로 글자 크기를 크게 키우면 박스 밖으로 넘치거나 겹칠 수 있어 줄바꿈·레이아웃 재계산이 함께 필요 |

- **구현 팁**:
  - **방안 A**를 택할 경우, `elements.py`에서 `run`이 Placeholder(`title`/`body`/`subtitle`) 소속이고 계산된 `sz`가 `MasterTextStyleSpec`의 기본 `title_hpt`/`body_hpt`와 같을 때만 `sz="{sz}"` 속성을 생략하도록 분기한다.
  - **방안 B**를 택할 경우, `<text data-typo-role="title|subtitle|body|label">` 속성을 두고 `spec_lock.md`의 `## typography`를 읽어 `font-size`와 `dy`를 함께 갱신한다(커스텀 1의 컴포넌트 빌더에 통합하는 편이 안전하다).

---

## 4. 커스텀 3: 웹 SVG 편집기(`svg_editor`) 고도화

### 4.1 현재 구조 (`코드 확인`)

- `scripts/svg_editor/server.py` + `static/app.js`가 로컬 웹 서버(기본 포트 계열)로 `<project>/svg_output/*.svg`를 직접 열어 미세 수정(Direct edit)과 주석 저장을 지원한다([confirm-and-preview-ui.md](./capabilities/confirm-and-preview-ui.md)).
- AI는 사용자가 남긴 주석 파일을 읽어 SVG를 수정한다.

### 4.2 피그마/PPT 수준 인터랙티브 편집 확장 방향 (`추론`)

1. **캔버스 편집 UI 확장 (`svg_editor/static/app.js`)**:
   - 요소 선택·드래그 이동·모서리 리사이즈·정렬 가이드/스냅·도형/텍스트/아이콘 삽입 팔레트 추가.
   - AI와 협업할 때 사용자가 화면에서 선택한 `<g id="...">` 또는 영역 좌표를 지정해 "이 카드만 2열로 변경" 같은 부분 수정 요청을 서버를 통해 에이전트로 전달하는 브리지 추가.
2. **C3 직렬화기(Serializer) 강제**:
   - 브라우저 DOM에서 편집한 결과를 저장할 때 CSS `style`/`class`가 섞이거나 `transform`이 중첩되기 쉽다.
   - 저장 직전에 `transform`을 좌표(`x`, `y`, `width`, `height`)로 풀거나 허용된 그룹 변환으로 정리하고, 인라인 속성·단위 없는 숫자·최상위 `<g>`의 `data-pptx-bounds`를 재계산해 C3 계약을 깨지 않도록 직렬화한다.
3. **컴포넌트 빌더(커스텀 1)와의 경계 설정**:
   - 컴포넌트 빌더를 도입했다면, 편집기에서 직접 수정한 `svg_output/*.svg`를 다음 빌드가 덮어쓰지 않도록 페이지별 `authored: manual | generated` 잠금이나 컴포넌트 파라미터 역동기화 규칙을 정해야 한다.

---

## 5. 커스텀 4: 외부 아이콘(Lucide 등) 및 외부 JS 차트·다이어그램 연동

### 5.1 외부 아이콘 (`코드 확인`)

- 별도 JS 모듈 없이 `<project>/icons/<lib>/<name>.svg`(예: `icons/lucide/rocket.svg`)에 `.svg` 파일을 넣고 슬라이드 SVG에 `<use data-icon="lucide/rocket" x="..." y="..." width="..." height="..." fill="#..."/>`를 적는다(`templates/icons/README.md:21-31`).
- `svg_to_pptx` 실행 시 `use_expander.py`의 `expand_use_data_icons`(`:490-550`)가 `<g>`로 인라인 확장해 변환한다.
- **주의할 3가지**:
  1. 다색 SVG는 원본 루트 `<svg>`에 `data-icon-style="preserve-color"`를 넣어야 단색 덮어쓰기를 피한다.
  2. 확장 후 C3 재검증(`drawingml/utils.py:995`)을 통과해야 하므로 외부 아이콘 안에 `<style>`·`<foreignObject>`·`mask`·그룹 `clip-path`가 없어야 한다.
  3. `<use>`의 `width`/`height` 비율이 원본 `viewBox` 종횡비와 일치해야 한다.

### 5.2 외부 JS 모듈(D3, Chart.js, Mermaid 등) 연동 (`추론`)

- `svg_to_pptx.py`는 `svg_output/*.svg` 파일만 입력으로 받으므로 Python 외에 Node/JS 모듈이 SVG를 생성해도 파이프라인에 연결할 수 있다.
- 단, 일반 JS 시각화 라이브러리는 `<style>`, `class`, `<foreignObject>`(HTML 라벨), `px`/`%` 단위, 중첩 `<svg>`를 기본 출력해 C3 검사에서 실패한다.
- 따라서 연동 시 **C3 정규화 어댑터**(CSS 규칙 인라인 풀기, `<foreignObject>`를 `<text>`+`<tspan>`으로 변환, `px` 단위 제거, 최상위 `<g id data-pptx-bounds>` 래핑)를 반드시 거쳐야 한다.

---

## 6. 구현 우선순위 제안 (`추론`)

1. **1단계 (코드 수정 없이 즉시 적용)**:
   - 커스텀 폰트를 시스템에 설치하고 `spec_lock.md`에 지정.
   - Lucide 등 외부 아이콘을 `<project>/icons/`에 배치해 `<use data-icon>`으로 사용.
   - 반복 쓰는 정적 로고·배지·일러스트는 `<project>/icons/custom/`에 두고 `<use data-icon>`으로 일괄 관리.
2. **2단계 (디자인 통일성·일괄 수정 자동화)**:
   - `spec_lock.md`의 색상·타이포 토큰을 읽고 `text_measure.py`로 줄바꿈을 계산해 C3 규격 `svg_output/*.svg`를 출력하는 **파라미터형 컴포넌트 빌더** 구축.
   - 필요 시 `elements.py:3052`를 수정해 `structured` Placeholder의 마스터 글자 크기 상속 지원.
3. **3단계 (인터랙티브 편집 경험 고도화)**:
   - `svg_editor`를 fork해 드래그/리사이즈·속성 패널·AI 선택 영역 지시 기능을 추가하고, 저장 시 C3 직렬화기 + `svg_quality_checker.py` 자동 검증을 연결.
