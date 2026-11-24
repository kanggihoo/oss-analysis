---
sha: "1b375941783ff0b1503b91afa079cdf59a966523"
created: 2026-11-24
updated: 2026-11-24
sources:
  - skills/stack-diagram/assets/template.html
  - skills/stack-diagram/scripts/build.py
  - skills/stack-diagram/scripts/render_png.py
depends: []
status: ready
---

# C2. HTML 템플릿 규약

> 초안 HTML(`template.html` 기반), 빌드기(`build.py`), PNG 캡처기(`render_png.py`)가 공유하는 토큰·선택자·다크 테마·캔버스 크기 동기화 계약이다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. 초안 HTML은 `:root`와 `[data-theme="dark"]` CSS 커스텀 프로퍼티, `%%FONT_*%%`·`%%ICON_*%%` 플레이스홀더, `.canvas`·`svg.edges` 구조를 갖는다.
2. `build.py`가 플레이스홀더를 base64 data URI로 치환하고 미해결 `%%...%%` 토큰이 없는지 검사한다.
3. `render_png.py`가 `.canvas` 크기와 `data-theme` 속성을 이용해 라이트·다크 PNG를 캡처한다.

### 1.2 범위·통합 지점
- 제공: 토큰 문법, DOM/CSS 선택자 규약, 다크 테마 전환 규약, 캔버스 크기 3중 동기화 규칙.
- 제외: 구체적 좌표 배치 수치(행 4), 토큰 치환 실행 로직(행 5), Playwright 캡처 실행(제외된 행 6).
- 외부 의존·선행 계약: 없음.
- 소유 상태·부작용: 없음(정적 구조 계약).

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| 폰트 토큰 | `%%FONT_DISPLAY%%`, `%%FONT_JBM%%` | `@font-face`의 `data:font/woff2;base64,%%...%%` 위치에 치환됨 |
| 아이콘 토큰 | `%%ICON_<name>%%` | `<img src="%%ICON_<name>%%">` 위치에 `data:<mime>;base64,...`로 치환됨. `<name>`은 `[A-Za-z0-9_-]+` |
| 캔버스 크기 동기화 | CSS `.canvas` `width`/`height`, `<svg class="edges">` CSS `width`/`height`, `viewBox="0 0 W H"` | 세 값이 모두 동일해야 함(기본 `1000` × `540`) |
| 다크 테마 속성 | `html[data-theme="dark"]` | 루트 `<html>`에 설정 시 `:root` 토큰을 다크 팔레트로 덮어쓰고 `.lt`/`.dk` 이미지 가시성을 전환 |
| 캡처 대상 선택자 | `.scroller`, `.canvas` | `.scroller`가 가로 스크롤·외곽 테두리·라운드를 담당하고 `.canvas`가 다이어그램 좌표 영역 |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 토큰 형식과 미해결 검사 | `%%[A-Za-z0-9_-]+%%` 패턴에 맞는 토큰이 빌드 후 하나라도 남으면 빌드가 실패해야 한다 | 코드 확인 |
| R-02 | 캔버스 크기 변경 | `.canvas`, `svg.edges`의 CSS 크기와 `svg.edges`의 `viewBox` 3곳이 모두 같은 `W`, `H`를 가져야 한다 | 코드 확인 |
| R-03 | 다크 테마 전환과 로고 보존 | `data-theme="dark"`가 설정돼도 `.tile` 배경은 `#fff`를 유지( `.tile.dark` 제외)하고, `.g-label`/`.tile` 내 `img.lt`는 숨기고 `img.dk`를 표시한다 | 코드 확인 |
| R-04 | 다크 테마 백업 플레이트 | 다크 변형이 없는 검은 계열 그룹 라벨 로고에 `img.plate` 클래스를 주면 다크 테마에서 흰색 배경(`#fff`, `18x18px`, `padding:2px`)이 적용된다 | 코드 확인 |
| R-05 | 화살촉 색상 상속 | `#ar`과 `#open` SVG `<marker>`는 `context-stroke`를 사용해 선(`path.e`, `path.n`, `path.aws`)의 색상을 양 테마에서 자동 상속한다 | 코드 확인 |

- 불변식: 모든 색상과 폰트는 `:root` / `[data-theme="dark"]` CSS 변수로만 제어한다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/stack-diagram/assets/template.html:10-66` `:root`, `[data-theme="dark"]`, `@font-face` | 라이트/다크 CSS 변수, 폰트 토큰 위치 | R-03 |
| C-02 | `skills/stack-diagram/assets/template.html:83-89,148,202` `.scroller`, `.canvas`, `svg.edges` | 캔버스·SVG 3곳 크기 동기화 | R-02 |
| C-03 | `skills/stack-diagram/assets/template.html:100-103,131-139` `.lt`/`.dk`, `.plate`, `.tile` | 다크 테마 이미지 전환 및 타일 배경 규칙 | R-03, R-04 |
| C-04 | `skills/stack-diagram/assets/template.html:203-212` `<defs>` `#ar`, `#open` | `context-stroke` 기반 화살촉 마커 정의 | R-05 |
| C-05 | `skills/stack-diagram/scripts/build.py:43-46` `main` | 미해결 토큰 정규식(`%%[A-Za-z0-9_-]+%%`) | R-01 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 초안 HTML에 오타 토큰 `%%ICON_missing%%` 잔존 후 `build.py` 실행 | `unresolved tokens: %%ICON_missing%%` 메시지와 함께 종료 코드 1 |
| T-02 | R-03 | built HTML의 `<html>`에 `data-theme="dark"` 추가 | `.canvas` 배경은 어두운 색으로 바뀌고 기본 `.tile` 배경은 `#fff` 유지, `img.dk` 표시 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@1b37594 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `C-05` (`build.py:43-46`) | `build.py` 전체 직접 열람 |
| R-02 | `C-02` (`template.html:84-85,148,202`) | `template.html` 주석 및 CSS·HTML 직접 열람 |
| R-03 | `C-01`, `C-03` (`template.html:40-62,100-102,131-137`) | `template.html` 직접 열람 |
| R-04 | `C-03` (`template.html:98-103`) | `template.html` 직접 열람 |
| R-05 | `C-04` (`template.html:203-212`) | `template.html` 직접 열람 |
| T-01~T-02 | `C-01`~`C-05` | 코드·마크업 정적 확인 (미실행) |

### 2.4 검토 기록
- 방식: 메인 점검 (사용자 요청에 따라 독립 검토 서브에이전트 미실행)
- 대조한 R-ID: R-01, R-02, R-03 (모두 일치)
- 대조하지 않은 R-ID: R-04, R-05
- 재구현: 미수행
