---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
---

# Next Session Plan: tinyauth

- **상위 개요**: [overview.md](./overview.md)

---

## 1. 이번 세션에서 확인한 범위

- [x] 2장 1·2번만: clone(`6dfdcf0`, clean), LICENSE(AGPL-3.0), tokei, `git ls-files`·README·AGENTS.md 훑기. 코드 본문은 열지 않았다.

---

## 2. 해결되지 않은 남은 질문 (Unresolved Questions)

- [ ] **분석 목적**: 미정. 정해야 feature map 세밀도가 정해진다.
- [x] 4행(label provider)은 Docker만 권장, Kubernetes(`kubernetes_*.go`)는 제외로 사용자와 합의(2026-11-20). 스펙 범위 승인 때 확정.
- [ ] 같은 목적의 주제 폴더가 없어 루트에 뒀다(`security/`는 취약점 스캐너용이라 안 맞음). 주제 폴더로 옮길지.

---

## 3. 기능 스펙 후보

진입점·핵심 처리·실패 처리가 확인됐지만 아직 스펙으로 정리하지 않은 기능입니다 ([OSS_ANALYSIS_WORKFLOW.md 3장 3번 "기능 스펙 트리거"](../../OSS_ANALYSIS_WORKFLOW.md#3-질문과-답변)).

| 기능 | 근거 질문 문서 | 상태 |
|---|---|---|
| <기능명> | [q1](./questions/q1-<topic>.md), [q3](./questions/q3-<topic>.md) | 보류 / 다른 레포 분석 후 비교 예정 |

---

## 4. 다음에 볼 파일 및 함수 (Next Entry Points)

다음에 쓸 기능 스펙이 있으면 먼저 적는다: `<feature map의 기능 이름>` → `capabilities/<slug>.md` · 막힌 점 `<...>`

| 대상 파일 경로 | 함수 / 클래스 | 확인 목적 |
|---|---|---|
| `cmd/tinyauth/tinyauth.go` | 진입점 | 서버 부팅·서브커맨드 등록 |
| `internal/controller/proxy_controller.go` | proxy 인증 응답 | forward_auth/ext_authz/auth_request 처리 |
| `internal/service/oidc_service.go` | OIDC provider | 토큰·세션·consent |

### 막힌 경로

반복 비용이 큰 것만 적는다(모든 실패를 적지 않는다). 환경이나 SHA가 바뀌면 다시 시도할 수 있으므로 "하지 말 것"이 아니라 재개 조건을 쓴다.

| 시도 | 결과 | 재개 조건 |
|---|---|---|
| 없음 | — | — |

---

## 5. 참고 사항 및 후속 제안

- 다음은 2장 3~4번(좁혀 읽기 → feature map). 시작 전에 분석 목적을 받는다.

## 6. 2026-11-20 스펙 진행

- 사용자 승인 범위: feature map 1~12, 4는 Docker만. 13·14 및 Kubernetes 제외.
- 12개 스펙 초안 작성 및 고위험 분기 교차 검토. 모두 draft; 통합 검토와 선행 관계 확정, 원본 대조 후 ready 승격 필요.
- 남은 미결정: bootstrap과 Docker label의 외부 paerser 복합 파싱 경계, OIDC 중복 client ID 선택. 외부 paerser 고정 버전 소스는 각 문서에 기록. 재구현·실행 검증 미수행.
