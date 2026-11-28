---
sha: "3af3e8ef774c4d67ee57e1306d9256d08c9ee1bf"
created: 2026-11-26
updated: 2026-11-26
sources:
  - skills/ppt-master/workflows/profiles/image-to-pptx.md
  - skills/ppt-master/templates/brands/brands_index.json
  - skills/ppt-master/templates/styles/styles_index.json
  - skills/ppt-master/references/image-palettes/_index.md
---

# [Q4] 외부 레퍼런스 이미지 처리와 색상 팔레트·미리보기 위치

- **상위 개요**: [overview.md](../overview.md)
- **검증 수준**: `코드 확인(문서 선언)` · `코드 확인` (항목별 표기)

---

## 1. 질문 및 결론

- **질문**:
  1. 핀터레스트 같은 외부 레퍼런스 이미지를 주면, SVG로 변환하기 복잡한 경우 그냥 배경 이미지로 통째로 깔아 버리는가?
  2. 미리 정해져 있는 디자인·색상 팔레트 프리셋의 위치와 미리보기 방법은 무엇인가?
- **핵심 결론**:
  1. 레퍼런스 이미지를 통째로 배경에 깔지 않고 요청 의도에 따라 3가지로 분기한다(`image-to-pptx.md:9-28`, `코드 확인(문서 선언)`). 영감용이면 일반 생성에서 참고만 하고, 이미지 복원(`Image to PPTX`)이면 OCR 텍스트 분리 + 글자 제거 배경(`base`) + 독립 이미지 레이어(`image_layer`) + 네이티브 도형으로 분해한다.
  2. 현재 실사용 색상 팔레트는 `templates/brands/`(21종, HEX 표 기반), 표현 방식은 `templates/styles/`(14종), AI 이미지 렌더링 스타일은 `references/ai-image-comparison/rendering/`(19종, `.webp` 미리보기 있음)에 있다. `references/image-palettes/`(14종, `.webp` 있음)는 현재 버전에서 폐기된 레거시 아카이브다(`코드 확인`).

---

## 2. 동작 설명 및 관련 그림

### 2.1 외부 레퍼런스 이미지 처리 3경로

`workflows/profiles/image-to-pptx.md`에 따르면, 사용자가 외부 이미지를 입력으로 주었을 때 무조건 배경에 깔지 않고 요청 목적에 따라 3갈래로 분기한다(`image-to-pptx.md:9-28`, `코드 확인(문서 선언)`):

1. **영감·무드보드 용도**: 새 발표를 위한 분위기 참고용이면 일반 생성 경로(`generate-pptx.md`)를 타며, 이미지를 배경으로 깔지 않고 참고해 새로 디자인한다(`:9, 25`).
2. **이미지 그대로 편집 가능한 PPTX로 복원 (`Image to PPTX` profile)**:
   - 텍스트는 `image_ocr.py`로 추출해 PowerPoint 편집 가능 텍스트(`native_text`)로 올리고, 이미지에 텍스트를 남기지 않는다(`:61, 90`).
   - 글자·전경 개체가 제거된 깨끗한 배경(`base`) + 분리된 피사체/사진 레이어(`subject-*` / `image_layer`) + 단순 기하 도형(`native_shape`) + 데이터 차트/표(`native_chart`/`native_table`)로 층을 나눠 재조립한다(`:59-78`).
3. **재사용 템플릿으로 추출 (`Create Template`)**: 레퍼런스 이미지나 덱을 반복 사용할 템플릿으로 만들고 싶다면 `create-template.md` 경로로 보낸다(`:26`).

### 2.2 디자인·색상 팔레트 프리셋 위치와 미리보기

| 구분 | 경로 | 개수 | 미리보기 형태 | 비고 |
|---|---|---|---|---|
| 브랜드 색상·타이포 | `skills/ppt-master/templates/brands/` (`brands_index.json`) | 21 | `primary_color` HEX + 각 `design_spec.md` §II 표 | 현재 실사용 팔레트 (`코드 확인`) |
| 전달·표현 스타일 | `skills/ppt-master/templates/styles/` (`styles_index.json`) | 14 | 요약문·키워드 + 각 `design_spec.md` §V | 색상은 폴백 제안치 (`코드 확인`) |
| AI 이미지 렌더링 스타일 | `skills/ppt-master/references/ai-image-comparison/rendering/` | 19 | `.webp` 비교 이미지 (`3d-isometric.webp`, `glassmorphism.webp` 등) | AI 이미지 화풍 미리보기 (`코드 확인`) |
| 이미지 색상 팔레트 (레거시) | `skills/ppt-master/references/image-palettes/` + `ai-image-comparison/palette/` | 14 | `.webp` 비교 이미지 (`cool-corporate.webp`, `tech-neon.webp` 등) | **폐기됨** (`image-palettes/_index.md:7`, 현재 생성에서 사용 금지) |

---

## 3. 코드 근거 (Source Evidence)

| 구분 | 파일 경로 | 식별자 / 줄 범위 | 설명 |
|---|---|---|---|
| 이미지 복원 규칙 | `skills/ppt-master/workflows/profiles/image-to-pptx.md` | `:9-28`, `:59-78`, `:90` | 영감 vs `Image to PPTX` vs `Create Template` 분기 및 레이어 분해 규칙 |
| 브랜드 인덱스 | `skills/ppt-master/templates/brands/brands_index.json` | `:1-86` | 21종 브랜드 요약과 `primary_color` HEX |
| 스타일 인덱스 | `skills/ppt-master/templates/styles/styles_index.json` | `:1-142` | 14종 스타일 요약과 키워드 |
| 레거시 팔레트 안내 | `skills/ppt-master/references/image-palettes/_index.md` | `:1-36` | `image_palette` 폐기 및 `spec_lock.md colors` 사용 규칙 |

---

## 4. 검증 과정 및 실행 결과

- **수행한 작업**: `image-to-pptx.md`, `brands_index.json`, `styles_index.json`, `image-palettes/_index.md`를 직접 읽고, `references/ai-image-comparison/rendering/` 디렉터리의 `.webp` 파일 목록을 확인했다.
- **판단 근거**: `image-palettes/_index.md:7`에서 `image_palette` 프리셋이 폐기되었음을 확인했고, 현재 실사용 색상 프리셋은 `brands_index.json`(21종)과 `styles_index.json`(14종)임을 확인했다.

---

## 5. 남은 질문 및 추가 조사 사항

- [ ] `image_ocr.py`의 텍스트 블록 추출 및 `base` 배경 복원(`image_gen.py --reference-image`) 실제 실행 동작 (`미확인`)
