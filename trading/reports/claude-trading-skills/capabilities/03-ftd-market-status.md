---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
sources:
  - skills/ftd-detector/scripts/ftd_detector.py
  - skills/ftd-detector/scripts/rally_tracker.py
  - skills/ftd-detector/scripts/post_ftd_monitor.py
  - skills/ftd-detector/scripts/ftd_lifecycle.py
  - skills/ftd-detector/scripts/session_sequence.py
  - skills/ftd-detector/scripts/_market_calendar.py
  - skills/ftd-detector/scripts/_price_bars.py
  - skills/ftd-detector/scripts/fmp_client.py
  - skills/ibd-distribution-day-monitor/scripts/ibd_monitor.py
  - skills/ibd-distribution-day-monitor/scripts/distribution_day_tracker.py
  - skills/ibd-distribution-day-monitor/scripts/risk_classifier.py
  - skills/ibd-distribution-day-monitor/scripts/exposure_policy.py
  - skills/ibd-distribution-day-monitor/scripts/models.py
  - skills/ibd-distribution-day-monitor/scripts/history_utils.py
  - skills/ibd-distribution-day-monitor/scripts/data_loader.py
  - skills/ibd-distribution-day-monitor/scripts/math_utils.py
  - skills/ibd-distribution-day-monitor/scripts/fmp_client.py
  - skills/ibd-distribution-day-monitor/config/default.yaml
  - skills/exposure-coach/scripts/calculate_exposure.py
  - skills/stanley-druckenmiller-investment/scripts/report_loader.py
depends: []
status: ready
---

# FTD·시장 상태와 분산일 위험 등급 (ftd-detector, ibd-distribution-day-monitor)

> 미국 지수 두 개의 일봉을 받아 (A) 조정 → 랠리 시도 → FTD 확인 → 상승 추세 압박/종료를 하루씩 재생하는 상태 기계로 지수별·종합 시장 상태(`combined_state`, `market_status`)와 FTD 품질 점수(0~100)를 내고, (B) 별도 CLI로 QQQ·SPY의 IBD식 분산일을 세어 NORMAL/CAUTION/HIGH/SEVERE 위험 등급과 TQQQ·QQQ 노출 권고를 낸다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

**A. ftd-detector**
1. FMP에서 ^GSPC와 나스닥 심볼(기본 ^IXIC, 선택 QQQ)의 일봉 500세션과 시세를 받는다(R-01).
2. 지수마다 일봉을 오래된 순으로 뒤집고, 중복·역순·미래 날짜를 정리하고(R-02), 무효 막대가 있으면 그 뒤의 깨끗한 구간만 재생한다(R-03).
3. 재생기는 막대 하나씩 국면(`uptrend_or_none` → `correction` → `rally` → `confirmed`)을 바꾼다(R-04~R-12). 마지막 국면이 지수 상태와 `market_status`가 된다(R-13).
4. 두 지수 상태를 우선순위로 합친다(R-14, R-15). 한 지수라도 데이터 공백이면 종합 상태는 `NO_SIGNAL`이다.
5. FTD가 있으면 FTD 이후 5세션 분산일, 랠리 저점 이탈(무효화)과 FTD 저점 경고를 다시 보고(R-16, R-17), 품질 점수를 낸다(R-18). 파워 트렌드는 참고용이다(R-19).
6. JSON·MD를 쓴다. exposure-coach와 stanley-druckenmiller가 JSON 일부를 읽는다(R-21).

**B. ibd-distribution-day-monitor**
1. YAML 설정(기본 `config/default.yaml`)과 CLI 덮어쓰기로 심볼(기본 QQQ, SPY)·기간·임계값·상품을 정한다(R-22).
2. 심볼마다 일봉 (lookback + 5)세션을 받아 평가일 기준으로 자르고, 분산일을 찾아 만료·5% 반등 무효화를 판정한다(R-23).
3. 경과 5/15/25세션 안의 유효 분산일 수와 21EMA·50SMA 필터로 지수별 위험 등급을 정하고, QQQ 가중 규칙으로 종합 등급을 낸다(R-24~R-26).
4. 종합 등급을 상품(TQQQ/QQQ)별 목표 노출·트레일링 스톱으로 바꾼다(R-27). 가격 증거가 불완전하면 노출 증가를 막는다.

### 1.2 범위·통합 지점

- 제공: (A) 지수별·종합 상태, IBD 3단계 시장 상태, FTD 이벤트 정보, FTD 품질 점수·신호, 분산일·압박 사유. (B) 지수별 d5/d15/d25 분산일 수, 위험 등급, 종합 등급, 노출 권고.
- 제외: markdown 리포트 문구, 콘솔 출력, 테스트, 패키징. IBD 모니터는 핵심 위험 등급 규칙과 그 입력까지만 쓰고, 설정 파일 오류 메시지·감사(audit) 필드 세부는 뺐다(작업 지시: "너무 크면 핵심 위험 등급 규칙만").
- 외부 의존·선행 계약:
  - FMP HTTP API(키 필수, `stable` → `api/v3` 폴백, 요청 간 0.3초, 429는 60초 뒤 1회 재시도). market-top-detector와 달리 두 skill의 client에는 yfinance 대체 경로가 없다(2.1 R-01). 공유 계약 S2.
  - XNYS 달력(pandas-market-calendars). 이른 마감 세션의 거래량 기준 세션을 정할 때 쓴다(R-07). 의존성이 없으면 종료 코드 2, 달력 조회 실패는 1.
  - 환경변수 `FTD_RESUME_NEW_HIGH`, `FTD_CORRECTION_DD_COUNT`, `FTD_CORRECTION_MIN_DRAWDOWN_PCT`(A, R-11, R-12).
- 소유 상태·부작용: 두 CLI 모두 실행마다 처음부터 계산하고 이전 리포트를 읽지 않는다. A는 상태 기계를 가져온 500세션 안에서 매번 다시 재생한다(영속 상태 없음). 출력 폴더는 없으면 만든다.

### 1.3 인터페이스와 데이터 의미

**A. ftd-detector 입력**

| 항목 | 타입·기본값 | 의미·제약 |
|---|---|---|
| `--api-key` | string, 없으면 env `FMP_API_KEY` | 없으면 종료 코드 1 |
| `--nasdaq-symbol` | `^IXIC`(기본) 또는 `QQQ` | 나스닥 쪽 가격·거래량을 같은 상품에서 읽는다 |
| `--output-dir` | string, 기본 `reports` | 출력 폴더 |
| 일봉 | FMP `historical-price-eod/full` / `historical-price-full?timeseries=500`, 최신이 앞 | `date`, `close`, `volume`, `low`, `high`(Day 1 상위 50% 판정, 분산일 만료). `close`·`volume`·`low`는 유효해야 한다(거래량 0도 무효) |
| 시세 | FMP quote | 메타데이터 `index_prices`에만 쓰고 상태 판정에는 쓰지 않는다 |
| `FTD_RESUME_NEW_HIGH` | `pre_correction_high`(기본)·`52w`·`replay_high`·`off` | 신고가로 FTD 없이 상승 추세 재개를 판정하는 기준(R-11) |
| `FTD_CORRECTION_DD_COUNT` | 정수 6~10, 기본 6 | 확인된 상승 추세를 끝내는 유효 분산일 수 |
| `FTD_CORRECTION_MIN_DRAWDOWN_PCT` | 실수 0~9.99, 기본 0(조건 없음) | 분산일로 끝낼 때 고점 대비 최소 낙폭 |

환경변수 값이 범위 밖이거나 파싱되지 않으면 stderr 경고 뒤 기본값을 쓴다. 빈 문자열은 미설정과 같다. 분석할 때마다 다시 읽는다.

**A. 출력 JSON (점수·상태 관련)**

| 필드 | 타입·범위 | 의미 |
|---|---|---|
| `market_state.combined_state` | `NO_SIGNAL`·`CORRECTION`·`RALLY_ATTEMPT`·`FTD_WINDOW`·`FTD_CONFIRMED`·`UPTREND_RESUMED`·`RALLY_FAILED`·`FTD_INVALIDATED` | 종합 상태(R-14). 데이터 공백이면 `NO_SIGNAL` |
| `market_state.market_status` | `confirmed_uptrend`·`uptrend_under_pressure`·`market_in_correction`·null | IBD식 3단계(R-15, R-20) |
| `market_state.dual_confirmation`, `ftd_index`, `data_gap` | bool, string/null, bool | 두 지수 모두 FTD 확인인지, FTD를 낸 지수(`Both` 포함), 공백 여부 |
| `data_gap`(최상위) | bool | `market_state.data_gap`과 같은 값 |
| `sp500`, `nasdaq` | dict | `state`, `market_status`, `ftd_lifecycle`, `swing_low`, `rally_attempt`(`reference_low`, `reset_count`, `current_day_count`, `end_reason` 등), `cycle`(`phase`, `uptrend_status`, `pressure_reasons`, `active_distribution_days`, `parameters`, `previous_ftd` 등), `ftd`(`ftd_date`, `ftd_day_number`, `gain_pct`, `gain_tier`, `volume_above_avg` 등), 공백이면 `error` |
| `quality_score` | `{total_score: int 0~100, breakdown, signal, guidance, exposure_range, ftd_source?, data_gap?, position_sizing}` | R-18. `exposure_range`는 항상 `Not assessed` |
| `post_ftd_distribution` | `{distribution_count, days_monitored, earliest_distribution_day, details}` | R-17 |
| `ftd_invalidation` | `{invalidated, warning, rally_low, ftd_low, days_since_ftd, ...}` | R-16 |
| `power_trend` | dict | R-19, 점수와 무관 |

**B. ibd-distribution-day-monitor 입력**

| 항목 | 타입·기본값 | 의미·제약 |
|---|---|---|
| `--symbols` | 쉼표 목록, 기본 설정의 `indexes`(QQQ, SPY) | 설정에 없는 심볼만 주면 그 심볼들로 새 목록 |
| `--lookback-days` / `lookback_days` | int, 기본 80 | 요청 세션 수는 이 값 + 5 |
| `--as-of` | YYYY-MM-DD, 기본 최신 세션 | 일봉에 그 날짜 행이 있어야 한다 |
| `--instrument` / `strategy_context.instrument` | 기본 `TQQQ` | `TQQQ`가 아니면 QQQ 정책표 |
| `--current-exposure` / `current_exposure_pct` | int, 기본 100 | 노출 차이 계산용 |
| `--base-trailing-stop` / `base_trailing_stop_pct` | int, 기본 10 | 등급별 상한과 min |
| `distribution_day_rule` | `min_decline_pct −0.002`, `expiration_sessions 25`, `invalidation_gain_pct 0.05`, `invalidation_price_source high` | 분산일 규칙(R-23) |
| `risk_thresholds` | caution d25 3 / high d25 5·d15 3·d5 2 / severe d25 6·d15 4·severe_ma_d25 5 | 등급 규칙(R-25) |
| `moving_average_filters` | `enabled true`, `ema_periods [21]`, `sma_periods [50]` | 목록의 첫 값만 쓴다 |
| API 키 | `--api-key` > `data.api_key` > env `FMP_API_KEY` | 없으면 종료 코드 1 |

**B. 출력 JSON (위험 관련)**: `market_distribution_state.overall_risk_level`(NORMAL/CAUTION/HIGH/SEVERE), `index_results[]`(`d5_count`, `d15_count`, `d25_count`, `risk_level`, `trend_filters`, `active_distribution_days`, `removed_distribution_days`, `cluster_state`), `portfolio_action`(`recommended_action`, `target_exposure_pct`, `exposure_delta_pct`, `trailing_stop_pct`, `alternative_action`), `rule_evaluation`(쓴 규칙·임계값), `audit.audit_flags`.

### 1.4 행동 규칙과 남은 질문

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | A 데이터 수집 | ^GSPC 일봉 500세션이 비면 종료 코드 1. 나스닥 일봉이 비면 경고 뒤 계속(그 지수는 R-03의 "Insufficient data" `NO_SIGNAL`, 공백 아님). 시세 실패는 메타데이터에만 영향 | 코드 확인 |
| R-02 | 세션 정리(지수별) | 평가일 = 뉴욕 오늘. 바로 앞 행과 날짜·값이 모두 같은 행은 버리고 기록. 같은 날짜에 값이 다른 행, 날짜 역순, 평가일보다 뒤인 행이 있으면 그 지수는 `data_gap: true`와 `error`로 끝난다(재생 안 함). 날짜 없는 행은 비교하지 않는다 | 코드 확인 |
| R-03 | 무효 막대·짧은 이력 | `close`·`volume`·`low` 중 무효 값이 있는 막대를 찾는다. 이력이 10행 미만이면 무효 막대가 있을 때 공백, 없으면 `error: Insufficient data`(`NO_SIGNAL`). 무효 막대가 있으면 마지막 무효 막대 다음부터 재생하되 남은 길이가 60 미만이면 공백. 재생을 다시 시작했는데 끝까지 조정을 못 봤으면(`uptrend_or_none`) 공백. 막대를 건너뛰거나 0으로 바꾸지 않는다 | 코드 확인 |
| R-04 | `uptrend_or_none` 국면 | 재생 첫 막대 종가를 고점으로 시작한다. 종가가 고점보다 크면 고점 갱신·하락일 수 0, 아니고 전일보다 낮으면 하락일 +1. 종가 ≤ 고점×0.97이고 하락일 ≥ 3이면 조정 진입: 고점~오늘 구간의 최저 종가와 최저 장중 저점을 구간 저점으로 잡는다. 진입 막대가 최저 종가이고 범위 상위 50% 마감이면 그 막대가 Day 1(상승 추세 종료로 들어온 경우는 제외) | 코드 확인 |
| R-05 | `correction` 국면 | 먼저 장중 저점·최저 종가를 갱신하고 신고가 재개(R-11)를 검사한다. 만료 직후라 무장(armed)이 풀려 있으면 전일보다 낮은 종가만 무장시키고 끝. 새 최저 종가 막대는 범위 상위 50%일 때만 Day 1. 그 외에는 전일보다 높은 종가이거나 범위 상위 50%면 Day 1. Day 1에 랠리 기준 저점(reference low) = 구간 최저 장중 저점(Day 1 막대 포함)으로 고정한다 | 코드 확인 |
| R-06 | `rally` 국면 | 매 막대 Day +1. 같은 막대 우선순위: ① 장중 저점 < 기준 저점이면 랠리 실패(`RALLY_FAILED`), 새 구간을 그 막대부터 시작, 실패 수 +1, 그 막대는 Day 1이 될 수 없다. ② Day 4~10이고 전일 종가 대비 +1.25% 이상(부동소수 허용오차 1e-9)이고 거래량 > 기준 세션 거래량 > 0이면 FTD 확인. ③ Day가 10을 넘으면 만료: `RALLY_FAILED`("No follow-through day by Day 10"), 새 구간 시작, 그 막대 종가가 전일보다 낮을 때만 무장. ②로 FTD가 확인되지 않은 모든 막대(①·③ 막대와 평범한 랠리 막대 포함)에서 마지막으로 신고가 재개(R-11)를 검사한다 | 코드 확인 |
| R-07 | 거래량 기준 세션 | 평소에는 직전 세션. 오늘이나 직전 세션이 이른 마감이면 가장 최근의 정상 길이 세션. 이력 안에 없으면 기준 없음 → FTD·분산일이 성립하지 않는다(B는 그 날을 건너뛰고 사유를 기록) | 코드 확인 |
| R-08 | FTD 기록 | `gain_tier`: 2.0% 이상 strong, 1.5% 이상 recommended, 그 외 minimum(반올림 전 값으로 판정). `volume_above_avg`: FTD 막대 거래량 > 직전 최대 50세션(재생 시작 이후) 평균, 평균을 못 내면 null. `ftd_low` = FTD 막대 장중 저점. 고점 추적을 FTD 종가로 다시 시작하고 분산일 목록을 비운다 | 코드 확인 |
| R-09 | `confirmed` 국면 | ① 장중 저점 < FTD 당시 기준 저점이면 FTD 무효화(`FTD_INVALIDATED`, 신고가 재개로 확인된 경우는 `CORRECTION`), 새 구간 시작. ② 아니면 고점 갱신, 분산일 만료(25세션 초과 경과 또는 당일 고가 ≥ 분산일 종가×1.05), 새 분산일 판정(종가 ≤ 전일×0.998이고 거래량 > 기준 세션). ③ 유효 분산일 ≥ `FTD_CORRECTION_DD_COUNT`이고 50세션 SMA가 계산되고 종가 < SMA이고 최소 낙폭 조건을 넘으면 상승 추세 종료(`correction`, 사유 distribution). ④ 아니면 고점 대비 낙폭 ≥ 10%면 종료(사유 deep_drawdown). ⑤ 아니면 상태 갱신(R-10). 종료 막대는 Day 1이 될 수 없다 | 코드 확인 |
| R-10 | 압박 상태(`uptrend_status`) | 압박 원인: 유효 분산일 ≥ 5, FTD 이후 한 번이라도 SMA50 위로 마감한 뒤 SMA50 아래 마감, FTD 저점 아래 첫 마감(한 번만). `confirmed`에서 원인이 하나라도 있으면 `under_pressure`. `under_pressure`에서 유효 분산일 < 5이고 종가 > SMA50이면 `confirmed`로 복귀, 아니면 원인 목록을 갱신하고 비면 `awaiting_recovery`. SMA50은 재생 시작 후 50막대가 있어야 계산된다 | 코드 확인 |
| R-11 | 신고가 재개 | `correction` 국면의 모든 막대, 그리고 `rally` 국면에서 FTD로 확인되지 않은 모든 막대(실패·만료 막대와 평범한 랠리 막대 포함)에서 종가가 기준 종가보다 크면 FTD 없이 `confirmed`(`UPTREND_RESUMED`). 기준: `pre_correction_high` = 조정을 잰 고점 종가, `52w` = 직전 252세션 최고 종가(재생 시작 후 252세션 전에는 비활성), `replay_high` = 가져온 이력에서 현재 막대 직전까지의 최고 유효 종가(재생 시작 전 막대 포함, 현재 막대는 처리 뒤 반영), `off` = 비활성. 재개 시 실패 기준 저점은 진행 중 랠리의 고정 기준 저점, 없으면 구간 최저 장중 저점. FTD 저점 원인은 적용하지 않는다 | 코드 확인 |
| R-12 | 환경변수 검증 | `FTD_CORRECTION_DD_COUNT`는 정수 6~10, `FTD_CORRECTION_MIN_DRAWDOWN_PCT`는 0~9.99, `FTD_RESUME_NEW_HIGH`는 4개 값 중 하나. 아니면 경고·기본값. 효과값은 `cycle.parameters`에 기록 | 코드 확인 |
| R-13 | 국면 → 지수 상태 | `uptrend_or_none` → `NO_SIGNAL`(`market_status` null). `correction` → 마지막 진입 라벨(`CORRECTION`·`RALLY_FAILED`·`FTD_INVALIDATED`), `market_in_correction`. `rally` → Day 1~3 `RALLY_ATTEMPT`, 4 이상 `FTD_WINDOW`, `market_in_correction`. `confirmed` → `FTD_CONFIRMED` 또는 `UPTREND_RESUMED`, 상태가 confirmed면 `confirmed_uptrend` 아니면 `uptrend_under_pressure` | 코드 확인 |
| R-14 | 종합 상태 | 둘 다 `FTD_CONFIRMED` → `FTD_CONFIRMED`·dual true. 하나만 → `FTD_CONFIRMED`. 아니면 하나라도 `UPTREND_RESUMED` → `UPTREND_RESUMED`. 아니면 `FTD_WINDOW` > `RALLY_ATTEMPT` > `FTD_INVALIDATED` > `CORRECTION` > `RALLY_FAILED` > `NO_SIGNAL` 순으로 둘 중 앞선 것. `ftd_index`는 확인 지수(`Both` 가능), 없고 종합이 `FTD_INVALIDATED`면 무효화된 지수. 한 지수라도 공백이면 종합 `NO_SIGNAL`, dual false, `ftd_index` null | 코드 확인 |
| R-15 | 종합 `market_status` | 공백이면 null. 종합이 `FTD_CONFIRMED`/`UPTREND_RESUMED`면 어느 지수라도 `confirmed_uptrend`일 때 그것, 아니면 `uptrend_under_pressure`. 그 외에는 어느 지수라도 `market_in_correction`이면 그것, 아니면 null | 코드 확인 |
| R-16 | FTD 수명 점검 | 지수 상태가 `FTD_CONFIRMED`/`FTD_INVALIDATED`면 FTD 막대부터 끝까지 본다. FTD 저점 아래 첫 종가 = 경고, 기준 저점 미만 장중 저점 = 무효화(같으면 유지). 구간에 무효 close/low가 있거나 기준 저점이 없으면 그 지수를 `NO_SIGNAL`·공백으로 바꾼다 | 코드 확인 |
| R-17 | FTD 이후 점검 | FTD 출처 선택: FTD를 감지한 지수 중 `FTD_INVALIDATED`가 아닌 첫 지수(S&P 우선). 없으면 어느 지수도 랠리·FTD·재개 상태가 아닐 때만 실패한 FTD를 쓴다. 공백이 없으면 FTD 이후 최대 5세션 분산일(하락 ≤ −0.2%, 거래량 > 기준 세션; 무효 막대나 기준 없음 → 공백)과 R-16 무효화를 다시 계산한다. 공백이면 종합 `NO_SIGNAL`. 무효화면 종합 `FTD_INVALIDATED`(종합이 `UPTREND_RESUMED`이면 유지) | 코드 확인 |
| R-18 | 품질 점수 | 어느 지수든 공백 → 0, `Unavailable: data gap`. FTD 출처 없음 → 0, `No FTD`. 점검 결과 공백·무효화 여부 불명 → 0, 공백. 그 외 가산(C-07): 기본(Day 4~7 60, 8~10 50, 그 외 40) + 상승률 등급(15/10/5) + 50일 평균 대비 거래량 10 + 두 지수 확인 15 + FTD 이후 분산일(없음 +10, 가장 이른 날 1~2일째 −30, 3일째 −15, 4일째 이후 −5, 2개 이상이면 추가 −20, 관찰 0일은 0) → 0~100 자름. 무효화면 0, `Failed/Invalidated`. FTD 저점 경고면 상한 59와 신호 `FTD under pressure`. 신호 구간 80 Strong / 60 Moderate / 40 Weak / 그 외 Very weak. 점수 공백이면 종합 상태를 `NO_SIGNAL`로 바꾼다 | 코드 확인 |
| R-19 | 파워 트렌드 | S&P 최근 80세션으로 21EMA > SMA50, SMA50이 5세션 전보다 높음, 종가 > 21EMA. 50세션 미만이면 false, 무효 close가 있으면 null. 품질 점수와 상태에 영향 없음 | 코드 확인 |
| R-20 | 최종 `market_status` 보정 | 공백이거나 종합이 `NO_SIGNAL`이면 null, 종합이 `FTD_INVALIDATED`면 `market_in_correction` | 코드 확인 |
| R-21 | 다운스트림 | exposure-coach: `quality_score.total_score`를 0~100으로 잘라 가중치 0.05 입력으로, `market_state.market_status`를 노출 상한 overlay로 쓴다(공백·`NO_SIGNAL`이면 overlay 없음). overlay는 `ftd_invalidation.days_since_ftd`, 지수별 `market_status`·`cycle.pressure_reasons`도 읽는다. stanley-druckenmiller는 `market_state`, `quality_score`, `post_ftd_distribution`, `ftd_invalidation.days_since_ftd`를 읽는다 | 코드 확인 |
| R-22 | B 수집 | 심볼마다 (lookback + 5)세션 요청. 요금제 제한 응답이면 그 심볼을 건너뛰고 기록, 빈 응답이면 건너뜀. 남은 심볼이 0개면 종료 코드 1. `--as-of` 날짜가 일봉에 없으면 `ValueError`가 잡히지 않고 프로세스가 오류로 끝난다. 남은 이력이 max(lookback, MA 기간, 만료+2)보다 짧으면 `insufficient_lookback` 플래그만 단다 | 코드 확인 |
| R-23 | B 분산일 판정 | 평가 세션부터 과거로 각 세션 i: i와 i+1의 종가·거래량이 양수이고 기준 세션 거래량이 양수일 때, 종가 변화율 ≤ −0.2%(+1e-12)이고 거래량 > 기준 거래량이면 분산일(나이 = i). 당일 거래량 NaN은 양수 검사(`v <= 0`)를 통과해 skipped에 기록되지 않고, 이후 비교가 거짓이라 조용히 분산일 아님으로 처리된다. 이후 세션(DD 당일 제외, 만료 창 안)의 고가(설정 시 종가)가 DD 종가×1.05 이상이면 `invalidated`, 아니면 나이 > 25면 `expired`, 아니면 `active` | 코드 확인 |
| R-24 | B 창별 개수 | d5/d15/d25 = 나이 ≤ 5/15/25인 `active` 분산일 수(경과 세션 기준이라 각각 6/16/26세션을 본다) | 코드 확인 |
| R-25 | B 지수 위험 등급 | MA 필터: 평가일 종가가 21EMA와 50SMA **둘 다** 아래면 `market_below_21ema_or_50ma` true, 하나라도 계산 못 하면 null. 등급(C-11): d25 ≥ 6 또는 d15 ≥ 4 → SEVERE, MA 아래이고 d25 ≥ 5 → SEVERE, d25 ≥ 5 또는 d15 ≥ 3 또는 d5 ≥ 2 → HIGH, d25 ≥ 3 → CAUTION, 그 외 NORMAL. MA가 null이면 MA 승격만 건너뛴다 | 코드 확인 |
| R-26 | B 종합 등급 | 하나라도 SEVERE → SEVERE. QQQ HIGH → HIGH. QQQ NORMAL·SPY HIGH → HIGH. QQQ CAUTION·SPY CAUTION/HIGH → HIGH. 그 외 최댓값. 심볼 이름 `QQQ`·`SPY`로 찾는다 | 코드 확인 |
| R-27 | B 노출 권고 | 종합 등급 → 상품별 표(C-12)의 행동·목표 노출·트레일링 스톱 상한(기준값과 min). TQQQ는 HIGH/SEVERE에 대안 행동. 무효 종가·비유한 산술·비유한 MA가 있으면 목표 노출이 현재보다 클 때 현재 노출로 묶고 `AVOID_NEW_ADDS` | 코드 확인 |
| R-28 | B 출력의 소비자 | 다른 skill·workflow가 IBD 모니터 JSON을 읽지 않는다 | 코드 확인 |

- 불변식: (A) 같은 입력 이력과 같은 환경변수면 같은 상태가 나온다(재생은 결정적이고 시계는 평가일 절단에만 쓴다). 상태 변화는 정의된 사건(조정 진입, Day 1, 실패, 만료, FTD, 무효화, 종료, 재개)에서만 일어난다. 품질 점수는 항상 정수다. (B) 등급은 d5/d15/d25와 MA 필터만의 함수다.
- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-01, R-22 | FMP 일봉이 항상 최신이 앞인가. A는 그대로 뒤집고, B는 그 순서를 가정한다(정렬 없음). A는 역순을 공백으로 잡지만 B는 잡지 않는다 | B에서 오름차순이 오면 "평가 세션"이 가장 오래된 날이 된다 | FMP 문서 또는 실제 응답 |
| U-02 | R-03, R-07 | ^IXIC·^GSPC의 FMP 거래량이 실제 거래량인가, 0이 오는 날이 있는가 | A는 거래량 0을 무효로 보아 공백·재생 재시작을 만든다. 0이 흔하면 상태가 자주 공백이 된다 | FMP 응답 확인 |
| U-03 | R-07 | pandas-market-calendars의 XNYS 이른 마감 목록이 어떤 해까지 정확한가 | 이른 마감 판정이 틀리면 FTD·분산일 거래량 기준이 바뀐다 | 라이브러리 버전·문서 |

- 확인 한계: 스크립트를 실행하지 않았다. IBD의 실제 FTD·분산일 정의는 레포 주석이 "uncalibrated model choices"라고 적은 부분이 있어(`rally_tracker.py` 상수 주석) IBD 원문과 대조하지 않았다.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/ftd-detector/scripts/rally_tracker.py:L64-L163` `MarketState`, 상수, `resolve_parameters` | 상태 값, 임계 상수, 환경변수 해석 | R-04~R-12 |
| C-02 | `skills/ftd-detector/scripts/rally_tracker.py:L200-L214` `_at_least`, `_upper_half` | 포함 비교 허용오차, 범위 상위 50% | R-04~R-06 |
| C-03 | `skills/ftd-detector/scripts/rally_tracker.py:L245-L764` `_Replay` | 국면별 step, 재개, Day 1, 실패·만료, 확인, 분산일·압박·종료, 상태·IBD 단계 매핑 | R-04~R-11, R-13 |
| C-04 | `skills/ftd-detector/scripts/rally_tracker.py:L863-L1084` `analyze_single_index`, `_combined_market_status`, `get_market_state` | 공백 처리·재생 시작점, 수명 점검 연결, 종합 우선순위 | R-03, R-14, R-15 |
| C-05 | `skills/ftd-detector/scripts/session_sequence.py:L37-L76` `normalize_sessions` | 중복·역순·미래 처리 | R-02 |
| C-06 | `skills/ftd-detector/scripts/ftd_lifecycle.py:L6-L69` | 경고·무효화 판정, FTD 출처 선택 | R-16, R-17 |
| C-07 | `skills/ftd-detector/scripts/post_ftd_monitor.py:L41-L144`, `skills/ftd-detector/scripts/post_ftd_monitor.py:L239-L485` | FTD 이후 분산일, 품질 점수 가산·상한·공백 | R-17, R-18 |
| C-08 | `skills/ftd-detector/scripts/post_ftd_monitor.py:L502-L625` `assess_post_ftd_health` | 출처 선택 후 재계산, 종합 상태·상태 보정 순서 | R-17, R-18, R-20 |
| C-09 | `skills/ftd-detector/scripts/_market_calendar.py:L365-L408` `previous_full_session_index` | 거래량 기준 세션 | R-07 |
| C-10 | `skills/ibd-distribution-day-monitor/scripts/distribution_day_tracker.py:L24-L194` | 분산일 판정·무효화·만료·창별 개수 | R-23, R-24 |
| C-11 | `skills/ibd-distribution-day-monitor/scripts/risk_classifier.py:L10-L58`, `skills/ibd-distribution-day-monitor/scripts/ibd_monitor.py:L171-L217` `_compute_ma_filters` | 지수 등급, 종합 등급, MA 필터 | R-25, R-26 |
| C-12 | `skills/ibd-distribution-day-monitor/scripts/exposure_policy.py:L10-L71`, `skills/ibd-distribution-day-monitor/scripts/ibd_monitor.py:L552-L574` | 상품별 노출 표, 불완전 가격 증거 처리 | R-27 |
| C-13 | `skills/ibd-distribution-day-monitor/config/default.yaml:L4-L46`, `skills/ibd-distribution-day-monitor/scripts/ibd_monitor.py:L133-L168` | 기본 설정과 설정 키 → 규칙 객체 | R-22~R-25 |

### 1.6 수락 사례

출처: 모두 구현에서 도출(실행하지 않음). 가격 경로는 오래된 순.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-04, R-13 | 고점 뒤 하락 마감 3번 이상, 종가가 고점보다 3% 이상 낮아짐. 진입 막대와 다음 막대 모두 더 낮은 종가로 범위 하위 50% 마감 | 지수 상태 `CORRECTION`, `market_status` `market_in_correction` |
| T-02 | R-05, R-06, R-13 | T-01 뒤 전일보다 높은 종가(Day 1), 이어 두 막대가 기준 저점 위 | `RALLY_ATTEMPT`, `current_day_count` 3 |
| T-03 | R-06, R-08 | Day 5에 +1.6%, 거래량이 전일보다 많음 | `FTD_CONFIRMED`, `gain_tier` recommended, `ftd_day_number` 5 |
| T-04 | R-06 | Day 5에 +1.6%지만 거래량이 전일 이하, Day 11까지 조건을 못 채움 | Day 11 막대에서 `RALLY_FAILED`, `end_reason` expired, 그 막대는 Day 1이 아님 |
| T-05 | R-06 | Day 3에 장중 저점이 기준 저점보다 1틱 낮음 / 정확히 같음 | `RALLY_FAILED`(undercut) / 랠리 유지 |
| T-06 | R-09, R-13, R-17 | 한 지수만 FTD 확인, 다른 지수는 `CORRECTION`. 그 뒤 FTD 지수의 장중 저점이 FTD 당시 기준 저점 아래 | 지수 `FTD_INVALIDATED`, 품질 점수 0 `Failed/Invalidated`, 종합 `market_status` `market_in_correction` |
| T-07 | R-10 | FTD 후 첫 종가가 FTD 막대 저점 아래, 그 막대의 장중 저점은 FTD 당시 기준 저점 이상 | `uptrend_under_pressure`, 사유 `ftd_low_close_breach`, 품질 점수 ≤ 59, 신호 `FTD under pressure` |
| T-08 | R-11, R-12 | 조정 중 종가가 조정 직전 고점 종가를 넘음, 환경변수 미설정 | `UPTREND_RESUMED`, `quality_score.signal` `No FTD`. `FTD_RESUME_NEW_HIGH=off`면 재개 검사가 빠지고, 그 막대가 무장 상태면 Day 1이 되어 `RALLY_ATTEMPT`(만료 직후 무장 해제 상태면 `correction` 국면 유지) |
| T-09 | R-12 | `FTD_CORRECTION_DD_COUNT=12` | stderr 경고, `cycle.parameters.correction_dd_count` 6 |
| T-10 | R-14 | S&P `FTD_CONFIRMED`, 나스닥 `RALLY_ATTEMPT` | 종합 `FTD_CONFIRMED`, dual false, `ftd_index` S&P 500 |
| T-11 | R-03, R-14, R-18 | 나스닥 최근 60세션 안 한 막대 volume 누락 | 나스닥 `data_gap`, 종합 `NO_SIGNAL`, `market_status` null, 품질 점수 0 `Unavailable: data gap` |
| T-12 | R-02 | 같은 날짜 두 행, 값이 다름 | 그 지수 공백, `error`에 날짜 |
| T-13 | R-18 | Day 6 FTD, +2.1%, 50일 평균 이상 거래량, 두 지수 확인, 이후 5세션 분산일 없음 | 100에서 자른 값, `Strong FTD` |
| T-14 | R-23, R-24 | 평가일 0.5% 하락·거래량 증가 | 나이 0 분산일, d5/d15/d25 모두 1 이상, `is_distribution_day_today` true |
| T-15 | R-23 | 나이 10 분산일 뒤 이후 세션 고가가 그 종가×1.05 이상 | 그 분산일 `invalidated`, 개수에서 빠짐 |
| T-16 | R-25 | d25 5, 종가가 21EMA 아래이고 50SMA 위 | MA 승격 없음, HIGH |
| T-17 | R-26, R-27 | QQQ CAUTION, SPY CAUTION, 상품 TQQQ, 현재 노출 100, 기본 스톱 10 | 종합 HIGH, `REDUCE_EXPOSURE`, 목표 50, 차이 −50, 스톱 5, 대안 `SWITCH_PARTIAL_TO_QQQ` |

## 2부. 근거

### 2.1 요구사항별 근거 feature map

| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/ftd-detector/scripts/ftd_detector.py:L36`, `skills/ftd-detector/scripts/ftd_detector.py:L84-L124`, `skills/ftd-detector/scripts/ftd_detector.py:L237-L258` | 본문 읽음. yfinance 대체 경로 없음: `grep -n "yfinance" skills/ftd-detector/scripts/fmp_client.py skills/ibd-distribution-day-monitor/scripts/fmp_client.py` 0건(동적 import 가능성은 이 두 파일 범위에서 없음) |
| R-02 | C-05, `skills/ftd-detector/scripts/ftd_detector.py:L134-L139`, C-04(`rally_tracker.py:L898-L909`) | 본문 읽음 |
| R-03 | C-04(`rally_tracker.py:L911-L953`), `skills/ftd-detector/scripts/rally_tracker.py:L169-L176` `bar_gaps` | 본문 읽음 |
| R-04 | C-03 `_step_uptrend`, `_qualifies`, `_enter_correction`(`rally_tracker.py:L328-L364`) | 본문 읽음 |
| R-05 | C-03 `_step_correction`, `_start_day1`(`rally_tracker.py:L367-L391`, `rally_tracker.py:L437-L465`) | 본문 읽음 |
| R-06 | C-03 `_step_rally`, `_fail`, `_restart_segment`(`rally_tracker.py:L468-L549`) | 본문 읽음. 재개 검사는 실패 분기 `L486`과 만료 블록 밖 `L536`에서 호출되어 FTD 확인(`L521-L522` return) 외 모든 막대에서 실행된다. `L471-L473` 주석의 "실패·만료 직후"는 평범한 랠리 막대를 빠뜨려 본문보다 좁다. module docstring(L19-L36)과 일치 |
| R-07 | C-09, `skills/ftd-detector/scripts/rally_tracker.py:L290-L299`, `skills/ibd-distribution-day-monitor/scripts/distribution_day_tracker.py:L43-L48` | 본문 읽음. 달력 내부(`is_early_close`)는 열지 않음 |
| R-08 | C-03 `_confirm`(`rally_tracker.py:L551-L597`) | 본문 읽음 |
| R-09 | C-03 `_step_confirmed`, `_end_uptrend`, `_invalidate_ftd`(`rally_tracker.py:L600-L654`, `rally_tracker.py:L691-L744`) | 본문 읽음. 상수 주석이 "uncalibrated model choices, not verified IBD rules"라고 적는다(`rally_tracker.py:L87-L89`) |
| R-10 | C-03 `_update_status`(`rally_tracker.py:L656-L689`), `sma`(`rally_tracker.py:L301-L305`) | 본문 읽음 |
| R-11 | C-03 `_new_high_reference`, `_maybe_resume`, `_resume`(`rally_tracker.py:L393-L435`), 호출 위치 `rally_tracker.py:L377`, `L486`, `L536`, `replay_max` 갱신 `rally_tracker.py:L251-L252`, `L322` | 본문 읽음. `_resume` `L420`의 `phase != "rally"` 분기가 랠리 중 재개면 고정 기준 저점을, 실패·만료 뒤(국면이 이미 `correction`)면 새 구간 저점을 쓴다 |
| R-12 | C-01 `resolve_parameters`, `skills/ftd-detector/scripts/rally_tracker.py:L937` | 본문 읽음. `analyze_single_index` 호출마다 다시 읽는다 |
| R-13 | C-03 `state`, `market_status`(`rally_tracker.py:L747-L764`) | 본문 읽음 |
| R-14 | C-04 `get_market_state`(`rally_tracker.py:L1016-L1072`) | 본문 읽음 |
| R-15 | C-04 `_combined_market_status`(`rally_tracker.py:L969-L980`) | 본문 읽음 |
| R-16 | C-06 `assess_lifecycle`, C-04(`rally_tracker.py:L958-L965`) | 본문 읽음 |
| R-17 | C-06 `select_ftd_source`, C-07 `count_post_ftd_distribution`, C-08 | 본문 읽음 |
| R-18 | C-07 `calculate_ftd_quality_score`, `_unavailable`, C-08(`post_ftd_monitor.py:L607-L617`) | 본문 읽음. 함수 docstring(`post_ftd_monitor.py:L243-L249`)은 범위 밖 기본점 40, 분산일 2개 이상 −20, 경고 상한 59, 무효화 → 0을 적지 않는다. 본문을 따랐다 |
| R-19 | `skills/ftd-detector/scripts/post_ftd_monitor.py:L152-L236`, C-08(`post_ftd_monitor.py:L598-L605`) | 본문 읽음 |
| R-20 | C-08(`post_ftd_monitor.py:L619-L623`) | 본문 읽음 |
| R-21 | `skills/exposure-coach/scripts/calculate_exposure.py:L32`, `skills/exposure-coach/scripts/calculate_exposure.py:L263-L282` `extract_ftd_score`, `skills/exposure-coach/scripts/calculate_exposure.py:L504-L573` `apply_market_status_overlay`, `skills/stanley-druckenmiller-investment/scripts/report_loader.py:L210-L228` `_extract_ftd` | 본문 읽음. 상한 값 자체(`calculate_exposure.py:L452-L455`)는 05 노출 게이트 스펙 범위 |
| R-22 | `skills/ibd-distribution-day-monitor/scripts/ibd_monitor.py:L426-L550`, `skills/ibd-distribution-day-monitor/scripts/data_loader.py:L90-L132`, `skills/ibd-distribution-day-monitor/scripts/history_utils.py:L12-L53`, `ibd_monitor.py:L158-L168` | 본문 읽음. `--as-of` 미존재 시 `prepare_effective_history`의 `ValueError`를 `main`이 잡지 않음(`ibd_monitor.py:L507-L522`는 달력 오류만 잡음) |
| R-23 | C-10 `detect_distribution_days`, `enrich_records`, `_find_invalidation_event`, `_has_valid_detection_pair`(`distribution_day_tracker.py:L134-L141`, None·0 이하만 검사), `_has_valid_volume`(`L144-L150`, 기준 세션은 유한성 검사) | 본문 읽음. 설정 키 `invalidation_session_scope`(`default.yaml:L22`)는 `grep -rn "invalidation_session_scope" skills/ibd-distribution-day-monitor/scripts` 0건으로 코드가 읽지 않는다(DD 당일 제외는 코드에 고정). 같은 방법으로 `allow_cached_data`, `allow_switch_to_qqq`, `allow_hedge_recommendation`도 0건 |
| R-24 | C-10 `count_active_in_window`(`distribution_day_tracker.py:L122-L131`) | 본문과 docstring 모두 "age 0..N inclusive" |
| R-25 | C-11 | 본문 읽음. 필드 이름 `market_below_21ema_or_50ma`와 함수 docstring("market_below_21ema_or_50ma")은 "또는"처럼 읽히지만 본문은 둘 다 아래일 때만 true(`ibd_monitor.py:L209-L211`) |
| R-26 | C-11 `combine_index_risks` | 본문 읽음 |
| R-27 | C-12, `skills/ibd-distribution-day-monitor/scripts/ibd_monitor.py:L535-L541` | 본문 읽음 |
| R-28 | — | `grep -rln "overall_risk_level\|ibd_distribution_day_monitor_" skills workflows --include='*.py' --include='*.yaml'`(tests 제외) 결과가 IBD 모니터 자신의 두 파일뿐. 범위 밖: SKILL.md 지시로 Claude가 읽는 경우, `docs/` |
| T-13 | C-07 | 60 + 15 + 10 + 15 + 10 = 110 → 100 |
| T-17 | C-11, C-12 | QQQ CAUTION + SPY CAUTION → HIGH, TQQQ 표 HIGH 행 |

### 2.2 코드 읽는 순서

A: `ftd_detector.py` `main` → `rally_tracker.py` `get_market_state` → `analyze_single_index` → `_Replay.run`과 `_step_*`(국면 이름의 첫 단어로 메서드를 고른다, `rally_tracker.py:L321`) → `post_ftd_monitor.py` `assess_post_ftd_health` → `calculate_ftd_quality_score`. B: `ibd_monitor.py` `main` → `analyze_index` → `distribution_day_tracker.py` → `risk_classifier.py` → `exposure_policy.py`.

### 2.3 비교·재사용 출처

같은 레포 안에 분산일 정의가 세 벌 있다. 02 스펙(market-top-detector)은 정체일을 0.5개로 더하고 직전 행 거래량과 비교하며 5% 반등 무효화가 없다. ftd-detector는 확인된 상승 추세 안에서만 세고, 이른 마감 보정을 하며 25세션 경과 또는 고가 5% 반등으로 만료한다. IBD 모니터는 같은 만료·무효화 규칙을 평가일 기준 창 개수로 센다. FTD 정의도 02 스펙 R-17(1.5%, Day 4~7)과 이 스펙 R-06(1.25%, Day 4~10)이 다르다.

### 2.4 검토 기록

- 방식: 독립 검토(검토자 서브에이전트) + 작성 세션 반영
- 대조한 R-ID: R-01~R-28 전부. 일치: R-01~R-05, R-07~R-10, R-12~R-22, R-24~R-28. 불일치→수정: R-06·R-11(신고가 재개 검사 시점: FTD로 확인되지 않은 모든 랠리 막대에서 실행, `rally_tracker.py:L536`이 만료 블록 밖), R-11(`replay_high`는 현재 막대 직전까지의 최고 종가), R-23(당일 거래량 NaN이 skipped 없이 분산일 아님으로 처리). 수락 사례 T-01~T-17 손계산 대조, 불일치→수정: T-07(입력에 장중 저점 ≥ 기준 저점 명시), T-08(`off` 경로 기대값을 `RALLY_ATTEMPT`로)
- 대조하지 않은 R-ID: 없음
- 재구현: 미수행
