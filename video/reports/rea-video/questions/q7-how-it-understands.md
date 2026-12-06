---
sha: "966fe40a3ca22bb15d3fab7935f0e24727163e20"
created: 2026-12-02
updated: 2026-12-04
sources:
  - rea_video/pipeline.py
  - rea_video/survey.py
  - rea_video/features.py
  - rea_video/vlm.py
  - rea_video/moments.py
  - rea_video/gemini.py
  - rea_video/shots.py
  - rea_video/cli.py
  - rea_video/review.py
  - skills/rea-video/SKILL.md
---

# Q7: rea-video는 영상을 어떻게 "이해"하나

## 결론

**사람의 눈 역할을 하는 AI(VLM 또는 agent)는 마지막에 쓰고, 그 전에 로컬 측정으로 최대한 좁힌다.** 텍스트 전사 우선 방식(claude-video)과 달리, 판단의 중심은 **픽셀·소리 측정값(숫자)**이다. AI에게는 그 숫자를 텍스트 힌트로 붙인 **이미지 시트(contact sheet)나 저해상도 클립**을 준다. 비용은 이미지 수가 아니라 타일 크기(픽셀 수)로 조절한다. VLM 없이도 결과가 나오고(결정 규칙만), VLM·agent 답은 확률로 합친다.

## 흐름 (`pipeline.py` `decompose` 180~553행, 코드 확인)

| 단계 | 하는 일 | AI 사용 | 근거 |
|---|---|---|---|
| 1. 메타·컷 | ffprobe 메타·출처 단서(`provenance`), 프레임 차이로 컷 후보(`build_track`·`detect_shots`) | 없음 | `pipeline.py` 190~196행 |
| 2. survey(개요 → 확대) | 영상 전체를 작은 타일 한 장(개요 시트)에 깔고 "이 틈은 컷/전환/연속?"만 묻는다. 타일 절반은 균등, 절반은 화면 변화가 큰 곳. "전환/불확실" 답이 나온 틈만 다음 라운드에서 큰 타일로 확대, 최대 3라운드. 마지막에 shot마다 한 번 크게 보여 주고 키프레임·제작 방식 판단. 답은 `"cut .9"` 같은 짧은 JEV 형식이라 답 하나가 수십 토큰 | VLM(`--vlm`) 또는 agent(`rea-video survey` 파일 왕복) | `survey.py` 모듈 docstring, `pipeline.py` 198~212행 |
| 3. 로컬 측정(무료) | shot마다 수십 개 법의학 특징: 센서 노이즈, 완전 평탄 블록, 팔레트 크기, 중복 프레임 주기(24→30fps 변환 = 생성기 흔적), 정지 픽셀 비율, RANSAC 카메라 운동(줌·팬·회전), 시차(parallax), Ken Burns 점수 등. 얼굴, 촬영 측면(aspects), OCR 자막·스티커(`packaging`), 삽입 소재 | 없음 | `features.py` docstring·키 목록, `pipeline.py` 263~360행 |
| 4. 결정 판정 | 측정값 → 라벨 확률 + 증거(`deterministic`). 영상 전체 재인코딩 맥락(`video_context`)으로 한 번 더 | 없음 | `pipeline.py` 317, 372~377행 |
| 5. shot별 VLM | 한 호출에 **첫 프레임 + 키프레임 시트 + 마지막 프레임**(이미지 3장) + (영상 받는 모델이면) 480px·최대 12초 클립. 프롬프트에 3단계 측정값을 **텍스트 힌트**로 붙임(`noise_sigma=…; dup_ratio=…; 确定性初判=code_render (72%)`). 점프컷 조각은 한 호출로 묶음. 호출 상한 60, 넘으면 **측정이 가장 불확실한 shot**부터 | VLM | `pipeline.py` `vlm_units` 42~63행, `run_unit` 386~438행, `vlm.py` `SHOT_PROMPT` 361행·`shot_hints` 525행 |
| 6. 영상 전체 VLM | 영상 받는 모델(Gemini 등): 480p 전체 영상을 소리째 1회. 이미지 전용 모델: shot 시트 최대 24장, 소리 관련 필드는 버리고 로컬 오디오 측정을 유지 | VLM | `ask_whole` 86~124행, `WHOLE_MAX_SHEETS`·`WHOLE_SOUND_KEYS` |
| 7. 소리 | 음원 분리(인성/배경음, 백그라운드 병렬) → 화자 분리 → **로컬 ASR**(sherpa-onnx, 인성 트랙 위) → 줄별 억양·음량 | 없음(로컬 모델) | `pipeline.py` 466~503행 |
| 8. 특별한 순간 | 전사문 반응어·보컬 폭발·움직임 정지로 무료 후보 → 판독자가 개요 시트로 구간 → 촘촘한 시트로 핵심 프레임 → 해설. VLM이면 영상당 약 3~5회 | VLM 또는 agent | `moments.py` docstring, `pipeline.py` 527~534행 |
| 9. 융합·마무리 | 측정 확률 + survey + VLM + agent 리뷰를 합침. 측정에 하드 증거(프레임 반복 등)가 있으면 그게 이김, 사람 얼굴 있는 shot은 VLM의 실사 판단 우선 등 예외 규칙 | 없음 | `_vlm_gate` 717행 주석들, `finalize` |

## 텍스트(전사)는 어디에 쓰나

- 판독의 입력 1순위가 아니다. 전사는 로컬 ASR로 만들고, 대사·화자·특별한 순간 후보·보고서·재제작 대본에 쓴다(`pipeline.py` 488~503행, `moments.py` docstring).
- 영상 전체 VLM 호출은 모델이 소리를 직접 듣게 한다(클립에 오디오 포함). 이미지 전용 모델일 때만 "소리는 로컬 측정을 따르라"고 지시한다.

## 토큰 절약 장치 (코드 확인)

1. 측정은 로컬·무료, AI 호출 전에 끝낸다. 측정값은 숫자 몇 줄의 텍스트 힌트로 전달.
2. 이미지는 개별 프레임이 아니라 **시트 한 장에 여러 프레임**. 비용은 타일 크기로 조절(`survey.py` "the tile size, not the number of images, sets what a look costs").
3. 개요 → 필요한 곳만 확대(survey 최대 3라운드, moments 3단계).
4. 답은 서술이 아니라 짧은 선택지+확률(JEV).
5. 호출 상한(shot 60) 초과 시 측정 확신이 낮은 shot에 배분.
6. VLM은 선택이다. 기본은 결정 규칙만, agent 리뷰로 API 없이 대체 가능(Q2).

## 1단계 컷 찾기 상세 (`shots.py` `build_track` 111행·`detect_shots` 156행, 코드 확인)

`build_track`은 영상을 작은 썸네일(THUMB_W)로 한 번 디코딩하며 프레임마다 직전 프레임과의 차이 세 가지를 기록한다.

- `hist_dist`: HSV 색 히스토그램(16×4×4 bin)의 Bhattacharyya 거리. 색 분포가 얼마나 바뀌었나.
- `pix_diff`: 흑백 픽셀 차이의 평균(0~1).
- `changed`: 픽셀 차이가 `max(6, 0.35×밝기 표준편차)`를 넘는 픽셀의 비율. 화면의 몇 %가 바뀌었나.

`detect_shots`는 `score = 0.6×hist_dist + 0.4×clip(pix_diff×4)`를 만들고, 앞뒤 약 0.5초 창의 중앙값(`base`)과 비교해 "주변보다 튀는 프레임"을 찾는다. 판정 종류:

| 종류 | 조건(요지) | 예 |
|---|---|---|
| 하드 컷 | score > 0.30, 주변의 2.5배+0.06 초과, 화면 25% 이상 변화 | 일반 컷 |
| 상대 컷 | 화면 45% 이상 변화 + 주변 변화량의 3배 이상 | 움직임 많은 장면 속 컷 |
| 정지 화면 교체 | 직전 3프레임이 픽셀 단위로 동일(디지털 정지) + 색 분포 점프 | 슬라이드·MG 카드 전환 |
| 점프컷 | 같은 색, 화면 절반 미만 변화 → `jump`(같은 테이크의 조각, VLM 1회로 묶음) | 유튜버 편집 |
| 제외 | 1~2프레임 섬광 후 원래 그림으로 복귀(`_brief_flash`·`_back_to_before`) | 총구 섬광, 글리치 |
| 페이드 | 밝기가 극단(거의 검정/흰색)으로 내려갔다 2.5초 안에 돌아오고, 그 프레임이 거의 단색 | 블랙 페이드 |
| 디졸브 | 프레임 i가 i−k와 i+k의 선형 혼합(α 0.2~0.8, 잔차 < 0.20). 카메라 이동·색 그라데이션 애니메이션은 제외 | 크로스페이드 |

AI 없이 OpenCV·NumPy만 쓴다. 이 결과는 "후보"이고, survey(2단계)가 개요 시트로 다시 묻고 `shots_from_cuts`(538행)로 최종 컷을 정한다.

## VLM 자리에 구독제 CLI agent를 넣을 수 있나

**이미 공식 경로가 있다(코드 확인).** VLM 설정이 없으면 판독 단계가 "파일 왕복"으로 바뀌고, 이미지를 볼 수 있는 agent가 답을 채운다. `SKILL.md` 24행: "你自己能看图：你就是这次的'VLM'".

| 단계 | agent 경로 | 근거 |
|---|---|---|
| survey | `rea-video survey`가 `status: waiting`과 이미지·질문·답 파일 경로를 출력 → agent가 답 파일을 채우고 같은 명령 재실행, `done`까지 반복 | `cli.py` `cmd_survey` 113행, `survey.py` `run` 785행 docstring |
| shot별 판독 | `rea-video review` → `review_tasks.json`(이미지 경로·우선순위) + `review_answers.json` 템플릿 → `apply-review --by <이름>`로 병합 | `cli.py` `cmd_review` 196행·`cmd_apply_review` 218행 |
| 특별한 순간 | `rea-video moments`가 waiting 파일 출력 → 같은 왕복 | `cli.py` `cmd_moments` |
| 영상 전체 | 대체 없음. review 답의 최상위 `aspects`·`cast`로 일부만 보충(`review.py` 383행) | |

**자동 호출로 바꾸려면(추론).** 모든 VLM 호출은 클라이언트 객체의 `ask_json(prompt, media, max_tokens) -> dict` 한 곳을 거친다(`vlm.py` 263행, 호출처 survey·moments·pipeline). `make_client`(660행)가 이 객체를 고르므로, 같은 메서드(`ask_json`·`describe`·`gave_up`)를 가진 클래스를 만들어 `claude -p` 같은 headless CLI를 subprocess로 부르게 하면 된다. 주의점:

- CLI 한 번 실행에 시스템 프롬프트·도구 정의가 붙어 호출당 고정 비용과 수 초의 시작 지연이 생긴다. decompose 1회에 survey 여러 라운드 + shot 최대 60회 + moments 3~5회라 구독 사용량 한도에 빨리 닿을 수 있다.
- `media`에 `video/mp4` 클립이 섞인다. 영상·소리를 못 받는 CLI면 이미지만 넘기고, 영상 전체 판독은 이미지 시트 경로(`WHOLE_MAX_SHEETS`)로 가야 한다. 이 분기가 클라이언트 능력을 어떻게 판단하는지는 읽지 않았다(`미확인`).
- 답은 JSON이어야 한다(`parse_json` 166행).

## 미확인

- `deterministic`의 개별 임계값과 융합 수식(`classify.py`)은 이번에 읽지 않았다.
- 실행하지 않아 실제 토큰·호출 수는 측정하지 않았다(docstring 주장).
