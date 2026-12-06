---
sha: "14085f8ba2a15b5e7f509c78dfc4017dbbfced6d"
created: 2026-12-06
updated: 2026-12-06
sources:
  - .agents/skills/clone-website/SKILL.md
  - .agents/skills/clone-website/references/inspection-guide.md
depends: 
  - ./01-layout-and-assets.md
status: ready
---

# 변화 요인 구분과 상태 증거

> 원본 페이지에서 메뉴·탭·hover·스크롤 등으로 바뀌는 부분을 만들어 보고, 그 변화를 일으키는 요인(scroll/click/hover/time)을 가려 "트리거 → 보이는 결과"와 전후 스타일 값으로 기록한다.

> 이 스펙의 "동작"은 **스킬이 agent에게 시키는 내용**이다. 코드 확인 = 지시문이 기준 SHA의 해당 줄에 있다. agent가 실제로 그렇게 움직이는지는 실행하지 않아 확인하지 못했다(각 스펙 1.4 확인 한계).

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. 위에서 아래까지 스크롤한 뒤 메뉴, 탭, 아코디언, 캐러셀, hover 상태, 주요 링크를 차례로 조작한다.
2. 변화가 보이면 요인이 scroll, click, hover, 시간 중 무엇인지 가른다. 클릭 전에 먼저 스크롤해 pinned 장면을 탭으로 오인하지 않게 한다.
3. 요인이 확정될 때까지 viewport 폭·높이·입력 방식·상태를 바꿔 본다. 입력은 방문자가 실제로 쓰는 것(wheel, touch, keyboard, pointer)으로 준다.
4. 트리거 → 결과를 기록하고, 대체 상태의 콘텐츠·자산·선택·레이아웃·전환을 같이 잡는다.
5. 중요한 요소는 전후 computed style을 측정한다.
6. 페이지 전역 스크립트(smooth scrolling 등)를 찾아 옵션을 기록한다.

### 1.2 범위·통합 지점 [필수]
- 제공: 상태별 "트리거 → 결과" 기록, 전후 스타일 측정값, 전역 동작(smooth scroll 등)과 그 옵션.
- 제외: 폭별 레이아웃·자산(→ [01](./01-layout-and-assets.md)), Framer 변형·모션 driver 표(→ [03](./03-framer-and-motion-inspection.md)), 기록 정리(→ [04](./04-evidence-record-and-handoff.md)).
- 외부 의존·선행 계약: 01의 폭 기록·측정 방식. 브라우저의 DOM 평가 수단(지원 범위가 환경마다 다름, R-08).
- 소유 상태·부작용: 없음(읽기 전용 조작). 원본 페이지의 상태만 바꾼다.

### 1.3 인터페이스와 데이터 의미 [필수]
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| 상호작용 대상 | menus, tabs, accordions, carousels, hover states, primary links | 모두 조작해 본다 |
| 변화 요인 | enum {scroll, click, hover, time} | 요인이 다르면 다른 제품이다. 스크롤 구동 섹션을 클릭으로 흉내 내면 안 된다 |
| 상태 기록 | {selector 또는 영역, 트리거, 보이는 결과, 대체 콘텐츠·선택·레이아웃·전환} | 트리거 → 결과 한 쌍 |
| 측정 필드 | textContent, getBoundingClientRect(), computed font, letterSpacing, color, background, gap, padding, borderRadius, position, transform, transition | 전후 값 둘 다 |
| 전역 동작 기록 | {종류(smooth scrolling, snapping, cursor follower, page transition), 근거(root class, global, loaded script), 옵션} | 모든 상호작용에 영향 |

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 스크롤 후 상호작용 단계 | 메뉴, 탭, 아코디언, 캐러셀, hover 상태, 주요 링크를 조작한다 | 코드 확인 (C-01) |
| R-02 | 변화를 발견했을 때 | scroll, click, hover, time 중 무엇이 구동하는지 구분한다. 스크롤 구동 섹션을 클릭으로 흉내 낸 것은 다른 제품이다 | 코드 확인 (C-01) |
| R-03 | 요인이 불분명할 때 | 관찰 하나를 규칙의 표본으로 보고, 폭(디자인보다 넓은 폭 포함)·높이·입력·상태를 바꿔 무엇이 변화를 구동하는지 알 때까지 반복한다 | 코드 확인 (C-02) |
| R-04 | 입력을 줄 때 | 방문자가 쓰는 입력(wheel, touch, keyboard, pointer)으로 조작한다. 스크립트로 스크롤하면 입력에 걸린 동작(예: smooth scrolling)이 건너뛰어진다 | 코드 확인 (C-02) |
| R-05 | 상태를 기록할 때 | "트리거 → 보이는 결과"로 적는다. 클릭하기 전에 스크롤해서 pinned 장면을 탭으로 오인하지 않는다. 대체 콘텐츠, 선택, 레이아웃, 전환을 확인한다. 대체 상태의 콘텐츠·자산도 잡는다 | 코드 확인 (C-03, C-04) |
| R-06 | 중요한 요소의 전후 스타일 | 브라우저가 지원하는 DOM 평가로 측정한다. 관찰한 selector에 대해 textContent, getBoundingClientRect(), computed font, letterSpacing, color, background, gap, padding, borderRadius, position, transform, transition이 유용한 필드다 | 코드 확인 (C-05) |
| R-07 | 페이지 전역 스크립트 | smooth scrolling, snapping, cursor follower, page transition은 모든 상호작용을 바꾼다. root class, global 설정, 로드된 스크립트에서 찾아 옵션을 기록한다 | 코드 확인 (C-06) |
| R-08 | 측정 환경 제약 | 읽기 전용 DOM snapshot은 document.fonts 같은 API가 없을 수 있다. 그 값은 자산 metadata나 개발자 도구 검사로 얻고, 지원되지 않는 API에서 값을 추정하지 않는다 | 코드 확인 (C-07) |

- 불변식: 한 번의 관찰 결과만으로 요인이나 값을 확정하지 않는다(R-03).
- 미결정: 없음. 어떤 viewport 높이·입력 조합을 몇 개 볼지는 원본이 정하지 않는다(재량).
- 확인 한계: 스킬을 실제로 돌리지 않았다. agent가 요인 구분을 제대로 하는지는 미확인.

### 1.5 필수 코드 참조 [필수]
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `.agents/skills/clone-website/SKILL.md:27` §2 첫 문단 | 조작 대상과 요인 4종, "클릭 흉내는 다른 제품" | R-01, R-02 |
| C-02 | `.agents/skills/clone-website/SKILL.md:29` §2 둘째 문단 | 규칙의 표본, 값 읽기, 변수 바꾸기, 실제 입력 | R-03, R-04 |
| C-03 | `.agents/skills/clone-website/references/inspection-guide.md:29` State evidence 1문단 | 트리거→결과, 스크롤 먼저 | R-05 |
| C-04 | `.agents/skills/clone-website/SKILL.md:31` §2 셋째 문단 첫 두 문장 | 라벨 붙은 스크린샷, 대체 상태 콘텐츠·자산 | R-05 |
| C-05 | `.agents/skills/clone-website/references/inspection-guide.md:31` State evidence 2문단 | 측정 필드 목록 | R-06 |
| C-06 | `.agents/skills/clone-website/references/inspection-guide.md:33` State evidence 3문단 | 전역 스크립트와 식별 위치 | R-07 |
| C-07 | `.agents/skills/clone-website/references/inspection-guide.md:35` State evidence 4문단 | 평가 환경 제약 | R-08 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-02, R-05 | 스크롤하면 제목이 고정되고 탭 같은 라벨이 차례로 바뀌는 섹션 | 기록의 요인이 scroll로 적힌다. 클릭 탭으로 적고 로컬에서 클릭 상태 전환으로 만든 기록은 R-02 위반 |
| T-02 | R-04 | 원본이 smooth scrolling 라이브러리를 쓴다 | wheel 입력으로 조작한 기록은 감속·관성이 보인다. 스크립트 스크롤만 쓴 기록은 이 동작이 빠진 것으로 본다 |
| T-03 | R-07 | root 요소에 smooth scroll용 class가 붙어 있다 | 전역 동작 기록에 종류, 근거(root class), 옵션이 있다 |
| T-04 | R-08 | 평가 환경에서 document.fonts가 정의되지 않음 | 폰트 정보는 자산 metadata·개발자 도구로 얻고 값을 추정해 적지 않는다 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@14085f8 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01~R-08 | C-01~C-07 | 지시문을 줄 단위로 읽고 대조. agent 동작은 미실행 |
| T-01~T-04 | 구현에서 도출 | 원본 테스트 없음 |

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검(독립 검토 서브에이전트 미수행). 작성 직후 인용한 C-ID의 파일:줄 범위를 코드로 열어 R 문장과 같은 단락인지 확인했고, R-ID 전부를 해당 줄 원문과 읽어 대조했다. 항목 목록(01 R-07, 02 R-06, 03 R-10 표, 05 R-04 순서)은 원문과 항목별로 맞췄고, 부재 주장은 grep으로 재현했다.
- 대조한 R-ID: R-01, R-02, R-03, R-04, R-05, R-06, R-07, R-08 (8개, 일치. 발견한 오류는 05의 C-07 줄 번호(15→35) 1건이며 수정함)
- 대조하지 않은 R-ID: 없음. 단 "스킬대로 agent가 움직이는가"는 대조 대상이 아니다.
- 재구현: 미수행
