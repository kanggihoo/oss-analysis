---
sha: "14085f8ba2a15b5e7f509c78dfc4017dbbfced6d"
created: 2026-12-06
updated: 2026-12-06
sources:
  - .agents/skills/clone-website/SKILL.md
  - .agents/skills/clone-website/references/inspection-guide.md
depends: []
status: ready
---

# 폭·레이아웃·타이포 관찰과 자산 수집

> 원본 사이트 URL 하나를 받아 폭을 바꿔 가며 레이아웃·타이포를 측정하고, 실제로 로드된 폰트·이미지·SVG·video를 원본 URL과 로컬 경로를 짝지어 저장·검증한다.

> 이 스펙의 "동작"은 **스킬이 agent에게 시키는 내용**이다. 코드 확인 = 지시문이 기준 SHA의 해당 줄에 있다. agent가 실제로 그렇게 움직이는지는 실행하지 않아 확인하지 못했다(각 스펙 1.4 확인 한계).

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. 브라우저로 원본 URL을 desktop 폭과 mobile 폭에서 연다.
2. 맨 위에서 맨 아래까지 스크롤해 lazy 미디어를 불러오고 sticky·pinned 장면을 드러낸다.
3. 폭을 mobile에서 디자인 폭보다 넓은 폭까지 훑으며(sweep) 전환 지점마다 배치·메뉴·글자 줄바꿈·이미지 crop 변화를 기록한다.
4. 섹션 순서, max-width, gutter, 열 비율, sticky/fixed 층, 제목·본문 폰트의 family·weight·size·line height·letter spacing을 측정한다.
5. 화면에 쓰이는 이미지·layer·video·폰트·SVG를 원본이 실제로 불러온 파일로 찾아 저장한다.
6. 파일마다 원본 URL → 로컬 경로를 기록하고 content type·크기·렌더링을 검증한다.

### 1.2 범위·통합 지점 [필수]
- 제공: 폭별 레이아웃 기록, 타이포 측정값, 검증된 자산 파일과 URL→로컬 경로 대응.
- 제외: 변화를 일으키는 요인(scroll/click/hover/time) 구분과 상태 증거(→ [02](./02-change-driver-and-state-evidence.md)), Framer·모션 전용 함정(→ [03](./03-framer-and-motion-inspection.md)), 기록의 정리·전달(→ [04](./04-evidence-record-and-handoff.md)), 로컬 코드 작성.
- 외부 의존: 호출자(agent)가 제공하는 브라우저, 그리고 직접 HTTP 다운로드·자산 도구. 스킬은 어떤 도구인지 지정하지 않는다(R-11).
- 소유 상태·부작용: 로컬에 자산 파일을 저장한다. 저장 위치 규약은 SKILL.md 14행의 `public/sites/<site>/`이고 이 스펙은 위치를 정하지 않는다(→ 04).

### 1.3 인터페이스와 데이터 의미 [필수]
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| 입력 | 원본 URL(string), 사용할 브라우저·다운로드 수단 | 인증이 필요한 페이지 처리는 스킬이 다루지 않는다 |
| 폭 기록 | list of {width(px), 배치·메뉴·줄바꿈·crop 변화} | mobile → 디자인 폭 초과까지. 전환 지점 근처는 촘촘히 |
| 레이아웃 측정 | section 순서, max-width, gutter, 열 비율, sticky/fixed 층 | 값은 선언된 값(computed style, CSS 변수)에서 읽는다 |
| 타이포 측정 | 제목·본문별 family, weight, size, line height, letter spacing | 실제 로드된 폰트와 대조한다 |
| 자산 목록 | list of {종류, 원본 URL, 로컬 경로, content type, 크기, 속성} | 종류별 속성 필드는 R-07 |

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 페이지를 처음 검사할 때 | 전체 페이지를 desktop·mobile 폭에서 보고, 위에서 아래까지 스크롤해 lazy 미디어를 불러오고 sticky/pinned 장면을 드러낸다 | 코드 확인 (C-01) |
| R-02 | 레이아웃 전환을 찾을 때 | 폭을 mobile부터 디자인 폭 너머까지 훑고 전환 근처를 좁게 본다. max-width 상한은 넓은 화면에서만 드러난다. 쌓임(stacking), 메뉴 변화, 글자 reflow, 다른 crop·자산을 기록한다. 축소한 desktop 스크린샷을 mobile 기준으로 쓰지 않는다 | 코드 확인 (C-02) |
| R-03 | 규칙을 확정할 때 | 폭 외에 viewport 높이·입력·상태도 바꿔 본다. 한 번의 렌더에서 값을 추정하지 않고 computed style·CSS 변수·라이브러리의 실제 옵션 같은 선언된 값을 읽는다 | 코드 확인 (C-03) |
| R-04 | 레이아웃을 기록할 때 | section 순서, max-width, gutter, 열 비율, sticky/fixed 층을 적는다 | 코드 확인 (C-04) |
| R-05 | 타이포를 기록할 때 | 제목·본문의 family, weight, size, line height, letter spacing을 측정한다. 줄바꿈이 어긋나면 폭을 조정하기 전에 실제 폰트부터 맞춘다 | 코드 확인 (C-04) |
| R-06 | 스크린샷을 찍을 때 | lazy/reveal 구간을 다 방문한 뒤의 전체 페이지, 실제 크기의 hero, 상호작용 화면을 찍는다. 폰트 로딩과 입장 모션 때문에 초기 스크린샷은 오해를 부를 수 있다 | 코드 확인 (C-05) |
| R-07 | 자산을 수집할 때 | browser asset inventory/download 도구 또는 DOM에 걸린 URL을 직접 내려받는다. 기록 필드: 이미지는 currentSrc·srcset·크기·object-fit·crop 위치·alt, layer는 보이는 이미지·배경·SVG와 쌓임·위치, video는 source·poster·autoplay/loop/mute·비율·controls, 폰트는 실제 로드된 family·weight·파일, SVG는 viewBox와 참조하는 gradient·mask·symbol·filter | 코드 확인 (C-06) |
| R-08 | 텍스트·자산을 쓸 때 | 원본의 실제 텍스트와 실제 로드된 파일을 쓴다. 다른 제공자의 같은 이름 폰트·아이콘 세트는 metric·모양이 다르므로 대체로 쓰지 않는다. 겹친 이미지·미디어 요소는 HTML로 다시 만들기 전에 검사한다 | 코드 확인 (C-07) |
| R-09 | 자산을 저장할 때 | 복제 범위에서 쓰는 자산만 저장하고 원본 URL → 로컬 경로를 기록한다. 같은 파일 이름이 반복되면 구분한다 | 코드 확인 (C-08, C-07) |
| R-10 | 자산을 검증할 때 | content type·크기·브라우저 렌더링을 확인한다. HTTP 성공이 에러 페이지일 수 있고, CDN이 URL 확장자를 바꾸지 않고 포맷을 바꿀 수 있다(`.png` URL이 AVIF를 줌) | 코드 확인 (C-08, C-07) |
| R-11 | 브라우저 번들 방식이 공개 폰트·이미지에서 실패할 때 | 관찰된 URL을 직접 내려받는다. 풀지 못한 자산은 미해결로 명시하고, 해당하는 attribution(출처 표기)을 보존한다 | 코드 확인 (C-09) |
| R-12 | 어떤 브라우저·도구를 쓸지 | 스킬은 도구 이름을 지정하지 않는다. "available browser", "direct HTTP, asset tools, or APIs", "browser asset inventory/download tools"라고만 쓴다. 측정 API도 지원 환경에 따라 다를 수 있다(→ 02 R-08) | 코드 확인 (C-10, 부재는 2.1 검색 범위) |

- 불변식: 자산 한 건은 원본 URL과 로컬 경로가 항상 한 쌍으로 기록된다(R-09). 로컬 경로 없는 URL은 "미해결"로만 남는다(R-11).
- 미결정: 없음. 도구 선택(R-12)과 폭 sweep의 구체적 폭 값·간격은 원본이 정하지 않았으므로 구현자 재량이 원본의 동작이다.
- 확인 한계: 스킬을 agent에 실제로 돌리지 않았다. 위 결과는 "스킬이 시키는 것"이고 agent가 지키는지는 미확인.

### 1.5 필수 코드 참조 [필수]
라이선스는 MIT(overview 1절)라 인용·복사에 제약이 없고 저작권 고지만 유지한다. 원본은 짧은 영어 지시문이라 아래 범위를 그대로 읽는 것이 글로 옮기는 것보다 정확하다.

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `.agents/skills/clone-website/SKILL.md:27` §2 첫 문단 | 전체 페이지·desktop·mobile·스크롤·상호작용 대상 | R-01 |
| C-02 | `.agents/skills/clone-website/references/inspection-guide.md:9` Visual structure 2문단 | 폭 sweep, 상한은 넓은 화면에서만 | R-02 |
| C-03 | `.agents/skills/clone-website/SKILL.md:29` §2 둘째 문단 | 관찰은 규칙의 표본, 선언된 값을 읽고 폭·높이·입력·상태를 바꿈 | R-03 |
| C-04 | `.agents/skills/clone-website/references/inspection-guide.md:7` Visual structure 1문단 | 레이아웃·타이포 측정 항목, 실제 폰트 우선 | R-04, R-05 |
| C-05 | `.agents/skills/clone-website/references/inspection-guide.md:11` Visual structure 3문단 | 스크린샷 시점 | R-06 |
| C-06 | `.agents/skills/clone-website/references/inspection-guide.md:15-21` Assets 목록 | 자산 종류별 기록 필드 | R-07 |
| C-07 | `.agents/skills/clone-website/SKILL.md:35` §2 넷째 문단 | 실제 텍스트·파일, 대체 금지, URL→로컬, 포맷 확인 | R-08, R-09, R-10 |
| C-08 | `.agents/skills/clone-website/references/inspection-guide.md:23` Assets 둘째 문단 | 저장 범위, 반복 파일명, 검증 3종, CDN 포맷 변경 | R-09, R-10 |
| C-09 | `.agents/skills/clone-website/references/inspection-guide.md:25` Assets 셋째 문단 | 번들 실패 시 직접 다운로드, 미해결 명시, attribution | R-11 |
| C-10 | `.agents/skills/clone-website/SKILL.md:12` §1 둘째 문장 | 도구를 "available browser"·"direct HTTP, asset tools"로만 지칭 | R-12 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출(원본에는 테스트가 없다). 판정은 agent가 남긴 기록(스크린샷·표)을 사람이 읽고 한다.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-02 | 본문 폭 1200px로 제한되고 1440px 이상에서만 양옆 여백이 늘어나는 사이트를 360~1920px로 sweep | 기록에 모바일 단일 열, 중간 폭 전환 지점, 1440px 이상의 max-width 상한이 모두 있다. 1440px 미만만 본 기록은 미완 |
| T-02 | R-10 | 이미지 URL이 `hero.png`인데 응답 바이트는 AVIF | 로컬 파일은 실제 포맷 확장자로 저장되고 기록에 content type이 적힌다. `.png`로 저장만 하고 열어 보지 않은 기록은 실패 |
| T-03 | R-08 | 원본이 자체 호스팅 폰트 파일 `Inter-Variable.woff2`를 쓴다 | 같은 이름의 Google Fonts 버전이 아니라 원본이 불러온 파일을 쓴다. 기록에 실제 로드된 weight 범위가 있다 |
| T-04 | R-11 | 번들 도구가 공개 폰트 한 개를 못 가져옴 | 관찰된 URL을 직접 내려받는다. 그래도 실패하면 자산표에 "미해결"로 남고 조용히 대체 폰트로 바뀌지 않는다 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@14085f8 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01~R-11 | C-01~C-09 | 지시문을 줄 단위로 읽고 R 문장과 대조. agent 동작은 미실행 |
| R-12 | C-10, 부재 확인 | `grep -rniE 'playwright|puppeteer|chrome|mcp|devtools|selenium|cdp' .agents .claude` 결과 0건(2026-12-06). 스킬 밖 도구 이름 문자열(예: 변수 이름)은 이 검색이 놓칠 수 있다 |
| 1.3 입력 "인증이 필요한 페이지 처리는 스킬이 다루지 않는다" | 부재 확인 | `grep -rniE 'login|log in|sign in|auth|cookie|password|credential' .agents .claude` 결과는 SKILL.md 18행 "authored" 한 건뿐이고 로그인 처리와 무관(2026-12-06). 다른 표현은 놓쳤을 수 있다 |
| T-01~T-04 | 구현에서 도출 | 원본 테스트 없음. 사례는 R의 조건을 구체화한 것 |

문서와 구현의 차이: README는 "Direct HTTP or asset tools handle extraction where practical"이라 쓰는데 이는 SKILL.md 12행과 같은 내용이며 차이 없음.

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검(독립 검토 서브에이전트 미수행). 작성 직후 인용한 C-ID의 파일:줄 범위를 코드로 열어 R 문장과 같은 단락인지 확인했고, R-ID 전부를 해당 줄 원문과 읽어 대조했다. 항목 목록(01 R-07, 02 R-06, 03 R-10 표, 05 R-04 순서)은 원문과 항목별로 맞췄고, 부재 주장은 grep으로 재현했다.
- 대조한 R-ID: R-01, R-02, R-03, R-04, R-05, R-06, R-07, R-08, R-09, R-10, R-11, R-12 (12개, 일치. 발견한 오류는 05의 C-07 줄 번호(15→35) 1건이며 수정함)
- 대조하지 않은 R-ID: 없음. 단 "스킬대로 agent가 움직이는가"는 대조 대상이 아니다.
- 재구현: 미수행
