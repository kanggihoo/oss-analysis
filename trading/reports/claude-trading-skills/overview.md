---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-11-22
updated: 2026-12-03
summary: "AI 매매 위임 대신 사람의 시장 점검·리스크 관리·거래 계획·매매일지를 구조화하는 Claude 스킬·Python 계산 툴킷"
tags: [trading-workflow, risk-management, trading-journal, market-review, agent-skill]
sources:
  - README.md
  - CLAUDE.md
  - skills-index.yaml
  - workflows/README.md
  - workflows/market-regime-daily.yaml
  - workflows/swing-opportunity-daily.yaml
  - workflows/trade-memory-loop.yaml
  - workflows/multi-asset-opportunity-daily.yaml
  - config/price-bars-consumers.yaml
  - config/provider-contracts/
  - scripts/run_market_regime_daily.py
  - scripts/generate_fmp_client.py
  - scripts/generate_price_bars.py
  - scripts/price_bars/price_bars.py
  - scripts/provider_contracts.py
  - scripts/install_launchd.py
  - skills/exposure-coach/scripts/calculate_exposure.py
  - skills/exposure-coach/scripts/provenance_contract.py
  - skills/exposure-coach/SKILL.md
  - skills/market-breadth-analyzer/scripts/csv_client.py
  - skills/uptrend-analyzer/scripts/data_fetcher.py
  - skills/crypto-regime-analyzer/scripts/scorer.py
  - skills/crypto-regime-analyzer/scripts/data_client.py
  - skills/vcp-screener/scripts/scorer.py
  - skills/breakout-trade-planner/scripts/order_builder.py
  - skills/pre-trade-discipline-gate/scripts/check_pre_trade_discipline.py
  - skills/trader-memory-core/scripts/thesis_store.py
  - skills/signal-postmortem/SKILL.md
  - skills/market-news-analyst/SKILL.md
---

# claude-trading-skills — 개요

## 1. 기본 정보

- URL: https://github.com/tradermonty/claude-trading-skills
- 기준: `9d83e780186940c9e2fff093c8eb5aa9a76ad2c2` (main, 커밋 2026-12-02). 2026-12-03 `origin/main` fetch 후 detached HEAD, 작업트리 clean (Git 확인). [repo-metadata](../../artifacts/claude-trading-skills/repo-metadata.txt), `repos.lock.tsv`와 일치.
- 분석 목적: 업비트·키움 기반 개인 AI 트레이딩 시스템 설계 참고([GUIDE](../../GUIDE.md) Q1~Q7). 스펙은 "시장 게이트 → 종목 판단 → 일지·사후 검증" 구성의 **시장 게이트·리스크 규율·메모리 계층**을 우리 시스템에 다시 만드는 재료로 쓴다. feature map 세밀도도 이 기준으로 정했다(시장 레짐·게이트·일지는 세분, 미국 종목 스크리너·배당·전략 연구는 패밀리 한 행).
- 라이선스: MIT, Copyright 2026 TraderMonty — `LICENSE:1` (코드 확인). `skills/*/` 아래 하위 LICENSE 파일은 없다(`ls skills/*/LICENSE*` 0건, 코드 확인).
- 분석 대상 제품: 단일 저장소. `skills/<id>/` 74개(skill 하나가 배포 단위, `skill-packages/*.skill` ZIP으로도 배포), `workflows/*.yaml` 14개, `skillsets/*.yaml` 6개, 저장소 운영 스크립트 `scripts/`, 문서 사이트 `docs/`(Jekyll). 별도 서버·웹 앱 배포 입구는 없다(추적 파일 2,683개 목록 확인, 코드 확인).
- 언어·대상 시장: Python(`pyproject.toml` `requires-python >=3.11.5,<3.14`). **미국 주식·ETF 중심**(FMP·FINVIZ·Alpaca), 코인은 `crypto-regime-analyzer` 하나. 한국 시장(KRX·키움·업비트) 코드는 없다(이전 기준에서 `grep -i 'upbit|kiwoom|krx'` 0건, 새 기준에서 추가된 skill 없음 · 코드 확인).
- 스펙 범위: **2026-12-03 사용자 승인: 행 1~12 (A 시장 게이트 1~6, B 종목 점수 7~12)**. 스펙 내용은 "점수 산정 기준, 점수에 필요한 데이터, 점수 내는 과정"으로 한정하고 리포트 생성·CLI 출력 형식·테스트는 제외한다. 공유 계약 S1~S3은 별도 스펙 없이 각 스펙의 데이터 절에 필요한 만큼만 쓴다. 제외: 13~20(사용자 범위: 점수 산정만), 21~23(부속).
- 구조도: 사용자 요청으로 이번 작업에서 archify 시각화는 하지 않았다(2026-12-03). 3절은 글 해설만 둔다.
- 실행 한계: 설치·실행·외부 API 호출 없이 코드와 Git만 읽었다(GUIDE 2.2).

### 이전 기준 대비 변경

| 영역 | 이전 `917a9a6`(2026-11-21) → 현재 `9d83e78`(2026-12-02), 커밋 311개 | 근거·검증 |
|---|---|---|
| skill 구성 | 74개·category 9개·workflow 14개 그대로. 새 skill·삭제 없음 | `skills-index.yaml` 집계, `git diff --name-status` · 코드 확인 |
| exposure 게이트 | ftd-detector의 `market_status`를 가중평균에 넣지 않고 **상한(cap) overlay**로 적용. 조정장 20%, FTD 후 5세션 미만 40%·15세션 미만 60%·그 이상 80%, 조정장이면 NEW_ENTRY_ALLOWED → REDUCE_ONLY | `calculate_exposure.py:443-575` `apply_market_status_overlay()` · 코드 확인 |
| VCP 스크리너 | setup 후보 tier·순위, `--universe-us`, 당일 돌파 표시, Minervini 2021 recall 벤치마크 추가 | `skills/vcp-screener/scripts/calculators/setup_*.py`, `eval_minervini_recall.py` · 파일 존재만 확인 |
| 주문 전 게이트 | 승인 규칙 준수 사후 검토(`review_rule_adherence.py`) 추가 | 파일 존재·SKILL.md diff · 코드 확인(존재), 로직 미확인 |
| thesis 일지 | 저장소 파일 잠금(`thesis_store_parts/locking.py`) 추가 | 파일 존재 · 코드 확인(존재) |
| 데이터 계약 | FMP 응답 계약 v1→v2, CoinGecko 계약 3개·canary CI 추가, 일부 skill에 생성형 `fmp_client.py`·`_price_bars.py` 추가 | `config/provider-contracts/`, `config/price-bars-consumers.yaml` · 코드 확인 |
| 기타 | ftd 중복 날짜 제거, canslim 음수 EPS 처리, downtrend 쌍 검증 수정, 의존성 bump | 커밋 메시지 · 미확인(본문 안 읽음) |

---

## 2. 프로젝트 개요

**판단 주체가 LLM도 코드도 아닌 "사람"인 workflow toolkit이다.** README가 목표를 "매수·매도 결정을 AI에 넘기는 것이 아니라 시장 점검·리스크 관리·거래 계획·일지를 구조화하는 것"이라고 적는다(`README.md:11`, 코드 확인: 문구). skill 하나는 Claude가 읽는 `SKILL.md`(절차·판단 기준)와 계산용 `scripts/`로 이뤄진다. 스크립트가 점수·상한·사이징을 결정적으로 계산하고, Claude는 스크립트를 돌리고 해석·보고한다. 최종 결정은 workflow manifest의 `decision_gate: true` 단계와 `manual_review` 체크리스트에서 사람에게 넘어간다(`workflows/README.md` "How to read a manifest", 코드 확인).

| 확인 | 결과 | 근거 | 검증 |
|---|---|---|---|
| Python이 LLM SDK를 호출하는가 | 매매 skill은 없음. 예외는 저장소 운영용 `scripts/claude_cli.py`(skill 자동 개선·생성 루프, 행 23)와 `dual-axis-skill-reviewer`의 선택적 LLM 축 | 이전 기준 `anthropic`·`openai` import grep 0건, 새 파일 `scripts/claude_cli.py` | 코드 확인(존재), 호출 방식 미확인 |
| 주문 제출 코드 | 없음. `breakout-trade-planner`가 Alpaca bracket **템플릿 dict**만 만든다 | `skills/breakout-trade-planner/scripts/order_builder.py:1-6` | 코드 확인 |
| skill 간 연결 | 공유 런타임 없이 **파일 아티팩트(JSON·YAML)**. manifest의 `produces`/`consumes`가 계약 | `workflows/market-regime-daily.yaml` step 1~4 | 코드 확인 |
| 스케줄 | 매매 판단은 수동 실행(manifest `cadence`는 안내). launchd job 4개는 skill 개선·생성·heartbeat용 | `scripts/install_launchd.py:15-20` `LABELS` | 코드 확인 |

### Feature map

GUIDE 목적(데이터·판단·메모리)에 닿는 시장 레짐·게이트·일지 영역은 skill 단위로 나누고, 미국 종목 스크리너·배당·전략 연구·저장소 운영은 패밀리 한 행으로 묶었다. 74개 skill 전부가 아래 행 중 하나에 들어간다.

| # | 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|---|
| 1 | 시장 폭·상승 추세 점수 | 작성자 공개 CSV → breadth 6개·uptrend 5개 컴포넌트 점수 → skill 점수(0~100). 차트 이미지 해석은 19행 | `skills/market-breadth-analyzer/scripts/scorer.py:30-37`, `calculators/`, `csv_client.py:22-24`; `skills/uptrend-analyzer/scripts/scorer.py:35-41`, `calculators/`, `data_fetcher.py:22-26` | 없음 | 핵심(A) | [01-market-breadth-uptrend](capabilities/01-market-breadth-uptrend.md) · ready | 가중치·URL 코드 확인, 구간표 docstring |
| 2 | 천장 위험 점수 | FMP 지수·ETF·VIX + WebSearch 인자 → 6개 컴포넌트 → 천장 위험 점수(높을수록 위험) | `skills/market-top-detector/scripts/scorer.py:26-47`, `calculators/`, `market_top_detector.py` | 없음 | 핵심(A) | [02-top-risk](capabilities/02-top-risk.md) · ready | 가중치 코드 확인, 구간표 docstring |
| 3 | FTD·시장 상태 | FMP S&P·NASDAQ 일봉 → 조정·반등·FTD·압박 상태 기계 → `market_status`, 품질 점수. 분산일 모니터(IBD)도 포함하지만 IBD JSON을 읽는 skill·workflow는 없다(독립 CLI, 03 스펙 R-28) | `skills/ftd-detector/scripts/rally_tracker.py:76-113`, `post_ftd_monitor.py`, `ftd_detector.py`; `skills/ibd-distribution-day-monitor/scripts/ibd_monitor.py` | 없음 | 핵심(A) | [03-ftd-market-status](capabilities/03-ftd-market-status.md) · ready | 상수 코드 확인 |
| 4 | 매크로 레짐 | ETF 비율 6개·국채 금리차 → 전환 신호 점수 → 5개 레짐 분류 | `skills/macro-regime-detector/scripts/scorer.py:29-36`, `calculators/` | 없음 | 핵심(A) | [04-macro-regime](capabilities/04-macro-regime.md) · ready | 가중치 코드 확인 |
| 5 | **노출 게이트** | 1~4행과 institutional·sector·theme 보고서 → composite, 상한 %, 권고, 확신도, FTD 상한 overlay. institutional 입력은 생산자 출력 형식이 맞지 않아 실질적으로 항상 누락(05 스펙 2.1). 소비자: 16행은 `recommendation`만 읽음, 20행 runner는 overlay·sector·regime 없이 일부 함수만 호출 | `skills/exposure-coach/scripts/calculate_exposure.py:24-45, 121-652` | 1, 2, 3, 4 | 핵심(A) | [05-exposure-gate](capabilities/05-exposure-gate.md) · ready | 코드 확인 |
| 6 | 코인 레짐 | CoinGecko·Binance 펀딩비 → 6개 컴포넌트 → 코인 레짐 점수·구간 | `skills/crypto-regime-analyzer/scripts/scorer.py:27-86`, `calculators/`, `data_client.py` | 없음 | 핵심(A) | [06-crypto-regime](capabilities/06-crypto-regime.md) · ready | 가중치·가용성 코드 확인 |
| 7 | VCP 종목 점수 | OHLCV·quote·SPY 260봉·S&P 구성 종목(또는 FMP company-screener) → VCP 5개 컴포넌트 점수·state cap, setup tier 순위. 소비자: 15행 breakout-trade-planner | `skills/vcp-screener/scripts/scorer.py:35-41`, `calculators/`, `screen_vcp.py` | 없음 | 핵심(B) | [07-vcp-score](capabilities/07-vcp-score.md) · ready | 가중치 코드 확인 |
| 8 | CANSLIM 종목 점수 | FMP 재무·시세(+FINVIZ) → C·A·N·S·L·I·M 컴포넌트 점수 | `skills/canslim-screener/scripts/scorer.py`, `calculators/`, `screen_canslim.py` | 없음 | 핵심(B) | [08-canslim-score](capabilities/08-canslim-score.md) · ready | 파일 존재만 |
| 9 | 테마 점수 | ETF·FINVIZ 성과·uptrend → 테마 heat·lifecycle·방향 | `skills/theme-detector/scripts/scorer.py`, `calculators/heat_calculator.py`, `lifecycle_calculator.py`, `theme_detector.py`, `theme_matcher.py`, `leadership.py`, `theme_history.py` | 없음 | 핵심(B) | [09-theme-score](capabilities/09-theme-score.md) · ready | 파일 존재만 |
| 10 | 실적 반응·PEAD 점수 | 실적 발표 후 갭·추세·거래량 5요소 점수 → PEAD 눌림·돌파 신호. PEAD Mode B가 earnings-trade-analyzer JSON을 소비(`screen_pead.py:838-887`) | `skills/earnings-trade-analyzer/scripts/scorer.py`, `analyze_earnings_trades.py`; `skills/pead-screener/scripts/scorer.py`, `screen_pead.py` | 없음 | 핵심(B) | [10-earnings-pead-score](capabilities/10-earnings-pead-score.md) · ready | 파일 존재만 |
| 11 | 포물선 공매도 후보 점수 | 5요소 가중 점수 → A~D 등급, 무효화 규칙·state cap(Phase 1 스크리닝만) | `skills/parabolic-short-trade-planner/scripts/parabolic_scorer.py`, `screen_parabolic.py`, `invalidation_rules.py`, `state_caps.py` | 없음 | 핵심(B) | [11-parabolic-short-score](capabilities/11-parabolic-short-score.md) · ready | CLAUDE.md 설명·파일 존재 |
| 12 | 가설 카드 순위 | objective·strategy_context·constraints·market_context·거래기록 bundle → LLM이 카드와 6개 컴포넌트 점수(1~5) 작성 → 코드가 가중합 재계산·정렬·guardrail. macro·theme 산출물을 bundle로 옮기는 코드는 없다 | `skills/trade-hypothesis-ideator/scripts/run_hypothesis_ideator.py`, `pipeline/ranking.py` | 없음 | 핵심(B) | [12-hypothesis-ranking](capabilities/12-hypothesis-ranking.md) · ready | 파일 존재만 |
| 13 | 기타 스윙 스크리너 | Stockbee momentum burst·exhaustion hammer, FINVIZ 스크리너 | `skills/stockbee-momentum-burst-screener/scripts/screen_momentum_burst.py`, `finviz-screener` | 없음 | 핵심 | 미작성(범위 밖) | 파일 존재만 |
| 14 | 리스크 서킷·사이징 | 연속 손실·낙폭 서킷, 고정비율·ATR·Kelly·선물 사이징 | `skills/drawdown-circuit-breaker/scripts/check_circuit_breaker.py`, `skills/position-sizer/scripts/position_sizer.py` | 17 | 핵심 | 미작성(범위 밖) | 파일 존재만 |
| 15 | 거래 계획·주문 템플릿 | 돌파 후보 Alpaca bracket 템플릿(제출 안 함), 공매도 장전 계획·장중 트리거 | `skills/breakout-trade-planner/scripts/order_builder.py:1-6`, `skills/parabolic-short-trade-planner/scripts/generate_pre_market_plan.py` | 7, 11, 14 | 핵심 | 미작성(범위 밖) | 헤더 코드 확인 |
| 16 | 주문 전 규율 게이트 | 체크리스트 + 레짐·서킷·thesis → GO / NO_ACTIONABLE_ORDERS / REVIEW_REQUIRED / NO_GO | `skills/pre-trade-discipline-gate/scripts/check_pre_trade_discipline.py:1-7, 45-48` | 5, 14, 17 | 핵심 | 미작성(범위 밖) | 판정 등급 코드 확인 |
| 17 | thesis 일지 | IDEA→ENTRY_READY→ACTIVE→PARTIALLY_CLOSED→CLOSED/INVALIDATED, postmortem | `skills/trader-memory-core/scripts/thesis_store.py:32-64`, `trader_memory_cli.py` | 없음 | 핵심 | 미작성(범위 밖) | 상태 목록 코드 확인 |
| 18 | 사후 검증·성과 코칭 | 신호 vs 실현 수익, 거래 과정 코칭, 주간 digest | `skills/signal-postmortem/scripts/postmortem_analyzer.py`, `trade-performance-coach` | 17 | 핵심 | 미작성(범위 밖) | 파일 존재만 |
| 19 | LLM 리서치·차트 해석 | SKILL.md 절차로 WebSearch·차트 이미지 해석 | `skills/market-news-analyst/SKILL.md:42-48` 등 8개 | 없음 | 핵심 | 미작성(범위 밖) | 문구 확인 |
| 20 | workflow 실행·추천·replay | manifest, Navigator, 오프라인 runner | `workflows/*.yaml`, `scripts/run_market_regime_daily.py:1-55` | 5 | 핵심 | 미작성(범위 밖) | 헤더 코드 확인 |
| 21 | 전략 연구·백테스트 | edge 파이프라인, 백테스트 | `skills/edge-pipeline-orchestrator/scripts/orchestrate_edge_pipeline.py` | 없음 | 부속 | 미작성(부속) | 파일 존재만 |
| 22 | 배당·코어·기타 위성 전략 | Kanchi 배당, Alpaca 포지션, 페어·옵션·기관 수급·COT | `skills/portfolio-manager/scripts/normalize_alpaca_positions.py` 등 | 없음 | 부속 | 미작성(부속) | 파일 존재만 |
| 23 | 저장소 운영 | skill 자동 개선·생성 루프, launchd, docs, 패키징 | `scripts/install_launchd.py:15-20`, `scripts/claude_cli.py` | 없음 | 부속 | 미작성(부속) | LABELS 코드 확인 |

스펙 작성 뒤 작성자 보정 제안을 반영했다(5행은 9행 theme JSON도 읽지만 읽는 형식을 05 스펙이 자체 정의하므로 번호 순서 규칙상 `depends`에 넣지 않음, 3·5·7·10·12행 경계, S1 보충, S4 후보). 2026-12-03 범위 결정에 따라 점수 산정 skill을 skill(또는 같은 파이프라인 쌍) 단위로 나눠 다시 매겼다(1~12). 이전 판의 "시장 레짐" 묶음을 1~4로 나눴고, 종목 점수 skill(7~12)을 새 행으로 뺐다. 23행으로 20을 넘지만 13~23은 범위 밖이라 더 묶지 않았다.

**공유 계약**

| 계약 | 쓰는 기능 | 진입점·처음 읽을 코드 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|
| S1 입력 출처·시점(provenance) 스키마 1.0 | 1, 5 (market-breadth·uptrend·exposure 3개 skill에 같은 파일 복제). macro-regime-detector는 provenance·evaluation_coverage를 내지 않아 exposure가 legacy 입력으로 받음(04 스펙). breadth·uptrend는 `evaluation_coverage.verdict`가 complete가 아니면 exposure가 입력 전체를 버림(`skills/exposure-coach/scripts/evaluation_coverage.py:58-65`) | `skills/exposure-coach/scripts/provenance_contract.py:1-38`(필수 필드: provider, endpoint, retrieved_at, as_of, timezone, adjusted, point_in_time, survivorship_free, corporate_actions_handled), `scripts/validate_provenance.py` | 미작성(각 스펙 데이터 절에 포함) | 필드 목록 코드 확인, 정책 미확인 |
| S2 데이터 client·응답 계약 | 1~4, 6~11, 22 | 생성형 `skills/*/scripts/fmp_client.py` 30개(`scripts/generate_fmp_client.py:1-20`, 원본 `scripts/fmp_client/`), `_price_bars.py` 8개(`scripts/price_bars/price_bars.py:1-40`, 결측을 0으로 바꾸지 않음), 응답 계약 `config/provider-contracts/{fmp,coingecko,trader-monty}/` + `scripts/provider_contracts.py` | 미작성(각 스펙 데이터 절에 포함) | 생성 방식·price_bars 규칙 코드 확인, 재시도·캐시 미확인 |
| S3 workflow manifest 스키마 | 20, 그리고 manifest에 등장하는 모든 skill | `workflows/README.md`(필드: cadence, required_skills, artifacts, steps, decision_gate, manual_review), `scripts/validate_*.py`, `docs/dev/metadata-and-workflow-schema.md` | 미작성(범위 밖) | README 문구 코드 확인, validator 미확인 |


| S4 분산일·FTD 정의(후보) | 2, 3 | 같은 이름의 규칙이 세 곳에 따로 구현됨: market-top-detector(정체일 0.5, 반등 무효화 없음, 내장 FTD 1.5%·Day 4~7), ftd-detector `rally_tracker.py`·IBD `distribution_day_tracker.py`(25세션 만료·5% 반등 무효화, FTD 1.25%·Day 4~10) | 미작성(02·03 스펙에 각각 기술) | 코드 확인(02·03 작성자 보고) |

**대조한 범위와 미탐색 영역**
- 대조: README·CLAUDE.md(API 요구 표, skill 설명), `skills-index.yaml` 74개 전부(category·status·integrations 집계), `workflows/README.md` 표 14개, workflow 4개 step 목록, `config/` 목록, `scripts/` 목록, 위 표에서 줄 번호를 단 파일.
- 문서와 구현의 차이: CLAUDE.md는 "모든 API 스크립트가 rate limit 재시도"를 쓰지만 공통 client 밖 skill별 구현은 확인하지 않았다(미확인). `status: production`은 정확성 보증이 아니라고 레포 스스로 적는다(CLAUDE.md "Production Verification Metadata"). `empirical_validation`은 54개 `not_verified`, 9개 `not_applicable`, 11개 값 없음(index 집계, 코드 확인).
- 미탐색: 1·2·3·5행의 컴포넌트 점수식, `fmp_client` 재시도·캐시·look-ahead, Navigator 추천 로직, 13행 SKILL.md 본문 대부분, 15~17행 내부, `docs/`, 테스트, `examples/`.

---

## 3. 구조와 그림 해설

archify 구조도는 사용자 요청으로 만들지 않았다. 아래는 글 해설이다.

**읽는 순서**
1. `workflows/market-regime-daily.yaml` — 하루 판단이 어떤 skill을 어떤 순서로 부르고 어디서 사람이 정하는지.
2. `skills/exposure-coach/scripts/calculate_exposure.py` — 게이트의 숫자 규칙 전체.
3. `skills/exposure-coach/scripts/provenance_contract.py` → 1~4행 skill의 `main` — 입력 보고서가 어떻게 만들어지는지.
4. `workflows/swing-opportunity-daily.yaml` → 16·17행 — 게이트 다음 종목·주문 전 규율·일지.

**구조: 모듈별 역할**

| 모듈 | 맡은 일 | 주고받는 것 | 근거 (`파일:심볼`) | 검증 수준 |
|---|---|---|---|---|
| 데이터 수집·점수 skill(1~4·6) | 외부 CSV·FMP·CoinGecko에서 받아 점수화 | 입력: HTTP 응답 → 출력: `reports/<skill>_*.json`(provenance 블록 포함) | `csv_client.py:22`, `data_client.py:7-13`, `provenance_contract.py:17-28` | 코드 확인 |
| exposure-coach(5) | 보고서 8종 → 가중평균·상한·권고 | 입력: upstream JSON 경로 인자 → 출력: exposure 보고서 | `calculate_exposure.py` `calculate_composite_score()`, `apply_market_status_overlay()` | 코드 확인 |
| 종목 점수·계획(7~12·14·15) | 후보 점수, 사이징, 주문 템플릿 | 입력: OHLCV·후보 JSON → 출력: 후보·plan JSON | `vcp-screener/scripts/scorer.py`, `order_builder.py` | 일부 코드 확인 |
| 규율 게이트(16) | 주문 직전 GO/NO_GO | 입력: 체크리스트·exposure·서킷·thesis → 출력: 판정 JSON | `check_pre_trade_discipline.py` | 일부 코드 확인 |
| 일지·사후(17·18) | thesis 상태와 결과 기록, 사후 채점 | 입력: 후보 JSON·체결 사실 → 출력: `state/theses/*.yaml`, postmortem | `thesis_store.py`, `postmortem_analyzer.py` | 일부 코드 확인 |
| Claude(SKILL.md) | 스크립트 실행 순서·해석·보고, LLM 리서치(19) | 입력: 사용자 요청 → 출력: markdown 보고서 | 각 `SKILL.md` | 문구 확인 |
| 사람 | decision_gate·manual_review에서 최종 결정 | — | `workflows/README.md` | 코드 확인 |

**실행 흐름: market-regime-daily**
1. breadth — 공개 CSV → `market_breadth_report` (`market-breadth-analyzer`)
2. uptrend — 공개 CSV → `uptrend_report` (`uptrend-analyzer`)
3. (선택, FMP 키) top risk → `top_risk_report` (`market-top-detector`)
4. exposure 결정 — 위 보고서 consume → `exposure_decision`, `decision_gate: true`로 사람이 확정 (`exposure-coach`). 제한적이면 `swing-opportunity-daily`를 미루라고 manifest가 안내.
(`workflows/market-regime-daily.yaml:54-89`, 코드 확인)

**미확인 영역**: Navigator 추천, 19행 리서치 절차의 검색어·종료 조건, 데이터 client의 재시도·캐시.

---

## 4. 질문

- [Q1: 결정에 쓰는 외부 정보·지표와 사용 방식, 코드가 많은 이유](./questions/q1-indicators-and-usage.md) - *코드가 내리는 결정은 시장 노출 상한 하나. 미국 지수·ETF·섹터 가격과 거래량을 지표별 0~100 점수로 바꾸고, 고정 가중 평균 두 단계를 거친다. 지표 계산 코드는 전체의 3.5%, 테스트가 51%*

---

## 5. 핵심 발견 (GUIDE 관점)

1. **노출 게이트는 결정적 코드다.** 8개 입력(regime 0.25, top_risk 0.20, breadth 0.15, uptrend 0.15, institutional 0.10, sector·theme·ftd 각 0.05) 가중평균에서 빠진 입력의 가중치는 분모에서 뺀다. 빠진 critical 입력(regime, top_risk, breadth) 하나당 composite에서 10점을 뺀다(`calculate_exposure.py:24-36, 371-404`). 코드 확인.
2. **composite → 구간 선형 보간 ceiling.** ≥80이면 90+, ≥65면 70+1.3×(c−65), ≥50·≥35·≥20 구간도 1.3배, 그 아래 c/2(`calculate_exposure.py:407-420`). 권고는 composite<30 또는 top_risk<25 → CASH_PRIORITY, composite<50·top_risk<40·critical 누락 ≥2 → REDUCE_ONLY(`423-440`). 코드 확인.
3. **새 기준에서 FTD 상태는 가중평균이 아니라 상한이다.** 최종 ceiling = min(composite ceiling, cap). 작성자가 SKILL.md에 cap 값이 "보정되지 않은 IBD 영감 값"이고, 노출을 이 신호로 바꿔도 지수 수익률 차이가 거의 없었다고 적는다(`calculate_exposure.py:443-575`, `skills/exposure-coach/SKILL.md` "Market status cap overlay"). 코드 확인.
4. **입력 부족은 항상 보수 쪽으로 작동한다.** 확신도는 입력 6개 이상·critical 누락 0이면 HIGH, 4개 이상 또는 critical 누락 ≤1이면 MEDIUM, 나머지 LOW(`calculate_exposure.py:641-652`). 가격 bar 결측은 0이 아니라 None으로 다룬다(`scripts/price_bars/price_bars.py:1-40`). 코드 확인.
5. **시장 폭 데이터는 작성자 운영 외부 CSV다.** breadth는 `tradermonty.github.io/market-breadth-analysis/*.csv`, uptrend는 `raw.githubusercontent.com/tradermonty/uptrend-dashboard/...`(`csv_client.py:22-24`, `data_fetcher.py:22-26`). 응답 계약은 `config/provider-contracts/trader-monty/`에 있다. 코드 확인(URL·계약 파일), 추론(운영 주체: 계정명 일치).
6. **코인 레짐은 업비트 적용 시 가장 직접적인 참고다.** btc_trend 0.25, alt_breadth 0.20, dominance·funding·drawdown_vol 0.15, momentum_thrust 0.10, 가용 컴포넌트 4개·가중치 0.65 미만이면 점수 없음(`scorer.py:27-46, 68-86`). 펀딩비는 Binance 선물(`data_client.py:12-13`)이라 업비트 현물과 소스가 다르다. 코드 확인.
7. **일지는 thesis 상태 기계다.** IDEA, ENTRY_READY, ACTIVE, PARTIALLY_CLOSED, CLOSED, INVALIDATED. CLOSED·INVALIDATED가 종료 상태이고 PARTIALLY_CLOSED는 아니다(`thesis_store.py:32-40`). 코드 확인.

## 6. 공통 항목 요약 (trading/GUIDE Q1~Q7)

| 항목 | 요약 | 상세 |
|---|---|---|
| Q1 데이터 | FMP 기반 skill 다수, FINVIZ, 작성자 공개 CSV, CoinGecko·Binance 펀딩비, WebSearch, 차트 이미지, 사용자 CSV. 필드 인벤토리 미작성 | 행 1~4·6, S2 |
| Q2 수집 | skill마다 생성형 client 복제(공통 원본은 `scripts/fmp_client/`, `scripts/price_bars/`), 응답 계약 검사. 재시도·캐시·look-ahead 미확인 | S2 |
| Q3 스케줄 | 매매 판단은 수동. manifest cadence는 안내. launchd는 저장소 운영용. 입력 시점은 provenance의 `as_of`·`point_in_time` | 행 20·23, S1 |
| Q4 판단 | 결정적 점수·상한·규칙, LLM은 절차 해석, 최종 결정은 사람 | 행 5·16, 5절 |
| Q5 리서치 | WebSearch 기반 skill 6개(`market-news-analyst` 등). 검색어·종료 조건 미확인 | 행 19 |
| Q6 경계 | 주문은 템플릿까지. 사람 승인은 decision_gate·pre-trade 게이트 | 행 15·16 |
| Q7 적용(의견) | 7절 | 7절 |

## 7. 우리 시스템에 적용 (분석자 의견)

- **가져갈 것: 구조.** (a) 종목 판단보다 먼저 "신규 진입 허용 여부"를 정하는 노출 게이트, (b) 입력이 빠지면 점수·확신도·권고를 보수 쪽으로 내리는 설계, (c) 보조 신호를 가중평균이 아니라 상한으로 거는 방식(새 FTD overlay), (d) 모든 입력 보고서에 provenance(`as_of`, `point_in_time`)를 붙이는 계약, (e) manifest로 단계·아티팩트·사람 게이트를 선언하는 방식, (f) thesis 상태 기계와 사후 검증 루프. MIT라 코드 재사용도 가능하다.
- **그대로 못 쓰는 것: 데이터.** 미국 주식(FMP, FINVIZ)과 작성자 외부 CSV라 키움·업비트에 맞지 않는다. 코인은 `crypto-regime-analyzer` 컴포넌트 설계를 참고하되, 업비트 KRW 마켓 시세와 해외 펀딩비 매핑은 따로 설계해야 한다.
- **다른 trading 레포와 겹치지 않는다.** daily_stock_analysis·TradingAgents는 종목별 LLM 판단이고, 이 레포는 시장 게이트와 규율·일지다. "시장 게이트 통과 → 종목 판단 → 주문 전 게이트 → 일지" 순서로 합칠 수 있다.
- **주의**: 가중치·구간·cap은 작성자 경험값이고, 작성자도 보정되지 않았다고 적는다. 우리 데이터로 다시 검증해야 한다.

## 8. 기능 스펙 통합 검토 (2026-12-03)

승인 범위 행 1~12, 스펙 12개 모두 `ready`. 각 스펙은 작성 서브에이전트 → 읽기 전용 검토 서브에이전트(고위험 R-ID·C-ID 줄·수락 사례 손계산) → 수정 서브에이전트(지적을 원본 줄로 재확인 후 반영) 순서를 거쳤고, 결과는 각 스펙 2.4에 있다. 재구현은 하지 않았다.

검토에서 나온 구현 영향 결함과 처리
- 03: 신고가 재개 검사가 FTD 미확인 모든 랠리 막대에서 돈다(`rally_tracker.py:L536`). 스펙이 주석을 따라 좁게 적었던 것을 고치고 T-08 기대값 수정.
- 07: 수축이 기준 수보다 적어도 피벗이 계산된다(수축 1개면 그 고점, 0개면 마지막 스윙 고점). "피벗 없음" 서술 정정, T-16 추가.
- 04: T-07·T-08 입력 조합이 성립하지 않아 교체.
- 05: U-01(생산자가 어느 추출 분기를 타는가)을 메인 세션이 생산자 JSON 조립 코드로 닫음. 이 레포 생산자는 모두 nested 분기(`composite.composite_score`, `market_state`, `regime.current_regime`, `report_type: theme_detector`)를 탄다.

통합 검토 4항목
1. 빠진 행 없음: 1~12는 스펙, 13~23은 `미작성(범위 밖|부속)`.
2. 경계·공유 정의: 01·05 모두 "exposure는 breadth·uptrend의 `data_quality`를 읽지 않고 `evaluation_coverage.verdict`와 `composite.composite_score`만 본다"로 일치. 02의 천장 점수(높을수록 위험)와 05의 반전(100−점수)이 일치. 03의 `market_status` 3값과 05 overlay의 입력 값이 일치. 분산일·FTD 정의는 02(정체일 0.5, FTD 1.5%·Day 4~7)와 03(25세션·5% 반등 무효화, FTD 1.25%·Day 4~10)이 **원본에서 실제로 다르다**. 스펙 불일치가 아니라 원본 사실이며 S4 후보로 기록.
3. 선행·C-ID: 모든 스펙 `sha`가 `9d83e78`. `depends`는 05 → 01~04 하나뿐이고 순환 없음. 05는 09의 theme JSON도 읽지만 읽는 형식을 05가 정의하므로 `depends`에 넣지 않았다. C-ID 줄 범위는 `check.py` [cite]와 검토자 대조로 확인.
4. 대표 흐름(시장 게이트): trader-monty CSV → 01 breadth·uptrend 점수(`composite.composite_score`, coverage complete여야 함) / FMP 지수·ETF·VIX + WebSearch 인자 → 02 천장 점수 / FMP S&P·NASDAQ 일봉 → 03 `market_status`·품질 점수 / ETF 비율·국채 → 04 레짐 이름 → 05가 레짐을 80~20 점수로, 천장 점수를 반전해 가중평균(critical 누락당 −10) → 상한 % 구간 매핑 → 권고 3단계 → 03 `market_status`로 상한을 min으로 누르고 조정장이면 권고 강등 → 16행 pre-trade 게이트가 `recommendation`만 정규화해 OK/NO_GO/REVIEW_REQUIRED로 읽음.

## 9. 다음 작업 및 연계 링크

- 다음 세션 계획: [next.md](./next.md)
- 기능 스펙: 2절 feature map의 "스펙·상태" 칸(승인 대기)
