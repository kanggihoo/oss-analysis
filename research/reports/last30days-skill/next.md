---
sha: "2107c767942af0e3b15c387f6ef3509179c5e91d"
created: 2026-11-23
updated: 2026-11-30
---

# 다음 작업

- 승인 범위(5·6·8·11행) 스펙 작성 완료: ready 1(5) / draft 3(6·8·11).
- 남은 미결정
  - x-collection U-01: browser·sidecar·CDP의 cookie 읽기 절차(2행 코드). U-02: grok audit fixture 세부 판정(`grok_audit.py`).
  - trend-discovery U-01: 정규화·점수·dedupe 하위 규칙(7행 스펙 필요).
  - research-store U-01: 같은 초에 생성된 run의 `last_status` 순서(`store.py` `list_topics`).
- 원본 대조가 부분적이다(각 스펙 2.4). x-collection은 검토 반영 후 재검토하지 않았다.
- 미수행: 구조도(archify), 재구현 검증, Q1~Q4의 새 SHA 재확인.
