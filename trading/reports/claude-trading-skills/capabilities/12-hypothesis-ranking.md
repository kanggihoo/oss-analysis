---
sha: "9d83e780186940c9e2fff093c8eb5aa9a76ad2c2"
created: 2026-12-03
updated: 2026-12-03
sources:
  - skills/trade-hypothesis-ideator/SKILL.md
  - skills/trade-hypothesis-ideator/scripts/run_hypothesis_ideator.py
  - skills/trade-hypothesis-ideator/scripts/pipeline/normalize.py
  - skills/trade-hypothesis-ideator/scripts/pipeline/evidence_extractor.py
  - skills/trade-hypothesis-ideator/scripts/pipeline/ranking.py
  - skills/trade-hypothesis-ideator/scripts/pipeline/format_output.py
  - skills/trade-hypothesis-ideator/scripts/pipeline/strategy_exporter.py
  - skills/trade-hypothesis-ideator/prompts/system_prompt.md
  - skills/trade-hypothesis-ideator/prompts/developer_prompt_template.md
  - skills/trade-hypothesis-ideator/prompts/critique_prompt_template.md
  - skills/trade-hypothesis-ideator/references/evidence_quality_guide.md
  - skills/trade-hypothesis-ideator/references/hypothesis_types.md
  - skills/trade-hypothesis-ideator/schemas/input_bundle.schema.json
  - skills/trade-hypothesis-ideator/schemas/hypothesis_card.schema.json
  - skills/trade-hypothesis-ideator/schemas/raw_hypotheses.schema.json
  - skills/trade-hypothesis-ideator/examples/example_input.json
  - skills/edge-candidate-agent/scripts/candidate_contract.py
  - workflows/multi-asset-opportunity-daily.yaml
  - skills-index.yaml
depends: []
status: ready
---

# 가설 카드 생성·순위 점수 (trade-hypothesis-ideator)

> 전략 맥락·시장 맥락·제약·매매 기록 요약을 담은 입력 bundle을 받아, 코드가 증거 요약을 만들고(pass 1) LLM이 가설 카드와 6개 컴포넌트 점수(1~5)를 매기면, 코드가 가중합 `priority_score`로 순위를 매기고 guardrail을 통과한 카드만 bundle·리포트로 내며 선택적으로 `pursue` 카드를 전략 YAML로 내보낸다.

<!-- 범위: 사용자 승인 "점수 산정 기준, 점수에 필요한 데이터, 점수 내는 과정". markdown 리포트 문구, 테스트, 패키징은 뺐다. 다운스트림이 읽는 파일 필드(output_bundle.json, strategy.yaml 기본값)는 넣었다. -->

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. **입력 검증(코드).** `--input` bundle JSON을 읽어 필수 4개 블록(`objective`, `strategy_context`, `constraints`, `market_context`)을 검사하고 선택 필드에 기본값을 채운다. 실패하면 exit 1.
2. **pass 1: 증거 요약(코드).** `--hypotheses`가 없으면 bundle에서 7개 증거 목록을 뽑아 `evidence_summary.json`(구조화 요약 + markdown `prompt_ready_text`)을 쓰고 끝난다.
3. **가설 생성·자체 점수(LLM, 스크립트 밖).** SKILL.md 절차대로 Claude가 `prompts/system_prompt.md` + `developer_prompt_template.md`(`{{evidence_summary}}` 자리에 pass 1 텍스트)로 1~5개 카드를 만들고, 카드마다 `score_components` 6개(1~5)와 `recommendation`(pursue/park/reject)을 정한다. `critique_prompt_template.md`로 비평한 뒤 카드를 고쳐 `{"hypotheses": [...]}` 파일로 저장한다.
4. **pass 2: 검증·순위(코드).** `--hypotheses` 파일을 형식 검증하고, 카드마다 `priority_score = Σ 가중치·컴포넌트`를 다시 계산해 내림차순 정렬한다.
5. **guardrail(코드).** 필수 필드, 금지 문구, 중복 카드, 입력 제약(데이터 해상도·포지션 수·포지션 크기) 위반을 한 번에 모아 하나라도 있으면 아무 파일도 쓰지 않고 exit 1.
6. **출력(코드).** `output_bundle.json`, `hypothesis_report.md`를 쓴다. `--export-strategies`면 `pursue`이면서 진입 계열을 추론할 수 있는 카드만 `strategies/<candidate_id>/{strategy.yaml, metadata.json}`과 `strategy_exports.json`으로 내보낸다.

### 1.2 범위·통합 지점 [필수]
- 제공: 입력 bundle 검증, 증거 요약 텍스트, 카드 형식 검증, 결정적 우선순위 점수와 정렬, guardrail, 다음 행동 목록, 전략 후보 export.
- 제외: 카드 본문·점수·권고를 만드는 LLM 추론 자체(스크립트 밖. 프롬프트 문구만 1.4에 적는다), markdown 리포트 레이아웃, 테스트, 패키징.
- **LLM과 코드의 경계(핵심)**: 컴포넌트 점수 6개와 `recommendation`, `confidence`, 카드 문장 전부는 LLM이 정한다. 코드는 점수를 **만들지 않고** 범위 검사 후 가중합·정렬만 한다. LLM이 넣은 `priority_score`는 필수 키지만 값은 버리고 다시 계산한다. `recommendation`은 점수와 무관하게 LLM 값 그대로 쓰이며, export 여부를 가른다.
- 외부 의존·선행 계약: 네트워크·API 키 없음. PyYAML 필수: `run_hypothesis_ideator.py:21`이 `strategy_exporter`를 모듈 최상단에서 import하고 그 모듈이 `import yaml`(`strategy_exporter.py:12`)을 하므로, PyYAML이 없으면 `--export-strategies` 여부와 무관하게 pass 1·pass 2 모두 시작 시 ImportError로 끝난다. export는 같은 저장소의 `skills/edge-candidate-agent/scripts/candidate_contract.py`를 경로로 동적 import해 검증한다(파일이 없으면 RuntimeError).
- 소유 상태·부작용: `--output-dir`(입력을 읽기 전에 생성)에 pass 1은 `evidence_summary.json`, pass 2는 `output_bundle.json`, `hypothesis_report.md`, 선택적으로 `strategy_exports.json`과 `strategies/edge_<id>_v1/`. 같은 이름은 덮어쓴다. 실행 간 상태는 없다.
- 상위 workflow: `workflows/multi-asset-opportunity-daily.yaml` step 4가 macro·theme·news 산출물을 "consume"한다고 적지만, 그 산출물을 입력 bundle로 바꾸는 코드는 없다(R-12). bundle 조립은 Claude·사람 몫이다.

### 1.3 인터페이스와 데이터 의미 [필수]

**CLI**

| 옵션 | 기본값 | 의미 |
|---|---|---|
| `--input` | 필수 | 입력 bundle JSON |
| `--hypotheses` | 없음 | 있으면 pass 2, 없으면 pass 1 |
| `--output-dir` | 필수 | 출력 디렉터리(없으면 생성) |
| `--export-strategies` | off | pass 2 성공 뒤 export |

**입력 bundle(점수에 쓰이는 데이터)**

| 필드 | 타입 | 필수·검증 | 쓰임 |
|---|---|---|---|
| `objective.goal`, `objective.focus_area` | string | 비어 있지 않은 문자열 | `goal`은 logging payload. 증거 요약 텍스트에는 들어가지 않는다 |
| `strategy_context.strategy_name`, `.summary` | string | 비어 있지 않음 | 검증만. 요약 텍스트에 없음 |
| `strategy_context.known_pain_points` | list[string] | 선택 | "Primary issues" |
| `constraints.execution_constraints`, `.risk_constraints` | list | list여야 함 | "Execution constraints"(둘을 이어 붙임). `risk_constraints`는 guardrail 위반 검사에도 쓰임 |
| `constraints.data_constraints` | list[string] | 선택(검증 없음) | guardrail의 tick/sub-second 검사에만 쓰임 |
| `market_context.summary` | string | 비어 있지 않음 | 검증만 |
| `market_context.regime_tags`, `.observations` | list[string] | 선택 | "Regime characteristics"(이어 붙임) |
| `trade_log_summary.common_winner_traits` / `common_loser_traits` | list[string] | 선택(기본 null) | "Winning patterns" / "Losing patterns" |
| `feature_inventory` | list[string] | 선택(기본 []) | "Available features" |
| `journal_snippets[]` | `{date, note, outcome}` | 선택(기본 []) | outcome이 `promising`이 **아닌** 항목의 note만 `[outcome] note`로 "Rejected directions"(R-02) |
| `performance_summary`, `qualitative_notes`, `artifacts` | | 선택(기본 null/[]/[]) | 요약 텍스트에 들어가지 않는다. logging payload의 `sources_used`에만 이름이 남는다 |

**가설 카드(LLM 작성 → 코드 검증)**

| 필드 | 타입 | 의미·제약 |
|---|---|---|
| `hypothesis_id`, `title`, `thesis`, `problem_target`, `mechanism`, `expected_impact`, `rationale`, `confidence` | string(코드는 존재만 검사) | `confidence`는 자유 문자열이며 점수에 쓰이지 않는다 |
| `evidence_basis`, `kill_criteria` | 비어 있지 않은 list | |
| `proposed_rule_changes` | list[`{component, change}`] (스키마 기준) | 코드는 존재만 검사. `component=="entry_logic"` 행이 export 진입 조건이 된다 |
| `key_risks`, `assumptions`, `dependencies` | list(스키마) | 존재만 검사 |
| `minimum_viable_experiment` | `{goal, setup, metrics, sample_size, duration}` | pass 2 출력 검증에서 각 값이 None·공백 문자열이면 실패 |
| `score_components` | 6개 키, 각 숫자(bool 제외) 1~5 | 정확히 6개 키. 다른 키가 있으면 실패 |
| `priority_score` | 아무 값(키는 필수) | 코드가 덮어쓴다 |
| `recommendation` | `pursue` / `park` / `reject` | LLM 결정. export 게이트 |

**점수·출력**

| 필드 | 범위·방향 | 의미 |
|---|---|---|
| `priority_score` | 1.00~5.00, 높을수록 우선 | C-01 가중합, 소수 2자리 |
| `output_bundle.json` | | `generated_at_utc`, `summary`(1위 카드 id·제목·점수), `state_assessment`(고정 문구), `hypotheses`(점수 내림차순, 원 카드 필드 + 재계산 점수), `selected_next_actions`, `warnings`(항상 []), `logging_payload{objective, sources_used, hypothesis_ids, selected_next_actions, warnings}` |
| `strategy.yaml` | edge-finder-candidate/v1 | R-10 |
| `strategy_exports.json` | | `{generated_at_utc, count, candidate_ids}` |

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 입력 파일 없음·JSON 오류·필수 블록 검증 실패 | `[ERROR]` 메시지(검증 오류는 전부 나열) 후 exit 1. 출력 디렉터리는 이미 만들어졌고 파일은 쓰지 않는다 | 코드 확인 |
| R-02 | pass 1 | 7개 목록을 C-03 규칙으로 뽑는다. 문자열이 아니거나 공백뿐인 항목은 버린다. 단 저널은 예외로 `note`·`outcome`을 `str()`로 바꾼 뒤 strip한다: outcome(소문자화)이 `promising`이면 버리고, note가 빈 문자열이면 버리며, outcome이 비었으면 `[unknown] note`로 쓴다(outcome이 JSON null이면 `str(None)`이라 `[none]`). `promising` 저널은 어디에도 들어가지 않는다. 빈 목록은 `- (none)`. `evidence_summary.json`에 `generated_at_utc`, `objective`, `evidence_summary`, `prompt_ready_text`를 쓰고 exit 0 | 코드 확인 |
| R-03 | LLM 가설 생성 | 시스템 프롬프트 요구: 주어진 증거만 사용, 확실성 주장·금지 문구 금지, kill criteria와 MVE 명시, recommendation은 {pursue, park, reject}, score_components 각 [1, 5]. 개발자 프롬프트는 명확한 메커니즘, 가용 feature로 검증 가능성, 무효화 조건·제약 인식을 요구한다. **점수 1과 5의 기준(앵커), 컴포넌트별 정의, recommendation과 점수의 관계는 프롬프트에 없다**(U-01, U-02) | 코드 확인(프롬프트 문구) |
| R-04 | LLM 비평 | 비평 프롬프트는 근거 없는 주장, 과적합·실행 현실성, kill criteria의 객관성, 더 좁은 MVE를 hypothesis_id별 bullet로 내라고 한다. 비평 결과를 pass 2가 읽는 경로는 없다 | 코드 확인 |
| R-05 | pass 2 원시 카드 검증 | 최상위 키는 `hypotheses`만(다른 키 있으면 오류), list, 1~5개. 카드마다 18개 필수 키 존재, recommendation 값, evidence_basis·kill_criteria 비어 있지 않은 list, MVE dict에 5개 키 존재, score 6개 키가 숫자 1~5. 오류를 전부 모아 exit 1 | 코드 확인 |
| R-06 | 순위 점수 | `priority_score = round(0.25·evidence_strength + 0.20·mechanism_clarity + 0.20·feasibility + 0.15·expected_payoff + 0.10·novelty + 0.10·test_efficiency, 2)`. 가중치 합이 1이라 1~5 범위. 카드는 deep copy 후 점수만 덮어쓰고, 점수 내림차순 안정 정렬(동점은 입력 순서 유지). score_components에 6개 밖의 키가 있으면 여기서 ValueError → exit 1(R-05는 추가 키를 잡지 않는다) | 코드 확인 |
| R-07 | 점수와 권고 | 코드는 `recommendation`을 점수로 정하거나 대조하지 않는다. 점수 1.0인 `pursue`도, 5.0인 `reject`도 그대로 통과한다. 결측 컴포넌트를 채우는 규칙도 없다(하나라도 없으면 실패) | 코드 확인 |
| R-08 | 출력 guardrail | C-05 규칙: 카드 필수 키, MVE 값 비어 있지 않음, recommendation, 금지 문구 6개(카드의 모든 문자열 값과 bundle `summary`/`state_assessment`, 대소문자 무시 부분 일치), 중복(같은 id, 정규화한 `problem_target+mechanism` 쌍, 불용어 뺀 제목 유사도 >0.8), 제약 위반(R-09). 하나라도 있으면 `output validation failed`로 exit 1, bundle·리포트를 쓰지 않는다 | 코드 확인 |
| R-09 | 제약 위반 판정 | 키워드·정규식 기반: `data_constraints` 문장에 `sub-second`나 `tick`이 **부분 문자열로** 있으면(`Ticker universe ...`처럼 `ticker`가 든 문장도 해당) 카드 전체 문자열에 `tick`·`tick-level`·`sub-second`·`millisecond`가 부분 문자열로 하나라도 있을 때 위반. 단어 경계가 없어 `ticker`·`ticket`·`sticky`·`stick`도 걸리고, 부정문도 위반. `risk_constraints`의 `max N (concurrent) position(s)`보다 큰 `M position(s)`가 카드에 있으면 위반. `max (single-)position size X%` / `max X% position`보다 큰 `Y% position|allocation|capital`이 있으면 위반. 검사는 소문자 변환 텍스트에서 한다 | 코드 확인 |
| R-10 | 다음 행동·export | `selected_next_actions` = `pursue` 카드 MVE `goal`마다 `Run MVE: <goal>`, 없으면 고정 문구 1개. export 후보 = `pursue` + 진입 계열 추론 성공. 계열 추론: 제목·thesis·모든 rule change의 change 문장을 이어 소문자로 만든 텍스트에 `gap_open_scored`/`gap open scored`가 있으면 제외. 계열 키워드 `pivot_breakout`(breakout, pivot, vcp, contraction, volatility contraction), `gap_up_continuation`(gap, earnings gap, continuation, gap-up, vwap hold)마다 텍스트에 부분 문자열로 들어 있는 키워드 개수를 점수로 센다(키워드끼리 겹쳐 `gap-up` 하나로 gap·gap-up 2점). 0점 계열은 빼고, 남은 계열이 없으면 제외. 두 계열이 모두 점수가 있고 첫 `entry_logic` 행의 change가 비어 있지 않으면 그 문장에서 키워드가 걸린 계열이 하나면 그것, 둘이면 전체 점수가 큰 쪽(동점이면 dict 순서상 `pivot_breakout`). entry_logic이 없거나 어느 계열에도 안 걸리면 전체 점수 최댓값, 동점이면 알파벳순 첫째(`gap_up_continuation`). 진입 조건은 `entry_logic` 행의 change, 없으면 계열 기본값. 나머지 블록(universe·exit·risk·cost·promotion gate·탐지 파라미터)은 고정 기본값(C-06) | 코드 확인 |
| R-11 | export 실패 | 계약 검증 오류가 있으면 ValueError를 잡지 않아 traceback으로 비정상 종료한다. 이때 bundle·리포트와 앞서 성공한 후보 디렉터리는 이미 쓰였고 `strategy_exports.json`은 쓰이지 않는다. candidate id는 `edge_<id를 소문자·[a-z0-9_]로 정규화>_v1`이라 정규화 결과가 같은 카드는 같은 디렉터리를 덮어쓴다 | 코드 확인 |
| R-12 | 상위 입력 연결 | theme-detector·macro-regime-detector·뉴스 산출물을 이 스킬 입력 bundle로 바꾸는 코드는 기준 SHA에서 찾지 못했다. workflow manifest의 `consumes`는 안내이며, bundle 조립(어떤 테마 점수를 어느 필드에 넣을지)은 Claude·사람 판단이다 | 코드 확인(검색 범위는 2.1) |

- 불변식: 같은 `--hypotheses` 파일이면 `priority_score`·순서가 같다(시각 필드 제외). pass 2가 exit 0이면 출력된 모든 카드는 guardrail을 통과했다. 코드가 만든 점수는 LLM 점수의 선형 결합일 뿐이라 LLM 점수의 근거 품질을 보장하지 않는다.
- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-03, R-06 | 컴포넌트 6개 각각의 1~5 기준은 무엇인가. 프롬프트·reference·스키마에 앵커가 없다(`evidence_quality_guide.md`는 증거 출처의 High/Medium/Low만 정성적으로 적음) | 재구현 시 LLM 채점 rubric을 직접 정해야 하고, 같은 입력이라도 모델·실행마다 점수가 흔들린다 | 작성자 의도 확인, `examples/example_output.json`의 점수 분포를 근거로 역산(정답 아님) |
| U-02 | R-07 | `recommendation`과 `priority_score`의 관계(예: pursue 하한)를 원본이 의도했는가 | 점수만 보고 자동 선별하는 소비자를 만들면 원본과 결과가 달라진다 | 저장소 이슈·테스트(`tests/test_ranking.py`, `test_guardrails.py`) 사례 열람 |
| U-03 | R-04 | 비평 결과로 카드를 고치는 단계의 규칙(점수를 다시 매기는지, 카드를 지우는지)은 어디에도 정의돼 있지 않다 | 재구현자가 비평 반영 방식을 골라야 한다 | SKILL.md 개정 이력, 예시 출력 대조 |
| U-04 | R-12 | multi-asset workflow에서 theme-detector heat·macro 레짐을 bundle의 어느 필드(`market_context.regime_tags`/`observations` 등)로 옮기는지 | 테마 점수가 가설 순위에 미치는 경로가 매 실행 LLM 판단에 달린다 | workflow 문서·예시 bundle 확인. 코드로는 닫히지 않음 |

- 확인 한계: LLM 단계(3·비평)는 실행하지 않아 실제 점수 분포를 보지 않았다. 스키마 JSON 파일은 코드가 읽지 않으므로(2.1 R-05) 스키마 제약 중 코드가 검사하지 않는 것(`proposed_rule_changes` 최소 1개, 원소 타입 등)은 원본에서 강제되지 않는다.

### 1.5 필수 코드 참조 [필수]
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/trade-hypothesis-ideator/scripts/pipeline/ranking.py:8-77` | 가중치, 범위 검사(추가·누락 키), 가중합·반올림, 정렬 | R-06 |
| C-02 | `skills/trade-hypothesis-ideator/scripts/pipeline/normalize.py:8-200` | 입력 필수 필드·기본값, 원시 카드 검증 | R-01, R-05 |
| C-03 | `skills/trade-hypothesis-ideator/scripts/pipeline/evidence_extractor.py:9-98` | 7개 증거 목록 매핑과 프롬프트 텍스트 형식 | R-02 |
| C-04 | `skills/trade-hypothesis-ideator/scripts/run_hypothesis_ideator.py:46-199` | pass 분기, 실패 시점, 파일 쓰기 순서, summary·next actions | R-01, R-02, R-08, R-10, R-11 |
| C-05 | `skills/trade-hypothesis-ideator/scripts/pipeline/format_output.py:9-208`, `:301-383` | 금지 문구, 카드 검증, 제약 위반 정규식, 중복 판정, bundle 검증 | R-08, R-09 |
| C-06 | `skills/trade-hypothesis-ideator/scripts/pipeline/strategy_exporter.py:14-312` | 계열 키워드·추론, export 기본값, candidate id, 계약 검증 호출 | R-10, R-11 |
| C-07 | `skills/trade-hypothesis-ideator/prompts/system_prompt.md:1-10`, `skills/trade-hypothesis-ideator/prompts/developer_prompt_template.md:1-13`, `skills/trade-hypothesis-ideator/prompts/critique_prompt_template.md:1-9` | LLM 지시 원문 | R-03, R-04 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-06 | score 6개 모두 3 | `priority_score` 3.0 |
| T-02 | R-06 | 카드 A(evidence 5, 나머지 1), 카드 B(novelty 5, 나머지 1) | A 2.0, B 1.4 → A가 앞 |
| T-03 | R-06 | 점수가 같은 두 카드 | 입력 순서 유지 |
| T-04 | R-06 | LLM이 `priority_score: 4.9`, 컴포넌트 전부 1 | 출력 1.0 |
| T-05 | R-05 | evidence_strength 0 또는 `true` | exit 1, 파일 없음 |
| T-06 | R-06 | score_components에 7번째 키 `risk` | R-05는 통과, 순위 단계에서 exit 1 |
| T-07 | R-09 | data_constraints "No reliance on sub-second data", 카드 문장 "avoid sub-second signals" | 제약 위반으로 exit 1(부정문도 잡힘) |
| T-08 | R-09 | risk_constraints "Max 6 concurrent positions", 카드 "up to 8 positions" | exit 1 |
| T-09 | R-08 | 두 카드 제목이 "VWAP reclaim entry" / "VWAP reclaim entries" | 불용어 제거 후 같아 중복 → exit 1 |
| T-10 | R-07, R-10 | `pursue`, 점수 1.0, 제목에 "breakout" | 순위 최하위여도 export 대상 |
| T-11 | R-10 | `pursue`, 제목·thesis·rule에 계열 키워드 없음 | export 안 됨, 오류 없음 |
| T-12 | R-02 | 저널 outcome `promising` 1개, `rejected` 1개 | Rejected directions에 rejected 1개만, promising은 어디에도 없음 |
| T-13 | R-09 | data_constraints "No tick data", 카드 문장에 "ticker list"만 있음(tick-level 언급 없음) | `ticker`의 부분 문자열 `tick` 때문에 제약 위반으로 exit 1 |
| T-14 | R-10 | `pursue`, 제목 "Breakout continuation"(각 계열 1점), entry_logic 행 없음 | 동점 → 알파벳순 `gap_up_continuation` |
| T-15 | R-10 | T-14와 같고 entry_logic change "Enter on pivot breakout" | entry_logic에서 `pivot_breakout`만 걸려 `pivot_breakout` |

## 2부. 근거

### 2.1 요구사항별 근거 [필수]
| R-ID / T-ID | 근거 (repo@9d83e78 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `skills/trade-hypothesis-ideator/scripts/run_hypothesis_ideator.py:46-72` `main`, C-02(`normalize.py:49-106`) | mkdir(`:51`)이 읽기(`:53-60`)보다 앞 |
| R-02 | C-03, `skills/trade-hypothesis-ideator/scripts/run_hypothesis_ideator.py:75-92` `_run_pass1` | `promising` 제외는 `evidence_extractor.py:49-51`, 저널 `str()` 변환·`[unknown]`은 `:49-54`, 다른 목록의 문자열 필터는 `_as_list_of_str`(`:95-98`). `generated_at_utc`는 `run_hypothesis_ideator.py:80` |
| R-03 | C-07, `skills/trade-hypothesis-ideator/references/evidence_quality_guide.md:1-14` | "앵커 없음"은 prompts 3개·references 2개·schemas 4개를 전부 읽은 결과다. 다른 skill 문서나 Claude 사용자 지시에서 rubric을 주입할 가능성은 배제하지 못한다 |
| R-04 | C-07(`critique_prompt_template.md:1-9`), C-04 | pass 2 입력은 `--input`, `--hypotheses`뿐(`run_hypothesis_ideator.py:31-42`) |
| R-05 | C-02(`normalize.py:109-179`) | 스키마 파일은 코드가 읽지 않는다: `grep -rn "schema" skills/trade-hypothesis-ideator/scripts/run_hypothesis_ideator.py skills/trade-hypothesis-ideator/scripts/pipeline/` 결과는 `normalize.py:1` docstring 1건. 테스트 코드는 검색에서 뺐다 |
| R-06 | C-01 | `list.sort` 안정 정렬(Python 보장) |
| R-07 | C-01, C-02, C-05 | 세 파일에서 recommendation은 enum 검사만 한다(`normalize.py:143-147`, `format_output.py:71-75`) |
| R-08 | C-05(`format_output.py:43-80`, `:127-208`), `skills/trade-hypothesis-ideator/scripts/run_hypothesis_ideator.py:121-140` | 검증(`:130-133`)이 쓰기(`:137-140`)보다 앞 |
| R-09 | C-05(`format_output.py:83-124`, `:356-383`) | 본문 읽음. `:94`(제약 문장)와 `:95-96`(카드 텍스트) 모두 `in` 부분 문자열 비교 |
| R-10 | C-06(`strategy_exporter.py:101-204`, 계열 결정은 `:117-153` `infer_entry_family`), `skills/trade-hypothesis-ideator/scripts/run_hypothesis_ideator.py:145-199` | 계약 허용 계열은 4개(`skills/edge-candidate-agent/scripts/candidate_contract.py:13-18`)지만 exporter가 2개만 추론한다 |
| R-11 | C-06(`strategy_exporter.py:238-267`, `:309-312`), `skills/trade-hypothesis-ideator/scripts/run_hypothesis_ideator.py:145-173` | `_export_strategies`와 `_run_pass2`에 try 없음 |
| R-12 | `workflows/multi-asset-opportunity-daily.yaml:130-147` | `grep -rln "trade-hypothesis-ideator" workflows skills-index.yaml skills`(자기 디렉터리 제외)는 `workflows/README.md`, `workflows/multi-asset-opportunity-daily.yaml`, `skills-index.yaml`만 낸다. 그리고 입력 쪽 코드에 theme/macro 필드 이름이 없다(C-02, C-03). `scripts/`의 workflow runner나 동적 subprocess 호출로 bundle을 만드는 경로는 확인하지 않았다 |

**docstring·문서와 본문이 다른 곳(본문을 사실로 씀)**
1. SKILL.md 출력 파일(`skills/trade-hypothesis-ideator/SKILL.md:60-63`): `hypothesis_cards_<date>.json/.md`, `strategy_<hypothesis_id>.yaml`, `metadata_<hypothesis_id>.json` — 본문은 `output_bundle.json`, `hypothesis_report.md`, `strategies/edge_<id>_v1/strategy.yaml`·`metadata.json`, `strategy_exports.json`(`run_hypothesis_ideator.py:137-138`, `:153-168`, `strategy_exporter.py:254-258`).
2. SKILL.md 판정값(`SKILL.md:60`) `pursue`, `revise`, `discard` — 본문은 `pursue`, `park`, `reject`(`normalize.py:38`, `format_output.py:40`). `revise`/`discard`를 쓰면 pass 2가 실패한다.
3. SKILL.md 전제(`SKILL.md:23`) "`trade_log`, `journal_snippets`, `market_data`, `observations` 중 하나 이상" — 본문 필수는 `objective`, `strategy_context`, `constraints`, `market_context`이고 `trade_log`·`market_data` 키는 읽지 않는다(`normalize.py:49-90`, `evidence_extractor.py:22-68`).
4. `skills-index.yaml:2059-2070`의 summary·inputs("market data", `market_data_bundle`)와 workflow의 "macro + themes + news" 설명(`workflows/multi-asset-opportunity-daily.yaml:14-18`)도 3과 같은 차이.
5. `references/hypothesis_types.md:3-6`은 가설 유형(breakout, earnings_drift 등)으로 export 계열을 정한다고 쓰지만 카드에 유형 필드가 없고, 본문은 문장 키워드 수로 추론한다(`strategy_exporter.py:101-153`).
6. `schemas/hypothesis_card.schema.json:94`의 `priority_score` 1~5 등 스키마 제약은 코드가 적용하지 않는다(R-05 2.1). 출력 점수는 식의 성질상 1~5다.

### 2.2 코드 읽는 순서 [선택]
`run_hypothesis_ideator.py` `main` → pass 1 `evidence_extractor.py` → (LLM: `prompts/`) → pass 2 `normalize.validate_raw_hypotheses` → `ranking.rank_hypotheses` → `format_output.validate_output_bundle` → `strategy_exporter`.

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 독립 검토(검토자 서브에이전트) + 작성 세션 반영
- 대조한 R-ID: R-01, R-03, R-05~R-08, R-11 일치. R-02 불일치→수정(`generated_at_utc`, 저널 `str()` 변환, `[unknown]`). R-09 불일치→수정(부분 문자열 비교로 ticker 등도 위반, T-13 추가). R-10 키워드 목록 일치, 계열 결정 규칙 불일치→수정(entry_logic 우선·동점 처리, T-14·T-15 추가). 1.2 외부 의존 불일치→수정(PyYAML 필수). 사례 T-01, T-02, T-04~T-12 일치. 검토자 지적은 모두 원본 줄을 다시 열어 맞다고 확인해 반영했다
- 대조하지 않은 R-ID: R-04, R-12, U-01~U-04, T-03
- 재구현: 미수행

## 적용 메모 [선택]
| 관련 R-ID | 원본과 다르게 할 점 | 이유 | 바뀌는 인터페이스·흐름·사례 |
|---|---|---|---|
| R-03, R-07 | (의견) 컴포넌트별 1~5 앵커를 프롬프트에 넣고, `recommendation` 하한(예: priority 미만이면 pursue 금지)을 코드 guardrail로 두는 것을 검토 | 원본은 LLM 자체 채점을 그대로 가중합하므로 점수 일관성이 모델에 달렸다(U-01, U-02) | T-10 기대 결과가 바뀐다 |
| R-12 | (의견) 업비트·키움 시스템에서는 레짐·테마 산출물 → bundle 변환을 코드로 고정 | 원본은 이 변환이 매번 LLM 판단이라 재현되지 않는다 | 새 입력 어댑터 |
