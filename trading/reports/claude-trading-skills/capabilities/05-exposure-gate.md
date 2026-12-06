---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
sources:
  - skills/exposure-coach/scripts/calculate_exposure.py
  - skills/exposure-coach/scripts/sector_contract.py
  - skills/exposure-coach/scripts/evaluation_coverage.py
  - skills/exposure-coach/scripts/provenance_contract.py
  - skills/exposure-coach/SKILL.md
  - skills/exposure-coach/references/exposure_framework.md
  - skills/exposure-coach/references/regime_exposure_map.md
  - skills/macro-regime-detector/scripts/scorer.py
  - skills/institutional-flow-tracker/scripts/track_institutional_flow.py
  - skills/pre-trade-discipline-gate/scripts/check_pre_trade_discipline.py
  - scripts/run_market_regime_daily.py
depends: [01-market-breadth-uptrend.md, 02-top-risk.md, 03-ftd-market-status.md, 04-macro-regime.md]
status: ready
---

# 노출 게이트 (exposure-coach)

> upstream 보고서 JSON 최대 8종(breadth·uptrend·regime·top_risk·ftd·theme·sector·institutional)을 받아, 컴포넌트별 0~100 점수 → 가중 composite → 노출 상한 %·권고(NEW_ENTRY_ALLOWED / REDUCE_ONLY / CASH_PRIORITY)·확신도·bias·participation을 결정적으로 계산하고, ftd-detector의 시장 상태로 상한·권고를 한 번 더 누른다(overlay).

<!-- 범위: 사용자 승인 범위 "점수 산정 기준, 점수에 필요한 데이터, 점수 내는 과정". markdown 리포트 문구·레이아웃, stdout 요약, 테스트, 패키징은 뺐다. 다운스트림이 읽는 JSON 필드는 1.3에 넣었다. -->

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. CLI 인자로 받은 upstream JSON 파일을 각각 읽는다. 없거나 깨진 파일은 그 입력이 없는 것으로 취급한다. 네트워크 호출은 없다.
2. (옵션) `--as-of`가 있으면 sector 보고서의 원천 날짜를 평가일과 비교해 오래됐으면 sector를 뺀다. `--require-provenance`면 breadth·uptrend의 provenance를 먼저 검증하고, 실패하면 보고서 없이 종료한다.
3. 입력마다 `evaluation_coverage` 블록이 있으면 `verdict: complete`인지 보고, 아니면 그 입력을 뺀다.
4. 입력 8종을 각자의 추출 규칙으로 0~100 점수(높을수록 노출에 우호적)로 바꾼다. 해석할 수 없는 입력은 점수 없음(None)이다.
5. 점수가 있는 컴포넌트만으로 가중평균을 내고(가중치 재정규화), 빠진 critical 입력(regime·top_risk·breadth) 하나당 10점을 뺀다 → composite.
6. composite → 노출 상한 %(구간 선형식), composite·top_risk·critical 누락 수 → 권고. 그다음 ftd 보고서의 `market_state.market_status`가 유효하면 상한 = min(상한, 상태별 cap), 조정장이면 NEW_ENTRY_ALLOWED → REDUCE_ONLY.
7. 별도 규칙으로 bias·participation·confidence를 정하고, `exposure_posture_<UTC 시각>.json`(+ markdown)을 쓴다.

### 1.2 범위·통합 지점 [필수]
- 제공: 시장 전체 노출 상한·신규 진입 허용 여부를 하나의 JSON으로 결정. 종목 판단 전에 쓰는 게이트다.
- 제외: markdown 보고서 문구·레이아웃, stdout 요약, rationale 문장 조립(문구일 뿐 점수에 영향 없음), 테스트·패키징. upstream이 점수를 만드는 방식은 선행 스펙 소관이다.
- 외부 의존·선행 계약(입력 형태만 여기서 정의, 생성 방식은 선행 스펙):
  - breadth(`01-market-breadth-uptrend.md`의 market-breadth-analyzer), uptrend(같은 스펙의 uptrend-analyzer), top_risk(`02-top-risk.md`), ftd(`03-ftd-market-status.md`), regime(`04-macro-regime.md`).
  - theme(theme-detector), sector(sector-analyst `analyze_sector_rotation.py --json --save`), institutional(institutional-flow-tracker): 이 레포 범위의 다른 스펙이 없어 입력 형태만 1.3에 쓴다.
  - 공통 블록: `evaluation_coverage`(스키마 1.0), `data_provenance`(스키마 1.0, strict 모드에서 breadth·uptrend만).
  - 시계: 출력 파일명·`generated_at`에 현재 UTC 시각을 쓴다. 같은 입력이라도 출력 파일은 매번 새로 생긴다.
- 소유 상태·부작용: `--output-dir`(기본 `reports/`, 없으면 생성)에 JSON·markdown 파일을 새로 쓴다. 이전 결과를 읽거나 갱신하지 않는다(상태 없음).
- 다운스트림: pre-trade-discipline-gate는 이 JSON의 `recommendation`만 읽어 NEW_ENTRY_ALLOWED → OK, REDUCE_ONLY·CASH_PRIORITY → NO_GO, 그 밖 → REVIEW_REQUIRED로 바꾼다. 값은 대문자화·비영숫자 → `_` 정규화 뒤 비교한다(2.1 R-26).

### 1.3 인터페이스와 데이터 의미 [필수]

**CLI 옵션** (점수에 영향 있는 것만)

| 옵션 | 타입·기본값 | 의미·제약 |
|---|---|---|
| `--breadth` `--uptrend` `--regime` `--top-risk` `--ftd` `--theme` `--sector` `--institutional` | path, 없음 | 각 upstream JSON. 모두 선택. 생략하면 그 컴포넌트는 missing |
| `--as-of` | ISO timestamp(시간대 필수), 없음 | sector 원천 날짜 age gate를 켠다. `Z` 허용. strict 모드에서는 필수 |
| `--max-age-days` | int, 3 | sector age gate와 strict provenance 검증의 허용 일수(달력일) |
| `--require-provenance` | flag | strict 모드. `--run-id`·`--as-of` 필수. breadth·uptrend provenance 검증, sector는 날짜가 있는 canonical 보고서만 허용 |
| `--run-id` | string | strict 모드에서 breadth·uptrend의 `data_provenance.run_id`와 같아야 함 |
| `--output-dir` | path, `reports` | 출력 위치 |
| `--json-only` | flag | markdown 생략. 점수에 영향 없음 |

**입력별 추출 규칙이 읽는 필드** (먼저 걸리는 분기가 이긴다. 모든 입력은 먼저 R-03 coverage 검사를 통과해야 한다)

| 컴포넌트 | 읽는 필드(우선순위 순) | 점수 의미 |
|---|---|---|
| breadth | `breadth_score` → top-level `composite_score` → `composite.composite_score` → (`ad_ratio`, `nh_nl_ratio`) 구간표 | 그대로 사용(높을수록 건강) |
| uptrend | `uptrend_score` → `composite.composite_score` → `composite.uptrend_pct` → top-level `uptrend_pct` (pct는 구간식으로 변환) | 그대로 사용 |
| regime | 사용 가능성 검사(R-05) 뒤 `regime_score` → `regime.current_regime`(nested) 또는 `regime`(문자열) → top-level `current_regime` → 이름표 매핑 | 레짐 이름 → 고정 점수, 모르는 이름은 50 |
| top_risk | `composite.data_available is False` 또는 `composite.composite_score is None`이면 즉시 None. 아니면 `top_risk_score` → `composite.composite_score`(**100−x로 반전**, 0~100 clamp) → `top_probability`(100−x, clamp) → `distribution_days` 구간표 | 높을수록 안전(천장 위험 낮음) |
| ftd(점수) | `ftd_score` → `quality_score.total_score`(0~100 clamp) → `anomaly_level`(legacy 매핑, 모르는 값 50) | 그대로 사용 |
| ftd(overlay) | `market_state.{market_status, combined_state, data_gap}`, top-level `data_gap`, `ftd_invalidation.days_since_ftd`, `sp500`/`nasdaq`의 `market_status`·`cycle.pressure_reasons` | 가중평균에 넣지 않고 상한으로만 작동 |
| theme | `report_type == "theme_detector"`면 `data_quality`·`themes.all` 검증 후 부호 heat 평균식. 아니면 `theme_score`(0~100 유한수) → `theme_strength` 라벨 매핑(모르는 라벨 None) | 50 중립, 높을수록 bullish |
| sector | canonical(`ranking`/`groups`/`trends`/`cycle_phase` 중 하나라도 있음) → 11개 섹터 검증 후 섹터별 health 평균. legacy → `sector_score` 또는 `dispersion`+`leadership` 구간표 | 높을수록 건강 |
| institutional | `institutional_score` → `net_flow` 구간표 → `flow_direction` 라벨 매핑(모르는 라벨 50). bias는 `sector_flows`도 읽음 | 높을수록 순매수 |

regime 이름: macro-regime-detector는 `regime.current_regime`(소문자 키, 예 `broadening`)과 `regime.regime_label`(예 `Broadening`)을 함께 낸다. 점수는 `current_regime`, bias용 이름은 `regime_label` 우선이다.

**출력 JSON** (`exposure_posture_YYYY-MM-DD_HHMMSS.json`, UTC)

| 필드 | 타입·범위 | 의미 |
|---|---|---|
| `schema_version` | string `"1.0"` | |
| `generated_at` | ISO UTC | 실행 시각 |
| `exposure_ceiling_pct` | int 0~100 | overlay까지 적용한 최종 상한 |
| `recommendation` | `NEW_ENTRY_ALLOWED` \| `REDUCE_ONLY` \| `CASH_PRIORITY` | overlay까지 적용한 최종 권고. pre-trade 게이트가 읽는 필드 |
| `bias` | `GROWTH` \| `VALUE` \| `DEFENSIVE` \| `NEUTRAL` | |
| `participation` | `BROAD` \| `MODERATE` \| `NARROW` | |
| `confidence` | `HIGH` \| `MEDIUM` \| `LOW` | 입력 완전성만 반영 |
| `composite_score` | float(소수 1자리) 0~100 | haircut 뒤 값. overlay는 이 값을 바꾸지 않는다 |
| `component_scores` | map `<name>_score` → int | 점수가 있는 컴포넌트만. 이름 8종: breadth, uptrend, regime, top_risk, ftd, theme, sector, institutional |
| `inputs_provided` / `inputs_missing` | list, WEIGHTS 순서 | missing에는 unparsable로 분류된 theme·sector가 빠진다 |
| `inputs_unparseable` | list, 비면 키 없음 | 파일을 줬지만 해석 불가인 theme·sector |
| `input_warnings` | map name → list[string], 비면 키 없음 | theme 품질 flag, sector 거절 사유·경고 |
| `sector_integration` | object, canonical sector가 받아들여졌을 때만 | `mapping_version`, `score`, `sector_count`, `positive_slope_count`, `mean_ratio`, `source_freshness`, `freshness_verified`, `scope`, `sector_health[]`, (age gate 통과 시) `freshness_check` |
| `market_status_overlay` | object, overlay 적용 시만 | `status`, `legacy_state`, `cap_pct`, `applied`, `reason`, `days_since_ftd`, `per_index{sp500,nasdaq}`, `pressure_reasons` |
| `input_lineage` | object, strict 모드만 | `run_id`, `evaluation_at`, `max_age_days`, `accepted_inputs{breadth,uptrend}`, `boundaries` |
| `rationale` | string | 사람용 문장. 점수에 영향 없음 |

### 1.4 행동 규칙과 남은 질문 [필수]

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 입력 파일 경로가 없거나(생략) 파일이 없음/읽기·UTF-8·JSON 파싱 실패 | 그 입력은 `None` → 점수 None(missing). 로드 단계에서 파일 없음은 조용히, 그 밖 오류는 stderr 경고. 단 theme·sector는 경로를 줬는데 None이면(파일 없음 포함) R-25로 `inputs_unparseable`·stderr 경고가 나고, sector는 로드 실패 사유를 `input_warnings.sector`에 남긴다. 실행은 계속된다 | 코드 확인 |
| R-02 | JSON 최상위가 object가 아님(예: list) | 모든 추출 규칙이 None을 낸다(missing). institutional-flow-tracker 기본 출력이 list라 이 경로로 빠진다(R-23) | 코드 확인 |
| R-03 | 입력에 `evaluation_coverage` 키가 있음 | 블록이 스키마 1.0 검증(정수 카운트, `evaluated+not_evaluated=universe_size`, 사유 합 = `not_evaluated`, verdict 일치)을 통과하고 `verdict == "complete"`일 때만 사용. 아니면 그 입력 전체를 missing으로 보고 stderr 경고(sector 제외 7종). 키가 없는 legacy 입력은 그대로 사용 | 코드 확인 |
| R-04 | breadth·uptrend·regime·top_risk·ftd·institutional의 legacy 숫자 필드(`breadth_score`, `uptrend_score`, `regime_score`, `top_risk_score`, `ftd_score`, `institutional_score`, 그리고 breadth의 `composite_score`) | `int()` 변환만 한다(0 쪽으로 자름: 70.9→70, −3.7→−3). 0~100 범위 검사·clamp 없음. 숫자 문자열(`"70"`)은 통과하고, 비숫자 문자열(`"70.5"` 포함)·null·NaN·Infinity는 예외를 잡지 않아 프로세스가 traceback으로 끝난다. clamp가 있는 경로는 top_risk 반전·top_probability와 ftd `quality_score.total_score`뿐 | 코드 확인 |
| R-05 | regime 입력 사용 가능성 | `regime`이 object(nested, canonical)면 `regime.confidence`가 `high/moderate/low/very_low` 중 하나(대소문자·공백 무시)이고 `very_low`가 아니어야 하며, `composite.data_quality`에 bool 아닌 int `available_count`·`total_components`가 있고 `0 < available_count <= total_components`, `total_components > 0`이어야 한다. flat legacy는 `composite.data_quality`가 있을 때만 같은 검사를 한다. 실패하면 regime 점수 None, 이름 `Unknown`(→ bias에도 영향 없음), critical 누락으로 haircut | 코드 확인 |
| R-06 | regime 이름 → 점수 | C-02 표. 이름은 소문자·trim 후 비교, 표에 없으면 50. nested인데 `current_regime`이 비어 있으면 top-level `current_regime`을 보고, 그것도 없으면 None | 코드 확인 |
| R-07 | breadth·uptrend·top_risk·ftd·institutional·theme(legacy) 구간표 | C-03(breadth), C-04(uptrend pct), C-05(top_risk), C-06(ftd), C-08(institutional), C-07(theme). 구간 경계 비교 방향은 코드가 기준이다. breadth·uptrend의 `composite.data_quality`는 읽지 않는다(`data_quality` 검사는 regime R-05뿐) | 코드 확인 |
| R-08 | canonical theme 보고서(`report_type: theme_detector`) | `data_quality.status`가 `ok`/`warning`, `data_quality.flags`가 문자열 list, `themes.all`이 비지 않은 list, 모든 행이 `direction ∈ {bullish, bearish}`이고 `heat`가 bool 아닌 유한수 0~100이어야 한다. 한 행이라도 어긋나면 theme 전체 None. 점수 = round(50 + mean(부호 heat)/2), bullish +, bearish −, Python round(짝수 쪽 반올림). flag가 있으면 `input_warnings.theme`에 복사(점수에는 영향 없음) | 코드 확인 |
| R-09 | canonical sector 보고서 | `ranking`이 11개 섹터(C-09 목록, 대소문자 무시·trim)를 정확히 한 번씩, 각 행 `ratio` 0~1 유한수, `slope` null 또는 −1~1 유한수, `trend` 문자열. 모든 slope가 null이면 거절. `trends.uptrend_count`/`downtrend_count`(int)와 `*_sectors` 목록이 행의 trend 라벨과 일치해야 한다. `meta`는 object, `meta.freshness`는 null(→ 경고) 또는 `date`(YYYY-MM-DD)·`is_fresh`(bool)·`warning`(string/null). 하나라도 어긋나면 sector 전체 거절 — legacy 필드가 섞여 있어도 legacy로 되돌아가지 않는다 | 코드 확인 |
| R-10 | canonical sector 점수 | 섹터별 health = clamp₀₋₁₀₀(ratio 구간식(C-10) + 조정). 조정: trend `up`이고 slope>0이면 +5, `down`이고 slope<0이면 −5, 그 외 0(slope null이거나 라벨·부호 불일치면 경고). 11개 health(반올림 전)의 단순평균을 한 번만 round. 점수만 composite에 들어가고 bias·participation에는 쓰지 않는다(`context` 없음) | 코드 확인 |
| R-11 | legacy sector 보고서 | `dispersion`이 있으면 0~1 유한수, `leadership`이 있으면 비지 않은 문자열이어야 한다(아니면 거절). `sector_score`(0~100 유한수)가 있으면 `int()`. 없으면 `dispersion`·`leadership` 둘 다 필요하고 C-11 표. 통과한 `dispersion`·`leadership`은 bias·participation용 context로 넘어간다 | 코드 확인 |
| R-12 | composite 계산 | 점수가 None이 아닌 컴포넌트만 `score × weight`를 더하고 그 weight 합으로 나눈다(C-01 가중치). weight 합이 0(입력 전무)이면 composite = 50.0이고 **haircut도 적용하지 않는다**. 그 밖에는 빠진 critical(regime·top_risk·breadth) 수 × 10점을 빼고 0에서 하한 clamp(상한 clamp 없음) | 코드 확인 |
| R-13 | 노출 상한 | composite(반올림 전 float) → C-12 구간식, `int()` 버림. ≥80 구간은 100 상한, <20 구간은 composite/2(0 하한) | 코드 확인 |
| R-14 | 권고 | 순서대로 첫 번째로 맞는 것: composite<30 → CASH_PRIORITY; top_risk 점수(반전 후) <25 → CASH_PRIORITY; composite<50 → REDUCE_ONLY; top_risk<40 → REDUCE_ONLY; critical 누락 ≥2 → REDUCE_ONLY; 그 외 NEW_ENTRY_ALLOWED. top_risk가 None이면 top_risk 조건은 건너뛴다. critical 1개 누락은 권고를 막지 않는다 | 코드 확인 |
| R-15 | ftd overlay 발동 조건 | ftd 입력이 R-03을 통과하고, `market_state`가 object이며, `market_state.data_gap`·top-level `data_gap`이 truthy가 아니고, `combined_state != "NO_SIGNAL"`이고, `market_status`가 `confirmed_uptrend`·`uptrend_under_pressure`·`market_in_correction` 중 하나일 때만. 아니면 상한·권고 그대로, `market_status_overlay` 키 없음. overlay는 ftd 점수(R-07) 추출과 독립이다 | 코드 확인 |
| R-16 | overlay cap 값 | C-13 상수와 C-14 분기: correction → 20; `combined_state == "UPTREND_RESUMED"` → 확정 cap 80(FTD 나이 무시); 그 밖 확정 cap은 `ftd_invalidation.days_since_ftd`(bool 아닌 int ≥0만 유효)로 <5 → 40, <15 → 60, 그 이상 → 80, 무효·없음 → 60. `uptrend_under_pressure`는 max(20, 확정 cap − 20). correction·UPTREND_RESUMED에서는 `days_since_ftd`를 null로 기록 | 코드 확인 |
| R-17 | overlay 적용 | 최종 상한 = min(composite 상한, cap). `market_in_correction`이고 권고가 NEW_ENTRY_ALLOWED면 REDUCE_ONLY로 낮춘다. CASH_PRIORITY·REDUCE_ONLY는 그대로. composite·component_scores는 바꾸지 않는다. `applied` = 상한이 실제로 낮아졌거나 권고가 바뀌었을 때만 true. `pressure_reasons`는 combined 상태와 무관하게 per-index `market_status == uptrend_under_pressure`인 지수의 `cycle.pressure_reasons` 문자열을 중복 없이 모은다 | 코드 확인 |
| R-18 | bias | 순서대로: 레짐 이름(R-05 실패 시 `Unknown`) `inflationary` → VALUE; `contraction` → DEFENSIVE; theme 점수 >60이고 레짐이 broadening/concentration → GROWTH; legacy sector `leadership`(소문자) technology/consumer discretionary/communications → GROWTH, financials/energy/materials/industrials → VALUE, utilities/staples/healthcare → DEFENSIVE; institutional `sector_flows`(dict)에서 growth(Technology+Consumer Discretionary) 합이 value(Financials+Energy+Industrials) 합 +0.2 초과 → GROWTH, 반대 → VALUE; 그 외 NEUTRAL | 코드 확인 |
| R-19 | participation | uptrend 점수 ≥50, breadth 점수 ≥50 각각 "broad". legacy sector `dispersion`이 있으면 <0.15일 때만 low dispersion, 없으면 low dispersion으로 간주. 둘 다 broad + low → BROAD; 하나라도 broad + low → MODERATE; 그 외 NARROW(high dispersion이면 무조건 NARROW) | 코드 확인 |
| R-20 | confidence | provided 수 ≥6이고 critical 누락 0 → HIGH; provided ≥4 **또는** critical 누락 ≤1 → MEDIUM; 그 외 LOW. LOW는 provided ≤3이면서 critical 2개 이상 누락일 때뿐이다. unparsable도 누락으로 센다 | 코드 확인 |
| R-21 | `--as-of`가 있고 sector가 받아들여짐(age gate) | 평가 시각을 America/New_York 날짜로 바꿔 `meta.freshness.date`와 달력일 차이를 낸다. 차이 <0(미래) 또는 > `--max-age-days`면 sector 거절(`inputs_unparseable`, `input_warnings`). freshness가 null이면 비strict는 통과(`freshness_verified: false`, `age_days: null`), strict는 거절. legacy sector는 비strict면 검사 없이 통과, strict면 거절. 통과하면 `freshness_verified`=(날짜 있음), `freshness_check` 기록. `--as-of`가 없으면 age gate 없음 | 코드 확인 |
| R-22 | `--as-of` 형식 오류(시간대 없음 포함) 또는 `--max-age-days` < 0 | 비strict: age gate만 건너뛴다. `--sector`를 줬고 sector가 받아들여졌을 때만 sector 경고 `Sector age gate skipped: ...`(sector가 거절되면 거절 사유만 남는다). strict: argparse 오류(exit 2), 출력 없음 | 코드 확인 |
| R-23 | institutional-flow-tracker 기본 출력을 `--institutional`로 줌 | 그 스크립트의 JSON은 종목 결과 list라 R-02로 missing. 이 SHA 범위 안에서 `institutional_score`/`net_flow`/`flow_direction`/`sector_flows`를 내는 생산자는 찾지 못했다 → institutional(가중 0.10)은 사람이 만든 JSON을 줄 때만 쓰인다 | 코드 확인 |
| R-24 | strict 모드(`--require-provenance`) | `--run-id`·`--as-of` 없으면 argparse 오류. breadth·uptrend 둘 다 object여야 하고 각 `data_provenance`가: 필수 10필드·타입 통과, `run_id` 일치, `retrieved_at`이 UTC이고 평가 시각 이후가 아님, `as_of`가 날짜면 수집 시점 영업일 이후가 아니고 평가일(보고 시간대 기준)과 차이 ≤ max_age_days, timestamp면 `retrieved_at` 이후가 아니고 경과 ≤ max_age_days×86400초. 하나라도 실패하면 argparse 오류(exit 2), 보고서 파일 없음. 통과하면 `input_lineage`. top_risk 등 나머지 입력은 검증 대상이 아니다 | 코드 확인 |
| R-25 | theme·sector 진단 | 파일을 줬는데 점수가 None이면 `inputs_unparseable`에 넣고 `inputs_missing`에서는 뺀다. 나머지 6종은 해석 실패여도 `inputs_missing`으로만 보인다 | 코드 확인 |
| R-26 | 다운스트림(pre-trade-discipline-gate) | `recommendation` → `decision` → `status` 순으로 첫 non-null 값을 읽고 `_normalize_token`(trim·대문자화·비영숫자 연속 → `_`, 양끝 `_` 제거)으로 정규화한 뒤 NEW_ENTRY_ALLOWED → OK(예: `"new entry allowed"`도 OK), REDUCE_ONLY/CASH_PRIORITY → NO_GO, 그 밖 → REVIEW_REQUIRED | 코드 확인 |

- 불변식: `exposure_ceiling_pct` ≤ composite만으로 계산한 상한(overlay는 낮추기만 한다). overlay는 권고를 올리지 않는다. confidence는 입력 개수와 critical 누락만 보며 품질·신선도·상호 독립성을 반영하지 않는다(SKILL.md도 같은 주장).
- 미결정: 없음(U-01·U-02는 해소, 근거는 2.1)

- 확인 한계: 스크립트를 실행하지 않았다. 수치 예시(1.6)는 코드로 손계산했다. 구간·가중치·cap의 타당성은 작성자 스스로 "uncalibrated"라 적는다(SKILL.md·framework 문서).

### 1.5 필수 코드 참조 [필수]

라이선스: MIT(overview 1절). 아래 범위는 인용·재사용 가능.

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/exposure-coach/scripts/calculate_exposure.py:L23-36` `WEIGHTS`, `CRITICAL_INPUTS` | 가중치 8개(합 1.0)와 critical 3종 | R-12, R-14, R-20 |
| C-02 | `skills/exposure-coach/scripts/calculate_exposure.py:L38-45` `REGIME_SCORES` | 레짐 이름 → 점수 | R-06 |
| C-03 | `skills/exposure-coach/scripts/calculate_exposure.py:L121-146` `extract_breadth_score()` | breadth 필드 우선순위와 ad/nh_nl 구간표 | R-04, R-07 |
| C-04 | `skills/exposure-coach/scripts/calculate_exposure.py:L149-181` `_uptrend_pct_to_score()`, `extract_uptrend_score()` | uptrend pct 구간식, 필드 우선순위 | R-07 |
| C-05 | `skills/exposure-coach/scripts/calculate_exposure.py:L228-260` `extract_top_risk_score()` | unavailable 판정, 반전, distribution days 구간표 | R-07, R-14 |
| C-06 | `skills/exposure-coach/scripts/calculate_exposure.py:L263-282` `extract_ftd_score()` | ftd 점수 필드와 legacy `anomaly_level` 매핑 | R-07 |
| C-07 | `skills/exposure-coach/scripts/calculate_exposure.py:L285-334` `_valid_theme_number()`, `extract_theme_score()` | canonical theme 검증·부호 heat 평균, legacy 라벨 매핑 | R-08 |
| C-08 | `skills/exposure-coach/scripts/calculate_exposure.py:L342-368` `extract_institutional_score()` | net_flow 구간표, flow_direction 매핑 | R-07 |
| C-09 | `skills/exposure-coach/scripts/sector_contract.py:L16-33` `SECTORS`, `_CANONICAL_KEYS`, `SOURCE_TIMEZONE` | 11개 섹터명, canonical 판정 키, 시간대 | R-09, R-21 |
| C-10 | `skills/exposure-coach/scripts/sector_contract.py:L61-75` `_ratio_to_score()` | 섹터 ratio → 반올림 전 health 구간식 | R-10 |
| C-11 | `skills/exposure-coach/scripts/sector_contract.py:L127-250` `_canonical_sector()`, `_legacy_sector()`, `parse_sector_input()` | canonical 검증 순서·health 조정·평균, legacy 검증·구간표 | R-09, R-10, R-11 |
| C-12 | `skills/exposure-coach/scripts/calculate_exposure.py:L407-441` `determine_exposure_ceiling()`, `determine_recommendation()` | composite → 상한 구간식, 권고 판정 순서 | R-13, R-14 |
| C-13 | `skills/exposure-coach/scripts/calculate_exposure.py:L451-460` cap 상수, `MARKET_STATUSES` | overlay cap 값 | R-16 |
| C-14 | `skills/exposure-coach/scripts/calculate_exposure.py:L463-573` `_ftd_age_cap()`, `_status_cap()`, `_collect_pressure_reasons()`, `apply_market_status_overlay()` | 발동 조건, cap 선택, min 적용, 권고 강등, 블록 필드 | R-15, R-16, R-17 |
| C-15 | `skills/exposure-coach/scripts/calculate_exposure.py:L576-651` `determine_bias()`, `determine_participation()`, `determine_confidence()` | 세 분류 규칙 | R-18, R-19, R-20 |
| C-16 | `skills/exposure-coach/scripts/evaluation_coverage.py:L27-65` `validate_evaluation_coverage()`, `evaluation_input_usable()` | coverage 블록 검증 | R-03 |
| C-17 | `skills/exposure-coach/scripts/calculate_exposure.py:L48-95` `_regime_input_is_usable()` | regime 사용 가능성 검사 | R-05 |
| C-18 | `skills/exposure-coach/scripts/sector_contract.py:L262-295` `check_sector_age()` | sector age gate | R-21 |
| C-19 | `skills/exposure-coach/scripts/provenance_contract.py:L145-204` `validate_handoff()`, `validate_market_inputs()` | strict provenance 검사 | R-24 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출(손계산). 숫자는 C-ID 상수로 계산한 값이며, 상수를 바꾸는 구현이면 관계(같음·작음·순서)만 검증한다.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01, R-12, R-14, R-20 | 입력 파일 하나도 안 줌 | `composite_score` 50.0(haircut 없음), 상한 50, 권고 REDUCE_ONLY(critical 3 누락), confidence LOW, `inputs_missing` 8개, `component_scores` {} |
| T-02 | R-06, R-12, R-13, R-14, R-20 | regime `{"regime":"broadening"}`, top_risk `{"top_risk_score":70}`, breadth `{"breadth_score":60}` | composite = (80·.25+70·.20+60·.15)/.60 ≈ 71.7, 상한 78, NEW_ENTRY_ALLOWED, confidence MEDIUM, bias NEUTRAL, participation MODERATE |
| T-03 | R-12, R-14 | T-02에서 breadth 생략 | composite = (80·.25+70·.20)/.45 − 10 ≈ 65.6, 상한 70, 권고는 여전히 NEW_ENTRY_ALLOWED(critical 1개 누락은 권고를 막지 않음) |
| T-04 | R-05, R-12 | T-02의 regime을 `{"regime":{"current_regime":"broadening","confidence":"very_low"},"composite":{"data_quality":{"available_count":3,"total_components":6}}}`로 | regime 점수 없음, critical 누락 1 → haircut 10, bias 계산에서 regime 이름 `Unknown` |
| T-05 | R-15, R-17 | T-02 + ftd `{"market_state":{"market_status":"market_in_correction","combined_state":"CORRECTION"}}` | 상한 min(78,20)=20, 권고 REDUCE_ONLY, `market_status_overlay.applied` true, `days_since_ftd` null, composite 불변 |
| T-06 | R-16, R-17 | composite 상한이 30인 입력(권고 REDUCE_ONLY) + ftd `confirmed_uptrend`, `combined_state` FTD_CONFIRMED, `ftd_invalidation.days_since_ftd` 3 | cap 40, 상한 30 유지, `applied` false지만 블록은 존재 |
| T-07 | R-16 | `uptrend_under_pressure`, days_since_ftd 20 / 없음 / 2 | cap 60 / 40 / 20(=max(20, 40−20)) |
| T-08 | R-15 | ftd에 `market_state.data_gap: true` 또는 `combined_state: NO_SIGNAL` | overlay 키 없음, 상한·권고 불변 |
| T-09 | R-07, R-14 | top_risk `{"composite":{"composite_score":85}}` | top_risk 점수 15 → 다른 값과 무관하게 CASH_PRIORITY |
| T-10 | R-03 | breadth에 `evaluation_coverage` verdict `partial`(카운트는 정합) | breadth missing, stderr 경고, haircut 10 |
| T-11 | R-08, R-25 | `--theme`에 canonical 보고서, themes.all = [{bullish, heat 80}] / [{bullish 80}, {bearish 80}] / 한 행 heat 120 | theme 90 / 50 / None + `inputs_unparseable: ["theme"]` |
| T-12 | R-09, R-10 | canonical sector: 11개 모두 ratio 0.5, slope 0.01, trend Up, trends 카운트 11/0 일치, `meta.freshness` null | sector 95, `input_warnings.sector`에 freshness unknown 경고, bias·participation은 sector 무시 |
| T-13 | R-21 | T-12에 `meta.freshness.date`를 평가일(뉴욕) 5일 전으로, `--as-of` 지정, 기본 max 3 | sector 거절, `inputs_unparseable`에 sector, 실행 계속 |
| T-14 | R-22, R-24 | `--require-provenance`만 주고 `--run-id` 없음 / `--as-of 2026-10-17T13:00:00`(시간대 없음) | exit 2, 보고서 파일 없음 / 비strict에서 같은 `--as-of`와 받아들여지는 `--sector`를 주면 age gate만 건너뛰고 `input_warnings.sector`에 skip 경고(sector가 거절되면 skip 경고 없음) |
| T-15 | R-02, R-23 | `--institutional`에 list JSON | institutional missing, 경고 없음(coverage 키 없음) |
| T-16 | R-04 | breadth `{"breadth_score":150}` | 점수 150이 그대로 가중평균에 들어간다(clamp 없음) |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]

| R-ID / T-ID | 근거 (repo@9d83e78 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/exposure-coach/scripts/calculate_exposure.py:L98-118` `load_json_file()`, `skills/exposure-coach/scripts/calculate_exposure.py:L940-948`, `skills/exposure-coach/scripts/calculate_exposure.py:L1011-1018`, `skills/exposure-coach/scripts/calculate_exposure.py:L1026-1033` | 직접 읽음. sector만 `load_errors` 전달. theme·sector 경고는 로드 뒤 진단 단계에서 난다 |
| R-02 | C-16(`evaluation_input_usable`이 non-dict에 False), `skills/exposure-coach/scripts/sector_contract.py:L243-244` | 모든 extract가 먼저 이 함수를 부른다 |
| R-03 | C-16, `skills/exposure-coach/scripts/calculate_exposure.py:L950-967` | 경고 루프는 sector 제외 7종. sector는 `parse_sector_input` 안에서 같은 검사 |
| R-04 | C-03, C-04, C-05, C-06, C-08, `skills/exposure-coach/scripts/calculate_exposure.py:L193-194` | `main()`(L890-1144)에 추출 단계 try/except 없음을 확인. 자름·문자열 통과는 Python `int()` 의미 |
| R-05 | C-17, `skills/exposure-coach/scripts/calculate_exposure.py:L207-225` `extract_regime_name()` | SKILL.md L68-73과 일치 |
| R-06 | C-02, `skills/exposure-coach/scripts/calculate_exposure.py:L184-204`; 라벨 값 `skills/macro-regime-detector/scripts/scorer.py:L268-269`, `skills/macro-regime-detector/scripts/scorer.py:L283-313` | 생산자 라벨은 Concentration/Broadening/Contraction/Inflationary/Transitional |
| R-07 | C-03~C-08, C-17 | 문서와 다름(아래 "문서-구현 차이"). `data_quality`를 읽는 곳은 C-17(`L76-93`)과 theme(L304)뿐: `rg -n "data_quality" calculate_exposure.py` |
| R-08 | C-07, `skills/exposure-coach/scripts/calculate_exposure.py:L1011-1024` | |
| R-09 | C-11(`skills/exposure-coach/scripts/sector_contract.py:L127-185`), `skills/exposure-coach/scripts/sector_contract.py:L78-124` `_validate_trends()`, `_read_freshness()` | canonical이면 legacy 경로로 가지 않음: `parse_sector_input` L245-250 |
| R-10 | C-10, `skills/exposure-coach/scripts/sector_contract.py:L155-204` | `context` 미설정(L204) |
| R-11 | `skills/exposure-coach/scripts/sector_contract.py:L207-234` `_legacy_sector()` | |
| R-12 | `skills/exposure-coach/scripts/calculate_exposure.py:L371-404` `calculate_composite_score()` | total_weight 0이면 L394-395에서 haircut 전에 반환 |
| R-13 | C-12 | 경계: 80→90, 65→70, 50→50, 35→30, 20→10 |
| R-14 | C-12 | |
| R-15~R-17 | C-13, C-14, 적용 위치 `skills/exposure-coach/scripts/calculate_exposure.py:L1044-1049` | overlay는 recommendation 계산 뒤에 호출 |
| R-18 | C-15, 호출 `skills/exposure-coach/scripts/calculate_exposure.py:L1051-1052` | sector는 `sector_input.context`(legacy만), institutional은 coverage 실패 시 None(L978-979) |
| R-19 | C-15, 호출 `skills/exposure-coach/scripts/calculate_exposure.py:L1053-1055` | |
| R-20 | C-15, `skills/exposure-coach/scripts/calculate_exposure.py:L1056` | unparsable은 내부 `missing`에 남는다(L1101에서만 출력 제외) |
| R-21 | C-18, `skills/exposure-coach/scripts/calculate_exposure.py:L855-887` `_age_gate_sector()`, `skills/exposure-coach/scripts/calculate_exposure.py:L970-977` | |
| R-22 | `skills/exposure-coach/scripts/calculate_exposure.py:L917-937`, `_parse_evaluation()` `skills/exposure-coach/scripts/calculate_exposure.py:L847-852`, `skills/exposure-coach/scripts/calculate_exposure.py:L1034-1037` | skip 경고는 sector 거절 분기(L1026)의 `else`에만 있다 |
| R-23 | `skills/institutional-flow-tracker/scripts/track_institutional_flow.py:L170-247` `screen_stocks()`가 `results[:top]` list 반환, `L503-509`에서 `--output`이 있을 때 그대로 dump | "다른 생산자 없음": `rg -uu -l "net_flow\|flow_direction\|institutional_score\|sector_flows"`를 레포 전체에 돌린 결과 `skills/exposure-coach/SKILL.md`, `calculate_exposure.py`, `scripts/tests/test_evaluation_coverage.py` 세 곳뿐(모두 소비자 쪽). 동적 키 조합으로 만드는 생산자는 놓칠 수 있다 |
| R-24 | C-19, `skills/exposure-coach/scripts/provenance_contract.py:L64-105` `validate_provenance()`, 호출 `skills/exposure-coach/scripts/calculate_exposure.py:L981-992` | |
| R-25 | `skills/exposure-coach/scripts/calculate_exposure.py:L1011-1041`, `skills/exposure-coach/scripts/calculate_exposure.py:L1101-1107` | |
| R-26 | `skills/pre-trade-discipline-gate/scripts/check_pre_trade_discipline.py:L299-313`, `_normalize_token()` `skills/pre-trade-discipline-gate/scripts/check_pre_trade_discipline.py:L141-142` | 다른 소비자: `scripts/run_market_regime_daily.py:L210-230`은 같은 함수를 직접 불러 composite·상한·권고를 만들지만 overlay·sector·regime은 쓰지 않는다(재현용 경로) |
| T-01~T-16 | 위 C-ID로 손계산 | 실행하지 않음. 원본 테스트 파일명만 확인: `scripts/tests/test_calculate_exposure.py`, `test_market_status_overlay.py`, `test_sector_contract.py`, `test_sector_freshness_gate.py`, `test_theme_contract.py`, `test_evaluation_coverage.py` |

**문서-구현 차이** (본문은 코드 기준으로 썼다)

| 위치(문서) | 문서 주장 | 코드 | 근거 |
|---|---|---|---|
| `references/exposure_framework.md` Breadth Score 표 | 점수 범위 80-100/50-79/30-49/0-29 | 고정값 90/65/40/20, ad·nh_nl 둘 다 조건을 만족해야 한 단계 위 | C-03 |
| 같은 문서 Uptrend Score 표 | >50% → 75-100, 35-50% → 50-74, 20-35% → 30-49, <20% → 0-29 | >50 → min(100, 50+pct)(사실상 100), 35~50 → 35+pct(70~85), 20~35 → 20+pct(40~55), <20 → pct | C-04 |
| 같은 문서 Top Risk 표 | distribution days와 top probability를 함께 쓰는 범위표 | 둘 중 먼저 있는 필드 하나만. top_probability는 100−x, distribution days는 90/65/40/15 | C-05 |
| 같은 문서 Institutional 표 | 범위표 | 고정값 90/70/40/20, flow_direction 90/70/50/30/15 | C-08 |
| 같은 문서 Missing Input Handling | "10% haircut per missing critical input" | 비율이 아니라 composite에서 10**점** 차감, 입력 전무면 차감 없음 | R-12 |
| 같은 문서 Recommendation Logic | NEW_ENTRY_ALLOWED는 "No critical inputs missing", CASH_PRIORITY에 "Regime = Contraction with top risk < 50" | critical 1개 누락은 NEW_ENTRY_ALLOWED 가능, Contraction 조건 없음 | R-14 |
| 같은 문서 Bias / Confidence | GROWTH에 regime·theme·sector를 나열, confidence에 "conflicts" | theme>60과 레짐이 함께 맞아야 GROWTH, DEFENSIVE 분기 존재, confidence는 충돌을 보지 않음 | R-18, R-20 |
| `references/regime_exposure_map.md` | 레짐별 baseline exposure, Contraction → CASH_PRIORITY | 코드에 레짐별 baseline·강제 권고 없음. 레짐은 가중 0.25 점수로만 들어간다 | C-02, C-12 |
| SKILL.md JSON 예시 | `top_risk_score: 25`와 `NEW_ENTRY_ALLOWED`가 같이 있음 | top_risk 25는 <40이라 REDUCE_ONLY. 예시가 코드와 맞지 않음 | R-14 |
| SKILL.md Prerequisites | institutional-flow-tracker용 FMP 키 필요 | 이 스크립트는 네트워크를 쓰지 않으며, 그 생산자 출력은 R-23으로 missing | R-23 |
| `calculate_exposure.py` 모듈 docstring(L1-7) | 짧은 개요뿐 | 차이 없음 | |

- U-01 해소(메인 세션, 코드 확인): 실제 생산자는 모두 nested 분기를 탄다. market-breadth-analyzer·uptrend-analyzer·market-top-detector는 최상위 `composite`(dict, `composite_score` 포함)를 낸다(`skills/market-breadth-analyzer/scripts/market_breadth_analyzer.py:L266`, `skills/uptrend-analyzer/scripts/uptrend_analyzer.py:L295`, `skills/market-top-detector/scripts/market_top_detector.py:L692`). ftd-detector는 `market_state`(combined_state·market_status·data_gap)·`quality_score`·`ftd_invalidation`·`sp500`·`nasdaq`를 최상위에 둔다(`skills/ftd-detector/scripts/ftd_detector.py:L236-L276`). macro-regime-detector는 `regime` dict(`current_regime`, `regime_label`)를 낸다(`skills/macro-regime-detector/scripts/macro_regime_detector.py:L302-L315`, `scorer.py:L268-L269`). theme-detector는 `report_type: "theme_detector"`(`skills/theme-detector/scripts/report_generator.py:L68`). 따라서 `breadth_score`·`uptrend_pct`·`top_probability`·`distribution_days`·`anomaly_level`·`theme_strength` 같은 flat·legacy 분기는 이 레포 생산자 출력으로는 타지 않는다.

### 2.2 코드 읽는 순서 [선택]
`main()`(`skills/exposure-coach/scripts/calculate_exposure.py:L890-1144`) → 인자·strict 검사(L894-937) → 로드·coverage(L940-967) → sector 파싱·age gate(L970-979) → provenance(L981-992) → 추출(L995-1004) → composite(L1007) → 진단(L1011-1041) → 상한·권고·overlay(L1044-1049) → bias·participation·confidence(L1051-1056) → 결과 조립(L1089-1116).

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 독립 검토(검토자 서브에이전트) + 작성 세션 반영. 지적 줄은 작성 세션이 원본을 다시 열어 확인했다.
- 대조한 R-ID: 일치 — R-02, R-03, R-05, R-06, R-08~R-21, R-24, R-25, T-01·02·03·05·06·07·11·12·13·16(손계산). 불일치→수정 — R-01(theme·sector는 경로를 주면 파일 없음도 경고), R-04(주어에 regime, 0 쪽 자름, 숫자 문자열 통과), R-22·T-14(skip 경고는 sector가 받아들여질 때만), R-23(전체 rg로 "다른 생산자 없음" 코드 확인, U-02 해소), R-26(`_normalize_token`), 1.2 다운스트림 참조(R-24→R-26), T-09 관련 R-ID(R-05 제거). 추가 확인 — R-07(breadth·uptrend `composite.data_quality` 미사용 명시), R-24(strict는 breadth·uptrend 둘 다 필수, 기존 서술과 일치).
- 대조하지 않은 R-ID: R-07 구간표 값 자체, T-04, T-08, T-10, T-15.
- 재구현: 미수행
- status: U-01은 메인 세션이 생산자 JSON 조립 코드를 열어 닫았다(2.1 "U-01 해소"). 남은 미결정 없음 → ready.

## 적용 메모 [선택]
| 관련 R-ID | 원본과 다르게 할 점 | 이유 | 바뀌는 인터페이스·흐름·사례 |
|---|---|---|---|
| R-04 | (제안) legacy 숫자 필드도 0~100 검증·clamp, 변환 실패는 missing | 원본은 범위 밖 값이 그대로 가중평균에 들어가고 문자열이면 프로세스가 죽는다 | T-16 기대값이 "missing" 또는 "100 clamp"로 바뀜 |
| R-23 | (제안) 키움 수급(외국인·기관 순매수)을 institutional로 쓰려면 `net_flow` 또는 `institutional_score` 형태로 생산자를 새로 만든다 | 원본은 이 입력의 실제 생산자가 없다 | 입력 계약 추가 |
