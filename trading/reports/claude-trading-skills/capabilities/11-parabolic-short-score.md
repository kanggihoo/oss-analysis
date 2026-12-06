---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
sources:
  - skills/parabolic-short-trade-planner/scripts/screen_parabolic.py
  - skills/parabolic-short-trade-planner/scripts/parabolic_scorer.py
  - skills/parabolic-short-trade-planner/scripts/invalidation_rules.py
  - skills/parabolic-short-trade-planner/scripts/state_caps.py
  - skills/parabolic-short-trade-planner/scripts/bar_normalizer.py
  - skills/parabolic-short-trade-planner/scripts/math_helpers.py
  - skills/parabolic-short-trade-planner/scripts/calculators/parabolic_score_calculator.py
  - skills/parabolic-short-trade-planner/scripts/calculators/ma_extension_calculator.py
  - skills/parabolic-short-trade-planner/scripts/calculators/acceleration_calculator.py
  - skills/parabolic-short-trade-planner/scripts/calculators/range_expansion_calculator.py
  - skills/parabolic-short-trade-planner/scripts/calculators/liquidity_metrics_calculator.py
  - skills/parabolic-short-trade-planner/scripts/calculators/atr_calculator.py
  - skills/parabolic-short-trade-planner/scripts/parabolic_report_generator.py
  - skills/parabolic-short-trade-planner/scripts/fmp_client.py
  - skills/parabolic-short-trade-planner/scripts/_market_calendar.py
  - skills/parabolic-short-trade-planner/scripts/generate_pre_market_plan.py
  - skills/parabolic-short-trade-planner/scripts/manual_reasons.py
depends: []
status: ready
---

# 포물선 공매도 후보 점수 (parabolic-short-trade-planner Phase 1)

> S&P 500(또는 CSV) 종목의 FMP 일봉·profile·실적 캘린더를 받아, 하드 무효화 규칙과 최소 상승 조건을 통과한 종목에 5요소 가중 점수(0~100)·A~D 등급·state cap·warning을 붙인 공매도 감시 목록 JSON을 만든다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

1. 기준일(`--as-of`, 기본 현재 ET 날짜)을 정한다. live 모드에서 과거 `--as-of`는 거부한다(R-01).
2. universe(S&P 500 구성 종목 또는 CSV 첫 열)를 받고, 기준일 기준 과거 (catalyst 창+7)일 ~ 미래 (blackout 창+7)일 실적 캘린더를 한 번에 받는다. 둘 중 하나라도 쓸 수 없으면 리포트 없이 종료한다(R-02).
3. 종목마다 일봉 `--lookback-days`(기본 60)개와 profile을 받아 기준일 이후 bar를 버리고, 날짜 중복 제거·오름차순 정렬한다. 21개 미만이면 제외한다(R-03, R-04).
4. 원지표(MA 이격, ATR 이격, 3/5일 수익률, 연속 양봉, 가속 비율, 거래량 비율, range 확장, ADV)를 계산하고, 무효화 규칙(실적 blackout, 시가총액, ADV, 가격, 상장일)으로 거른다(R-05~R-07).
5. 최소 조건(5일 수익률, 20DMA 이격 %, 20DMA ATR 이격) 세 개를 차례로 확인한 뒤, 5요소 점수를 30/25/20/15/10으로 합산해 A(≥85)·B(≥70)·C(≥50)·D 등급을 붙인다(R-08~R-10).
6. state cap(`still_in_markup`)과 warning(`too_early_to_short`, `recent_earnings_catalyst`)을 붙이고, `--watch-min-grade`(기본 C) 이상만 점수 내림차순 상위 `--top`(기본 25)개를 `<prefix>_<as_of>.json`에 쓴다(R-11~R-13).

### 1.2 범위·통합 지점

- 제공: 공매도 감시 후보의 점수·등급·원지표·주요 가격 수준(`key_levels`)·state cap·warning·실적 메타데이터.
- 제외: Phase 2(장전 계획 `generate_pre_market_plan.py`)·Phase 3(장중 트리거 `monitor_intraday_trigger.py`)는 범위 밖이다. 경계: Phase 2는 이 JSON의 `rank`를 `--tradable-min-grade`(기본 B)로 거르고 `state_caps`를 blocking, `warnings`를 advisory 수동 확인 사유로 옮긴다(R-14). markdown 리포트, 테스트, 패키징도 제외.
- 외부 의존: FMP `/stable/sp500-constituent`(실패 시 공개 CSV fallback), `/stable/profile?symbol=`(`marketCap`을 `mktCap`으로 별칭), `/stable/earnings-calendar?from&to`(단일 요청), 일봉 `/stable/historical-price-eod/full`(v3 fallback). 키는 `FMP_API_KEY`/`--api-key`, header로 전송. XNYS 캘린더(`pandas_market_calendars`)로 실적 이후 거래일 수를 센다. `--dry-run --fixture`는 FMP 대신 JSON fixture를 읽는다.
- 소유 상태·부작용: client 메모리 캐시와 호출 카운터뿐. 출력은 `--output-dir`의 `<prefix>_<as_of>.json`·`.md`(같은 날짜 재실행은 덮어씀).

### 1.3 인터페이스와 데이터 의미

**입력 데이터**

| 데이터 | 필드 | 기간·최소 관측 | 결측·이상값 처리 |
|---|---|---|---|
| 일봉 | `date`, `open`, `high`, `low`, `close`, `volume` | `--lookback-days`개(기본 60). stable endpoint는 오늘(ET) − 2×N 달력일 창에서 최신 N개 | `date`가 없거나 ISO로 못 읽는 bar는 버림. 같은 날짜는 **마지막 occurrence**가 이김. 가격·거래량 값 검증 없음(R-04) |
| profile | `mktCap`(stable `marketCap` 별칭), `days_listed_actual` | 종목당 1회 | 실패 시 `{}` → 시가총액 규칙 건너뜀. `days_listed_actual`은 live client가 채우지 않는다(R-06) |
| 실적 캘린더 | `symbol`/`ticker`, `date`/`fiscalDateEnding` | 기준일 −(`--earnings-catalyst-window-days`+7) ~ +(`--exclude-earnings-within-days`+7) 달력일 | 비리스트 응답 또는 symbol·date를 못 읽는 행이 하나라도 있으면 실행 전체 종료(fail closed). 단 **빈 리스트 `[]`는 통과**해 모든 종목의 다음 실적이 None이 되고 blackout 무효화가 조용히 꺼진다(fail open, R-02) |

**점수에 영향을 주는 CLI 옵션**

| 옵션 | 기본값 | 영향 |
|---|---|---|
| `--mode` | `safe_largecap` | 무효화 임계값 세트, `--min-roc-5d` 기본값(safe 30%, classic_qm 100%) |
| `--universe` / `--universe-csv` | `sp500` / 없음 | `finviz-csv`이면 CSV 각 줄의 첫 쉼표 앞 값. 그 밖의 값은 종료 |
| `--lookback-days` | 60 | 받는 일봉 수. MA50·"52주 고가" 판정 창이 여기에 묶인다(R-11) |
| `--min-roc-5d` | mode별 | 5일 수익률 하한(%) |
| `--min-ma20-extension-pct` | 25.0 | 20DMA 이격 하한(%) |
| `--min-atr-extension` | 4.0 | 20DMA ATR 이격 하한 |
| `--exclude-earnings-within-days` | 2 | 다음 실적까지 달력일 ≤ 값이면 무효화(mode 기본값을 덮음) |
| `--earnings-catalyst-window-days` | 10 | 직전 실적 후 XNYS 세션 수 ≤ 값이면 warning |
| `--watch-min-grade` / `--top` | C / 25 | 출력 필터·개수 |
| `--max-api-calls` | 800 | 각 종목 처리 직전에 확인하는 상한. 종목 하나가 호출 2~3회를 쓰므로 최대 2회 초과할 수 있다(R-02) |
| `--min-price`, `--min-adv-usd`, `--min-market-cap`, `--max-market-cap` | 5.00 / None / None / None | **파싱만 되고 어디에서도 읽지 않는다**(R-07) |

**출력 필드** (`schema_version "1.0"`, `phase "screen"`)

| 위치 | 필드 | 의미 |
|---|---|---|
| 최상위 | `as_of`, `run_date`(같은 값), `market_data_as_of`(후보들의 최신 bar 날짜; 여러 개면 최댓값 + `warnings: ["mixed_market_data_as_of"]`), `mode`, `universe`, `data_source`(`FMP`/`fixture`), `candidates_total`, `candidates_a_rank`, `candidates`, live만 `data_quality`(`universe_size`, `symbols_attempted`, `symbols_evaluated`, `price_fetch_failures`) | Phase 2가 `as_of`로 plan ID를 만든다 |
| `candidates[]` | `ticker`, `rank`(등급 A~D), `score`(0~100, 높을수록 포물선 과열), `components`(**가중 후** 점수, 합 = `score`), `components_raw`(가중 전 0~100), `metrics`(원지표 전부: `ext_10/20/50dma_pct`, `ext_20dma_atr`, `atr_14`, `dma_10/20/50`, `return_3/5/10/15d_pct`, `consecutive_green_days`, `acceleration_ratio_3_over_10`, `recent_avg_tr`, `baseline_avg_tr`, `expansion_ratio`, `adv_20d_usd`, `volume_ratio_20d`, `liquidity_score_0_to_10`, `close`), `state_caps`, `warnings`, `key_levels`(`dma_10/20/50`, `prior_close`=최신 종가, `session_high/low`=최신 bar), `invalidation_checks_passed`(항상 true), `last_earnings_date`, `next_earnings_date`, `trading_days_since_earnings`(거래일), `earnings_within_days`(달력일), `earnings_blackout_days`, `earnings_in_blackout_window`, `earnings_within_2d`(고정 ≤2 레거시), `market_data_as_of`, `market_cap_usd` | 무효화된 종목은 출력에 없다(거부 로그는 `--verbose` DEBUG만) |

### 1.4 행동 규칙과 남은 질문

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 기준일 | `--as-of`(0 채움 YYYY-MM-DD만 허용) 또는 현재 ET 날짜. live 모드에서 `--as-of` ≠ 오늘(ET)이면 exit 2(universe·profile이 point-in-time이 아니라서). dry-run은 과거 날짜 허용, fixture bar를 기준일 이하로 자르고 fixture의 `market_data_as_of`가 기준일보다 뒤면 ValueError → 종료 | 코드 확인 |
| R-02 | live 시작 조건 | universe가 비면 종료(402/403이면 요금제 제한 힌트). 실적 캘린더가 리스트가 아니거나 못 읽는 행이 1개라도 있으면 종료 — blackout을 적용할 수 없으므로 리포트를 쓰지 않는다. 그러나 빈 리스트는 정상 캘린더로 받아들여 계속 진행하고, 모든 종목의 `earnings_within_days`가 None이 되어 blackout 규칙이 전 종목에서 통과된다(fail open, 경고 없음). 예산: client는 예산 인자가 없고, 각 종목 처리 직전에 `api_calls_made ≥ --max-api-calls`면 중단한다. 종목 하나는 가격 1~2회(stable 실패 시 v3 fallback) + profile 1회를 쓰므로 실제 호출 수는 상한을 최대 2회 넘을 수 있다. 시도 0개 또는 시도한 전 종목 가격 실패면 종료. 일부 실패는 `data_quality.price_fetch_failures`에 남기고 계속 | 코드 확인 |
| R-03 | 종목별 가격 | 응답의 `historical` 리스트에서 기준일 이하 bar만 남긴다. 비면 가격 실패로 기록하고 skip. profile 실패는 `{}`로 계속 | 코드 확인 |
| R-04 | bar 정규화 | `date` 기준 dedupe(마지막 occurrence 우선) 후 오름차순. 21개 미만이면 결과 없음. 각 bar의 `close/open/high/low/volume`은 키로 직접 읽는다 — None·NaN 검사는 없다(키가 없으면 예외) | 코드 확인(검사 부재), 예외 전파는 추론 |
| R-05 | 원지표 | MA: 최신 종가 vs 10/20/50 SMA 거리 %(bar 부족이면 None). ATR(14) = 최근 14개 TR 평균, ATR>0일 때만 `ext_20dma_atr = (close − dma20)/ATR`. 수익률 N일 = closes[-1]/closes[-N-1] − 1. 연속 양봉 = 최신부터 close>open 개수. 가속 비율 = 최근 3일 평균 일수익률 / 최근 10일 평균(10일 평균 ≤ 0이면 None). range 확장 = 최근 5 TR 평균 / 그 직전 20 TR 평균(bar 26개 미만이면 None). ADV20 = 최근 20개 close×volume 평균. 거래량 비율 = 최신 거래량 / 직전 20개 평균 | 코드 확인 |
| R-06 | 무효화(점수 전) | mode 임계값(+ `earnings_blackout_days`를 CLI 값으로 덮음)으로 각 규칙을 독립 판정, 하나라도 걸리면 결과 없음: 다음 실적까지 달력일 ≤ blackout, `mktCap` < 하한, ADV20 < 하한, 최신 종가 < 5.00, `days_listed` < 60. **값이 None이면 그 규칙은 통과**(fail open): 다가오는 실적이 캘린더 창에 없음, profile 실패, live의 `days_listed`(항상 None) | 코드 확인 |
| R-07 | 사용되지 않는 CLI | `--min-price`, `--min-adv-usd`, `--min-market-cap`, `--max-market-cap`은 결과에 영향이 없다. 가격·ADV·시가총액 하한은 `--mode` 고정값만 쓴다 | 코드 확인 |
| R-08 | 최소 조건 게이트 (무효화 다음, 순서대로) | `return_5d_pct`(None→0) < `--min-roc-5d` → 제외. `ext_20dma_pct`(None→0) < `--min-ma20-extension-pct` → 제외. `ext_20dma_atr`가 None이거나 < `--min-atr-extension` → 제외 | 코드 확인 |
| R-09 | 컴포넌트 점수 (각 0~100) | 모두 구간 선형 `_linear(x, lo, hi)`(None·lo 이하 0, hi 이상 100). MA extension = 0.5×linear(20DMA %, 20, 120) + 0.5×linear(ATR 이격, 3, 10). acceleration = 0.4×linear(5일 %, 20, 100) + 0.2×linear(연속 양봉, 2, 5) + 0.2×linear(가속비, 1, 2) + 0.2×linear(3일 %, 10, 50). volume climax = linear(거래량 비율, 1.5, 5). range expansion = linear(확장비, 1.2, 3). liquidity = log10 척도(ADV $10M→0, 10^8.5≈$316M→10)×10. 원지표 None은 0으로 계산 | 코드 확인 |
| R-10 | 합산·등급 | score = Σ(컴포넌트×가중치)를 소수 1자리 반올림. 가중치 `ma_extension` 0.30, `acceleration` 0.25, `volume_climax` 0.20, `range_expansion` 0.15, `liquidity` 0.10. 등급 하한 85 A / 70 B / 50 C / 그 외 D. 빠진 컴포넌트는 없다(계산 불가는 0점, 가중치 재배분 없음) | 코드 확인 |
| R-11 | state cap / warning | 최신 bar의 range 위치 `(close−low)/(high−low)`(high>low일 때) ≥ 0.80을 "강한 마감"으로 본다. 강한 마감 **그리고** 최신 종가 ≥ 0.999 × max(최근 min(252, bar 수)개 high) → state cap `still_in_markup`. 강한 마감 그리고 거래량 비율 ≥ 2.0이고 `still_in_markup`이 아니면 warning `too_early_to_short`. Phase 1은 `premarket_gap_pct`를 None으로 넘기므로 `wait_for_first_crack`은 나오지 않는다. 기본 lookback 60이면 "52주 고가"는 실제로 60 bar 고가다 | 코드 확인 |
| R-12 | 실적 메타 | 종목의 실적일 중 최신 bar 날짜 이하 최댓값 = last, 이후 최솟값 = next. `trading_days_since_earnings` = last 다음날 ~ 최신 bar 날짜 XNYS 세션 수(같은 날이면 0). `earnings_within_days` = next − 최신 bar 날짜(달력일). tdse ≤ `--earnings-catalyst-window-days`면 warning `recent_earnings_catalyst`(차단 아님). 세션 계산 중 거래소 캘린더 오류(`CalendarUnavailableError`)는 live·dry-run 모두 잡지 않아 traceback으로 비정상 종료한다(dry-run은 TypeError·ValueError만 잡는다). 하위 클래스인 의존성 없음(`CalendarDependencyMissingError`)만 스크립트 진입점에서 exit 2. dry-run은 fixture에 `trading_days_since_earnings`·`earnings_within_days`가 있으면 그대로 쓰고, 없을 때만 `last/next_earnings_date`와 `market_data_as_of`로 계산한다 | 코드 확인 |
| R-13 | 출력 선택 | 등급이 `--watch-min-grade`와 같거나 강한 후보만 → `score` 내림차순(동점은 universe 순서 유지) → 상위 `--top`. 0개여도 빈 리포트를 쓴다(단 R-02의 종료 조건은 예외) | 코드 확인 |
| R-14 | Phase 2 경계 | Phase 2는 `rank`가 `--tradable-min-grade`(기본 B) 이상인 후보만 계획하고, `state_caps` 각 항목을 `state_cap:<이름>` blocking 사유로, `warnings` 각 항목을 `warning:<이름>` advisory 사유로 넘긴다. blocking이 있으면 `trade_allowed_without_manual = false` | 코드 확인(경계만) |

- 불변식: `components` 값의 합 ≈ `score`(각각 소수 1자리 반올림 오차 범위). 출력 후보는 모두 무효화와 최소 조건 세 개를 통과했다.
- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-02, R-12 | 실적 캘린더를 약 27 달력일 창으로 **한 번에** 요청한다. 같은 skill군의 다른 client 주석은 제공자가 응답을 4000행으로 자르고 최신 날짜를 남긴다고 적는다(#672). 잘리면 과거 쪽(catalyst 창) 행이 빠져 `recent_earnings_catalyst` warning이 누락되는지 | 직전 실적 판정 정확도 | FMP 응답 행 수 상한 문서 확인 또는 실제 요청 1회 |
| U-02 | R-06 | `references/short_invalidation_rules.md:15`는 상장일 규칙의 출처를 "FMP profile `days_listed_actual`"(60 **거래일**)로 적지만 client는 이 키를 만들지 않는다. FMP profile 응답에 이 키가 실제로 있는지(없으면 live에서 규칙이 항상 비활성) | 신규 상장주가 감시 목록에 들어올 수 있음, 단위(거래일/달력일) | FMP profile 공식 필드 목록 확인 또는 실제 응답 1회 |
| U-04 | R-02 | FMP stable endpoint가 `apikey` header 인증을 받는지(이 client는 header만 쓴다) | live 실행 가능 여부 | FMP 공식 문서 또는 실제 요청 |

- 확인 한계: 실행·API 호출 없이 코드만 읽었다. FMP 응답의 최신순 정렬은 client 주석에 기댄 것이다(미확인). 이 정규화 경로에서는 정렬 여부와 무관하게 `normalize_bars`가 다시 정렬하지만, stable endpoint를 최신 N개로 자르는 단계(`_normalize_eod_flat_list`)는 내림차순을 가정한다.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/parabolic-short-trade-planner/scripts/parabolic_scorer.py:L10-L91` | 가중치, 등급 하한·문구, 기본 tradable B / watch C, `grade_at_or_above` | R-10, R-13, R-14 |
| C-02 | `skills/parabolic-short-trade-planner/scripts/calculators/parabolic_score_calculator.py:L20-L104` | 컴포넌트 매핑 식 전부 | R-09 |
| C-03 | `skills/parabolic-short-trade-planner/scripts/math_helpers.py:L12-L28` `sma`, `:L73-L90` `log10_scale` | SMA, 로그 척도 | R-05, R-09 |
| C-04 | `skills/parabolic-short-trade-planner/scripts/calculators/ma_extension_calculator.py:L20-L82`, `skills/parabolic-short-trade-planner/scripts/calculators/atr_calculator.py:L11-L43` | MA 이격, ATR, TR | R-05 |
| C-05 | `skills/parabolic-short-trade-planner/scripts/calculators/acceleration_calculator.py:L19-L96` | 수익률, 연속 양봉, 가속 비율 | R-05 |
| C-06 | `skills/parabolic-short-trade-planner/scripts/calculators/range_expansion_calculator.py:L14-L53`, `skills/parabolic-short-trade-planner/scripts/calculators/liquidity_metrics_calculator.py:L13-L51` | range 확장, ADV, 거래량 비율, 유동성 점수 | R-05, R-09 |
| C-07 | `skills/parabolic-short-trade-planner/scripts/invalidation_rules.py:L15-L83` | mode 임계값 표, None이면 통과하는 규칙 | R-06 |
| C-08 | `skills/parabolic-short-trade-planner/scripts/state_caps.py:L21-L66` | state cap·warning 조건 | R-11 |
| C-09 | `skills/parabolic-short-trade-planner/scripts/screen_parabolic.py:L252-L401` `screen_one_candidate` | 단계 순서(정규화 → 지표 → 무효화 → 게이트 → 합산 → cap → 실적 warning) | R-04~R-12 |
| C-10 | `skills/parabolic-short-trade-planner/scripts/screen_parabolic.py:L208-L246` `_compute_earnings_metadata`, `:L110-L124` `_count_trading_days` | 실적 last/next, 단위 | R-12 |
| C-11 | `skills/parabolic-short-trade-planner/scripts/bar_normalizer.py:L28-L84` | dedupe·정렬 | R-04 |
| C-12 | `skills/parabolic-short-trade-planner/scripts/parabolic_report_generator.py:L23-L144` | 후보·최상위 JSON 필드 | R-13 |

### 1.6 수락 사례

출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-09, R-10 | 20DMA 이격 120% 이상, ATR 이격 10 이상, 5일 +100% 이상, 연속 양봉 5+, 가속비 2+, 3일 +50% 이상, 거래량 비율 5+, 확장비 3+, ADV $316M+ | 모든 컴포넌트 100, score 100, `rank` A |
| T-02 | R-08 | safe_largecap, 5일 수익률 25% | 출력 없음(최소 조건 탈락) |
| T-03 | R-06 | 다음 실적까지 2 달력일, 기본 blackout 2 | 출력 없음 |
| T-04 | R-06 | profile 조회 실패, 나머지 통과 | 시가총액 규칙 건너뛰고 점수화, `market_cap_usd` null |
| T-05 | R-07 | `--min-price 50`, 최신 종가 20 | 결과에 영향 없음(가격 하한은 5.00) |
| T-06 | R-11 | 최신 bar가 range 상단 90%에서 마감, 종가가 60 bar 최고 high의 99.9% 이상 | `state_caps: ["still_in_markup"]`, `too_early_to_short`는 붙지 않음 |
| T-07 | R-11 | 강한 마감, 고가 갱신 아님, 거래량 비율 2.5 | `warnings`에 `too_early_to_short` |
| T-08 | R-12 | 직전 실적 후 5 거래일, 기본 창 10 | `warnings`에 `recent_earnings_catalyst`, 등급·점수 변화 없음 |
| T-09 | R-02 | live, 실적 캘린더 행 하나에 `date` 없음 | 리포트 없이 종료 |
| T-12 | R-02, R-06 | live, 실적 캘린더 응답 `[]`, 어떤 종목의 실제 실적이 내일 | 종료하지 않고 그 종목도 blackout에 걸리지 않으며 `earnings_within_days`·`next_earnings_date` null |
| T-10 | R-01 | live, `--as-of` 어제 날짜 | exit 2 |
| T-11 | R-13 | 등급 C·D 후보 섞임, 기본 `--watch-min-grade C` | D는 빠지고 C 이상이 score 내림차순 |

## 2부. 근거

### 2.1 요구사항별 근거

| R-ID / T-ID | 근거 (repo@9d83e78 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/parabolic-short-trade-planner/scripts/screen_parabolic.py:L59-L66` `_iso_date_arg`, `:L694-L713`, `:L404-L447` `run_dry_run`, `:L127-L137` | 본문 읽음 |
| R-02 | `skills/parabolic-short-trade-planner/scripts/screen_parabolic.py:L493-L620` `run_live`(캘린더 검사 `:L533-L549`, 예산 확인 `:L554-L557`, 종목당 호출 `:L559`·`:L569`), `:L653-L662` `_resolve_universe`, `:L632-L650`, `:L185-L205` `_count_malformed_earnings_rows`(빈 리스트는 0); `skills/parabolic-short-trade-planner/scripts/fmp_client.py:L176`(생성자에 예산 인자 없음), `:L250`(요청마다 카운트), `:L310-L359` `_request_with_fallback`(stable→v3), `:L509-L530`, `:L571-L592`, `:L609-L621`(리스트면 빈 것도 그대로 반환) | 본문 읽음. **모듈 docstring(`:L502-L504`)은 실적 캘린더 실패를 fail closed라고 쓰지만 빈 리스트는 실패로 보지 않는다** |
| R-03 | `skills/parabolic-short-trade-planner/scripts/screen_parabolic.py:L559-L569`, `skills/parabolic-short-trade-planner/scripts/fmp_client.py:L675-L694` | 본문 읽음 |
| R-04 | C-11, `skills/parabolic-short-trade-planner/scripts/screen_parabolic.py:L279-L288` | 검사 부재: `screen_one_candidate`와 계산기 6개 본문 전체를 읽음. 범위 밖 호출 경로 없음 |
| R-05 | C-04, C-05, C-06 | 본문 읽음 |
| R-06 | C-07, `skills/parabolic-short-trade-planner/scripts/screen_parabolic.py:L292-L321`, `skills/parabolic-short-trade-planner/scripts/fmp_client.py:L571-L592` | `days_listed_actual` 부재: `rg -n "days_listed_actual\|ipoDate" skills/parabolic-short-trade-planner/scripts -g '!tests/**'` → `screen_parabolic.py:293`의 읽기 1건뿐(테스트 fixture에만 값 존재). 동적 키 생성 가능성은 client 본문에서 보이지 않음 |
| R-07 | `skills/parabolic-short-trade-planner/scripts/screen_parabolic.py:L78-L81` | `rg -n "min_price\|min_adv_usd\|min_market_cap\|max_market_cap" skills/parabolic-short-trade-planner/scripts -g '!tests/**'` → `args.` 참조 0건(`invalidation_rules.py`의 딕셔너리 키만). `getattr(args, ...)` 같은 동적 접근도 grep 범위 안에 없음 |
| R-08 | `skills/parabolic-short-trade-planner/scripts/screen_parabolic.py:L327-L354`, `:L50-L52` | 본문 읽음 |
| R-09 | C-02, C-03 | 본문 읽음 |
| R-10 | C-01 `calculate_composite_score` | 본문 읽음 |
| R-11 | C-08, `skills/parabolic-short-trade-planner/scripts/screen_parabolic.py:L358-L367` | 60 bar 창은 `--lookback-days` 기본 60(`:L51`)과 `get_historical_prices(days=args.lookback_days)`(`:L559`)로 확인 |
| R-12 | C-10, `skills/parabolic-short-trade-planner/scripts/screen_parabolic.py:L155-L205`, `:L370-L376`, `:L450-L477`(dry-run fixture 값 우선), `:L709-L712`(dry-run 예외 처리 범위), `:L742-L749`(진입점 exit 2), `skills/parabolic-short-trade-planner/scripts/_market_calendar.py:L22-L26`(예외 계층), `:L129-L143` `_schedule`, `:L303-L321` `count_sessions` | 본문 읽음. `run_live`에 try가 없음을 확인 |
| R-13 | C-12, `skills/parabolic-short-trade-planner/scripts/screen_parabolic.py:L719-L739`, `:L668-L676` | 본문 읽음 |
| R-14 | `skills/parabolic-short-trade-planner/scripts/generate_pre_market_plan.py:L70`, `:L160-L165`, `:L338`, `skills/parabolic-short-trade-planner/scripts/manual_reasons.py:L42-L45`, `:L57-L59` | 경계 줄만 읽음. Phase 2 내부 흐름은 미확인 |
| U-04 | `skills/parabolic-short-trade-planner/scripts/fmp_client.py:L183-L184` | client 생성기 `scripts/fmp_client/registry.py`의 `query_auth` 플래그가 skill별 인증 방식을 정한다 |

**docstring·문서와 본문 차이**
- `state_caps.py` docstring(`:L32`): `is_at_52w_high_recently`는 "2세션 안에 고가를 찍었으면 true" ↔ 호출자(`screen_parabolic.py:L363`)는 **최신 종가만** 최근 high 최댓값의 99.9%와 비교하고, 창도 52주가 아니라 받은 bar 수(기본 60)다.
- `invalidation_rules.py` docstring(`:L1-L3`) "applied before scoring": 컴포넌트 점수 계산(`screen_parabolic.py:L305-L309`)이 무효화보다 먼저 돈다(ADV를 얻기 위해). 합산·등급은 무효화 뒤라 결과는 같다.
- `screen_parabolic.py` 모듈 docstring(`:L8`) "Pull batch quotes": live는 quote를 받지 않고 `quote={}`를 넘긴다(`:L585`). quote는 점수에 쓰이지 않는다.
- `parabolic_score_calculator.py` `score_ma_extension` docstring(`:L36`) "Use the larger of (20DMA %, ATR distance)" ↔ 본문(`:L39-L43`)은 0.5/0.5 평균(R-09).
- `parabolic_score_calculator.py` docstring(`:L4-L9`): 합산기를 `scorer.py`로 부르고 "튜닝은 `--min-roc-5d` 같은 CLI로" 한다고 적지만, 실제 합산기는 `parabolic_scorer.py`이고 `--min-roc-5d`는 매핑 구간이 아니라 통과 게이트다(매핑 구간은 CLI로 못 바꾼다).
- `screen_parabolic.py:L280` 주석 "need at least 20 bars for MA / ATR / range expansion" ↔ range 확장은 26개, `dma_50`은 50개가 필요하다. 21~25개면 range 점수 0, 50개 미만이면 `dma_50`·`ext_50dma_pct`가 null(점수에는 쓰이지 않음).
- CLI `--min-price` 등 4개 옵션은 파싱만 되고 쓰이지 않는다(R-07). 그런데 `skills/parabolic-short-trade-planner/references/smoke_test_runbook.md:L175-L176`·`:L187-L188`은 `--min-adv-usd 0 --min-price 0 --min-market-cap 0`으로 하드 필터를 끄라고 안내한다 — 문서대로 해도 mode 고정 하한은 그대로 적용된다.

### 2.3 비교·재사용 출처

- 같은 레포 [10-earnings-pead-score.md](10-earnings-pead-score.md)와 차이: 등급 하한이 C=50(ETA는 55), 컴포넌트 매핑이 구간표가 아니라 선형 보간, 가격 결측 검증이 없다(PEAD는 `PriceBarGap`으로 제외).

### 2.4 검토 기록

- 방식: 독립 검토(검토자 서브에이전트) + 작성 세션 반영. 지적 항목은 작성 세션이 원본 줄을 다시 열어 확인한 뒤 반영했다.
- 대조한 R-ID: R-01~R-14 전체, T-01~T-11.
  - 일치: R-01, R-03~R-11, R-13, R-14
  - 불일치→수정: R-02·1.3(빈 캘린더 `[]`는 통과해 blackout이 조용히 꺼지는 fail open. T-12 추가)
  - 누락→보강: R-02(client 예산 인자 없음, 종목 직전 1회 확인이라 상한 최대 2회 초과), R-12(`CalendarUnavailableError` 미처리로 비정상 종료, dry-run은 fixture 실적 값 우선), 2.1 docstring 차이(`score_ma_extension` "larger of" ↔ 평균)
  - 판단 불가: U-01, U-02, U-04(모두 FMP 실제 응답·인증 확인 필요)
- 대조하지 않은 R-ID: 없음(T-12는 반영 시 추가한 사례로 독립 검토 대상 아님)
- 재구현: 미수행
- 상태 판단: 남은 U-ID가 모두 외부 시스템 확인이라 `ready`.
