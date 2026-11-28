---
sha: "917a9a6fa0784164728021ff93d862fc34367b56"
created: 2026-11-22
updated: 2026-11-22
summary: "AI 매매 위임 대신 사람의 시장 점검·리스크 관리·거래 계획·매매일지를 구조화하는 Claude 스킬·Python 계산 툴킷"
tags: [trading-workflow, risk-management, trading-journal, market-review, agent-skill]
---

# claude-trading-skills — 개요

## 1. 기본 정보

- URL: https://github.com/tradermonty/claude-trading-skills
- 기준: `917a9a6fa0784164728021ff93d862fc34367b56` (main, 2026-11-21). 작업트리 clean, 실행·설치 없음(정적 읽기). `repos.lock.tsv`와 일치.
- 목적: 업비트·키움 기반 개인 AI 트레이딩 시스템 설계 참고. trading/GUIDE.md의 Q1~Q7 중 어느 것을 다루는지는 아래 5절에 매핑했다. **이 문서는 overview까지만** 썼고 01~05, capabilities, 구조도는 쓰지 않았다.
- 라이선스: 루트 `LICENSE:1` MIT, Copyright 2026 TraderMonty(코드 확인). 하위 LICENSE 탐색은 안 했다(미확인).
- 언어·규모: Python(`pyproject.toml` `requires-python >=3.11.5,<3.14`), 추적 파일 2,557개, skill 74개, workflow 14개, skillset 6개(코드 확인: `ls`, `skills-index.yaml`).
- 대상 시장: **미국 주식·ETF 중심**(FMP·FINVIZ·Alpaca). 코인은 `crypto-regime-analyzer` 한 개. 한국 시장(KRX, 키움, 업비트)은 코드·skill 어디에도 없다(`grep -i 'upbit|kiwoom|krx'` 결과가 .py·yaml에서 0건, 코드 확인).
- 스펙 범위: **feature map만(스펙 범위 승인 전, 요청이 overview만)**.

## 2. 한 줄 정의와 성격

**판단 주체가 LLM도 코드도 아닌 "사람"인 workflow toolkit이다.** README가 "목표는 매수·매도 결정을 AI에 넘기는 게 아니라 시장 점검·리스크 관리·거래 계획·일지를 구조화하는 것"이라고 선언한다(`README.md:11`, 코드 확인: 문구). 각 skill은 Claude가 읽는 `SKILL.md`(절차 + 프롬프트)와 계산용 Python 스크립트로 이뤄진다. 스크립트가 숫자(점수·ceiling·사이징)를 결정적으로 계산하고, Claude는 스크립트를 돌리고 결과를 해석·보고하는 역할이다. 최종 매매 결정은 workflow의 `decision_gate: true` 단계에서 사람에게 넘어간다.

TradingAgents·ai-hedge-fund 같은 "에이전트가 종목 판단을 내리는" 레포와 구조가 다르다. 종목에 Buy/Sell 등급을 주는 LLM 파이프라인이 없고, **"오늘 신규 진입을 허용할 시장 상태인가"를 점수로 정하는 게이트(exposure)** 와 **진입 후 일지·사후 검증 루프**가 핵심이다.

| 확인 | 결과 | 근거 | 검증 |
|---|---|---|---|
| Python 코드가 LLM SDK를 호출하는가 | 없음. `import anthropic`·`from anthropic`·`openai` 전체 .py grep 0건 | 레포 전체 grep | 코드 확인 |
| 주문 제출 코드가 있는가 | 없음. `place_order`·`submit_order`·`/v2/orders`·`create_order`가 skills·scripts(테스트 제외)에 0건. 단, `breakout-trade-planner`가 **Alpaca bracket 주문 템플릿(dict)을 만든다** | `skills/breakout-trade-planner/scripts/order_builder.py:1-5` | 코드 확인 |
| 사람 승인 단계 | workflow manifest의 `decision_gate: true`와 `manual_review` 목록 | `workflows/market-regime-daily.yaml` step 4 | 코드 확인 |

## 3. 구조

```text
skills/<name>/{SKILL.md, scripts/, references/, requirements.txt}   74개. SKILL.md = Claude용 절차, scripts = 결정적 계산
skills-index.yaml      skill 메타 정본(category, integrations, workflows 역참조). README와 다르면 index가 맞다고 README가 명시
workflows/*.yaml       14개. step 순서, produces/consumes 아티팩트, decision_gate, manual_review
skillsets/*.yaml       6개. 목적별 설치 묶음(required/recommended/optional). Navigator가 소비
scripts/               저장소 자동화: 스키마 검증, FMP client 생성, 패키징, 품질 대시보드, launchd 템플릿 등
docs/, examples/       문서 사이트, 가상 데이터 sample-run
```

- 분류(`skills-index.yaml` `category`): market-regime 16, strategy-research 15, meta 9, swing-opportunity 7, trade-planning 7, advanced-satellite 7, dividend-income 5, trade-memory 6, core-portfolio 2 = 74. 상태는 production 62 / beta 12(코드 확인: 인덱스 집계).
- `integrations`(skill이 쓰는 외부 입력, 중복 포함): local_calculation 34, **fmp 32**, websearch 6, prices_json 5, finviz 4, chart_image 4, user_input 3, public_csv 3, alpaca 2, 나머지 1건씩(yfinance, sec_edgar, coingecko 등). 데이터 제공자가 skill 안에 흩어져 있고 공통 벤더 라우터는 `scripts/fmp_client/`·`scripts/price_bars/`만 있다(코드 확인: 디렉터리, 내부는 미확인).
- **skill 간 연결은 파일(JSON·YAML 아티팩트)이다.** 공유 프로세스나 그래프 런타임이 없다. 예: `exposure-coach`는 upstream skill이 저장한 `breadth_*.json`, `uptrend_*.json`, `regime_*.json`, `top_risk_*.json` 등을 읽는다(`skills/exposure-coach/SKILL.md` Step 1 표, 코드 확인).

## 4. Feature map

스펙은 쓰지 않았다. 아래는 skill 74개를 목적별 패밀리로 묶은 지도다. 진입점은 각 skill의 `SKILL.md`와 `scripts/`.

| # | 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 구분 | 검증 수준 |
|---|---|---|---|---|---|
| 1 | 시장 레짐 점검 | breadth·uptrend·top risk·macro regime 점수화 | `skills/market-breadth-analyzer/scripts/scorer.py:30-37`, `skills/uptrend-analyzer/scripts/data_fetcher.py:21-26`, `market-top-detector`, `macro-regime-detector`, `ftd-detector` | 핵심 | breadth·uptrend 코드 확인, 나머지 미확인 |
| 2 | **노출 한도 게이트(exposure)** | 위 신호 8개를 합쳐 ceiling %와 NEW_ENTRY_ALLOWED/REDUCE_ONLY/CASH_PRIORITY 산출 | `skills/exposure-coach/scripts/calculate_exposure.py:24-33, 371-441` | 핵심 | 코드 확인 |
| 3 | 후보 스크리닝 | 규칙 기반 점수로 후보 종목 선별 | `skills/vcp-screener/scripts/scorer.py:35-41`, `canslim-screener`, `stockbee-*`, `pead-screener`, `finviz-screener` 등 | 핵심 | vcp 가중치만 코드 확인, 나머지 미확인 |
| 4 | 리스크 서킷·사이징 | 연속 손실 쿨다운, 고정비율·ATR·Kelly 사이징 | `skills/drawdown-circuit-breaker/scripts/check_circuit_breaker.py`, `skills/position-sizer/scripts/position_sizer.py:1-5` | 핵심 | 헤더·상수만 코드 확인 |
| 5 | 거래 계획(주문 템플릿) | 돌파 후보에 stop-limit bracket 템플릿 생성. **제출은 안 함** | `skills/breakout-trade-planner/scripts/order_builder.py:1-25`, `parabolic-short-trade-planner` | 핵심 | order_builder 헤더 코드 확인, 나머지 미확인 |
| 6 | 주문 전 규율 게이트 | 체크리스트·레짐·서킷·thesis 상태를 읽어 GO/REVIEW_REQUIRED/NO_GO/NO_ACTIONABLE_ORDERS | `skills/pre-trade-discipline-gate/scripts/check_pre_trade_discipline.py:1-6` | 핵심 | 헤더 코드 확인, 판정 로직 미확인 |
| 7 | 투자 thesis 일지(메모리) | thesis를 IDEA→ENTRY_READY→ACTIVE→PARTIALLY_CLOSED→CLOSED/INVALIDATED로 관리, postmortem(P&L, MAE/MFE) | `skills/trader-memory-core/scripts/thesis_store.py:30-37`, `thesis_store_parts/lifecycle.py` | 핵심 | 상태 목록 코드 확인, 전이 규칙 미확인 |
| 8 | 신호 사후 검증 | 신호 방향을 5일·20일 실현 수익과 비교, FP/누락/레짐 불일치 분류, aggregator 가중치 피드백 | `skills/signal-postmortem/SKILL.md` 개요 | 핵심 | SKILL.md만 확인, 스크립트 미확인 |
| 9 | 코인 레짐 | BTC·알트 breadth·dominance·펀딩비 등으로 코인 시장 점수 | `skills/crypto-regime-analyzer/scripts/scorer.py:27-34`, `data_client.py:62-63` | 핵심(우리에게) | 상수 코드 확인 |
| 10 | 전략 연구·edge 파이프라인 | 가설 생성, 신호 집계, 전략 설계·리뷰, 백테스트 | `edge-*`, `strategy-pivot-designer`, `backtest-expert`, `manifoldbt-backtester` | 부속 | 미확인(이름만 대조) |
| 11 | 배당·코어 포트폴리오 | 배당 SOP, 세무 회계, Alpaca 포지션 정규화 | `kanchi-*`, `portfolio-manager/scripts/normalize_alpaca_positions.py`, `dividend-growth-pullback-screener` | 부속 | 미확인 |
| 12 | 메타·운영 | Navigator(workflow 추천), skill 생성·리뷰, 문서·품질 대시보드, launchd 정비 job | `skills/trading-skills-navigator/`, `skill-designer`, `scripts/install_launchd.py` | 부속 | 미확인 |

**공유 계약**: workflow의 `produces`/`consumes` 아티팩트(`workflows/*.yaml`)와 `skills/*/scripts/provenance_contract.py`(입력 출처·시점 검증)가 skill 사이를 잇는다. 후자는 exposure-coach·market-breadth-analyzer·uptrend-analyzer에서 이름이 확인됐다(코드 확인: 파일 존재). 내용은 미확인.

**대조한 범위와 미탐색 영역**
- 대조: README, `skills-index.yaml` 집계, 디렉터리 목록, workflow 2개(`market-regime-daily` 전체, `swing-opportunity-daily` step 목록), 위 표의 파일에서 인용한 줄.
- 미탐색: skill 대부분의 `SKILL.md` 본문과 스크립트 본문(exposure-coach·breadth scorer·crypto scorer 일부만 읽음), `scripts/fmp_client/`, `scripts/price_bars/`(look-ahead 차단 여부 포함), CI 설정, docs, 테스트, `examples/`.

## 5. 핵심 발견

1. **노출 한도 게이트는 가중평균 + 임계값 코드다. LLM이 아니다.** 8개 입력(regime 0.25, top_risk 0.20, breadth 0.15, uptrend 0.15, institutional 0.10, sector·theme·ftd 각 0.05)의 가중평균에서, 빠진 입력은 가중치를 제외하고 다시 나눈다(`calculate_exposure.py:24-33, 371-405`). 빠진 critical 입력(regime, top_risk, breadth) 하나당 composite에서 10점을 깎는다. 코드 확인.
2. **composite → 구간별 선형 보간으로 exposure ceiling %.** ≥80이면 90+, ≥65면 70+1.3×(c−65), ≥50면 50+…, ≥35면 30+…, ≥20면 10+…, 그 아래는 c/2(`calculate_exposure.py:407-420`). 코드 확인.
3. **행동 권고는 규칙 3단계.** composite<30 또는 top_risk<25면 CASH_PRIORITY, composite<50 또는 top_risk<40 또는 critical 입력 2개 이상 누락이면 REDUCE_ONLY, 나머지는 NEW_ENTRY_ALLOWED(`calculate_exposure.py:423-441`). 입력이 부족하면 확신도를 LOW로 내리고(`509-519`), 입력 부족이 보수적 방향(REDUCE_ONLY)으로만 작동한다. 코드 확인.
4. **이 레포 전체가 "데이터 수집 → 점수화 → 게이트 → 사람 결정 → 일지 → 사후 검증" 순서의 절차 도구다.** `market-regime-daily`는 breadth → uptrend → (선택) top risk → exposure 결정(step 4, `decision_gate: true`)이고, exposure가 제한적이면 `swing-opportunity-daily` 실행을 미루라고 manifest에 쓰여 있다(`workflows/market-regime-daily.yaml` step 1~4, `manual_review`). 코드 확인.
5. **무료 공개 CSV로 시장 폭 데이터를 받는 경로가 있다.** breadth는 `tradermonty.github.io/market-breadth-analysis/*.csv`, uptrend는 `raw.githubusercontent.com/tradermonty/uptrend-dashboard/...`에서 `requests`로 받는다(`market-breadth-analyzer/scripts/csv_client.py:22-25`, `uptrend-analyzer/scripts/data_fetcher.py:21-26`). 둘 다 **작성자가 직접 운영하는 외부 CSV**라, 가용성과 계약이 레포 밖에 있다(레포에 `public-csv-contract-canary.yml` workflow가 있어 이를 감시하려는 의도는 보인다. 내용은 미확인). 코드 확인(URL), 추론(운영 주체).
6. **코인 레짐 skill이 있다. 업비트·키움 적용 시 가장 직접 참고할 부분이다.** 6개 컴포넌트(btc_trend 0.25, alt_breadth 0.20, dominance·funding·drawdown_vol 각 0.15, momentum_thrust 0.10)로 점수를 내고, 사용 가능한 가중치가 0.65 미만이면 점수를 내지 않는다(`crypto-regime-analyzer/scripts/scorer.py:27-34, 46`). 데이터는 CoinGecko와 **Binance 선물 펀딩비**(`data_client.py:62-63`)이므로 업비트 현물과는 소스가 다르다. 코드 확인.
7. **thesis 상태 기계가 일지의 뼈대다.** IDEA, ENTRY_READY, ACTIVE, PARTIALLY_CLOSED, CLOSED, INVALIDATED(`thesis_store.py:30-37`). 스크리너 결과를 thesis로 등록하고, 닫을 때 postmortem을 만든다(`trader-memory-core/SKILL.md` 개요). 사후 검증 skill은 5일·20일 수익률을 쓴다(`signal-postmortem/SKILL.md` 개요, 코드 확인: 문구만).

## 6. 공통 항목 요약 (trading/GUIDE Q1~Q7)

| 항목 | 요약 | 상세 문서 |
|---|---|---|
| Q1 데이터 | 미국 시장 지표(FMP 32 skill, FINVIZ 4, 공개 CSV 3), 코인(CoinGecko, Binance 펀딩비), 사용자 CSV·차트 이미지. 필드 단위 인벤토리는 미작성 | 미작성 |
| Q2 수집 | skill마다 자체 client. 공통 계층은 `scripts/fmp_client/`(레지스트리에서 생성), `scripts/price_bars/`. 폴백 순서·캐시·look-ahead 차단은 미확인 | 미작성 |
| Q3 스케줄 | 매매 판단은 **수동 실행**이 기본(workflow의 `when_to_run`). 레포의 launchd 템플릿(`scripts/install_launchd.py`)은 skill 생성·개선·heartbeat 유지보수 job용이고 매매용이 아니다(`LABELS` 코드 확인). 신선도 관리는 입력 시점 검증(provenance) 코드가 있다는 것까지만 확인 | 미작성 |
| Q4 판단 | 결정적 점수(가중평균·구간 매핑·규칙), LLM은 절차 해석. 최종 결정은 사람. exposure·breadth·crypto·vcp 가중치 확인 | 3~5절 |
| Q5 실시간 리서치 | `market-news-analyst`, `earnings-calendar` 등 websearch 6건. 검색어·종료 조건 미확인 | 미작성 |
| Q6 경계 | 주문은 템플릿까지(Alpaca bracket). 사람 승인은 `decision_gate`·pre-trade 게이트. 하드 리스크 한도는 position-sizer 제약과 drawdown 서킷 정도로 추정, 미확인 | 미작성 |
| Q7 적용(의견) | 아래 7절 | 7절 |

## 7. 우리 시스템에 적용 (분석자 의견)

- **가져갈 것: 구조.** (a) "신규 진입 허용 여부"를 종목 판단보다 먼저 정하는 노출 게이트, (b) 입력이 빠지면 점수를 올리지 않고 확신도·권고를 보수 쪽으로 내리는 설계(`calculate_exposure.py:395-405, 509-519, 435-439`), (c) workflow manifest로 단계·아티팩트·사람 게이트를 선언하는 방식, (d) thesis 상태 기계와 사후 검증 루프. 라이선스가 MIT라 코드 재사용도 가능하다.
- **그대로 못 쓰는 것: 데이터.** 소스가 미국 주식(FMP, FINVIZ)과 작성자의 외부 CSV라 키움·업비트에 바로 맞지 않는다. 코인은 `crypto-regime-analyzer`의 컴포넌트 설계(BTC 추세, 알트 breadth, 도미넌스, 펀딩비)를 참고하되 업비트 시세와 Binance 펀딩비를 어떻게 매핑할지는 별도 설계가 필요하다(의견).
- **판단 방식이 다른 레포와 겹치지 않는다.** daily_stock_analysis·TradingAgents는 종목별 LLM 판단 쪽이고, 이 레포는 시장 게이트와 일지·사후 검증 쪽이다. 둘을 합치면 "시장 게이트 통과 → 종목 판단 → 일지" 순서의 구성이 가능하다(의견).
- **주의**: 가중치와 구간은 작성자의 경험적 값이고 백테스트 근거를 코드에서 확인하지 못했다. `skills-index.yaml`의 `verification` 항목 다수가 `not_verified`다(`backtest-expert`와 `breadth-chart-analyst` 항목에서 확인, 전체 집계는 안 함). 값을 그대로 가져오지 말고 우리 데이터로 다시 검증해야 한다.

## 8. 질문·다음 작업

- 질문 문서: 없음.
- 다음에 볼 것 (우선순위순): ① `exposure-coach`에 들어가는 각 upstream 점수의 산출식(`market-top-detector`, `macro-regime-detector`), ② `scripts/price_bars/`·`scripts/fmp_client/`의 look-ahead 차단·캐시·재시도, ③ `pre-trade-discipline-gate` 판정 로직과 하드 한도, ④ `signal-postmortem`의 채점 기준과 aggregator 피드백 경로, ⑤ `crypto-regime-analyzer` 각 컴포넌트 계산식, ⑥ `market-news-analyst`의 검색 방식.
- 구조도(archify), `next.md`, 01~05 문서, 기능 스펙은 요청이 없어 만들지 않았다.
