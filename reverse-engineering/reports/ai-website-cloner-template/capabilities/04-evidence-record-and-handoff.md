---
sha: "14085f8ba2a15b5e7f509c78dfc4017dbbfced6d"
created: 2026-12-06
updated: 2026-12-06
sources:
  - .agents/skills/clone-website/SKILL.md
  - .agents/skills/clone-website/references/inspection-guide.md
  - AGENTS.md
depends: 
  - ./01-layout-and-assets.md
  - ./02-change-driver-and-state-evidence.md
  - ./03-framer-and-motion-inspection.md
status: ready
---

# 증거 정리와 인계

> 조사(01~03)에서 얻은 것을 라벨 붙은 스크린샷과 한 장짜리 page brief로 정리하고, 만드는 쪽(agent 자신 또는 sub-agent)에게 무엇을 넘길지 정해, 조사가 끝났다고 판단하는 조건을 적용한다.

> 이 스펙의 "동작"은 **스킬이 agent에게 시키는 내용**이다. 코드 확인 = 지시문이 기준 SHA의 해당 줄에 있다. agent가 실제로 그렇게 움직이는지는 실행하지 않아 확인하지 못했다(각 스펙 1.4 확인 한계).

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. 원본 스크린샷을 viewport·스크롤 위치·상호작용 상태 라벨과 함께 저장한다.
2. 대체 상태의 콘텐츠·자산을 잡는다.
3. 페이지 brief 하나에 섹션 순서, 타이포, 레이아웃 측정, 자산 대응, 상호작용을 모은다.
4. 독립 builder가 필요로 할 때만 섹션별 brief를 더한다.
5. 모든 섹션과 의미 있는 상태에 만들 근거가 있고 없는 세부가 식별되면 조사를 마친다.
6. 위임할 때 스크린샷·측정·상태 메모·자산 경로·대상 파일·끝나는 조건을 넘긴다.

### 1.2 범위·통합 지점 [필수]
- 제공: 증거 보관 규칙(라벨), page brief 구성, 조사 종료 조건, 인계 내용.
- 제외: 관찰 자체(→ [01](./01-layout-and-assets.md), [02](./02-change-driver-and-state-evidence.md), [03](./03-framer-and-motion-inspection.md)), 비교 스크린샷의 규칙(→ [05](./05-compare-repair-and-completion.md)), 코드 작성.
- 외부 의존·선행 계약: 01~03의 산출물. 저장 위치는 SKILL.md 14행의 `docs/research/<site>/`(page brief·asset map)와 README의 `docs/design-references/`(스크린샷).
- 소유 상태·부작용: 로컬 문서·이미지 파일을 만든다.

### 1.3 인터페이스와 데이터 의미 [필수]
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| 스크린샷 | 이미지 + 라벨{viewport, 스크롤 위치, 상호작용 상태} | 원본 소스 기준 |
| page brief | 문서 1개: 섹션 순서, 타이포, 레이아웃 측정, 자산 대응, 상호작용 | 형식은 원본이 정하지 않음(R-07) |
| section brief | 선택. 독립 builder에게 도움이 될 때만 | 기본은 없음 |
| 인계 내용 | 스크린샷, 관련 측정·상태 메모, 자산 경로, 대상 파일, 끝나는 조건 | "간결한 brief + 정확한 파일 참조"면 충분 |

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 스크린샷을 저장할 때 | viewport, 스크롤 위치, 상호작용 상태 라벨을 붙인다. 대체 상태의 콘텐츠·자산도 잡는다 | 코드 확인 (C-01) |
| R-02 | 기록할 내용을 고를 때 | 빌드를 바꾸는 증거(레이아웃, 콘텐츠, 자산, 상태)를 남긴다. 한 장의 page brief로 보통 충분하다 | 코드 확인 (C-02) |
| R-03 | page brief를 쓸 때 | 섹션 순서, 타이포, 레이아웃 측정, 자산 대응(asset mapping), 상호작용을 담는다 | 코드 확인 (C-01) |
| R-04 | section brief | 독립 builder에게 도움이 될 때만 추가한다 | 코드 확인 (C-01) |
| R-05 | 조사를 끝낼 때 | 모든 섹션과 의미 있는 상태에 빌드할 증거가 있고, 얻을 수 없는 세부는 식별한다. 큰 DOM 덤프는 페이지를 직접 보는 것을 대체하지 못한다 | 코드 확인 (C-03) |
| R-06 | 만드는 쪽에 넘길 때 | 스크린샷, 기하·타입 측정, 콘텐츠, 로컬 자산 경로, 반응형 변화, 트리거·상태 동작을 준다. 병렬 작업 전에 공유 네비게이션·스타일을 먼저 정한다. 위임 시에는 스크린샷, 관련 측정·상태 메모, 자산 경로, 대상 파일, 구체적인 끝나는 조건을 주고, 고정된 agent 수나 컴포넌트별 문서는 요구하지 않는다 | 코드 확인 (C-04, C-05) |
| R-07 | brief의 형식 | 원본은 page brief의 파일 형식·템플릿·필드 스키마를 정하지 않는다("compact"하게, 위 5개 내용). 저장 위치(`docs/research/<site>/`)만 정한다 | 코드 확인 (C-01, C-06, 부재는 2.1) |

- 불변식: 증거에서 빠진 정보는 "없다"가 아니라 "식별된 미확인"으로 남는다(R-05).
- 미결정: 없음. brief 형식은 원본이 재량으로 두므로(R-07) 구현자가 정한다.
- 확인 한계: 실제 `docs/research/<site>/`에 무엇이 쌓이는지는 스킬을 실행하지 않아 미확인.

### 1.5 필수 코드 참조 [필수]
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `.agents/skills/clone-website/SKILL.md:31` §2 셋째 문단 | 스크린샷 라벨, 대체 상태, page brief 구성, section brief 조건 | R-01, R-03, R-04, R-07 |
| C-02 | `.agents/skills/clone-website/references/inspection-guide.md:3` 도입 | "빌드를 바꾸는 증거", brief 하나 | R-02 |
| C-03 | `.agents/skills/clone-website/SKILL.md:37` §2 마지막 문단 | 조사 종료 조건 | R-05 |
| C-04 | `.agents/skills/clone-website/references/inspection-guide.md:39` Handoff 1문단 | 인계 내용, 공유 스타일 먼저 | R-06 |
| C-05 | `.agents/skills/clone-website/SKILL.md:43` §3 둘째 문단 | 위임 시 넘길 것, 고정 수 없음 | R-06 |
| C-06 | `.agents/skills/clone-website/SKILL.md:14` §1 둘째 문단 | 저장 위치 규약 | R-07 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 모바일 메뉴를 연 상태를 찍는다 | 파일 이름이나 메타데이터에 폭(예: 390), 스크롤 위치, "메뉴 열림"이 있다. 라벨 없는 스크린샷은 기록으로 인정하지 않는다 |
| T-02 | R-05 | 섹션 하나에서 캐러셀의 두 번째 슬라이드를 열 수 없었다 | brief에 "두 번째 슬라이드 미확인(사유)"이 적힌다. 조용히 첫 슬라이드만 있는 것으로 넘어가지 않는다 |
| T-03 | R-06 | 히어로와 가격표를 두 sub-agent에게 나눠 맡긴다 | 각자 받는 것: 해당 스크린샷, 측정, 자산 경로, 대상 파일, 끝나는 조건. 공유 헤더·스타일은 이미 한 곳이 소유한다 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@14085f8 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01~R-06 | C-01~C-06 | 지시문을 줄 단위로 읽고 대조. 실행 미확인 |
| R-07 | 부재 확인 | `grep -rniE 'schema|template|json|markdown|frontmatter|table' SKILL.md inspection-guide.md` 결과가 brief 형식을 정하는 줄이 아님(SKILL.md 8·14·16·61행, 모두 다른 맥락). 검색 대상은 SKILL.md와 inspection-guide.md이고 framer-and-motion.md·README·AGENTS.md는 넣지 않았다(AGENTS.md는 아래 차이 항목에서 따로 읽음) |
| T-01~T-03 | 구현에서 도출 | 원본 테스트 없음 |

문서와 구현의 차이: AGENTS.md "Project Structure"는 `docs/research/<site>/`를 "Page brief, asset map, and inspection evidence"라고 한다. SKILL.md는 "one compact page brief"라고만 써서 asset map을 별도 파일로 요구하지 않는다(C-01은 asset mapping을 brief의 한 항목으로 둠). 구현자는 AGENTS.md를 보고 asset map을 별도 파일로 만들 수 있으며 스킬과 충돌하지 않는다.

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검(독립 검토 서브에이전트 미수행). 작성 직후 인용한 C-ID의 파일:줄 범위를 코드로 열어 R 문장과 같은 단락인지 확인했고, R-ID 전부를 해당 줄 원문과 읽어 대조했다. 항목 목록(01 R-07, 02 R-06, 03 R-10 표, 05 R-04 순서)은 원문과 항목별로 맞췄고, 부재 주장은 grep으로 재현했다.
- 대조한 R-ID: R-01, R-02, R-03, R-04, R-05, R-06, R-07 (7개, 일치. 발견한 오류는 05의 C-07 줄 번호(15→35) 1건이며 수정함)
- 대조하지 않은 R-ID: 없음. 단 "스킬대로 agent가 움직이는가"는 대조 대상이 아니다.
- 재구현: 미수행
