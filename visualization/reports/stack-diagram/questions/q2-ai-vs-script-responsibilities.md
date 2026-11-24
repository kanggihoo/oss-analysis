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
  - skills/stack-diagram/scripts/render_png.py
  - skills/stack-diagram/scripts/share.py
---

# Q2. 배치·화살표 규칙의 실체와 워크플로우 내 AI vs 스크립트 책임 범위

> **결론**: 배치 규칙과 화살표 규칙은 코드가 아니라 **`references/geometry.md` 문서와 `template.html` CSS/주석으로만 존재**합니다(`코드 확인`). 전체 7단계 워크플로우에서 **설계·좌표 계산·시각적 겹침 검증·TSX 변환·사용자 동의 확인은 모두 AI(에이전트)**가 맡고, **스크립트는 파일 다운로드·base64 치환·브라우저 캡처·API 업로드라는 기계적 I/O만** 수행합니다(`코드 확인`).

---

## 1. 배치 규칙과 화살표 규칙은 무엇인가?

`geometry.md`가 정하는 핵심 규칙은 "노드 1개를 `132×100px` 상자로 취급하고, 화살표가 글자 영역을 피하도록 앵커 좌표를 고정 수식으로 계산한다"는 것입니다([layout-template](../capabilities/layout-template.md) 참고).

### 배치 규칙 (`geometry.md:5-25`, `코드 확인`)
- **노드 상자**: `left = centerX - 66`, 너비 `132px`, 높이 약 `100px`(상단 `60×60` 타일 + `topY+68` 이름 + `topY+86` 역할).
- **노드 간격**: 같은 행 중심(`centerX`) 간격 `≥140px`, 연속 행 타일 상단(`topY`) 간격 `140px`(행 사이 약 `40px` 여백).
- **그룹 여백**: 좌우 `leftmost centerX - 90` ~ `rightmost centerX + 90`(상자 밖 `24px`), 상단 `first topY - 60`(라벨 공간), 하단 `≥ last topY + 150`. 중첩 그룹은 부모 대비 좌우·하단 `≥24px`, 상단 `≥48px` 안쪽.

### 화살표 규칙 (`geometry.md:26-54`, `코드 확인`)
- **수평 엣지(같은 행)**: 타일 중간 높이 `y = topY + 30`, 양쪽 타일 측면(`centerX ± 30`)에서 `4~6px` 띄워 연결.
- **수직 엣지(위아래)**: 위 노드의 **상자 바닥(`topY + 100`)**에서 아래 노드의 타일 상단(`topY - 4`)으로 연결해 이름·역할 글자를 관통하지 않게 함.
- **꺾인(elbow) 엣지**: 수직 구간은 노드 상자(`centerX ± 66`)가 없는 x-통로로, 수평 구간은 행 사이 빈 띠(`topY_lower - 40 .. topY_lower - 10`)로 통과.
- **CSS 이중 방어** (`template.html:143-155`): 엣지 라벨에는 `paint-order: stroke` paper halo를, 노드 글자에는 `<span>` 반투명 `--color-veil` 배경을 두어 선이 겹쳐도 읽히게 함.

---

## 2. 전체 워크플로우에서 AI vs 스크립트 책임 범위

| 단계 | AI (코딩 에이전트)가 하는 일 | 스크립트(코드)가 하는 일 | 근거 (`코드 확인`) |
|---|---|---|---|
| **1. 내용 설계** | 기술 목록 → 노드·그룹·3종 엣지(주 흐름/내부/dev·deploy) 결정 | 없음 (검증 코드 없음) | `SKILL.md:28-39` |
| **2. 로고 수집** | `spec` 인자 작성, `white_fill` 오탐 여부를 SVG로 직접 보고 `tile dark` 결정, 미발견 공식 URL 탐색 | `fetch_icons.py`: 출처 순회 다운로드, `white_fill` 휴리스틱 표시, `manifest.json` 저장 | `SKILL.md:41-75`, `fetch_icons.py:521-586` |
| **3. 좌표·배치** | `geometry.md` 수식으로 모든 노드·그룹·SVG `<path>`·라벨 좌표를 계산해 `template.html` 사본에 기입 | 없음 (자동 레이아웃 엔진 없음) | `SKILL.md:77-80`, `geometry.md:1-67` |
| **4. HTML 빌드** | 초안 HTML 작성(재편집 시 `sed`로 base64 축약) | `build.py`: 폰트·아이콘 base64 치환, 미해결 `%%...%%` 토큰 검사 후 실패 처리 | `SKILL.md:81-95`, `build.py:21-49` |
| **5. 품질 검증** | PNG를 열어 5가지 체크리스트(화살표-글자 겹침, halo, 흰 로고, 그룹 여백, 잘림)를 눈으로 판단하고 좌표 수정 | `render_png.py`: Playwright Chromium 실행, 라운드 제거 CSS 주입, 라이트·다크 PNG 저장 | `SKILL.md:97-114`, `render_png.py:27-96` |
| **6. 형식 전달** | HTML/PNG 외에 TSX 직접 변환(`references/tsx.md`), `manifest.json` 보고 footer 출처 표기 | 없음 (TSX 변환 스크립트 없음) | `SKILL.md:116-126` |
| **7. 갤러리 공유** | 민감정보(호스트명·IP 등) 점검, 사용자 명시적 동의 2회 확인, `--stack` 인자 구성 | `share.py`: PNG 크기·해상도 검사, PoW 풀이, `POST /api/stacks`, delete key 저장 | `SKILL.md:127-151`, `share.py:78-220` |

### 책임 경계의 핵심
- 스크립트가 막아 주는 것은 **구문·형식 오류**(미해결 토큰, 존재하지 않는 아이콘, PNG 1MB 초과)뿐입니다.
- **레이아웃 품질과 도메인 판단**(노드 배치, 화살표 겹침 회피, 흰 로고 판별, 사용자 동의)은 모두 `SKILL.md`와 `geometry.md` 지시문을 읽은 **에이전트의 몫**입니다.
