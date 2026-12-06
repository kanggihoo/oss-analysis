---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
sources:
  - skills/canslim-screener/scripts/screen_canslim.py
  - skills/canslim-screener/scripts/scorer.py
  - skills/canslim-screener/scripts/calculators/earnings_calculator.py
  - skills/canslim-screener/scripts/calculators/growth_calculator.py
  - skills/canslim-screener/scripts/calculators/new_highs_calculator.py
  - skills/canslim-screener/scripts/calculators/supply_demand_calculator.py
  - skills/canslim-screener/scripts/calculators/leadership_calculator.py
  - skills/canslim-screener/scripts/calculators/institutional_calculator.py
  - skills/canslim-screener/scripts/calculators/market_calculator.py
  - skills/canslim-screener/scripts/finviz_stock_client.py
  - skills/canslim-screener/scripts/fmp_client.py
  - skills/canslim-screener/scripts/_price_bars.py
  - skills/canslim-screener/scripts/report_generator.py
  - skills/trader-memory-core/scripts/thesis_ingest.py
  - skills/stanley-druckenmiller-investment/scripts/report_loader.py
  - skills/vcp-screener/scripts/screen_vcp.py
depends: []
status: ready
---

# CANSLIM 종목 점수 (C·A·N·S·L·I·M 7개 컴포넌트)

> 종목 목록을 받아 FMP 재무제표·시세·일봉·기관 보유와 FINVIZ 기관 보유율을 모으고, 시장 방향(M)을 한 번 계산한 뒤 종목마다 7개 컴포넌트 점수(0~100)를 O'Neil 가중치로 합쳐 `composite_score`·등급과 최소 기준 판정(buy/watchlist/avoid)을 JSON으로 낸다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. **유니버스**: `--universe`가 있으면 그 목록, 없으면 하드코딩한 대형주 40개. 앞에서 `--max-candidates`개(기본 40)만 쓴다. 사전 필터·중복 제거는 없다(R-01).
2. **M 한 번 계산**: ^GSPC·^VIX 시세와 ^GSPC 365봉으로 50-EMA 대비 위치와 VIX를 점수화한다. ^GSPC 시세 가격을 못 얻으면 실행 전체를 종료한다(R-08).
3. **L 벤치마크 준비**: `--rs-benchmark`(기본 ^GSPC)의 365봉. ^GSPC면 M용 이력을 재사용, `--disable-rs`면 받지 않는다(R-07).
4. **종목별 계산**(순차): 프로필 → 시세 → C(분기 손익 8개) → A(연간 손익 5개) → N(시세) → S(90봉) → L(365봉) → I(13F 요약 + FINVIZ 폴백) → 합성·최소 기준. 프로필·시세가 없거나 예외가 나면 그 종목을 결과에서 뺀다. L이 읽는 종가에 결측이 있어도 뺀다(R-02, R-07, R-11).
5. **합성**: 7개 점수 × (15/20/15/15/20/10/5%) 합, 소수 1자리. 등급 구간 90/80/70/60/50/40. 최소 기준은 M=0, L<40, 실패 개수 순으로 판정(R-09, R-10).
6. **출력**: 합성 점수 내림차순 정렬 후 상위 `--top`(기본 20)개를 `results`로, 시장 상태·제외 목록을 `metadata`로 JSON에 쓴다(R-12).

### 1.2 범위·통합 지점 [필수]
- 제공: 데이터 수집 계약, 7개 컴포넌트 점수 규칙, 가중 합성·등급, 최소 기준 판정, 다운스트림이 읽는 JSON 필드.
- 제외: markdown 리포트, 콘솔 출력, `check_institutional_endpoint.py`(엔드포인트 진단), Phase 1·2 합성 함수(`calculate_composite_score`, `calculate_composite_score_phase2`와 그 최소 기준 함수, `compare_to_full_canslim`)는 `screen_canslim.py`가 부르지 않아 뺐다. `detect_earnings_acceleration`, `check_consistency`, `calculate_sector_relative_strength`도 같은 이유로 뺐다. 테스트·패키징.
- 외부 의존·선행 계약: FMP API 키(`--api-key` 또는 `FMP_API_KEY`). FINVIZ 종목 페이지 HTML(키 없음, `requests`+`beautifulsoup4`+`lxml`. import 실패 시 폴백만 꺼진다). 일봉 결측 판정은 S2 `_price_bars.py`(vcp-screener와 같은 생성 파일)를 L에서만 쓴다. 선행 스펙 없음.
- 소유 상태·부작용: FMP client 메모리 캐시(실행 동안), FINVIZ client는 종목마다 새로 만들어 캐시가 공유되지 않는다. `--output-dir`(기본 `reports/`)에 `canslim_screener_<YYYY-MM-DD_HHMMSS>.json`·`.md`를 쓴다.

### 1.3 인터페이스와 데이터 의미 [필수]

**입력 데이터**

| 컴포넌트 | 제공자·endpoint | 쓰는 필드 | 기간·최소 관측 | 결측 처리 |
|---|---|---|---|---|
| 공통 프로필 | FMP `/stable/profile?symbol=` → v3 `/api/v3/profile/{sym}` | `companyName`, `sector`, `mktCap`(stable의 `marketCap`을 복사), `sharesOutstanding`, `price` | — | 없으면 종목 제외 |
| 공통 시세 / N | FMP `/stable/quote` → v3 `/api/v3/quote/{sym}` | `price`, `yearHigh`, `yearLow`, `volume`, `avgVolume` | 1건 | 시세 없으면 종목 제외. N은 `price`·`yearHigh` falsy면 0 |
| C | FMP `/stable/income-statement?period=quarter&limit=8` → v3 | `eps` → `epsdiluted` → `netIncomePerShare`(첫 유한 숫자, 0.0 유지), `revenue`, `date` | 8분기 요청, 최소 5분기(0번 vs 4번) | 응답 없음·5분기 미만·EPS/매출 결측·전년 매출 0 → 0 |
| A | 같은 endpoint `period=annual&limit=5` | `eps` or `epsdiluted`(falsy면 다음), `revenue` | 5년 요청, 앞 4년 사용(3년 CAGR) | 응답 없음·4년 미만 → **50**. 4년 중 EPS 결측 또는 ≤0 → 0. 매출 falsy → 0으로 대체. EPS가 숫자 아닌 문자열이면 TypeError로 종목 제외(R-02) |
| S | FMP 일봉 `days=90`(stable: from=오늘(뉴욕)−180일, 앞 90행) | `close`, `volume` | 앞 60봉, 상승일·하락일 각 10일 이상 | 응답 없음·60봉 미만·분류일 부족 → 0. 개별 봉의 `close`/`volume`이 None이면 그 봉만 건너뛴다(다음 비교는 그 이전 유효 종가와) |
| L | FMP 일봉 `days=365`(종목·벤치마크) | `date`, `close`(`adjClose` 대체 없음) | 63/126/252봉 기간, 50봉 미만이면 0 | 기간 끝점 종가가 비정상이면 **종목 제외**. 벤치마크 없음 → 절대 수익률 + 20% 감점 |
| I | FMP `/stable/institutional-ownership/symbol-positions-summary`(year, quarter: 가장 최근 완료 분기부터 4개까지 뒤로) + `extract-analytics/holder`(page 0) → v3 `/api/v3/institutional-holder/{sym}` → FINVIZ `https://finviz.com/quote.ashx?t=<sym>`의 "Inst Own" | `investorsHolding`, `ownershipPercent`, `investorName`, `sharesNumber` / v3 목록 / "60.50%" 문자열 | 13F 분기 | R-06 |
| M | FMP 시세 ^GSPC·^VIX, ^GSPC 일봉 `days=365` | `price`, `close` | EMA에 종가 50개 이상 | R-08 |

**점수에 영향을 주는 CLI 옵션**

| 옵션 | 기본값 | 영향 |
|---|---|---|
| `--universe` | 없음(내장 40개) | 대상 목록 |
| `--max-candidates` | 40 | 목록 앞에서 자르는 개수. 검증 없음 |
| `--rs-benchmark` | `^GSPC` | L의 비교 대상만 바꾼다. M은 항상 ^GSPC |
| `--disable-rs` | off | L을 받지 않고 L=50 고정(`rs_rating` "Skipped") |
| `--top` | 20 | `results` 개수 |

**출력 필드**(`results[]` 원소)

| 필드 | 타입·범위 | 의미 |
|---|---|---|
| `composite_score` | float 0~100, 소수 1자리, 높을수록 좋음 | R-09 |
| `rating` | `Exceptional+` / `Exceptional` / `Strong` / `Above Average` / `Average` / `Below Average` / `Weak` | 90/80/70/60/50/40 하한 |
| `rating_description`, `guidance` | string | 등급별 고정 문구(포지션 비중 % 문구 포함) |
| `weakest_component`, `weakest_score` | "C"…"M", 0~100 | 최솟값(동점이면 C,A,N,S,L,I,M 순 앞) |
| `c_component` … `m_component` | object | 각 계산기 결과. 모두 `score` 0~100. 주요 근거: C `latest_qtr_eps_growth`·`latest_qtr_revenue_growth`, A `eps_cagr_3yr`·`revenue_cagr_3yr`·`stability`, N `distance_from_high_pct`·`breakout_detected`, S `up_down_ratio`, L `weighted_relative_performance`·`rs_rank_estimate`·`rs_rating`·`rs_benchmark`, I `num_holders`·`ownership_pct`·`superinvestor_present`·`data_source`, M `trend`·`distance_from_ema_pct`·`vix_level`·`warning` |
| `threshold_check` | {`passes_all` bool, `failed_components` list, `recommendation` `buy`/`watchlist`/`avoid`, `reason`} | R-10 |
| `symbol`, `company_name`, `sector`, `price`, `market_cap` | — | 식별·시세 |

`metadata`: `schema_version` "3.1", `components_included`, `candidates_analyzed`, `universe_size`, `screening_options`{`rs_benchmark`, `rs_disabled`}, `market_condition`{`trend`, `M_score`, `warning`, `error`}, `rs_price_gap_exclusions`(있을 때). 최상위는 `metadata`, `results`, `summary`.

### 1.4 행동 규칙과 남은 질문 [필수]

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 유니버스 | 입력 목록을 그대로(대소문자·중복 정리 없음) 앞 `--max-candidates`개만 쓴다. 시세 기반 사전 필터·순위 축소는 없다. 내장 목록에 `BRK.B` 표기가 있다 | 코드 확인 |
| R-02 | 종목 단위 실패 | 프로필 없음 → 제외. 시세 없음 → 제외. 처리 중 어떤 예외든 → 제외(stderr에 메시지). 제외된 종목은 `metadata`에 남지 않는다(L 결측 제외만 `rs_price_gap_exclusions`에 남음) | 코드 확인 |
| R-03 | C 점수 | 0번 분기와 4번 분기(전년 동분기) 비교. 매출 증가율 = (최근−전년)/전년×100. EPS 증가율: 전년 0 → 최근>0이면 999.9, 0이면 0, 음수면 계산 불가 / 전년<0이고 최근≤0 → 계산 불가 / 그 외 (최근−전년)/|전년|×100. 계산 불가면 0. 점수표 C-03(EPS·매출 동시 조건) | 코드 확인 |
| R-04 | A 점수 | 앞 4개 연간 EPS를 시간순으로 놓고 CAGR = (끝/처음)^(1/3)−1. 매출 CAGR은 처음 매출 >0일 때만, 아니면 0. 안정성 = 연도별 EPS가 감소 없음(같음 허용). 점수표 C-04: 구간 기본점 → 매출 CAGR < 0.5×EPS CAGR이면 ×0.8(int) → 안정이면 +10 → 100 상한. 기본점이 0이어도 안정 가산 10이 붙는다. 4년 중 EPS가 숫자가 아닌 truthy 값(예: 문자열 `"1.2"`)이면 `eps <= 0` 비교에서 TypeError가 나 R-02 경로로 종목이 제외된다 | 코드 확인 |
| R-05 | N·S 점수 | N: 거리 = (price/yearHigh−1)×100. 돌파 = `volume`·`avgVolume`이 모두 있고 price ≥ yearHigh×0.995, volume > avgVolume×1.4. 구간 C-05. S: 앞 60봉을 시간순으로 훑어 전일 대비 상승일·하락일 거래량을 모아(보합 무시) 평균 비율을 구한다. 하락일 평균이 0이면 비율 5.0. 구간 C-06 | 코드 확인 |
| R-06 | I 점수 | 보유 정보 형태: stable 요약이면 {`num_holders`=investorsHolding, `ownership_pct`=ownershipPercent, `top_holders`=page 0 이름}, v3면 {`num_holders`=목록 길이, `ownership_pct`=None, `top_holders`=앞 10개}. 보유율이 없으면 (`top_holders` 주식 합 / 발행주식수(`sharesOutstanding`, 없으면 mktCap/price))로 계산하되 주식 합이 0이면 계산하지 않는다. 그래도 없으면 FINVIZ "Inst Own"(실패 시 None). FMP 보유 입력이 아예 없고(None/빈 목록) 보유율도 없으면 0. FMP 보유 입력이 있는데 보유율이 없으면 보유자 수 구간표(최대 70, superinvestor +15)를 쓴다. 이때 보유자 수가 0이거나 None(→0)이어도 구간표 최하 10점(superinvestor면 25)이 나온다. 보유율이 있으면 C-07 구간표 + superinvestor +10(100 상한). superinvestor는 `top_holders` 이름에 목록 10개 문자열이 대문자 부분 일치하면 참 | 코드 확인 |
| R-07 | L 점수 | 50봉 미만 → 0. 먼저 종목의 "전체 창 처음·끝" 종가와 63/126/252봉 기간 처음·끝 종가(행 수가 그 기간 이상일 때)를 검사한다. 벤치마크는 리스트가 비어 있지 않으면 길이와 무관하게 같은 기간 끝점을 검사하고, "전체 창 처음·끝"만 50봉 이상일 때 검사한다. 하나라도 비정상이면 `data_gaps`를 달아 반환하고, 스크리너는 그 종목을 **제외**하고 `rs_price_gap_exclusions`에 남긴다. 벤치마크 끝점이 결측이면 모든 종목이 같은 이유로 제외되어 성공 종목이 0개가 되고 R-12에 따라 종료 코드 1로 끝난다(`--disable-rs`면 해당 없음). 날짜 문자열로 오름차순 정렬 후 기간 수익률 = (마지막 종가/창 첫 종가 −1)×100(창 = 마지막 `days`봉). 가중 40/30/30을 있는 기간끼리 재정규화. 점수 입력 우선순위: ① 기간 가중 상대 수익률(벤치마크 있는 기간만) ② 기간 가중 절대 수익률(감점) ③ 전체 창 상대 수익률 ④ 전체 창 절대 수익률(감점). 구간표 C-08. 감점 = 점수 int(×0.8), rank int(×0.9). `--disable-rs`면 50 고정 | 코드 확인 |
| R-08 | M 점수 | ^GSPC 시세가 없으면 종료 코드 1. 시세 `price`가 falsy면 `sp500_price` 키가 없어 종료 코드 1(fail-closed). 일봉이 50봉 미만이거나 falsy가 아닌 종가가 50개 미만이면 M=50, `trend` "unknown", `error` 설정(실행은 계속). EMA(50)는 가장 오래된 50개 SMA로 시작해 k=2/51로 최신까지 갱신. 거리 = (시세 price/EMA −1)×100 → ≥2 strong_uptrend(90), ≥0 uptrend(70), ≥−2 choppy(40), ≥−5 downtrend(20), 그 아래 bear_market(0). VIX가 있으면 <15 → +10, >30 → 0으로 덮어씀. 0~100으로 자른다. VIX 보정은 추세 구간과 무관하게 붙어 bear_market(0)이어도 VIX<15면 M=10이 되고, 이때 `warning`이 없으며 R-10의 M==0 avoid도 적용되지 않는다. VIX가 None·0이면 보정 없음. M=0이면 `warning` 문구 | 코드 확인 |
| R-09 | 합성·등급 | 합성 = 0.15C+0.20A+0.15N+0.15S+0.20L+0.10I+0.05M, `round(…,1)`. 빠진 컴포넌트를 재정규화하지 않는다(실패한 컴포넌트는 0, A 데이터 부족은 50, M 추세 불명은 50, L 비활성은 50이 그대로 들어간다). 등급 하한 90/80/70/60/50/40 | 코드 확인 |
| R-10 | 최소 기준 | 기준: C≥60, A≥50, N≥40, S≥40, L≥50, I≥40, M≥40. 순서: M==0 → avoid(실패 목록은 ["M"]) / L<40 → avoid / 실패 0개 → buy / 1개 → watchlist / 2개 이상 → avoid. 합성 점수·등급은 바꾸지 않는다 | 코드 확인 |
| R-11 | API 실패 | 요청 간 0.3초. 429 → 60초 대기 후 1회 재시도, 다시 429면 `rate_limit_reached`가 켜져 이후 모든 요청이 None(남은 종목은 프로필 없음으로 제외된다). 다른 HTTP 오류·예외는 None. 시세·일봉은 stable → v3 폴백과 연속 3회 실패 시 엔드포인트 차단, 재무·프로필은 stable 실패 시 v3 한 번 | 코드 확인 |
| R-12 | 정렬·출력 | 성공 종목을 합성 점수 내림차순 정렬(안정 정렬). 성공 종목이 0개이고 L 결측 제외가 있으면 종료 코드 1. 상위 `--top`개만 JSON `results`에 쓴다. `summary`도 상위 N개 기준이다 | 코드 확인 |
| R-13 | 다운스트림 계약 | `trader-memory-core` `ingest_canslim`은 결과 원소의 `symbol`(필수), `rating`, `composite_score`와 원소 전체를 `raw_provenance`로 읽는다. `stanley-druckenmiller-investment`는 `results[].composite_score`(상위 5개 평균, ≥90·80~90 개수)와 `metadata.market_condition.M_score`·`trend`를 읽는다 | 코드 확인 |
| R-14 | 실제 데이터에서의 점수 분포 | stable 시세에 `avgVolume`이 없으면 N의 돌파가 항상 거짓이라 N은 60/40/20만 나온다. stable `investorsHolding`이 대형주에서 수천 단위면 I의 보유자 수 50~100 "sweet spot"에 들지 않는다. 보유자 150명 초과·보유율 있음이면 기본점은 보유율 <10% 또는 >90% → 20, <20% 또는 >80% → 40, 그 외 50이고 superinvestor면 +10이라, 대형주는 대개 50, superinvestor면 60이다 | 추론 |

- 불변식: `composite_score`는 7개 점수와 고정 가중치만으로 정해진다(종목 간 상호작용 없음, VCP와 달리 유니버스 순위 보정 없음). `threshold_check`는 점수를 바꾸지 않는다.
- 미결정: 없음.
- 확인 한계:
  - 실행하지 않았다. FMP·FINVIZ 응답의 실제 형태(필드 존재, `investorsHolding` 크기, FINVIZ HTML 구조 `snapshot-table2`)는 확인하지 않았다(미확인). R-14의 근거는 vcp-screener 주석 `skills/vcp-screener/scripts/screen_vcp.py:326-328`("/stable quote dropped the v3-only avgVolume")이며 FMP 문서로 확인하지 않았다.
  - `BRK.B`를 FMP가 그 표기로 받아 주는지는 미확인. 응답 검증은 `-`와 `.`를 같게 보지만(`skills/canslim-screener/scripts/fmp_client.py:314-318`), 요청 자체가 실패하면 R-02로 제외된다.
  - L의 "52주" 레거시 필드는 `days=365` 요청(거래일 기준 최대 365행)의 처음·끝이라 실제로는 약 17개월일 수 있다. FMP가 365행을 채워 주는지는 미확인.

### 1.5 필수 코드 참조 [필수]
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/canslim-screener/scripts/scorer.py:46-55` `WEIGHTS_PHASE3`, `skills/canslim-screener/scripts/scorer.py:111-162` `interpret_composite_score`, `skills/canslim-screener/scripts/scorer.py:396-439` `calculate_composite_score_phase3` | 가중치, 등급 구간, 합성·최약 컴포넌트 | R-09 |
| C-02 | `skills/canslim-screener/scripts/scorer.py:472-525` `check_minimum_thresholds_phase3` | 기준값과 판정 순서 | R-10 |
| C-03 | `skills/canslim-screener/scripts/calculators/earnings_calculator.py:22-28` `_extract_eps`, `skills/canslim-screener/scripts/calculators/earnings_calculator.py:56-205` `calculate_quarterly_growth`, `score_current_earnings` | 결측·부호 처리와 C 점수표(100: EPS≥50∧매출≥25, 80: ≥30∧≥15, 60: ≥18∧≥10, 40: EPS≥10, 0) | R-03 |
| C-04 | `skills/canslim-screener/scripts/calculators/growth_calculator.py:40-183` `calculate_annual_growth`, `score_annual_growth` | CAGR, 안정성, A 점수표(90/70/50/30/0) | R-04 |
| C-05 | `skills/canslim-screener/scripts/calculators/new_highs_calculator.py:49-122` `calculate_newness`, `score_newness` | 돌파 판정, N 구간 | R-05 |
| C-06 | `skills/canslim-screener/scripts/calculators/supply_demand_calculator.py:51-173` `calculate_supply_demand`, `score_supply_demand` | 상승·하락일 분류, S 구간(2.0/1.5/1.0/0.7/0.5) | R-05 |
| C-07 | `skills/canslim-screener/scripts/calculators/institutional_calculator.py:49-60` `SUPERINVESTORS`, `skills/canslim-screener/scripts/calculators/institutional_calculator.py:98-295` `calculate_institutional_sponsorship`, `score_institutional_sponsorship` | 보유율 출처 우선순위, 두 구간표, 가산 | R-06 |
| C-08 | `skills/canslim-screener/scripts/calculators/leadership_calculator.py:43-220` 기간 상수·정렬·기간 수익률·결측 검사·가중 평균, `skills/canslim-screener/scripts/calculators/leadership_calculator.py:277-387` `calculate_leadership` 앞부분, `skills/canslim-screener/scripts/calculators/leadership_calculator.py:534-582` `score_leadership` | L 계산 전체 | R-07 |
| C-09 | `skills/canslim-screener/scripts/calculators/market_calculator.py:44-198` `calculate_market_direction`, `calculate_ema`, `score_market_direction` | EMA, 추세 구간, VIX 보정 | R-08 |
| C-10 | `skills/canslim-screener/scripts/fmp_client.py:500-563` `get_institutional_holders`, `skills/canslim-screener/scripts/fmp_client.py:482-498` `_recent_13f_quarters` | 13F 분기 탐색과 응답 정규화 | R-06 |
| C-11 | `skills/canslim-screener/scripts/finviz_stock_client.py:54-188` | FINVIZ 요청·파싱·백분율 변환 | R-06 |
| C-12 | `skills/canslim-screener/scripts/screen_canslim.py:174-356` `analyze_stock` | 호출 순서, 컴포넌트별 기본값(C 0, A 50, S 0, L 0/50), 제외 경로 | R-02, R-07, R-09 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출(손 계산, 실행하지 않음).

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-09, R-10 | C 80, A 90, N 60, S 60, L 80, I 50, M 70 | 12+18+9+9+16+5+3.5 = 72.5, `Strong`, 기준 모두 통과 → `buy` |
| T-02 | R-08, R-10 | ^GSPC가 EMA 위 +1%, VIX 35 | M 0, `warning` 설정. 모든 종목 `threshold_check` = avoid(["M"]). 합성 점수는 M 0을 넣어 계산 |
| T-03 | R-08 | ^GSPC 일봉 조회 실패, 시세 정상 | M 50, `trend` "unknown", `metadata.market_condition.error` 설정, 실행 계속 |
| T-04 | R-03 | 최근 분기 EPS 0.50, 전년 −0.40, 매출 +30% | EPS +225% → C 100 |
| T-05 | R-03 | 최근 −0.10, 전년 −0.40 | 계산 불가 → C 0 |
| T-06 | R-04 | 연간 EPS(오래된 순) 1.0, 1.2, 1.5, 2.0, 매출 CAGR 20% | CAGR 26.0% → 50, 감점 없음(20 ≥ 13), 안정 +10 → 60 |
| T-07 | R-04 | 연간 손익 응답 없음 / 4년 중 한 해 EPS −0.2 | A 50 / A 0 |
| T-08 | R-06 | stable 요약: 보유자 3000, 보유율 65%, superinvestor 없음 | 어느 상위 조건에도 안 맞아 50 |
| T-09 | R-06 | FMP 보유 정보 None, FINVIZ 실패 | I 0, `quality_warning` "…Score set to 0." |
| T-10 | R-07 | 벤치마크 없음, 기간 가중 절대 수익률 +25% | 90 → int(72.0) = 72, rank 81, `rs_rating` "Strong" |
| T-11 | R-07 | 종목 63봉 기간 시작 종가가 null | 종목 제외, `metadata.rs_price_gap_exclusions`에 기록 |
| T-12 | R-10 | L 35, 나머지 모두 기준 이상, M>0 | avoid("significantly underperforming") |
| T-13 | R-05 | price 95, yearHigh 100, `avgVolume` 없음 | 거리 −5%, 돌파 거짓 → N 60 |
| T-15 | R-08, R-10 | ^GSPC가 EMA 아래 −6%, VIX 12 | `trend` bear_market, M 10, `warning` None. `threshold_check`의 M==0 avoid 미적용(M<40이라 M은 실패 목록에 들어감) |
| T-16 | R-07, R-12 | 벤치마크(^GSPC) 일봉의 252봉 기간 시작 종가가 null, `--disable-rs` 아님 | 모든 종목이 L `data_gaps`로 제외, `rs_price_gap_exclusions`에 전 종목 기록, 성공 0개 → 종료 코드 1 |
| T-14 | R-05 | 60봉 중 상승일 30일 평균 1.6M, 하락일 25일 평균 1.0M | 비율 1.6 → S 80 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@9d83e78 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/canslim-screener/scripts/screen_canslim.py:41-82` `DEFAULT_UNIVERSE`, `skills/canslim-screener/scripts/screen_canslim.py:379-385` | 직독 |
| R-02 | C-12(175-191, 354-356행) | 직독 |
| R-03 | C-03 | 직독 |
| R-04 | C-04(EPS 비교 56-72), `skills/canslim-screener/scripts/screen_canslim.py:354-356` | 직독 |
| R-05 | C-05, C-06, `skills/canslim-screener/scripts/screen_canslim.py:209-218` | 직독. `calculate_supply_demand`는 dict(`historical` 키)를 받는다 |
| R-06 | C-07(입력 형태 98-119, 0점 조건 197-205, 보유자 수 구간표 245-261), C-10, C-11, `skills/canslim-screener/scripts/screen_canslim.py:299-303` | 직독. v3 경로는 `top_holders`를 앞 10개로 자르므로(558행) 보유율을 주식 합으로 계산하면 상위 10개만 합한 값이 된다 |
| R-07 | C-08(`_endpoint_gaps` 95-108, 끝점 검사 285-298), `skills/canslim-screener/scripts/screen_canslim.py:220-297`, `skills/canslim-screener/scripts/screen_canslim.py:411-433`, `skills/canslim-screener/scripts/screen_canslim.py:494-496` | 직독 |
| R-08 | C-09(warning 109-115, VIX 보정 191-198), `skills/canslim-screener/scripts/screen_canslim.py:389-469` | 직독 |
| R-09 | C-01, C-12(308-317행) | 직독 |
| R-10 | C-02 | 직독 |
| R-11 | `skills/canslim-screener/scripts/fmp_client.py:220-279` `_rate_limited_get`, `skills/canslim-screener/scripts/fmp_client.py:281-353` `_request_with_fallback`, `_record_endpoint_failure`, `skills/canslim-screener/scripts/fmp_client.py:355-480` | 직독. 시세·일봉 응답은 기호를 `-`→`.`로 바꿔 요청 기호와 맞는지 확인한다(314-318, 339-341) |
| R-12 | `skills/canslim-screener/scripts/screen_canslim.py:494-547`, `skills/canslim-screener/scripts/report_generator.py:16-30` | 직독 |
| R-13 | `skills/trader-memory-core/scripts/thesis_ingest.py:320-345` `ingest_canslim`, `skills/stanley-druckenmiller-investment/scripts/report_loader.py:339-370` `_extract_canslim` | `grep -rn "canslim_screener\|canslim-screener" skills --include='*.py'`(canslim-screener·tests 제외) 결과만 열었다. exposure-coach에서는 hit 없음 |
| R-14 | `skills/vcp-screener/scripts/screen_vcp.py:326-328` 주석, C-05, C-07(보유율 구간표 264-293) | 추론. 다른 스킬의 주석과 구간표 조합으로 짐작했다 |
| T-01~T-16 | 각 R-ID 근거 | 손 계산 |

**문서(docstring·주석)와 본문이 다른 곳** — 본문을 사실로 썼다.
1. `skills/canslim-screener/scripts/calculators/market_calculator.py:11-16`: "80: 50-EMA 위 + VIX<20", "60: 막 EMA 위", "40: EMA ±2%", "20: EMA 아래", "0: 한참 아래"라 하지만 본문(92-101, 180-198)은 ≥+2% 90 / 0~+2% 70 / 0~−2% 40 / −2~−5% 20 / <−5% 0(VIX<15면 10)이고 VIX<15일 때만 +10(모든 추세 구간에 붙는다. VIX 15~20은 가산 없음), 60점 단계는 없다.
2. `skills/canslim-screener/scripts/calculators/growth_calculator.py:11-15`: "0~29: CAGR<15% 또는 들쭉날쭉"이라 하지만 본문(162-183)은 들쭉날쭉해도 구간 기본점을 그대로 주고 안정 가산 10만 빠진다. 또 기본점 0이어도 안정이면 10점이다.
3. `skills/canslim-screener/scripts/calculators/new_highs_calculator.py:12`: 100점에 "신제품 촉매"가 필요하다지만 본문(113-122)에는 촉매 입력이 없다.
4. `skills/canslim-screener/scripts/calculators/institutional_calculator.py:20-25`, 183·186·191행 문구: "보유율 없으면 50% 감점", "데이터 없으면 0"이라 하지만 본문은 보유자 수 구간표(최대 70)를 쓰고(245-261), 0은 FMP 보유 입력이 없고 보유율도 없을 때만이다(197-200). 또 docstring의 "90: superinvestor + 적정 보유자 수"는 본문에서 90 뒤에 superinvestor +10이 다시 붙어 100이 된다(270-271, 292-293).
5. `skills/canslim-screener/scripts/calculators/leadership_calculator.py:18-21`: 레거시 필드 `rs_rank_estimate`가 "365일 전체 창 의미를 유지"한다지만 본문(387, 416)은 기간 가중 상대 수익률(우선순위 ①)로 계산한 rank를 넣는다. `stock_52w_performance`·`relative_performance`만 전체 창 값이다.
6. `skills/canslim-screener/scripts/calculators/leadership_calculator.py:173-176` 주석: "모든 가용 기간에 벤치마크가 있을 때만 상대 가중"이라 하지만 본문은 벤치마크가 있는 기간만 골라(`rel_available`) 재정규화하므로 일부 기간만 있어도 상대 점수가 나온다.
7. `skills/canslim-screener/scripts/scorer.py:459`: "L ≥ 50 (RS Rank 60+)"이라 하지만 점수 50은 상대 수익률 −5~0%(rank 50) 구간이다(C-08 `score_leadership`).

### 2.2 코드 읽는 순서 [선택]
`screen_canslim.py` `main`(359~) → `calculate_market_direction` → `analyze_stock`(144~356) → 계산기 7개 → `scorer.py` Phase 3 함수 두 개.

### 2.3 비교·재사용 출처 [선택]
- `07-vcp-score.md`: VCP는 시세 사전 필터·Trend Template 게이트로 유니버스를 줄이고 RS를 유니버스 백분위로 다시 매기며, 결측 봉이 있으면 종목을 뺀다. CANSLIM은 고정 목록을 전부 돌리고 점수가 종목 간 독립이며, L 끝점 결측만 종목 제외이고 나머지 결측은 0(또는 A·M 50)으로 합성에 들어간다.
- 라이선스는 overview 1절을 따른다.

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 독립 검토(검토자 서브에이전트) + 작성 세션 반영. 작성 세션이 검토 지적마다 원본 줄을 다시 열어 확인했다.
- 대조한 R-ID:
  - 일치: R-01, R-02, R-03, R-05, R-09, R-10, R-11, R-12, R-13. T-01~T-10, T-12~T-14 손계산 일치.
  - 불일치→수정: R-07(벤치마크 63/126/252 끝점은 리스트가 비어 있지 않으면 길이와 무관하게 검사하고 50봉 조건은 전체 창 처음·끝에만 걸린다, `leadership_calculator.py:95-108`, `:291-294`. 벤치마크 끝점 결측이면 전 종목 제외 → 종료 코드 1, `screen_canslim.py:494-496`. T-16 추가). R-08과 2.1 문서 차이 1번(VIX<15 +10이 모든 추세 구간에 붙어 bear_market이어도 M=10, warning 없음, M==0 avoid 미적용, `market_calculator.py:109-115`, `:191-198`. T-15 추가). R-06(FMP 보유 입력이 있고 보유율이 None이면 보유자 수 0·None이어도 구간표 적용, `institutional_calculator.py:113`, `:197-205`, `:245-261`). R-14 추론 보정(150명 초과 보유율 구간 기본점 20/40/50, superinvestor +10, `institutional_calculator.py:264-293`). R-04(검토 참고 사항: EPS 비숫자 문자열 → TypeError → R-02 제외, `growth_calculator.py:58-72`, `screen_canslim.py:354-356`).
- 대조하지 않은 R-ID: 없음(R-01~R-14 모두 검토 보고에 결과가 있다). T-11은 검토 보고에 결과가 없다. R-14는 FMP 실제 응답 크기에 기대는 추론이라 코드로 닫을 수 없다(확인 한계 참조).
- 재구현: 미수행.
