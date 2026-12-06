---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
sources:
  - skills/exposure-coach/scripts/calculate_exposure.py
  - skills/market-breadth-analyzer/scripts/calculators/
  - skills/market-breadth-analyzer/scripts/scorer.py
  - skills/market-breadth-analyzer/scripts/csv_client.py
  - skills/uptrend-analyzer/scripts/calculators/
  - skills/uptrend-analyzer/scripts/scorer.py
  - skills/uptrend-analyzer/scripts/data_fetcher.py
  - skills/market-top-detector/scripts/calculators/
  - skills/market-top-detector/scripts/scorer.py
  - skills/ftd-detector/scripts/rally_tracker.py
  - skills/ftd-detector/scripts/post_ftd_monitor.py
  - skills/ibd-distribution-day-monitor/scripts/ibd_monitor.py
  - skills/macro-regime-detector/scripts/calculators/
  - skills/macro-regime-detector/scripts/scorer.py
  - skills/crypto-regime-analyzer/scripts/calculators/
  - skills/crypto-regime-analyzer/scripts/scorer.py
---

# Q1. 투자 결정에 쓰는 외부 정보·지표와 그 사용 방식, 그리고 코드가 많은 이유

## 결론

1. **이 레포가 코드로 내리는 결정은 "오늘 시장에 얼마나 노출해도 되는가"(노출 상한 %와 신규 진입 허용/축소만/현금 우선)다.** 종목을 살지 말지는 스크리너 점수·사이징·주문 전 체크리스트를 보고 사람이 정한다.
2. **지표 사용 방식은 모든 skill이 같은 3단 구조다.** ① 원시 데이터 → 지표 하나당 0~100 점수(구간표 + 보정치), ② 컴포넌트 점수를 고정 가중치로 평균(빠진 컴포넌트는 분모에서 뺌), ③ skill 점수 8개를 exposure-coach가 다시 가중평균 → 상한 % → 권고. LLM은 숫자를 만들지 않는다.
3. **외부 정보는 미국 지수·ETF·섹터 가격과 거래량이 대부분이다.** 개별 종목 펀더멘털은 이 결정에 쓰지 않는다. 시장 폭 원자료는 작성자가 레포 밖에서 계산해 공개한 CSV이고, 일부 심리 지표는 Claude가 WebSearch로 찾아 숫자를 CLI 인자로 넣는다.
4. **코드가 많은 이유는 지표 계산이 아니라 테스트·방어 코드·복제본 때문이다.** Python 약 38.9만 줄 중 테스트가 19.7만 줄(51%)이다. 지표 계산(`calculators/`)은 전 skill 합쳐 1.4만 줄(약 3.5%)에 불과하다.

## 1. 결정까지의 흐름

```text
외부 데이터 ──▶ skill별 컴포넌트 점수(0~100) ──▶ skill 점수 ──▶ exposure-coach ──▶ 상한 %·권고 ──▶ 사람(decision_gate)
```

exposure-coach 입력 8개와 가중치 (`calculate_exposure.py:24-36`, 코드 확인)

| 입력 | 가중치 | 만드는 skill | 점수 방향 | 변환 (`calculate_exposure.py`) |
|---|---|---|---|---|
| regime | 0.25 | macro-regime-detector | 레짐 이름 → 점수: broadening 80, concentration 60, transitional 50, inflationary 40, contraction 20 | `:39-45`, `extract_regime_score():184` |
| top_risk | 0.20 | market-top-detector | 원본은 높을수록 위험 → **100−점수로 뒤집음** | `extract_top_risk_score():228` |
| breadth | 0.15 | market-breadth-analyzer | 높을수록 건강, 그대로 | `extract_breadth_score():121` |
| uptrend | 0.15 | uptrend-analyzer | 그대로 | `extract_uptrend_score():161` |
| institutional | 0.10 | institutional-flow-tracker | 순유입 → 90/70/40/20. **실제 생산자 출력(종목 list)과 형식이 맞지 않아 항상 누락으로 처리**(05 스펙) | `extract_institutional_score():342` |
| sector | 0.05 | sector-analyst 등 | 섹터 건강 v1 계약 | `extract_sector_score():337`, `sector_contract.py` |
| theme | 0.05 | theme-detector | 50 + 방향 부호를 붙인 heat 평균/2 | `extract_theme_score():294` |
| ftd | 0.05 | ftd-detector | FTD 품질 점수 그대로. 별도로 시장 상태가 **상한**으로도 걸림 | `extract_ftd_score():263`, `apply_market_status_overlay()` |

- critical 입력(regime, top_risk, breadth)이 하나 빠질 때마다 composite −10 (`:398-402`).
- 상한 % 구간과 권고 3단계, 확신도 규칙은 [overview 5절](../overview.md#5-핵심-발견-guide-관점) 1~4번.
- 코인 레짐(crypto-regime-analyzer)은 이 8개 입력에 **들어가지 않는다**(독립 보고서). 코드 확인: `WEIGHTS`에 키 없음.

## 2. skill별 외부 정보와 지표

검증 수준: 가중치는 `scorer.py`의 `COMPONENT_WEIGHTS` 상수를 직접 확인했다(코드 확인). 아래 표의 구간·보정치는 처음에 모듈 docstring에서 읽었고, 이후 기능 스펙 01~06을 쓰며 함수 본문과 대조했다. **본문과 다른 곳은 2.7절에 정정했고, 정확한 규칙의 원본은 각 스펙이다.**

### 2.1 market-breadth-analyzer — 시장 폭 (가중치 `scorer.py:30-37`)

- **데이터**: `tradermonty.github.io/market-breadth-analysis/`의 detail·summary CSV(`csv_client.py:22-24`). 키 불필요. 컬럼 `Breadth_Index_8MA`, `Breadth_Index_200MA`, `Breadth_200MA_Trend`, `Bearish_Signal`, `Is_Peak`, `Is_Trough`, `S&P500_Price`. **breadth 지수 자체는 레포 밖(작성자의 다른 저장소)에서 계산된 값이다.** 이 레포는 그 값을 받아 점수만 매긴다.

| 컴포넌트 | 가중 | 쓰는 방식 |
|---|---|---|
| 수준·추세 | 0.25 | 8MA 수준 구간(≥0.70→95 … <0.20→5)×0.7 + 200MA 추세(상승 80/하락 20)×0.3 + 5일 방향 보정 |
| 8MA−200MA 격차 | 0.20 | 격차 ≥+0.15→95 … <−0.10→5, 격차 음수인데 8MA 상승이면 +10 |
| 고점·저점 사이클 위치 | 0.20 | 최근 표식이 저점/고점인지, 경과일(≤20, 21~60, >60), 8MA 방향으로 10~85 |
| 하락 신호 | 0.15 | Bearish_Signal × 200MA 추세 조합 85/50/30/10, "Pink Zone"이면 −10 |
| 역사적 백분위 | 0.10 | 현재 8MA의 전체 기간 백분위 → 90/70/50/30/10, 평균 고점 근처 −10 |
| 지수-폭 괴리 | 0.10 | S&P 상승인데 폭 하락이면 10~25, 반대면 65~80, 60일×0.6 + 20일×0.4 |

### 2.2 uptrend-analyzer — 상승 추세 종목 비율 (가중치 `scorer.py:35-41`)

- **데이터**: `raw.githubusercontent.com/tradermonty/uptrend-dashboard/` 시계열·섹터 요약 CSV(`data_fetcher.py:22-26`). 키 불필요. 이것도 작성자가 레포 밖에서 계산한 "상승 추세 비율"이다.

| 컴포넌트 | 가중 | 쓰는 방식 |
|---|---|---|
| 전체 비율 | 0.30 | ≥50%→90~100, 37~50→70~89(과매수 기준 37%), 9.7~25→10~39(과매도 기준 9.7%), 구간 내 선형 보간 |
| 섹터 참여 | 0.25 | 11개 섹터 중 상승 추세 수(60%) + 섹터 간 편차(40%) |
| 모멘텀 | 0.20 | 비율 기울기(EMA3)·가속도·기울기 양수 섹터 수 |
| 섹터 로테이션 | 0.15 | 경기민감 평균 − 방어 평균 ≥+0.15→90~100 … ≤−0.15→0~19, 원자재 섹터가 가장 강하면 후기 사이클 감점 |
| 역사적 위치 | 0.10 | 2023-08 이후 분포에서의 백분위 |

### 2.3 market-top-detector — 천장 위험 (가중치 `scorer.py:26-33`, 높을수록 위험)

- **데이터**: FMP(키 필요) — S&P 500·NASDAQ 지수, 섹터·성장 ETF 가격·거래량, VIX 시세. **WebSearch로 Claude가 찾아 CLI 인자로 넣는 값**: S&P 500 종목 중 200일·50일선 위 비율, Put/Call 비율, VIX 기간구조, 신용잔고 YoY(`calculators/breadth_calculator.py`, `sentiment_calculator.py` docstring).

| 컴포넌트 | 가중 | 쓰는 방식 |
|---|---|---|
| 분산일 수 | 0.25 | 지수 −0.2% 이상 하락 + 전일보다 거래량 증가 = 분산일(정체일 0.5개), 25거래일 지나면 만료, 6일+→100, 4일→75, 군집이면 ×1.15 |
| 주도주 건강 | 0.20 | ARKK, WCLD, IGV, XBI, SOXX, SMH, KWEB, TAN의 52주 고점 거리·50/200일선·저점 하락, 60% 이상 악화면 1.3배 |
| 방어 섹터 로테이션 | 0.15 | (XLU, XLP, XLV, VNQ) − (XLK, XLC, XLY, QQQ) 수익률 차, 10/20/40일 가중, 선형 매핑(−2%~0%도 0~20) |
| 폭 괴리 | 0.15 | 지수가 52주 고점 −5% 이내일 때 200일선 위 종목 비율이 낮을수록 높음(본문은 100→55→30→5 선형 보간, 2.7절) |
| 지수 기술적 상태 | 0.15 | 21EMA·50EMA·200SMA 이탈, 데드크로스, 반등 실패, 고점 하락, 거래량 동반 갭하락 체크 합산, 두 지수 평균(최대 75, 0~100으로 늘리지 않음) |
| 심리·투기 | 0.10 | Put/Call <0.60 +35, VIX <12 +25, 콘탱고 가파르면 +25, 신용잔고 YoY >30% +15 등 합산 |

분산일과 방어 로테이션이 둘 다 80 이상이면 상관을 고려해 할인한다(`scorer.py:45-47` `CORRELATION_*`, 코드 확인).

### 2.4 ftd-detector — 바닥 확인 신호 (상수 `rally_tracker.py:76-113`, 코드 확인)

- **데이터**: FMP의 S&P 500·NASDAQ 일봉(종가·거래량·저가).
- **규칙**(O'Neil 방식): 고점 대비 3% 이상, 3일 이상 하락하면 조정장. 반등 4~10일째에 +1.25% 이상(권장 1.5%, 강함 2.0%) 상승하고 거래량이 늘면 FTD. 확정 후 분산일이 5개면 "상승 압박", 6개 + 50일선 아래거나 고점 대비 −10%면 상승 종료.
- **결과물**: `market_status`(confirmed_uptrend / uptrend_under_pressure / market_in_correction)와 품질 점수 0~100. 상태는 exposure의 **상한**(조정장 20%, FTD 후 경과일에 따라 40/60/80%)으로, 품질 점수는 가중치 0.05 입력으로 두 번 쓰인다.

### 2.5 macro-regime-detector — 매크로 레짐 (가중치 `scorer.py:29-36`)

- **데이터**: FMP ETF 가격(없으면 yfinance 폴백), 국채 10Y−2Y 금리차(없으면 SHY/TLT 비율로 대체). 모두 **비율의 추세 전환**을 본다.

| 컴포넌트 | 가중 | 비율 | 의미 |
|---|---|---|---|
| 집중도 | 0.25 | RSP/SPY | 동일가중/시총가중. 하락 = 대형주 쏠림 |
| 수익률 곡선 | 0.20 | 10Y−2Y | 역전→정상화, 가팔라짐·평탄화 |
| 신용 | 0.15 | HYG/LQD | 하이일드/투자등급. 하락 = 신용 경색 |
| 규모 팩터 | 0.15 | IWM/SPY | 소형주 강세 = 위험 선호 |
| 주식-채권 | 0.15 | SPY/TLT + 상관계수 | 상관이 양수로 바뀌면 인플레 레짐 |
| 섹터 | 0.10 | XLY/XLP | 경기소비재/필수소비재 |

- 점수는 "전환 신호 강도"이고, 최종 출력은 5개 레짐 이름(Concentration, Broadening, Contraction, Inflationary, Transitional)이다. exposure-coach는 이 **이름**을 점수표(80~20)로 바꿔 쓴다.

### 2.6 crypto-regime-analyzer — 코인 레짐 (가중치 `scorer.py:27-34`, 독립 보고서)

- **데이터**: CoinGecko 무료 API(코인 목록·가격 이력·BTC 도미넌스), Binance USDT-M 선물 `/fapi/v1/premiumIndex`(펀딩비)(`data_client.py:7-22`). 키 불필요.

| 컴포넌트 | 가중 | 쓰는 방식 |
|---|---|---|
| BTC 추세 | 0.25 | 가격·50일선·200일선 배열(정배열 90 … 역배열 15) + 200일선 기울기 ±10. 관측 220개 미만이면 컴포넌트 전체 불가 |
| 알트 참여 | 0.20 | 200일선 위 알트 비율 ≥80%→95 … <20%→10, 50일선 비율로 ±5 |
| 도미넌스 | 0.15 | BTC 추세×도미넌스 방향: 상승+도미넌스 하락(알트 시즌) 90, 하락+도미넌스 하락 10 |
| 펀딩비 | 0.15 | 8시간 평균: 강한 음수 80, 0~0.01% 75, 0.03~0.06% 30, >0.06% 10 (극단에서 역발상) |
| 낙폭·변동성 | 0.15 | 1년 고점 대비 낙폭 ≤10%→90 … >65%→10, 30일 변동성의 백분위(7일 간격 표본) 위치 ±10 |
| 모멘텀 | 0.10 | 30일 수익률 양수 비율 ≥85%→90, <10%면 투매로 보고 35 |

### 2.7 스펙 작성 후 정정 (2026-12-03)

docstring과 함수 본문이 달라 위 표를 고치거나 보충한 곳이다. 근거는 각 스펙 2.1.

| 대상 | docstring | 본문(사실) | 스펙 |
|---|---|---|---|
| breadth trend_level | Trend 1/−1만 | 1이 아니면 모두 20점 | [01](../capabilities/01-market-breadth-uptrend.md) |
| breadth cycle | 표의 점수만, 표식 없음 → 50 | 표에 없는 35·40·45 분기, 표식 없으면 합산에서 제외 | [01](../capabilities/01-market-breadth-uptrend.md) |
| uptrend vs breadth 결측 | — | breadth는 빠진 컴포넌트 가중치 재분배, uptrend는 50점 대입 | [01](../capabilities/01-market-breadth-uptrend.md) |
| top risk 폭 괴리·방어 로테이션 | 계단표 | 선형 보간 | [02](../capabilities/02-top-risk.md) |
| top risk 지수 기술적 | 0~100으로 스케일 | 평균만, 최대 75 | [02](../capabilities/02-top-risk.md) |
| top risk 내장 FTD | ftd-detector를 따른다 | 1.5%·Day 4~7로 ftd-detector(1.25%·Day 4~10)와 다름 | [02](../capabilities/02-top-risk.md), [03](../capabilities/03-ftd-market-status.md) |
| FTD 품질 점수 | — | 범위 밖 기본 40, 분산일 2개+ −20, FTD 저점 경고 시 상한 59, 무효화 0 | [03](../capabilities/03-ftd-market-status.md) |
| macro 월 표본 | 월말 영업일 | 그 달 가장 최근 일봉(진행 중인 달 포함) | [04](../capabilities/04-macro-regime.md) |
| macro 결측 | — | 빠진 컴포넌트가 0점으로 composite를 낮춤 | [04](../capabilities/04-macro-regime.md) |
| exposure 문서(references) | 구간이 점수 범위, 감점 10% | 고정값·다른 식, 감점 10점 | [05](../capabilities/05-exposure-gate.md) |
| crypto btc_trend | 220개 미만이면 graceful degrade | 컴포넌트 전체 불가 | [06](../capabilities/06-crypto-regime.md) |
| crypto 도미넌스 | 4개 조합 | 도미넌스 변화 없음(flat) 75·25 분기 추가, 연속 31일 필요 | [06](../capabilities/06-crypto-regime.md) |

## 3. 코드가 많은 이유

전체 Python 구성 (`find … | wc -l`, 코드 확인)

| 구분 | 줄 수 | 비중 |
|---|---|---|
| 테스트(`*/tests/*`) | 196,890 | 51% |
| 저장소 운영 `scripts/`(테스트 제외: CI gate, 생성기, 자동 개선 루프 등) | 35,772 | 9% |
| skill마다 복제된 공통 코드(`fmp_client.py`, `_price_bars.py`, `provenance_contract.py` 등) | 22,946 | 6% |
| **지표 계산(`calculators/`)** | **13,788** | **3.5%** |
| 보고서 생성(`report_generator.py`) | 5,647 | 1.5% |
| 그 밖의 skill 코드(CLI·입력 검증·오케스트레이션, 시장 게이트와 무관한 skill 60여 개) | 약 11.5만 | 29% |

이유는 세 가지다(추론, 근거 함께).
- **결측·이상값 방어.** 데이터가 비어도 0으로 읽지 않고 보수적인 쪽으로 처리하는 규칙이 곳곳에 있다(`scripts/price_bars/price_bars.py:1-10`, `post_ftd_monitor.py` docstring의 "data gap"). exposure-coach만 봐도 1,148줄 중 가중평균·상한 핵심은 `:371-440`(약 70줄)이고, 나머지는 입력 형태별 추출·유효성·리포트·CLI다(`extract_*():121-370`, `generate_markdown_report():714`, `main():890`).
- **복제 배포.** skill 하나가 ZIP으로 따로 배포되므로 공통 client를 import하지 않고 각 skill에 생성해 복사한다(`generate_fmp_client.py:1-20`, `generate_price_bars.py:1-8`).
- **프로세스 문서화 문화.** 이슈 번호를 붙인 회귀 테스트, drift gate, 응답 계약 검사가 많다(`scripts/tests/` 파일명, CLAUDE.md "Pre-commit Hooks").

**스펙을 쓸 때의 함의**: 결정 로직만 다시 만든다면 읽을 코드는 `calculators/`, `scorer.py`, `calculate_exposure.py` 핵심부, ftd `rally_tracker.py` 정도다. feature map 행 하나가 스펙 하나로 작지 않은 이유는 지표 표가 많기 때문이지, 코드 양 때문은 아니다.

## 확인 한계

- 2.1~2.6 표는 요약이다. 정확한 구간·경계·결측 처리는 기능 스펙 01~06의 1.4·1.5를 따른다.
- 일부 skill(market-top-detector)이 WebSearch로 받은 값을 어떻게 검증하는지는 `SKILL.md` 절차를 읽지 않아 미확인.
- institutional·sector·theme 입력을 만드는 skill의 원천 데이터는 보지 않았다(미확인).
