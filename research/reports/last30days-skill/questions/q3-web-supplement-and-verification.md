---
repo: last30days-skill
sha: 331025e662756ca51e86dfddcf59969f6dba25a0
---

# Q3. 웹 보강 검색(Step 2)과 출력 전 검증(`PRE-PRESENT SELF-CHECK`)은 어떻게 동작하나?

## 1. 웹 보강 검색 (`Step 2` ~ `Step 2.5`) [코드 확인]

- **실행 조건**: 호스트 세션에 자체 웹 검색 도구가 있을 때만 실행한다. 웹 검색 도구가 없거나 트렌드 발굴(`--discover`) 경로면 건너뛴다. (`references/research-runbook.md:677`)
- **예산과 범위**: **2~3회**만 검색한다(기본 3회, 엔진 결과가 80개 이상이고 주제가 좁으면 2회, 최대 3회 상한). `reddit.com`, `x.com`, `twitter.com`은 제외하고 블로그·뉴스·튜토리얼·공식 문서·GitHub만 보강한다. (`references/research-runbook.md:679-713`)
- **원본 파일 첨부 (`Step 2.5`)**: 엔진이 저장한 원본 `.md` 파일(`[last30days] Saved output to {path}`) 끝에 `## WebSearch Supplemental Results` 섹션을 추가해 `- **{Publisher}** ({url}) — {요약}` 형식으로 기록한다. 저장 디렉토리가 비어 저장이 꺼진 경우만 생략한다. (`references/research-runbook.md:734-764`)

## 2. 출력 전 검증 (`PRE-PRESENT SELF-CHECK`)의 성격 [코드 확인]

- **형식·근거 충실도 검증**: `PRE-PRESENT SELF-CHECK`는 보고서 형식(`LAW 1~11`), 인용 규칙, 원문 충실도(없는 사실 지어내기 금지)를 점검하는 단계이지, 내용이 부실하다고 웹 검색을 자동으로 다시 돌리는 재시도 루프가 아니다. (`SKILL.md:202-216`)
- **주요 점검 항목**:
  - 본문 `##`/`###` 헤더 금지(비교 템플릿 예외), em/en 대시(`—`/`–`) 금지 (`SKILL.md:171-173, 206`)
  - `## Ranked Evidence Clusters`의 원시 점수 튜플이나 `Uncertainty:` 태그 노출 시 즉시 재생성 (`SKILL.md:177`)
  - `Nothing solid this window` 결과일 때 임의 재시도·주제 창작 금지 (`SKILL.md:179`, `references/discovery.md:83`)
  - 위반 발견 시 **최대 1회 재생성** (`SKILL.md:204, 216`)

## 3. 사용자 요청 기반 심층 재조사·재검증 (`followups.md`) [코드 확인]

- 보고서 출력 후 사용자가 직접 요청할 때만 추가 수집이 일어난다:
  - **`--drill`**: 특정 클러스터의 소스만 깊은 깊이(`deep`)로 다시 수집해 기존 근거와 병합한다. (`references/followups.md:24`)
  - **`--verify-freshness`**: 근거가 있는 항목만 시점 재조회(point-refetch)해 최신 여부를 다시 검증한다. (`references/followups.md:25`)
