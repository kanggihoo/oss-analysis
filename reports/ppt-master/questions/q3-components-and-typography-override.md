---
sha: "3af3e8ef774c4d67ee57e1306d9256d08c9ee1bf"
created: 2026-11-26
updated: 2026-11-26
sources:
  - skills/ppt-master/templates/icons/README.md
  - skills/ppt-master/scripts/preset_shape_svg.py
  - skills/ppt-master/scripts/shape_boolean_svg.py
  - skills/ppt-master/scripts/svg_to_pptx/drawingml/theme_fonts.py
  - skills/ppt-master/scripts/svg_to_pptx/drawingml/elements.py
  - skills/ppt-master/scripts/icon_sync.py
---

# [Q3] 번들 아이콘 위치, UI 컴포넌트화, 폰트·크기 일괄 변경

- **상위 개요**: [overview.md](../overview.md)
- **검증 수준**: `코드 확인` · `추론` (항목별 표기)

---

## 1. 질문 및 결론

- **질문**:
  1. 번들 아이콘 12,027개는 어디에 있는가?
  2. 카드·그림자·3D/2.5D 등 UI 컴포넌트를 shadcn처럼 불러와 재사용할 수 있는가?
  3. `spec_lock.md`나 PowerPoint 마스터로 폰트·크기를 일괄 변경할 수 있는가?
- **핵심 결론**:
  1. 번들 아이콘은 `skills/ppt-master/templates/icons/` 아래 5개 폴더에 순수 `.svg` 파일로 들어 있다(`코드 확인`).
  2. 프리셋 도형(`preset_shape_svg.py`)과 불리언 연산(`shape_boolean_svg.py`) 도구는 있지만, shadcn처럼 파라미터화된 UI 컴포넌트(카드·배지 등) 시스템은 없다(`코드 확인`). 다만 C3 규격 SVG `<g>` 조각을 출력하는 별도 생성기를 붙이는 방식은 가능하다(`추론`).
  3. `spec_lock.md`를 고쳐도 이미 만든 `svg_output/*.svg`에 자동 반영되지 않는다. `.pptx` 변환 후에는 **글꼴(`font-family`)**은 테마 토큰(`+mj`/`+mn`)으로 매핑되어 PowerPoint 테마 글꼴 일괄 변경이 되지만, **글자 크기(`font-size`)**는 모든 텍스트 run에 `<a:rPr sz="..."/>`가 직접 기록되므로 마스터 `txStyles`를 바꿔도 기존 슬라이드 텍스트 크기는 일괄 변경되지 않는다(`코드 확인`).

---

## 2. 동작 설명 및 관련 그림

### 2.1 번들 아이콘 물리 경로

`skills/ppt-master/templates/icons/` 아래 5개 라이브러리 폴더에 `.svg` 파일 12,027개가 저장되어 있다(`templates/icons/README.md:3-11`, `코드 확인`):
- `tabler-outline/` (5,138개)
- `simple-icons/` (3,675개)
- `phosphor-duotone/` (1,518개)
- `tabler-filled/` (1,055개)
- `chunk-filled/` (641개)

**AI의 아이콘 탐색·동기화 절차** (`templates/icons/README.md:33-43`, `scripts/icon_sync.py:68-89`, `코드 확인`):
1. 12,027개 전체 인덱스를 읽지 않고, 먼저 스타일 라이브러리 1개(`tabler-outline` 등)만 고정한다(실제 기업/제품 로고만 `simple-icons` 예외 허용).
2. 이름을 아는 아이콘은 바로 `icon_sync.py <project> <lib/name>...`로 복사하고, 불확실한 이름은 추상어(`idea`, `growth`)를 사물어(`bulb`, `trending-up`)로 바꾼 뒤 선택한 폴더 1곳에서만 `rg --files ".../tabler-outline" -g '*chart*.svg'`로 파일명을 검색한다.
3. `icon_sync.py`가 실제 파일 존재를 확인하고 `<project>/icons/<lib>/`로 복사한다(없는 이름이 있으면 non-zero 종료).

### 2.2 도형·컴포넌트 재사용 현황과 확장 가능성

- **현재 제공하는 도형 도구 (`코드 확인`)**:
  - `scripts/preset_shape_svg.py`: PowerPoint DrawingML 프리셋 도형(화살표, 둥근 사각형, 콜아웃 등)을 `<g data-pptx-authoring="preset">` SVG 조각으로 출력한다(`:1-24`).
  - `scripts/shape_boolean_svg.py`: 닫힌 도형이나 텍스트 외곽선을 합치기·빼기·교차(`intersect`, `subtract` 등)해 SVG `<path>` 조각으로 출력한다(`:1-25`).
  - 차트(`templates/charts/`)·표(`templates/tables/`) 샘플 SVG.
- **없는 것**: 카드·그림자 배지·KPI 박스처럼 스타일과 구조가 묶인 파라미터형 UI 컴포넌트 시스템(shadcn 방식)은 없다(`코드 확인`). 3D/2.5D 비주얼은 벡터 컴포넌트가 아니라 주로 `image_gen.py`로 생성한 래스터 이미지로 처리한다. 따라서 카드나 그림자 박스는 매 페이지 AI가 `<rect>`·`<filter>`·`<text>` 조합으로 직접 작성한다.
- **컴포넌트화 가능성 (`추론`)**: `svg_to_pptx`는 최종 `svg_output/*.svg`의 표준 XML과 C3 계약만 검사·변환하므로, C3 규격에 맞는 `<g>` 조각(단위 없는 좌표, 인라인 속성, `id`, `data-pptx-bounds`)을 출력하는 Python/JS 컴포넌트 생성기를 별도로 두고 AI가 그 출력을 조립하게 확장하는 것은 가능하다.

### 2.3 폰트·크기 일괄 변경 메커니즘

- **`spec_lock.md` 수정의 한계**: `spec_lock.md`는 AI가 SVG를 작성할 때 따르는 기준이자 품질 검사·PPTX 변환의 입력일 뿐, `spec_lock.md`를 수정한다고 이미 생성된 `svg_output/*.svg`의 `font-size`나 `font-family`가 자동 치환되지는 않는다.
- **글꼴(`font-family`) 일괄 변경 — 가능 (`코드 확인`)**:
  - `theme_fonts.py`의 `load_theme_font_spec`(`:190-207`)이 `spec_lock.md`의 `title_family`·`body_family`를 읽어 테마 폰트 기준을 만든다.
  - `theme_font_tokens`(`:292-314`)가 텍스트 글꼴을 `+mj-lt`/`+mj-ea`/`+mj-cs`(제목) 또는 `+mn-lt`/`+mn-ea`/`+mn-cs`(본문) 토큰으로 치환하고, `elements.py`(`:3024-3058`)가 `<a:latin>`, `<a:ea>`, `<a:cs>`에 기록한다.
  - 따라서 `.pptx`를 연 뒤 PowerPoint의 **테마 글꼴**을 바꾸면 해당 토큰을 쓰는 텍스트가 일괄 변경된다.
- **글자 크기(`font-size`) 일괄 변경 — 기존 슬라이드 불가 (`코드 확인`)**:
  - `apply_master_text_style_spec`(`theme_fonts.py:410-475`)이 슬라이드 마스터의 `p:txStyles`에 `spec_lock.md`의 `title`·`body` 크기를 기록한다.
  - 그러나 `elements.py`(`:3052`)가 모든 개별 텍스트 run을 `<a:rPr lang="..." sz="{sz}" ...>` 형태로 출력하며 `sz` 값을 항상 직접 박는다.
  - PowerPoint XML 규격상 run에 `sz`가 명시되어 있으면 마스터 `txStyles`를 상속하지 않으므로, 마스터 크기를 바꿔도 이미 만들어진 슬라이드의 글자 크기는 함께 바뀌지 않는다(새 슬라이드·빈 개체 틀 기본값에만 영향).

- **글자 크기 일괄 변경을 위한 커스텀 방안 (`추론`)**:
  1. **PowerPoint 마스터 상속 (`elements.py:3052` 수정)**: `structured` 모드에서 Placeholder(`title`, `body`, `subtitle`) 안의 텍스트가 마스터 기본 크기와 같으면 `sz="{sz}"` 출력을 생략하면 PowerPoint 마스터에서 일괄 변경이 가능해진다. 단, 카드 내부·일반 도형·`flat` 모드 텍스트는 Placeholder가 아니므로 상속되지 않는다.
  2. **`spec_lock.md` 기반 SVG 전처리 스크립트 추가**: `<text>`에 역할 속성(`data-typo-role="title|subtitle|body"` 등)을 달고, `spec_lock.md` 변경 시 `svg_output/*.svg`의 `font-size`를 일괄 치환한 뒤 `svg_to_pptx.py`를 다시 돌리면 모든 텍스트에 일괄 적용된다. 단, SVG 좌표(`y`, `dy`, 박스 높이)가 고정되어 있으므로 크기를 크게 키우면 텍스트 넘침·겹침이 생길 수 있다.

---

## 3. 코드 근거 (Source Evidence)

| 구분 | 파일 경로 | 식별자 / 줄 범위 | 설명 |
|---|---|---|---|
| 아이콘 위치 | `skills/ppt-master/templates/icons/README.md` | `:3-11`, `:33-43` | 5개 번들 아이콘 라이브러리 경로·수량 및 `rg --files` 탐색 규칙 |
| 아이콘 동기화 | `skills/ppt-master/scripts/icon_sync.py` | `sync_icons` (`:68-89`) | `<project>/icons/<lib>/` 복사 및 누락 시 실패 처리 |
| 프리셋 도형 | `skills/ppt-master/scripts/preset_shape_svg.py` | `:1-24` | DrawingML 프리셋 SVG 조각 생성 CLI |
| 불리언 도형 | `skills/ppt-master/scripts/shape_boolean_svg.py` | `:1-25` | 도형 합·차·교차 SVG `<path>` 생성 CLI |
| 테마 폰트 매핑 | `skills/ppt-master/scripts/svg_to_pptx/drawingml/theme_fonts.py` | `load_theme_font_spec` (`:190-207`), `theme_font_tokens` (`:292-314`), `apply_master_text_style_spec` (`:410-475`) | `+mj`/`+mn` 토큰 치환 및 마스터 `txStyles` 기록 |
| 텍스트 run 출력 | `skills/ppt-master/scripts/svg_to_pptx/drawingml/elements.py` | `:3024-3058` | `<a:rPr sz="{sz}">` 및 `<a:latin/ea/cs>` 생성 |

---

## 4. 검증 과정 및 실행 결과

- **수행한 작업**: `grep -rn "master_text_style_spec\|sz=" scripts/svg_to_pptx/`로 호출 위치를 찾고, `theme_fonts.py`, `elements.py`, `preset_shape_svg.py`, `shape_boolean_svg.py` 해당 줄을 직접 읽어 확인했다.
- **판단 근거**: `elements.py:3052`가 `sz="{sz}"`를 무조건 출력하므로 PowerPoint 내 마스터 크기 일괄 상속이 동작하지 않으며, 글꼴만 `+mj`/`+mn` 토큰으로 테마 연동된다.

---

## 5. 남은 질문 및 추가 조사 사항

- [ ] SVG `font-size`를 `spec_lock.md` 기준으로 일괄 재계산/치환하는 별도 스크립트가 있는지 (`미확인`)
