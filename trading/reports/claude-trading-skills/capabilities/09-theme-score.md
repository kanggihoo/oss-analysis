---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
sources:
  - skills/theme-detector/scripts/theme_detector.py
  - skills/theme-detector/scripts/scorer.py
  - skills/theme-detector/scripts/calculators/heat_calculator.py
  - skills/theme-detector/scripts/calculators/lifecycle_calculator.py
  - skills/theme-detector/scripts/calculators/industry_ranker.py
  - skills/theme-detector/scripts/calculators/theme_classifier.py
  - skills/theme-detector/scripts/calculators/theme_discoverer.py
  - skills/theme-detector/scripts/theme_matcher.py
  - skills/theme-detector/scripts/leadership.py
  - skills/theme-detector/scripts/theme_history.py
  - skills/theme-detector/scripts/etf_scanner.py
  - skills/theme-detector/scripts/uptrend_client.py
  - skills/theme-detector/scripts/finviz_performance_client.py
  - skills/theme-detector/scripts/representative_stock_selector.py
  - skills/theme-detector/scripts/config_loader.py
  - skills/theme-detector/scripts/themes.yaml
  - skills/theme-detector/scripts/default_theme_config.py
  - skills/theme-detector/scripts/fmp_adapter.py
  - skills/theme-detector/scripts/fmp_client.py
  - skills/theme-detector/scripts/report_generator.py
  - skills/theme-detector/SKILL.md
  - skills/theme-detector/references/theme_detection_methodology.md
  - skills/exposure-coach/scripts/calculate_exposure.py
  - skills/edge-signal-aggregator/scripts/aggregate_signals.py
depends: []
status: ready
---

# 테마 점수 (theme-detector)

> FINVIZ 산업(industry) 성과, 테마 proxy ETF 거래량, 섹터 uptrend 비율, 대표 종목 지표, 선택 입력(scan hit·narrative 점수·이력)을 받아 테마마다 heat(0~100)·lifecycle maturity(0~100)·stage·방향(bullish/bearish)·confidence·match 점수를 계산하고 JSON으로 낸다.

<!-- 범위: 사용자 승인 "점수 산정 기준, 점수에 필요한 데이터, 점수 내는 과정". markdown 리포트 문구·레이아웃, stderr 진행 로그, 테스트, 패키징은 뺐다. 다운스트림이 읽는 JSON 필드는 1.3에 넣었다. -->

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. **산업 성과 수집·정제.** FINVIZ에서 산업 약 145개의 1W·1M·3M·6M·1Y·YTD 수익률을 받는다(Elite 키가 있으면 CSV export, 없거나 실패하면 public 스크레이퍼). 소수(0.05)를 %(5.0)로 바꾸고, 절대 상한(hard cap) → 3σ winsorize 순으로 이상값을 자른 뒤 산업→섹터 표로 섹터를 붙인다. 산업이 0개면 exit 1로 끝난다.
2. **산업 순위.** 산업마다 `weighted_return`(4개 기간 가중합), 방향 무관 `momentum_score`, 부호 순위 기반 `rank_direction`을 만든다.
3. **테마 분류.** 강도 순위 상·하위 30개(active set)만으로 (a) `themes.yaml`의 cross-sector 테마(키워드=산업명 2개 이상 일치), (b) 같은 섹터 산업 3개 이상이 몰린 vertical 테마를 만든다. vertical은 ETF·종목을 물려받거나 섹터 기본값으로 채우고, seed와 겹치면 지운다. `--discover-themes`면 남은 산업으로 군집 테마를 추가한다.
4. **테마 선별.** 선택 입력(scan hit, narrative 점수)과 1차 ETF 거래량으로 match 점수를 미리 구해, 우선순위가 높은 `--max-themes`(기본 10)개만 남긴다. 이어 scan hit로 테마별 leadership을 집계한다.
5. **종목·ETF·uptrend 데이터 수집.** 테마별 대표 종목(기본: config의 `static_stocks`, `--dynamic-stocks`면 FINVIZ/FMP 선택기)을 정하고, 종목의 RSI14·52주 고저 거리·P/E, ETF의 20일/60일 평균 거래량(FMP 우선, yfinance 폴백), 섹터 uptrend 비율(작성자 GitHub CSV)을 받는다.
6. **테마 점수.** 테마마다 heat 4개 컴포넌트 → 가용 가중평균(base heat) → leadership 혼합(heat) → 이력 지표 → match·rank 점수 → lifecycle 5개 컴포넌트 → maturity·stage → confidence 순으로 계산한다.
7. **정렬·출력·이력 저장.** heat 내림차순으로 `heat_rank`, match 우선 정렬로 `theme_match_rank`를 붙여 JSON·markdown을 저장하고 stdout에 JSON을 출력한 뒤, `--no-history-update`가 없으면 이력 파일에 오늘 관측을 덧붙인다.

### 1.2 범위·통합 지점 [필수]
- 제공: 테마 단위 점수(heat, maturity, stage, direction, confidence, match/rank score), 컴포넌트 분해, 커버리지·누락 표시, 대표 종목 목록과 종목 선택 점수, leadership 후보 순위, 이력 기반 가속 지표.
- 제외: markdown 레이아웃·문구, stderr 로그 포맷, SKILL.md가 Claude에게 시키는 WebSearch narrative 확인(스크립트 밖 LLM 단계. 스크립트는 `narrative_confirmed=False`로 고정하고 끝난다), 테스트, 패키징.
- 외부 의존(호출자가 제공하는 것): 네트워크와 키 — FINVIZ Elite(`FINVIZ_API_KEY`, 선택), FMP(`FMP_API_KEY`, 선택), yfinance·finvizfinance 라이브러리(Python 3.10+), GitHub raw CSV. 선택 파일 입력 `--scan-hits`, `--narrative-scores`, `--themes-config`, 이력 JSON. 시계는 `America/New_York` 날짜.
- 소유 상태·부작용: `<output-dir>/theme_detector_YYYY-MM-DD_HHMMSS.{json,md}` 생성, 이력 JSON(`--history-file`, 기본 `<output-dir>/theme_detector_history.json`) 갱신. 실행 중 메모리 캐시(ETF·종목 다운로드, FMP quote, 선택기 산업·ETF 캐시)는 프로세스 수명.
- 다운스트림: `exposure-coach`가 `report_type`, `data_quality.status/flags`, `themes.all[].direction/heat`를 읽어 `round(50 + mean(signed heat)/2)`로 theme 점수를 만든다(이 점수식은 소비자 소유). `edge-signal-aggregator`는 `themes.all[]`의 `heat`, `name`, `direction`, `representative_stocks`, 문서의 `generated_at`을 읽는다.

### 1.3 인터페이스와 데이터 의미 [필수]

**CLI 옵션(점수에 영향을 주는 것)**

| 옵션 | 기본값 | 점수 영향 |
|---|---|---|
| `--finviz-api-key` | env `FINVIZ_API_KEY` | 있으면 산업 성과를 Elite CSV로 먼저 시도, 선택기 Elite 소스 |
| `--finviz-mode {public,elite}` | 키가 있으면 `elite`, 없으면 `public` | `public`이면 키가 있어도 산업 성과를 public으로 받는다(빈 문자열 키 전달) |
| `--fmp-api-key` | env `FMP_API_KEY` | ETF 거래량·종목 지표의 1순위 소스, 선택기의 ETF holdings 소스. `data_mode` 표시 |
| `--max-themes` | 10 | 우선순위 정렬 후 남기는 테마 수 |
| `--max-stocks-per-theme` | 10 | 대표 종목 수 = lifecycle 종목 지표 표본 상한 |
| `--themes-config` | 번들 `themes.yaml` | cross-sector 정의, `etf_count`(ETF proliferation 점수 원천) |
| `--discover-themes` | off | 미매칭 산업 군집 테마 추가 |
| `--dynamic-stocks`, `--dynamic-min-cap {micro,small,mid}` | off, `small` | 대표 종목을 FINVIZ/FMP로 고른다(lifecycle 입력이 바뀜) |
| `--scan-hits` | 없음 | leadership 점수·heat 혼합, static basket hit 점수, confidence 감점 해제 |
| `--narrative-scores` | 없음 | match 점수의 narrative 컴포넌트 |
| `--history-file`, `--no-history-update` | `<output-dir>/theme_detector_history.json`, 쓰기 | duration 점수, leadership 기준선, 가속 지표 |
| `--as-of-date YYYY-MM-DD` | ET 오늘 | 오늘과 다르면 exit 2. 같으면 scan hit 날짜 필터·데이터 날짜 상한에 쓴다 |
| `--top`, `--output-dir` | 3, `reports/` | 점수 영향 없음(markdown 상세 개수, 저장 위치) |

**입력 데이터**

| 데이터 | 제공자·endpoint | 필드·기간 | 최소 관측·결측·이상값 |
|---|---|---|---|
| 산업 성과 | Elite `https://elite.finviz.com/grp_export?g=industry&v=140&o=name&auth=…`(timeout 15s) / public `finvizfinance.group.performance.Performance().screener_view(group="Industry")` | `name`, `perf_1w/1m/3m/6m/1y/ytd`(소수 → ×100으로 %) | Elite는 100행 미만이면 실패로 보고 public 폴백. `""`·`-`·`N/A`는 None. 모든 perf가 None인 행은 버림. hard cap 뒤 기간별 3σ winsorize(산업 5개 이상, 그 기간 값 5개 이상, σ>0일 때만). 원래 값은 `raw_perf_*`에 보존 |
| ETF 거래량 | FMP `stable/historical-price-eod/full?symbol=…&from=as_of-(60·2+10)일&to=as_of` → 없으면 yfinance 6개월(as_of가 있으면 as_of-190일~as_of) | `volume` | 거래량 20개 미만이면 `vol_20d/vol_60d/vol_ratio` 모두 None. 60개 미만이면 `vol_60d`=전체 평균. `vol_60d`≤0이면 ratio None |
| 종목 지표 | FMP `stable/quote`(`pe`, `price`, `yearHigh`, `yearLow`) + `historical-price-eod/full`(종가, from=as_of-50일) → RSI가 없으면 yfinance 1년(as_of-370일~as_of) 일봉, P/E는 `Ticker.info.trailingPE` | `rsi_14`, `dist_from_52w_high`, `dist_from_52w_low`, `pe_ratio` | RSI: 종가 15개 이상, 모든 종가가 유한·양수여야 함(아니면 None), 움직임 0이면 None. FMP와 yfinance는 필드 단위로 None만 채운다 |
| 섹터 uptrend | `raw.githubusercontent.com/tradermonty/uptrend-dashboard/main/data/uptrend_ratio_timeseries.csv`(timeout 30s, 키 없음) | 섹터별 최신 `ratio`(0~1), `ma_10`, `slope`(CSV 값, 없으면 최근 5개 비율의 최소제곱 기울기), `latest_date` | `sec_*` worksheet만. 날짜·ratio 없는 행, as_of 이후 행 제외. 실패하면 `{}` |
| 대표 종목(`--dynamic-stocks`) | FINVIZ Elite `export/screener`(`ind_<code>,cap_<min>over,sh_avgvol_o100,sh_price_o10,ta_perf2_4w{up|down}`, 컬럼 1·6·66·67) → public screener(같은 필터, 시총 내림차순) → FMP `stable/etf/holdings` → `static_stocks` | `market_cap`, `change`(일간 %), `volume` | 1.4 R-27 |
| scan hit(선택) | 파일(JSON 배열 또는 `scan_hits`/`rows`/`data` 키, JSONL, CSV) | `symbol`, `date`, `scan_type(s)` 또는 원시 지표(`return_5d`, `change_pct`, `volume`, `avg_volume_50d`, `relative_volume`, `true_range`, `atr_20`, `atr_expansion`, `close_location`, `high_52w`, `dist_from_52w_high`, `new_high`, `rs_rating`/`relative_strength`, `market_cap`, `close`, `industry`, `theme_guess`) | `date`가 있고 run date와 다르면 버림(앞 10자 비교). 날짜 없는 행은 통과 |
| narrative 점수(선택) | 파일 `{name: n}` / `{name: {narrative_keyword_score|narrative_score: n}}` / `{"themes": {...}}` | 0~100 | 숫자가 아니면 그 테마 생략, 0~100 clamp |
| 이력 | 이력 JSON(`{"version":1,"themes":{name:[obs…]}}` 또는 `theme` 키를 가진 레코드 배열) | 관측 `date, theme, direction, heat, base_heat, leadership_score, leadership_counts` | 파일이 없으면 빈 이력 |

**점수 출력(`themes.all[]` 행, heat 내림차순)**

| 필드 | 범위·방향 | 의미 |
|---|---|---|
| `name`, `direction` | `bullish`/`bearish` | 테마명, 방향(R-08). LEAD/LAG는 상대 순위이며 공매도 신호가 아니다(방법론 문서 문구) |
| `heat` | 0~100, 높을수록 강함(방향 무관) | leadership 혼합 후 최종 heat(소수 2자리) |
| `base_heat` | 0~100 | 혼합 전 heat |
| `heat_label` | Hot/Warm/Neutral/Cool/Cold | R-21 |
| `heat_breakdown` | 각 0~100 또는 null | `momentum_strength`, `volume_intensity`, `uptrend_signal`, `breadth_signal`, `leadership_score` |
| `heat_coverage`, `heat_missing_components` | 0~1 | 가용 가중치 합/1.0, 누락 컴포넌트 이름 |
| `maturity`, `stage` | 0~100, 높을수록 성숙·과열 | Emerging/Accelerating/Trending/Mature/Exhausting |
| `maturity_breakdown`, `maturity_coverage`, `maturity_missing_components` | | `duration_score`, `extremity_clustering`, `price_extreme_saturation`, `valuation_premium`, `etf_proliferation` |
| `lifecycle_data_quality`, `stock_data` | `sufficient`/`insufficient`, `available`/`unavailable` | 종목 지표가 한 종목이라도 있으면 sufficient/available |
| `confidence`, `confidence_penalties`, `stale_data_penalty` | Low/Medium(스크립트 상한)/High | R-22 |
| `divergence` | null 또는 `{type: narrow_rally|internal_recovery, gap, description}` | R-23 |
| `leadership_score`, `leadership_coverage`, `leadership_counts`, `leader_symbols`, `leader_candidates[]`, `fresh_leadership_symbols`, `extended_symbols` | 0~100 또는 null | R-15, R-16 |
| `theme_match_score`, `theme_match_components`, `theme_match_coverage`, `theme_match_missing_components`, `static_stock_confirmation`, `proxy_etf_confirmation` | 0~100(industry 컴포넌트가 항상 값이 있어 `theme_match_score`는 null이 되지 않는다. 컴포넌트는 null 가능) | R-18 |
| `theme_rank_score` | 0~100 | R-19 |
| `heat_rank`, `theme_match_rank` | 1부터 | R-25 |
| `history_metrics` | | `duration_count`, `duration_score`, `heat_delta_1d`, `heat_delta_5d`, `heat_z_20d`, `acceleration_score`(0~100), `prior_observations` |
| `representative_stocks`, `stock_details[]` | | 티커 목록, `{symbol, source, market_cap, matched_industries, reasons, composite_score}` |
| `proxy_etfs`, `industries`, `sector_weights`, `data_mode`, `theme_origin`(seed/vertical/discovered), `name_confidence`(high/medium) | | 입력 맥락 |

문서 최상위: `report_type: "theme_detector"`, `generated_at`, `metadata`(`run_date`, `data_mode`, `data_sources`), `summary`(개수·top 테마), `themes.{all,bullish,bearish,match_ranked}`, `industry_rankings.{top,bottom}`(각 15개), `sector_uptrend`, `what_changed_today`, `leadership_evidence`, `data_quality.{status: ok|warning, flags[]}`(R-26).

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 시작 | `--as-of-date`가 주어졌는데 ET 오늘이 아니면 데이터를 받기 전에 exit 2(live 소스가 point-in-time이 아님). 이어 이력 파일을 config보다 먼저 읽는데, 파일이 있고 JSON이 깨졌으면 잡지 않은 예외로 종료한다(없으면 빈 이력). PyYAML 없이 `--themes-config`를 주면 exit 2. 명시한 config 파일이 없거나 검증 실패면 예외로 종료. 번들 config 로드 실패는 경고 후 inline 기본값(`default_theme_config.py`)으로 계속 | 코드 확인 |
| R-02 | 산업 성과 수집 | Elite 키가 있으면 Elite CSV(퍼센트 포인트 → /100). HTTP≠200, 요청 실패, 컬럼 누락·중복, 비유한 값, 100행 미만이면 `fallback_reason`을 남기고 public 시도. public 실패나 Python<3.10·라이브러리 없음이면 빈 목록 → 메시지 출력 후 exit 1 | 코드 확인 |
| R-03 | 성과 정제 | 소수→% 변환 뒤 hard cap(C-02) → 기간별 평균±3σ winsorize. 순서·조건은 C-02 | 코드 확인 |
| R-04 | 산업 가중 수익률 | `weighted_return = 0.10·perf_1w + 0.25·perf_1m + 0.35·perf_3m + 0.30·perf_6m`. 키가 없으면 0으로 보지만, 키가 있고 값이 None이면 `None * float`로 TypeError가 나 실행이 중단된다 | 코드 확인 |
| R-05 | 산업 순위 | `momentum_score = 100/(1+e^(-0.15(|wr|-5)))`(방향 무관)로 내림차순 정렬해 `rank`. `direction`은 `wr>0`이면 bullish. `signed_rank`는 wr 내림차순, 상위 `floor(n/2)`개가 `rank_direction=bullish`, 나머지 bearish(n이 홀수면 가운데가 bearish). 이 momentum_score는 heat에 쓰지 않는다(heat는 R-11의 다른 식) | 코드 확인 |
| R-06 | active set | `momentum_score` 순위 상위 30개 + 하위 30개(산업이 30개 이하면 상위만). 부호가 아니라 강도 기준이라 하위 30은 "약하게 움직인" 산업이다 | 코드 확인 |
| R-07 | cross-sector 테마 | `matching_keywords`와 active set 산업명이 정확히 일치하는 수 ≥ `min_matching_industries`(테마별, 없으면 `cross_sector_min_matches`=2)면 테마 생성. `sector_weights`=매칭 산업의 섹터 비율 | 코드 확인 |
| R-08 | 테마 방향 | 매칭 산업의 `rank_direction` 다수결. bullish 수가 bearish보다 커야 bullish, 동률은 bearish. discovered 테마는 산업 `direction`(wr 부호) 다수결 | 코드 확인 |
| R-09 | vertical 테마 | 상위 30 안에서 같은 섹터가 `vertical_min_industries`(=3)개 이상이면 `<섹터> Sector Concentration`. 하위 30(상위에 있는 산업 제외)도 따로 같은 규칙. ETF는 산업이 50% 이상 겹치는 seed에서 상속, 아니면 주 섹터의 SPDR ETF 1개(C-06). 종목이 비었으면 주 섹터 대표 5종목. 같은 방향 seed와 겹침(교집합/작은 쪽) ≥0.5면 vertical 삭제. `INDUSTRY_TO_SECTOR`에 없는 산업은 sector `"Unknown"`이 붙고 None이 아니라서 그대로 집계돼 `Unknown Sector Concentration` 테마가 생길 수 있다. 이 테마는 seed 상속이 없으면 섹터 ETF·대표 종목 표에 `Unknown` 키가 없어 ETF·종목이 비고, uptrend 데이터에도 `Unknown` 섹터가 없어 uptrend 컴포넌트가 None이다 | 코드 확인 |
| R-10 | 테마 선별(`--max-themes`) | 우선순위 = max(legacy, match). legacy = 0.5·min(산업수/10,1) + 0.5·min(평균|wr|/30,1). match 우선순위 = `theme_match_score/100`(사전 계산값의 coverage ≥0.50일 때만). 내림차순 정렬 후 상위 N개 | 코드 확인 |
| R-11 | heat: momentum | 테마 wr = 매칭 산업 wr의 **부호 있는 산술평균**. `100/(1+e^(-2(ln(1+|wr|)-ln16)))`. 산업이 없으면 wr=0. 항상 값이 있다 | 코드 확인 |
| R-12 | heat: volume | 테마 proxy ETF 중 `vol_20d`·`vol_60d`가 모두 있는 것만 모아 각 평균을 낸 뒤 비율(비율의 평균이 아님). `min(100, √max(0, ratio-0.8)/√1.2·100)`. 해당 ETF가 없거나 평균 `vol_60d`=0이면 None | 코드 확인 |
| R-13 | heat: uptrend | 테마 `sector_weights`의 섹터 중 uptrend 데이터(ratio≠None)가 있는 것만. 섹터 점수 = min(80, ratio·100) + (ratio>ma_10이면 10) + (slope>0이면 10). ma_10·slope가 없으면 0으로 바뀌므로 ma_10이 없을 때 ratio>0이면 MA 보너스 +10이 붙는다(slope 없음은 보너스 0). weight가 0·None이면 1.0. 가중평균, bearish면 100-값. 해당 섹터가 없으면 None | 코드 확인 |
| R-14 | heat: breadth | 비율 = 테마 방향과 같은 부호의 wr을 가진 매칭 산업 수/매칭 산업 수(wr 없음은 0으로 봄). `min(100, max(0, ratio^2.5·80 + min(20, 2·산업수)))`. 산업이 없으면 None | 코드 확인 |
| R-15 | base heat 합산 | 가중치 momentum 0.35, volume 0.20, uptrend 0.25, breadth 0.20. None은 분자·분모에서 빼고 가용 가중치로 나눈다(중립 50 대입 없음). 0~100 clamp, coverage=가용 가중치 합. 모두 없으면 0. `base_heat`는 소수 2자리 | 코드 확인 |
| R-16 | leadership 점수 | scan hit가 테마에 하나라도 매칭될 때만 계산, 없으면 null·coverage 0. 테마 매칭은 hit의 `theme_guess`가 있으면 그 이름만, 없으면 hit의 `industry`가 매칭 산업에 있거나 symbol이 `static_stocks`에 있을 때. scan type 5종 가중치 0.30/0.25/0.20/0.15/0.10, 컴포넌트는 이력 대비 상대 점수(C-10). 이전 관측이 없으면 그 type의 hit 수 n>0일 때 `min(100, 50+25·n)`, n=0이면 0 | 코드 확인 |
| R-17 | 최종 heat | leadership이 null이면 base heat 그대로. 있으면 `max(base, 0.70·base + 0.30·leadership)` — leadership은 heat를 올리기만 한다 | 코드 확인 |
| R-18 | theme match 점수 | 4개 컴포넌트(industry 0.40, static basket hit 0.30, proxy ETF 0.20, narrative 0.10)의 가용 가중평균. static basket은 `--scan-hits`가 없으면 None, basket이 비면 0, 아니면 `min(100, 40·hit 종목 수)`. ETF는 `50 + (평균 vol_ratio-1)·50` clamp, 평균 ≥1.2면 `confirmed`. narrative는 파일에 그 테마가 있을 때만. 상세식 C-09. industry 컴포넌트는 매칭 산업이 없어도 0.0이라 항상 값이 있고, 따라서 `theme_match_score`는 null이 되지 않는다 | 코드 확인 |
| R-19 | rank 점수 | `theme_rank_score = 0.75·heat + 0.25·theme_match_score`. 코드에 match가 null이면 heat를 쓰는 분기가 있으나 R-18 때문에 도달하지 않는다 | 코드 확인 |
| R-20 | 이력 지표 | 이 실행일보다 날짜가 **앞선** 관측만 쓴다. `duration_count` = 현재 heat ≥40이면 1 + 직전부터 거슬러 연속으로 heat ≥40인 관측 수(현재 <40이면 0). `duration_score = min(100, 10·count)`. `heat_delta_1d/5d`, 최근 20개 기준 `heat_z_20d`(관측 2개 이상, σ>0), `acceleration_score = clamp(50+15z)`. 현재 heat는 혼합 후 heat | 코드 확인 |
| R-21 | heat label | ≥80 Hot, ≥60 Warm, ≥40 Neutral, ≥20 Cool, 나머지 Cold | 코드 확인 |
| R-22 | confidence | quant = momentum>50, breadth = uptrend>55(uptrend None·0이면 False), narrative = 항상 False → 개수 3=High, 2=Medium, ≤1=Low. uptrend CSV의 어느 섹터든 stale(XNYS 거래일 2일 초과)이면 한 단계 하향. `is_data_stale`의 미래 날짜 분기는 수집 단계가 as-of 이후 행을 버리므로 발생하지 않는다. 감점(`heat_coverage<0.75`, `maturity_coverage<0.60`, `--scan-hits` 미지정)마다 한 단계, 최대 2단계, Low에서 멈춤. 그래서 스크립트 출력은 Medium이 상한이다 | 코드 확인 |
| R-23 | divergence | momentum과 uptrend가 둘 다 있고 차이가 |25| 이상일 때만. momentum이 크면 `narrow_rally`, uptrend가 크면 `internal_recovery`(bearish면 반전 후보, bullish면 가속 후보 설명). 점수에 반영하지 않는다 | 코드 확인 |
| R-24 | lifecycle | 5개 컴포넌트(C-04)를 heat와 같은 방식으로 가용 가중평균(duration 0.25, extremity 0.25, price_extreme 0.25, valuation 0.15, etf 0.10), clamp, 없으면 0. **duration**: R-20의 `duration_score`를 쓰되, 이전 관측이 없고 그 값이 0일 때(= 첫 실행이고 heat<40)만 기간 추정식(1M·3M·6M·1Y 매칭 산업 평균이 bullish면 >2%, bearish면 <-2%인 기간 수 ×25)으로 대체. 첫 실행이라도 heat ≥40이면 duration=10이다. **ETF proliferation**: `etf_catalog[테마명]`(config의 `etf_count`, vertical·discovered는 0)으로 항상 값이 있다. extremity·price_extreme·valuation은 대표 종목 지표에서 계산하고 없으면 None | 코드 확인 |
| R-25 | stage·정렬 | maturity <20 Emerging, <40 Accelerating, <60 Trending, <80 Mature, 나머지 Exhausting. `themes.all`은 heat 내림차순(`heat_rank`). `theme_match_rank`와 `themes.match_ranked`는 (match 있음, match 점수, rank 점수) 내림차순. match가 항상 있으므로(R-18) 첫 키는 실제로 순서를 바꾸지 않는다 | 코드 확인 |
| R-26 | data_quality | flag가 하나라도 있으면 `status: warning`. flag: 테마 0개, 산업 순위 없음, uptrend 없음, uptrend가 3세션 초과(confidence의 2세션 기준과 다름. as-of보다 미래 flag 분기는 R-22와 같은 이유로 발생하지 않음), FINVIZ public 폴백, scan hit 없음/hit 0, heat·lifecycle 커버리지 낮은 테마 수, FMP 실패율 >20%, yfinance 폴백 사용 | 코드 확인 |
| R-27 | 대표 종목(`--dynamic-stocks`) | 매칭 산업마다 Elite(가능할 때) → 비면 public으로 최대 `max(N, 8)`개를 받아 순위점수 = 시총 순위 0.4 + 변화율 순위 0.3(bearish는 |change|) + 거래량 순위 0.3(값 없는 지표는 빼고 재정규화, 정규화 순위 `(count-rank+1)/count`)로 정렬, 산업당 4개. 부족하면 같은 산업 캐시의 5번째 이후로 채우고, 그래도 N 미만이고 FMP 키가 있으면 각 proxy ETF holdings(점수 0)를 붙인다. 후보가 하나도 없을 때만 `static_stocks`. 심볼 중복은 산업·이유를 합치고 점수 최댓값, 점수 내림차순 N개. 소스는 연속 3회 실패하면 실행 끝까지 비활성. `--dynamic-stocks`가 없으면 `static_stocks` 앞 N개(점수 0) | 코드 확인 |
| R-28 | 이력 저장 | `--no-history-update`가 없으면 heat 정렬 순서의 테마마다 관측 1개를 만들어 같은 날짜 관측을 교체하고 날짜순으로 테마당 최근 260개만 남겨 임시 파일→rename으로 저장 | 코드 확인 |
| R-29 | 방향 무관 heat의 의미 | heat는 bearish 테마도 강하게 떨어지면 높다. 방향 부호는 소비자가 붙인다(exposure-coach는 bearish heat에 음수 부호) | 코드 확인 |

- 불변식: heat·maturity·각 컴포넌트·match·rank 점수는 [0,100](clamp 또는 식의 범위). `heat ≥ base_heat`. 같은 입력 파일·같은 날짜·같은 원격 응답이면 결과가 같다(난수 없음). 단 원격 데이터는 point-in-time이 아니라 재실행 재현성은 보장되지 않는다.
- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-04 | FINVIZ가 어떤 산업의 perf_1w~6m 중 하나를 None(Elite `-`, public 컬럼 누락·NaN)으로 주는 일이 실제로 있는가. 있으면 원본은 `rank_industries`에서 TypeError로 중단된다 | 재구현이 None을 0으로 볼지, 산업을 뺄지, 원본처럼 실패할지 골라야 한다 | Elite·public 실제 응답 표본 수집, 또는 상위 저장소 이슈 검색 |
| U-02 | R-16, R-20 | leadership 기준선(`_prior_counts`)은 날짜 필터 없이 테마 이력 전체의 최근 20개를 쓰고, heat 이력 지표는 실행일 이전만 쓴다. 같은 날 재실행하면 오늘 관측이 leadership 기준선에 들어간다. 의도인가 | 같은 날 재실행 시 leadership 점수가 달라질 수 있다 | 작성자 의도 확인(테스트 `test_leadership.py` 사례 열람) |
| U-03 | R-09, R-16, R-28 | 상위·하위 양쪽에서 같은 섹터 vertical 테마가 생기면 이름이 같다(`<섹터> Sector Concentration`). leadership 결과·이력이 이름 키라 두 테마가 섞이고, 이력은 같은 날 나중 관측만 남는다(heat 정렬 순서상 heat가 낮은 쪽). 의도인가 | 이름 충돌 시 duration·leadership 기준선이 다른 방향 테마의 값을 이어받는다 | 원본 이슈·테스트 확인. 코드상 동작 자체는 확인함 |

- 확인 한계: FINVIZ Elite·public, FMP stable(quote의 `pe` 필드 존재 등), yfinance, GitHub CSV의 실제 응답 형식과 갱신 시각은 확인하지 않았다(미확인, 코드가 가정한 형식만 적음). public 성과 파서는 `"0.5%"`처럼 %가 붙은 |값|≤1 문자열을 소수로 본다 — finvizfinance가 그런 문자열을 내는지는 미확인. 실행은 하지 않았다.

### 1.5 필수 코드 참조 [필수]
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/theme-detector/scripts/finviz_performance_client.py:188-293` `_elite_csv_rows`, `_get_performance` | Elite URL·파라미터, 컬럼 매핑, 결측 토큰, 최소 행, 폴백 사유 | R-02 |
| C-02 | `skills/theme-detector/scripts/finviz_performance_client.py:28-38` `HARD_CAPS`, `:109-185` `_apply_hard_caps`, `cap_outlier_performances` | 기간별 절대 상한(1W 30, 1M 60, 3M·6M 100, 1Y·YTD 200)과 3σ winsorize(모집단 σ) | R-03 |
| C-03 | `skills/theme-detector/scripts/calculators/industry_ranker.py:18-83` `TIMEFRAME_WEIGHTS`, `rank_industries` | 가중 수익률, 순위용 sigmoid, signed rank·rank_direction | R-04, R-05 |
| C-04 | `skills/theme-detector/scripts/calculators/lifecycle_calculator.py:16-130`, `:145-216` | lifecycle 가중치, duration 추정, extremity(RSI>70 / <30 비율·200), price_extreme(52주 고/저 5% 이내 비율·200), valuation(유효 P/E>0 3개 이상, 중앙값/22, `(x-0.5)·32`), ETF 수 구간, stage 경계, 가용 가중평균 | R-24, R-25 |
| C-05 | `skills/theme-detector/scripts/calculators/heat_calculator.py:17-200` | heat 가중치, momentum log-sigmoid, volume sqrt, uptrend 섹터 점수, breadth power curve, 가용 가중평균 | R-11~R-15 |
| C-06 | `skills/theme-detector/scripts/calculators/theme_classifier.py:28-149`, `:170-349` | active set, cross-sector·vertical 생성, 섹터 비율, 섹터 ETF·대표 종목 표, 상속·중복 제거, 다수결 | R-06~R-09 |
| C-07 | `skills/theme-detector/scripts/theme_detector.py:73-228` `INDUSTRY_TO_SECTOR` | 산업명→섹터(없으면 `Unknown`) | R-07, R-09, R-13 |
| C-08 | `skills/theme-detector/scripts/theme_detector.py:406-540`, `:878-1087`, `:1120-1130` | divergence, breadth 비율, uptrend 섹터 데이터, 테마 wr, 커버리지 감점, 선별 우선순위, 테마 점수 루프 전체(단계 순서·필드 이름), 정렬 | R-10~R-25 |
| C-09 | `skills/theme-detector/scripts/theme_matcher.py:13-209` | match 가중치, industry match(`0.55·count + 0.45·strength`, target=`matching_keyword_count` 또는 max(산업수,5)), static hit, ETF 점수, narrative 로드 | R-18 |
| C-10 | `skills/theme-detector/scripts/leadership.py:16-23`, `:51-162`, `:197-367`, `:498-508` | scan type 판정식(5D ≥20%, EP9M 거래량 ≥9M·RVOL ≥2·등락 ≥4%, range expansion 등락 ≥4%·ATR 확장 ≥1.5·종가 위치 ≥0.75, 신고가, RS ≥90), 행 보강(RVOL·달러 거래량·ATR 확장 유도), 테마 매칭, leadership 가중치, 이력 대비 컴포넌트(이력 없음: n>0이면 `min(100, 50+25·n)`, n=0이면 0. 2개 이상·σ>0이면 `50+15z`, 그 외 `n/max(평균,1)·50`), 혼합식 | R-16, R-17 |
| C-11 | `skills/theme-detector/scripts/leadership.py:165-194`, `:370-495` | 종목별 leader 후보: 지표는 hit 간 최댓값, 6개 컴포넌트 가중합을 **전체 가중치(1.0)로 나눔**(없는 컴포넌트는 0 취급, coverage는 따로 표시), 유동성 구간, 시총 bucket, extended 판정 | R-16 |
| C-12 | `skills/theme-detector/scripts/theme_history.py:13-133` | 이력 로드 형식, 가속 지표, duration count, 관측 교체·260개 보존, 원자적 저장 | R-20, R-28 |
| C-13 | `skills/theme-detector/scripts/scorer.py:24-105` | heat label, confidence 하향 규칙, data_mode 이름, score dict | R-21, R-22 |
| C-14 | `skills/theme-detector/scripts/etf_scanner.py:88-99`, `:361-458`, `:566-713`, `:716-753` | FMP 기간 환산, 종목·ETF 지표 계산, FMP→yfinance 필드 단위 병합, Wilder RSI(결측·0 변동 처리), 52주 거리, P/E | R-12, R-24 |
| C-15 | `skills/theme-detector/scripts/uptrend_client.py:28-218` | CSV URL, stale 판정(XNYS 세션 수), 섹터별 최신값·기울기 | R-13, R-22 |
| C-16 | `skills/theme-detector/scripts/representative_stock_selector.py:38-53`, `:318-761` | 소스 체인, FINVIZ 필터, 순위점수, 병합, 회로 차단기 | R-27 |
| C-17 | `skills/theme-detector/scripts/calculators/theme_discoverer.py:27-291` | 군집(인접 wr 차이 ≤3%p, 1W·1M·3M 정규화 거리 ≤0.5, 2개 이상), 중복 판정(Jaccard 또는 overlap ≥0.5), 이름 생성 | R-08 |
| C-18 | `skills/theme-detector/scripts/report_generator.py:17-89`, `:385-498` | JSON 최상위 구조, data_quality flag 조건 | R-25, R-26 |
| C-19 | `skills/theme-detector/scripts/themes.yaml:1-169` | 기본 cross-sector 테마 정의(키워드·proxy ETF·static 종목·`etf_count`) | R-07, R-24 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-15 | volume·uptrend 컴포넌트가 None, momentum·breadth만 있음 | heat = (0.35·m + 0.20·b)/0.55, `heat_coverage`=0.55, missing에 두 이름. 50 대입 없음 |
| T-02 | R-22 | uptrend None, 감점 1개 이상 | confidence Low |
| T-03 | R-22 | momentum>50, uptrend>55, stale 아님, `--scan-hits` 있음, 커버리지 충분 | Medium(narrative가 항상 False라 High 불가) |
| T-04 | R-17 | base 40, leadership 20 | heat 40(혼합값 34보다 base가 큼) |
| T-05 | R-17 | base 40, leadership 90 | heat 55 |
| T-06 | R-24, R-20 | 이력 없음, heat ≥40 | duration_score 10(기간 추정식 미사용) |
| T-07 | R-24, R-20 | 이력 없음, heat <40 | duration = 기간 추정식 결과(0~100, 25단위) |
| T-08 | R-11 | 매칭 산업 wr이 +10, -10 | 테마 wr 0 → momentum 약 0.39(최솟값 근처) |
| T-09 | R-05, R-08 | 산업 2개 테마, rank_direction 1 bullish·1 bearish | 방향 bearish |
| T-10 | R-01 | `--as-of-date` = 어제 | 네트워크 호출 없이 exit 2 |
| T-11 | R-02 | FINVIZ Elite·public 모두 빈 결과 | exit 1, 보고서 없음 |
| T-12 | R-18, R-19 | `--scan-hits`·`--narrative-scores` 없음 | static·narrative 컴포넌트 null, match = industry·ETF 가용 가중평균(coverage 0.6) 또는 ETF도 없으면 industry만(0.4), rank = 0.75·heat + 0.25·match |
| T-13 | R-25 | stage 경계 | maturity 20.0 → Accelerating, 79.99 → Mature, 80.0 → Exhausting |

## 2부. 근거

### 2.1 요구사항별 근거 [필수]
| R-ID / T-ID | 근거 (repo@9d83e78 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/theme-detector/scripts/theme_detector.py:550-581` `main`, `skills/theme-detector/scripts/config_loader.py:34-70` `load_themes_config`, `skills/theme-detector/scripts/theme_history.py:13-31` `load_history` | 본문 읽음. 명시 경로의 FileNotFoundError·ValueError는 `main`에서 잡지 않는다. 이력 로드(`theme_detector.py:572`)는 try 밖이고 `json.load`(`theme_history.py:17-18`) 예외를 잡지 않는다 |
| R-02 | C-01, `skills/theme-detector/scripts/theme_detector.py:611-632` | 본문 읽음 |
| R-03 | C-02, `skills/theme-detector/scripts/theme_detector.py:355-366`, `:634-637` | 변환이 cap보다 먼저라 cap은 % 단위로 적용된다 |
| R-04 | C-03(`industry_ranker.py:59-61`) | `ind.get(key, 0.0)`는 키가 있고 값이 None이면 None을 돌려준다. `finviz_performance_client.py:225-226`, `:101-103`이 None을 만들 수 있다. 실제 발생 여부는 U-01 |
| R-05 | C-03 | 문서 차이: `references/theme_detection_methodology.md:271`은 "momentum-ranked list의 위치"로 rank_direction을 정한다고 쓰지만 코드는 부호 있는 wr 순위(`industry_ranker.py:71-75`) |
| R-06~R-09 | C-06, C-17 | 본문 읽음. R-09 `Unknown`: `theme_detector.py:351` `_add_sector_info`가 `"Unknown"`을 넣고, `theme_classifier.py:99-147`은 sector가 None일 때만 건너뛴다. `SECTOR_ETFS`·`SECTOR_REPRESENTATIVE_STOCKS`(`theme_classifier.py:195-222`)에 `Unknown` 키가 없어 `:269-309`에서 빈 값 유지 |
| R-10 | `skills/theme-detector/scripts/theme_detector.py:516-540`, `:709-740` | 사전 match는 수집 전 ETF 거래량(`:715`)으로 계산 |
| R-11 | `skills/theme-detector/scripts/theme_detector.py:479-486`, `:886-887`, C-05(`heat_calculator.py:25-43`) | docstring 예시와 본문 차이(아래 "docstring·문서 차이" 1) |
| R-12 | `skills/theme-detector/scripts/theme_detector.py:889-901`, C-05(`heat_calculator.py:46-65`), C-14 | 문서 차이 3 |
| R-13 | `skills/theme-detector/scripts/theme_detector.py:453-476`, `:903-908`, C-05(`heat_calculator.py:68-110`) | `ma_10`이 None이면 `:470`에서 0이 되고 `heat_calculator.py:95` `ratio > ma_10`이 참이 된다. `entry.get("weight") or 1.0`(`heat_calculator.py:92`)이라 weight 0도 1.0이 된다. theme_detector가 주는 weight는 섹터 비율(>0)이라 실제로는 발생하지 않는다(추론) |
| R-14 | `skills/theme-detector/scripts/theme_detector.py:434-450`, `:910-913`, C-05(`heat_calculator.py:113-136`) | 본문 읽음 |
| R-15 | C-05(`heat_calculator.py:154-200`), `skills/theme-detector/scripts/theme_detector.py:915-916` | 문서 차이 2 |
| R-16 | C-10(`leadership.py:498-508` `_count_component_score`), `skills/theme-detector/scripts/theme_detector.py:679-697`, `:742` | `aggregate_leadership`은 선별 후 테마로 호출되며 `theme_guess`가 목록 밖 테마 이름이어도 결과 dict에 키만 생기고 쓰이지 않는다(`leadership.py:101-104`) |
| R-17 | `skills/theme-detector/scripts/leadership.py:157-162` `blend_theme_heat` | 본문 읽음 |
| R-18 | C-09(`theme_matcher.py:80-83` `_industry_match_score`, `:186-196` `_weighted_available_score`), `skills/theme-detector/scripts/theme_detector.py:922-929` | 매칭 산업이 없어도 0.0을 돌려주므로 가용 가중치가 최소 0.40이라 `_weighted_available_score`의 None 반환(`:192-193`)에 닿지 않는다. `etf_volume_map` 키는 원 심볼, matcher는 `upper()` 심볼로 찾는다(`theme_matcher.py:141-147`). config가 대문자라 차이 없음(추론) |
| R-19 | `skills/theme-detector/scripts/theme_detector.py:930-934` | 본문 읽음. `themes.all` 순서에는 쓰이지 않는다 |
| R-20 | C-12(`theme_history.py:45-78`, `:119-133`), `skills/theme-detector/scripts/theme_detector.py:921` | 문서 차이 5 |
| R-21 | C-13(`scorer.py:24-35`) | `HEAT_LABELS` dict(`scorer.py:15-21`)는 쓰이지 않고 if 체인이 사실 |
| R-22 | C-13(`scorer.py:38-73`), `skills/theme-detector/scripts/theme_detector.py:503-513`, `:845-870`, `:995-1008`, C-15(`uptrend_client.py:92-122` `is_data_stale`, `:180`) | `fetch_sector_uptrend_data(as_of_date=run_date_value)`(`theme_detector.py:846`, `run_date_value`는 항상 설정 `:553`)가 `row_date > as_of_date` 행을 버리므로 `is_data_stale`의 `latest > current_date` 분기(`:112-113`)와 `report_generator.py:417-419` flag는 도달하지 않는다. `breadth_confirmed` 식은 `(…) if uptrend else False`라 uptrend=0.0도 False(`:997`). stale 판정은 uptrend CSV 전체 섹터 중 하나라도이며 테마 섹터와 무관(`:850-859`). 문서 차이 4 |
| R-23 | `skills/theme-detector/scripts/theme_detector.py:406-431`, `:945` | 본문 읽음 |
| R-24 | C-04, `skills/theme-detector/scripts/theme_detector.py:947-993`, `:1120-1130` | `rsi_14`→`rsi` 키 복사(`:951-954`). `has_sufficient_lifecycle_data`(`lifecycle_calculator.py:133-142`)는 theme_detector에서 호출하지 않는다(`grep -rn has_sufficient_lifecycle_data skills/theme-detector/scripts/*.py`, tests 제외 정의 1건). 문서 차이 5~7 |
| R-25 | C-04(`lifecycle_calculator.py:145-160`), `skills/theme-detector/scripts/theme_detector.py:1070-1087`, C-18(`report_generator.py:40-54`) | 문서 차이 9 |
| R-26 | C-18(`report_generator.py:385-498`) | confidence stale 기준(2세션, `theme_detector.py:853-857`)과 flag 기준(3세션, `report_generator.py:427`)이 다르다 |
| R-27 | C-16, `skills/theme-detector/scripts/theme_detector.py:369-403`, `:750-791` | 선택기 rate limit은 1.0초로 생성(`theme_detector.py:758`). 문서 차이 8 |
| R-28 | C-12(`theme_history.py:34-42`, `:81-106`), `skills/theme-detector/scripts/theme_detector.py:1105-1107` | 본문 읽음 |
| R-29 | `skills/exposure-coach/scripts/calculate_exposure.py:294-327` `extract_theme_score`, `skills/edge-signal-aggregator/scripts/aggregate_signals.py:539-595` `extract_signals_from_themes` | 소비자 2곳은 `grep -rn "theme_detector\|theme-detector" skills --include='*.py'`(theme-detector 자신 제외)로 찾았다. 동적 경로·문서 안내만으로 읽는 소비자는 놓쳤을 수 있다 |
| T-08 | `heat_calculator.py:40-43` | 손 계산 100/257 |

**docstring·문서와 본문이 다른 곳(본문을 사실로 씀)**
1. `heat_calculator.py:33-38` `momentum_strength_score` docstring 예시 |0%|≈3, |5%|≈27, |30%|≈73, |50%|≈86 — 같은 docstring의 식(`:28`)과 본문(`:40-43`)으로 계산하면 0.39, 12.3, 79.0, 91.0이다(|15%|=50만 맞음). 같은 예시가 `references/theme_detection_methodology.md:29-36`에도 있다. `volume_intensity_score` 예시 ratio=1.0≈37(`heat_calculator.py:54`)도 본문으로는 40.8.
2. 방법론 문서는 volume·uptrend·breadth가 None이면 50.0, 합산에서도 None은 50.0이라 쓴다(`references/theme_detection_methodology.md:48`, `:76`, `:100`, `:108`). 본문은 None을 반환하고 분모에서 뺀다(`heat_calculator.py:61-62`, `:82-83`, `:132-133`, `:186-200`).
3. 방법론 문서의 volume 데이터 출처 "FINVIZ relative volume"(`methodology.md:50`) — 본문은 proxy ETF의 20일/60일 평균 거래량(`theme_detector.py:889-899`).
4. confidence: 방법론 문서(`methodology.md:224-261`)는 산업 수·종목 수·섹터 수 기반 층을 쓴다. 본문은 momentum>50, uptrend>55, narrative(False 고정), stale, 커버리지 감점(`theme_detector.py:996-1008`, `scorer.py:38-73`).
5. duration: 방법론 문서는 heat ≥40인 "주" 수와 구간표, 첫 실행은 "Unknown"(`methodology.md:118-132`). 본문은 실행일 단위 연속 관측 ×10, 첫 실행에서 heat<40일 때만 기간 추정식(`theme_history.py:124-133`, `theme_detector.py:956-966`).
6. extremity: 방법론 문서는 52주 고/저 5% 이내 비율(`methodology.md:134-151`). 본문은 RSI>70(bearish <30) 비율(`lifecycle_calculator.py:50-71`). 52주 기준은 price_extreme 쪽이다.
7. valuation: 방법론 문서는 평균 P/E ÷ S&P 500 P/E와 구간표, FINVIZ forward P/E 폴백(`methodology.md:164-181`). 본문은 양수 P/E 3개 이상의 중앙값 ÷ 22 고정, 선형식(`lifecycle_calculator.py:95-111`), P/E 출처는 FMP quote `pe` 또는 yfinance `trailingPE`.
8. 방법론 문서는 Elite rate limit 0.5초(`methodology.md:297`). theme_detector는 선택기를 1.0초로 만든다(`theme_detector.py:758`).
9. SKILL.md 출력 예시(`skills/theme-detector/SKILL.md:337-339`)는 maturity 42.1에 stage "Accelerating" — 본문 경계로는 Trending(`lifecycle_calculator.py:151-156`).
10. 방법론 문서 rank_direction 설명(R-05 행).

### 2.2 코드 읽는 순서 [선택]
`theme_detector.py` `main`(550~1117)을 단계 주석(Step 0~9) 순서로 따라가며, 단계마다 C-ID 파일로 내려간다. 점수식은 `calculators/heat_calculator.py` → `leadership.py` → `theme_history.py` → `theme_matcher.py` → `calculators/lifecycle_calculator.py` → `scorer.py` 순서다. 산업 순위용 sigmoid(`industry_ranker.py`)와 heat용 log-sigmoid(`heat_calculator.py`)는 이름이 같은 다른 함수이니 섞지 않는다.

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 독립 검토(검토자 서브에이전트) + 작성 세션 반영
- 대조한 R-ID: R-02~R-08, R-10~R-12, R-14, R-15, R-17, R-20, R-21, R-23, R-27(병합·캐시 제외), R-28 일치. R-01 불일치→수정(이력 JSON 파손 시 예외 종료 추가). R-09 불일치→수정(`Unknown` 섹터 vertical 테마). R-13 불일치→수정(ma_10 없음이면 MA 보너스 +10). R-16·C-10 불일치→수정(이력 없음 n=0이면 0, 상한 100). R-18·R-19·R-25·1.3 불일치→수정(match 점수 null 분기는 도달 불가). R-22·R-26 불일치→수정(미래 날짜 stale 분기는 도달 불가). 사례 T-04, T-05, T-06, T-08, T-12, T-13 일치. 검토자 지적은 모두 원본 줄을 다시 열어 맞다고 확인해 반영했다
- 대조하지 않은 R-ID: R-18 일부(ETF·narrative 세부식), R-24 일부, R-27 병합·캐시, R-29, C-11, C-14, C-17, C-19, T-01~T-03, T-07, T-09~T-11
- 재구현: 미수행

## 적용 메모 [선택]
| 관련 R-ID | 원본과 다르게 할 점 | 이유 | 바뀌는 인터페이스·흐름·사례 |
|---|---|---|---|
| R-11 | (의견) 업비트·키움에는 FINVIZ 산업 분류가 없으므로 테마 = 키움 업종/테마 코드 또는 코인 카테고리로 바꾸고, 테마 wr을 부호 있는 평균으로 낼지(원본) 정렬된 부호만 볼지 정한다 | 혼합 방향 산업이 상쇄돼 momentum이 0 근처로 떨어지는 것이 원본 동작이다(T-08) | T-08 기대값 |
| R-22 | (의견) narrative 층을 쓰지 않으면 confidence 상한이 Medium이라는 점을 그대로 둘지, 2단계 체계로 줄일지 | 스크립트만으로는 High가 나오지 않는다 | T-03 |
