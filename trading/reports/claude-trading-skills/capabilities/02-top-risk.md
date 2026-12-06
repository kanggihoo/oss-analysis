---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
sources:
  - skills/market-top-detector/scripts/market_top_detector.py
  - skills/market-top-detector/scripts/scorer.py
  - skills/market-top-detector/scripts/calculators/distribution_day_calculator.py
  - skills/market-top-detector/scripts/calculators/leading_stock_calculator.py
  - skills/market-top-detector/scripts/calculators/defensive_rotation_calculator.py
  - skills/market-top-detector/scripts/calculators/breadth_calculator.py
  - skills/market-top-detector/scripts/calculators/index_technical_calculator.py
  - skills/market-top-detector/scripts/calculators/sentiment_calculator.py
  - skills/market-top-detector/scripts/calculators/math_utils.py
  - skills/market-top-detector/scripts/price_bar_utils.py
  - skills/market-top-detector/scripts/_price_bars.py
  - skills/market-top-detector/scripts/breadth_csv_client.py
  - skills/market-top-detector/scripts/fmp_client.py
  - skills/market-top-detector/scripts/utils.py
  - skills/market-top-detector/scripts/scenario_engine.py
  - skills/market-top-detector/scripts/historical_comparator.py
  - skills/market-top-detector/scripts/report_generator.py
  - skills/market-top-detector/SKILL.md
  - skills/exposure-coach/scripts/calculate_exposure.py
  - skills/exposure-coach/scripts/evaluation_coverage.py
  - skills/market-top-detector/scripts/report_generator.py
depends: []
status: ready
---

# 천장 위험 점수 (market-top-detector)

> FMP 지수·ETF 시세와 일봉, TraderMonty 공개 CSV, Claude가 WebSearch로 찾아 CLI 인자로 넣은 시장 폭·풋콜·VIX 기간구조·신용잔고 값을 받아, 6개 컴포넌트 점수(0~100)를 가중 합산한 천장 위험 점수(높을수록 위험)와 위험 구간(zone)·위험 예산(risk budget)을 JSON으로 낸다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

1. **실행 전 검사.** 평가일(as-of)은 뉴욕 기준 오늘만 허용하고, 점수에 쓰이는 CLI 값의 날짜가 평가일보다 뒤면 거부한다(R-01). FMP 키가 없으면 종료한다(R-02).
2. **데이터 수집.** S&P 500(^GSPC)·QQQ 시세와 260세션 일봉, ^VIX 시세, 필요하면 ^VIX3M 시세, 선도 ETF 바스켓 시세와 60세션 일봉, 방어·공격 섹터 ETF 50세션 일봉을 받는다. 모든 일봉에서 평가일보다 뒤인 행을 버린다(R-03, R-04).
3. **컴포넌트 6개 계산.** 분산일(R-05), 선도주 건강도(R-06), 방어 섹터 로테이션(R-07), 시장 폭 괴리(R-08), 지수 기술 상태(R-09), 심리·투기(R-10). 컴포넌트마다 `score`(0~100)와 `data_available`을 낸다. 데이터가 없거나 읽는 구간의 가격 막대가 깨지면 `score` 50, `data_available: false`가 되어 합산에서 빠진다.
4. **합산.** 상관 보정(R-11) 뒤 사용 가능한 컴포넌트끼리 가중치를 재정규화해 가중합을 내고(R-12), 구간·위험 예산·권고 행동으로 매핑하고(R-13), 데이터 품질 라벨을 붙인다(R-14).
5. **부가 정보(점수에 영향 없음).** 입력 신선도(R-15), 직전 실행 대비 변화(R-16), 내장 FTD 점검(R-17), 과거 천장 패턴 비교와 what-if 시나리오(R-18)를 계산한다.
6. **출력.** `--output-dir`에 `market_top_YYYY-MM-DD_HHMMSS.json`과 `.md`를 쓴다. 다운스트림 exposure-coach는 이 JSON의 `composite`만 읽는다(R-19).

### 1.2 범위·통합 지점

- 제공: 6개 컴포넌트 점수, 가중 합산 점수, 구간(Green~Critical)·위험 예산 문자열·권고 행동 목록, 데이터 품질, 가장 강한/약한 경고 컴포넌트.
- 제외: markdown 리포트 문구·레이아웃, 콘솔 출력, 테스트, 패키징(작업 범위). Claude가 WebSearch로 값을 찾는 절차는 코드가 아니라 `SKILL.md` 지시라서, 1.3에는 입력 계약(이름·형식·없을 때 처리)만 둔다.
- 외부 의존·선행 계약:
  - FMP(Financial Modeling Prep) HTTP API. 키 필수. `stable` endpoint를 먼저, 실패하면 `api/v3`를 시도한다. 둘 다 실패하면 이 skill의 client는 yfinance로 일봉·시세를 대신 만든다(단일 심볼만). 재시도·캐시 세부는 overview의 공유 계약 S2 범위다.
  - TraderMonty 공개 CSV(키 없음, `requests` 타임아웃 30초). 200DMA 시장 폭 자동 수집용.
  - XNYS 거래일 달력(`_market_calendar`, pandas-market-calendars). 신선도 계산의 영업일 수에 쓴다. 의존성이 없으면 종료 코드 2.
  - WebSearch 값: 50DMA 시장 폭, CBOE equity put/call, VIX 기간구조(선택), 신용잔고 YoY(선택)와 각 날짜. 코드는 값의 범위를 검사하지 않는다(R-20).
- 소유 상태·부작용: `--output-dir`에 JSON·MD 파일을 새로 쓴다. 다음 실행은 같은 폴더의 가장 최근 `market_top_*.json`을 읽어 변화량을 계산한다(R-16). FMP 응답은 프로세스 메모리 dict에만 캐시한다.

### 1.3 인터페이스와 데이터 의미

**CLI 옵션 (점수·판정에 영향 있는 것)**

| 옵션 | 타입·기본값 | 의미·제약 |
|---|---|---|
| `--api-key` | string, 없으면 env `FMP_API_KEY` | 둘 다 없으면 종료 코드 1 |
| `--breadth-200dma` | float(%), 기본 None | S&P 500 중 200일선 위 종목 비율. 주면 CSV 자동 수집보다 우선 |
| `--breadth-50dma` | float(%), 기본 None | 50일선 위 비율. 200DMA 값이 있을 때만 보정으로 쓰인다 |
| `--put-call` | float, 기본 None | CBOE equity put/call ratio |
| `--vix-term` | `steep_contango`·`contango`·`flat`·`backwardation`, 기본 None | 주면 VIX/VIX3M 자동 분류보다 우선. 다른 값은 argparse가 거부 |
| `--margin-debt-yoy` | float(%), 기본 None | 신용잔고 전년 대비 변화율 |
| `--breadth-200dma-date`, `--breadth-50dma-date`, `--put-call-date`, `--margin-debt-date` | string YYYY-MM-DD, 기본 None | 신선도(R-15)와 미래 날짜 거부(R-01)에만 쓴다. 형식 검사는 없고 파싱 실패 날짜는 거부 검사에서 무시된다 |
| `--no-auto-breadth` | flag | CSV 자동 수집을 끈다 |
| `--static-basket` | flag | 선도 ETF를 기본 8개 고정 바스켓으로 |
| `--as-of` | YYYY-MM-DD(0 채움 필수), 기본 None | 뉴욕 기준 오늘과 다르면 종료 코드 2 |
| `--output-dir` | string, 기본 `reports/` | 출력 위치이자 직전 리포트를 찾는 위치 |
| `--context` | `key=value` 목록 | 점수에 쓰이지 않고 `additional_context`로만 기록 |

**입력 데이터**

| 데이터 | 제공자·endpoint | 기간·필드 | 소비 컴포넌트 | 없을 때 |
|---|---|---|---|---|
| ^GSPC 시세 | FMP `stable/quote?symbol=` → `api/v3/quote/` → yfinance 260세션에서 합성 | `price`, `yearHigh` | 4(지수의 52주 고점 거리), 5(현재가) | 일봉과 함께 없으면 종료 코드 1 |
| ^GSPC 일봉 | FMP `stable/historical-price-eod/full`(from = 오늘 − 2×260일) → `api/v3/historical-price-full?timeseries=260` → yfinance | 최근 260행, 최신이 앞. `close`(키 없으면 `adjClose`), `volume`, `high`, `low`, `open` | 1, 5, R-17 | 종료 코드 1 |
| QQQ 시세·일봉 | 위와 같음 | 260행 | 1, 3(앞 50행), 5 | 어느 쪽이든 없으면 경고만 하고 계속. 받은 쪽은 그대로 쓴다(R-02) |
| ^VIX 시세 | quote | `price` | 6 | VIX 항목 0점, 다른 심리 입력이 있으면 계속 |
| ^VIX3M 시세 | quote | `price` | 6(기간구조 자동 분류) | `--vix-term`이 없을 때만 조회. 없으면 기간구조 미입력 |
| 선도 ETF | quote(1심볼씩), 일봉 60행 | `price`, `yearHigh`, `close`, `high` | 2 | R-06 |
| 섹터 ETF XLU·XLP·XLV·VNQ / XLK·XLC·XLY | 일봉 50행. QQQ는 위 260행의 앞 50행 재사용 | `close`(키 없으면 `adjClose`) | 3 | R-07 |
| 200DMA 시장 폭 | TraderMonty CSV `market_breadth_data.csv` | 평가일 이하 마지막 행의 `Breadth_Index_Raw` × 100, `Date` | 4 | 중립 50, 미사용 |
| WebSearch 값 | CLI 인자(위 표) | 날짜 인자 별도 | 4, 6 | 각 규칙의 "없음" 경로 |

가격 막대 값은 실수이고 유한하며 0보다 커야 유효하다(거래량만 0 허용). 누락·None·문자열·NaN·inf·0 이하 가격은 0으로 바꾸지 않고 "무효"로 본다. 키가 아예 없을 때만 대체 필드(`close`→`adjClose`, `high`→`close`)를 읽는다. 컴포넌트가 읽는 구간에 무효 막대가 있으면 그 컴포넌트 전체가 `score: 50, data_available: false, data_gaps: {...}`로 바뀐다.

**출력 JSON (점수 관련 필드)**

| 필드 | 타입·범위 | 의미 |
|---|---|---|
| `composite.composite_score` | float(소수 1자리) 0~100 또는 null | 천장 위험. 높을수록 위험. 모든 컴포넌트가 미사용이면 null |
| `composite.zone`, `zone_color`, `risk_budget`, `guidance`, `actions` | string ×4, list | R-13 매핑. 미사용이면 `Unavailable` / `gray` / `Not assessed` |
| `composite.data_available` | false 또는 키 없음 | 모든 컴포넌트가 미사용일 때만 `false` |
| `composite.score_kind`, `score_version`, `calibrated_probability` | `heuristic_risk_score`, `market-top-risk-v1`, false | 확률이 아니라는 표시 |
| `composite.data_quality` | `{available_count, total_components: 6, label, missing_components}` | R-14 |
| `composite.correlation_adjustment` | list | R-11 보정 기록 |
| `composite.component_scores.<key>` | `{score, adjusted_score, weight, weighted_contribution, label}` | `weight`는 재정규화 전 원래 가중치, `weighted_contribution`은 재정규화 가중치 × 보정 점수(미사용이면 0.0) |
| `composite.strongest_warning`, `weakest_warning` | `{component, label, score}` | 사용 가능한 컴포넌트의 보정 전 점수 최댓값/최솟값 |
| `components.<key>` | dict | `score`, `signal`, `data_available`과 컴포넌트별 세부 필드 |
| `metadata.data_freshness` | dict | R-15. 점수에 안 쓰임 |
| `delta` | dict | R-16 |
| `follow_through_day`, `historical_comparison`, `scenarios` | dict, dict, list | R-17, R-18 |

컴포넌트 키: `distribution_days`, `leading_stocks`, `defensive_rotation`, `breadth_divergence`, `index_technical`, `sentiment`.

### 1.4 행동 규칙과 남은 질문

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `--as-of`가 뉴욕 오늘과 다름 / 점수 입력 값이 있고 그 날짜 인자가 ISO로 파싱되며 평가일보다 뒤 | 각각 stderr 오류, 종료 코드 2, 파일 없음. 값 없이 날짜만 준 경우와 파싱 안 되는 날짜는 거부하지 않는다 | 코드 확인 |
| R-02 | FMP 키 없음 / ^GSPC 시세 또는 평가일로 자른 일봉이 비어 있음 | 종료 코드 1. QQQ는 시세나 일봉 중 하나라도 없으면 경고 뒤 계속하고, 받은 쪽은 그대로 쓴다. 일봉이 없으면 빈 목록, 시세가 없으면 R-09는 QQQ 최신 종가를 현재가로 쓴다 | 코드 확인 |
| R-03 | 모든 일봉 | 평가일보다 뒤인 행과 날짜를 파싱할 수 없는 행을 버리고 공급자 순서(최신이 앞)를 유지한다. ETF 묶음은 잘린 뒤 빈 심볼을 지운다 | 코드 확인 |
| R-04 | 선도 ETF 바스켓 선택 | `--static-basket`이면 기본 8개. 아니면 후보 20개 시세를 받아 `price/yearHigh` 내림차순 상위 10개. 유효 후보(가격·52주 고점 > 0)가 5개 미만이면 기본 8개 | 코드 확인 |
| R-05 | 분산일 컴포넌트 | 지수별 최근 25개 일간 변화(26행)에서 분산일(하락률 ≤ −0.2%이고 직전 행보다 거래량 증가)과 정체일(거래량 증가, 0 ≤ 상승률 < 0.1%)을 센다. 유효 개수 = 분산일 + 0.5×정체일, 두 지수 중 큰 값을 구간 점수로(C-03). 주 지수 이벤트 중 최근 5행 안 비율이 0.5 초과이고 유효 개수 ≥ 2면 ×1.15(반올림, 상한 100). 어느 지수라도 앞 26행에 무효 close/volume이 있으면 컴포넌트 미사용. QQQ가 없으면 그 지수를 0개로 세어 S&P만 반영(미사용 아님) | 코드 확인 |
| R-06 | 선도주 건강도 | ETF마다 악화 점수(C-04): 52주 고점 거리 0~40, 50일 단순평균 아래 +20, 200일선은 일봉 200행 이상일 때만 직접 계산하고 아니면 가격 < 50일선×0.95일 때 +10(추정), 50행 미만·20행 이상이면 20일선 아래 +15, 최근 20행 고점 하락 패턴 +20, 상한 100. 시세가 있는 ETF는 일봉이 짧아도 평균에 들어간다. 평균 악화 점수에 ETF 60% 이상이 50점 이상이면 ×1.3, 반올림·0~100. `data_available` = (시세와 50행 이상 일봉이 있는 ETF 수 ÷ 바스켓 크기) ≥ 0.75. 평가 ETF 0개면 50·미사용. 시세와 20행 이상 일봉이 있는 ETF 중 하나라도 읽는 구간에 무효 막대가 있으면 컴포넌트 전체 미사용 | 코드 확인 |
| R-07 | 방어 섹터 로테이션 | 10/20/40세션 수익률을 방어 4개·공격 4개(QQQ 포함) 평균으로 내고 차이(방어 − 공격)를 선형 구간 점수로(C-05). 기간 점수를 0.2/0.5/0.3로 가중 평균(계산된 기간만 재정규화). 계산된 기간이 2개 이상일 때, 3개 기간이 모두 계산되고 모두 방어 우위(차이 > 0, 엄격)면 상한 없음, 그 외(계산되지 않은 기간이 하나라도 있거나 차이 ≤ 0인 기간이 있으면) 상한 80. 계산된 기간이 1개면 상한 없음. 20세션 수익률이 방어 또는 공격 쪽에 하나도 없으면 50·미사용. `data_available` = (20세션 수익률이 있는 ETF 수 ÷ 8) ≥ 0.75. 읽는 시점 행에 무효 close가 하나라도 있으면 전체 미사용 | 코드 확인 |
| R-08 | 시장 폭 괴리 | 200DMA 출처 우선순위: CLI > CSV 자동(꺼져 있지 않을 때) > 없음. 없으면 50·미사용(50DMA만 있어도 미사용). S&P 52주 고점 대비 거리(시세 `price`, `yearHigh`; 고점 ≤ 0이면 0%)가 −5% 이상이면 "고점 근처". 200DMA 비율을 선형 구간 점수로(C-06), 고점 근처가 아니면 ×0.5, 50DMA < 30이고 고점 근처면 +10, 50DMA > 70이면 −5, 반올림·0~100. CSV 값이 오래돼도(영업일 5일 초과) 경고만 하고 점수는 그대로 | 코드 확인 |
| R-09 | 지수 기술 상태 | 21행 미만인 지수는 제외. 체크 7개 가산(C-07): 현재가(시세가 있으면 시세 `price`) < 21EMA +8, < 50EMA +12, 21EMA < 50EMA +10, < 200SMA +15(200행 이상일 때), 최근 15행 중 3~10행 전 고점 대비 2% 초과 하락 +10, 20행 고점 하락 패턴 +10, 최근 5세션 중 0.5% 이상 갭 하락에 거래량 10% 초과 증가 +10. 사용 가능한 지수 점수를 단순 평균한다(0~100 재척도화 없음, 이론 최대 75). 어느 지수든 전체 close·앞 20행 high·앞 6행 volume·앞 5행 open에 무효 값이 있으면 컴포넌트 전체 미사용. 두 지수 모두 21행 미만이면 50·미사용 | 코드 확인 |
| R-10 | 심리·투기 | VIX·put/call·기간구조 셋 다 없으면 50·미사용(신용잔고만 있어도 미사용). 아니면 가산(C-08): put/call 0~35, VIX −8~25, 기간구조 −8~25, 신용잔고 0~15, 합을 0~100으로 자른다. 기간구조 출처: CLI > VIX/VIX3M 비율 자동 분류(< 0.85 steep_contango, < 0.95 contango, ≤ 1.05 flat, 그 외 backwardation; VIX3M ≤ 0이면 없음) > 없음 | 코드 확인 |
| R-11 | 상관 보정 | 원점수에서 `distribution_days`와 `defensive_rotation`이 둘 다 ≥ 80이면 가중치가 낮은 쪽(`defensive_rotation`)을 ×0.8. 가용성과 무관하게 원점수로 판정한다 | 코드 확인 |
| R-12 | 합산 | `data_availability`에 없는 키는 사용 가능으로 본다. 사용 가능한 컴포넌트의 가중치(C-01)를 합 1로 재정규화해 보정 점수와 곱해 더하고 소수 1자리 반올림. 사용 가능한 컴포넌트가 0개일 때만 점수 null(가용성 하한은 1개) | 코드 확인 |
| R-13 | 구간 매핑 | 반올림된 합산 점수로 ≤ 20 Green(100%), ≤ 40 Yellow(80-90%), ≤ 60 Orange(60-75%), ≤ 80 Red(40-55%), 그 외 Critical(20-35%). 위험 예산은 정책 문자열이고 계산값이 아니다(C-02) | 코드 확인 |
| R-14 | 데이터 품질 라벨 | 사용 가능 6개 Complete, 4~5개 Partial, 3개 이하 Limited. 라벨은 점수를 막지 않는다 | 코드 확인 |
| R-15 | 신선도 | 날짜가 주어진 입력마다 평가일까지 XNYS 영업일 수(시작 제외·끝 포함)로 ≤ 1 → 1.0, ≤ 3 → 0.95, ≤ 7 → 0.85, 그 외 0.70. 파싱 실패·미래 날짜는 0.70. `overall_confidence`는 최솟값(입력 없으면 1.0). 200DMA가 CSV에서 왔으면 CSV 날짜를 쓴다. 점수·구간에 반영되지 않는다 | 코드 확인 |
| R-16 | 직전 실행 대비 변화 | `--output-dir`의 `market_top_*.json` 중 이름 정렬 마지막 파일을 읽는다(읽기 실패는 첫 실행으로 처리). 컴포넌트별·합산 점수 차이의 절댓값 ≤ 3이면 `stable`, 양수 `worsening`, 음수 `improving`. 점수에 영향 없음 | 코드 확인 |
| R-17 | 내장 FTD 점검 | 합산 null이면 `applicable: true, data_available: false`. 40 미만이면 `applicable: false`. S&P 일봉이 10행 미만이면 `applicable: true`, `reason` "Insufficient data for FTD analysis"(`data_available` 키 없음). 최근 40행 안 close·volume·high·low에 무효 막대가 있으면 `applicable: true, data_available: false`, `data_gaps`. 그 외 S&P 최근 40행에서 스윙 저점(20행 안 고점 대비 −3% 이하, 하락일 3개 이상, 국소 저점)을 찾고, 랠리 1일(전일 대비 상승 또는 당일 범위 상위 50%) 뒤 4~7일째 +1.5% 이상·거래량 증가면 FTD. 종가가 스윙 저점 아래면 재설정. 점수에 영향 없음. 03 스펙 ftd-detector 규칙(1.25%, 4~10일)과 다르다 | 코드 확인 |
| R-18 | 과거 비교·시나리오 | 6개 모두 사용 가능하고 0~100 유한수일 때만 과거 천장 4개 패턴과 가중 제곱합 거리를 계산하고 가중 RMS ≤ 15면 비교 가능. 시나리오 4개는 합산 점수가 null이 아닐 때만 만든다. 점수에 영향 없음 | 코드 확인 |
| R-19 | 다운스트림(exposure-coach) | JSON에 `evaluation_coverage` 키가 없으므로 입력 사용 가능으로 본다. `composite.data_available == false` 또는 `composite.composite_score == null`이면 top risk 입력 없음. 아니면 `int(100 − composite_score)`를 0~100으로 잘라 "높을수록 안전" 점수로 뒤집어 가중치 0.20으로 쓴다. `data_quality`는 이 경로에서 읽지 않는다 | 코드 확인 |
| R-20 | CLI 값 범위 | `SKILL.md`의 유효 범위(50DMA 20~100, put/call 0.30~1.50)를 코드는 검사하지 않는다. 범위 밖 값도 그대로 구간 규칙에 들어간다 | 코드 확인 |
| R-21 | 출력 폴더 없음 | `--output-dir` 폴더를 만들지 않는다. 직전 리포트 탐색은 빈 결과(첫 실행)로 넘어가지만, 모든 계산 뒤 JSON 쓰기에서 `FileNotFoundError`가 잡히지 않아 traceback과 함께 비정상 종료하고 파일이 남지 않는다(ftd-detector·IBD 모니터는 `makedirs` 호출) | 코드 확인 |

- 불변식: 각 컴포넌트 `score`는 0~100 정수다. 미사용 컴포넌트의 실효 가중치는 0이고 나머지 실효 가중치 합은 1이다. 위험 예산·권고 행동은 구간에서만 정해진다.
- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-03, R-05, R-09 | FMP 일봉이 항상 최신이 앞인가. 코드는 정렬하지 않고 그 순서를 가정한다(`fmp_client.py` 주석은 "verified live") | 오름차순으로 오면 모든 컴포넌트가 오래된 행을 최신으로 읽는다. 재구현 때 정렬할지 정해야 한다 | FMP 공식 문서 또는 실제 응답 |
| U-02 | R-08 | TraderMonty CSV의 `Breadth_Index_Raw`가 "S&P 500 중 200일선 위 종목 비율(0~1)" 그대로인가 | 다른 정의(평활값 등)면 C-06 구간표의 의미가 달라진다 | CSV를 만드는 market-breadth-analysis 레포 코드 |
| U-04 | R-06, R-08 | FMP 시세 `yearHigh`가 장중 고가 기준인가. yfinance 대체 경로는 252행 장중 `high` 최댓값을 쓴다 | 고점 거리 −5%·−10% 경계 판정이 공급자 경로마다 달라질 수 있다 | FMP 문서 |

- 확인 한계: 스크립트를 실행하지 않았다(읽기 전용 규칙). WebSearch 값의 실제 출처 품질과 FMP 요금제별 지수 데이터 제공 여부는 코드 밖이다.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/market-top-detector/scripts/scorer.py:L26-L47` `COMPONENT_WEIGHTS`, `CORRELATION_*` | 가중치 0.25/0.20/0.15/0.15/0.15/0.10, 상관 쌍·임계 80·할인 0.8 | R-11, R-12 |
| C-02 | `skills/market-top-detector/scripts/scorer.py:L90-L303` `calculate_composite_score`, `_interpret_zone` | 재정규화·반올림·null 처리·품질 라벨·출력 dict·구간표 | R-11~R-14 |
| C-03 | `skills/market-top-detector/scripts/calculators/distribution_day_calculator.py:L26-L228` | 분산일·정체일 판정, 군집 ×1.15, 개수→점수표 | R-05 |
| C-04 | `skills/market-top-detector/scripts/calculators/leading_stock_calculator.py:L26-L317` | 후보 풀·동적 선택, ETF 악화 점수, ×1.3 증폭, 가용률 0.75 | R-04, R-06 |
| C-05 | `skills/market-top-detector/scripts/calculators/defensive_rotation_calculator.py:L29-L237` | ETF 목록, 기간 가중치, 선형 구간 점수, 확인 상한 80 | R-07 |
| C-06 | `skills/market-top-detector/scripts/calculators/breadth_calculator.py:L26-L118` | 고점 근처 판정, 200DMA 선형 점수, 반감, 50DMA 보정 | R-08 |
| C-07 | `skills/market-top-detector/scripts/calculators/index_technical_calculator.py:L30-L270`, `skills/market-top-detector/scripts/calculators/math_utils.py:L9-L38` `calc_ema` | 7개 체크포인트·패턴 탐지·평균. EMA는 최신이 앞인 입력을 뒤집어 처음 period개 SMA로 시작 | R-09 |
| C-08 | `skills/market-top-detector/scripts/calculators/sentiment_calculator.py:L45-L181`, `skills/market-top-detector/scripts/fmp_client.py:L514-L549` `get_vix_term_structure` | 심리 가산표, VIX/VIX3M 분류 | R-10 |
| C-09 | `skills/market-top-detector/scripts/price_bar_utils.py:L8-L36`, `skills/market-top-detector/scripts/_price_bars.py:L24-L99` | 유효 가격 판정, 대체 필드, 무효 막대 보고, 미사용 변환 | R-05~R-09 |
| C-10 | `skills/market-top-detector/scripts/market_top_detector.py:L162-L343` | 신선도 계수, 직전 리포트·변화량, 평가일 절단, 미래 날짜 거부 | R-01, R-03, R-15, R-16 |
| C-11 | `skills/market-top-detector/scripts/breadth_csv_client.py:L20-L137` | CSV URL, 평가일 이하 마지막 행, ×100, 신선도 5영업일 | R-08 |
| C-12 | `skills/market-top-detector/scripts/scorer.py:L306-L522` `detect_follow_through_day` | 내장 FTD 점검 | R-17 |
| C-13 | `skills/market-top-detector/scripts/historical_comparator.py:L13-L154`, `skills/market-top-detector/scripts/scenario_engine.py:L12-L125` | 과거 패턴 점수표·RMS 허용치, 시나리오 4개 | R-18 |

### 1.6 수락 사례

출처: 모두 구현에서 도출(실행하지 않음).

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-12, R-13 | 6개 모두 사용 가능, 점수 45/52/82/20/42/62(C-01 키 순서) | 합산 점수가 40 초과 60 이하, zone `Orange (Elevated Risk)`, risk_budget `60-75%` |
| T-02 | R-11 | `distribution_days` 85, `defensive_rotation` 90 | `defensive_rotation`의 `adjusted_score`가 원점수의 0.8배, `correlation_adjustment`에 1건, `strongest_warning`은 보정 전 점수 기준 |
| T-03 | R-12, R-14 | 3개만 사용 가능 | 합산 점수 = 그 3개 가중치를 합 1로 재정규화한 가중합, 라벨 Limited, 점수는 null 아님 |
| T-04 | R-12, R-17, R-18 | 6개 모두 미사용 | `composite_score` null, zone `Unavailable`, `composite.data_available` false, FTD `applicable: true, data_available: false`, scenarios 빈 목록 |
| T-05 | R-13 | 합산 점수 20.0 / 20.1 | Green / Yellow |
| T-06 | R-08 | 200DMA 62.26, 50DMA 없음, 지수 고점 대비 −2% | 시장 폭 점수는 60~70% 구간의 선형 보간값(30과 5 사이), `data_available` true |
| T-07 | R-08 | T-06과 같은 200DMA, 지수 고점 대비 −8% | T-06 점수의 절반을 반올림한 값 |
| T-08 | R-10 | VIX·put/call·기간구조 없음, 신용잔고 YoY 40 | 50·미사용(신용잔고 무시) |
| T-09 | R-01 | `--as-of` 어제 날짜 | 종료 코드 2, 파일 없음 |
| T-10 | R-01 | `--put-call 0.67`과 내일 날짜의 `--put-call-date` | 종료 코드 2 |
| T-11 | R-05 | S&P 앞 26행 중 한 행의 volume 누락 | 분산일 컴포넌트 `score` 50, `data_available` false, `data_gaps`에 S&P 500 항목. 합산에서 빠짐 |
| T-12 | R-19 | `composite_score` 72.4 | exposure-coach top risk 입력 27 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map

| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/market-top-detector/scripts/market_top_detector.py:L62-L69` `_iso_date`, `skills/market-top-detector/scripts/market_top_detector.py:L346-L363` `main`, C-10 `_future_dated_scored_inputs` | 본문 읽음 |
| R-02 | `skills/market-top-detector/scripts/market_top_detector.py:L371-L414`(QQQ 경고 L411-L414), `skills/market-top-detector/scripts/fmp_client.py:L204-L210`, `skills/market-top-detector/scripts/calculators/index_technical_calculator.py:L127-L131`(시세 없으면 최신 종가), `market_top_detector.py:L466-L467`, `L480`, `L539`(받은 쪽 사용) | 본문 읽음 |
| R-03 | `skills/market-top-detector/scripts/market_top_detector.py:L298-L319`, `skills/market-top-detector/scripts/market_top_detector.py:L388-L468` | 본문 읽음 |
| R-04 | C-04 `select_dynamic_basket`, `skills/market-top-detector/scripts/market_top_detector.py:L438-L454` | 본문 읽음 |
| R-05 | C-03 | 본문 읽음. 이 skill의 분산일은 이른 마감(early close) 보정 없이 직전 행 거래량과 비교하고 5% 반등 무효화가 없다(03 스펙의 두 구현과 다름). module docstring은 군집 ×1.15를 적지 않는다 |
| R-06 | C-04 `calculate_leading_stock_health`, `_evaluate_etf`, `skills/market-top-detector/scripts/market_top_detector.py:L438-L454`(60행 요청) | 본문 읽음. 이 진입점은 60행만 요청하므로 200일선 직접 계산 분기는 실행되지 않는다(요청 길이와 분기 조건으로 확인). module docstring의 "Weighted average"와 달리 본문은 단순 평균 |
| R-07 | C-05(`defensive_rotation_calculator.py:L76` `defensive_leading: relative > 0`, `L149-L160` 계산 안 된 기간도 `all_defensive = False`, `L172-L180` 상한), `skills/market-top-detector/scripts/market_top_detector.py:L456-L468`(50행 요청) | 본문 읽음. module docstring의 계단식 구간표(음수 → 0)와 달리 본문은 구간 안 선형 보간이고 −2%~0%를 0~20으로 잇는다 |
| R-08 | C-06, C-11, `skills/market-top-detector/scripts/market_top_detector.py:L495-L534` | 본문 읽음. module docstring의 계단 구간표(100/80/60/35/10)와 달리 본문은 100→55→30→5 선형, 70% 이상은 5 |
| R-09 | C-07, `skills/market-top-detector/scripts/market_top_detector.py:L536-L541` | 본문 읽음. module docstring "scaled to 0-100"과 달리 본문은 평균만 내고 재척도화하지 않는다 |
| R-10 | C-08, `skills/market-top-detector/scripts/market_top_detector.py:L416-L436`, `skills/market-top-detector/scripts/market_top_detector.py:L543-L551` | 본문 읽음. 공급자가 VIX 가격 0을 주면 콘솔은 "unavailable"로 찍지만 0이 그대로 넘어가 VIX < 12 → +25가 된다(`market_top_detector.py:L420-L424`) |
| R-11 | C-01, `skills/market-top-detector/scripts/scorer.py:L50-L87` `_apply_correlation_adjustment` | 본문 읽음 |
| R-12 | C-02(`scorer.py:L106-L154`), `skills/market-top-detector/scripts/market_top_detector.py:L572-L590` | 본문 읽음. "가용성 하한 1개"는 `available_weight == 0` 분기만 있다는 뜻으로, `scorer.py` 전체를 읽어 다른 하한이 없음을 확인. 호출자 `market_top_detector.py`도 품질 라벨로 막지 않는다 |
| R-13 | C-02 `_interpret_zone` | 본문 읽음. module docstring의 정수 구간(0-20, 21-40)과 달리 본문은 `<= 20` 같은 실수 비교라 20.5는 Yellow |
| R-14 | `skills/market-top-detector/scripts/scorer.py:L156-L183` | 본문 읽음 |
| R-15 | C-10 `compute_data_freshness`, `skills/market-top-detector/scripts/utils.py:L12-L26`, `skills/market-top-detector/scripts/market_top_detector.py:L555-L564` | `grep -rn "overall_confidence\|data_freshness" skills/market-top-detector/scripts` 결과는 정의·대입·출력·테스트뿐이고 점수 계산에서 읽는 곳이 없다. 범위는 이 skill 폴더. markdown 생성기의 표시 사용 여부는 범위 밖 |
| R-16 | C-10 `_load_previous_report`, `_compute_deltas`, `skills/market-top-detector/scripts/market_top_detector.py:L603-L627` | 본문 읽음 |
| R-17 | C-12(`scorer.py:L343-L348` 10행 미만, `scorer.py:L359-L372` 무효 막대), `skills/market-top-detector/scripts/market_top_detector.py:L633` | 본문 읽음. docstring "composite > 40"과 달리 본문은 40 이상이면 적용. docstring의 Day 1 "close > previous close"와 달리 본문은 범위 상위 50%도 Day 1. `scorer.py:L431-L432` 주석은 ftd-detector 상태 기계를 따른다고 쓰지만 임계값(1.5%, 4~7일, 40행)이 ftd-detector(1.25%, 4~10일, 500행 재생)와 다르다 |
| R-18 | C-13 | 본문 읽음 |
| R-19 | `skills/exposure-coach/scripts/calculate_exposure.py:L26`, `skills/exposure-coach/scripts/calculate_exposure.py:L228-L245` `extract_top_risk_score`, `skills/exposure-coach/scripts/evaluation_coverage.py:L58-L65` | 본문 읽음. market-top JSON을 조립하는 `market_top_detector.py:L667-L706`에 `evaluation_coverage` 키가 없다. `data_quality` 검사(`calculate_exposure.py:L72-L94`)는 regime 입력 함수 안에 있어 top risk 경로와 무관 |
| R-20 | `skills/market-top-detector/scripts/market_top_detector.py:L83-L109`, `skills/market-top-detector/SKILL.md:L86-L99` | argparse `type=float`만 있음 |
| R-21 | `skills/market-top-detector/scripts/market_top_detector.py:L148`, `L226-L238` `_load_previous_report`(glob), `L708-L713`, `L737-L744`(달력 예외만 잡음), `skills/market-top-detector/scripts/report_generator.py:L12-L16` `generate_json_report` | 본문 읽음. `grep -n "makedirs\|mkdir"` 두 파일 0건. 실행하지 않았고, 폴더 없는 경로에 `open(..., "w")`가 실패하는 것은 Python 표준 동작에 기댄다 |
| T-01, T-03 | `skills/market-top-detector/scripts/scorer.py:L526-L602` `__main__` 자체 점검 입력 참고 | 기대 관계는 구현에서 도출 |
| T-12 | `skills/exposure-coach/scripts/calculate_exposure.py:L245` | `int(100 - 72.4)` = 27 |

### 2.2 코드 읽는 순서

`market_top_detector.py` `main`(L346~) → `calculators/*.py` → `scorer.py` `calculate_composite_score` → `price_bar_utils.py`(무효 막대 규칙) → `fmp_client.py`(endpoint·대체 경로). 수집과 계산이 `main` 한 함수에 순서대로 있고 캐시는 프로세스 메모리 dict뿐이다.

### 2.4 검토 기록

- 방식: 독립 검토(검토자 서브에이전트) + 작성 세션 반영
- 대조한 R-ID: R-01~R-20 전부. 일치: R-01, R-03~R-06, R-08~R-16, R-18~R-20. 불일치→수정: R-02(QQQ 시세·일봉 중 하나만 없어도 경고, 받은 쪽은 사용, 시세 없으면 R-09는 종가를 현재가로), R-07(상한 80 조건: 계산되지 않은 기간도 방어 우위 아님으로 취급, 방어 우위는 차이 > 0 엄격), R-17(10행 미만 "Insufficient data"와 40행 안 무효 막대 경로 누락). 수락 사례 T-01, T-02, T-05~T-08, T-11, T-12 일치. T-01·T-03 근거의 `__main__` 시작 줄을 L526으로 고쳤다. 작성 세션이 R-21(출력 폴더 없음)을 추가하고 U-03을 닫았다(`report_generator.py:L12-L16`, `market_top_detector.py:L708-L713`, `L737-L744` 확인)
- 대조하지 않은 R-ID: R-21(검토 뒤 추가), 수락 사례 T-03, T-04, T-09, T-10
- 재구현: 미수행
