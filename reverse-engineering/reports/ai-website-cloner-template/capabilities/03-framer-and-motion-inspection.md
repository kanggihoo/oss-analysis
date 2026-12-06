---
sha: "14085f8ba2a15b5e7f509c78dfc4017dbbfced6d"
created: 2026-12-06
updated: 2026-12-06
sources:
  - .agents/skills/clone-website/references/framer-and-motion.md
  - .agents/skills/clone-website/SKILL.md
  - .agents/skills/clone-website/references/inspection-guide.md
depends: 
  - ./02-change-driver-and-state-evidence.md
status: ready
---

# Framer·모션 검사

> Framer로 만든 페이지나 hover를 넘는 애니메이션이 있는 페이지에서, Framer 특유의 렌더 구조와 모션의 구동 방식을 가려 기록하고, 모션이 재현됐는지 검증하는 기준을 정한다.

> 이 스펙의 "동작"은 **스킬이 agent에게 시키는 내용**이다. 코드 확인 = 지시문이 기준 SHA의 해당 줄에 있다. agent가 실제로 그렇게 움직이는지는 실행하지 않아 확인하지 못했다(각 스펙 1.4 확인 한계).

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. 일반 관찰 중 Framer 생성 페이지, sticky 장면, reveal 애니메이션, animated media를 만나면 이 문서를 추가로 읽는다.
2. Framer 페이지는 보이는 변형만 읽고, hydration·입장 애니메이션이 끝나길 기다린 뒤 아래쪽까지 스크롤한다.
3. 이미지·폰트·SVG를 실제 바이트와 실제 weight로 확인한다.
4. 모션마다 구동 driver(Time, Scroll reveal, Continuous scroll, Click/hover, Pointer/canvas)와 증거를 기록한다.
5. 로컬 구현 후 초기·진행·정착 상태와 모션 중 컨트롤 동작을 확인한다.

### 1.2 범위·통합 지점 [필수]
- 제공: Framer 페이지 검사 규칙, 모션 driver 5종과 구현 방식 대응, 모션 검증 기준.
- 제외: 일반 폭·자산 규칙(→ [01](./01-layout-and-assets.md)), 일반 상태·요인 구분(→ [02](./02-change-driver-and-state-evidence.md)), 최종 비교 절차(→ [05](./05-compare-repair-and-completion.md)).
- 외부 의존·선행 계약: 02의 요인 구분(scroll/click/hover/time)과 측정 필드.
- 소유 상태·부작용: 없음.

### 1.3 인터페이스와 데이터 의미 [필수]
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| 호출 조건 | Framer 생성 페이지 또는 sticky 장면·reveal 애니메이션·animated media 포함 | 해당할 때만 읽는다 |
| 모션 기록 | {대상, driver(enum 5종), 증거, 구현 방식} | driver 표(C-03)에 맞춘다 |
| Lenis 단서 | html의 `lenis` class 또는 `window.lenis` | 있으면 옵션을 읽어 재현 |

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 읽는 조건 | Framer 생성 페이지, sticky 장면, reveal 애니메이션, animated media일 때 이 참고 문서를 읽는다. Framer는 게시 도구이고, 렌더된 디자인과 동작을 대상 프레임워크로 재현한다 | 코드 확인 (C-01) |
| R-02 | Framer가 desktop·mobile 변형을 둘 다 렌더할 때 | 모든 노드를 복사하지 않고 각 viewport에서 **보이는** 레이아웃·computed style을 읽는다. `data-framer-name`은 섹션을 가리키지만 생성된 class는 컴포넌트 구조가 아니다 | 코드 확인 (C-02) |
| R-03 | 입장 애니메이션이 있을 때 | hydration·입장 애니메이션을 기다리고 fold 아래까지 스크롤한다. 움직임이 중요하면 초기·드러난 위치를 모두 잡는다. 전체 페이지 스크린샷만으로는 화면 밖 reveal 콘텐츠가 안 보일 수 있다 | 코드 확인 (C-02) |
| R-04 | Framer 이미지 | `currentSrc`, 가장 큰 렌더 크기에 충분한 해상도, 관찰한 crop을 쓴다. CDN URL이 PNG 이름이어도 AVIF일 수 있으므로 바이트를 확인하고 실제 포맷을 로컬에 쓴다 | 코드 확인 (C-02) |
| R-05 | 폰트 선언 | @font-face를 선언하기 전에 각 폰트의 실제 weight·style을 확인한다. static medium 파일을 variable family처럼 선언하면 본문이 너무 굵어진다. 번들이 놓친 공개 폰트는 관찰된 URL에서 직접 받는다 | 코드 확인 (C-02) |
| R-06 | SVG | 내보낸 inline SVG는 독립 파일로 쓰려면 namespace와 참조 정의가 있어야 한다. inline에서만이 아니라 로컬 `<img>` URL로도 렌더되는지 확인한다 | 코드 확인 (C-02) |
| R-07 | 애니메이션 SVG | 조상 selector, 공유 symbol, 폰트, stylesheet keyframes 의존을 보존하고 한 사이클 전체를 본다. 반복 시퀀스를 같이 맥동하는 몇 개 객체로 바꾸면 원본 동작이 사라진다 | 코드 확인 (C-02) |
| R-08 | CMS grid | 주어진 route를 방문하고 모든 filter를 조작한다. destination을 매핑한다. 첫 상태의 정적 목록은 filter·이동을 재현하지 못한다 | 코드 확인 (C-02) |
| R-09 | 코드 재구성 | semantic 컴포넌트와 데이터로 다시 만든다. 배포 스크립트·minified wrapper는 증거일 뿐 새 앱에 붙여 넣을 코드가 아니다 | 코드 확인 (C-02) |
| R-10 | 모션 분류 | driver 5종: Time(증거: 주기·정지·방향·반복 미디어), Scroll reveal(진입 경계·시작/끝 위치·역방향 재생), Continuous scroll(진행도·pin 지속·layer 속도), Click/hover(대체 콘텐츠·전환·해제/이동), Pointer/canvas(반응·렌더러/미디어 정체). 일반적 구현은 각각 CSS keyframes·video·animation 라이브러리 / IntersectionObserver+CSS / scroll progress+CSS 변수 또는 라이브러리 / React state+CSS / 같은 렌더러 또는 근사임을 밝힌 구현 | 코드 확인 (C-03) |
| R-11 | 모션 관찰 | 양방향·mobile에서 본다. pinned 장면은 sticky 위치만이 아니라 스크롤 거리와 해제 동작이 필요하다. 애니메이션 시각물이 video일 수 있으니 가능하면 실제 미디어를 쓴다 | 코드 확인 (C-04) |
| R-12 | 모션 재현 | 측정 가능한 easing·duration을 맞춘다. animation loop는 컴포넌트 lifecycle로 정리한다. Framer의 smooth scrolling은 Lenis이고 html의 `lenis` class나 `window.lenis`가 재현할 옵션을 드러낸다 | 코드 확인 (C-05) |
| R-13 | 모션 검증 | 비교 가능한 위치에서 초기·진행·정착 상태를 비교한다. 모션 중 컨트롤을 시험하고, 다른 곳으로 갔다 돌아와 멈춘 상태가 없는지 본다. 모션이 문서를 넓히거나 콘텐츠를 영구히 숨기지 않는지 확인한다. 구현하지 못한 shader/canvas 동작은 이름을 밝히고, 정지 이미지를 증거로 내세우지 않는다 | 코드 확인 (C-06) |

- 불변식: 모션 하나에는 driver가 정확히 하나 대응한다고 가정하지 않는다. 한 장면이 여러 driver를 가질 수 있는지는 원본이 정하지 않았다(추론: 표는 장면별 분류가 아니라 driver별 증거 목록).
- 미결정: 없음.
- 확인 한계: Framer 페이지를 직접 열어 확인하지 않았다. Lenis 단서와 Framer 구조(R-02~R-09)는 문서 지시이며 실제 Framer 출력과의 일치는 미확인.

### 1.5 필수 코드 참조 [필수]
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `.agents/skills/clone-website/references/framer-and-motion.md:3` 도입 문단 | 읽는 조건, Framer는 게시 도구 | R-01 |
| C-02 | `.agents/skills/clone-website/references/framer-and-motion.md:7-19` Framer inspection | 변형 중복, 입장 대기, 이미지·폰트·SVG·CMS·재구성 | R-02~R-09 |
| C-03 | `.agents/skills/clone-website/references/framer-and-motion.md:23-29` Motion inspection 표 | driver 5종 × 증거 × 구현 | R-10 |
| C-04 | `.agents/skills/clone-website/references/framer-and-motion.md:31` Motion inspection 1문단 | 양방향·mobile, pinned, video 가능성 | R-11 |
| C-05 | `.agents/skills/clone-website/references/framer-and-motion.md:33` Motion inspection 2문단 | easing·lifecycle·Lenis | R-12 |
| C-06 | `.agents/skills/clone-website/references/framer-and-motion.md:37` Verify the experience | 모션 검증 기준 | R-13 |
| C-07 | `.agents/skills/clone-website/SKILL.md:33` §2 넷째 문단 | 이 문서를 읽는 조건(호출 측) | R-01 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-02 | Framer 페이지가 같은 헤더를 desktop용·mobile용으로 둘 다 DOM에 둔다 | 기록은 각 viewport에서 보이는 쪽의 값만 쓴다. 숨겨진 노드의 값을 섞지 않는다 |
| T-02 | R-04 | 이미지 URL이 `.png`로 끝나는데 응답이 AVIF | 로컬 파일은 AVIF 확장자·포맷으로 저장된다 |
| T-03 | R-10 | 스크롤에 따라 장면이 일정 구간 고정된 채 내용이 바뀐다 | driver는 Continuous scroll로 분류되고 기록에 스크롤 거리와 해제 시점이 있다. sticky 위치만 적은 기록은 불완전 |
| T-04 | R-13 | 로컬에서 canvas 기반 배경 효과를 구현하지 못했다 | 보고에 "미구현 canvas 효과"를 명시한다. 정지 이미지로 대체하고 동일하다고 쓰지 않는다 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@14085f8 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01~R-13 | C-01~C-07 | 지시문을 줄 단위로 읽고 대조. 실제 Framer 사이트 미확인 |
| T-01~T-04 | 구현에서 도출 | 원본 테스트 없음 |

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검(독립 검토 서브에이전트 미수행). 작성 직후 인용한 C-ID의 파일:줄 범위를 코드로 열어 R 문장과 같은 단락인지 확인했고, R-ID 전부를 해당 줄 원문과 읽어 대조했다. 항목 목록(01 R-07, 02 R-06, 03 R-10 표, 05 R-04 순서)은 원문과 항목별로 맞췄고, 부재 주장은 grep으로 재현했다.
- 대조한 R-ID: R-01, R-02, R-03, R-04, R-05, R-06, R-07, R-08, R-09, R-10, R-11, R-12, R-13 (13개, 일치. 발견한 오류는 05의 C-07 줄 번호(15→35) 1건이며 수정함)
- 대조하지 않은 R-ID: 없음. 단 "스킬대로 agent가 움직이는가"는 대조 대상이 아니다.
- 재구현: 미수행
