---
sha: "46dde54f521b4a21ee2c1ce2540cbed0a962b7a6"
created: 2026-11-20
updated: 2026-11-20
---

# Next Session Plan: paperclip

- **상위 개요**: [overview.md](./overview.md)

---

## 1. 이번 세션에서 확인한 범위

- [x] clone, 기준 SHA `46dde54`, 라이선스(MIT, 하위 LICENSE 6개 모두 MIT)
- [x] feature map 30행(핵심 27 / 부속 3), 공유 계약 7. subagent 4개가 영역별 진입점을 열었고, 메인 세션이 대표 심볼 40개를 grep으로 재확인
- [x] 구조도 `diagrams/structure.html`(archify 자동 검사 4개 통과, 시각 검토 안 함)
- [x] 분석 목적·스펙 범위(2026-11-20 사용자 지정, 21행 추가)
- [x] 기능 스펙 18개 `draft`(공유 계약 4 + 승인 14행). Sonnet subagent 작성, 메인이 스펙마다 표본 대조(각 2.4). 통합 검토와 대표 흐름은 overview 2절 "스펙 통합 검토"

---

## 2. 해결되지 않은 남은 질문 (Unresolved Questions)

- [x] 에이전트가 run 결과를 이슈에 남기는 경로 → 에이전트의 REST·MCP 호출과 서버의 완료 댓글 둘 다(`run-lifecycle.md` R-13)
- [x] 이슈 Retry route 위치 → `server/src/routes/issues.ts:10053`(`recovery.md` R-60)
- [ ] `app.ts`가 `heartbeatService`를 여러 번 만드는데 메모리 상태(`activeRunExecutions` 등)가 갈라지는지
- [ ] `acpx_local`과 ACP engine의 관계 → claude·codex·gemini·kimi의 기본 경로가 ACP engine이다(`adapters.md` R-10). engine 내부는 미독(`adapters.md` U-01)
- [ ] 스펙별 미결정 합계 99건(각 스펙 1.4 표). 대부분 "읽지 않은 함수"라 읽어서 닫을 수 있다

---

## 3. 기능 스펙 후보

overview 2절 "스펙 통합 검토"의 새 행 후보 9개. 학습 목적에 가장 가까운 것은 ACP engine(주요 adapter의 기본 실행 경로), trust preset·권한 grant 모델(에이전트별 권한 차등), 질문 응답 outbox·Ask-first 승인 수명주기(사람↔에이전트 왕복)다.

---

## 4. 다음에 볼 파일 및 함수 (Next Entry Points)

`ready`로 올리려면 각 스펙의 U-ID를 닫고 독립 검토(워크플로 4장 5번, 의존 대상인 C2·C4·C5·C6·11·12행 우선)를 돌린다.

| 대상 파일 경로 | 함수 / 클래스 | 확인 목적 |
|---|---|---|
| `packages/adapter-utils/src/acpx-engine/execute.ts` | `execute` | ACP engine 실행·세션·취소 (`adapters.md` U-01) |
| `server/src/services/trust-preset-resolver.ts` | 전체 | low-trust 판정 (`actor-authz.md` U-03, `task-coordination.md`) |
| `server/src/modules/wake-queue/application/use-cases.ts` | `promoteDeferredWake` 이후 | release 후 승격 후반 (`wake-queue.md` U-02) |
| `server/src/services/heartbeat/run-completion.ts` | failed 경로의 댓글 | 실패 run의 서버 댓글 여부 (`run-lifecycle.md` U-04) |
| `server/src/services/tool-gateway.ts` | `executeApprovedAgentInvocation` | 승인 후 실행 단계 (`tool-governance.md` U-08) |

### 막힌 경로

없음. 의존성 설치·빌드·실행은 하지 않았다.

---

## 5. 참고 사항 및 후속 제안

- repo 자체에 제품 feature map(`maps/feature-map/`)과 agent access map(`maps/agent-access-map/`)이 같은 capability ID로 있다. 스펙을 쓸 때 행 경계를 맞추는 데 쓸 수 있다(후보 근거, 코드로 확인 필요).
- repo의 `AGENTS.md`와 `.agents/skills/`는 Paperclip 개발자용 지침이라 따르지 않았다.
- 규모가 커서(TS 약 264만 줄) 스펙을 쓸 때 큰 파일(`routes/issues.ts`, `services/issues.ts`, `native-session-executor.ts`)은 함수 단위로 읽는다.
