---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
sources:
  - skills/vcp-screener/scripts/screen_vcp.py
  - skills/vcp-screener/scripts/scorer.py
  - skills/vcp-screener/scripts/calculators/trend_template_calculator.py
  - skills/vcp-screener/scripts/calculators/vcp_pattern_calculator.py
  - skills/vcp-screener/scripts/calculators/volume_pattern_calculator.py
  - skills/vcp-screener/scripts/calculators/pivot_proximity_calculator.py
  - skills/vcp-screener/scripts/calculators/relative_strength_calculator.py
  - skills/vcp-screener/scripts/calculators/execution_state.py
  - skills/vcp-screener/scripts/calculators/pattern_classifier.py
  - skills/vcp-screener/scripts/calculators/setup_candidate_calculator.py
  - skills/vcp-screener/scripts/calculators/setup_rank_calculator.py
  - skills/vcp-screener/scripts/calculators/breakout_today_calculator.py
  - skills/vcp-screener/scripts/us_universe.py
  - skills/vcp-screener/scripts/price_bar_utils.py
  - skills/vcp-screener/scripts/_price_bars.py
  - skills/vcp-screener/scripts/coverage_client.py
  - skills/vcp-screener/scripts/evaluation_coverage.py
  - skills/vcp-screener/scripts/fmp_client.py
  - skills/vcp-screener/scripts/report_generator.py
  - skills/breakout-trade-planner/scripts/plan_breakout_trades.py
  - skills/stanley-druckenmiller-investment/scripts/report_loader.py
depends: []
status: ready
---

# VCP 종목 점수 (5개 컴포넌트·state cap·등급, setup tier 순위·당일 돌파)

> 미국 종목 유니버스와 FMP 일봉·시세·SPY를 받아, 시세 사전 필터와 Trend Template 게이트를 통과한 종목마다 VCP 5개 컴포넌트 점수를 가중합해 0~100 `composite_score`와 등급을 내고, 실행 상태(execution state)로 등급 상한을 씌운 뒤, 별도 축으로 setup 후보 순위와 당일 돌파 여부를 붙여 JSON으로 낸다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. **유니버스**: `--universe`(직접 입력) / `--universe-us`(FMP company-screener) / 기본 S&P 500 구성 종목. 기호는 공백 제거·대문자·중복 제거한다(R-01).
2. **Phase 1 사전 필터(시세만)**: 5개씩 묶은 FMP quote로 가격·거래량·52주 고저 조건을 보고, 통과 종목을 "Stage 2 가능성 점수" 내림차순으로 정렬해 `--max-candidates`개만 남긴다(R-02).
3. **이력 수집**: SPY와 후보마다 260봉 일봉을 받는다. SPY는 253봉 이상, 후보는 30봉 이상이 날짜 역순(최신 먼저)으로 엄격히 정렬돼 있어야 한다(R-03).
4. **Phase 2 게이트**: 소비할 창의 가격·거래량 결측을 먼저 본 뒤, 30~199봉 신규 상장주는 "상장 이후 고점 대비 25% 이내" 규칙으로, 나머지는 Trend Template raw 점수 ≥ `--trend-min-score`로 통과를 정한다(R-04).
5. **Phase 3 점수**: 가격이 정체된 종목을 빼고, 종목마다 VCP 패턴 → RS → Trend Template → 거래량 → 피벗 근접도 → 실행 상태 → 패턴 유형 → 가중 합성 점수(state cap 포함) 순으로 계산한다. 소비한 봉에 결측이 있으면 0점이 아니라 **제외**한다(R-05~R-13, R-18).
6. **유니버스 단위 보정**: 253봉 이상 이력을 가진 종목끼리 RS를 백분위로 다시 매겨 RS 점수와 합성 점수를 다시 계산하고, setup 후보 tier의 순위·focus를 매기고, `entry_ready`를 계산한다(R-10, R-14, R-16).
7. **출력**: 합성 점수 내림차순 정렬 → `--mode prebreakout`·`--strict` 필터 → 상위 `--top`개를 `results`에, 요약·평가 커버리지는 전체 기준으로 JSON에 쓴다(R-15, R-19).

### 1.2 범위·통합 지점 [필수]
- 제공: 유니버스·사전 필터, 5개 컴포넌트 점수 규칙, 가중 합성·등급·state cap, 실행 상태·패턴 유형, `entry_ready`, setup 후보 tier와 순위·focus, 당일 돌파 표시(early entry·setup-pivot), 다운스트림이 읽는 JSON 필드.
- 제외: markdown 리포트 문구·레이아웃, 콘솔 출력, Finviz URL(`report_finviz_urls`), 과거 단일 종목 모드(`--history`, `historical_*`, `forward_outcome.py`), `eval_minervini_recall.py`, 테스트, 패키징. 범위 승인(점수 기준·데이터·과정) 밖이다.
- 외부 의존·선행 계약: FMP API 키(`--api-key` 또는 `FMP_API_KEY`). 데이터 client는 S2(`fmp_client.py` 생성형, `_price_bars.py`)를 쓴다. 공개 S&P 500 CSV(GitHub `datasets/s-and-p-500-companies`)를 FMP 실패 시 폴백으로 쓴다. 선행 스펙 없음.
- 소유 상태·부작용: 실행 동안 FMP client의 메모리 캐시(키 `prices_<sym>_<days>` 등)와 엔드포인트 circuit breaker. `--output-dir`(기본 `reports/`)에 `vcp_screener_<YYYY-MM-DD_HHMMSS>.json`·`.md`를 새로 쓴다. 영속 상태 없음.

### 1.3 인터페이스와 데이터 의미 [필수]

**입력 데이터**

| 데이터 | 제공자·endpoint | 쓰는 필드 | 기간·최소 관측 | 결측·이상값 처리 |
|---|---|---|---|---|
| S&P 500 구성 | FMP `/stable/sp500-constituent`(v3 URL을 stable로 변환) → 실패 시 공개 CSV | `symbol`, `name`, `sector` | — | 둘 다 실패 → 종료 코드 1 |
| US 상장 유니버스 | FMP `/stable/company-screener` (NASDAQ·NYSE·AMEX, ETF·펀드 제외, 활성, price>10, volume>200000, limit 10000) | `symbol`, `exchangeShortName`/`exchange`, `price`, `volume`, `isEtf`, `isFund`, `isActivelyTrading`, `companyName`, `sector` | — | 응답이 list가 아니거나 선택 결과가 비면 종료 코드 1. 필터는 코드에서 한 번 더 적용 |
| 시세 | FMP `/stable/quote` → v3 `/api/v3/quote/{syms}` 폴백, 5종목씩 | `price`, `yearHigh`, `yearLow`, `avgVolume`(있으면) 아니면 `volume`, `marketCap`, `name`, `sector`, `date` | 실행 시점 1건 | 시세 없음 → 평가 불가 사유 기록. 거래량 필드가 비정상 → `price_bar_gap` 제외. `price`·`yearHigh`·`yearLow` 누락/비유한/≤0 → `missing_data`/`invalid_data` |
| 일봉 | FMP `/stable/historical-price-eod/full`(from=오늘(뉴욕)−2×days 달력일, to=오늘, 앞 `days`행으로 자름) → v3 `historical-price-full?timeseries=days` | `date`, `high`, `low`, `close`(없을 때만 `adjClose`), `volume` | 후보·SPY 모두 `days=260` 요청. SPY ≥253행, 후보 ≥30행 | 날짜가 `YYYY-MM-DD`가 아니거나 중복·역전 → 평가 불가. 값 검증은 각 계산기가 실제로 읽는 봉만 한다(S2 `read_price`: 유한·양수 숫자만 유효, 거래량만 0 허용, bool·문자열·NaN은 결측) |

**점수에 영향을 주는 CLI 옵션**(괄호는 허용 범위. 범위 밖이면 argparse 오류로 종료)

| 옵션 | 기본값 | 영향 |
|---|---|---|
| `--max-candidates` | 100 (≥1) | 사전 필터 통과 중 상위 N개만 분석. `--full-sp500`·`--universe-us`면 무시하고 전부 |
| `--trend-min-score` | 85.0 (0~100) | Phase 2 게이트(Trend Template raw 점수 하한) |
| `--ext-threshold` | 8.0 (0<x<50, main에서 검사) | SMA50 이격 감점 시작점 |
| `--min-contractions` | 2 (2~4) | 유효 VCP의 최소 수축 수 |
| `--t1-depth-min` | 10.0 (1~50) | T1 최소 깊이 %. 계산기 함수 기본값 8.0과 다르다 |
| `--contraction-ratio` | 0.70 (0.1~1.0) | 연속 수축 깊이 비율 상한. 계산기 함수 기본값 0.75와 다르다 |
| `--atr-multiplier` | 1.5 (0.5~5) | ZigZag 반전 임계 = ATR(14)×값 |
| `--min-contraction-days` | 5 (1~30) | 수축 하나의 최소 봉 수 |
| `--lookback-days` | 120 (30~365) | VCP 패턴·거래량 창 |
| `--breakout-volume-ratio` | 1.5 (0.5~10) | 돌파 거래량 배수(50일 평균 대비) |
| `--max-sma200-extension` | 50.0 | SMA200 대비 이 % 초과면 Overextended |
| `--wide-and-loose-threshold` | 15.0 | 마지막 수축 깊이가 이 % 초과이고 10봉 미만이면 wide-and-loose |
| `--min-atr-pct` | 1.0 | 최근 10봉 평균 일중 범위 %가 이보다 작으면 정체 종목으로 제외 |
| `--max-above-pivot` / `--max-risk` / `--no-require-valid-vcp` | 3.0 / 15.0 / off | `entry_ready` 판정만 바꾼다(점수 불변) |
| `--mode` | `all` | `prebreakout`이면 `entry_ready`인 종목만 출력 |
| `--strict` | off | `valid_vcp` 참이고 상태가 `Pre-breakout`/`Breakout`인 종목만 출력 |
| `--top` | 20 | `results`에 담을 개수(요약·커버리지는 전체 기준) |

**출력 필드**(`results[]` 원소. 범위·방향)

| 필드 | 타입·범위 | 의미 |
|---|---|---|
| `composite_score` | float 0~100, 소수 1자리, 높을수록 좋음 | 5개 컴포넌트 가중합(R-11) |
| `rating` | `Textbook VCP` > `Strong VCP` > `Good VCP` > `Developing VCP` > `Weak VCP` > `No VCP` | cap 적용 후 등급 |
| `quality_rating` | 같은 집합 | state cap·wide-and-loose cap 적용 **전**, `valid_vcp` 보정 **후** 등급 |
| `rating_description`, `guidance` | string | 등급별 고정 문구(최종 `rating` 기준) |
| `valid_vcp` | bool | 수축 검증 통과 여부(R-07) |
| `execution_state` | `Invalid`/`Damaged`/`Overextended`/`Extended`/`Early-post-breakout`/`Breakout`/`Pre-breakout` | R-12 |
| `execution_state_reasons` | list[string] | 판정 근거 한 줄 |
| `pattern_type` | `Damaged`/`Extended Leader`/`Post-breakout`/`Textbook VCP`/`VCP-adjacent` | R-13 |
| `wide_and_loose`, `state_cap_applied`, `cap_reason` | bool, bool, string|null | cap 적용 기록 |
| `sma200_distance_pct` | float(1자리)|null | (quote price − SMA200)/SMA200×100 |
| `distance_from_pivot_pct` | float|null, 양수=피벗 위 | R-09 |
| `weakest_component`/`weakest_score`, `strongest_component`/`strongest_score` | label, 0~100 | 5개 중 최소·최대(동점이면 가중치 dict 순서상 앞) |
| `trend_template`, `vcp_pattern`, `volume_pattern`, `pivot_proximity`, `relative_strength` | object | 각 계산기 결과 전체. `score`(0~100)와 근거 수치 |
| `setup_candidate` | object | R-16. `candidate`, `setup_type`, `entry_zone`, `pivot_price`, `distance_to_pivot_pct`, `rank`, `rank_score`(0 best~1 worst), `focus`, `young_stock` 등 |
| `early_entry`, `breakout_today` | object | R-17. `triggered_today` bool |
| `entry_ready` | bool | R-14 |
| `symbol`, `company_name`, `sector`, `price`(quote), `market_cap` | — | 식별·시세 |

JSON 최상위: `schema_version`("1.0"), `metadata`(`funnel`{`universe`,`pre_filter_passed`,`trend_template_passed`,`vcp_candidates`}, `tuning_params`, `price_bar_gap_exclusions`(있을 때) 등), `results`(상위 `--top`), `summary`, `sector_distribution`, `finviz_urls`, `evaluation_coverage`(`universe_size`, `evaluated`, `not_evaluated`, `not_evaluated_reasons`, `verdict` = `complete`|`partial`|`not_evaluable`).

### 1.4 행동 규칙과 남은 질문 [필수]

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 유니버스 선택 | `--universe`와 `--universe-us` 동시 지정은 오류. 직접 입력이면 섹터·이름 맵 없이 quote의 `name`·`sector`로 채운다. 기호는 `strip().upper()` 후 순서 유지 중복 제거. 커버리지의 분모(`universe_size`)는 이 목록 길이다 | 코드 확인 |
| R-02 | 사전 필터 | 시세 누락·거래량 필드 비정상·`price/yearHigh/yearLow` 결측은 "평가 불가"로 기록하고 건너뛴다. 나머지는 price>10, 거래량(`avgVolume` 우선, 없으면 당일 `volume`)≥200000, yearLow>0, (price−yearLow)/yearLow ≥0.20, yearHigh>0, (yearHigh−price)/yearHigh ≤0.30을 모두 만족해야 통과. 52주 저점 조건만 걸린 종목은 그 조건을 건너뛰고 다시 봐서 통과하면 "신규 상장 확인 대기"로 표시한다. 가능성 점수 = min((price−low)/low, 1)×50 + (1−(high−price)/high)×50. 정렬 키는 (대기 종목 여부, −점수)라서 대기 종목은 항상 뒤로 간다 | 코드 확인 |
| R-03 | 이력 검증 | SPY는 `history_problem(benchmark=True)`로 253행 이상·날짜 엄격 역순만 본다(값 검증 없음). 실패해도 중단하지 않고 각 후보를 `benchmark_unavailable`로 기록한다. SPY 종가 결측은 RS 계산기가 읽는 끝점(0번, 63/126/189/252번, 부분 기간이면 min(종목, SPY 행 수)−1번)에서만 드러나고, 그때 RS가 `data_available: false`(`data_gaps.source` = `benchmark`)를 내 후보가 `price_bar_gap`으로 제외된다(Phase 2 RS 또는 Phase 3 RS). 결측 끝점이 0번이면 63행 이상 모든 후보, 63/126/189/252번이면 그 기간을 쓰는 후보 전부가 제외된다. 후보는 30행 이상·날짜 엄격 역순. 대기 종목인데 행 수가 30~199 밖이면 사전 필터 탈락과 같은 "평가 완료"로 처리한다 | 코드 확인 |
| R-04 | Phase 2 게이트 | 먼저 VCP 창(앞 `lookback`봉)의 high/low/close와 앞 min(50, lookback)봉의 volume 결측을 본다. 결측이면 `price_bar_gap`으로 제외. 30≤행<200이면 Trend Template을 건너뛰고, 모든 봉의 high와 최신 close가 유효할 때 "최신 종가가 상장 이후 최고가 대비 25% 이내"면 통과(행 수만으로 판단하므로 대기 표시가 없는 종목도 이 길로 간다). 그 외에는 RS(R-10 1단계)로 `rs_rank_estimate`를 구해 Trend Template을 계산하고 `raw_score` ≥ `--trend-min-score`면 통과. RS·TT 결과에 `error`가 있으면 `analysis_failed` | 코드 확인 |
| R-05 | Phase 3 진입 | 최근 10봉 평균 (high−low)/close×100 < `--min-atr-pct`면 정체 종목으로 건너뛴다(커버리지상 "평가 완료"로 남는다). 그 10봉에 결측이 있으면 `price_bar_gap` 제외. 이어 `analyze_stock`이 VCP → RS → TT → 거래량 → 피벗 → 실행 상태 → 패턴 유형 → 합성 순으로 계산한다. VCP·RS·TT·거래량 중 하나라도 `data_available: false`면 그 종목을 결과에서 빼고 `metadata.price_bar_gap_exclusions`에 {symbol, reason, data_gaps}를 남긴다 | 코드 확인 |
| R-06 | Trend Template 점수 | 50봉 미만이면 score 0·error. 7개 기준(C-02)을 각각 14.3점, `raw_score`=min(100, round(통과수×14.3,1)), `passed`=raw≥85(6/7 이상). 기준 3은 222봉 이상일 때만 SMA200(오늘) > SMA200(22봉 전)으로 판단하고, 200~221봉이면 실패 처리. 기준 7은 RS 계산기의 **절대 구간** `rs_rank_estimate` > 70(백분위 재순위 전 값). 최종 `score`=max(0, raw + SMA50 이격 감점)(C-03). SMA200 이격 감점은 계산만 하고 점수에 넣지 않는다. 가격은 quote `price`(없으면 최신 close), 52주 고저는 quote 값 | 코드 확인 |
| R-07 | VCP 수축 점수 | 앞 `lookback`봉을 시간순으로 뒤집어 쓴다(30봉 미만이면 score 0). ATR(14)×`atr_multiplier` ZigZag로 스윙 고·저점을 찾고, 둘 중 하나라도 없으면 5봉 고정창 방식으로 대체. 가장 높은 스윙 고점 3개를 각각 출발점으로 최대 4개 수축을 만들고 (유효 여부, 점수, 수축 수) 사전식 최대를 고른다. 수축 수 < `min_contractions`면 score 0·`valid_vcp` false. 검증·점수는 C-05, C-06. 피벗은 수축 수와 무관하게 계산한다: 수축이 1개 이상이면 마지막 수축의 고점, 0개면 마지막 스윙 고점. 피벗이 None인 것은 스윙 고·저점이 없을 때(`Insufficient swing points detected`)뿐이다. 그래서 수축이 부족해 VCP 점수가 0이어도 피벗 근접도·실행 상태·`entry_ready`는 그 피벗으로 계산되고, 수축 0개면 마지막 수축 저점이 없어 손절가·`risk_pct`가 None이며 R-12 규칙 2(Damaged)를 건너뛴다 | 코드 확인 |
| R-08 | 거래량 점수 | 20봉 미만 score 0. 앞 50봉과 수축 구간 봉의 volume 결측은 제외 처리(R-18). 50일 평균(행이 적으면 있는 만큼)이 0 이하면 score 0·error. 그다음 close 결측도 제외 처리한다: 피벗이 있으면 0번 봉, 그리고 최근 20봉(0~19번) 중 거래량이 50일 평균을 넘는 봉 i마다 i·i+1번 봉의 close. dry-up 비율 = (1~10번 봉 평균, 0번 봉 제외)/50일 평균. 기본 점수·가감은 C-07. 돌파 가산(+10)은 최신 close > 피벗이고 0번 봉 거래량 ≥ `breakout_volume_ratio`×평균일 때. 결과 0~100으로 자른다 | 코드 확인 |
| R-09 | 피벗 근접도 점수 | 피벗이 없거나 ≤0이면 score 0(`NO PIVOT`). 거리 = (quote price − 피벗)/피벗×100. 구간표는 C-08. 손절가 = 마지막 수축 저점×0.99(수축 0개면 손절가·`risk_pct` None, R-07). 가격 ≤ 손절가면 score 0, `risk_pct` null, `BELOW STOP LEVEL` | 코드 확인 |
| R-10 | RS 점수 2단계 | 1단계(종목별): SPY 대비 63/126/189/252봉 수익률 차이로 `weighted_rs` = Σ(상대 수익률×가중치)/Σ가중치(가중치 40/20/20/20%. 기간 길이의 절반을 넘는 이력만 있으면 가용 봉 수로 수익률을 구하고 가중치를 절반으로 넣은 뒤 재정규화)를 구해 절대 구간표로 점수화(C-10). 종목·SPY가 63봉 미만이면 score 0·error(제외 아님). 2단계(유니버스): Phase 3 결과 중 **이력 253행 이상**인 종목만 모아 `weighted_rs` 오름차순 백분위(동점은 같은 백분위 = 동점 묶음 끝 순위/n)로 점수를 다시 매기고, 모집단 크기별 상한을 씌운다(C-11). 2단계에 들어간 종목만 합성 점수·등급·cap을 다시 계산한다. 253행 미만 종목은 1단계 절대 점수를 그대로 쓴다. Trend Template 점수는 다시 계산하지 않는다 | 코드 확인 |
| R-11 | 합성·등급·cap | 합성 = Σ 점수×가중치(25/25/20/15/15), round 1자리(C-01). 등급 구간 90/80/70/60/50(C-01). `valid_vcp` false이고 합성 ≥70이면 등급을 `Developing VCP`로 낮추고 이것이 `quality_rating`이 된다. 이어 실행 상태별 최대 등급으로 낮추고(C-09), `wide_and_loose`면 Textbook/Strong/Good을 `Developing VCP`로 낮춘다. cap은 합성 점수 숫자를 바꾸지 않는다 | 코드 확인 |
| R-12 | 실행 상태 | 위에서 아래 첫 일치(C-09): price<SMA50 그리고 SMA50<SMA200 → Invalid / price<마지막 수축 저점 → Damaged(수축 0개면 건너뜀) / price<SMA50 → Damaged / SMA200 이격 > `max_sma200_extension` → Overextended / 피벗 거리 없음(피벗 None = 스윙 점 없음, 또는 quote price ≤0) → Pre-breakout / 피벗 거리 >10 → Overextended / >5 → Extended / >3 → Early-post-breakout / ≥0이고 돌파 거래량 → Breakout / ≥0 → Early-post-breakout / 음수 → Pre-breakout. SMA가 없는(None) 규칙은 건너뛴다 | 코드 확인 |
| R-13 | 패턴 유형 | Invalid·Damaged → `Damaged`. Overextended·Extended → valid면 `Extended Leader` 아니면 `VCP-adjacent`. Early-post-breakout·Breakout → valid면 `Post-breakout` 아니면 `VCP-adjacent`. Pre-breakout에서 invalid 또는 wide-and-loose → `VCP-adjacent`. 수축 ≥3, 마지막 깊이 ≤10%(없으면 통과), dry-up ≤0.7(없으면 실패)이면 `Textbook VCP`, 아니면 `VCP-adjacent`. 점수에는 영향 없음 | 코드 확인 |
| R-14 | `entry_ready` | 상태가 Invalid·Damaged·Overextended·Extended·Early-post-breakout이면 false. 그 외(Breakout·Pre-breakout)에서 (`--no-require-valid-vcp`가 없으면) valid_vcp, 피벗 거리 −8 ≤ d ≤ `--max-above-pivot`, dry-up ≤1.0, `BELOW STOP LEVEL` 아님, 0 < `risk_pct` ≤ `--max-risk`를 모두 만족해야 true. 점수를 바꾸지 않는다 | 코드 확인 |
| R-15 | 정렬·필터·출력 | RS 재순위·setup 순위·`entry_ready` 계산 후 합성 점수 내림차순 정렬(안정 정렬). `--mode prebreakout` → `entry_ready`만. `--strict` → valid이고 Pre-breakout/Breakout만. `results`=앞 `--top`개, `summary`·`sector_distribution`·`finviz_urls`=필터 후 전체. 평가 커버리지는 유니버스 각 기호의 최종 사유로 계산하고 사유 없음(None)을 "평가 완료"로 센다. `--max-candidates`에 잘린 종목은 `candidate_limit` 사유라 `partial`이 된다 | 코드 확인 |
| R-16 | setup 후보 tier | 점수·`valid_vcp`·상태와 독립. 최근 260봉의 high/low/close가 하나라도 비정상이면 `data_available: false`(종목은 제외하지 않음). VCP 변형(250봉, 짧은 눌림 병합, 미확정 마지막 눌림 포함, 마지막 수축이 가장 얕고 ≤0.70×T1, T1≥10%, 기간≥15봉, 마지막 저점 미이탈·이전 종가 피벗 미돌파), 컵·핸들/치트(컵 15~250봉, 깊이 12~50%, 왼쪽 립까지 ≥25% 상승, 3~30봉 휴지), 짧은 베이스(8~21봉, 직전 40봉 대비 ≥20% 상승, 낙폭 ≤20%, 종가>SMA50, 후반 거래량 ≤ 전반) 순으로 시도해 최신 종가가 피벗 −8%~+3%면 `candidate` true. 후보끼리 (12개월 RS 대 SPY 큰 순, 50일 평균 거래대금 큰 순, 10/50일 거래량 비 작은 순) 세 순위 비율(0=최고)의 평균으로 `rank`를 매기고, 계산 불가 값은 가운데(0.5)로 둔다. `focus` = 12개월 RS 상위 절반(결측은 항상 아님) ∧ 피벗 거리 ≥−5% ∧ 베이스 깊이 ≤8%. 봉 값 검증은 `_ok_bar`(`float()` 변환 후 유한·양수, bool 제외)라 숫자 문자열 `"12.3"`도 유효로 본다(S2 `read_price`와 다름) | 코드 확인 |
| R-17 | 당일 돌파 | 51봉(오늘+50) 중 하나라도 비정상이면 early entry는 `data_available: false`, setup-pivot은 false. early entry: 1~n봉(n=3~10) 중 가장 짧은 "범위 ≤8%·평균 거래량 ≤50일 평균" 휴지의 고점을 오늘 종가가 넘고, 오늘 거래량 ≥1.4×평균, 종가>SMA50이면 `triggered_today`. setup-pivot: 어제까지 이력(1~260번 봉)으로 계산한 setup 후보 피벗을 오늘 종가가 넘고 거래량 ≥1.4×평균. 봉 값 검증은 `_num`(`float()` 변환 후 유한, high/low/close는 양수, volume은 0 허용, bool 제외)이라 숫자 문자열도 유효로 본다(S2 `read_price`와 다름). 점수 불변 | 코드 확인 |
| R-18 | 결측 처리의 비대칭 | (a) 계산기가 **실제로 읽는 봉**에 결측·비정상 값이 있으면 그 종목을 0점 처리하지 않고 결과에서 뺀다(`price_bar_gap`). (b) 반면 "이력이 짧다"류(RS 63봉 미만, TT 50봉 미만, VCP 30봉 미만, 수축 부족, 피벗 없음(스윙 점 없음), 거래량 평균 0)는 해당 컴포넌트 score 0으로 남기고 합성에 넣는다. 0번 봉(quote)과 이력의 날짜 정합은 검사하지 않는다 | 코드 확인 |
| R-19 | 다운스트림 계약 | `breakout-trade-planner`는 결과 원소에서 `symbol`, `sector`, `price`, `composite_score`, `execution_state`, `valid_vcp`, `vcp_pattern.pivot_price`, `vcp_pattern.contractions[-1].low_price`를 필수로, Breakout이면 `volume_pattern.breakout_volume_detected`, `pivot_proximity.distance_from_pivot_pct`를 읽는다. `stanley-druckenmiller-investment`는 `results[].rating` 문자열과 `metadata.funnel.universe`·`trend_template_passed`를 읽는다. 이 스킬 안에서 exposure-coach가 읽는 필드는 찾지 못했다 | 코드 확인 |
| R-20 | API 실패 | 요청 간 0.3초 간격. 429는 60초 기다려 1회 재시도하고, 다시 429면 이후 모든 요청이 즉시 실패(None)한다. 200인데 JSON이 깨지면 1회 재시도. stable 실패 시 v3로 폴백하고 같은 엔드포인트가 연속 3회 실패하면 실행 끝까지 끈다. 실패한 기호는 커버리지 사유(`plan_gated`/`provider_error`/`invalid_data`/`missing_data`)로 남는다 | 코드 확인 |

- 불변식: `composite_score`는 cap 전후 같은 값이다(cap은 등급만 바꾼다). 결과에 남은 종목의 5개 컴포넌트 계산에서 읽은 봉은 모두 유효 값이다(R-18 a). `quality_rating` ≥ `rating`(등급 순서상).
- 미결정: 없음.
- 확인 한계:
  - 실행하지 않았다. 사례 값은 코드를 손으로 따라 계산했다.
  - quote `price`와 일봉 최신 `close`가 같은 시점인지(장중 실행 시 `price`는 장중가일 수 있음)는 FMP 동작이라 미확인이다. 코드는 TT·피벗·실행 상태·SMA200 이격에 quote `price`를, 거래량 돌파·setup·당일 돌파에 최신 `close`를 쓴다.
  - FMP stable EOD의 `close`가 분할·배당 조정값인지 미확인. 코드는 `close`가 있으면 그것을, 없을 때만 `adjClose`를 쓴다(`price_bar_utils.close_bar`). 단, VCP 패턴·거래량 창·setup tier는 `close`만 읽는다.
  - `/stable/quote`에 `avgVolume`이 없다는 것은 원본 주석(`screen_vcp.py:326-328`)의 주장이고 FMP 문서로 확인하지 않았다.

### 1.5 필수 코드 참조 [필수]
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/vcp-screener/scripts/scorer.py:35-41` `COMPONENT_WEIGHTS`, `skills/vcp-screener/scripts/scorer.py:91-132` `calculate_composite_score`, `skills/vcp-screener/scripts/scorer.py:201-238` `_get_rating` | 가중치, 합산·반올림, valid 보정 → state cap → wide-and-loose 순서, 등급 하한 | R-11 |
| C-02 | `skills/vcp-screener/scripts/calculators/trend_template_calculator.py:44-183` `calculate_trend_template` | 최소 봉 수, 소비 창별 결측 검사(222/200/150/50), 7개 기준, raw·pass | R-06 |
| C-03 | `skills/vcp-screener/scripts/calculators/trend_template_calculator.py:266-303` `_calculate_extended_penalty`, `_sma` | SMA50 이격 감점 −5/−10/−15/−20 (기준+0/4/10/17%) | R-06 |
| C-04 | `skills/vcp-screener/scripts/calculators/vcp_pattern_calculator.py:228-368` `_calculate_atr`, `_zigzag_swing_points`, `_find_swing_highs/_lows` | ATR(단순평균 TR), ZigZag, 5봉 고정창 | R-07 |
| C-05 | `skills/vcp-screener/scripts/calculators/vcp_pattern_calculator.py:129-160` 다중 출발, `skills/vcp-screener/scripts/calculators/vcp_pattern_calculator.py:437-632` `_build_contractions_from`, `_validate_vcp`, `_compute_wide_and_loose` | 수축 구성(짧은 수축 건너뛰기, 우측 어깨 5%), 검증(T1 하한, 비율, 기간 15봉. T1>35%·고점 5% 이탈·325봉 초과는 경고만), wide-and-loose | R-07, R-11 |
| C-06 | `skills/vcp-screener/scripts/calculators/vcp_pattern_calculator.py:648-683` `_score_vcp` | invalid=min(40, 15×수축수), valid 기본 60/80/90 + 마지막<5% +10, 평균 비율<0.4 +10, T1>30% −10 | R-07 |
| C-07 | `skills/vcp-screener/scripts/calculators/volume_pattern_calculator.py:67-183` `calculate_volume_pattern`, `skills/vcp-screener/scripts/calculators/volume_pattern_calculator.py:206-278` `_zone_volume_analysis` | 결측 검사 범위, dry-up 구간 90/75/60/40/20, 돌파 +10, 순매집(평균 초과 거래량 일 기준 상승−하락 >3 → +10, <−3 → −10), 수축별 평균 거래량이 단조 감소 +10 | R-08 |
| C-08 | `skills/vcp-screener/scripts/calculators/pivot_proximity_calculator.py:47-129` `calculate_pivot_proximity` | 거리 구간표, 0~5% 위 거래량 +10, 손절·위험 | R-09 |
| C-09 | `skills/vcp-screener/scripts/calculators/execution_state.py:60-177` `compute_execution_state`, `STATE_MAX_RATING`, `RATING_ORDER`, `apply_state_cap` | 상태 결정 트리와 상태별 최대 등급 | R-11, R-12 |
| C-10 | `skills/vcp-screener/scripts/calculators/relative_strength_calculator.py:29-151` `RS_PERIODS`, `calculate_relative_strength`, `skills/vcp-screener/scripts/calculators/relative_strength_calculator.py:274-295` `_score_rs` | 기간 가중·부분 데이터, 절대 구간(점수, rank) | R-06, R-10 |
| C-11 | `skills/vcp-screener/scripts/calculators/relative_strength_calculator.py:154-271` `rank_relative_strength_universe` 외 | 백분위, 모집단 상한(≥20:100, ≥10:90, ≥5:80, 그 외 70), 백분위→점수 | R-10 |
| C-12 | `skills/vcp-screener/scripts/calculators/pattern_classifier.py:60-83` `classify_pattern` | 패턴 유형 트리 | R-13 |
| C-13 | `skills/vcp-screener/scripts/screen_vcp.py:286-356` `young_stock_trend_ok`, `pre_filter_stock` | 신규 상장 규칙, 사전 필터·가능성 점수 | R-02, R-04 |
| C-14 | `skills/vcp-screener/scripts/screen_vcp.py:589-663` `is_stale_price`, `compute_entry_ready` | 정체 판정, entry_ready | R-05, R-14 |
| C-15 | `skills/vcp-screener/scripts/screen_vcp.py:1077-1115` RS 재순위 블록 | 모집단 선정(253행)과 합성 재계산 | R-10 |
| C-16 | `skills/vcp-screener/scripts/calculators/setup_candidate_calculator.py:33-416` | setup tier 상수와 세 탐지기 | R-16 |
| C-17 | `skills/vcp-screener/scripts/calculators/setup_rank_calculator.py:27-253` | 순위·focus | R-16 |
| C-18 | `skills/vcp-screener/scripts/calculators/breakout_today_calculator.py:23-116` | early entry·setup-pivot 트리거 | R-17 |
| C-19 | `skills/vcp-screener/scripts/coverage_client.py:12-137` `MIN_SCREEN_HISTORY`, `quote_problem`, `history_problem` | 시세·이력 형식 검증 사유 코드 | R-02, R-03 |
| C-20 | `skills/vcp-screener/scripts/_price_bars.py:24-99` `read_price`, `find_bar_gaps`, `skills/vcp-screener/scripts/price_bar_utils.py:7-29` | 유효 값 정의, `close`→`adjClose` 대체, 제외 결과 형태 | R-05, R-18 |
| C-21 | `skills/vcp-screener/scripts/us_universe.py:13-74` | US 유니버스 파라미터와 재필터 | R-01 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출(손 계산, 실행하지 않음).

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-11 | trend 100, contraction 80, volume 75, pivot 90, rs 80, valid, `Pre-breakout`, wide-and-loose 아님 | 25+20+15+13.5+12 = 85.5, `Strong VCP`, cap 없음 |
| T-02 | R-11 | T-01과 같은데 `Extended` | `composite_score` 85.5 그대로, `quality_rating` Strong, `rating` `Developing VCP`, `state_cap_applied` true |
| T-03 | R-11 | 합성 75, `valid_vcp` false, `Pre-breakout` | `quality_rating`·`rating` 모두 `Developing VCP`, `state_cap_applied` false |
| T-04 | R-11 | 합성 92, `Breakout`, `wide_and_loose` true | `rating` `Developing VCP`, `cap_reason`에 Wide-and-loose 문구 |
| T-05 | R-06 | 7개 중 6개 통과, price가 SMA50보다 20% 위, `--ext-threshold` 8 | raw 85.8, `passed` true, 초과 12 → −15, score 70.8 |
| T-06 | R-09 | 피벗 위 +2%, 돌파 거래량 / 피벗 위 +4%, 돌파 거래량 | 100 `BREAKOUT CONFIRMED` / 75 |
| T-07 | R-09, R-12 | 마지막 수축 저점 50, price 49 | 손절 49.5 → pivot score 0, `BELOW STOP LEVEL`. 상태 `Damaged` → 등급 `No VCP` |
| T-08 | R-10 | 253행 이상 종목 8개, 최고 `weighted_rs` 단독 | 백분위 100 → 상한 84 → RS 점수 80. 25개면 100 |
| T-09 | R-04, R-05, R-18 | TT가 읽는 범위(앞 222봉) 안에 `close: null` 1개 | 종목 제외, `price_bar_gap_exclusions`에 기록, 커버리지 사유 `price_bar_gap`. 0점 결과로 남지 않음 |
| T-10 | R-18 | 이력 60봉 종목(신규 상장 규칙 통과) | RS 63봉 미만 → RS score 0·error, 결과에 포함. 2단계 RS 재순위 대상 아님 |
| T-11 | R-14 | `Pre-breakout`, valid, 거리 −3%, dry-up 0.6, risk 7% | `entry_ready` true. 거리 −9%면 false |
| T-12 | R-07 | 수축 깊이 20%, 10%, 4%(비율 0.5, 0.4), 기간 ≥15봉, CLI 기본값 | valid, 80 + 10(마지막<5%) = 90 (평균 비율 0.45라 가산 없음) |
| T-13 | R-08 | dry-up 0.45, 최신 close>피벗·0번 봉 1.6배, 순매집 4, 수축 거래량 단조 감소 | 75+10+10+10 = 105 → 100 |
| T-14 | R-02 | price 9.5 | 사전 필터 탈락(평가 완료로 집계) |
| T-16 | R-07, R-09, R-12, R-14 | `--min-contractions` 2, 수축 1개(고점 100, 저점 90) / 스윙 점은 있으나 수축 0개(마지막 스윙 고점 100), 둘 다 quote price 97, SMA 조건 통과 | 첫째: VCP score 0·`valid_vcp` false, 피벗 100, 거리 −3% → pivot score 75, 손절 89.1, 상태 `Pre-breakout`, `entry_ready` false(valid 아님). 둘째: 피벗 100, 거리 −3%, 손절가·`risk_pct` None, Damaged 규칙 2 건너뜀 → `Pre-breakout`, `entry_ready` false |
| T-15 | R-15 | 유니버스 500, 사전 필터 통과 300, `--max-candidates` 100 | 200개가 `candidate_limit` 사유, `verdict` `partial` |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@9d83e78 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/vcp-screener/scripts/screen_vcp.py:239-240`, `skills/vcp-screener/scripts/screen_vcp.py:810-853`, C-21, `skills/vcp-screener/scripts/fmp_client.py:468-530` `get_sp500_constituents` | 직독 |
| R-02 | `skills/vcp-screener/scripts/screen_vcp.py:860-902`, C-13, `skills/vcp-screener/scripts/screen_vcp.py:565-578` `_quote_volume`, C-19, `skills/vcp-screener/scripts/fmp_client.py:543-554` | 직독 |
| R-03 | `skills/vcp-screener/scripts/screen_vcp.py:911-947`, C-19, `skills/vcp-screener/scripts/calculators/relative_strength_calculator.py:67-78`, `skills/vcp-screener/scripts/screen_vcp.py:988-993`, `skills/vcp-screener/scripts/screen_vcp.py:420-424` | 직독 |
| R-04 | `skills/vcp-screener/scripts/screen_vcp.py:949-1008`, `skills/vcp-screener/scripts/screen_vcp.py:277-283` `passes_trend_filter` | 직독. Phase 2의 TT 호출은 `max_sma200_extension`을 넘기지 않지만 게이트는 raw 점수만 보므로 영향 없음 |
| R-05 | `skills/vcp-screener/scripts/screen_vcp.py:1019-1073`, `skills/vcp-screener/scripts/screen_vcp.py:401-454`, C-14 | 직독 |
| R-06 | C-02, C-03, `skills/vcp-screener/scripts/calculators/trend_template_calculator.py:185-219` | 직독 |
| R-07 | `skills/vcp-screener/scripts/calculators/vcp_pattern_calculator.py:82-225`(피벗: 125-127, 162-177, 183), `skills/vcp-screener/scripts/calculators/vcp_pattern_calculator.py:635-645` `_get_pivot_price`, `skills/vcp-screener/scripts/screen_vcp.py:444-484`, C-04~C-06 | 직독. `_identify_contractions`(371-434)는 vcp-screener/scripts 안에서 호출처를 찾지 못했다(`grep -rn _identify_contractions --include='*.py'`, tests 제외). 동적 호출 가능성은 낮다 |
| R-08 | C-07(close 검사 94-100) | 직독 |
| R-09 | C-08, `skills/vcp-screener/scripts/screen_vcp.py:456-467` | 직독 |
| R-10 | C-10(가중 평균 87-128), C-11, C-15 | 직독 |
| R-11 | C-01, C-09 | 직독 |
| R-12 | C-09, `skills/vcp-screener/scripts/screen_vcp.py:469-485` | 직독 |
| R-13 | C-12, `skills/vcp-screener/scripts/screen_vcp.py:487-499` | 직독 |
| R-14 | C-14, `skills/vcp-screener/scripts/screen_vcp.py:1120-1128` | 직독 |
| R-15 | `skills/vcp-screener/scripts/screen_vcp.py:1130-1202`, `skills/vcp-screener/scripts/report_generator.py:23-58`, `skills/vcp-screener/scripts/evaluation_coverage.py:10-24` | 직독 |
| R-16 | C-16(`_ok_bar` 143-153), C-17, `skills/vcp-screener/scripts/screen_vcp.py:515-521`, `skills/vcp-screener/scripts/screen_vcp.py:1117-1118` | 직독 |
| R-17 | C-18(`_num`·`_clean` 32-53), `skills/vcp-screener/scripts/screen_vcp.py:523-526` | 직독 |
| R-18 | C-20, R-05·R-06~R-10 근거 | 각 계산기의 error 반환 경로를 직독해 `data_available` 설정 여부로 나눴다 |
| R-19 | `skills/breakout-trade-planner/scripts/plan_breakout_trades.py:90-135`, `skills/stanley-druckenmiller-investment/scripts/report_loader.py:233-283` `_extract_vcp` | `grep -rn "vcp_screener_\|execution_state\|entry_ready" skills/*/scripts`(vcp-screener·tests 제외)로 찾은 소비처만 열었다. exposure-coach에서는 hit 없음. `stockbee-setup-fluency-trainer/scripts/decision_replay.py`도 `execution_state`·`entry_ready`를 읽지만 범위 밖이라 열지 않았다 |
| R-20 | `skills/vcp-screener/scripts/fmp_client.py:226-308` `_rate_limited_get`, `skills/vcp-screener/scripts/fmp_client.py:91-119`, `skills/vcp-screener/scripts/coverage_client.py:23-52` | 직독. `_request_with_fallback` 본문(310-416)은 훑어보기만 했다 |
| T-01~T-15 | 각 R-ID 근거 | 손 계산 |

**문서(docstring·주석)와 본문이 다른 곳** — 본문을 사실로 썼다.
1. `skills/vcp-screener/scripts/scorer.py:76`: 인자 설명은 wide-and-loose가 "Strong VCP로 상한"이라 하지만 본문 `skills/vcp-screener/scripts/scorer.py:127-132`는 `Developing VCP`로 낮춘다(모듈 docstring 28행은 본문과 같다).
2. `skills/vcp-screener/scripts/scorer.py:77`: `sma200_extension_pct`를 "보고용으로 저장"한다지만 반환 dict에 넣지 않는다(본문에서 쓰지 않음). 재순위 호출(`skills/vcp-screener/scripts/screen_vcp.py:1103`)은 존재하지 않는 키 `sma200_extension_pct`를 읽어 None을 넘긴다. 결과에는 영향 없음.
3. `skills/vcp-screener/scripts/calculators/trend_template_calculator.py:232-237`: SMA200 감점표에 "40% 초과 → −5" 단계가 있지만 본문(253-263)은 50% 이하면 0이고 −5 단계가 없다. 이 감점은 어차피 점수에 들어가지 않는다(195-198).
4. `skills/vcp-screener/scripts/calculators/trend_template_calculator.py:11`: "SMA200이 최소 22거래일 상승"은 본문에서 오늘 SMA200과 22봉 전 SMA200의 한 번 비교다(97-100).
5. `skills/vcp-screener/scripts/calculators/execution_state.py:10`: Invalid를 "가격이 SMA50과 SMA200 아래"라 하지만 본문(63-66)은 price<SMA50 **그리고 SMA50<SMA200**이다. 이 조건이면 price<SMA200도 따라오므로 Invalid가 되는 경우는 docstring과 같다. 다만 price<SMA50이고 SMA50≥SMA200이면(가격이 SMA200 아래여도) Invalid가 아니라 규칙 2·3에서 Damaged가 된다.
6. `skills/vcp-screener/scripts/calculators/pattern_classifier.py:12`: Post-breakout을 "0~5% 위 + 거래량"이라 하지만 본문(68-69)은 `Early-post-breakout`(거래량 미확인 0~3% 포함)도 `Post-breakout`으로 분류한다.
7. `skills/vcp-screener/scripts/calculators/vcp_pattern_calculator.py:12-13`과 함수 기본값(47-48: T1 8%, 비율 0.75)은 CLI 기본값(`skills/vcp-screener/scripts/screen_vcp.py:139-168`: T1 10%, 비율 0.70)과 다르다. 스크리너 실행 경로의 실효값은 CLI 값이다.
8. `skills/vcp-screener/scripts/calculators/relative_strength_calculator.py:13-23`의 구간표는 1단계 절대 점수다. 실제 출력 RS 점수는 253행 이상 종목에서 2단계 백분위 점수로 바뀐다(C-15). docstring 오류는 아니지만 모듈만 읽으면 놓친다.

### 2.2 코드 읽는 순서 [선택]
`screen_vcp.py` `main`(775~) → `analyze_stock`(359~562) → 계산기(`vcp_pattern` → `relative_strength` → `trend_template` → `volume_pattern` → `pivot_proximity` → `execution_state` → `pattern_classifier`) → `scorer.py` → 재순위 블록(1077~1115) → `setup_rank_calculator.py`. 원본 전략: API 비용이 큰 일봉 조회를 시세 사전 필터 뒤로 미루고, Phase 2와 Phase 3이 같은 260봉 이력을 재사용한다(Phase 3은 추가 API 호출 없음, 359-381행 docstring).

### 2.3 비교·재사용 출처 [선택]
- `08-canslim-score.md`의 L 컴포넌트도 기간 가중 RS(3/6/12개월, 40/30/30, 벤치마크 ^GSPC)를 쓰지만 VCP는 4개 기간(40/20/20/20, SPY)이고 유니버스 백분위로 다시 매긴다. 같은 이름 `rs_rank_estimate`라도 두 스킬에서 계산이 다르다.
- 라이선스는 overview 1절을 따른다.

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 독립 검토(검토자 서브에이전트) + 작성 세션 반영. 작성 세션이 검토 지적마다 원본 줄을 다시 열어 확인했다.
- 대조한 R-ID:
  - 일치: R-01, R-02, R-04, R-05, R-06, R-09(구간표), R-11, R-12(트리 순서), R-13, R-14, R-15, R-19, R-20. T-01~T-08, T-11~T-15 손계산 일치.
  - 불일치→수정: R-07(수축이 `min_contractions`보다 적어도 피벗을 계산함, `vcp_pattern_calculator.py:162-177`, `:635-645`. None은 스윙 점이 없을 때만, `:125-127`. 구현을 막는 결함이었다), 이에 맞춰 R-09·R-12·R-18의 "피벗 없음"·수축 0개 서술 수정, T-16 추가. R-08(최근 20봉 고거래량일 i·i+1 close 결측 검사, `volume_pattern_calculator.py:94-100`). R-10(`weighted_rs` = Σ(상대×가중치)/Σ가중치, 부분 기간 절반 가중 후 재정규화, `relative_strength_calculator.py:87-128`). R-03(SPY 끝점 종가 결측 → 후보 `price_bar_gap` 제외, `relative_strength_calculator.py:67-78`). R-16·R-17(`_ok_bar`·`_num`의 `float()` 검증은 숫자 문자열을 유효로 봄). 2.1 문서 차이 5번(price<SMA50<SMA200이면 price<SMA200도 성립하므로 "SMA200 위여도 Invalid 가능"은 틀린 서술이었다). T-09 관련 R-ID에 R-04 추가(TT 범위 결측은 Phase 2에서 걸린다, `screen_vcp.py:959-1002`).
  - 부분 수정: R-03의 검토 지적 "63봉 이상 모든 후보가 제외"는 결측 끝점이 0번 봉일 때만 맞다. 끝점 63/126/189/252는 `available`(min(종목, SPY 행 수)−1)이 그 이상일 때만 검사하고, 부분 기간 끝점은 종목 길이에 따라 달라지므로(`relative_strength_calculator.py:67-73`) "그 기간을 쓰는 후보 전부"로 적었다.
- 대조하지 않은 R-ID: R-16·R-17의 탐지기 본문(VCP 변형·컵/핸들·짧은 베이스·early entry 휴지 탐색)과 R-16 순위 계산(`setup_rank_calculator.py`)은 검토 보고에 대조 결과가 없고 이번 반영에서도 값 검증 부분만 다시 열었다. T-10은 검토 보고에 결과가 없다.
- 재구현: 미수행.
