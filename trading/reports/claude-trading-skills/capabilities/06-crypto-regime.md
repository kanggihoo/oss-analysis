---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
sources:
  - skills/crypto-regime-analyzer/scripts/crypto_regime_analyzer.py
  - skills/crypto-regime-analyzer/scripts/scorer.py
  - skills/crypto-regime-analyzer/scripts/data_client.py
  - skills/crypto-regime-analyzer/scripts/coingecko_payloads.py
  - skills/crypto-regime-analyzer/scripts/numeric_utils.py
  - skills/crypto-regime-analyzer/scripts/report_generator.py
  - skills/crypto-regime-analyzer/scripts/calculators/btc_trend_calculator.py
  - skills/crypto-regime-analyzer/scripts/calculators/alt_breadth_calculator.py
  - skills/crypto-regime-analyzer/scripts/calculators/dominance_calculator.py
  - skills/crypto-regime-analyzer/scripts/calculators/funding_calculator.py
  - skills/crypto-regime-analyzer/scripts/calculators/drawdown_vol_calculator.py
  - skills/crypto-regime-analyzer/scripts/calculators/momentum_thrust_calculator.py
  - skills/crypto-regime-analyzer/SKILL.md
  - skills/crypto-regime-analyzer/references/crypto_regime_methodology.md
  - skills/crypto-regime-analyzer/references/VALIDATION.md
depends: []
status: ready
---

# 코인 레짐 점수 (crypto-regime-analyzer)

> CoinGecko 시가총액 상위 코인의 일봉 종가·BTC 도미넌스와 Binance USDT-M 무기한 펀딩비(또는 같은 모양의 오프라인 snapshot JSON)를 받아, 6개 컴포넌트 점수(0~100, 100 = risk-on) → 가용성 하한이 있는 재정규화 가중평균 → RISK_ON / NEUTRAL / RISK_OFF / UNKNOWN 구간을 결정적으로 계산한다.

<!-- 범위: 사용자 승인 범위 "점수 산정 기준, 점수에 필요한 데이터, 점수 내는 과정". markdown 레이아웃, stdout 요약 문구, 테스트, 패키징은 뺐다. JSON 출력 구조는 1.3에 넣었다(코드 안 소비자는 없음, 2.1 R-20). -->

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. snapshot을 만든다. `--input-json`이면 파일을 읽어 검증만 하고, 아니면 live로 CoinGecko 유니버스 → 코인별 종가 이력 → 현재 도미넌스(로컬 이력 누적) → Binance 펀딩비 순으로 가져와 UTC 일 단위 캐시를 거쳐 snapshot을 조립한다.
2. snapshot 구조·숫자를 검증한다. BTC 종가가 없거나 검증에 실패하면 보고서 없이 exit 1.
3. BTC 종가로 btc_trend를 먼저 계산하고, 그 점수 ≥60(가용일 때)을 "BTC 상승" 플래그로 삼는다.
4. 나머지 5개 컴포넌트(alt_breadth, dominance(플래그 사용), funding, drawdown_vol, momentum_thrust)를 계산한다. 각 컴포넌트는 관측 수가 부족하면 `data_available: false`, 자리표시 점수 50을 낸다.
5. 가용 컴포넌트가 4개 이상이고 원래 가중치 합이 0.65 이상이면 가중치를 재정규화해 composite(0~100, 소수 1자리)를 내고 구간을 정한다. 아니면 `score: null`, `zone: UNKNOWN`.
6. `--output-dir`에 `crypto_regime.json`·`crypto_regime.md`를 덮어쓴다.

### 1.2 범위·통합 지점 [필수]
- 제공: 코인 시장 전체의 레짐 점수와 구간. 코인별 매매 신호·사이징은 없다(SKILL.md "What This Skill Does NOT Do").
- 제외: markdown 레이아웃, stdout 문구, 테스트, 패키징. exposure-coach에는 연결돼 있지 않다(SKILL.md Phase 3은 "slot into ... -style" 제안일 뿐 코드 소비자 없음).
- 외부 의존(live, 모두 키 없음):

| 데이터 | 제공자·endpoint | 파라미터·필드 | 실패 시 |
|---|---|---|---|
| 유니버스 | CoinGecko `GET /api/v3/coins/markets` | `vs_currency=usd`, `order=market_cap_desc`, `per_page = top_n + 22`(제외 목록 크기), `page=1`, `sparkline=false` → 각 행 `id`, `symbol`(대문자화) | 예외 → exit 1 |
| 일봉 종가 | CoinGecko `GET /api/v3/coins/{id}/market_chart` | `vs_currency=usd`, `days=365` → `prices[[ts_ms, price]]`. 시각은 검증 후 버리고 가격만 순서대로 | 그 코인만 건너뜀(BTC면 결국 exit 1) |
| BTC 도미넌스 | CoinGecko `GET /api/v3/global` | `data.market_cap_percentage.btc`(0 초과 100 이하) | 도미넌스 컴포넌트 불가 |
| 펀딩비 | Binance `GET fapi.binance.com/fapi/v1/premiumIndex`(전 종목) | 유니버스 앞 10개 코인의 `<SYMBOL>USDT` 행 `lastFundingRate`(float) | 펀딩 컴포넌트 불가 |

- HTTP: `requests.get` timeout 30초. 429일 때만 최대 4회 시도, `Retry-After`(숫자)나 15·2^attempt초 대기. 그 밖 HTTP 오류는 즉시 예외. 새로 받은 종가 이력마다 8초 sleep. `requests`가 없으면 exit 2(오프라인은 불필요).
- 소유 상태·부작용: `--cache-dir`(기본 `.crypto_regime_cache`)에 `<UTC YYYY-MM-DD>_<name>.json` 일 단위 캐시(유니버스, 코인별 이력, 현재 도미넌스, 펀딩)와 `dominance_history.json`(날짜 → 도미넌스, 누적, 삭제 없음). 같은 UTC 날 재실행은 캐시를 그대로 쓴다. 출력 파일은 고정 이름이라 같은 디렉터리면 덮어쓴다.

### 1.3 인터페이스와 데이터 의미 [필수]

**CLI 옵션**

| 옵션 | 타입·기본값 | 의미·제약 |
|---|---|---|
| `--input-json` | path, 없음 | 오프라인 snapshot. 주면 네트워크·캐시를 전혀 쓰지 않는다 |
| `--top-n` | int, 20 | live 유니버스 크기(제외 후). 정수가 아니면 argparse 오류 exit 2, 0 이하면 `DataClient` `ValueError` → exit 1. 오프라인(`--input-json`)에서는 무시 |
| `--cache-dir` | path, `.crypto_regime_cache` | live 캐시 위치 |
| `--output-dir` | path, `reports` | 출력 위치(없으면 생성) |
| `--quiet` | flag | 진행 로그만 끈다. 점수 영향 없음 |

**snapshot(오프라인 입력 = live 조립 결과)**

| 필드 | 타입 | 의미·제약 |
|---|---|---|
| `series` | map symbol → list[number] | **필수**, `"BTC"` 키 필수. 값은 비지 않은 list, 각 원소는 bool 아닌 유한 양수. 오래된 → 최신 순 일봉 종가로 **가정**(날짜 없음, 정렬·간격 검사 없음). BTC 외 키는 전부 alt |
| `dominance_series` | list[number] | **필수 키**(빈 list 허용). 각 원소 bool 아닌 유한수, 0 초과 100 이하. 오래된 → 최신 일별 BTC 도미넌스 %로 가정 |
| `funding` | map symbol → number | **필수 키**(빈 object 허용). 각 값 bool 아닌 유한수, |x| ≤ 1(8시간 펀딩비 소수, 0.0001 = +0.010%) |
| `as_of` | string, 선택 | 출력 `metadata.as_of`로 복사만(없으면 `"unknown"`). 검증·비교하지 않는다 |

관측 수 하한(종가 개수 기준): btc_trend 220, drawdown_vol 365, alt_breadth 코인당 200 + 그런 alt 5개 이상, momentum 코인당 31 + 그런 코인(BTC 포함) 5개 이상, dominance 31, funding 심볼 2개 이상.

**출력 `crypto_regime.json`**

| 필드 | 타입·범위 | 의미 |
|---|---|---|
| `metadata.as_of` | string | snapshot `as_of`(live는 조립 시각 UTC ISO) |
| `metadata.universe_size` | int | `series` 키 개수(BTC 포함, 이력 실패로 빠진 코인 제외) |
| `components.<id>` | object | id: `btc_trend`, `alt_breadth`, `dominance`, `funding`, `drawdown_vol`, `momentum_thrust`. 공통 `score`(int 0~100), `signal`(string), `data_available`(bool). 불가일 때 `score`는 자리표시 50이므로 반드시 `data_available`로 걸러야 한다. 가용일 때 추가 필드는 R-ID별로 1.5 C-ID 반환 dict 참조 |
| `composite.score` | float(소수 1자리) 0~100 \| null | null이면 UNKNOWN |
| `composite.zone` | `RISK_ON` \| `NEUTRAL` \| `RISK_OFF` \| `UNKNOWN` | |
| `composite.guidance` | string | 구간별 고정 문구, UNKNOWN이면 가용 개수·가중치 문구 |
| `composite.effective_weights` | map id → float(소수 4자리) | 재정규화된 가중치(UNKNOWN이면 {}) |
| `composite.components_available` / `components_total` / `available_weight` | int / int(6) / float | 가용 개수, 전체 6, 원래 가중치 합 |

### 1.4 행동 규칙과 남은 질문 [필수]

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 오프라인 snapshot 검증 | `series`·`dominance_series`·`funding` 키가 모두 있어야 하고, 1.3 제약 중 하나라도 어기면 `ValueError` → "could not build data snapshot" exit 1. 잘못된 값을 건너뛰거나 고치지 않는다(펀딩 |x|>1 한 개로도 전체 실패) | 코드 확인 |
| R-02 | live 유니버스 | 응답 행이 비지 않은 list이고 각 행 `id`·`symbol`이 비지 않은 문자열, `id`가 `.`/`..`·`/\\?#%`·제어문자를 포함하지 않아야 한다(아니면 exit 1). 스테이블코인 11개·래핑/스테이킹 9개·비코인 2개(C-07)를 빼고 앞에서 `top_n`개. 같은 날 캐시가 있으면 쓰되, 캐시에 제외 id가 섞여 있으면 다시 받는다 | 코드 확인 |
| R-03 | live 종가 이력 | 응답 `prices`가 비지 않은 list, 각 원소가 길이 2 list, 시각·가격이 유한 양수, 시각이 엄격히 증가해야 한다. 실패하거나 HTTP 오류면 그 코인만 로그 후 건너뛴다. 가격 list(시각 제외)를 캐시에 저장하고, 캐시 재사용 시에는 양수 검사만 한다. 재정렬·0 채움·리샘플링 없음 | 코드 확인 |
| R-04 | live 도미넌스 | 그날 처음 받을 때만 `dominance_history.json`에 `{UTC 날짜: 값}`을 쓴다(같은 날 재실행은 캐시 사용, 이력 갱신 없음). 시리즈는 오늘 포함 **연속 31 달력일**의 키가 모두 있어야 그 31개 값을 쓰고, 하루라도 비면 빈 list → 컴포넌트 불가. 받기·검증 실패도 빈 list | 코드 확인 |
| R-05 | live 펀딩 | 유니버스 앞 10개 symbol의 `<SYMBOL>USDT`만. 요청·응답 처리 중 예외는 로그만 남기고 그 시점까지 모은 map을 쓴다: HTTP 오류면 빈 map, 응답 행 파싱(`symbol` 키 없음, `float()` 실패 등) 예외면 그 앞 심볼까지의 부분 map. `float()`은 통과했지만 비유한·|x|>1인 값은 snapshot 조립 때 그 행만 버린다. 결과 map(빈 map 포함)을 캐시하지만, 빈 map 캐시는 다음 실행에서 무시하고 다시 요청한다 | 코드 확인 |
| R-06 | btc_trend (가중 0.25) | 종가 <220이면 불가. ma50·ma200 = 최근 50·200개 단순평균(`scaled_mean`), ma200_prev = 20개 앞으로 민 200개 평균. 기울기: 상대오차 1e-12 이내면 flat, 크면 rising, 작으면 falling → +10 / 0 / −10. 구조 base는 C-09 분기(flat 50, bull stack 90, pullback 65, stack intact·price below 55, recovery 45, 그 외 15). 점수 = clamp₀₋₁₀₀(base + 기울기). 50/200 간격 <1.5%는 signal 문구만 바꾼다 | 코드 확인 |
| R-07 | "BTC 상승" 플래그 | btc_trend가 가용이고 점수 ≥60일 때만 true. dominance 계산에만 쓰인다 | 코드 확인 |
| R-08 | alt_breadth (0.20) | BTC를 뺀 series에서 종가 ≥200인 코인만 대상. 그런 코인이 5개 미만이면 불가. pct200 = 마지막 종가 > 최근 200개 평균인 비율(%), pct50 = 같은 대상에서 50개 평균 기준. base는 C-10 구간, pct50 ≥ pct200+15면 +5, ≤ pct200−15면 −5, clamp. `skipped`에 200개 미만 코인 목록 | 코드 확인 |
| R-09 | dominance (0.15) | 31개 미만이면 불가. change = 마지막 − 31번째 전 값(30일 변화, %p). |change| ≤0.5면 flat. 점수표: BTC 상승이면 falling 90 / flat 75 / rising 65, 아니면 rising 30 / flat 25 / falling 10. 현재 ≥62이고 BTC 상승 아님 → +5, 현재 ≤40이고 BTC 상승 → −5. clamp | 코드 확인 |
| R-10 | funding (0.15) | 계산기 자체 규칙: None 값은 버리고, 남은 값에 하나라도 비숫자·비유한·|x|>1이 있으면 불가(`INVALID DATA`). 단 `run_analysis()`가 먼저 `validate_snapshot()`을 다시 불러 None·비숫자·비유한·|x|>1을 `ValueError`로 거절하므로, CLI·`run_analysis` 경로에서는 None 버림·`INVALID DATA` 분기에 닿지 않는다. 2개 미만이면 불가. 평균(단순평균)으로 C-11 구간: ≤−0.0001 → 80, <0 → 65, ≤0.0001 → 75, ≤0.0003 → 55, ≤0.0006 → 30, 그 외 10. 연환산 = 평균×3×365×100(8시간 주기 가정) | 코드 확인 |
| R-11 | drawdown_vol (0.15) | 종가 <365면 불가. 창 = 최근 365개. dd = 1 − 마지막/창 최대값. base C-12 구간(≤10% 90 … >65% 10). 변동성: 로그수익률 표본표준편차 × √365, 끝에서 30개 종가(29개 수익률) 기준. 현재 vol을 창 안의 i=30,37,…(7일 간격) 시점 vol 표본과 비교해 `표본 중 ≤ 현재` 비율 = 백분위. ≤1/3 → +10, ≥2/3 → −10. dd>65%이고 백분위 ≥2/3이면 max(점수, 15). clamp | 코드 확인 |
| R-12 | momentum_thrust (0.10) | BTC 포함 전 series에서 종가 ≥31인 코인만 대상, 5개 미만이면 불가. 마지막 종가 > 31번째 전 종가인 비율(%). ≥85 → 90, ≥65 → 75, ≥45 → 55, ≥25 → 35, ≥10 → 20, <10 → 35(washout 역발상) | 코드 확인 |
| R-13 | composite 가용성 하한 | 가용 = `data_available`이 true인 컴포넌트. 가용 개수 <4 **또는** 원래 가중치 합 <0.65면 `score: null`, `zone: UNKNOWN`, `effective_weights: {}`. 경계값(정확히 4개, 정확히 0.65)은 통과 | 코드 확인 |
| R-14 | composite 계산 | 가용 컴포넌트 가중치를 그 합으로 나눠 재정규화, `score × 가중치` 합, [0,100] clamp 뒤 소수 1자리 round. 구간은 **반올림 후** 값으로: ≥80 RISK_ON, ≥40 NEUTRAL, 그 외 RISK_OFF | 코드 확인 |
| R-15 | BTC series 없음 | live에서 BTC 이력이 실패하면 snapshot 검증이 실패해 exit 1. snapshot의 BTC가 비어도 exit 1. BTC가 있지만 220개 미만이면 btc_trend·drawdown_vol 불가로 계속 진행(대개 UNKNOWN). 220~364개면 btc_trend는 가용, drawdown_vol만 불가(하한 365) | 코드 확인 |
| R-16 | series 정렬·시점 | 종가 list에 날짜가 없고, 코인 간 마지막 날짜가 같은지, 날짜 간격이 하루인지, 미래 데이터가 섞였는지 검사하지 않는다. 계산은 모두 list 끝 위치 기준 | 코드 확인(검사 부재) |
| R-17 | 수치 안정성 | 평균은 최대 절댓값으로 나눠 `fsum` 후 되곱하는 `scaled_mean`, 로그수익률은 log 차로 계산. JSON은 `allow_nan=False`로 쓴다 | 코드 확인 |
| R-18 | 출력 | `crypto_regime.json`에 `run_analysis()` 결과 전체(1.3)를 쓰고 exit 0. UNKNOWN이어도 exit 0 | 코드 확인 |
| R-19 | 점수 방향 | 모든 컴포넌트와 composite는 100 = risk-on. 펀딩·drawdown·momentum은 극단에서 역발상 보정(음수 펀딩 80, dd>65% 하한 15, <10% 양수 35)이 있다 | 코드 확인 |
| R-20 | 다운스트림 | 이 SHA에서 `crypto_regime.json`을 읽는 코드는 찾지 못했다 | 코드 확인(검색 범위 2.1) |

- 불변식: 같은 snapshot → 같은 `components`·`composite`(시각을 읽지 않음). live 결과는 같은 UTC 날 안에서 캐시 때문에 같고, 날이 바뀌면 다시 받는다.
- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-03, R-06, R-11 | CoinGecko `market_chart?days=365`의 마지막 점이 그날 확정 종가인지, 요청 시점의 현재가인지 | "마지막 종가"가 장중 값이면 btc_trend·drawdown·momentum이 실행 시각에 따라 바뀐다. 업비트 일봉으로 바꿀 때 미완성 봉 포함 여부를 정해야 함 | CoinGecko 공식 문서의 market_chart granularity 설명 확인 또는 응답 마지막 timestamp 관찰 |
| U-02 | R-10 | Binance `lastFundingRate`가 모든 심볼에서 8시간 주기인지(일부 심볼 4시간 주기 존재 여부) | 연환산(×3×365)과 구간 경계가 주기에 따라 달라짐 | Binance 공식 문서 `/fapi/v1/fundingInfo`의 `fundingIntervalHours` 확인 |

- 확인 한계: 스크립트·네트워크를 실행하지 않았다. 구간·가중치는 작성자도 "heuristic, not backtested"라 적는다(`references/VALIDATION.md`). 외부 API 동작(응답 형식·rate limit)은 코드의 가정이며 공식 문서로 확인하지 않았다.

### 1.5 필수 코드 참조 [필수]

라이선스: MIT(overview 1절).

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/crypto-regime-analyzer/scripts/scorer.py:L27-104` `COMPONENT_WEIGHTS`, `MIN_AVAILABLE_*`, `ZONES`, `calculate_composite_score()` | 가중치, 가용성 하한, 재정규화, 구간 | R-13, R-14 |
| C-02 | `skills/crypto-regime-analyzer/scripts/crypto_regime_analyzer.py:L40-71` `BTC_CONSTRUCTIVE_THRESHOLD`, `run_analysis()` | 컴포넌트 호출 순서·입력 분배·BTC 상승 플래그, 출력 구조 | R-07, R-18 |
| C-03 | `skills/crypto-regime-analyzer/scripts/data_client.py:L361-433` `_require_finite_number()` 외 검증 함수, `validate_snapshot()`, `load_snapshot_from_json()` | snapshot 검증 규칙 | R-01 |
| C-04 | `skills/crypto-regime-analyzer/scripts/coingecko_payloads.py:L14-68` | CoinGecko 응답·캐시 검증 | R-03, R-04 |
| C-05 | `skills/crypto-regime-analyzer/scripts/data_client.py:L135-152` `_get()` | 429 재시도·백오프 | 1.2 |
| C-06 | `skills/crypto-regime-analyzer/scripts/data_client.py:L241-305` `fetch_dominance()`, `_append_dominance_history()`, `load_dominance_series()`, `fetch_funding()` | 도미넌스 이력 누적·31일 연속 창, 펀딩 수집 | R-04, R-05 |
| C-07 | `skills/crypto-regime-analyzer/scripts/data_client.py:L70-103` 상수(`STABLECOIN_IDS`, `WRAPPED_OR_STAKED_IDS`, `NON_CRYPTO_BETA_IDS`, `HISTORY_DAYS`, `REQUEST_DELAY_S` 등) | 제외 목록과 수집 상수 | R-02, R-03 |
| C-08 | `skills/crypto-regime-analyzer/scripts/data_client.py:L161-213` `fetch_universe()`, `_validate_universe_rows()`; `L310-358` `build_snapshot()` | 유니버스 선택, live snapshot 조립과 부분 실패 처리 | R-02, R-03, R-05, R-15 |
| C-09 | `skills/crypto-regime-analyzer/scripts/calculators/btc_trend_calculator.py:L37-113` | BTC 구조 분기·기울기 | R-06 |
| C-10 | `skills/crypto-regime-analyzer/scripts/calculators/alt_breadth_calculator.py:L26-103` | alt breadth 구간·보정 | R-08 |
| C-11 | `skills/crypto-regime-analyzer/scripts/calculators/funding_calculator.py:L29-89` | 펀딩 무효 판정·구간 | R-10 |
| C-12 | `skills/crypto-regime-analyzer/scripts/calculators/drawdown_vol_calculator.py:L28-114` | drawdown 구간, 실현 변동성, 백분위 표본, 하한 | R-11 |
| C-13 | `skills/crypto-regime-analyzer/scripts/calculators/dominance_calculator.py:L26-93` | 도미넌스 방향·점수표·극단 보정 | R-09 |
| C-14 | `skills/crypto-regime-analyzer/scripts/calculators/momentum_thrust_calculator.py:L23-72` | 30일 모멘텀 구간 | R-12 |
| C-15 | `skills/crypto-regime-analyzer/scripts/numeric_utils.py:L8-18` `MAX_ABS_FUNDING_RATE`, `scaled_mean()` | 펀딩 범위, 안정 평균 | R-10, R-17 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출(손계산, 실행하지 않음).

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | `--input-json`에 `series`는 있지만 `"BTC"` 키 없음 / `funding` 키 없음 / funding 값 2.0 | 셋 다 exit 1, 출력 파일 없음 |
| T-02 | R-06, R-08, R-11, R-12, R-13, R-14 | BTC와 alt 5개 모두 400개, 종가 100+i(i=0..399, 산술 증가); `dominance_series` [], `funding` {} | dominance·funding 불가, 가용 4개·가중 0.70 → 통과. btc_trend 100(bull stack 90 + rising 10), alt_breadth 95(pct200 100, pct50 100 → 보정 없음), momentum 90(6개 모두 상승), drawdown_vol 100(dd 0 → 90, 로그수익률이 점점 작아져 현재 vol이 모든 표본보다 낮음 → 백분위 0 → +10) → composite = (100·.25+95·.20+90·.10+100·.15)/.70 ≈ 97.1, zone RISK_ON, `effective_weights` 4개. 기하 증가(일정 비율)면 vol이 거의 0이라 drawdown_vol이 부동소수 오차에 달리므로 이 사례에 쓰지 않는다 |
| T-03 | R-13, R-15 | BTC 100개(나머지 정상, alt 5개 250개, dominance 31개, funding 2개) | btc_trend·drawdown_vol 불가 → 가용 4개지만 가중 0.20+0.15+0.15+0.10=0.60 <0.65 → `score` null, UNKNOWN, exit 0 |
| T-04 | R-13 | BTC 400개, alt 4개뿐(alt_breadth 불가), dominance [], funding {} | 가용 btc_trend·drawdown_vol·momentum(BTC 포함 5개) = 3개 → UNKNOWN |
| T-05 | R-10 | funding 평균 0.0001 / 0.00010001 / −0.0001 / 0.0007 | 75 / 55 / 80 / 10 |
| T-06 | R-10 | funding `{"BTCUSDT": 0.0001}` 하나 | funding 불가(`NO DATA`), 점수 자리표시 50 |
| T-07 | R-07, R-09 | btc_trend 점수 55(가용), dominance 31개, 30일 전 61 → 현재 63 | BTC 상승 아님 + rising → 30, 현재 ≥62 → 35 |
| T-08 | R-11 | 최근 365개 중 최대 대비 마지막 종가 30%(dd 70%), 현재 vol이 표본 상위 1/3 | base 10 − 10 = 0 → 하한 15 |
| T-09 | R-12 | 6개 코인 중 0개가 30일 전보다 높음 | 비율 0% → 35 |
| T-10 | R-14 | 재정규화 합이 79.96 | round → 80.0 → RISK_ON |
| T-11 | R-04 | live, `dominance_history.json`에 오늘 포함 31일 중 하루가 빠짐 | dominance_series [] → 불가 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]

| R-ID / T-ID | 근거 (repo@9d83e78 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | C-03, `skills/crypto-regime-analyzer/scripts/crypto_regime_analyzer.py:L83-98` `main()` | `run_analysis()`도 L45에서 다시 검증 |
| R-02 | C-07, C-08 | |
| R-03 | C-04, `skills/crypto-regime-analyzer/scripts/data_client.py:L215-239` `_series_cache()`, `fetch_history()`, C-08(`L315-325`) | |
| R-04 | C-06(`L266-278`) | 모듈 docstring과 다름(아래 표) |
| R-05 | C-06(`L286-305`), `skills/crypto-regime-analyzer/scripts/data_client.py:L338-349` | `if cached:`가 빈 dict를 거짓으로 본다(L290). 루프가 `try` 안이라 행 예외에서 멈추고, L304가 그때까지의 map을 캐시한다(L292-304) |
| R-06 | C-09 | docstring과 다름(아래 표) |
| R-07 | C-02(`L50-53`) | |
| R-08 | C-10 | |
| R-09 | C-13 | |
| R-10 | C-11, C-15, `skills/crypto-regime-analyzer/scripts/crypto_regime_analyzer.py:L45`, `_validate_funding_rate()` `skills/crypto-regime-analyzer/scripts/data_client.py:L389-397`, `_require_finite_number()` L361-368 | `run_analysis()`가 L45에서 `validate_snapshot()`을 재호출하고, None은 `_require_finite_number`에서 "must be a number"로 거절된다. 따라서 None 버림·`INVALID DATA`는 계산기를 직접 부를 때만 도달 |
| R-11 | C-12 | `_realized_vol`의 range가 `len−window+1`부터라 수익률은 29개(L50-54) |
| R-12 | C-14 | |
| R-13, R-14 | C-01 | 구간 판정이 `score` round(L88) 뒤에 있음 |
| R-15 | `skills/crypto-regime-analyzer/scripts/data_client.py:L412-413`, `skills/crypto-regime-analyzer/scripts/crypto_regime_analyzer.py:L96-98`, `MIN_HISTORY = 365` `skills/crypto-regime-analyzer/scripts/calculators/drawdown_vol_calculator.py:L28` | btc_trend 하한 220(C-09 L57) |
| R-16 | C-03, C-04 | 검사 부재 주장: C-03 전 범위와 calculators 6개 파일을 읽어 날짜·정렬 검사 코드가 없음을 확인. `market_chart_rows`의 timestamp 증가 검사는 live 응답에만 있고 캐시·snapshot에는 없다 |
| R-17 | C-15, `skills/crypto-regime-analyzer/scripts/report_generator.py:L13-18` | |
| R-18 | C-02, `skills/crypto-regime-analyzer/scripts/crypto_regime_analyzer.py:L100-106` | |
| R-20 | — | `rg -ln "crypto_regime" <repo>`(skills/crypto-regime-analyzer 제외): `skills-index.yaml`, docs 2개, `scripts/tests/test_crypto_regime_docs.py`, `scripts/check_skill_deps.py`만. 동적 경로 조합으로 읽는 코드는 놓쳤을 수 있다 |
| T-01~T-11 | 위 C-ID로 손계산 | 원본 테스트는 `scripts/tests/` 아래(파일명만 확인, 열지 않음) |

**문서-구현 차이** (본문은 코드 기준)

| 위치(문서) | 문서 주장 | 코드 | 근거 |
|---|---|---|---|
| `btc_trend_calculator.py` docstring L9-10 | 220개 미만은 "degrades gracefully" | 220개 미만이면 컴포넌트 전체 불가(자리표시 50) | `skills/crypto-regime-analyzer/scripts/calculators/btc_trend_calculator.py:L57-62` |
| 같은 docstring L14-18 | "price > 50DMA, price < 200DMA → 45", "price < 50DMA < 200DMA → 15" | 45는 `price > ma50 and ma50 <= ma200`(가격이 200DMA 위여도 해당), 15는 나머지 전부(가격이 50DMA 이하이고 50DMA ≤ 200DMA). | `skills/crypto-regime-analyzer/scripts/calculators/btc_trend_calculator.py:L80-91` |
| `drawdown_vol_calculator.py` docstring L17-19 | 변동성을 "1y range"의 아래·위 1/3로 비교 | min-max 범위가 아니라 7일 간격 표본 중 현재 이하 비율(백분위) | `skills/crypto-regime-analyzer/scripts/calculators/drawdown_vol_calculator.py:L85-100` |
| `dominance_calculator.py` docstring L7-14 | 4개 조합만 | flat(|change| ≤0.5)일 때 75 / 25 분기가 더 있음 | `skills/crypto-regime-analyzer/scripts/calculators/dominance_calculator.py:L54-74` |
| `data_client.py` docstring L17-19, SKILL.md Known Limitations | ">= 31 daily observations accumulate"면 가용 | 오늘 포함 **연속** 31 달력일이 모두 있어야 함. 하루 빠지면 다시 31일 누적 필요 | C-06 |
| methodology "Data Sources" | 이력 호출 간 ~6.5초 | `REQUEST_DELAY_S = 8.0` | C-07 |
| methodology Design Principles 3 | "Degrade, never fail" | 가용성 하한 미달이면 UNKNOWN(fail closed), BTC 없음·snapshot 오류는 exit 1 | C-01, R-01 |
| SKILL.md Output "Console ... plus warnings for any skipped components" | 요약에 경고 포함 | `print_summary()`는 한 줄만. 경고는 수집 중 `_log`로만(오프라인은 없음) | `skills/crypto-regime-analyzer/scripts/report_generator.py:L89-98` |
| `scorer.py` 모듈 docstring | 가중치·하한·구간 | 본문과 일치. 단 "40-79 NEUTRAL"은 소수 1자리 점수라 79.9까지 포함 | C-01 |

### 2.3 비교·재사용 출처 [선택]
- 같은 레포 `05-exposure-gate.md`: 둘 다 재정규화 가중평균이지만 exposure는 빠진 critical 입력에 10점 감점·입력 전무 시 50, 이 기능은 가용성 하한(4개·0.65) 미달 시 점수 자체를 내지 않는다.

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 독립 검토(검토자 서브에이전트) + 작성 세션 반영. 지적 줄은 작성 세션이 원본을 다시 열어 확인했다.
- 대조한 R-ID: 일치 — R-01~R-04, R-06~R-09, R-11~R-14, R-16~R-20, T-03~T-10. 불일치→수정 — R-05(행 파싱 예외 시 부분 map 캐시), R-10(검증 수준 추론→코드 확인, CLI에서 도달 불가 분기 명시), R-15(220~364개 경우 추가), T-02(입력을 산술 증가로 고정, drawdown_vol 100·composite ≈97.1), 1.3 `--top-n`(exit 2 / exit 1 / 오프라인 무시).
- 대조하지 않은 R-ID: T-01, T-11.
- 재구현: 미수행
- status: 남은 U-01(CoinGecko 마지막 점), U-02(Binance 펀딩 주기)는 외부 API 문서 확인이 필요해 코드로 닫을 수 없다.

## 적용 메모 [선택]
| 관련 R-ID | 원본과 다르게 할 점 | 이유 | 바뀌는 인터페이스·흐름·사례 |
|---|---|---|---|
| R-03, R-16, U-01 | (제안) 업비트 일봉 캔들(`/v1/candles/days`)을 쓰고 timestamp를 버리지 않아 정렬·간격·미완성 봉 제외를 검사 | 원본은 날짜 없는 가격 list라 정렬·시점 검증이 없다 | snapshot `series` 원소를 `{date, close}`로 바꾸면 C-03 검증 추가 |
| R-04 | (제안) 도미넌스는 로컬 누적 대신 과거 시계열을 주는 소스 사용 | 원본은 31일 연속 실행 전까지 컴포넌트 불가 | |
| R-05, R-10 | (제안) 업비트는 현물이라 펀딩비가 없다. 해외 거래소 펀딩비를 쓰거나 컴포넌트를 빼면 원래 가중치 합 0.85로 R-13 하한은 통과 | 소스 차이 | |
