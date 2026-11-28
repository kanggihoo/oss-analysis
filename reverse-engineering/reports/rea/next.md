---
sha: "2e59f08992271b10bedfe92b1d39fdfa521d2d21"
created: 2026-10-14
updated: 2026-11-28
---

# Next Session Plan: REA

- **상위 개요**: [overview.md](./overview.md)

## 1. 확인한 범위
- [x] `2e59f08`(6.10.1)로 갱신, feature map 20행 + 공유 계약 4
- [x] 진입 분기, family·CLI 등록표, provider registry·router 생성 규칙

## 2. 남은 질문
- [ ] Evidence 모델은 관찰·파생·추론·unknown을 어떻게 구분해 쓰는가 (S1, 7번)
- [ ] 세션의 provider 수명·fallback·snapshot 재사용 (4번)
- [ ] 큰 결과의 budget·paging 규칙 (6번)
- [ ] deferred 기동과 eager 기동의 차이 (1번)
- [ ] 이전 구조도(`60c0880`) 갱신 여부

## 3. 기능 스펙 후보
스펙 범위는 정하지 않았다(이번 요청은 feature map만). 목적(MCP·Evidence 설계 학습) 기준 권장: S1, 1, 2, 4, 6, 7.

## 4. 다음에 볼 파일 및 함수

| 대상 파일 | 심볼 | 확인 목적 |
|---|---|---|
| `src/domain/evidence.ts` | `evidenceSchema` | S1 |
| `src/application/binary/BinarySession.ts` | `BinarySession` (2124줄) | 4번 |
| `src/server/ToolResultDelivery.ts` | `ToolResultDelivery` | 6번 |
| `src/main/deferredRuntime.ts` | `runDeferred` | 1번 |

## 5. 참고
- 빌드·실행 안 함. clone은 full history(shallow 아님).
