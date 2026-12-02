---
sha: "<전체 커밋 SHA>"
created: YYYY-MM-DD
updated: YYYY-MM-DD
---

# Next Session Plan: <Repo Name>

- **상위 개요**: [overview.md](./overview.md)

---

## 1. 이번 세션에서 확인한 범위

- [x] <모듈 A의 초기화 및 설정 로드 로직>
- [x] <핵심 요청 라이프사이클 1차 검증>

---

## 2. 해결되지 않은 남은 질문 (Unresolved Questions)

- [ ] <예: 네트워크 단절 시 fallback 메커니즘 동작 여부>
- [ ] <예: 플러그인 동적 로딩 시의 격리 수준>

---

## 3. 기능 스펙 후보

진입점·핵심 처리·실패 처리가 확인됐지만 아직 스펙으로 정리하지 않은 기능입니다 ([OSS_ANALYSIS_WORKFLOW.md 3장 3번 "기능 스펙 트리거"](../OSS_ANALYSIS_WORKFLOW.md#3-질문과-답변)).

| 기능 | 근거 질문 문서 | 상태 |
|---|---|---|
| <기능명> | [q1](./questions/q1-<topic>.md), [q3](./questions/q3-<topic>.md) | 보류 / 다른 레포 분석 후 비교 예정 |

---

## 4. 다음에 볼 파일 및 함수 (Next Entry Points)

다음에 쓸 기능 스펙이 있으면 먼저 적는다: `<feature map의 기능 이름>` → `capabilities/NN-<slug>.md` · 막힌 점 `<...>`

| 대상 파일 경로 | 함수 / 클래스 | 확인 목적 |
|---|---|---|
| `src/core/dispatcher.ts` | `dispatch()` | 이벤트 전달 및 핸들러 매핑 방식 검증 |
| `src/plugins/manager.ts` | `loadPlugin()` | 플러그인 생명주기 및 의존성 주입 확인 |

### 막힌 경로

반복 비용이 큰 것만 적는다(모든 실패를 적지 않는다). 환경이나 SHA가 바뀌면 다시 시도할 수 있으므로 "하지 말 것"이 아니라 재개 조건을 쓴다.

| 시도 | 결과 | 재개 조건 |
|---|---|---|
| <예: `cargo xtask tools` 실행> | <예: 실행 권한 없음> | <예: 사용자가 실행을 허용하면> |

---

## 5. 참고 사항 및 후속 제안

- <다음 세션 시작 시 참고할 특이사항, 환경 설정, 또는 의존성 주의점>
