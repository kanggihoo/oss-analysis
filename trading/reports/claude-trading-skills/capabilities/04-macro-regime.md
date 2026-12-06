---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
sources:
  - skills/macro-regime-detector/scripts/macro_regime_detector.py
  - skills/macro-regime-detector/scripts/scorer.py
  - skills/macro-regime-detector/scripts/fmp_client.py
  - skills/macro-regime-detector/scripts/report_generator.py
  - skills/macro-regime-detector/scripts/calculators/utils.py
  - skills/macro-regime-detector/scripts/calculators/concentration_calculator.py
  - skills/macro-regime-detector/scripts/calculators/yield_curve_calculator.py
  - skills/macro-regime-detector/scripts/calculators/credit_conditions_calculator.py
  - skills/macro-regime-detector/scripts/calculators/size_factor_calculator.py
  - skills/macro-regime-detector/scripts/calculators/equity_bond_calculator.py
  - skills/macro-regime-detector/scripts/calculators/sector_rotation_calculator.py
  - skills/exposure-coach/scripts/calculate_exposure.py
  - skills/exposure-coach/scripts/evaluation_coverage.py
depends: []
status: ready
---

# 매크로 레짐 (전환 신호 점수와 5개 레짐 분류)

> ETF 9개의 일봉(FMP, 실패 시 yfinance)과 미국 국채 10Y·2Y 금리(FMP, 없으면 SHY/TLT 비율로 대체)를 받아, 월봉 비율 6개의 "전환 신호 강도"(0~100, 높을수록 레짐이 바뀌는 중)를 가중 합산하고, 각 비율의 방향으로 5개 레짐(Concentration, Broadening, Contraction, Inflationary, Transitional) 중 하나와 확신도·전환 확률을 낸다.

<!-- 범위: 사용자 승인 범위 "점수 산정 기준, 점수에 필요한 데이터, 점수 내는 과정". markdown 리포트 문구·CLI 출력 포맷·테스트·패키징은 제외. 다운스트림(exposure-coach)이 읽는 JSON 필드는 포함. -->

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. 시작 시 `requests`·`yfinance` import를 시험하고, 실패하면 종료 코드 2로 끝난다(R-01).
2. ETF 9개(RSP, SPY, IWM, TLT, SHY, HYG, LQD, XLY, XLP)의 일봉을 `--days`(기본 600)개씩 받는다. API 키가 있으면 FMP stable → FMP v3 → yfinance, 없으면 yfinance만 쓴다. SPY가 없으면 종료 코드 1(R-02~R-04).
3. API 키가 있으면 FMP treasury-rates를 받는다. 없거나 실패하면 None(R-05).
4. 6개 계산기가 각 비율을 월봉으로 줄이고(월마다 가장 최근의 쓸 수 있는 일봉 하나), 비율 시계열의 6/12개월 SMA 교차·3/12개월 변화율로 전환 신호 점수와 방향(direction)을 낸다(R-06~R-13).
5. 고정 가중치로 composite(재분배 없음, 빠진 컴포넌트는 0점)를 내고 zone으로 매핑한다. 가용 컴포넌트가 0이면 종료 코드 1(R-14, R-15).
6. 가용 컴포넌트의 direction만으로 4개 레짐 가설 점수를 매겨 최고점을 고르고, 동점·불명확이면 Transitional로 바꾼다. 확신도는 가용 컴포넌트 수로 상한을 둔다. 전환 확률·일관성 표를 붙인다(R-16~R-20).
7. metadata·composite·regime·components를 JSON으로 쓴다(R-21).

### 1.2 범위·통합 지점
- 제공: 1~2년 시야의 구조적 매크로 레짐 판정과, 레짐 전환이 진행 중인지에 대한 0~100 신호 강도. 이 점수는 "좋다/나쁘다"가 아니라 "변하고 있다"의 크기다.
- 제외: markdown 리포트, 콘솔 출력, 테스트, `fmp_client` 생성기(`scripts/generate_fmp_client.py`)와 원본 `scripts/fmp_client/`(생성된 사본만 봤다).
- 외부 의존·선행 계약:
  - 네트워크: FMP(`financialmodelingprep.com`) HTTP GET timeout 30초, 요청 간 0.3초 간격, 429면 60초 대기 후 1회 재시도, 두 번째 429부터는 그 실행의 FMP 요청을 모두 끊는다. 429 카운터는 200 응답에서만 0으로 돌아가므로 사이에 200 없이 다른 요청에서 난 429도 누적된다. yfinance는 라이브러리 호출.
  - 시계: FMP stable 조회 구간과 yfinance 조회 구간은 America/New_York 오늘 날짜 기준이다. tzdata가 없으면 FMP stable 경로는 URL을 만들 때 RuntimeError가 잡히지 않고 올라가 실행이 중단된다. yfinance 경로는 같은 예외가 `except Exception` 안에서 잡혀 None이 되므로(R-03), 키 없이 tzdata도 없으면 SPY가 비어 R-04로 종료 코드 1.
  - 환경변수 `FMP_API_KEY`(또는 `--api-key`). 없으면 yfinance 전용 모드이고 국채 금리는 받지 않는다.
- 소유 상태·부작용: 프로세스 안 메모리 캐시(같은 심볼·일수 재요청 방지)만 있다. 파일은 `<output-dir>`의 timestamp JSON·md만 새로 쓴다. 이력·freshness 판정·provenance 블록·evaluation_coverage는 없다.

### 1.3 인터페이스와 데이터 의미

**입력 데이터**

| 데이터 | 출처·필드 | 의미·제약 |
|---|---|---|
| ETF 일봉 | FMP stable `/stable/historical-price-eod/full?symbol=X&from=&to=`(from = 오늘 − days×2 달력일), FMP v3 `/api/v3/historical-price-full/X?timeseries=days`, yfinance `download(X, start=오늘 − days×1.5 달력일, end=오늘, auto_adjust=True)`. 쓰는 필드: `date`, `adjClose`, `close` | 최근 것부터 정렬된 목록을 가정한다(FMP는 응답 순서 그대로, yfinance는 뒤집는다). 최대 `days`개로 자른다. 가격은 `adjClose`가 유한 양수면 그것, 아니면 `close`, 둘 다 아니면 그 일봉을 버린다. yfinance는 조정 종가를 `close`·`adjClose` 둘 다에 넣는다 |
| 국채 금리 | FMP stable `/stable/treasury-rates?limit=days`. 쓰는 필드: `date`, `year10`, `year2`(단위 %) | 응답 list를 그대로 쓴다(정렬하지 않는다). 키가 없거나 실패하면 None |
| 비율 6개 | RSP/SPY(concentration), 10Y−2Y 또는 SHY/TLT(yield_curve), HYG/LQD(credit_conditions), IWM/SPY(size_factor), SPY/TLT(equity_bond), XLY/XLP(sector_rotation) | 월봉 종가끼리 같은 연-월(`YYYY-MM`)로 맞춰 나눈다. 분모 0인 달은 뺀다 |

**CLI 옵션**

| 옵션 | 기본값 | 효과 |
|---|---|---|
| `--api-key` | `FMP_API_KEY` 환경변수 | 있으면 FMP 우선 + 국채 금리 사용. 없으면 yfinance 전용, 수익률 곡선은 SHY/TLT 대체 |
| `--days` | 600 | 일봉 개수와 treasury `limit`. 월봉 개수(약 days/21)를 정한다. 월봉 12개 미만이면 해당 컴포넌트가 빠진다 |
| `--output-dir` | `reports` | 출력 위치만 |

**출력 JSON 중 점수 필드**

| 경로 | 타입·범위 | 의미 |
|---|---|---|
| `composite.composite_score` | float 0~100, 소수 1자리 | 전환 신호 강도. 높을수록 전환 진행 |
| `composite.zone` | string | `Stable (No Transition)` / `Early Signal (Monitoring)` / `Transition Zone (Preparing)` / `Active Transition (Repositioning)` / `Confirmed Transition (Completing)` |
| `composite.signaling_components` | int 0~6 | 점수 ≥40인 컴포넌트 수 |
| `composite.data_quality` | map: `available_count`, `total_components`(6), `label`, `missing_components` | exposure-coach가 `0 < available_count <= total_components`를 요구한다 |
| `composite.component_scores.<key>` | map: `score`, `weight`, `weighted_contribution`, `label` | — |
| `composite.strongest_signal` / `weakest_signal` | map: `component`, `label`, `score` | 가용 여부와 무관하게 6개 중 최대·최소 |
| `regime.current_regime` | `concentration` / `broadening` / `contraction` / `inflationary` / `transitional` | exposure-coach가 레짐별 기본 점수로 바꾼다 |
| `regime.regime_label` | string | 첫 글자 대문자 이름 |
| `regime.confidence` | `high` / `moderate` / `low` / `very_low` | exposure-coach는 `very_low`면 레짐 입력 전체를 버린다 |
| `regime.regime_scores` | map 레짐 → int | 가설 점수. `transitional` 키는 항상 있고 R-18 ①에서만 최고점이 들어간다(②로 transitional이 돼도 0) |
| `regime.transition_probability` | map: `level`, `probability_range`, `signaling_count`, `avg_component_score`, `ambiguous`, `from_regime`, `to_regime` | R-19 |
| `regime.tied_regimes` | list(2) 또는 null | 상위 두 가설이 1점 이내 |
| `regime.consistency` | map 컴포넌트 → `consistent/contradicting/neutral` | R-20 |
| `regime.evidence` | list | 점수 ≥40 컴포넌트, 점수 내림차순 |
| `components.<key>` | 계산기 반환 map | `score`, `data_available`, `direction`, SMA·ROC·percentile·crossover 등. yield_curve는 `data_source`(`treasury_api`/`shy_tlt_proxy`/`none`), `curve_state`, `steepening_type`. equity_bond는 `correlation_regime`, `correlation_6m/12m` |
| `metadata` | map | `data_mode`(`fmp_with_yfinance_fallback`/`yfinance_only`), `history_days`, `treasury_data_available` 등 |

컴포넌트 key와 direction 값:

| key | 비율 | direction 양(+) / 음(−) / 중립 |
|---|---|---|
| `concentration` | RSP/SPY | `broadening` / `concentrating` / (없음, 아래 R-11) |
| `yield_curve` | 10Y−2Y (대체 SHY/TLT) | `steepening` / `flattening` / `stable` |
| `credit_conditions` | HYG/LQD | `easing` / `tightening` / `stable` |
| `size_factor` | IWM/SPY | `small_cap_leading` / `large_cap_leading` / `neutral` |
| `equity_bond` | SPY/TLT | `risk_on` / `risk_off` / `neutral` |
| `sector_rotation` | XLY/XLP | `risk_on` / `risk_off` / `neutral` |

빠진 컴포넌트는 모두 `score: 0`, `data_available: false`, `direction: "unknown"`.

### 1.4 행동 규칙과 남은 질문

**데이터 수집**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `requests` 또는 `yfinance` import 실패 | stderr에 설치 안내, 종료 코드 2. 보고서 없음 | 코드 확인 |
| R-02 | API 키 있음: ETF 일봉 | FMP stable을 먼저 부르고, 응답이 비었거나 요청 심볼 행이 없거나 형식이 틀리면 v3를 부른다. 같은 endpoint가 3번 실패하면 그 실행 동안 그 endpoint를 건너뛴다. 결과에 비어 있지 않은 `historical` 목록이 없으면 yfinance로 넘어간다. stable 응답은 앞에서부터 `days`개로 자른다(내림차순 가정) | 코드 확인 |
| R-03 | API 키 없음 또는 FMP 실패 | yfinance로 `days×1.5` 달력일(`end` = ET 오늘, yfinance `end`는 배타적이라 오늘 봉은 빠진다. 라이브러리 규약이라 추론)을 받아 최근 것부터로 뒤집고 `days`개로 자른다. 어떤 예외든 잡아서 None(그 ETF는 빈 목록). 성공 결과만 캐시 | 코드 확인 |
| R-04 | SPY 일봉이 비어 있음 | 종료 코드 1. SPY 외 ETF가 비면 그 ETF를 쓰는 컴포넌트만 빠진다 | 코드 확인 |
| R-05 | 국채 금리 | API 키가 없으면 요청하지 않고 None. 응답이 비어 있지 않은 list면 그대로, 아니면 None. 429 처리·간격은 ETF와 같은 클라이언트 규칙 | 코드 확인 |
| R-06 | 월봉 축소 | 일봉을 순서대로 보며 연-월마다 처음 만난(= 최근 것부터 정렬이면 그 달의 가장 최근) 쓸 수 있는 일봉 하나를 남기고, 날짜 내림차순으로 정렬한다. 현재 진행 중인 달도 그 달의 최신 일봉으로 한 점이 된다 | 코드 확인 |

**컴포넌트 점수 공통 규칙** (yield_curve의 국채 경로 제외 5개 비율에 같은 helper를 쓴다)

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-07 | 가용성 하한 | 분자·분모 일봉 중 하나라도 비었거나, 둘 중 하나의 월봉이 12개 미만이거나, 맞춘 비율 시계열이 12개 미만이면 `score 0`, `data_available False`, `direction unknown` | 코드 확인 |
| R-08 | 교차 판정(C-02 `detect_crossover`) | 비율 시계열(최근 것부터)이 long+3 = 15개 미만이면 `none`. 아니면 최근 최대 13개 시점의 (6개월 SMA, 12개월 SMA) 쌍을 만들고, 가까운 시점부터 거슬러 처음 발견한 교차를 `golden_cross`(짧은 SMA가 위로) / `death_cross`로 낸다. `bars_ago` = 교차 직후 시점의 순번(0 = 이번 달). 교차가 없고 현재 gap(%) 절댓값이 1 미만이면 `converging`, 아니면 `none` | 코드 확인 |
| R-09 | 전환 신호 점수(C-03 `score_transition_signal`) | 세 층을 더해 0~100으로 자른다. ① 교차: `bars_ago` ≤2 40, ≤5 30, 그 밖 20, `converging`이면 (1 − abs(gap)/임계)×25의 정수부. ② 모멘텀: 3개월 ROC와 12개월 ROC의 부호가 반대면 min(abs(3개월 ROC), 5)/5×30의 정수부, 부호가 반대가 아니고(12개월 ROC가 0인 경우 포함) abs(3개월 ROC) >3이면 10. 둘 중 하나라도 None이면 0. ③ 정렬: 교차 있음 +10, 3개월 ROC가 교차 방향과 같음 +10, 현재 SMA gap(%) >0.5 +10 | 코드 확인 |
| R-10 | direction(C-04 `determine_direction`) — credit, size, equity_bond, sector_rotation | 교차가 있으면 교차 방향. 단 `bars_ago` ≥3이고 3개월 ROC 부호가 반대면 ROC 방향(qualifier `reversing`). 교차가 없으면 3개월 ROC 부호, ROC가 0이거나 None이면 중립 라벨 | 코드 확인 |
| R-11 | concentration의 direction | 교차가 있으면 교차 방향(stale·역모멘텀이면 R-10처럼 뒤집음). 교차가 없으면(`converging` 포함) 6개월 SMA > 12개월 SMA면 `broadening`, 아니면 `concentrating`. 중립 값이 없다 | 코드 확인 |
| R-12 | equity_bond 보정 | R-09 점수에 상관 보정을 더하고 100으로 자른다. 월 수익률은 SPY·TLT 월봉 종가 각각에서 따로 계산한다(날짜로 맞추지 않음). 최근 6개, 12개 수익률의 Pearson 상관(모집단 분산, 한쪽 분산 0이면 0.0)을 구해 6M·12M 부호가 다르면 +20, 같고 차이 >0.3이면 +10. `correlation_regime` = 6M 상관 < −0.3 `negative_strong`, <0 `negative_mild`, <0.3 `near_zero`, 그 밖 `positive`, 6M 상관이 None이면 `unknown` | 코드 확인 |

**수익률 곡선**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-13a | 국채 금리 경로 | 금리 list를 순서대로 보며 연-월마다 처음 만난 행의 `year10 − year2`(소수 6자리 반올림)를 남긴다. `date`·`year10`·`year2` 중 하나라도 없거나 float 변환이 안 되면 그 행을 건너뛴다. `"nan"`처럼 float 변환은 되는 값은 건너뛰지 않아 NaN spread가 그 달 값이 된다. 달이 12개 미만이면 이 경로를 포기하고 R-13b로 간다. 점수는 R-08·R-09와 같지만 gap을 %가 아니라 부호 있는 %p 차이로 보고 임계값이 다르다(C-05: converging 0.10, momentum cap 0.50, 가속 0.30, gap widening 0.05). ROC 대신 3·12개월 **차이**(%p)를 쓴다. direction은 3개월 spread 차이 >0 `steepening`, <0 `flattening`, 그 밖 `stable`. steepening일 때 2Y 3개월 변화 <0이면 `bull_steepener`, 아니고 10Y 변화 >0이면 `bear_steepener`, 그 밖 `mixed_steepener`. `curve_state` 표는 C-05 | 코드 확인 |
| R-13b | SHY/TLT 대체 경로 | 금리가 None·빈 목록이거나 R-13a가 포기하면, SHY/TLT 월봉 비율로 R-07~R-09를 그대로 적용한다. direction은 3개월 ROC <0이면 `steepening`, >0이면 `flattening`(비율 상승 = 평탄화로 해석), 그 밖 `stable`. `curve_state`는 `proxy_only`. 이것도 안 되면 `data_source: none`으로 빠진다 | 코드 확인 |

**합산·레짐**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-14 | composite | 고정 가중치(C-06)로 6개 점수를 가중 합, 소수 1자리. 빠진 컴포넌트의 0점도 그대로 들어간다(재분배 없음). `data_quality.label`: 6/6 Complete, 4~5 Partial, 그 아래 Limited. zone(C-06): ≤20 Stable, ≤40 Early Signal, ≤60 Transition Zone, ≤80 Active Transition, 그 밖 Confirmed Transition(경계값은 아래 zone에 속한다) | 코드 확인 |
| R-15 | 가용 컴포넌트 0개 | stderr 오류, 종료 코드 1, 분류·보고서 없음 | 코드 확인 |
| R-16 | 레짐 가설 점수(C-07) | `data_available`이 거짓인 컴포넌트의 direction은 `unknown`으로 본다. Concentration = concentrating 2 + large_cap_leading 2 + credit stable/easing 1. Broadening = broadening 2 + small_cap_leading 2 + credit stable/easing 1 + sector risk_on 1 + yield steepening 1. Contraction = credit tightening 2 + sector risk_off 2 + equity_bond risk_off 1 + yield flattening 1 − small_cap_leading 1(하한 0). Inflationary = correlation_regime positive 3(near_zero면 1) + equity_bond risk_off 1 | 코드 확인 |
| R-17 | 최고 가설 선택 | Transitional을 뺀 4개를 점수 내림차순 안정 정렬해 첫 번째를 고른다. 동점이면 concentration → broadening → contraction → inflationary 순서가 이긴다. 모두 0이어도 concentration이 고른 값이 된다(아래 R-18 조건이 아니면) | 코드 확인 |
| R-18 | Transitional 전환 | ① 최고점 >0이고 2위와 차이 ≤1(동점 포함)이며, 6개 점수 가중합(빠진 것 0점)이 50 미만이면 `transitional`, `regime_scores.transitional` = 최고점, `tied_regimes` = 상위 둘. ② ①이 아니고 점수 ≥40인 컴포넌트가 3개 이상인데 최고점 <3이면 `transitional`, 확신도 계산에 쓰는 점수 = 신호 컴포넌트 수. ①의 동점이지만 가중합 ≥50이면 ②를 검사하고, ②에도 해당하지 않으면 1위 레짐을 그대로 두고 `tied_regimes`만 채운다. `regime_scores.transitional`은 ①에서만 최고점으로 채워지고 ②에서는 0으로 남는다 | 코드 확인 |
| R-19 | 확신도·전환 확률 | 확신도: 점수 ≥4 high, ≥3 moderate, ≥2 low, 그 밖 very_low. 동점(R-18의 1점 이내)이면 high → moderate. 가용 컴포넌트 ≤3이면 무조건 very_low, 4개면 high/moderate → low. 전환 확률(C-08): 신호 수와 6개 점수 단순평균(빠진 것 0점)으로 high(≥4, ≥50) "70-90%", moderate(≥3, ≥40) "40-60%", low(≥2, ≥30) "20-40%", 그 밖 minimal "<20%". level이 high/moderate일 때만 from/to를 채운다 | 코드 확인 |
| R-20 | 일관성 표 | 선택된 레짐의 기대 방향표(C-09)와 각 컴포넌트 direction을 비교해 `consistent`/`contradicting`/`neutral`(표에 없는 컴포넌트, direction `unknown`). `data_available`은 보지 않지만 빠진 컴포넌트의 direction이 `unknown`이라 결과는 neutral이다 | 코드 확인 |
| R-21 | 출력·다운스트림 | JSON 최상위 키 `metadata`, `composite`, `regime`, `components`. `data_provenance`·`evaluation_coverage`가 없으므로 exposure-coach는 coverage 게이트를 통과(legacy 취급)시키고, `regime.confidence`가 `very_low`이거나 `composite.data_quality`가 형식에 맞지 않으면 레짐 입력을 버린다. 레짐 점수는 exposure-coach 쪽 표(broadening 80, concentration 60, transitional 50, inflationary 40, contraction 20)로 바뀐다 | 코드 확인 |

- 불변식:
  - 모든 컴포넌트 점수와 composite는 0~100이다.
  - 가용 컴포넌트가 3개 이하면 확신도는 항상 `very_low`이고, 그 보고서는 exposure-coach에서 레짐 입력으로 쓰이지 않는다(R-19, R-21).
  - composite는 레짐 선택에 직접 쓰이지 않는다. 다만 R-18 ①의 가중합은 composite와 같은 식이다(반올림 전).
- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-05, R-13a | FMP `treasury-rates` 응답이 최근 것부터 정렬되는가. 코드는 정렬하지 않고 연-월의 첫 행을 그 달 값으로 쓴다 | 오래된 것부터면 그 달의 첫 거래일 금리가 월 값이 되고, `limit`이 최근 구간을 자르는지도 달라진다 | FMP 공식 문서·실응답 확인(외부, 미확인). 함수 docstring은 "Most recent first"라고만 적는다 |
| U-02 | R-02 | FMP stable EOD 응답이 항상 내림차순인가. 코드 주석은 "verified live"라고 적지만 정렬하지 않는다 | 오름차순이면 `days`개 자르기가 가장 오래된 구간을 남긴다 | FMP 응답 확인(외부, 미확인) |
| U-03 | R-03 | yfinance가 결측 행(NaN)을 줄 때 `int(volume)`·`float(close)` 변환 동작 | NaN volume이면 ValueError로 그 ETF의 yfinance 결과 전체가 None이 된다고 추론. NaN close는 통과해 월봉 단계에서 버려진다 | yfinance 버전별 결측 표현 확인 |

- 확인 한계: 실행하지 않았다. FMP·yfinance 응답 형식은 클라이언트 코드가 가정한 것만 봤다.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/macro-regime-detector/scripts/fmp_client.py:L75-L157`, `L204-L342`, `L344-L398`, `L409-L429` | endpoint 순서, stable 조회 구간, 응답 정규화, 429·실패 차단, yfinance 대체, treasury 요청 | R-02, R-03, R-05 |
| C-01b | `skills/macro-regime-detector/scripts/calculators/utils.py:L13-L87` `_usable_price`, `downsample_to_monthly`, `calculate_ratio` | 가격 선택·월봉 축소·비율 정렬 | R-06, R-07 |
| C-02 | `skills/macro-regime-detector/scripts/calculators/utils.py:L90-L246` `compute_sma`, `detect_crossover`, `compute_change`, `_signed_gap`, `compute_roc`, `compute_percentile` | SMA·교차·변화율 정의 | R-08, R-13a |
| C-03 | `skills/macro-regime-detector/scripts/calculators/utils.py:L349-L434` `score_transition_signal` | 3층 점수 | R-09 |
| C-04 | `skills/macro-regime-detector/scripts/calculators/utils.py:L283-L346` `STALE_CROSSOVER_MONTHS`, `determine_direction` | 방향 결정 | R-10 |
| C-04b | `skills/macro-regime-detector/scripts/calculators/concentration_calculator.py:L44-L120` | concentration 전용 방향 규칙 | R-07, R-11 |
| C-04c | `skills/macro-regime-detector/scripts/calculators/equity_bond_calculator.py:L56-L110`, `L135-L159` | 상관 보정·상관 레짐 | R-12 |
| C-05 | `skills/macro-regime-detector/scripts/calculators/yield_curve_calculator.py:L37-L285` | 국채 경로·대체 경로·curve_state·steepening 유형 | R-13a, R-13b |
| C-06 | `skills/macro-regime-detector/scripts/scorer.py:L29-L36`, `L61-L103`, `L545-L607` | 가중치, composite, data_quality, zone | R-14 |
| C-07 | `skills/macro-regime-detector/scripts/scorer.py:L161-L231`, `L322-L391` | 가용 direction, 가설 점수, 정렬·동점·Transitional | R-16~R-18 |
| C-08 | `skills/macro-regime-detector/scripts/scorer.py:L233-L254`, `L394-L454` | 확신도 상한, 전환 확률 | R-19 |
| C-09 | `skills/macro-regime-detector/scripts/scorer.py:L457-L520` | 일관성 기대 방향표 | R-20 |
| C-10 | `skills/exposure-coach/scripts/calculate_exposure.py:L39-L95`, `L184-L204` | 다운스트림 레짐 게이트·점수 표 | R-21 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | `yfinance`가 설치되지 않음 | 종료 코드 2, 보고서 없음 |
| T-02 | R-03, R-05, R-13b | `FMP_API_KEY` 없음 | 모든 ETF가 yfinance에서 오고, 국채 금리는 요청되지 않으며, yield_curve `data_source`가 `shy_tlt_proxy`, `metadata.data_mode` `yfinance_only`, `treasury_data_available` false |
| T-03 | R-07, R-14 | `--days 200`(월봉 약 10개) | 6개 컴포넌트 모두 빠져 R-15로 종료 코드 1 |
| T-04 | R-07, R-14, R-19 | HYG·LQD·XLY 다운로드 실패, 나머지 정상 | credit·sector_rotation 0점·빠짐, composite는 두 가중치(0.25)만큼 0이 섞인 값, `available_count` 4, 확신도는 최대 `low` |
| T-05 | R-08, R-09 | 비율 시계열 14개 | 교차 판정 `none`(15개 미만). 12개월 ROC는 계산된다(13개 이상). 층 ①과 층 ③의 교차 관련 두 항목은 0이고 층 ②와 층 ③의 SMA gap 항목만 점수가 될 수 있다 |
| T-06 | R-17 | 4개 가설 점수가 모두 0이고 신호 컴포넌트 2개 | `current_regime` `concentration`, 확신도 `very_low` |
| T-07 | R-16, R-18 | 6개 모두 가용. credit `tightening`, sector `risk_off`, equity_bond `neutral`(risk_off 아님)·`correlation_regime` `positive`, concentration `broadening`, size `neutral`, yield `stable`, 6개 점수 가중합 45 | 가설 점수 concentration 0, broadening 2, contraction 4, inflationary 3. 1점 차 동점 + 가중합 <50 → `transitional`, `regime_scores.transitional` 4, `tied_regimes` [contraction, inflationary], 확신도 high(4) → 동점 상한 moderate(가용 6개라 추가 상한 없음) |
| T-08 | R-16~R-18 | 6개 모두 가용. credit `tightening`, equity_bond `risk_off`·`correlation_regime` `positive`, yield `flattening`, sector `neutral`, concentration `broadening`, size `neutral`, 6개 점수 가중합 55 | 가설 점수 concentration 0, broadening 2, contraction 4, inflationary 4. 동점이지만 가중합 ≥50이고 최고점 4라 ②도 아니므로 삽입 순서로 `contraction` 유지, `regime_scores.transitional` 0, `tied_regimes` [contraction, inflationary], 확신도 high → moderate |
| T-09 | R-13a | 국채 spread가 12개월 전 −0.5%p, 3개월 전 −0.1%p, 지금 +0.2%p | 3개월·12개월 차이를 %p로 쓰므로(3개월 +0.3, 12개월 +0.7) 음수 기준값에서 부호가 뒤집히지 않고, 3개월 차이 >0이라 `steepening` 판정 |
| T-10 | R-12 | TLT 월봉에 한 달이 빠짐 | SPY·TLT 수익률 목록이 그 지점부터 한 칸씩 어긋난 채 상관을 계산한다 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map

| R-ID / T-ID | 근거 (repo@9d83e78 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/macro-regime-detector/scripts/macro_regime_detector.py:L53-L94`, `L130-L139` | — |
| R-02 | C-01, `skills/macro-regime-detector/scripts/fmp_client.py:L166` `_ENDPOINT_FAILURE_THRESHOLD`, `L311-L315`, `L199` `max_retries = 1`, `L222-L238` 429 카운터 | 생성 파일 헤더(L1-L4)가 원본을 `scripts/fmp_client/`라고 적는다. 원본은 보지 않았다 |
| R-03 | C-01 | 예외를 모두 잡는 `except Exception`(L393). `_et_today()`(L55-L72) 호출(L359)도 이 try 안이다. stable 경로의 호출(L83)은 `_request_with_fallback` L262에서 try 밖이다. `end` 배타 동작은 yfinance 라이브러리 규약(코드 밖, 추론) |
| R-04 | `skills/macro-regime-detector/scripts/macro_regime_detector.py:L159-L173` | — |
| R-05 | C-01, `skills/macro-regime-detector/scripts/macro_regime_detector.py:L177-L181` | 대체 경로 선택은 계산기 안(R-13b) |
| R-06 | C-01b | docstring(L23)은 "last business day of each month"라고 적지만 본문은 그 달에서 가장 최근의 쓸 수 있는 일봉을 쓰므로 진행 중인 달은 월말이 아닌 최신 일봉이 들어간다 |
| R-07 | 각 계산기 `L39-L50`(credit·size), `skills/macro-regime-detector/scripts/calculators/sector_rotation_calculator.py:L38-L49`, `skills/macro-regime-detector/scripts/calculators/equity_bond_calculator.py:L47-L59`, C-04b | — |
| R-08 | C-02 | `max_lookback` = min(len, 24) → 쌍 최대 13개 |
| R-09 | C-03, 층 ② 가속 분기 `utils.py:L404` | 모듈 docstring의 0~20/20~40 구간 설명(예: concentration L11-L16)은 해석 문구이고 계산식은 이 helper뿐이다 |
| R-10 | C-04 | — |
| R-11 | C-04b | — |
| R-12 | C-04c, `skills/macro-regime-detector/scripts/calculators/utils.py:L249-L280` `compute_rolling_correlation` | 모듈 docstring(L15)의 "Correlation sign change"는 본문에서 시간에 따른 변화가 아니라 6M과 12M 상관의 부호 비교(L95)다. 월 수익률 비정렬은 `_compute_monthly_returns` 호출(L82-L83)이 날짜 없이 종가 목록만 받는 것으로 확인 |
| R-13a | C-05, `yield_curve_calculator.py:L85-L92` 행 건너뛰기, `L163-L168` direction | `float("nan")`은 예외 없이 통과한다(Python 동작) |
| R-13b | C-05 | — |
| R-14 | C-06 | `macro_regime_detector.py:L257-L264`는 `data_available` 기본값을 False로 넘기지만 scorer는 키가 없으면 True로 본다(L85). CLI는 6개 키를 항상 넘기므로 차이가 드러나지 않는다 |
| R-15 | `skills/macro-regime-detector/scripts/macro_regime_detector.py:L277-L284` | — |
| R-16 | C-07 | — |
| R-17 | C-07 | Python `sorted`의 안정 정렬과 dict 삽입 순서(L184-L190)로 동점 순서 결정 |
| R-18 | C-07, `scorer.py:L224-L231` ①·② 분기 | 모듈 docstring(L24) "Transitional: 3+ components signaling, unclear pattern"은 ② 조건만 설명한다. ① 동점+가중합<50 경로(L224-L226)는 docstring에 없다 |
| R-19 | C-08 | 함수 docstring(L144-L145) "Confidence is capped when data availability is limited"와 일치 |
| R-20 | C-09 | — |
| R-21 | `skills/macro-regime-detector/scripts/macro_regime_detector.py:L302-L322`, `skills/macro-regime-detector/scripts/report_generator.py:L11-L15`, C-10, `skills/exposure-coach/scripts/evaluation_coverage.py:L58-L65` | provenance·coverage 부재는 `analysis` dict(L302-L315)에 키가 없는 것으로 확인. 다운스트림 소비 규칙은 05 스펙 범위 |

### 2.2 코드 읽는 순서
`macro_regime_detector.py` `main` → `fmp_client.get_historical_prices`·`get_treasury_rates` → `calculators/utils.py`(월봉·교차·점수 helper) → 계산기 6개(구조가 같고 concentration·yield_curve·equity_bond만 다르다) → `scorer.calculate_composite_score` → `scorer.classify_regime`.

### 2.3 비교·재사용 출처
- 시장 폭·상승 추세 점수(`01-market-breadth-uptrend.md`)는 "높을수록 건강" 방향이고 빠진 컴포넌트를 재분배(breadth)하거나 50으로 둔다(uptrend). 이 스펙은 "높을수록 변화 중" 방향이고 빠진 컴포넌트를 0으로 둬 composite를 낮춘다.

### 2.4 검토 기록
- 방식: 독립 검토(검토자 서브에이전트) + 작성 세션 반영
- 대조한 R-ID: R-01, R-04~R-08, R-10~R-12, R-13b, R-14~R-17, R-19~R-21 일치. R-02(429 카운터 초기화 조건), R-03(yfinance `end` 배타), R-09(층 ② 가속 분기 조건), R-13a(NaN 행 통과), R-18(동점·가중합 ≥50에서도 ② 검사, `regime_scores.transitional`은 ①에서만. 1.3 행도 수정) 불일치→수정. 1.2 시계(tzdata 부재 시 경로별 동작) 수정. T-07·T-08 입력 조합 불성립(concentration 4점은 concentrating·large_cap_leading이고 credit이 stable/easing이 아닐 때만 나오고, 그러면 broadening은 sector risk_on·yield steepening으로 최대 2점이라 4·3과 4·4 짝을 만들 수 없음)→ scorer.py L322-L391로 손계산해 교체. T-09 입력 보강(3개월 전 spread). T-02~T-06, T-10 일치
- 대조하지 않은 R-ID: 없음
- 재구현: 미수행
