---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
sources:
  - skills/market-breadth-analyzer/scripts/market_breadth_analyzer.py
  - skills/market-breadth-analyzer/scripts/scorer.py
  - skills/market-breadth-analyzer/scripts/csv_client.py
  - skills/market-breadth-analyzer/scripts/history_tracker.py
  - skills/market-breadth-analyzer/scripts/evaluation_coverage.py
  - skills/market-breadth-analyzer/scripts/provenance_contract.py
  - skills/market-breadth-analyzer/scripts/report_generator.py
  - skills/market-breadth-analyzer/scripts/calculators/trend_level_calculator.py
  - skills/market-breadth-analyzer/scripts/calculators/ma_crossover_calculator.py
  - skills/market-breadth-analyzer/scripts/calculators/cycle_calculator.py
  - skills/market-breadth-analyzer/scripts/calculators/bearish_signal_calculator.py
  - skills/market-breadth-analyzer/scripts/calculators/historical_context_calculator.py
  - skills/market-breadth-analyzer/scripts/calculators/divergence_calculator.py
  - skills/uptrend-analyzer/scripts/uptrend_analyzer.py
  - skills/uptrend-analyzer/scripts/scorer.py
  - skills/uptrend-analyzer/scripts/data_fetcher.py
  - skills/uptrend-analyzer/scripts/report_generator.py
  - skills/uptrend-analyzer/scripts/calculators/market_breadth_calculator.py
  - skills/uptrend-analyzer/scripts/calculators/sector_participation_calculator.py
  - skills/uptrend-analyzer/scripts/calculators/sector_rotation_calculator.py
  - skills/uptrend-analyzer/scripts/calculators/momentum_calculator.py
  - skills/uptrend-analyzer/scripts/calculators/historical_context_calculator.py
  - skills/exposure-coach/scripts/calculate_exposure.py
  - skills/exposure-coach/scripts/evaluation_coverage.py
  - skills/exposure-coach/scripts/provenance_contract.py
  - config/provider-contracts/trader-monty/market-breadth-data.v1.json
  - config/provider-contracts/trader-monty/uptrend-ratio-timeseries.v1.json
  - config/provider-contracts/trader-monty/uptrend-sector-summary.v1.json
depends: []
status: ready
---

# 시장 폭·상승 추세 점수 (market-breadth-analyzer + uptrend-analyzer)

> 작성자(TraderMonty)의 공개 CSV(시장 폭 지수 일별 시계열, 업종별 uptrend ratio 시계열·요약)를 받아, 두 skill이 각각 컴포넌트 점수(breadth 6개, uptrend 5개)를 내고 가중 합산해 "높을수록 건강한" 0~100 점수와 구간(zone)·노출 가이드를 JSON으로 낸다.

<!-- 범위: 사용자 승인 범위 "점수 산정 기준, 점수에 필요한 데이터, 점수 내는 과정". markdown 리포트 문구·CLI 출력 포맷·테스트·패키징은 제외. 다운스트림(exposure-coach)이 읽는 JSON 필드는 포함. -->

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

두 skill은 서로 호출하지 않는 독립 CLI다. 같은 모양의 흐름을 따른다.

**A. market-breadth-analyzer (이하 MB)**
1. detail CSV(일별 시장 폭 시계열)를 받아 행마다 타입을 검사하고, 통과한 행만 날짜 오름차순으로 정렬한다. 0행이면 종료 코드 1로 끝난다(R-01, R-02).
2. summary CSV(역사적 평균 peak/trough)를 받는다. 실패하면 빈 map으로 계속한다(R-03).
3. 정렬된 전체 행 하나를 6개 계산기에 똑같이 넘겨 컴포넌트 점수(0~100, 높을수록 건강)와 `data_available`을 받는다(R-05~R-10).
4. `data_available=False`인 컴포넌트를 빼고 남은 가중치를 비례 재분배해 가중 평균을 낸다. 전부 빠지면 50(Neutral)으로 둔다(R-11, R-12).
5. 점수를 5개 zone과 노출 가이드로 매핑한다(R-13). 출력 디렉터리의 점수 이력 파일에 기록하고 최근 추세를 계산한다(R-14).
6. provenance·evaluation_coverage·composite·components를 JSON으로 쓴다(R-15).

**B. uptrend-analyzer (이하 UA)**
1. timeseries CSV(`all` + 업종 11개 worksheet)를 받는다. 쓸 수 있는 `all` ratio가 하나도 없으면 빈 결과가 되고 종료 코드 1로 끝난다(R-20).
2. sector summary CSV를 받는다. 실패해도 계속하고, 일부 계산기가 timeseries 최신 행으로 summary를 다시 만든다(R-21, R-24).
3. 5개 계산기가 각자 필요한 부분 집합(`all` 최신 행, `all` 전체, 업종 summary, 업종 최신 행)으로 점수를 낸다(R-22~R-27).
4. 재분배 없이 고정 가중치로 가중 합을 내고(빠진 컴포넌트는 계산기가 준 기본 50이 그대로 들어간다), 경고 플래그 3개에 따른 감점을 더해 0~100으로 자른다(R-28, R-29).
5. 감점 후 점수로 5단계 zone·7단계 zone_detail·경계 근접도를 정하고, 경고가 있으면 상승 zone의 노출 가이드를 보수적으로 바꾼다(R-30).
6. provenance·evaluation_coverage·composite·components를 JSON으로 쓴다. 이력 파일은 없다(R-31).

### 1.2 범위·통합 지점
- 제공: 미국 주식 시장 전체의 "참여 폭" 건강도 점수 두 종류. MB는 S&P 500 구성 종목 기반 breadth index(200MA·8MA)의 수준·교차·사이클·약세 신호·역사적 위치·가격 괴리를, UA는 약 2,700개 종목의 uptrend ratio와 업종 참여·로테이션·모멘텀·역사적 위치를 본다.
- 제외: markdown 리포트(`report_generator.generate_markdown_report`), 콘솔 출력, MB의 `key_levels`(점수에 쓰이지 않는 참고 수준값), 테스트, 패키징. 차트 이미지 해석(feature map 19행).
- 외부 의존·선행 계약:
  - 네트워크: HTTP GET(timeout 30초)만 한다. 재시도·캐시 파일은 없다. MB는 freshness 확인에 HEAD 요청을 하나 더 보낸다(timeout 10초).
  - 시계: MB freshness의 `days_old`, 두 skill의 `retrieved_at`·파일명 timestamp가 현재 시각에 의존한다. 점수 값 자체는 시계에 의존하지 않는다(R-04).
  - 데이터 제공자 계약(필드·nullable)은 1.3 표와 `config/provider-contracts/trader-monty/*.json`에 있다. 공개 파일이라 API 키는 없다.
- 소유 상태·부작용:
  - MB만 `<output-dir>/market_breadth_history.json`(최대 20개 항목)을 읽고 덮어쓴다. 같은 `data_date`는 덮어쓴다. 이 파일은 점수 계산에 쓰이지 않고 `trend_summary` 출력에만 쓰인다(R-14).
  - 두 skill 모두 `<output-dir>`에 timestamp 이름의 JSON·md 파일을 새로 만든다.
  - 다운스트림 exposure-coach는 이 JSON에서 `evaluation_coverage`(게이트), `composite.composite_score`, strict 모드에서 `data_provenance`를 읽는다. MB·UA의 `composite.data_quality`는 읽지 않는다(그 검사는 레짐 입력 전용, 04 R-21)(R-16).

### 1.3 인터페이스와 데이터 의미

**입력 데이터**

| 데이터 | 출처·필드 | 의미·제약 |
|---|---|---|
| MB detail CSV | 기본 URL은 C-01. 필수 열 10개: `Date`(YYYY-MM-DD), `S&P500_Price`, `Breadth_Index_Raw`, `Breadth_Index_200MA`, `Breadth_Index_8MA`(float, 유한값), `Breadth_200MA_Trend`(int), `Bearish_Signal`, `Is_Peak`, `Is_Trough`, `Is_Trough_8MA_Below_04`(bool: true/1/yes, false/0/no, 대소문자 무시) | 1행 = 1거래일. breadth index는 0~1 비율. 행 수 제한 없이 전체 이력을 다 쓴다(계약 기록 시점 2,512행). `S&P500_Price` 값은 SPY 가격이다(CLI가 기본 URL일 때 instrument를 `SPY`, proxy `S&P 500 / ^GSPC`로 표시). `Breadth_200MA_Trend`는 1/-1 외에 0도 나온다(계약 fixture 첫 행) |
| MB summary CSV | 기본 URL은 C-01. 열 `Metric`, `Value`. 점수에 쓰는 metric은 `Average Peaks (200MA)`, `Average Troughs (8MA < 0.4)` 둘 | 없으면 경고만 하고 historical_percentile의 보정을 건너뛴다 |
| UA timeseries CSV | URL 고정(C-07). 필수 열 `worksheet, date, count, total, ratio, ma_10, slope, trend` | worksheet는 `all`과 `sec_*` 11개(C-07). ratio = 상승 추세 종목 비율(0~1). ma_10·slope·trend는 빈 값 허용(계약상 live 행에서 ma_10 1,431건, slope 1,590건 비어 있음). trend 값은 `up`/`down`/`neutral`. 2023-08 이후 |
| UA sector summary CSV | URL 고정(C-07). 필수 열 `Sector, Ratio, 10MA, Trend, Slope, Status` | 업종별 최신 스냅숏 1행. Sector는 표시 이름(예: `Technology`). Trend는 `Up`/`Down` |

**CLI 옵션(점수·출력에 영향 주는 것)**

| skill | 옵션 | 기본값 | 효과 |
|---|---|---|---|
| MB | `--detail-url` | C-01 기본 URL | 기본값과 다르면 provenance provider가 `custom-csv`, divergence의 instrument가 `custom`/`unknown`이 된다. 점수 계산식은 같다 |
| MB | `--summary-url` | C-01 기본 URL | historical_percentile 보정 기준값의 출처 |
| MB | `--output-dir` | `reports` | 이력 파일 위치. 바꾸면 이력이 새로 시작돼 `trend_summary`가 달라진다 |
| MB, UA | `--run-id` | 없으면 uuid4 hex | provenance `run_id`. exposure-coach strict 모드는 이 값이 자기 `--run-id`와 같아야 받는다 |
| UA | `--output-dir` | `reports/` | 출력 위치만 |

UA에는 URL 옵션이 없다. MB의 freshness 임계(5일)는 CLI로 바꿀 수 없다.

**출력 JSON 중 점수 필드** (방향: 둘 다 100 = 건강)

| 경로 | 타입·범위 | 의미 |
|---|---|---|
| `composite.composite_score` | float, 0~100, 소수 1자리 | MB: 재분배 가중 평균. UA: 감점 후 값 |
| `composite.zone` | string | MB: `Strong/Healthy/Neutral/Weakening/Critical`. UA: `Strong Bull/Bull/Neutral/Cautious/Bear` |
| `composite.exposure_guidance` | string | zone별 권장 주식 비중 문자열(예: MB `"75-90%"`). UA는 경고 overlay로 바뀔 수 있다 |
| `composite.data_quality` | map: `available_count`, `total_components`, `label`, `missing_components` | 가용 컴포넌트 수. exposure-coach는 MB·UA의 이 값을 읽지 않는다(`0 < available_count <= total_components` 검사는 레짐 입력에만 적용, 04 R-21) |
| `composite.component_scores.<key>` | map: `score`, `weight`, `weighted_contribution`, `label` (MB는 `effective_weight`, `data_available` 추가) | 컴포넌트별 기여 |
| `composite.strongest_*` / `weakest_*` | map: `component`, `label`, `score` | MB는 `strongest_health`/`weakest_health`(가용 컴포넌트만), UA는 `strongest_component`/`weakest_component`(가용 여부 무관) |
| MB `composite.excluded_components` | list of label | 재분배에서 뺀 컴포넌트 |
| UA `composite.composite_score_raw`, `warning_penalty`, `warning_penalty_breakdown`, `active_warnings`, `zone_detail`, `zone_proximity` | 1.4 R-29, R-30 | 감점 전 점수와 감점 내역, 7단계 zone, 경계 거리 |
| `components.<key>` | 계산기 반환 map 전체 | `score`, `signal`, `data_available`과 계산 중간값 |
| `evaluation_coverage` | map: `schema_version`(`"1.0"`), `universe_size`, `evaluated`, `not_evaluated`, `not_evaluated_reasons`, `verdict`(`complete/partial/not_evaluable`) | MB: detail CSV 행 단위. UA: worksheet 12개 단위. exposure-coach는 `verdict == "complete"`가 아니면 입력 전체를 버린다 |
| `data_provenance` | map: schema 1.0 필수 필드 + `run_id`, `scope`, `auxiliary_sources` | `as_of` = MB detail 마지막 행 `Date` / UA `all` 최신 행 `date`. 품질 플래그 4개는 항상 false |
| MB `trend_summary` | map: `delta`, `direction`(`improving/deteriorating/stable`), `entries` | 이력 파일 최근 5개 기준 |
| MB `metadata.data_freshness` | map: `is_fresh`, `latest_date`, `days_old`, `last_modified`, `warning` | 경고용. 점수에 영향 없음 |

컴포넌트 key — MB: `breadth_level_trend, ma_crossover, cycle_position, bearish_signal, historical_percentile, divergence`. UA: `market_breadth, sector_participation, sector_rotation, momentum, historical_context`.

### 1.4 행동 규칙과 남은 질문

**MB 데이터 수집·검증**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | detail CSV 요청 실패(HTTP 오류·네트워크), CSV 파싱 불가, 필수 열 누락 | 빈 목록을 돌려주고 CLI는 stderr에 오류를 쓰고 종료 코드 1. 보고서·이력 파일을 쓰지 않는다. 헤더 이름 앞뒤 공백과 BOM은 비교 전에 지운다 | 코드 확인 |
| R-02 | detail CSV의 개별 행에서 값 누락, 날짜 형식 불일치(엄격 YYYY-MM-DD), float이 NaN/Infinity, bool 값이 허용 목록 밖, int 변환 실패 | 그 행만 건너뛰고 `invalid_data`로 coverage에 기록한다. 나머지 행으로 계속한다. 통과 행이 0이면 R-01과 같이 종료. 통과 행은 `Date` 문자열 오름차순 정렬. 같은 날짜 중복은 제거하지 않는다 | 코드 확인 |
| R-03 | summary CSV 요청·파싱 실패, 필수 열 누락 | 빈 map으로 계속한다. `Metric`·`Value`가 없는 잘린 행은 건너뛴다. 필수 metric 2개가 없으면 경고만 | 코드 확인 |
| R-04 | freshness 판정 | 마지막 행 날짜와 현재 로컬 날짜의 달력 일수 차가 5 이하면 `is_fresh=true`. HEAD 요청의 `Last-Modified`는 표시용이고, 실패하면 "Degraded" 경고만 붙는다. HEAD는 `--detail-url`이 아니라 항상 기본 URL로 간다. 어떤 결과도 점수·zone을 바꾸지 않는다 | 코드 확인 |

**MB 컴포넌트 점수** (모두 마지막 행 = 최신. "5일 전" = 끝에서 6번째 행, 즉 5행 전)

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-05 | breadth_level_trend (가중 0.25) | 8MA 수준 점수(구간표 C-02)×0.7 + 200MA trend 점수(`Trend == 1`이면 80, 그 밖(-1, 0)은 20)×0.3을 반올림한 뒤, 5행 전 8MA 대비 방향 보정을 더하고 0~100으로 자른다. 보정: 하락이고 8MA>0.60이면 -10, 하락이고 8MA<0.40이면 +5, 상승이고 8MA<0.60이면 +5, 같으면(flat) 0. 행이 6개 미만이면 보정 0. 행이 0이면 50·`data_available=False` | 코드 확인 |
| R-06 | ma_crossover (가중 0.20) | gap = 8MA − 200MA를 구간표(C-02)로 점수화. 8MA가 5행 전보다 크면 rising, 같거나 작으면 falling. gap<0이고 rising이면 +10, gap>0이고 falling이면 -10, gap==0이면 0. 0~100으로 자른다. 행이 6개 미만이면 50·`data_available=False` | 코드 확인 |
| R-07 | cycle_position (가중 0.20) | 최근 120행(부족하면 전부)을 끝에서부터 훑어 처음 만나는 `Is_Peak`(PEAK) 또는 `Is_Trough`/`Is_Trough_8MA_Below_04`(TROUGH)를 찾는다. 같은 행에 둘 다 있으면 PEAK가 이긴다. 경과 행 수(≤20, ≤60, 그 밖)와 5행 전 대비 8MA rising 여부로 점수표(C-03)를 고른다. TROUGH 행 자체의 `Is_Trough_8MA_Below_04`가 참이면 +10. 0~100으로 자른다. **표식이 없으면 점수 50이지만 `data_available=False`가 되어 합산에서 빠진다.** 행이 10개 미만이면 50·`data_available=False` | 코드 확인 |
| R-08 | bearish_signal (가중 0.15) | 최신 행의 `Bearish_Signal`과 `Breadth_200MA_Trend`로 base(C-04): 신호 없음·trend 1 → 85, 신호 없음·trend -1 → 50, 신호 있음·trend 1 → 30, **그 밖 전부(신호 있음·trend -1, 그리고 trend 0인 모든 경우) → 10**. 신호가 있으면 8MA>0.50일 때 +15, 8MA<0.25일 때 -5. Pink Zone(trend == -1이고 8MA<200MA)이고 신호가 없으면 -10. 0~100으로 자른다. `pink_zone_days`는 끝에서부터 연속 Pink Zone 행 수(점수에 영향 없음). 행이 0이면 50·`data_available=False` | 코드 확인 |
| R-09 | historical_percentile (가중 0.10) | 전체 행의 8MA 중 현재 8MA보다 **작은** 값의 비율(%)을 구간표(C-05)로 점수화. summary의 avg_peak가 있고 현재 ≥ avg_peak×0.95면 -10, 아니고 avg_trough가 있고 현재 ≤ avg_trough×1.05면 +10(둘 다 해당하면 -10만). 0~100으로 자른다. summary가 비어도 `data_available=True`. 행이 0이면 50·`data_available=False` | 코드 확인 |
| R-10 | divergence (가중 0.10) | 60행 창과 20행 창 각각에서 기준 행 = `rows[-N]`(N행 창이면 N−1행 전, 행이 부족하면 첫 행), 가격 변화율 sp_pct(%)와 8MA 변화량을 구해 판정표(C-06)로 점수화한다. 판정 순서: 강한 약세 괴리 → 보통 약세 괴리 → 강한 강세 괴리 → 보통 강세 괴리 → 거의 평탄(abs(sp_pct)<0.5이고 abs(8MA 변화)<0.01 → 50) → 둘 다 상승 70 → 둘 다 하락(0 포함) 30 → 그 밖 50. 기준 가격 ≤0이면 그 창은 50. 컴포넌트 점수 = 60행 점수×0.6 + 20행 점수×0.4(소수 1자리). `early_warning` = 20행 점수 ≤25이고 60행 점수 ≥50(점수에 영향 없음). 행이 20개 미만이면 50·`data_available=False` | 코드 확인 |

**MB 합산·출력**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-11 | 합산 | 가중치(C-02 `COMPONENT_WEIGHTS`) 중 `data_available=True`인 것만 모아 합이 1이 되게 나눈 effective weight로 가중 평균, 소수 1자리 반올림. 빠진 컴포넌트의 effective weight는 0. 가용성 하한은 없다(1개만 가용해도 그 점수가 곧 composite) | 코드 확인 |
| R-12 | 6개 모두 `data_available=False` | composite 50.0, zone은 `Neutral`로 덮어쓰고 guidance를 "참고값" 문구로 바꾼다. 실제로는 detail 행이 1개 이상이면 R-05·R-08·R-09가 항상 가용이라 CLI 경로에서 이 분기는 나오지 않는다 | 코드 확인(분기) / 추론(CLI에서 도달 불가) |
| R-13 | zone 매핑 | composite ≥80 Strong(노출 90-100%), ≥60 Healthy(75-90%), ≥40 Neutral(60-75%), ≥20 Weakening(40-60%), 그 밖 Critical(25-40%). `data_quality.label`: 6/6 Complete, 4~5 Partial, 그 아래 Limited | 코드 확인 |
| R-14 | 점수 이력 | 이력 파일을 읽어(없거나 깨졌거나 list가 아니면 빈 목록) 같은 `data_date`(detail 마지막 행 날짜) 항목을 지우고 새 항목을 넣은 뒤 `data_date` 순 정렬, 최근 20개만 남겨 덮어쓴다. `trend_summary`는 최근 5개의 첫·끝 composite 차이(소수 1자리)로 >2 improving, < -2 deteriorating, 그 밖 stable. 항목이 2개 미만이면 delta 0·stable | 코드 확인 |
| R-15 | 출력 | JSON 최상위 키: `data_provenance`, `metadata`, `composite`, `components`, `trend_summary`, `key_levels`, `evaluation_coverage`. coverage는 detail CSV의 행 번호별 결과(행 번호 = `csv.DictReader`가 돌려준 데이터 레코드 순번 + 2. 빈 줄은 건너뛰고 따옴표 안 줄바꿈 필드는 한 레코드라 실제 파일 줄 번호와 어긋날 수 있다): 통과 = 평가됨, 행 단위 실패 = `invalid_data`. 하나라도 실패하면 verdict `partial` | 코드 확인 |
| R-16 | 다운스트림(exposure-coach) | `evaluation_coverage`가 있고 verdict가 `complete`가 아니거나 형식이 틀리면 그 보고서를 입력 없음으로 취급한다. 점수는 `composite.composite_score`를 `int()`로 버림해 쓴다. strict 모드(`--require-provenance`)에서는 breadth·uptrend 보고서가 둘 다 있어야 하고(없으면 `"<name> input is required in strict mode"`), `data_provenance.run_id` 일치, `retrieved_at`이 UTC(offset 0)이고 평가 시각 이전, `as_of`(날짜)가 수집 시각을 provenance timezone으로 바꾼 날짜보다 뒤가 아니고 평가 시각(같은 timezone 날짜)으로부터 `--max-age-days`(기본 3) 이내여야 한다. 하나라도 어기면 `parser.error`로 실행이 오류로 끝난다. UA에도 같은 규칙 | 코드 확인 |

**UA 데이터 수집·검증**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-20 | timeseries 요청 실패, 파싱 불가, 필수 열 누락, 또는 `worksheet == "all"` 행 중 유한 ratio가 하나도 없음 | 빈 목록 → CLI 종료 코드 1. 개별 행은 숫자 칸이 비었거나 변환 불가면 그 칸만 None(행은 유지). `count`·`total`은 float을 거쳐 int로 버림 | 코드 확인 |
| R-21 | sector summary 요청·파싱 실패, 필수 열 누락 | 빈 목록으로 계속(경고). 숫자 칸 변환 불가는 None | 코드 확인 |
| R-22 | 하위 집합 추출 | `all` 시계열 = worksheet `all` 행을 date 문자열 오름차순 정렬. 최신 `all` 행 = 그 마지막. 업종 최신 행 = `all`이 아닌 모든 worksheet(빈 이름·`WORKSHEET_TO_DISPLAY`에 없는 이름 포함)별 date가 가장 큰 행. 그래서 summary가 비어 대체 경로(R-24)를 탈 때 미등록 worksheet도 업종으로 들어가 sector_participation의 `total_sectors`가 늘어난다. sector summary 행에는 같은 업종의 timeseries 최신 행 `count`·`total`을 덧붙인다(점수에 영향 없음) | 코드 확인 |
| R-23 | evaluation_coverage (worksheet 12개) | `all`: 최신 행 ratio가 유한값이면 평가됨, 행은 있는데 ratio가 None/NaN이면 `invalid_data`, 행이 없으면 `missing_data`. 업종 11개: summary가 비어 있지 않으면 summary 행 기준(없음 → `missing_data`, ratio 불량 → `invalid_data`), summary가 비어 있으면 timeseries 최신 행 기준 | 코드 확인 |

**UA 컴포넌트 점수**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-24 | summary 대체 | sector_participation·sector_rotation은 summary가 비었고 업종 최신 행이 있으면 업종 최신 행에서 summary를 만든다(Sector = 표시 이름, Trend = 첫 글자 대문자화, Status = ratio >0.37 Overbought / <0.097 Oversold / 그 밖 Normal). **momentum은 대체하지 않는다**(비어 있으면 업종 slope 부분 점수 50) | 코드 확인 |
| R-25 | market_breadth (가중 0.30) | 최신 `all` 행의 ratio를 구간별 선형 보간(C-08)해 base를 얻고, trend가 `up`(대소문자 무시)이고 slope>0이면 +5, `down`이고 slope<0이면 -5. 0~100으로 자르고 정수 반올림. 최신 행이 없거나 ratio가 None이면 50·`data_available=False`. ratio가 NaN이면 None 검사를 통과한다(R-23은 invalid로 센다) | 코드 확인 |
| R-26 | sector_participation (가중 0.25) | Trend가 `up`인 업종 수의 절대 개수 점수(C-09: ≥10 100 … ≤1 0, 업종 총수와 무관)×0.6 + 업종 ratio 최대−최소 spread 점수(C-09 선형 보간, ratio가 모두 None이면 50)×0.4, 정수 반올림. summary도 업종 행도 없으면 50·`data_available=False` | 코드 확인 |
| R-27a | sector_rotation (가중 0.15) | 경기민감 5개, 방어 4개, 원자재 2개 그룹(C-10)의 ratio 단순평균. 민감 또는 방어 평균이 없으면 50·`data_available=False`. 차이(민감−방어)를 선형 보간(C-10)해 base. 원자재 평균이 두 그룹보다 모두 크면 `late_cycle_flag`, 초과분(원자재 − 두 그룹 중 큰 값) >0.10이면 -10, 아니면 -5. 그룹 내부 괴리(C-10: 민감·방어 그룹 각각 모집단 표준편차 >0.08, 또는 max−min >0.20, 또는 다수 trend와 다른 업종이 하나라도 있음)가 하나라도 있으면 `divergence_flag`와 -5. 다수 trend는 up 수 ≥ down 수면 up이며, `neutral`처럼 up·down이 아닌 비어 있지 않은 trend도 반대자로 센다. 그룹 안에 ratio가 있는 업종이 2개 미만이면 그 그룹의 괴리 판정은 항상 거짓. 0~100으로 자르고 정수 반올림 | 코드 확인 |
| R-27b | momentum (가중 0.20) | `all` 시계열에서 None이 아닌 slope만 모아 EMA(span 3, 첫 값 seed) 평활. 마지막 평활값의 점수(C-11 선형 보간)×0.5 + 가속도 점수×0.3 + 업종 slope 양수 비율×100×0.2, 정수 반올림. 가속도 = 평활 slope 최근 10개 평균 − 그 앞 10개 평균(20개 이상일 때), 10~19개면 5 대 5, 10개 미만이면 50(`insufficient_data`). 가속도 구간표 C-11. slope가 하나도 없으면 slope 점수 50. `all` 시계열이 비면 50·`data_available=False` | 코드 확인 |
| R-27c | historical_context (가중 0.10) | `all` 시계열에서 None이 아닌 ratio 목록의 마지막 값을 현재값으로, (작은 값 수 + 같은 값 수×0.5)/전체 ×100을 소수 1자리로 반올림한 percentile을 그대로 점수(정수 반올림)로 쓴다. 값이 2개 미만이면 50·`data_available=False`. `confidence`(표본 수·국면 범위·최근 편향, C-12)는 출력에만 쓰고 점수에 영향 없음 | 코드 확인 |

**UA 합산·출력**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-28 | 합산 | 고정 가중치(C-13)로 가중 합, 소수 1자리 반올림 = `composite_score_raw`. `data_available`은 가중치에 반영하지 않는다(빠진 컴포넌트는 계산기의 50이 그대로 들어간다). `data_availability`는 `data_quality`에만 쓰이고 label은 5/5 Complete, 4/5 Partial, 그 아래 Limited. `historical_data_points` 인자는 받지만 쓰지 않는다 | 코드 확인 |
| R-29 | 경고 감점 | 플래그: `late_cycle` = sector_rotation의 `late_cycle_flag`, `high_spread` = sector_participation spread >0.40, `divergence` = sector_rotation의 `divergence_flag`. 감점 -5/-3/-3을 더하고, 2개 이상 켜지면 +1. composite = raw + 감점을 0~100으로 자르고 소수 1자리. late_cycle·divergence는 sector_rotation 안에서 이미 감점된 뒤 composite에서 한 번 더 감점된다 | 코드 확인 |
| R-30 | zone 매핑 | 감점 후 composite로: ≥80 Strong Bull("Full Exposure (100%)"), ≥60 Bull("Normal Exposure (80-100%)"), ≥40 Neutral("Reduced Exposure (60-80%)"), ≥20 Cautious("Defensive (30-60%)"), 그 밖 Bear("Capital Preservation (0-30%)"). zone_detail 7단계(C-13). zone_proximity = 경계 20/40/60/80 중 가장 가까운 것과의 거리, abs(거리) ≤10이면 `at_boundary`. 경고가 하나라도 있고 zone이 Strong Bull/Bull이면 exposure_guidance를 각각 "Full Exposure with Caution (90-100%)", "Normal Exposure, Lower End (80-90%)"로 바꾼다. zone 자체는 바뀌지 않는다 | 코드 확인 |
| R-31 | 출력 | JSON 최상위 키: `data_provenance`, `evaluation_coverage`, `metadata`, `composite`, `components`. 이력·freshness 판정은 없다 | 코드 확인 |
| R-32 | provenance 생성 실패 | `all` 최신 행이 없으면 `as_of`가 None이 되어 provenance 검증에서 ValueError가 난다. 다만 R-20 때문에 CLI 경로에서는 timeseries가 비면 그 전에 종료된다 | 코드 확인(검증) / 추론(도달 조건) |

- 불변식:
  - 두 skill 모두 모든 컴포넌트 점수와 composite가 0~100 안에 있다(계산기마다 자르기, composite는 가중치 합 1의 볼록 결합 + UA는 자르기).
  - MB에서 `data_available=False`인 컴포넌트의 `score`는 composite에 영향이 없다. UA에서는 영향이 있다(50).
  - 같은 CSV 내용이면 컴포넌트 점수·composite는 같다(시계 의존 없음). MB의 `trend_summary`는 이력 파일 상태에 따라 달라진다.
- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-05, R-08 | 최신 행에서 `Breadth_200MA_Trend == 0`이 실제로 나오는가(계약 fixture에는 2016년 초기 행에만 0이 있다) | 나오면 bearish_signal이 신호 없음에도 10이 되는 원본 동작을 그대로 따를지 판단해야 한다 | live CSV의 최근 구간에서 0 빈도 조회 |
| U-02 | R-27a | live sector summary의 `Trend`가 `Up`/`Down` 외 값(`Neutral`)을 갖는가. 대체 경로(R-24)에서는 timeseries의 `neutral`이 그대로 들어온다 | `neutral` 업종이 하나라도 있으면 divergence 플래그가 켜져 rotation -5와 composite -3이 같이 붙는다 | live sector_summary.csv와 timeseries 최신 trend 분포 확인 |
| U-03 | R-25, R-27a~c | 숫자 칸에 `nan`·`inf` 문자열이 들어오면 UA 계산기는 None 검사만 하므로 NaN이 비교·평균에 들어간다. 실제로 그런 행이 오는가 | NaN이 들어오면 구간 비교가 모두 거짓이 되어 마지막 분기 값으로 떨어진다(R-25는 `max(0, nan)`이 0을 돌려줘 base 0이 된다고 추론) | live CSV에서 nan 문자열 검색, 해당 분기를 실행해 확인 |
| U-04 | R-16 | trader-monty CSV의 `Date`/`date`가 어느 시간대의 거래일인가. provenance는 `America/New_York`로 고정한다 | strict 모드 stale 판정 날짜 경계 | 제공자 저장소 생성 스크립트 확인(외부, 미확인) |

- 확인 한계: 실행하지 않았다(설치·실행 금지). live CSV 내용은 `config/provider-contracts`의 기록(2026-10-24)만 봤다.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/market-breadth-analyzer/scripts/csv_client.py:L22-L43` `DEFAULT_*_URL`, `DETAIL_COLUMNS`, `TIMEOUT`, `REQUIRED_SUMMARY_METRICS` | 데이터 URL·필수 열·타입·필수 metric | R-01~R-03 |
| C-01b | `skills/market-breadth-analyzer/scripts/csv_client.py:L267-L310` `_parse_detail_row`, `_parse_finite_float`, `_parse_bool` | 행 검증 규칙 | R-02 |
| C-02 | `skills/market-breadth-analyzer/scripts/calculators/trend_level_calculator.py:L46-L127`, `skills/market-breadth-analyzer/scripts/calculators/ma_crossover_calculator.py:L38-L93`, `skills/market-breadth-analyzer/scripts/scorer.py:L30-L37` | 8MA 수준표·방향 보정, gap 구간표, MB 가중치 | R-05, R-06, R-11 |
| C-03 | `skills/market-breadth-analyzer/scripts/calculators/cycle_calculator.py:L47-L141` `calculate_cycle_position`, `_find_latest_marker`, `_calculate_score` | 표식 탐색 순서와 경과·방향별 점수표 | R-07 |
| C-04 | `skills/market-breadth-analyzer/scripts/calculators/bearish_signal_calculator.py:L45-L112` | base 표, 맥락·Pink Zone 보정 | R-08 |
| C-05 | `skills/market-breadth-analyzer/scripts/calculators/historical_context_calculator.py:L43-L96` | percentile 정의, 구간표, peak/trough 보정 | R-09 |
| C-06 | `skills/market-breadth-analyzer/scripts/calculators/divergence_calculator.py:L54-L65`, `L122-L188` `_compute_window`, `_score_divergence` | 두 창 결합, 기준 행, 판정 순서·임계값 | R-10 |
| C-06b | `skills/market-breadth-analyzer/scripts/scorer.py:L65-L140`, `L177-L250` `calculate_composite_score`, `_interpret_zone` | 재분배 합산, 전부 불가 분기, data_quality, zone 표 | R-11~R-13 |
| C-06c | `skills/market-breadth-analyzer/scripts/history_tracker.py:L41-L111` | 이력 덮어쓰기·보존 개수·추세 임계 | R-14 |
| C-07 | `skills/uptrend-analyzer/scripts/data_fetcher.py:L21-L48` | URL, 필수 열, worksheet ↔ 표시 이름, Overbought/Oversold 임계 | R-20~R-24 |
| C-07b | `skills/uptrend-analyzer/scripts/uptrend_analyzer.py:L68-L111` `build_worksheet_coverage` | worksheet coverage 판정 | R-23 |
| C-08 | `skills/uptrend-analyzer/scripts/calculators/market_breadth_calculator.py:L55-L125` | ratio 구간 선형 보간, trend 보정 | R-25 |
| C-09 | `skills/uptrend-analyzer/scripts/calculators/sector_participation_calculator.py:L66-L89`, `L140-L185` | 업종 수 점수표, spread 선형 보간, 6:4 결합 | R-26 |
| C-10 | `skills/uptrend-analyzer/scripts/calculators/sector_rotation_calculator.py:L31-L47`, `L78-L123`, `L171-L189`, `L209-L288` | 그룹 구성, 차이 보간, 원자재 감점, 그룹 괴리 판정 | R-27a |
| C-11 | `skills/uptrend-analyzer/scripts/calculators/momentum_calculator.py:L40-L211` | EMA, slope 보간, 가속도 창·구간, 업종 slope 비율 | R-27b |
| C-12 | `skills/uptrend-analyzer/scripts/calculators/historical_context_calculator.py:L39-L185` | percentile 정의, confidence 산정 | R-27c |
| C-13 | `skills/uptrend-analyzer/scripts/scorer.py:L35-L57`, `L89-L124`, `L187-L257`, `L327-L336`, `L341-L410` | UA 가중치, 감점, zone·zone_detail·proximity, 경고 overlay | R-28~R-30 |
| C-14 | `skills/exposure-coach/scripts/evaluation_coverage.py:L58-L65`, `skills/exposure-coach/scripts/calculate_exposure.py:L121-L146`, `L161-L181`, `L48-L95` `_regime_input_is_usable` | 다운스트림이 읽는 필드와 coverage 게이트 | R-16 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | MB detail URL이 404 | 종료 코드 1, 출력 디렉터리에 JSON·이력 파일이 생기지 않는다 |
| T-02 | R-02, R-15 | detail CSV 100행 중 1행의 `Breadth_Index_8MA`가 `nan` | 99행으로 점수가 나오고 `evaluation_coverage`는 universe 100, evaluated 99, reasons `{invalid_data: 1}`, verdict `partial`. exposure-coach는 이 보고서를 입력 없음으로 본다(R-16) |
| T-03 | R-07, R-11 | 최근 120행에 peak/trough 표식이 하나도 없고 나머지 5개 컴포넌트 가용 | cycle_position의 effective weight 0, 나머지 5개 가중치가 합 1로 늘어난다. `excluded_components`에 cycle 라벨, `data_quality.available_count` 5 |
| T-04 | R-07 | 끝에서 3행 전에 `Is_Peak`와 `Is_Trough`가 같은 행에 모두 참 | PEAK로 판정한다 |
| T-05 | R-08 | 최신 행 `Bearish_Signal=false`, `Breadth_200MA_Trend=0`, 8MA ≥ 200MA | base 10, 보정 없음 → 컴포넌트 점수 10 |
| T-06 | R-10 | 행이 25개뿐 | 60행 창 기준 행은 첫 행(24행 전), 20행 창 기준 행은 19행 전 |
| T-07 | R-14 | 같은 날짜 데이터로 두 번 실행 | 이력 파일 항목 수는 늘지 않고 그 날짜 항목이 마지막 실행 값으로 바뀐다 |
| T-08 | R-24, R-27b | UA sector summary 요청 실패 | sector_participation·sector_rotation은 timeseries 업종 최신 행으로 계산되어 `data_available=True`, momentum의 업종 slope 부분 점수는 50 |
| T-09 | R-28 | UA에서 sector_rotation만 `data_available=False` | composite_raw에 50×0.15가 그대로 들어간다. data_quality 4/5 Partial |
| T-10 | R-29, R-30 | UA raw 84, late_cycle·divergence 플래그 켜짐 | 감점 -5-3+1 = -7 → composite 77.0, zone Bull, zone_detail Bull-Upper, exposure_guidance "Normal Exposure, Lower End (80-90%)" |
| T-11 | R-27a | 방어 그룹 업종 4개 ratio가 고르고 trend가 `up` 3개, `neutral` 1개 | `neutral` 업종이 반대자로 잡혀 divergence 플래그가 켜진다 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map

| R-ID / T-ID | 근거 (repo@9d83e78 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/market-breadth-analyzer/scripts/csv_client.py:L98-L115` `fetch_detail_csv`, `L46-L66` `_open_reader`/`_read_csv`, `skills/market-breadth-analyzer/scripts/market_breadth_analyzer.py:L95-L99` | 반환값과 `sys.exit(1)` 확인. 종료가 보고서·이력 쓰기(L227-L285)보다 앞선다 |
| R-02 | C-01b, `skills/market-breadth-analyzer/scripts/csv_client.py:L117-L138` | `(ValueError, KeyError)`만 잡는다. 중복 날짜 제거 코드는 `fetch_detail_csv` 안에 없다(이 함수 본문만 확인) |
| R-03 | `skills/market-breadth-analyzer/scripts/csv_client.py:L141-L182` `fetch_summary_csv` | — |
| R-04 | `skills/market-breadth-analyzer/scripts/csv_client.py:L185-L259` `check_data_freshness`, `_check_last_modified`; 호출 `skills/market-breadth-analyzer/scripts/market_breadth_analyzer.py:L117` | 호출이 `detail_url` 인자를 넘기지 않아 기본값(기본 URL)으로 HEAD. `freshness`는 `metadata`에만 들어가고 `calculate_composite_score` 인자에 없다(L205) |
| R-05 | C-02, `skills/market-breadth-analyzer/scripts/calculators/trend_level_calculator.py:L85-L109` `_direction_modifier` | 모듈 docstring(L15-L17)은 Trend 1/-1만 적지만 본문 L54는 `trend == 1`이 아니면 20 |
| R-06 | C-02 | docstring(L15-L17)은 "falling"만 쓰지만 본문 L48-L49는 같으면 falling |
| R-07 | C-03, `skills/market-breadth-analyzer/scripts/calculators/cycle_calculator.py:L73-L77` | docstring 표(L10-L24)와 본문 차이: ① TROUGH 21-60일·하락 35, 60일 초과·하락 40, PEAK 21-60일·상승 45가 docstring에 없다(본문 L118-L136). ② docstring은 "No marker → 50 (neutral)"이지만 본문은 `data_available = marker_found`라 합산에서 빠진다 |
| R-08 | C-04 | docstring(L13-L17)은 4개 조합만 적는다. 본문 `_base_score`(L103-L112)의 `else`가 trend 0을 모두 10으로 보낸다 |
| R-09 | C-05 | docstring과 일치. `_safe_float`(L99-L104) 실패 시 None → 보정 건너뜀 |
| R-10 | C-06 | docstring(L18-L25)은 "Both rising"을 맨 앞에 두고 거의 평탄 규칙(본문 L179-L180)이 없다. 본문은 괴리 판정이 먼저다. 기준 행 `rows[-actual_lookback]`(L126)은 N−1행 전 |
| R-11, R-12 | C-06b | R-12 도달 불가는 R-05·R-08·R-09 계산기가 행이 1개 이상이면 `data_available=True`를 돌려주는 것(trend_level L66-L69, bearish L86-L89, historical L70-L73)에서 추론 |
| R-13 | C-06b | — |
| R-14 | C-06c, `skills/market-breadth-analyzer/scripts/market_breadth_analyzer.py:L227-L236` | — |
| R-15 | `skills/market-breadth-analyzer/scripts/market_breadth_analyzer.py:L256-L278`, `skills/market-breadth-analyzer/scripts/report_generator.py:L11-L15` `generate_json_report`, `skills/market-breadth-analyzer/scripts/evaluation_coverage.py:L10-L24`, `skills/market-breadth-analyzer/scripts/csv_client.py:L119` | JSON은 `analysis` dict를 그대로 `json.dump` |
| R-16 | C-14, `skills/exposure-coach/scripts/calculate_exposure.py:L915`, `L982-L992`, `skills/exposure-coach/scripts/provenance_contract.py:L145-L204` `validate_handoff`(L155-L164 UTC·as_of 검사), `validate_market_inputs`(L181-L183 필수 입력) | exposure-coach 쪽 소비 규칙은 이 스펙 범위 밖(05 스펙)이고 경계만 적었다. provenance_contract는 MB·UA·exposure-coach 세 사본이 `diff`로 동일함을 확인했다. data_quality 검사(L76-L93)는 `_regime_input_is_usable` 안에만 있고 `extract_breadth_score`·`extract_uptrend_score`는 coverage 게이트 뒤 점수만 읽는다 |
| R-20 | `skills/uptrend-analyzer/scripts/data_fetcher.py:L98-L138` `fetch_timeseries`, `L213-L227`, `L286-L303`, `skills/uptrend-analyzer/scripts/uptrend_analyzer.py:L132-L138` | 요청 실패(L111-L113)는 캐시를 채우지 않고, 파싱·스키마 실패는 빈 캐시를 남긴다. 한 실행 안의 재호출에만 영향 |
| R-21 | `skills/uptrend-analyzer/scripts/data_fetcher.py:L140-L175`, `L230-L242` | — |
| R-22 | `skills/uptrend-analyzer/scripts/data_fetcher.py:L177-L210`, `L51-L80` `build_summary_from_timeseries`, `skills/uptrend-analyzer/scripts/uptrend_analyzer.py:L163-L172`, `skills/uptrend-analyzer/scripts/calculators/sector_participation_calculator.py:L39-L54` | 날짜는 문자열 비교. momentum은 live `sector_summary`만 받으므로(uptrend_analyzer.py:L207) 미등록 worksheet의 영향을 받지 않는다 |
| R-23 | C-07b | — |
| R-24 | `skills/uptrend-analyzer/scripts/data_fetcher.py:L51-L87` `build_summary_from_timeseries`, `skills/uptrend-analyzer/scripts/calculators/sector_participation_calculator.py:L39-L52`, `skills/uptrend-analyzer/scripts/calculators/sector_rotation_calculator.py:L63-L76`, `skills/uptrend-analyzer/scripts/calculators/momentum_calculator.py:L194-L200` | momentum의 대체 부재는 `calculate_momentum`(L19-L86)에 `build_summary_from_timeseries` 호출이 없는 것으로 확인(`rg build_summary_from_timeseries skills/uptrend-analyzer/scripts` 범위) |
| R-25 | C-08 | NaN 경로는 U-03 |
| R-26 | C-09 | 함수 docstring `_score_spread`(L168-L175)는 구간마다 한 값(80, 60, 30)을 적지만 본문은 구간 안 선형 보간. 모듈 docstring "How many of 11 sectors"와 달리 본문은 업종 총수와 무관한 절대 개수 |
| R-27a | C-10 | 모듈 docstring(L22)은 원자재 감점만 적고 그룹 괴리 -5(L120-L123, L224-L225)는 적지 않는다. 업종 2개 미만 분기는 `_analyze_group` L248-L255 |
| R-27b | C-11 | 출력 `acceleration_window`는 실제 창과 무관하게 항상 `"10v10"`(L81) |
| R-27c | C-12 | — |
| R-28 | C-13, `skills/uptrend-analyzer/scripts/uptrend_analyzer.py:L223-L251` | `historical_data_points`는 `calculate_composite_score` 본문(L84-L184)에서 참조되지 않는다(함수 본문만 확인) |
| R-29 | C-13, `skills/uptrend-analyzer/scripts/uptrend_analyzer.py:L240-L244` | 이중 감점은 R-27a의 컴포넌트 감점과 이 composite 감점이 같은 플래그에서 나오는 것으로 확인 |
| R-30 | C-13 | — |
| R-31 | `skills/uptrend-analyzer/scripts/uptrend_analyzer.py:L284-L310`, `skills/uptrend-analyzer/scripts/report_generator.py:L12-L20` | `rg` 패턴 `fresh`, `stale`, `as_of`로 `skills/uptrend-analyzer/scripts/*.py`를 검색해 provenance 외 freshness 판정 없음 |
| R-32 | `skills/uptrend-analyzer/scripts/uptrend_analyzer.py:L153-L159`, `skills/uptrend-analyzer/scripts/provenance_contract.py:L108-L136` | — |
| U-01 | `config/provider-contracts/trader-monty/market-breadth-data.v1.json:L20` | fixture 첫 행 trend 0 |
| U-02 | `config/provider-contracts/trader-monty/uptrend-ratio-timeseries.v1.json` fixture(`trend: "neutral"`), `config/provider-contracts/trader-monty/uptrend-sector-summary.v1.json` fixture(`Up`/`Down`) | fixture는 일부 행만 보존 |

### 2.2 코드 읽는 순서
1. MB: `market_breadth_analyzer.py` `main` → `csv_client.fetch_detail_csv` → 계산기 6개(번호 순) → `scorer.calculate_composite_score` → `history_tracker`.
2. UA: `uptrend_analyzer.py` `main` → `data_fetcher.UptrendDataFetcher` → 계산기 5개 → `scorer.calculate_composite_score`.
3. 두 scorer를 나란히 보면 "빠진 컴포넌트" 처리 차이(R-11 재분배 vs R-28 고정 50)가 가장 큰 설계 차이다.

### 2.3 비교·재사용 출처
- 매크로 레짐(`04-macro-regime.md`)도 빠진 컴포넌트를 재분배하지 않지만 기본 점수가 50이 아니라 0이다.

### 2.4 검토 기록
- 방식: 독립 검토(검토자 서브에이전트) + 작성 세션 반영
- 대조한 R-ID: R-01~R-14, R-20, R-21, R-23~R-26, R-27b, R-27c, R-28~R-32 일치. R-15(coverage 행 번호 정의), R-16(exposure-coach가 MB·UA data_quality를 읽지 않음, strict 필수 입력·UTC·as_of 검사 누락. 1.2·1.3 `composite.data_quality` 행·C-14도 함께 수정), R-22(미등록 worksheet 포함), R-27a(업종 2개 미만이면 괴리 거짓) 불일치→수정. T-01~T-11 일치
- 검토 지적 중 반영하지 않은 것: R-22 지적의 "momentum 분모 증가"는 틀렸다. `calculate_momentum`은 live `sector_summary`만 받고(uptrend_analyzer.py:L207) 대체 summary를 만들지 않으므로 `get_all_sector_latest` 결과가 들어가지 않는다. sector_participation 분모 증가만 반영했다
- 대조하지 않은 R-ID: 없음
- 재구현: 미수행
