---
sha: "966fe40a3ca22bb15d3fab7935f0e24727163e20"
created: 2026-12-02
updated: 2026-12-02
sources:
  - rea_video/pipeline.py
  - rea_video/survey.py
  - rea_video/features.py
  - rea_video/vlm.py
  - rea_video/moments.py
  - rea_video/gemini.py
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

## 미확인

- `deterministic`의 개별 임계값과 융합 수식(`classify.py`)은 이번에 읽지 않았다.
- 실행하지 않아 실제 토큰·호출 수는 측정하지 않았다(docstring 주장).
