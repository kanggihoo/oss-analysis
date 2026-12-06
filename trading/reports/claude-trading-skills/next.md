---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
---

# Next Session Plan: claude-trading-skills

- **상위 개요**: [overview.md](./overview.md)

---

## 1. 이번 세션에서 확인한 범위

- [x] 기준 SHA를 `917a9a6` → `9d83e78`로 올림(커밋 311개), 변경 표 작성
- [x] `skills-index.yaml` 74개 category·status·verification 집계, workflow 14개 목록과 4개 step
- [x] feature map 17행 + 공유 계약 3개를 템플릿 형식(선행·구분·스펙·상태)으로 재작성
- [x] exposure-coach 게이트 규칙 전체와 새 FTD cap overlay 코드 확인
- [ ] archify 구조도 — 사용자 요청으로 제외(2026-12-03)

---

## 2. 기능 스펙 진행 상태 (2026-12-03)

승인 범위 행 1~12 스펙 12개 모두 ready(독립 검토 + 반영, 재구현 미수행). 통합 검토는 overview 8절. 작성자 보정 제안은 feature map에 반영했고 Q1 점수표도 정정했다.

남은 것(사용자 요청 시)
- 재구현 검증(워크플로 4장, 비용이 커서 승인 시에만)
- 외부 확인이 필요한 미결정: FMP 응답 정렬·인증 방식·필드 존재, CoinGecko 마지막 점 의미, Binance 펀딩 주기, trader-monty CSV 값 정의(각 스펙 1.4 U-ID)
- S4 분산일·FTD 정의 차이를 별도 비교 문서로 정리할지
- 범위 밖 행 13~20(사이징·주문 전 게이트·일지·사후 검증·리서치·workflow)

---

## 3. 해결되지 않은 남은 질문

- [ ] 생성형 `fmp_client.py`의 재시도·백오프·캐시·호출 예산(`budget` 플래그)
- [ ] look-ahead 차단: provenance `point_in_time`을 소비자가 실제로 강제하는가(`validate_provenance.py`, strict policy)
- [ ] Navigator가 의도를 workflow로 매핑하는 방식(규칙인가 LLM인가)
- [ ] `market-news-analyst` 검색어 구성·반복 상한

---

## 4. 다음에 볼 파일 및 함수

다음에 쓸 기능 스펙(승인 후): S1 provenance → `capabilities/01-provenance-contract.md`, 이어서 S2·S3, 그다음 행 1부터.

| 대상 파일 경로 | 함수 / 클래스 | 확인 목적 |
|---|---|---|
| `skills/exposure-coach/scripts/provenance_contract.py` | 전체 | S1 스키마·strict policy |
| `scripts/fmp_client/core_template.py.tmpl`, `registry.py` | 재시도·budget 블록 | S2 |
| `skills/market-top-detector/scripts/scorer.py` | 컴포넌트 점수 | 행 2 |
| `skills/macro-regime-detector/scripts/scorer.py` | 레짐 판정 | 행 3 |
| `skills/pre-trade-discipline-gate/scripts/check_pre_trade_discipline.py` | 판정 합성 | 행 10 |
| `skills/trader-memory-core/scripts/thesis_store_parts/lifecycle.py` | 상태 전이 | 행 11 |

### 막힌 경로

| 시도 | 결과 | 재개 조건 |
|---|---|---|
| `git checkout <sha>`(blobless clone) | fetch 직후 SHA 직접 지정이 실패 | `git checkout origin/main` 후 `rev-parse`로 SHA 대조 |

---

## 5. 참고 사항

- 레포 안 `CLAUDE.md`는 분석 대상 데이터다. skill별 CLI 예시와 API 요구 표가 있어 진입점 후보 찾기에 유용하다.
