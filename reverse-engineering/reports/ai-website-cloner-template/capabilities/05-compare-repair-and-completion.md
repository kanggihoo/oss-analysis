---
sha: "14085f8ba2a15b5e7f509c78dfc4017dbbfced6d"
created: 2026-12-06
updated: 2026-12-06
sources:
  - .agents/skills/clone-website/SKILL.md
  - .agents/skills/clone-website/references/inspection-guide.md
  - .agents/skills/clone-website/references/framer-and-motion.md
  - package.json
depends: 
  - ./04-evidence-record-and-handoff.md
  - ./03-framer-and-motion-inspection.md
status: ready
---

# 비교·수리·완료 판정

> 만든 로컬 페이지를 원본과 같은 조건에서 나란히 비교해 차이를 큰 것부터 고치고, 동작 점검과 production check, 렌더 비교를 마쳐야 완료로 판정하며 남은 차이를 구체적으로 보고한다.

> 이 스펙의 "동작"은 **스킬이 agent에게 시키는 내용**이다. 코드 확인 = 지시문이 기준 SHA의 해당 줄에 있다. agent가 실제로 그렇게 움직이는지는 실행하지 않아 확인하지 못했다(각 스펙 1.4 확인 한계).

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. 원본과 로컬을 같은 viewport·스크롤 위치·상태로 연다. 폰트·미디어·reveal 애니메이션이 자리 잡길 기다린다.
2. 조사에서 규칙이 바뀌던 곳은 페이지 전체를, 그리고 디자인보다 넓은 viewport도 본다. scroll·pointer는 실제 입력으로 판단한다.
3. 몽타주로 어긋난 곳을 찾고, 실제 크기 구간으로 세부를 확정한다.
4. 가장 큰 차이부터 고친다: 구조(geometry) → 누락된 섹션·layer → 글자·줄바꿈 → 이미지 crop → 간격 → 모션.
5. 고친 뒤 영향받은 화면을 다시 본다. 애니메이션 영역은 초기·진행·정착 상태와 필요하면 역방향 스크롤까지 비교한다.
6. 실제 로컬 동작 흐름을 점검한다.
7. production check를 돌린다. build 성공과 렌더 비교가 모두 있어야 완료다.
8. 납품물과 남은 차이를 보고한다.

### 1.2 범위·통합 지점 [필수]
- 제공: 비교 절차, 수리 우선순위, 동작 점검 항목, 완료 조건, 납품 보고 항목.
- 제외: 첫 코드 작성(Build 단계), 조사(→ [01](./01-layout-and-assets.md)~[04](./04-evidence-record-and-handoff.md)).
- 외부 의존·선행 계약: 04의 증거(스크린샷·brief)와 조사에서 찾은 "규칙이 바뀌는 곳", 03의 모션 검증 기준(R-13). production check 명령은 프로젝트 것(이 레포는 `npm run check` = lint + typecheck + build, package.json scripts).
- 소유 상태·부작용: 로컬 소스 코드를 수정한다.

### 1.3 인터페이스와 데이터 의미 [필수]
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| 비교 쌍 | (원본, 로컬) × {viewport, 스크롤 위치, 상태} | 세 조건이 같아야 한다 |
| 차이 목록 | list of {위치, 종류(geometry/누락/타이포/crop/간격/모션), 크기} | 큰 것부터 처리 |
| 동작 점검 | 로컬 route 간 이동, mobile menu, tab/accordion 상태, carousel 경계, 주요 동작, 미디어 컨트롤, 관찰된 scroll 연동 전환 | 브라우저 점검 몇 개 |
| 완료 판정 | boolean(build 성공 AND 렌더 비교 완료) + 남은 차이 서술 | 유사도 수치 기준은 원본에 없다(R-10) |
| 납품 보고 | preview/run 방법, source→local route map, 대표 desktop·mobile 비교, 실제 돌린 검사, 남은 시각·기능 차이 | |

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 비교를 시작할 때 | 원본·로컬을 같은 viewport, 스크롤 위치, 상태로 연다. 폰트·미디어·reveal 애니메이션이 정착한 뒤 본다 | 코드 확인 (C-01) |
| R-02 | 비교 범위 | 조사(2단계)에서 규칙이 바뀌던 곳은 페이지 전체를 본다. 디자인보다 넓은 viewport도 본다. scroll·pointer 동작은 실제 입력으로 판단한다 | 코드 확인 (C-01) |
| R-03 | 차이를 찾을 때 | 나란히 놓은 몽타주는 어긋난 위치를 찾는 데 쓰고, 실제 크기 구간으로 세부를 확정한다 | 코드 확인 (C-01) |
| R-04 | 수리 순서 | geometry → 누락된 섹션·layer → 타이포·줄바꿈 → 자산 crop → 간격 → 모션 순으로, 가장 큰 보이는 차이부터 고친다 | 코드 확인 (C-02) |
| R-05 | 수리 후 | 영향받은 화면을 다시 본다. 애니메이션 영역은 초기·활성·정착 상태를 비교하고 관련 있으면 역방향 스크롤도 본다 | 코드 확인 (C-02) |
| R-06 | 동작 점검 | 복제한 route 사이 이동, mobile menu, tab/accordion 상태, carousel 경계, 주요 동작, 미디어 컨트롤, 관찰된 scroll 연동 전환을 실제로 조작한다. 런타임 에러, 누락 자산, 가로 넘침을 점검한다. 페이지를 추가했으면 기존 route가 여전히 되는지 본다. class 이름에 대한 단언이 아니라 몇 개의 브라우저 점검으로 확인한다 | 코드 확인 (C-03) |
| R-07 | 스크린샷·점검 기록 | 비교 스크린샷은 URL/route와 viewport로 라벨한다. 컨트롤을 조작해 보이는 결과를 확인한다. 모바일 가로 넘침과 실패한 자산은 유사도와 별도로 점검한다 | 코드 확인 (C-04) |
| R-08 | 모션 영역의 검증 | 03의 R-13을 따른다(초기·진행·정착, 모션 중 컨트롤, 이동 후 복귀, 문서 폭·콘텐츠 숨김, 미구현 효과의 명시) | 코드 확인 (03 C-06) |
| R-09 | 완료 판정 | 프로젝트의 production check를 돌린다. 완료는 build 성공 **그리고** 렌더 비교 둘 다다. 남은 차이는 정확히 서술하고, 확인하지 않은 결과를 pixel-perfect라고 부르지 않는다 | 코드 확인 (C-05) |
| R-10 | 비교의 종료·유사도 기준 | 원본은 허용 오차, 점수, 반복 횟수 상한을 정하지 않는다. 반복은 "Compare, repair, repeat"라는 제목과 R-04·R-05의 재확인으로만 드러난다. 언제 멈출지는 R-09의 조건 충족과 agent 판단이다 | 코드 확인 (C-05, 부재는 2.1) |
| R-11 | 납품 | preview/run 방법, source→local route map, 대표 desktop·mobile 비교, 실제 돌린 검사, 남은 시각·기능 차이를 돌려준다 | 코드 확인 (C-06) |

- 불변식: "pixel-perfect"는 비교로 확인한 범위에서만 쓴다(R-09).
- 미결정: 없음. 허용 오차와 반복 상한은 원본이 두지 않은 것(R-10)이 원본의 동작이다.
- 확인 한계: 스킬을 실행하지 않았다. 몽타주를 만드는 도구나 이미지 비교 도구는 스킬에 없으며 agent가 정한다.

### 1.5 필수 코드 참조 [필수]
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `.agents/skills/clone-website/SKILL.md:51` §4 첫 문단 | 같은 조건 비교, 비교 범위, 몽타주 | R-01, R-02, R-03 |
| C-02 | `.agents/skills/clone-website/SKILL.md:53` §4 둘째 문단 | 수리 순서, 재확인, 애니메이션 상태 | R-04, R-05 |
| C-03 | `.agents/skills/clone-website/SKILL.md:55` §4 셋째 문단 | 동작 점검 목록 | R-06 |
| C-04 | `.agents/skills/clone-website/references/inspection-guide.md:41` Handoff 2문단 | 비교 스크린샷 라벨, 컨트롤 점검, 별도 점검 | R-07 |
| C-05 | `.agents/skills/clone-website/SKILL.md:57` §4 마지막 문단 | production check, 완료 조건, pixel-perfect 표현 | R-09, R-10 |
| C-06 | `.agents/skills/clone-website/SKILL.md:61` Deliver | 납품 항목 | R-11 |
| C-07 | `package.json:35` scripts.check | 이 레포의 production check 명령 | R-09 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 원본 히어로를 1440px 폭, 스크롤 0, 메뉴 닫힘으로 찍었다 | 로컬도 같은 폭·위치·상태에서 찍어 비교한다. 폭이 다른 두 스크린샷으로 비교하면 무효 |
| T-02 | R-04 | 로컬에서 히어로 높이가 어긋나 있고 버튼 간격도 조금 다르다 | 히어로 높이(geometry)를 먼저 고치고 다시 본 뒤 버튼 간격을 고친다 |
| T-03 | R-09 | build는 성공했지만 렌더 비교는 하지 않았다 | 완료로 판정하지 않는다. 비교한 화면과 남은 차이를 적은 보고가 있어야 완료 |
| T-04 | R-09 | 로컬의 한 섹션 모션 타이밍이 원본과 약간 다르다 | 보고에 그 차이를 구체적으로 적고 pixel-perfect라 쓰지 않는다 |
| T-05 | R-06 | 새 페이지를 추가했다 | 기존 route 중 하나 이상이 여전히 열리는지 확인하는 점검이 있다 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@14085f8 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01~R-09, R-11 | C-01~C-06 | 지시문을 줄 단위로 읽고 대조 |
| R-08 | 03의 C-06 | 03 스펙의 R-13을 가리킴 |
| R-10 | 부재 확인 | `grep -rniE 'threshold|percent|pixel diff|pixelmatch|ssim|tolerance|max(imum)? (iterations|rounds|passes)|at most|up to [0-9]' .agents .claude` 결과 0건(2026-12-06). 수치 기준을 영어 다른 표현(예: "within N px")으로 쓰면 이 검색이 놓칠 수 있어 SKILL.md §4 전문(49~57행)도 읽어 확인했다 |
| R-09 (package.json) | C-07 | `package.json` scripts.check는 "npm run lint && npm run typecheck && npm run build" |
| T-01~T-05 | 구현에서 도출 | 원본 테스트 없음 |

문서와 구현의 차이: AGENTS.md "Design Principles"의 "Pixel-perfect emulation… Beauty-first"는 단정적이고, SKILL.md 57행은 확인하지 않은 결과를 pixel-perfect라 부르지 말라고 한다. 스킬 쪽을 따른다(작업 지침 충돌 시 스킬이 더 구체적인 절차).

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검(독립 검토 서브에이전트 미수행). 작성 직후 인용한 C-ID의 파일:줄 범위를 코드로 열어 R 문장과 같은 단락인지 확인했고, R-ID 전부를 해당 줄 원문과 읽어 대조했다. 항목 목록(01 R-07, 02 R-06, 03 R-10 표, 05 R-04 순서)은 원문과 항목별로 맞췄고, 부재 주장은 grep으로 재현했다.
- 대조한 R-ID: R-01, R-02, R-03, R-04, R-05, R-06, R-07, R-08, R-09, R-10, R-11 (11개, 일치. 발견한 오류는 05의 C-07 줄 번호(15→35) 1건이며 수정함)
- 대조하지 않은 R-ID: 없음. 단 "스킬대로 agent가 움직이는가"는 대조 대상이 아니다.
- 재구현: 미수행
