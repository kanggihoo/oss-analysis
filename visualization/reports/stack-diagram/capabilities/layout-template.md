---
sha: "1b375941783ff0b1503b91afa079cdf59a966523"
created: 2026-11-24
updated: 2026-11-24
sources:
  - skills/stack-diagram/references/geometry.md
  - skills/stack-diagram/assets/template.html
  - skills/stack-diagram/SKILL.md
depends:
  - ./template-contract.md
status: ready
---

# 4. 레이아웃 규칙과 템플릿

> `template.html`을 복사한 뒤 `geometry.md`의 고정 크기·간격·엣지 앵커링 규칙에 따라 에이전트가 노드, 그룹, SVG 직교 화살표 좌표를 직접 배치하는 규칙이다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. 에이전트가 `template.html`을 초안 HTML로 복사하고, 필요 시 캔버스 크기를 3곳(C2)에 맞춰 조정한다.
2. 각 노드를 `132×100px` 상자로 간주해 행(`topY` 간격 `140px`)과 열(`centerX` 간격 `≥140px`) 좌표를 정한다.
3. 그룹 박스는 내부 최외곽 노드 상자 기준으로 좌우 `24px`, 위 `60px`, 아래 `≥150px`(마지막 `topY` 기준) 여백을 두고 배치한다.
4. SVG 화살표(`<path>`)는 텍스트 관통을 막기 위해 수평은 타일 중앙 높이, 수직은 위 노드 상자 바닥(`topY+100`)에서 아래 노드 타일 상단(`topY-4`)으로 연결한다.
5. 벤더별(AWS, GCP, Azure, Kubernetes, Databricks) 전용 그룹 클래스와 노드 배치 규칙을 적용한다.

### 1.2 범위·통합 지점
- 제공: 절대 좌표 기반 노드·그룹·엣지 배치 수치, 충돌 방지 앵커링 규칙, 벤더별 그룹·타일 변형 규칙.
- 제외: 자동 레이아웃 계산 코드(원본에 없음), 자산 치환 빌드(행 5), HTML 규약(C2).
- 외부 의존·선행 계약: 선행 스펙 [C2 template-contract](./template-contract.md).
- 소유 상태·부작용: `%%ICON_*%%` 토큰이 채워진 초안 HTML 파일.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| 노드 상자 (`div.node`) | `left: centerX - 66`, `top: topY`, 크기 `132w × ~100h` | 타일(`60×60`)은 `centerX±30, topY..topY+60`, 이름(`13px`)은 `topY+68`, 역할(`9.5px`)은 `topY+86` |
| 타일 변형 클래스 | `(기본)` \| `wide` \| `dark` \| `bare` \| `bare res` | `dark`: 흰색 로고용 어두운 배경(`--color-graphite`); `wide`: 가로가 긴 로고(`width:44px`); `bare`: AWS 서비스용 테두리 없음(`60×60`); `bare res`: AWS 일반 아이콘(`44×44`) |
| 그룹 상자 (`div.group`) | `ga`, `ga-nested`, `gb`, `aws.*`, `gcp.*`, `azure.*` | `position:absolute`, 라벨은 `.g-label`(`top:12px; left:12px`, `aws`는 `-1.5px` 모서리) |
| 엣지 (`svg.edges path`) | 클래스 `e` \| `n` \| `n dash` \| `aws` \| `aws dash` | `marker-end="url(#ar)"` (AWS는 `#open`). 좌표는 `svg.edges` viewBox 기준 |
| 엣지 라벨 (`svg.edges text`) | 클래스 `.el` \| `.el.a` | 수평 엣지는 `y = lineY - 8` 가운데 정렬, 수직 엣지는 `x = lineX + 10` 세로 중앙. `paint-order: stroke` paper halo 적용 |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 동일 행 노드 배치 | 같은 행의 인접 노드 중심(`centerX`) 간격은 최소 `140px` 이상이어야 한다 | 코드 확인 |
| R-02 | 연속 행 노드 배치 | 연속된 행의 타일 상단(`topY`) 간격은 `140px`를 유지해 위 행 상자 바닥과 아래 행 타일 사이에 약 `40px` 여백을 둔다 | 코드 확인 |
| R-03 | 그룹 박스 경계 계산 | 좌우는 최외곽 노드 중심 기준 `leftmost centerX - 90` ~ `rightmost centerX + 90`, 상단은 `first topY - 60`, 하단은 최소 `last topY + 150` 이상으로 잡는다. 중첩 그룹은 부모 대비 좌우·하단 `≥24px`, 상단 `≥48px` 안쪽에 둔다 | 코드 확인 |
| R-04 | 수평 엣지 연결 | 같은 행의 타일 측면 간 `y = topY + 30`, `x = centerX ± 30`에서 `4~6px` 간격을 두고 연결한다 | 코드 확인 |
| R-05 | 수직 엣지 연결 | 위 노드의 타일 바닥(`topY+60`)이 아니라 **상자 바닥(`topY+100`)**에서 아래 노드의 타일 상단(`topY-4` ~ `-6`)으로 연결해 이름·역할 텍스트 관통을 막는다 | 코드 확인 |
| R-06 | 꺾인(elbow) 엣지 경로 | 수직 구간은 노드 상자(`centerX±66`)가 없는 x-통로를, 수평 구간은 행 사이 빈 띠(`topY_lower - 40 .. topY_lower - 10`)를 지나야 한다 | 코드 확인 |
| R-07 | 텍스트 겹침 방어 | 엣지 라벨은 `paint-order: stroke` paper halo를 유지하고, 노드 이름/역할은 `<span>`의 반투명 `--color-veil` 배경으로 가독성을 보호한다 | 코드 확인 |
| R-08 | AWS 전용 규칙 | AWS 그룹(`.group.aws`) 내부에서는 `tile bare`, `path.aws` + `#open` 마커, `Amazon`/`AWS` 접두어 포함 전체 이름(줄바꿈 시 노드 폭 `152px`, `left: centerX-76`), VPC 내 public/private 서브넷 분리를 적용한다 | 코드 확인 |
| R-09 | GCP·Azure·k8s·Databricks 그룹 규칙 | GCP는 `VPC(전역) > region > subnet` 계층, Azure는 `region > VNet > subnet` 계층과 전체 서비스명, Kubernetes와 Databricks는 기본 흰색 타일과 표준/평문 그룹을 유지한다 | 코드 확인 |

- 불변식: 수직·꺾인 엣지의 어떤 세그먼트도 `centerX±66, topY..topY+100` 노드 상자 영역을 통과하지 않는다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/stack-diagram/references/geometry.md:1-67` 전체 | 노드 상자 크기, 간격 상수, 3종 엣지 앵커링 수식, 라벨 위치, sanity check | R-01~R-07 |
| C-02 | `skills/stack-diagram/assets/template.html:91-163,182-250` CSS·마크업 | 그룹/타일/엣지/veil CSS 클래스 및 샘플 HTML 구조 | R-07~R-09 |
| C-03 | `skills/stack-diagram/SKILL.md:62-71` `Step 2` | AWS, GCP, Azure, Kubernetes, Databricks별 영역 한정 규칙 | R-08, R-09 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-03 | `centerX=342..487`, `topY=120`인 노드 2개를 감싸는 그룹 계산 | `left=252` (`342-90`), `top=60` (`120-60`), `width=325` (`(487+90)-252`), `height=210` (`(120+150)-60`) |
| T-02 | R-05 | `cx=487, topY=120` 노드에서 `cx=487, topY=350` 노드로 수직 엣지 작성 | `M487 226 V344` (`120+100+6` → `350-6`) |

## 2부. 근거

### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@1b37594 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01~R-06 | `C-01` (`geometry.md:5-67`) | `geometry.md` 전체(67줄) 직접 열람 |
| R-07 | `C-01` (`35-37`), `C-02` (`template.html:143-156`) | `geometry.md` 및 `template.html` 직접 열람 |
| R-08 | `C-02` (`template.html:109-116,138-140,151,209-211`), `C-03` (`SKILL.md:62`) | `template.html`·`SKILL.md` 직접 열람 |
| R-09 | `C-02` (`template.html:117-128`), `C-03` (`SKILL.md:63-71`) | `template.html`·`SKILL.md` 직접 열람 |
| T-01~T-02 | `C-01` (`geometry.md:56-65`) | `geometry.md` 내 Worked example 수치 대조 확인 |

### 2.4 검토 기록
- 방식: 메인 점검 (사용자 요청에 따라 독립 검토 서브에이전트 미실행)
- 대조한 R-ID: R-03, R-05, R-08 (모두 일치)
- 대조하지 않은 R-ID: R-01, R-02, R-04, R-06, R-07, R-09
- 재구현: 미수행
