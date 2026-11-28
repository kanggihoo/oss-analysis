---
sha: "3af3e8ef774c4d67ee57e1306d9256d08c9ee1bf"
created: 2026-11-26
updated: 2026-11-26
sources:
  - docs/templates-architecture.md
  - skills/ppt-master/workflows/stages/apply-template-workspace.md
  - skills/ppt-master/references/strategist-template.md
  - skills/ppt-master/references/executor-structured.md
  - skills/ppt-master/templates/layouts/presentation_core/templates/design_spec.md
  - skills/ppt-master/templates/layouts/presentation_core/templates/02_title_content.svg
  - skills/ppt-master/templates/brands/anthropic/templates/design_spec.md
  - skills/ppt-master/scripts/svg_to_pptx/pptx_package/builder.py
  - skills/ppt-master/scripts/apply_template.py
  - skills/ppt-master/templates/README.md
  - skills/ppt-master/templates/styles/consulting-decision/templates/design_spec.md
---

# [Q1] template(4종)와 layout의 역할

- **상위 개요**: [overview.md](../overview.md)
- **검증 수준**: `코드 확인(문서 선언)` · `코드 확인` (항목별 표기)

---

## 1. 질문 및 결론

- **질문**: `ppt-master`의 Default 생성 파이프라인에서 미리 만들어져 있는 `template`와 `layout`의 역할은 무엇인가?
- **핵심 결론**: `ppt-master`에서 템플릿은 역할이 분리된 4종 재사용 규칙 묶음(`brand`, `style`, `layout`, `deck`)이고, `layout`은 그중 **슬라이드 구조(SVG 프로토타입 + PowerPoint Master/Layout/Placeholder 슬롯)**만 담당한다(`코드 확인(문서 선언)`). `layout`(또는 `deck`)을 쓰지 않으면 모든 요소가 슬라이드 개별 도형(`mode: flat`)으로 나가고, 쓰면 `svg_to_pptx`가 PowerPoint 네이티브 Slide Master·Slide Layout·Placeholder로 컴파일한다(`mode: structured`, `코드 확인`).

---

## 2. 동작 설명 및 관련 그림

### 2.1 4종 템플릿의 역할 분담

**템플릿(Template)**은 `skills/ppt-master/templates/`에 있는 재사용 패키지 전체를 가리키는 상위 개념이고, **레이아웃(Layout)**은 그 4종류(`brand`, `style`, `layout`, `deck`) 가운데 구조만 담당하는 한 종류다(`docs/templates-architecture.md:13-24`, `코드 확인(문서 선언)`). Stage 1 화면에서 선택 후보가 생성되는 경계와 번들 수는 [template-candidate-selection.md](../capabilities/template-candidate-selection.md) R-02에 정리되어 있다.

| 종류 (`kind`) | 번들 수 | 담당하는 것 | 담당하지 않는 것 | 예시 |
|---|---|---|---|---|
| `brand` | 21 | 정체성(색상, 폰트, 로고, 말투, 아이콘 스타일) | 캔버스, 페이지 구조, SVG 프로토타입 | `anthropic` |
| `style` | 14 | 전달 방식·표현 방향(논리 전개, 페이지 역할 어휘, 밀도, 근거 표현) | 정체성 진리, 캔버스, SVG 프로토타입 | `consulting-decision` |
| `layout` | 7 | 브랜드 중립 구조(캔버스, 페이지 유형별 SVG 프로토타입, Master/Layout/Placeholder 슬롯) | 브랜드 색·폰트·로고, 고정 발표 목적 | `presentation_core` |
| `deck` | 2 | 특정 발표 유형의 올인원(용도 + 정체성 + 구조) | — | `中国电信` |

- **조합 및 우선순위 규칙**: 종류마다 최대 1개까지 선택해 함께 쓸 수 있다(`apply-template-workspace.md:27, 87-96`, `코드 확인(문서 선언)`). 여러 종류를 동시에 고르면 파일을 합치지 않고 각각 설치한 뒤 Segment 단위로 덮어쓴다:
  - **정체성(Identity)**: `brand` > `deck`
  - **구조(Structure)**: `layout` > `deck`
  - **방향/방법(Direction / method)**: `style` (색·폰트 값은 기본 제안일 뿐 `brand`·`deck` 정체성을 덮지 못한다)

### 2.2 파이프라인 단계별 역할 (입력 → 내부 동작 → 출력)

Default 생성 파이프라인의 확인 화면은 Stage 1(소통 계약 + 템플릿 선택)과 Stage 2(설치된 템플릿을 반영해 디자인 방향·페이지 계획 확정)로 나뉜다(`strategist-template.md:40-41`). `layout`과 다른 템플릿은 단계마다 아래처럼 동작한다.

1. **Stage 1 → 설치 (`apply_template.py`)** (`apply-template-workspace.md:56-75`, `코드 확인(문서 선언)`)
   - **입력**: Stage 1에서 사용자가 선택한 템플릿 root 목록(`template_selection.json`).
   - **내부 동작**: 각 템플릿의 `design_spec.md`를 프로젝트의 `<project>/templates/design_spec.<kind>.<id>.md`로 복사하고, 구조 소유자(`layout` 우선, 없으면 `deck`)가 있으면 그 SVG 프로토타입과 에셋(`images/`, `icons/`)도 복사한다. `brand`와 `style`만 선택했을 때는 SVG 프로토타입을 복사하지 않는다.
   - **출력**: `<project>/templates/` 아래 설치된 spec·SVG 파일들과 `template_install.json`.
2. **Stage 2 → Spec 작성 (Strategist)** (`strategist-template.md:63-77`, `코드 확인(문서 선언)`)
   - **입력**: `<project>/templates/`에 설치된 spec과(있으면) SVG 프로토타입.
   - **내부 동작**: `layout` 또는 `deck`이 있으면 `spec_lock.md`에 `pptx_structure.mode: structured`, `pptx_masters`, `pptx_layouts`, 페이지별 프로토타입 매핑(`page_layouts`, `page_pptx_layouts`)을 기록한다. 반면 `free_design`이거나 `brand`·`style`만 쓰면 `pptx_structure.mode: flat`으로 둔다.
   - **출력**: `design_spec.md`와 `spec_lock.md`.
3. **SVG 작성 (Executor)** (`executor-structured.md:23, 50-80`, `02_title_content.svg:1-23`, `코드 확인`)
   - **입력**: `spec_lock.md`의 페이지 매핑과 `<project>/templates/<basename>.svg`(예: `02_title_content.svg`).
   - **내부 동작**: `structured` 경로에서는 해당 프로토타입 SVG를 출발점으로 삼아, `data-pptx-master`, `data-pptx-layout`, `data-pptx-layer="master|layout"`, `data-pptx-placeholder` 슬롯 구조를 유지한 채 텍스트·내용을 채우고 색·폰트는 `brand` 또는 Stage 2 결정으로 다시 칠한다.
   - **출력**: `<project>/svg_output/*.svg`.
4. **PPTX 변환 (`svg_to_pptx`)** (`builder.py:8382-8451`, `코드 확인`)
   - **입력**: `svg_output/*.svg`와 `spec_lock.md`의 `pptx_structure.mode`.
   - **내부 동작**: `pptx_structure == "flat"`이면 `_prepare_flat_structure`(`:8382-8394`)를 호출해 슬라이드별 일반 도형으로 배치한다. `pptx_structure == "structured"`이면 `_apply_explicit_layout_structure`(`:8396-8451`)를 호출해 SVG의 `data-pptx-*` 선언을 PowerPoint 네이티브 Slide Master·Slide Layout·Placeholder로 컴파일한다.
   - **출력**: `exports/*.pptx`.

### 2.3 "설치"의 실체와 SVG 틀 유무 차이

- **설치(`apply_template.py`)의 실제 동작**: 패키지를 새로 내려받는 것이 아니라, `project_manager.py init`으로 만든 프로젝트 디렉터리(`<project>/`) 안으로 스킬 라이브러리에 이미 있는 파일을 **복사**하는 작업이다(`scripts/apply_template.py:1-19`, `코드 확인`).
  - 복사 대상: `<project>/templates/design_spec.<kind>.<id>.md`, (Layout 또는 Deck일 때만) `<project>/templates/*.svg` 프로토타입, 해당 템플릿의 `images/`·`icons/`, 그리고 설치 영수증 `<project>/template_install.json`.
  - 이유: 이후 단계(Stage 2, Executor)가 전역 라이브러리(`skills/ppt-master/templates/`)를 직접 읽지 않고 프로젝트 폴더 내부 파일만 읽고 격리된 상태로 작업하기 위함이다(`apply-template-workspace.md:79`, `코드 확인(문서 선언)`).
- **SVG 틀 유무에 따른 차이**:
  - **SVG 틀 없음(`free_design`, `brand`, `style`)**: 미리 잡힌 좌표나 슬롯이 없으므로 AI가 `spec_lock.md` 규칙에 따라 빈 캔버스에 SVG를 처음부터 작성한다. 변환 결과는 PowerPoint에서 슬라이드별 일반 도형·텍스트 상자 모음(`mode: flat`)이 된다(`strategist-template.md:67`, `builder.py:8382-8394`).
  - **SVG 틀 있음(`layout`, `deck`)**: `<project>/templates/*.svg`에 이미 제목·본문·이미지 영역 좌표와 `data-pptx-master`, `data-pptx-layout`, `data-pptx-placeholder` 슬롯이 정의되어 있다. AI는 이 구조를 유지한 채 텍스트·이미지와 색·폰트만 채우고, 변환 결과는 PowerPoint의 **Slide Master·Slide Layout·Placeholder** 구조(`mode: structured`)를 갖춘 파일이 된다(`executor-structured.md:50-80`, `builder.py:8396-8451`).

### 2.4 외부 SVG 생성기(JS 모듈 등) 연동 가능성과 제약

- **현재 방식**: AI(Executor)가 `svg_output/*.svg`를 XML 텍스트로 직접 작성하며, 필요할 때 번들 자산(`templates/charts/`, `templates/tables/`, `templates/icons/`, `scripts/preset_shape_svg.py`)을 참고하거나 조립한다(`코드 확인`).
- **외부 JS 모듈 연동 가능성**: `svg_to_pptx.py`는 `svg_output/*.svg` 파일과 `validation/svg_quality_report.json`만 입력으로 받으므로, SVG를 생성하는 주체가 AI든 Python 스크립트든 Node/JS 모듈이든 원리상 연동이 가능하다(`코드 확인`).
- **실제 연동 시 제약(C3 계약)**: `svg_quality_checker.py`와 exporter가 PowerPoint DrawingML 변환을 위해 엄격한 C3 계약([svg-authoring-and-quality.md](../capabilities/svg-authoring-and-quality.md) 1.3절)을 강제한다(`코드 확인`):
  - `<style>`, `class`, 외부 CSS, `<foreignObject>`, `mask`, `<script>` 사용 금지
  - 모든 길이·좌표는 `viewBox` 기준 단위 없는 숫자(`px`, `%`, 수식 불가)
  - 줄바꿈은 `<text>` 안의 `<tspan x=... dy=...>` 구조만 허용(`line-height` 금지)
  - 보이는 최상위 `<g>`마다 고유 `id`와 `data-pptx-bounds="x y w h"` 필수
  - 따라서 Mermaid·D3·Chart.js 같은 일반 JS 라이브러리 출력을 그대로 `svg_output/`에 넣으면 검사에서 거부되며, C3 계약에 맞춰 인라인 속성·단위·bounds를 변환해 주는 정규화/어댑터 계층이 필요하다(`추론`).

### 2.5 `style` 스펙의 지침 내용과 `templates/` 전체 폴더 구조

- **`style` 스펙이 담는 지침 (`consulting-decision` 예시, `코드 확인`)**:
  `brand`가 색상·폰트·로고 같은 시각 정체성이라면, `style`은 **발표 논리를 전개하고 증거·정보를 표현하는 방법론**이다(`styles/consulting-decision/templates/design_spec.md:1-77`).
  - `§I Style Overview`: 어떤 발표에 맞는지(의사결정 문서, 분석 리뷰 등)
  - `§II Communication Method`: 논리 전개 방식(피라미드식, 결론 먼저, 주장형 제목, 사실/가정/시사점/권고 구분)
  - `§III Page Role Vocabulary`: 자주 쓰는 페이지 역할 어휘(요약, 현황 진단, 비교, 로드맵, 리스크 등)
  - `§IV Evidence & Data Expression`: 차트·표 설계, 출처 표기, 네이티브 편집 가능성 기준
  - `§V Visual System Defaults`: 시각 밀도, 여백, 장식 억제 성향(색상·폰트는 폴백 제안치)
  - `§VI Image & Icon Direction`: 이미지 화풍(`minimalist-swiss` 등)과 아이콘 사용 절제 규칙
  - `§VII Review Focus`: 사용자가 시각 검토를 켰을 때만 보는 추가 체크리스트

- **`templates/` 하위 10개 폴더 역할 (`templates/README.md:1-56`, `코드 확인`)**:

| 분류 | 폴더 | 내용물과 역할 |
|---|---|---|
| Stage 1 선택 템플릿 (4종) | `brands/` | 기업·기관 21종의 색상·폰트·로고·말투 |
| | `styles/` | 14종의 논리 전개·시각 밀도·데이터 표현 방식 |
| | `layouts/` | 7종의 브랜드 중립 캔버스·SVG 프로토타입·Master/Layout 슬롯 |
| | `decks/` | 2종의 특정 발표 목적용 올인원 패키지 |
| 슬라이드 삽입 자산 (4종) | `charts/` | 33종 데이터 차트 SVG 샘플 및 `chart-vocabulary.md` |
| | `tables/` | 6종 표 SVG 샘플 및 `table-vocabulary.md` |
| | `icons/` | 5개 라이브러리 12,027개 SVG 아이콘 |
| | `sounds/` | 애니메이션·전환용 효과음(`kenney-*`, `bigsoundbank`) |
| 프로젝트 Spec 도구 (2종) | `scaffolds/` | 프로젝트 초기화/작성용 `design_spec.md`·`spec_lock.md` 빈 뼈대 |
| | `schemas/` | `design_spec.schema.json`·`spec_lock.schema.json` 검증용 JSON 스키마 |

---

## 3. 코드 근거 (Source Evidence)

| 구분 | 파일 경로 | 식별자 / 절 | 설명 |
|---|---|---|---|
| 아키텍처 정의 | `docs/templates-architecture.md` | §1 `:13-24`, §4 `:387-460` | 4종 템플릿 역할 분리 및 Segment 우선순위 규칙 |
| 템플릿 목차 | `skills/ppt-master/templates/README.md` | `:1-56` | `templates/` 하위 10개 폴더 역할 정의 |
| Style 예시 | `skills/ppt-master/templates/styles/consulting-decision/templates/design_spec.md` | `:1-77` | `style` 스펙 7개 절 구성과 실제 지침 내용 |
| 설치 스크립트 | `skills/ppt-master/scripts/apply_template.py` | `:1-19`, `:51-60` | 프로젝트 폴더로 spec·SVG·에셋 복사 및 `template_install.json` 기록 |
| 설치 단계 | `skills/ppt-master/workflows/stages/apply-template-workspace.md` | §2 `:37-42`, §4 `:56-75`, §5 `:87-96` | `apply_template.py` 설치 규약 및 Layout > Deck 구조 소유권 |
| Stage 2 / Lock | `skills/ppt-master/references/strategist-template.md` | §3 `:63-77` | `flat` vs `structured` 분기, `pptx_masters`/`pptx_layouts`/`page_layouts` 기록 |
| SVG 작성 규칙 | `skills/ppt-master/references/executor-structured.md` | §1 `:23`, §1.2 `:50-80` | 프로토타입 기반 재색칠 및 `data-pptx-*` 슬롯 계약 유지 |
| Layout 예시 | `skills/ppt-master/templates/layouts/presentation_core/templates/design_spec.md` | 전체 (`:1-103`) | 브랜드 중립 20페이지 Layout 스펙 예시 |
| 프로토타입 예시 | `skills/ppt-master/templates/layouts/presentation_core/templates/02_title_content.svg` | 전체 (`:1-23`) | `data-pptx-master`, `data-pptx-layout`, `data-pptx-placeholder` 구조 |
| Brand 예시 | `skills/ppt-master/templates/brands/anthropic/templates/design_spec.md` | 전체 (`:1-70`) | SVG 로스터 없는 Identity 전용 스펙 예시 |
| PPTX 컴파일 분기 | `skills/ppt-master/scripts/svg_to_pptx/pptx_package/builder.py` | `_prepare_flat_structure` (`:8382-8394`), `_apply_explicit_layout_structure` (`:8396-8451`) | `flat` vs `structured` 변환 분기 |

---

## 4. 검증 과정 및 실행 결과

- **수행한 작업**: 위 근거 문서와 `builder.py` 해당 줄, `02_title_content.svg` 원문을 직접 읽어 대조했다(별도 스크립트 실행 없음).
- **판단 근거**: `docs/templates-architecture.md`와 `strategist-template.md`·`executor-structured.md`의 선언이 `02_title_content.svg`의 실제 `data-pptx-*` 속성 및 `builder.py`의 `flat` / `structured` 분기 호출과 일치한다.

---

## 5. 남은 질문 및 추가 조사 사항

- [ ] `apply_template.py`의 파일 매핑·충돌 거부·롤백 내부 구현 (`미확인`)
- [ ] `builder.py`의 `_apply_explicit_layout_structure` 및 `_prepare_flat_structure` 내부 구현 상세 (`미확인`)
