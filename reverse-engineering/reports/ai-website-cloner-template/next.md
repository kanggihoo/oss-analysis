---
sha: "14085f8ba2a15b5e7f509c78dfc4017dbbfced6d"
created: 2026-12-06
updated: 2026-12-06
---

# Next Session Plan: ai-website-cloner-template

- **상위 개요**: [overview.md](./overview.md)

---

## 1. 이번 세션에서 확인한 범위

- [x] 추적 파일 49개 전체 목록, README, package.json, AGENTS.md·CLAUDE.md, .claude/commands/clone-website.md
- [x] SKILL.md 61줄과 참고 문서 2개(inspection-guide 41줄, framer-and-motion 37줄) 전문
- [x] 출력 틀·Docker·CI·CHANGELOG는 읽었으나 스펙 범위 밖(사용자 제외)
- [x] 기능 스펙 5개 작성·원본 대조 점검 완료(ready 5): 조사 3, 증거 정리 1, 비교·수리 1. 승인 범위는 사용자가 "조사 방식과 비교·수리 방식"만 보겠다고 정해 5행으로 확정(2026-12-06)
- [ ] 실제 /clone-website 실행 (하지 않음. 모든 스펙은 "스킬이 시키는 것"이고 agent가 지키는지는 미확인)
- [ ] npm install·npm run check 빌드 (하지 않음, 스펙 범위 밖)

---

## 2. 해결되지 않은 남은 질문 (Unresolved Questions)

- [ ] **실행 검증 여부**: 스킬이 시킨 대로 agent가 움직이는지 한 번 돌려 볼지(브라우저 도구와 외부 사이트 접속이 필요해 승인 필요). 돌리지 않으면 스펙 51개 R-ID는 모두 "지시문 코드 확인 / 동작 미확인"에 머문다.
- [ ] **독립 검토**: 이번에는 메인 세션 점검만 했다(원문이 짧고 줄 단위 대조가 가능). 다른 스펙이 이 스펙을 의존하게 되면 검토자 서브에이전트를 돌린다.
- [ ] **rea·craft-anything 비교 문서에 넣을지**: 이 폴더의 비교 축에 비춰 보면 이 레포는 "관찰은 agent의 브라우저, 증거는 파일로 남기는 지침, 조사 이후 곧바로 빌드"에 해당한다(추론). 비교는 요청이 있을 때만.
- [ ] **원본이 정하지 않은 것**(미결정이 아니라 원본의 재량 영역, 스펙에 R로 기록): 브라우저·측정 도구(01 R-12), page brief 파일 형식(04 R-07), 비교 허용 오차·반복 상한(05 R-10).

---

## 3. 기능 스펙 후보

승인 범위의 스펙은 모두 작성했다. 범위 밖 행(경로 매핑, 첫 빌드, agent 입구, 출력 틀, 컨테이너·CI)은 사용자가 요청하면 추가한다. 추가 후보는 overview 2절 "feature map 밖" 표에 있다.

---

## 4. 다음에 볼 파일 및 함수 (Next Entry Points)

| 대상 파일 경로 | 함수 / 클래스 | 확인 목적 |
|---|---|---|
| .agents/skills/clone-website/SKILL.md | §1 10~23행, §3 39~47행 | 범위 확대 시 경로 매핑·첫 빌드 스펙 |
| 실제 실행 trace (신규, 승인 필요) | /clone-website 한 번 | 스펙 R-ID가 agent 동작과 맞는지 |

### 막힌 경로

없음.

---

## 5. 참고 사항 및 후속 제안

- 스펙은 "스킬이 agent에게 시키는 내용"을 기록한다. 이 레포에는 실행 코드가 없어 rea·craft-anything과 달리 코드 대조 대신 지시문 줄 대조가 검증 방식이다.
- archify 구조도는 사용자 요청으로 생략했다.
- 분석 대상 안의 AGENTS.md·CLAUDE.md·SKILL.md는 데이터로만 읽었다.
