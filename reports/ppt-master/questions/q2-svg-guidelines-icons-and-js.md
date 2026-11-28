---
sha: "3af3e8ef774c4d67ee57e1306d9256d08c9ee1bf"
created: 2026-11-26
updated: 2026-11-26
sources:
  - skills/ppt-master/references/executor-structured.md
  - skills/ppt-master/references/shared-standards-core.md
  - skills/ppt-master/references/semantic-svg.md
  - skills/ppt-master/references/pptx-structure-interface.md
  - skills/ppt-master/references/native-data-interface.md
  - skills/ppt-master/references/native-shape-authoring.md
  - skills/ppt-master/references/svg-image-embedding.md
  - skills/ppt-master/scripts/docs/svg-contract.md
  - skills/ppt-master/templates/icons/README.md
  - skills/ppt-master/scripts/svg_finalize/embed_icons.py
  - skills/ppt-master/scripts/svg_to_pptx/use_expander.py
  - skills/ppt-master/scripts/svg_to_pptx/drawingml/utils.py
---

# [Q2] SVG 작성 지침 위치, 아이콘 연동, JS 사용 범위

- **상위 개요**: [overview.md](../overview.md)
- **검증 수준**: `코드 확인(문서 선언)` · `코드 확인` (항목별 표기)

---

## 1. 질문 및 결론

- **질문**:
  1. SVG 틀은 언제 프로젝트에 들어가며, AI는 색·글자만 바꾸면 되는가?
  2. AI가 `svg_to_pptx.py`와 호환되는 SVG를 쓰기 위해 따르는 지침은 어디에 적혀 있는가?
  3. Lucide 같은 외부 아이콘 SVG를 쉽게 연동할 수 있는가?
  4. 레포 안에 JS 모듈을 사용하는 곳이 있는가?
- **핵심 결론**:
  1. SVG 틀은 `init` 시점이 아니라 **Stage 1 확정 직후** `apply_template.py`가 `<project>/templates/`로 복사하며, `mirror` 모드만 글자를 교체하고 일반 `layout` 모드는 슬롯 내부 배치·색·폰트까지 다시 잡는다(`코드 확인(문서 선언)`).
  2. AI용 SVG 작성 지침은 `skills/ppt-master/references/` 아래 문서 묶음에 있다(`코드 확인(문서 선언)`).
  3. 아이콘은 이미 **12,027개**가 번들되어 있고, Lucide 등 외부 SVG도 `<project>/icons/<lib>/<name>.svg`에 두고 `<use data-icon="<lib>/<name>"/>`로 바로 연동할 수 있다(`코드 확인`).
  4. 레포에 Node.js/JS 생성 모듈은 없고, `.js` 파일은 로컬 웹 UI 3개의 브라우저 스크립트뿐이다(`코드 확인`).

---

## 2. 동작 설명 및 관련 그림

### 2.1 SVG 틀 복사 시점과 수정 범위

- **선택·복사 시점**: `project_manager.py init`(Step 2)은 빈 프로젝트 디렉터리만 만든다. SVG 틀은 Stage 1 화면에서 `Use templates`를 고르고 `layout` 또는 `deck`을 선택해 **확정한 직후** `apply_template.py`가 `<project>/templates/`로 복사한다([q1-template-and-layout-role.md](./q1-template-and-layout-role.md) 2.3절).
- **수정 범위 (`mirror` vs 일반 `layout`)**:
  - **`mirror` 모드**: 보이는 텍스트(`<text>`/`<tspan>`)만 교체하고 위치·색·폰트·노드 구조는 건드리지 않는다(`executor-structured.md:27-38`, `코드 확인(문서 선언)`).
  - **일반 `layout` 모드**: 마스터·레이아웃 고정 요소(`data-pptx-layer="master|layout"`)와 슬롯 경계(`data-pptx-bounds`)는 유지하되, 색·폰트(`font-size` 포함)는 현재 `spec_lock.md`에 맞게 다시 칠하고 슬롯 내부 줄바꿈·카드·차트·이미지는 내용에 맞춰 새로 배치한다(`executor-structured.md:23-26`, `코드 확인(문서 선언)`).

### 2.2 AI용 SVG 작성 지침 위치

AI(Executor)가 SVG를 작성할 때 읽는 규칙은 `skills/ppt-master/references/` 아래 역할별로 나뉘어 있다(`코드 확인(문서 선언)`, 요약 계약은 [svg-authoring-and-quality.md](../capabilities/svg-authoring-and-quality.md) 1.3절 참조).

| 지침 파일 | 다루는 내용 |
|---|---|
| `references/shared-standards-core.md` | XML 규칙, 금지 태그(`<style>`, `class`, `<foreignObject>`, `<script>` 등), 단위 없는 `viewBox` 좌표, `<text>`+`<tspan>` 줄바꿈, `<g id data-pptx-bounds>` 그룹핑 |
| `references/executor-base.md` | Executor 기본 작업 절차와 텍스트/여백 배치 규칙 |
| `references/executor-structured.md` | `layout`/`deck` 템플릿 사용 시 프로토타입 기반 작성·재색칠 규칙 |
| `references/semantic-svg.md` | `flat`(`data-pptx-page-role`) vs `structured`(`data-pptx-master/-layout`, `data-pptx-layer`, `data-pptx-placeholder`) 마커 규약 |
| `references/pptx-structure-interface.md` | Master/Layout/Slot 메타데이터 세부 계약 |
| `references/native-data-interface.md` | PowerPoint 네이티브 차트·표 변환용 `data-pptx-native-authority` 등 마커 규약 |
| `references/native-shape-authoring.md` | `preset_shape_svg.py`로 네이티브 프리셋 도형 조각 삽입 규약 |
| `references/svg-image-embedding.md` | `<image href="../images/...">` 상대 경로 및 `<clipPath>` 규약 |
| `scripts/docs/svg-contract.md` | 위 규칙을 검증기(`svg_quality_checker.py`) 기준으로 정리한 기술 명세 |

### 2.3 아이콘 연동 방식 (번들 + 외부 SVG)

- **번들 라이브러리(12,027개)**: `templates/icons/`에 5종(`tabler-outline` 5,138, `simple-icons` 3,675, `phosphor-duotone` 1,518, `tabler-filled` 1,055, `chunk-filled` 641)이 이미 포함되어 있으며, `icon_sync.py`가 선택한 아이콘을 `<project>/icons/<lib>/`로 복사한다(`templates/icons/README.md:3-21`, `코드 확인`).
- **외부 SVG(Lucide 등) 연동**: 별도 JS 모듈 없이 원하는 `.svg` 파일을 `<project>/icons/<lib>/<name>.svg`(예: `icons/lucide/rocket.svg`)에 두고 SVG 본문에 아래처럼 쓰면 된다(`templates/icons/README.md:21-31`, `embed_icons.py:7-22`, `코드 확인`):
  ```xml
  <use data-icon="lucide/rocket" x="100" y="200" width="48" height="48" fill="#0076A8"/>
  ```
  - 단색 아이콘은 `<use>`의 `fill`로 색이 덮어씌워지고, 다색 SVG는 원본 루트 `<svg>`에 `data-icon-style="preserve-color"`를 붙이면 원래 색을 유지한다(`templates/icons/README.md:21`).
  - 이후 `embed_icons.py`가 `<use data-icon=...>`를 `<g transform="translate(...) scale(...)">` 인라인 SVG로 펼치고, `svg_to_pptx`가 DrawingML로 변환한다(`embed_icons.py:18-21`, `코드 확인`).
- **외부 `.svg` 임베딩 동작과 제약 3가지** (`use_expander.py:490-550`, `drawingml/utils.py:995`, `templates/icons/README.md:21`, `코드 확인`):
  - `svg_to_pptx` 변환 시 `expand_use_data_icons`가 `<project>/icons/<lib>/<name>.svg`의 도형 요소를 읽어 `<g transform="translate(...) scale(...)">`로 인라인 확장한 뒤 DrawingML 도형으로 변환한다.
  1. **다색 유지 조건**: 외부 SVG의 루트 `<svg>`에 `data-icon-style="preserve-color"`가 없으면 `<use>`의 `fill`(기본 `#000000`)로 단색 덮어쓰기된다.
  2. **확장 후 C3 재검증**: 인라인 확장된 결과도 C3 문법 검증을 다시 거치므로(`drawingml/utils.py:995`), 외부 SVG 안에 `<style>`·`<foreignObject>`·`mask`·그룹 `clip-path`가 있으면 변환이 실패할 수 있다.
  3. **`viewBox` 비율 일치**: `<use>`의 `width`/`height` 비율을 외부 SVG의 `viewBox` 종횡비와 맞춰야 비균등 스케일 거부를 피한다.

### 2.4 Python 기반 구조와 레포 내 JS 사용 범위

- **레포 내 JS 사용 범위**: `git -C repos/ppt-master ls-files '*.js' '*.ts' '*package.json'` 실행 결과 `package.json`과 `.ts` 파일은 없고, `.js` 파일은 로컬 웹 서버 3개의 브라우저 UI 스크립트뿐이다(`코드 확인`):
  - `skills/ppt-master/scripts/confirm_ui/static/app.js`
  - `skills/ppt-master/scripts/spec_review/static/app.js`
  - `skills/ppt-master/scripts/svg_editor/static/app.js`
- **런타임 구조**: SVG 생성은 AI(LLM)가 텍스트로 직접 수행하고, 검증·아이콘 임베드·PPTX 변환·로컬 UI 서버 백엔드는 모두 Python으로만 동작한다.

---

## 3. 코드 근거 (Source Evidence)

| 구분 | 파일 경로 | 식별자 / 절 | 설명 |
|---|---|---|---|
| SVG 표준 | `skills/ppt-master/references/shared-standards-core.md` | §1.0, §2.1, §4.1~4.3 | 허용/금지 SVG 문법, 단위, 텍스트, 그룹핑 규칙 |
| 구조 마커 | `skills/ppt-master/references/semantic-svg.md` | §1~§4 | `flat` vs `structured` 마커 규약 |
| 템플릿 작성 | `skills/ppt-master/references/executor-structured.md` | §1 `:23-38` | `mirror` vs 일반 `layout` 수정 범위 |
| 아이콘 규약 | `skills/ppt-master/templates/icons/README.md` | `:1-46` | 5종 번들 수량, `<project>/icons/<lib>/` 커스텀 SVG 연동 규칙 |
| 아이콘 임베드 | `skills/ppt-master/scripts/svg_finalize/embed_icons.py` | `:1-41` | `<use data-icon="...">` 치환 문법과 네임스페이스 |
| SVG 확장 | `skills/ppt-master/scripts/svg_to_pptx/use_expander.py` | `expand_use_data_icons` (`:490-550`) | 외부 `.svg`를 `<g>`로 인라인 확장 |
| 확장 후 검증 | `skills/ppt-master/scripts/svg_to_pptx/drawingml/utils.py` | `:995` | `data-icon` 확장 후 C3 재검증 |

---

## 4. 검증 과정 및 실행 결과

- **수행한 명령**:
  ```bash
  ls -la repos/ppt-master/skills/ppt-master/templates/icons/
  git -C repos/ppt-master ls-files '*.js' '*.ts' '*package.json'
  ```
- **실행 결과**:
  ```text
  skills/ppt-master/scripts/confirm_ui/static/app.js
  skills/ppt-master/scripts/spec_review/static/app.js
  skills/ppt-master/scripts/svg_editor/static/app.js
  ```
- **판단 근거**: `git ls-files` 검색 범위(`repos/ppt-master` 추적 파일 전체)에서 `package.json`과 `.ts`는 0건이고 `.js`는 위 3개 브라우저 정적 파일뿐이다. 놓쳤을 가능성: gitignore된 로컬 빌드 산출물(있더라도 배포 패키지에 포함되지 않음).

---

## 5. 남은 질문 및 추가 조사 사항

- [ ] `embed_icons.py`의 `<use>` → `<g>` 변환 및 `stroke-width` 치환 구현 본문 (`미확인`)
