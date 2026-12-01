---
sha: "2107c767942af0e3b15c387f6ef3509179c5e91d"
created: 2026-11-23
updated: 2026-12-01
---

# 다음 작업

- 사용자의 주 관심은 X·Reddit 정보 수집 workflow다(2026-12-01 확인). 5·6행 작업을 먼저 하고, 2·4행은 이 흐름에 필요한 부분(cookie 동의, handle·subreddit 해석)을 우선한다.
- 승인 범위(2·4·5·6·8·11행) 스펙 작성: ready 1(5) / draft 5(2·4·6·8·11).
- 남은 미결정
  - onboarding-doctor: 미결정 없음(2026-12-01 해소). R-35~R-47 원본 대조와 독립 검토 후 `ready` 판정.
  - resolve-planning U-01~U-04: person 조회 module, `jobs_story.py`·`job_boilerplate.py`·board 탐색, 회사 상장·이름 선택과 Yahoo backup, `company_names.py` helper.
  - x-collection U-01: browser·sidecar·CDP의 cookie 읽기 절차. onboarding-doctor R-14~R-20에 근거가 생겼고 x-collection에는 아직 반영하지 않았다(sidecar·CDP까지 덮는지 대조 필요). U-02: grok audit fixture 세부 판정(`grok_audit.py`).
  - trend-discovery U-01: 정규화·점수·dedupe 하위 규칙(7행 스펙 필요).
  - research-store U-01: 같은 초에 생성된 run의 `last_status` 순서(`store.py` `list_topics`).
- 2·4행 스펙의 독립 검토 미수행. 원본 대조가 부분적이다(각 스펙 2.4). x-collection은 검토 반영 후 재검토하지 않았다.
- 미수행: 구조도(archify), 재구현 검증, Q1~Q4의 새 SHA 재확인.
- 사용자 결정 대기: resolve-planning의 R-33~R-40(채용 signal 분석, 특허 수집)을 별도 행으로 분리할지.
