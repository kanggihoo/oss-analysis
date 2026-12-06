---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
sources:
  - skills/earnings-trade-analyzer/scripts/analyze_earnings_trades.py
  - skills/earnings-trade-analyzer/scripts/scorer.py
  - skills/earnings-trade-analyzer/scripts/calculators/gap_size_calculator.py
  - skills/earnings-trade-analyzer/scripts/calculators/pre_earnings_trend_calculator.py
  - skills/earnings-trade-analyzer/scripts/calculators/volume_trend_calculator.py
  - skills/earnings-trade-analyzer/scripts/calculators/ma200_calculator.py
  - skills/earnings-trade-analyzer/scripts/calculators/ma50_calculator.py
  - skills/earnings-trade-analyzer/scripts/fmp_client.py
  - skills/earnings-trade-analyzer/scripts/_fmp_compat.py
  - skills/earnings-trade-analyzer/scripts/_market_calendar.py
  - skills/earnings-trade-analyzer/scripts/report_generator.py
  - skills/pead-screener/scripts/screen_pead.py
  - skills/pead-screener/scripts/scorer.py
  - skills/pead-screener/scripts/calculators/weekly_candle_calculator.py
  - skills/pead-screener/scripts/calculators/breakout_calculator.py
  - skills/pead-screener/scripts/calculators/liquidity_calculator.py
  - skills/pead-screener/scripts/calculators/risk_reward_calculator.py
  - skills/pead-screener/scripts/price_bar_utils.py
  - skills/pead-screener/scripts/_price_bars.py
  - skills/pead-screener/scripts/fmp_client.py
  - skills/pead-screener/scripts/report_generator.py
  - scripts/fmp_client/registry.py
  - scripts/workflow_replay_pkg/steps_earnings.py
  - skills/stockbee-episodic-pivot-analyzer/scripts/analyze_ep.py
depends: []
status: ready
---

# 실적 반응 점수(earnings-trade-analyzer)와 PEAD 신호(pead-screener)

> FMP 실적 캘린더·회사 profile·일봉 OHLCV를 받아, 실적 발표 직후 종목에 5요소 가중 점수(0~100)와 A~D 등급을 매기고(earnings-trade-analyzer), 그 결과 JSON(Mode B) 또는 FMP 캘린더(Mode A)에서 후보를 받아 주봉 패턴 단계(MONITORING / SIGNAL_READY / BREAKOUT / EXPIRED)와 4요소 PEAD 점수를 낸다(pead-screener).

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

**A. earnings-trade-analyzer (실적 반응 5요소 점수)**
1. 기준일(`--as-of` 또는 현재 America/New_York 날짜)에서 `--lookback-days`(기본 2) 달력일을 거슬러 FMP 실적 캘린더를 **하루 단위로** 받는다. 응답이 실패·비었으면 사유 코드를 내고 종료한다(R-01).
2. 고유 심볼마다 profile을 받아 시가총액 하한(`--min-market-cap`, 기본 5억 달러)과 미국 거래소 목록으로 후보를 고른다(R-02).
3. 남은 API 예산보다 후보가 많으면 시가총액 내림차순으로 잘라 예산에 맞춘다(R-03).
4. 후보마다 일봉 250개(최신순)를 받고 50개 미만이면 건너뛴다. 5개 계산기(갭, 실적 전 20일 추세, 거래량 20/60 비율, MA200 위치, MA50 위치)가 각자 구간표로 0~100 점수를 낸다(R-04~R-09).
5. 고정 가중치(25/30/20/15/10)로 합산해 소수 1자리로 반올림하고 등급 A(≥85)·B(≥70)·C(≥55)·D를 붙인다. 계산 실패 컴포넌트는 0점으로 그대로 합산된다(R-10).
6. `--min-gap` 필터 → (선택) entry filter → 점수 내림차순 → 상위 `--top`개를 `schema_version "1.0"` JSON에 쓴다(R-11, R-12).

**B. pead-screener (PEAD 신호)**
1. Mode A(기본): 오늘(로컬 시계)에서 `--lookback-days`(기본 14) 달력일 캘린더 → profile 시가총액 필터. Mode B(`--candidates-json`): earnings-trade-analyzer JSON을 검증하고 `--min-grade`(기본 B) 이상만 남긴다(R-13, R-14).
2. 예산보다 후보가 많으면 앞에서부터 자른다(R-15). 후보마다 일봉 90개를 받는다.
3. Mode A는 일봉으로 실제 갭을 계산해 `|gap| < --min-gap`(기본 3.0)이면 버린다. Mode B는 입력 JSON의 `gap_pct`를 그대로 쓴다(R-16).
4. 일봉 → ISO 주봉(실적 주는 실적일 이후 일만)으로 바꾸고, 실적 주 이후의 가장 최근 음봉(red candle)을 찾아 단계를 정한다(R-17, R-18).
5. Setup Quality(갭 점수 + 단계 점수), Breakout, Liquidity, Risk/Reward 4요소를 30/25/25/20으로 합산하고 rating을 붙인다(R-19~R-23).
6. 단계 우선순위(BREAKOUT → SIGNAL_READY → MONITORING → EXPIRED) 다음 점수 내림차순으로 정렬해 상위 `--top`개를 JSON에 쓴다. 가격 bar 결측 종목은 점수 없이 제외 목록에 남는다(R-24, R-25).

### 1.2 범위·통합 지점

- 제공: 실적 발표 직후 종목의 반응 품질 점수·등급, 그리고 PEAD 눌림(red candle) 후 돌파 단계와 점수. 둘 다 진입가·손절가 후보(PEAD의 `entry_price`·`stop_price`·`target_price`)를 낸다.
- 제외: markdown 리포트 문구·레이아웃, stdout 진행 출력, 테스트, 패키징(사용자 범위). FMP client의 rate limit·재시도·endpoint breaker 내부 구현은 "실패하면 None"이라는 경계만 쓴다(공유 계약 S2, overview 2절).
- 외부 의존:
  - FMP `/stable/earnings-calendar`(`from`, `to`, earnings-trade-analyzer는 `includeReportTimes=true`), `/stable/profile?symbol=`, 일봉 `/stable/historical-price-eod/full`(실패 시 `/api/v3/historical-price-full`로 fallback). 키는 `FMP_API_KEY` 또는 `--api-key`.
  - XNYS 거래소 캘린더(`pandas_market_calendars`): earnings-trade-analyzer가 빈 캘린더를 분류할 때만 쓴다.
- 소유 상태·부작용: 프로세스 안 메모리 캐시(같은 요청 재사용)와 API 호출 수 카운터뿐이다. 출력은 `--output-dir`의 타임스탬프 파일(`earnings_trade_analyzer_<ts>.json`, `pead_screener_<ts>.json` + 각 `.md`)이다. 실행 사이에 남는 상태는 없다.
- 다운스트림: pead-screener Mode B가 earnings-trade-analyzer JSON을 읽고(필수 필드 R-14), `stockbee-episodic-pivot-analyzer`가 `grade`·`composite_score`를, workflow replay가 PEAD `results[].stage == "BREAKOUT"`을 확인한다(2.1 R-12, R-25 근거).

### 1.3 인터페이스와 데이터 의미

**입력 데이터**

| 데이터 | 제공자·필드 | 기간·최소 관측 | 결측·이상값 처리 |
|---|---|---|---|
| 실적 캘린더 행 | FMP earnings-calendar: `symbol`, `date`(YYYY-MM-DD), `time`(`bmo`/`amc`/None) | ETA: 기준일−lookback ~ 기준일(포함), PEAD Mode A: 로컬 now−lookback ~ now. 하루 한 번 요청, 날짜별 4000행 이상이면 경고만 | 응답 None·dict·비리스트 → 실패. 같은 (symbol, date)가 앞 날짜 요청에 있었으면 뒤 것을 버린다. dict가 아니거나 symbol 없는 행은 후보 선택에서 무시 |
| 회사 profile | FMP profile: `marketCap`(PEAD는 없으면 `mktCap`), `exchange`, `companyName`, `sector`, `industry`, `price` | 심볼당 1회 | ETA: `marketCap`이 bool·비수치·비유한이면 후보 제외, `exchange`가 문자열이 아니거나 미국 목록 밖이면 제외. PEAD: 수치 문자열은 파싱, 못 읽으면 0.0으로 보아 하한에서 탈락 |
| 일봉 OHLCV | FMP EOD: `date`, `open`, `high`, `low`, `close`, `volume` (최신순) | ETA 250개, PEAD 90개. stable endpoint는 오늘(ET)−(N×2) 달력일 ~ 오늘을 받아 최신 N개로 자른다 | ETA: 50개 미만이면 종목 skip. 계산기 안에서 0 분모는 0점+warning, 값 검증 없음. PEAD: 사용하는 bar의 필드가 비수치·NaN·inf·0 이하(거래량은 0 허용)이면 `PriceBarGap`으로 종목 제외(R-25) |
| Mode B 입력 JSON | earnings-trade-analyzer 출력 | — | R-14 |

**점수에 영향을 주는 CLI 옵션**

| skill | 옵션 | 기본값 | 영향 |
|---|---|---|---|
| ETA | `--lookback-days` | 2 (음수 거부) | 캘린더 창 |
| ETA | `--as-of` | 현재 ET 날짜 | 캘린더 창만. 가격 이력은 항상 현재 기준(R-04) |
| ETA | `--min-market-cap` | 500,000,000 | 후보 필터 |
| ETA | `--min-gap` | 0 | `|gap_pct| < min_gap`이면 결과에서 제외 |
| ETA | `--max-api-calls` | 200 | 후보 자르기(R-03), 가격 루프 중단 |
| ETA | `--apply-entry-filter` | off | R-11 |
| ETA | `--top` | 20 | JSON `results` 개수(요약 `summary`는 전체 기준) |
| PEAD | `--watch-weeks` | 5 | EXPIRED 경계 |
| PEAD | `--lookback-days` / `--min-gap` / `--min-market-cap` | 14 / 3.0 / 500,000,000 | Mode A에서만 |
| PEAD | `--candidates-json` / `--min-grade` | 없음 / B | 주면 Mode B, 등급 필터 |
| PEAD | `--max-api-calls` / `--top` | 200 / 20 | 후보 자르기, 출력 개수 |

**출력 필드 (다운스트림이 읽는 것 위주)**

| 출력 | 필드 | 범위·방향 |
|---|---|---|
| ETA JSON | `schema_version` | 고정 `"1.0"`. PEAD Mode B가 같지 않으면 거부 |
| ETA `results[]` | `symbol`, `earnings_date`, `earnings_timing`(`bmo`/`amc`/`unknown`), `gap_pct`(부호 있는 %, 소수 2자리), `composite_score`(0~100, 소수 1자리, 높을수록 좋음), `grade`(A~D), `current_price`(최신 종가), `market_cap`, `sector`, `components`(컴포넌트별 원 결과 dict: `score`·원값·선택적 `warning`) | 점수 내림차순 상위 `--top` |
| ETA JSON | `summary`(`total`, `grade_a`~`grade_d`), `sector_distribution`, `metadata`(`lookback_days`, `min_gap`, `entry_filter_applied`, `timing_unknown_count`, `timing_candidates_total`, `api_stats` 등) | 전체 점수 결과 기준 |
| PEAD `results[]` | `symbol`, `stage`, `earnings_date`, `earnings_timing`, `gap_pct`, `weeks_since_earnings`, `red_candle`(dict 또는 null), `current_price`, `breakout_pct`, `entry_price`, `stop_price`, `target_price`, `risk_pct`, `risk_reward_ratio`, `adv20_dollar`, `composite_score`(0~100), `rating`(Strong Setup / Good Setup / Developing / Weak), `guidance`, `components`(`setup_quality`·`breakout_strength`·`liquidity`·`risk_reward` 각 `score`·`weight`·`weighted`·`label`) | 단계 우선 → 점수 내림차순 |
| PEAD JSON | `metadata.price_bar_gap_exclusions`([{symbol, reason}], 있을 때만), `metadata.mode`, `summary` | — |

### 1.4 행동 규칙과 남은 질문

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | ETA 캘린더 응답이 None·비리스트이거나 빈 리스트 | None·비리스트 → `calendar_fetch_failed`(exit 1). 빈 리스트는 창 안 XNYS 세션 수로 분류: 0이면 `no_earnings_rows`(exit 0), 1 이상이면 `earnings_calendar_empty_with_market_sessions`(exit 1), 캘린더 확인 불가면 `market_calendar_unavailable`(exit 1), 의존성 없음은 exit 2. 리포트는 쓰지 않는다. 후보 선택 후 0개면 고정 순서 사유 코드(`no_earnings_rows` → `profiles_budget_exhausted` → `no_profiles_returned` → `profiles_missing_required_field:marketCap` → `…:exchange` → `all_below_market_cap_floor` → `all_non_us_exchange` → `mixed_filters_rejected_all` → `unknown`)로 종료. 캘린더 조회 중 예산 초과 예외(`ApiCallBudgetExceeded`)는 사유 코드 없이 오류 메시지만 내고 exit 1 | 코드 확인 |
| R-02 | ETA 후보 선택 | 캘린더 행 순서대로 심볼당 **첫 행**만 쓴다(캘린더는 오래된 날짜부터 이어 붙인 순서이므로 창 안에 같은 심볼이 두 번이면 이른 날짜). profile 없음·`marketCap` 비정상·하한 미만·`exchange` 비문자열·미국 목록 밖은 제외. `time`은 소문자·trim 후 `bmo`/`pre-market`/`before market open` → `bmo`, `amc`/`after-market`/`after market close` → `amc`, 그 밖과 None → `unknown` | 코드 확인 |
| R-03 | 후보 수 > (`--max-api-calls` − 이미 쓴 호출) | 시가총액 내림차순으로 남은 호출 수만큼만 남긴다. 가격 루프 중 예산 초과 예외가 나면 그때까지의 결과로 계속 진행 | 코드 확인 |
| R-04 | ETA 가격 이력 | `days=250`으로 요청. stable endpoint는 현재 ET 날짜 기준 500 달력일 창을 받아 최신 250개로 자르고, v3 fallback은 `timeseries=250`. `--as-of`는 가격 창에 전달되지 않는다. 결과가 None이거나 50개 미만이면 종목 skip | 코드 확인 |
| R-05 | 갭 (가중 25%) | 실적일 bar를 날짜 문자열 일치로 찾는다. `bmo`면 (실적일 시가 / 전일 종가 − 1), `amc`·`unknown`이면 (다음 거래일 시가 / 실적일 종가 − 1), %로. `|gap|`을 구간표로 점수화(방향 무관). 실적일 bar 없음·전일/다음날 bar 없음·분모 0이면 `gap_pct 0.0`, 점수 0, `warning`. `unknown`이면 `timing_note` 추가 | 코드 확인 |
| R-06 | 실적 전 추세 (30%) | 실적일 종가 / 20 bar 전 종가 − 1(%)을 구간표로 점수화. 실적일 없음·20 bar 전 없음·분모 0 → 0점+warning | 코드 확인 |
| R-07 | 거래량 추세 (20%) | **실적일이 아니라 최신 bar 기준**: 최근 20개 평균 / 최근 60개 평균(데이터가 적으면 있는 만큼, 20개 창은 최소 5개, 60개 창은 최소 20개). 비율을 구간표로 점수화. 실적일 bar가 가격 데이터에 없으면 창과 무관하게 0점+warning. 60개 평균 0 → 0점 | 코드 확인 |
| R-08 | MA200·MA50 위치 (15%·10%) | 최신 종가 vs 최신 200(50)개 종가 단순평균의 거리(%)를 구간표로 점수화. bar 수 < 200(50) 또는 평균 0 → 0점+warning. 가중치 재배분은 없다 | 코드 확인 |
| R-09 | 컴포넌트 값 검증 | ETA 계산기는 bar 필드의 None·NaN·문자열을 검사하지 않는다(키가 없으면 예외, None 산술은 예외). 0은 분모일 때만 특별 처리 | 코드 확인(검사 코드 부재), 예외 전파 경로는 추론 |
| R-10 | ETA 합산·등급 | composite = Σ(점수×가중치)를 소수 1자리 반올림. 등급은 85/70/55/0 하한을 위에서부터 처음 만족하는 것. 실패 컴포넌트는 0점으로 들어가 분모를 줄이지 않는다(예: 이력 200개 미만이면 최대 85). `weakest_component`·`strongest_component`는 원 점수 min/max(동점이면 dict 순서상 앞)이며 내부 결과에만 있고 JSON `results[]`에는 나가지 않는다 | 코드 확인 |
| R-11 | `--apply-entry-filter` | 최신 종가 < 30 달러 제외, 그리고 `|gap_pct| ≥ 10`이면서 composite ≥ 85 제외. 켜면 `summary`·`total_screened`도 필터 후 집합 기준 | 코드 확인 |
| R-12 | ETA 정렬·출력 | composite 내림차순, 상위 `--top`만 `results`. JSON 필드는 1.3 표. `current_price`는 최신 종가(실적일 아님) | 코드 확인 |
| R-13 | PEAD Mode A 후보 | 창은 `datetime.now()`(로컬 시계, ET 변환 없음) 기준. 캘린더 실패(비리스트) → `calendar_fetch_failed`, 빈 리스트 → `no_earnings_rows`, 예산 초과 → `calendar_budget_exhausted`/`profiles_budget_exhausted`. 후보 심볼은 symbol이 있는 dict 행의 **set**에서 뽑으므로 순서가 프로세스마다 달라진다(문자열 hash 무작위화). 0건 사유: symbol 있는 행이 하나도 없으면 `no_earnings_rows`, profile 응답이 비었으면 예산 잔량 0 또는 rate limit이면 `profiles_budget_exhausted` 아니면 `no_profiles_returned`, 후보 0개인데 어느 profile에서도 `marketCap`/`mktCap`을 읽지 못했으면 `profiles_missing_required_field:marketCap`, 아니면 `all_below_market_cap_floor`. 심볼별 캘린더 행은 **마지막 행**이 이긴다(dict 덮어쓰기). 시가총액(`marketCap` 우선, 없으면 `mktCap`) < 하한이면 제외. `time`은 정확히 `bmo`/`Before Market Open` → bmo, `amc`/`After Market Close` → amc, 나머지 → unknown(대소문자 구분). 거래소 필터는 없다 | 코드 확인 |
| R-14 | PEAD Mode B 입력 검증 | `schema_version != "1.0"` 또는 `results`가 리스트가 아니면 ValueError(처리되지 않아 비정상 종료). 레코드별로 `symbol`(비어 있지 않은 문자열), `earnings_date`(길이 10 문자열), `earnings_timing`(bmo/amc/unknown), `gap_pct`(int/float), `grade`(A~D)가 없거나 틀리면 경고 후 그 레코드만 skip, 전부 틀리면 ValueError. 등급 순위 A<B<C<D에서 `--min-grade` 이하(같거나 좋은 것)만 후보. 0개면 `no_input_candidates`(exit 0). 입력의 `composite_score`·`components`는 쓰지 않는다 | 코드 확인 |
| R-15 | PEAD 예산 | 후보 수 > 남은 호출이면 **리스트 앞에서부터** 남긴다(정렬 없음). Mode A 리스트 순서는 R-13의 set 순서라 어떤 종목이 잘려 나갈지 비결정적이다. 가격 루프 중 예산 초과면 중단하고 모은 결과로 리포트 | 코드 확인 |
| R-16 | PEAD 갭 | Mode A: ETA와 같은 bmo/amc 식을 일봉 90개로 계산(사용 bar는 R-25 검증). 실적일 bar 없음·인접 bar 없음 → 0.0. `|gap| < --min-gap`이면 버린다 — 갭다운도 절대값으로 통과한다. Mode B: 입력 `gap_pct`를 재계산하지 않고 쓰며 `--min-gap`은 적용하지 않는다 | 코드 확인 |
| R-17 | 주봉 변환 | 일봉을 날짜 오름차순 정렬 후 ISO 주(월요일 시작)로 묶는다. 실적 주에서는 실적일 이전 일을 버린다. 주봉 open=첫날 시가, high=max, low=min, close=마지막날 종가, volume=합. 최신 주의 마지막 bar가 금요일 이전이면 `partial_week`, 실적 주가 5일 미만이어도 partial. 실적 주보다 이전 주는 필드 결측을 허용(None 집계), 실적 주와 이후 주는 결측이면 `PriceBarGap` | 코드 확인 |
| R-18 | 단계 판정 | 실적 주의 인덱스(최신=0)를 `weeks_since_earnings`로 쓴다(없으면 최신 주 월요일 − 실적일 일수 // 7, 하한 0). `weeks_since_earnings > --watch-weeks` → EXPIRED. 인덱스 0부터 실적 주 **직전**까지(실적 주 제외, 현재 partial 주 포함) 최신 쪽에서 첫 음봉을 red candle로 고른다. 주봉 `is_green`은 close ≥ open이라 close = open인 주는 음봉이 아니다. 실적 주가 주봉 데이터에 없으면 인덱스 0부터 가장 오래된 주 **직전**까지 찾는다(가장 오래된 주 제외). 없으면 MONITORING. 있으면 현재 주봉이 양봉이고 종가 > red candle high이면 BREAKOUT, 아니면 SIGNAL_READY | 코드 확인 |
| R-19 | Setup Quality (30%) | 갭 점수(10~50, 부호 있는 `gap_pct` 기준, 갭다운은 10) + 단계 점수(BREAKOUT 50, SIGNAL_READY 40(+red candle 아래꼬리 비율 > 30%면 5), MONITORING은 `weeks_since_earnings ≤ 2`면 25 아니면 15, EXPIRED 0), 상한 100 | 코드 확인 |
| R-20 | Breakout Strength (25%) | red candle이 없으면 0. 있으면 `breakout_pct = (최신 종가 − red high) / red high × 100`. ≤0이면 0. 양수면 거래량 확인(현재 주봉 거래량 > 1~4번째 이전 주 중 거래량>0인 주의 평균)과 함께 구간표로 55~100. **단계(R-18)와 독립**: 현재 주가 음봉이라 SIGNAL_READY여도 종가가 red high를 넘으면 점수가 난다 | 코드 확인 |
| R-21 | Liquidity (25%) | 최근 20 일봉: 평균 거래량, ADV20 = (거래량>0·종가>0인 날의 거래량×종가) 평균(없으면 평균거래량×현재가). 세 기준(ADV20 ≥ 2,500만 달러, 평균 거래량 ≥ 100만 주, 가격 ≥ 10 달러) 통과 수와 ADV20 크기로 15/40/70/85/100 | 코드 확인 |
| R-22 | Risk/Reward (20%) | red candle 없음, 손절(red low) ≤ 0, 손절 ≥ 현재가 → 25점. 이 경로에서도 `entry_price`는 현재가이고 `stop_price`·`target_price`·`risk_pct`·`reward_pct`·`risk_reward_ratio`만 0. 그 외 entry=현재가, stop=red low, target=entry+(entry−stop)×2.0. R:R = reward/risk = **항상 2.0** → 70점. 2.0 배수는 CLI로 바꿀 수 없다 | 코드 확인 |
| R-23 | PEAD 합산·rating | 4요소 가중합을 소수 1자리 반올림. ≥85 Strong Setup, ≥70 Good Setup, ≥55 Developing, 그 외 Weak. 빠진 요소는 없음(각 계산기가 기본값을 낸다) | 코드 확인 |
| R-24 | PEAD 정렬·출력 | (단계 우선순위, −composite) 오름차순(안정 정렬) 후 상위 `--top`. 동점은 후보 순서를 따르므로 Mode A에서는 동점 순서가 비결정적(R-13). Mode B는 `timing_*` 메타가 None | 코드 확인 |
| R-25 | PEAD 가격 결측 | 최신 종가, 갭 계산 bar, 실적 주 이후 주봉의 OHLCV, 유동성 20일 close·volume, 거래량 확인 주봉 등 **실제로 읽는 bar**(실적 주 이전 주라도 red candle 앞뒤 ±2주 거래량 비교나 breakout 거래량 확인용 최신 5주에 들어가면 읽는 bar다. 실적 주 이전 주는 R-17에서 결측이 허용되므로 여기서 `PriceBarGap`이 날 수 있다)의 필드가 비수치·bool·NaN·inf·0 이하(거래량은 0 허용)면 `PriceBarGap` → 그 종목은 점수 없이 `metadata.price_bar_gap_exclusions`에 사유와 함께 기록. 가격 응답 자체가 없거나 빈 경우는 조용히 skip(기록 없음). 일봉 5개 미만이면 결과 없음 | 코드 확인 |

- 불변식: 같은 캘린더·가격 응답이면 종목별 점수·등급·단계는 결정적이다(시계는 조회 창과 메타데이터 `generated_at`에만 쓰인다). ETA는 출력 전체가 결정적이다. PEAD Mode A는 후보 순서가 set 순서라 예산 절단(R-15) 뒤 남는 후보 집합과 (단계, 점수) 동점 순서(R-24)가 실행마다 달라질 수 있다. 두 skill 모두 가중치 합은 1.0이고 컴포넌트 점수는 구간표상 0~100이라 composite도 0~100이다.
- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-04, R-13 | pead-screener 생성 client는 API 키를 `apikey` **HTTP header**로만 보내고, earnings-trade-analyzer client 주석은 "header는 무시되어 401/403이 된다"고 적고 query param으로 보낸다. stable endpoint가 header 인증을 받는지 | PEAD가 실제로 데이터를 받는지, 받지 못하면 모든 후보가 가격 없음으로 조용히 skip되는지 | FMP 공식 문서 확인 또는 실제 키로 header만 보내는 요청 1회 |
| U-02 | R-09 | ETA bar에 `close`/`volume`이 None이거나 키가 없을 때 예외가 어디서 잡히는지 | 한 종목 결측이 전체 실행을 멈추는지 | `main()`에 `analyze_stock` 주변 try가 없음을 확인했으므로 실행 실험 또는 FMP 응답 계약(`config/provider-contracts/fmp/`)에서 필드 필수 여부 확인 |
| U-03 | R-17, R-18 | 주봉 `partial_week` 플래그가 점수·단계 판정 어디에도 쓰이지 않는다. 의도된 것인지(현재 미완성 주를 그대로 BREAKOUT 판정에 씀) | 주 중간 실행 시 단계가 주말에 바뀔 수 있음 | 원저자 의도 확인(이슈·PR 논의). SKILL.md에는 언급 없음, `scripts/tests/test_pead_screener.py:L198-L273`은 플래그 값만 검사해 코드로는 닫히지 않음 |

- 확인 한계: 설치·실행·API 호출 없이 코드만 읽었다. FMP 응답의 정렬(최신순)·필드 존재는 client 주석("verified live")에 기댄 것이라 `미확인`이다.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/earnings-trade-analyzer/scripts/scorer.py:L22-L42` `COMPONENT_WEIGHTS`, `GRADE_THRESHOLDS`, `GRADE_GUIDANCE` | ETA 가중치·등급 하한·문구 | R-10 |
| C-02 | `skills/earnings-trade-analyzer/scripts/calculators/gap_size_calculator.py:L32-L52` `_score_gap` | 갭 구간표(10/7/5/3/1%) | R-05 |
| C-03 | `skills/earnings-trade-analyzer/scripts/calculators/pre_earnings_trend_calculator.py:L30-L50` `_score_trend` | 20일 수익률 구간표 | R-06 |
| C-04 | `skills/earnings-trade-analyzer/scripts/calculators/volume_trend_calculator.py:L31-L49` `_score_volume_ratio`, `:L86-L126` 창 계산 | 거래량 비율 구간표와 최신 bar 기준 창 | R-07 |
| C-05 | `skills/earnings-trade-analyzer/scripts/calculators/ma200_calculator.py:L18-L38`, `skills/earnings-trade-analyzer/scripts/calculators/ma50_calculator.py:L17-L35` | MA 거리 구간표 | R-08 |
| C-06 | `skills/earnings-trade-analyzer/scripts/analyze_earnings_trades.py:L54-L64` `normalize_timing`, `:L238-L281` `select_candidates` | timing 정규화, 후보 필터 | R-02 |
| C-07 | `skills/earnings-trade-analyzer/scripts/analyze_earnings_trades.py:L144-L235` `classify_empty_calendar`, `explain_empty_selection`, `:L88-L141` 사유→exit code 표 | 0건 사유 분류 순서 | R-01 |
| C-08 | `skills/earnings-trade-analyzer/scripts/analyze_earnings_trades.py:L319-L341` `apply_entry_filter` | entry filter 두 규칙 | R-11 |
| C-09 | `skills/earnings-trade-analyzer/scripts/fmp_client.py:L167` `US_EXCHANGES` | 미국 거래소 목록 | R-02 |
| C-10 | `skills/pead-screener/scripts/scorer.py:L21-L26`, `:L96-L121` `_get_rating` | PEAD 가중치·rating 구간 | R-23 |
| C-11 | `skills/pead-screener/scripts/screen_pead.py:L242-L287` `calculate_setup_quality` | Setup Quality 점수표 | R-19 |
| C-12 | `skills/pead-screener/scripts/calculators/weekly_candle_calculator.py:L30-L169` `daily_to_weekly`, `:L172-L320` `find_red_candle`, `analyze_weekly_pattern` | 주봉 집계, red candle 탐색 범위, 단계 판정 | R-17, R-18 |
| C-13 | `skills/pead-screener/scripts/calculators/breakout_calculator.py:L19-L109` | breakout 점수·거래량 확인 | R-20 |
| C-14 | `skills/pead-screener/scripts/calculators/liquidity_calculator.py:L49-L96` | 유동성 3기준·점수 | R-21 |
| C-15 | `skills/pead-screener/scripts/calculators/risk_reward_calculator.py:L44-L89` | 손절·목표·R:R 점수 | R-22 |
| C-16 | `skills/pead-screener/scripts/screen_pead.py:L164-L239` `validate_input_json`, `:L838-L887` `_get_candidates_mode_b` | Mode B 검증·등급 필터 | R-14 |
| C-17 | `skills/pead-screener/scripts/_price_bars.py:L24-L41` `read_price`, `skills/pead-screener/scripts/price_bar_utils.py:L10-L21` | 유효 가격 판정(결측을 0으로 바꾸지 않음) | R-25 |

### 1.6 수락 사례

출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-05, R-10 | ETA, `amc` 종목, 실적일 종가 100, 다음날 시가 108, 다른 4요소 계산 가능 | `gap_pct` 8.0, 갭 점수는 7% 구간 값, composite = 가중합(소수 1자리) |
| T-02 | R-05 | ETA, 실적일이 가격 데이터에 없음 | 갭·추세·거래량 세 컴포넌트가 0점+warning, MA 두 개만 점수, composite ≤ 25 |
| T-03 | R-08, R-10 | ETA, 일봉 120개, 나머지 정상 | MA200 0점+warning, composite 최대 85(분모 재조정 없음) |
| T-04 | R-11 | `--apply-entry-filter`, 종목 X: 종가 25 달러 / 종목 Y: gap 12%, composite 88 | 둘 다 결과·summary에서 빠진다 |
| T-05 | R-14 | Mode B, `schema_version: "1.1"` | ValueError로 종료, 리포트 없음 |
| T-06 | R-14 | Mode B, 레코드 3개 중 하나 `earnings_timing: ""` | 그 레코드만 경고 후 skip, 나머지로 진행 |
| T-07 | R-18 | 실적 주 다음 주 음봉, 그 사이 주(현재 주 포함)는 모두 양봉, 현재 종가 > 음봉 high, 실적 후 3주 | stage BREAKOUT(`weeks_since_earnings` ≤ `--watch-weeks`), Setup 단계 점수 50 |
| T-08 | R-18, R-20 | 이전 음봉 high 50, 현재 주 음봉(open 53, close 51) | stage SIGNAL_READY(현재 주가 첫 음봉으로 선택되어 red high = 현재 주 high), breakout 0 |
| T-09 | R-22 | red candle 존재, stop < 현재가 | `risk_reward_ratio` 2.0, R:R 점수 70 |
| T-10 | R-25 | Mode A, 실적 다음 주 한 일봉의 `low`가 null | 그 종목은 결과에 없고 `metadata.price_bar_gap_exclusions`에 symbol·사유 |
| T-11 | R-18 | 실적 주 인덱스 6, `--watch-weeks 5` | stage EXPIRED, red candle·breakout·R:R 기본값(0/0/25) |

## 2부. 근거

### 2.1 요구사항별 근거

| R-ID / T-ID | 근거 (repo@9d83e78 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | C-07, `skills/earnings-trade-analyzer/scripts/analyze_earnings_trades.py:L444-L448`(캘린더 예산 예외), `:L450-L467`, `:L487-L510`, `skills/earnings-trade-analyzer/scripts/_market_calendar.py:L303-L321` `count_sessions` | 본문 읽음 |
| R-02 | C-06, C-09, `skills/earnings-trade-analyzer/scripts/fmp_client.py:L460-L551` `get_earnings_calendar`(하루 단위 루프, (symbol,date) dedupe, 4000행 경고), `:L553-L584` `get_company_profiles` | 본문 읽음. 캘린더 행 순서가 날짜 오름차순이라는 것은 루프 구조에서 확인, 하루 안 행 순서는 제공자 순서(미확인) |
| R-03 | `skills/earnings-trade-analyzer/scripts/analyze_earnings_trades.py:L514-L531`, `:L550-L558` | 본문 읽음 |
| R-04 | `skills/earnings-trade-analyzer/scripts/analyze_earnings_trades.py:L551`, `:L560-L565`, `skills/earnings-trade-analyzer/scripts/fmp_client.py:L81-L105` `_stable_hist_url`, `:L108-L151` `_normalize_eod_flat_list`, `:L586-L605` | `--as-of`가 `_resolve_as_of`(`:L67-L81`) → 캘린더 창(`:L436-L440`)에만 쓰이고 `get_historical_prices` 인자에 없음을 확인 |
| R-05 | C-02, `skills/earnings-trade-analyzer/scripts/calculators/gap_size_calculator.py:L55-L159` | 본문 읽음 |
| R-06 | C-03, `skills/earnings-trade-analyzer/scripts/calculators/pre_earnings_trend_calculator.py:L68-L110` | 본문 읽음 |
| R-07 | C-04, `skills/earnings-trade-analyzer/scripts/calculators/volume_trend_calculator.py:L68-L135` | 본문 주석(`:L79-L85`)이 이전 버전은 실적일부터 과거 창을 썼다고 적음. **docstring(`:L5-L8`, `:L54`)은 "around earnings date"라고 쓰지만 본문은 최신 bar 기준** |
| R-08 | C-05, `skills/earnings-trade-analyzer/scripts/calculators/ma200_calculator.py:L57-L91`, `skills/earnings-trade-analyzer/scripts/calculators/ma50_calculator.py:L53-L87` | 본문 읽음 |
| R-09 | `skills/earnings-trade-analyzer/scripts/analyze_earnings_trades.py:L541-L613`(try는 예산 예외만), 각 계산기 본문 | 부재 주장: 5개 계산기와 `analyze_stock`에서 `None`/`isfinite`/`read_price` 검사 grep 결과 없음(범위: `skills/earnings-trade-analyzer/scripts/` 비테스트 .py). 예외 종료는 추론 → U-02 |
| R-10 | C-01, `skills/earnings-trade-analyzer/scripts/scorer.py:L74-L121`, `skills/earnings-trade-analyzer/scripts/analyze_earnings_trades.py:L284-L316`, `skills/earnings-trade-analyzer/scripts/report_generator.py:L87-L108`(JSON `results[]` 필드 목록에 weakest/strongest 없음) | 본문 읽음 |
| R-11 | C-08, `skills/earnings-trade-analyzer/scripts/analyze_earnings_trades.py:L618-L622` | docstring이 517건 백테스트 근거를 적지만 `entry_filter.py`는 이 SHA의 scripts에 없음(`ls` 확인) → 근거 수치는 미확인 |
| R-12 | `skills/earnings-trade-analyzer/scripts/analyze_earnings_trades.py:L582-L629`, `skills/earnings-trade-analyzer/scripts/report_generator.py:L87-L108`; 소비처 `skills/stockbee-episodic-pivot-analyzer/scripts/analyze_ep.py:L386-L387` | 본문 읽음 |
| R-13 | `skills/pead-screener/scripts/screen_pead.py:L735-L835` `_get_candidates_mode_a`(set 순서 `:L764-L766`, 0건 사유 `:L767-L783`, `:L831-L835`), `:L646-L679` `profile_market_cap` | 본문 읽음. 거래소 필터 부재는 함수 본문 전체를 읽고 확인 |
| R-14 | C-16 | 본문 읽음. `main()`(`:L434-L437`)에 ValueError 처리가 없음 |
| R-15 | `skills/pead-screener/scripts/screen_pead.py:L456-L468`(절단 `:L464`), `:L499-L503` | 본문 읽음. set 순서 비결정성은 Python 문자열 hash 무작위화(PYTHONHASHSEED)에서 추론 |
| R-16 | `skills/pead-screener/scripts/screen_pead.py:L49-L93` `calculate_price_gap`, `:L512-L526` | 본문 읽음 |
| R-17 | C-12 `daily_to_weekly` | 본문 읽음 |
| R-18 | C-12 `find_red_candle`(`weekly_candle_calculator.py:L195-L200`), `is_green`(`:L149-L153`), `analyze_weekly_pattern`(`:L275-L318`) | **docstring(`weekly_candle_calculator.py:L193-L194`)은 "현재(partial) 주 다음 캔들부터" 찾는다고 쓰지만 본문은 `start_idx = 0`으로 현재 주부터 찾는다** |
| R-19 | C-11 | 본문 읽음 |
| R-20 | C-13, `skills/pead-screener/scripts/screen_pead.py:L339-L348` | 단계와 독립이라는 점은 `analyze_stock`이 `pattern["stage"]`를 breakout 계산에 넘기지 않는 것으로 확인 |
| R-21 | C-14 | 본문 읽음 |
| R-22 | C-15(`risk_reward_calculator.py:L44-L59` 기본값 `entry_price: current_price`), `skills/pead-screener/scripts/screen_pead.py:L354-L365`(red candle 없음 경로도 `entry_price: current_price`) | `calculate_risk_reward(current_price, red_candle)` 호출에 배수 인자가 없어 기본 2.0. reward = risk×2.0이므로 R:R = 2.0. **docstring의 100/85/50 구간은 기본 경로에서 도달 불가** |
| R-23 | C-10, `skills/pead-screener/scripts/scorer.py:L36-L93` | 본문 읽음 |
| R-24 | `skills/pead-screener/scripts/screen_pead.py:L586-L592`, `:L477-L484`, 후보 순서는 R-13·R-15 근거; 소비처 `scripts/workflow_replay_pkg/steps_earnings.py:L196` | 본문 읽음 |
| R-25 | C-17, `skills/pead-screener/scripts/screen_pead.py:L505-L541`, `:L314-L325`, `skills/pead-screener/scripts/calculators/liquidity_calculator.py:L53-L54`, `skills/pead-screener/scripts/calculators/breakout_calculator.py:L96`(`weekly_candles[:5]` 거래량 검사), `skills/pead-screener/scripts/calculators/weekly_candle_calculator.py:L210-L214`(red candle ±2주 거래량 검사) | 본문 읽음 |
| U-01 | `skills/pead-screener/scripts/fmp_client.py:L176`, `skills/earnings-trade-analyzer/scripts/fmp_client.py:L247-L250`, `scripts/fmp_client/registry.py:L48` `query_auth` | 생성기가 skill별로 header/query 인증을 고르는 설계. 외부 동작은 미확인 |

**docstring·문서와 본문 차이**
- `volume_trend_calculator.py`: docstring "volume ratio around the earnings date" ↔ 본문은 최신 20/60 bar(R-07).
- `weekly_candle_calculator.py` `find_red_candle`: docstring "current (partial) week 다음부터" ↔ 본문은 인덱스 0(현재 주) 포함(R-18).
- `risk_reward_calculator.py`: docstring 구간표(3.0/2.5/2.0/1.5)는 본문과 같지만, 호출 경로상 R:R이 2.0으로 고정이라 70 또는 25만 나온다(R-22).
- `screen_pead.py` 모듈 docstring "post-earnings gap-up stocks" ↔ Mode A 필터는 `abs(gap_pct)`라 갭다운도 통과(R-16).
- `scorer.py`(PEAD) 문구 "full position size" 등은 guidance 문자열일 뿐 사이징 코드는 없다.

### 2.2 코드 읽는 순서

ETA: `analyze_earnings_trades.py` `main()` → `select_candidates` → `analyze_stock` → `calculators/*` → `scorer.py`. PEAD: `screen_pead.py` `main()` → `_get_candidates_mode_a/b` → `analyze_stock` → `weekly_candle_calculator.py` → 나머지 계산기 → `scorer.py`.

### 2.4 검토 기록

- 방식: 독립 검토(검토자 서브에이전트) + 작성 세션 반영. 지적 항목은 작성 세션이 원본 줄을 다시 열어 확인한 뒤 반영했다.
- 대조한 R-ID: R-01~R-25 전체, T-01~T-09·T-11 손계산.
  - 일치: R-02~R-09, R-11, R-12, R-14, R-16, R-17, R-19~R-21, R-23
  - 불일치→수정: R-15·R-24·불변식(Mode A 후보가 set 순서라 예산 절단 결과와 동점 순서가 비결정적), R-22(실패 경로에서도 `entry_price`는 현재가)
  - 누락→보강: R-01(캘린더 예산 예외 exit 1, 사유 코드 없음), R-10(weakest/strongest는 JSON 미출력), R-13(Mode A 0건 사유 코드 세분), R-18(`is_green`은 close ≥ open, 실적 주 미포함 시 가장 오래된 주 제외), R-25(실적 주 이전 주 거래량이 red candle ±2주·breakout 최신 5주에 걸리면 `PriceBarGap`), T-07(사이 주 양봉 조건)
  - 판단 불가: U-01(FMP header 인증, 외부 확인 필요)
- 대조하지 않은 R-ID: 없음(T-10은 손계산 대상에서 빠짐)
- 재구현: 미수행
- 상태 판단: 남은 U-01·U-02는 FMP 실제 동작, U-03은 원저자 의도라 코드로 닫을 수 없어 `ready`.
