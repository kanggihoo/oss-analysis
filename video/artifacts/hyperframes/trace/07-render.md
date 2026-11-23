# hyperframes 실행 trace: Step 7 (render --quality delivery --debug → 검증)

- 기준: `5979991`(0.9.59), CLI `npx -y hyperframes@0.9.59`를 감싼 `video/repos/_scratch/bin/hf`(telemetry·업데이트 확인 env 고정)로 호출했다. 이 문서의 줄 번호는 모두 `video/repos/hyperframes`의 `5979991` 기준이다.
- 실행 일자: 2026-11-19, macOS arm64(Apple M4, 10코어, 메모리 16 GB), Node v26.10.0.
- 입력 프로젝트: `video/repos/_scratch/portfolio-film`(Step 3~6 산출물, 28.5초, 1920x1080, 30 fps, 장면 sub-composition 6개, `<audio>` 4개). 프로젝트는 읽기만 했다.
- 증거: [`07-render.out`](07-render.out)(전체 로그), [`07-ffprobe.out`](07-ffprobe.out), [`07-audio.json`](07-audio.json), [`render/render.log`](render/render.log), [`render/perf-summary.json`](render/perf-summary.json), [`render/qa-frames.jpg`](render/qa-frames.jpg).
- 검증 수준 표기: `실행 확인`(이번 run의 출력으로 확인), `코드 확인`(`5979991` 원본으로 확인), `추론`, `미확인`.

## 1. 한눈에 보는 표

| Step | 누가 | 호출 | 필요한 것 | 만들어지는 것 | 확인 |
|---|---|---|---|---|---|
| 7a 렌더 호출 | agent → CLI | `hf render --quality delivery --debug` (cwd = 프로젝트) | 캐시된 Chrome, ffmpeg, 프로젝트 | `renders/portfolio-film_2026-11-19_18-08-42.mp4`(853.4 KB), debug work 디렉터리(아래 7b) | 실행 확인 (`07-render.out`). `Render complete`, 경고 줄 없음(`WARN` 0건). 종료 코드는 기록하지 않았다 |
| 7b `--debug` | 엔진 | (같은 호출의 플래그) | | `<npx 캐시>/node_modules/.debug/<jobId>/`에 `compiled/`, `capture-calibration/`, `capture-attempt-0/worker-0..4`, `captured-frames/`(JPEG 855장), `audio.m4a`, `video-only.mp4`, `output.mp4`, `render.log`, `perf-summary.json` | 실행 확인(위치·파일), 코드 확인(위치가 정해지는 식) |
| 7c compile | 엔진 | (내부) | `index.html`, 장면 6개, `assets/fonts/PretendardVariable.woff2`(2,057,688 B) | `compiled/index.html`(3.0 MB: GSAP 인라인, 폰트 data URI 1개), `compiled/compositions/*.html`, `compiled/summary.json` | 실행 확인 + 코드 확인 |
| 7d audio | 엔진(ffmpeg) | (내부, capture calibration과 겹쳐 실행) | `.media/audio/sfx/sfx_002.mp3`, `sfx_003.mp3` | `audio-source.wav`(PCM), `audio.m4a`(AAC) | 실행 확인(onset) + 코드 확인 |
| 7e 캘리브레이션·워커 | 엔진 | (내부) | 별도 Chrome 1개 | 비용 p95 50 ms/프레임, 배수 1, 워커 5 | 실행 확인 + 코드 확인 |
| 7f capture | 엔진 | (내부) | Chrome 5개 | JPEG 프레임 855장(`captured-frames/`) | 실행 확인 |
| 7g encode·assemble | 엔진(ffmpeg) | (내부) | 프레임 + `audio.m4a` | `video-only.mp4` → 최종 mp4 | 실행 확인 |
| 7h 산출물 검증 | agent | `ffprobe`, `audio --json`, compiled HTML 열기, QA 프레임 sheet 보기 | | 9절 | 실행 확인 |

- 사용자가 할 일은 없다. 사람이 필요한 단계(storyline 선택, preview 승인)는 Step 2와 6에서 끝났다.
- 렌더 단계 사이의 순서와 겹침은 `07-render.out`의 `[Render:trace]` 줄(`elapsedMs`)에서 읽었다(2절).

## 2. 렌더 시작과 단계별 시간

시작 요약(`07-render.out` 1~3줄)은 `30fps · delivery · auto workers (10 cores usable)`, `GPU: browser GPU (auto-detect)`다.

- `10 cores usable`은 `availableParallelism()` 값이다(`cli/src/commands/render/present.ts:29-35`, 코드 확인). 실제 워커 계산은 `usableCpuCount()`와 메모리·V8 힙 한도를 쓴다(3절). 이 요약 줄의 숫자는 워커 수가 아니다.
- `GPU: browser GPU (auto-detect)`는 `--browser-gpu` 인자와 env `PRODUCER_BROWSER_GPU_MODE`가 모두 없을 때 `auto`로 정해진 결과다(`cli/src/commands/render/plan.ts:706-716`, 코드 확인).

`[Render:trace]`의 `elapsedMs`(파이프라인 시작 기준 ms)로 쓴 시간표다. `07-render.out`과 `perf-summary.json`의 `stages`가 같은 값을 준다(실행 확인).

| 단계 | 구간(ms) | 길이 | CLI 요약 줄 | 비고 |
|---|---|---|---|---|
| compile | 7 → 466 | 0.46 s | `compile 0.6s` | `perf-summary`의 `compileMs` 634는 `compileOnlyMs` 454와 `browserProbeMs` 168을 합친 값에 가깝다(454 + 168 = 622, 차이 12 ms는 단계 사이 간격으로 `추론`). 즉 `compile 0.6s`에 probe가 들어 있다 |
| browser_probe | 469 → 638 | 0.17 s | `probe 0.2s` | 길이 28.5 s, 855 프레임을 확정 |
| video_extract | 641 → 642 | 0 | `extract 0.0s` | 비디오 0개 |
| audio_process | 652 → 2057 | 1.41 s | `audio 1.4s` | **calibration과 겹쳐 돈다.** `[audio] phases` prepare 187, mix 192, master 0, encode 462, guard 561 ms |
| capture_calibration | 971 → 4498 | 3.53 s | `setup 3.8s`에 포함 | 프레임 5장(0, 213, 427, 641, 854) |
| capture_disk | 4503 → 16069 | 11.57 s | `capture 11.6s` | 855프레임, 워커 5 |
| encode | 16070 → 20951 | 4.88 s | `encode 4.9s` | 캡처 중 398프레임을 미리 먹였다(`[Render] Encoded frames while capturing`) |
| assemble | 20952 → 21475 | 0.52 s | `assemble 0.5s` | |
| 산출물 검증 | 21522 | | | `artifact validated`, 총 21,517 ms |

- 요약 줄의 숫자를 더하면 23.0 s라서 총 21.6 s보다 크다. compile 값이 probe를 포함하고 audio가 calibration과 겹치기 때문이다(실행 확인: 위 구간).
- `setup 3.8s`는 `captureMs`(15,416 ms, stage 4 시작 `renderOrchestrator.ts:3775`부터)에서 `captureFrameMs`(11,568 ms)를 뺀 값이다(`5690-5693`, 코드 확인). 그 안에 calibration 3.5 s와 file server·GPU probe가 들어 있다(구간 합, 실행 확인).
- `status` 진행률 단계: compile 5%, extract 10%, audio 20%, 캡처 25%~, encode 75%, assemble 90%, 완료 100%(`@hf-progress`, 실행 확인. 코드 쪽은 render-orchestration R-05, R-36).

## 3. 캡처 모드 결정 (이번 run에서 가장 눈에 띈 부분)

관측 순서는 다음과 같다(`07-render.out`).

1. `capture_calibration` 시작·종료 trace 줄에 `captureMode: "drawelement"`, `captureOperation: "drawElement"`.
2. 워커 수가 5로 정해진 뒤 `[Render] Fast capture: default-on drawElement disabled for this render: parallel capture has no runtime self-verification. Set PRODUCER_EXPERIMENTAL_FAST_CAPTURE=true to override.`
3. `streaming-encode gate {"enabled":false,"reason":"multi_worker", ...}`.
4. `capture_disk` 시작 줄에 `captureMode: "screenshot"`, `captureOperation: "captureScreenshot"`, 이후 trace 줄도 모두 `screenshot`.
5. `perf-summary.json`의 `drawElement`: `mode: "screenshot"`, `clampReason: "parallel"`, `parallelRouter: "none"`, `workerInversion: "none"`, `workerEncode: false`.

원본 코드로 읽은 순서와 정정이다.

| 질문 | 코드 | 수준 |
|---|---|---|
| drawElement는 왜 처음에 켜져 있나 | `DEFAULT_CONFIG.useDrawElement = true`를 `resolveDefaultDrawElement`가 clamp한다. darwin이고 `browserGpuMode`가 software가 아니고 Chrome 상한(`chromeCeiling`)이 없고 `enableDrawElementWorkerEncode`가 켜져 있으면 true다(`engine/src/config.ts:764-778`, 적용 `1028-1037`). 이 Mac은 조건을 모두 통과했다 | 코드 확인. 켜졌다는 사실은 1번의 라벨로 실행 확인 |
| 1번의 `drawelement`는 무엇의 모드인가 | 그 라벨은 calibration 세션이 아니라 **browser probe 때 만든 `probeSession`의 모드**다. 라벨 getter가 `probeSession?.captureMode ?? fallbackCaptureModeLabel(...)`이다(`renderOrchestrator.ts:4273-4291`, `1147`). calibration 단계가 그 getter를 쓰는 observation data로 trace를 남기기 때문에 probe의 모드가 calibration 줄에 찍힌다 | 코드 확인 |
| calibration은 어떤 모드로 쟀나 | `runCaptureCalibration`은 `probeSession`을 재사용하지 않고 새 세션을 만든다(`render/captureCost.ts:368-520`). 넘기는 설정은 `calibrationCaptureConfig(cfg)`이고(`renderOrchestrator.ts:4330`), 이 함수는 "병렬 렌더는 drawElement를 쓰지 않는다"는 가정으로 `useDrawElement`를 끈다(`2975-2990`: `workerCount: 2`, `useStreamingEncode: true`를 넣고 `shouldClampDefaultDrawElement`가 true이면 `{...cfg, useDrawElement:false}`). 그래서 calibration 자체는 screenshot으로 쟀다. 측정값 p95 50 ms, 중앙값 48 ms는 이후 실제 캡처의 `captureScreenshotAvgMs` 51 ms와 거의 같다 | 코드 확인. screenshot으로 쟀다는 결론은 코드 + 수치 정합이고 세션 모드를 직접 찍은 로그는 없다(`추론`) |
| 왜 끄나 | 워커 수가 정해지고 나서 `shouldClampDefaultDrawElement`가 `useDrawElement && !explicitOptIn && (!useStreamingEncode \|\| workerCount > 1) && !deParallelStreamVerified`이면 true다(`2956-2976`). 이번은 `useStreamingEncode`가 false(게이트 `multi_worker`)이고 워커가 5라 참이다. 그러면 `cfg.useDrawElement = false`, `deClampReason = "parallel"`(워커 1이면 `disk_path`)을 쓰고 위 2번 문구를 로그로 남긴다(`4532-4577`). probe 세션이 drawElement로 초기화돼 있었으면 닫고 폐기한다(`4575-4579`) | 코드 확인. 문구와 `clampReason: "parallel"`은 실행 확인 |
| `PRODUCER_EXPERIMENTAL_FAST_CAPTURE`는 | 값이 `"true"`이면 clamp의 `fastCaptureExplicitOptIn`이 참이라 clamp되지 않고, 워커 수 resolve에도 `experimentalParallelDeOptIn`으로 들어간다(`2956-2976`, `4561`, 엔진 쪽 `config.ts:1028-1029`). CLI 플래그 `--experimental-fast-capture`가 같은 env를 쓴다(`cli/src/commands/render/plan.ts`, cli-entry-init R-20). 이번 run은 켜지 않았고 켜서 돌려 보지 않았다 | 코드 확인. 켰을 때의 결과는 `미확인` |
| 어떻게 5개 워커 screenshot 캡처가 되나 | `useStreamingEncode`가 false라 plan은 `sdr_disk`다. 병렬 streaming 라우터(`HF_CAPTURE_PARALLEL_STREAM`)는 값이 비면 BeginFrame(Linux headless shell)일 때만 켜져서 darwin screenshot은 해당 없다. 그 결과 `capture_disk`가 시작된다(render-orchestration R-15, R-28) | 코드 확인. 경로는 `capture_disk` trace로 실행 확인 |

- 호출 순서: browser probe(drawElement 초기화) → calibration(screenshot 세션) → 워커 수 → clamp(로그 한 줄, probe 세션 폐기) → 스트리밍 게이트 로그 → disk 캡처다. 로그에서 clamp 문구가 calibration 뒤에 나오는 이유다(실행 확인).
- 사용자가 읽을 점: 이 문구는 경고가 아니라 `INFO`다. 기본 drawElement가 병렬 렌더에서는 항상 꺼진다는 뜻이고 품질 저하나 실패가 아니다. 반대로 "calibration이 drawElement로 쟀다"는 읽기는 틀렸다.
- `static-dedup`: screenshot 모드에서만 무장된다(capture-encode-engine R-56의 `captureMode !== "screenshot"`이면 건너뜀). `perf-summary.json`의 `staticDedup`은 `armed: true`, `verificationOutcomes: ["verified"]`, `reusedFrames: 323`이고 워커별 로그 `[static-dedup] reused 63/171, 68/171, 64/171, 63/171, 65/171`의 합 323과 같다. 855프레임 중 323(37.8%)을 다시 찍지 않았다(실행 확인. 로그 문구는 `engine/src/services/frameCapture.ts:5953-5963`). 예측 프레임 수 `predictedFrames: 1945`는 855보다 크다. 이유는 읽지 않았다(`미확인`).

## 4. 워커 수 `auto` → 5

`computeWorkerSizing`(`engine/src/services/parallelCoordinator.ts:335-454`)의 입력과 `perf-summary.json`의 `workerSizing`이 맞는다(실행 확인과 코드 확인).

| 항목 | 식 | 이 run |
|---|---|---|
| `cpuBasedWorkers` | `usableCpuCount() - 2`(cgroup 한도 없음) | 10 - 2 = 8 |
| `memoryBasedWorkers` | `floor(총 메모리 × 0.5 / 1536 MB)` (`MEMORY_PER_WORKER_MB`, `:152`) | floor(16384 × 0.5 / 1536) = 5 |
| `frameBasedWorkers` | `floor(totalFrames / 30)` (`:187`) | floor(855 / 30) = 28 |
| `heapBasedWorkers` | `floor((힙 한도 - 1024) / 워커당 힙)` | 힙 한도 4192 MB, 워커당 128 MB → 24 |
| `effectiveMaxWorkers` | 기본 `max(6, min(16, floor(cpu/8)))`(`:184-186`)이지만 Apple GPU disk 캡처 변형이면 `max(기본, 8)` | 8 |
| 결과 | `min(cpu, memory, frames)`를 `[최소, effectiveMax]`로 자르고 contention·heap 상한 | 5, `boundBy: "memory"` |

- 워커당 힙 128 MB와 `effectiveMax` 8은 **Apple GPU disk 변형**의 값이다(`APPLE_DISK_HEAP_PER_WORKER_MB = 128`, `APPLE_DISK_CORES_PER_WORKER = 1.75`, `APPLE_DISK_MAX_WORKERS = 8`, `:165-167`). 변형 조건은 `isAppleGpuDiskCapture`(darwin, hardware GPU, layered 아님, 병렬 streaming 아님, `renderOrchestrator.ts:2909-2921`)이고 `resolveRenderWorkerCount` 호출 직전에 계산한다(`4377-4395`). 일반 값(힙 320 MB/워커)이면 힙 기준은 floor(3168 / 320) = 9가 된다. 힙 한도 4192 MB는 그대로이므로 24라는 값 자체가 변형이 적용됐다는 증거다(실행 확인 + 산술).
- contention 상한도 걸리는 조건이다. `largeRenderThreshold`는 1000, `minParallelFrames`는 120이라(`engine/src/config.ts:296-297`) `contentionThreshold = max(120, floor(1000/3)) = 333`이고 `855 × 1 >= 333`이므로 `cpuScaledMax = floor(10 / (1.75 × 1)) = 5`가 적용된다(`parallelCoordinator.ts:436-446`). 이번 값은 memory 기준과 같은 5라서 자르지 않았고 `boundBy`는 `memory`로 남았다(코드 확인 + 산술).
- 캘리브레이션 배수: `p95 50 ms / 600 ms`가 1 미만이라 `multiplier: 1`(render-orchestration R-19의 "p95를 600ms로 나눈 값, 1 이상"과 일치, 실행 확인). 샘플 프레임 5장(0, 213, 427, 641, 854)은 R-19의 "0, 25%, 50%, 75%, 마지막"과 일치한다(`DEBUG ... kept baseline capture cost`: `render/captureCost.ts:324`).
- `workers`를 주지 않았고 `totalFrames >= 60`이라 calibration이 돌았다. inversion·router가 적격이었다면 calibration은 건너뛴다(`renderOrchestrator.ts:4296-4306`). 이번은 calibration이 돌았으므로 둘 다 적격이 아니었다(코드 확인에서 따라오는 결론).

## 5. `--quality delivery` → 인코더

- CLI가 `delivery`를 `{ quality: "high" }`로 바꾼다(`cli/src/commands/render/plan.ts:43-49`, `looks`는 `standard` + crf 16). 그래서 파이프라인 시작 로그의 `quality`가 `high`다(`07-render.out` `Pipeline started`, `perf-summary.json` `quality: "high"`, 실행 확인). CLI 도움말은 "delivery is high"라고 쓴다(`cli/src/commands/render.ts:207-212`).
- 엔진은 `ENCODER_PRESETS.high = { preset: "fast", quality: 15, codec: "h264" }`(`engine/src/services/chunkEncoder.ts:56-60`)를 `getEncoderPreset`(`160-190`)로 mp4 SDR에 적용해 `libx264 -preset fast -crf 15`, 픽셀 포맷 `yuv420p`를 만든다(`383-386`). B-frame은 `-bf 0`이다(`376`, `408` 근처의 주석). `--crf`가 있으면 `preset.quality`를 덮는다(`renderOrchestrator.ts:4909-4935`).
- 출력 mp4의 x264 SEI(`strings`로 읽음): `crf=15.0 rc=crf bframes=0 ref=2 subme=6 me=hex trellis=1 rc_lookahead=30 keyint=250` — `fast` preset의 값(ref 2, subme 6, hex, lookahead 30)과 일치한다. SEI에 preset 이름 자체는 없다. 그래서 `crf=15`와 `bframes=0`은 실행 확인, `preset fast`는 파라미터 일치로 `추론`(코드 확인과 합치면 높은 확신).
- 같은 mp4의 `ffprobe`: video `h264 High`, `yuv420p`, `bt709`, `tv` range, 평균 201 kbps. GPU 인코더는 쓰지 않았다(`--gpu` 없음. x264 SEI가 소프트웨어 인코딩임을 보인다).
- "hardware gpu"(요약 줄 `screenshot capture · hardware gpu`)는 **Chrome 렌더링**의 GPU 모드(`browserGpuMode` probe가 `ANGLE (Apple, ANGLE Metal Renderer: Apple M4)`로 hardware)이고 인코더와 무관하다(실행 확인).

## 6. audio: `.media` src와 chime의 0.4초

### 6.1 src 해석과 믹스

- `<audio src=".media/audio/sfx/sfx_003.mp3">`는 `processCompositionAudio`가 `resolveProjectRelativeSrc(src, baseDir, compiledDir)`로 푼다(`engine/src/services/audioMixer.ts:1495-1497`, 정의 `parsers/src/assetResolution.ts:230-250`). 브라우저 URL 규칙대로 `compiledDir/<src>`와 `projectDir/<src>`를 후보로 만들어 존재하는 것을 고른다. `.media`는 프로젝트 안이므로 `assetRoots` 검사도 통과한다(`1498-1514`). `compiled/summary.json`의 `audios[].src`는 `.media/audio/sfx/sfx_00N.mp3` 그대로다(실행 확인). 즉 `assets/` 밖 경로도 렌더가 막지 않는다(03-06 문서의 "Asset paths" 관찰과 일치).
- 트랙 하나는 `atrim=0:<길이>, volume, afade, adelay=<round(start×1000)>|<...>`로 만든다(`audioMixer.ts:371-374`). chime은 `adelay=16150`, `volume=0.8`이다. 합산 뒤 AAC 192 kbps 48 kHz로 인코딩한다(`engine/src/services/aacEncode.ts:23`). 출력은 aac LC stereo 48 kHz이고 평균 비트레이트는 36.5 kbps다(`ffprobe`). 192k는 목표값이고 소리가 거의 없는 구간이 길어 평균이 낮다(`추론`).
- 오디오 단계는 `runAudioStage`가 믹스(`mixAudioForDelivery`) 뒤 `guardDeliveryPeaks`로 true-peak를 맞춘다(`render/stages/audioStage.ts:103-144`, `130`의 `[audio] phases` 로그). 측정한 mix의 true peak는 -2.4 dBTP, sample peak -3 dB, 통합 -25.1 LUFS(`07-audio.json`)이고 audio-lowered 경고는 로그에 없다. audio-mix-fx R-19의 한도(-1 dBTP 초과 때만 낮춤)와 모순되지 않는다(실행 확인, 한도 쪽은 코드 확인).

### 6.2 onset과 0.4초 오프셋

`audio --json`(`07-audio.json`)의 onset과 `data-start`다.

| 클립 | `data-start` | 분석 onset | 차이 |
|---|---|---|---|
| sfx-cut-1 | 9.8 | 9.795 | -0.005 |
| sfx-cut-2 | 11.8 | 11.795 | -0.005 |
| sfx-cut-3 | 13.8 | 13.795 | -0.005 |
| sfx-chime | 16.15 | 16.56 | **+0.41** |

`sfx_003.mp3`(chime, 2.5 s)를 `ffmpeg silencedetect=noise=-50dB:d=0.05`로 읽으면 `silence_start: 0`, `silence_end: 0.402854`다(read only). 파일 자체가 0.40 s 무음으로 시작한다. 16.15 + 0.403 = 16.553 s이고 분석 onset 16.56 s와 15 ms 분석 hop 안에서 맞는다. 렌더 결함이 아니라 **파일 머리의 무음이 보존된 것**이다(실행 확인). 믹서 코드는 `mediaStart`부터 읽을 뿐 앞 무음을 자르거나 디코더 지연을 보정하는 코드가 없다(`extractAudioSegment`, audio-mix-fx R-11, 코드 확인). 컷 클립 `sfx_002.mp3`는 같은 조건에서 `silencedetect`가 앞 무음을 내지 않았고 onset이 start보다 5 ms 빠르다. 5 ms는 15 ms hop의 분석 오차로 읽는다(`추론`).

- 작성 쪽 교훈(SPEC 몫): chime이 장면 전환 순간(16.0 s)에 울리게 하려면 `data-start`를 `16.0 - 0.403`으로 잡아야 한다. 무음이 긴 SFX는 `media-use resolve` 결과의 앞 무음을 따로 확인해야 한다(권고, 문서화된 규칙은 없다).
- chime이 `-3 dB`가 아니라 `0.8`로 들어간 것(`data-volume="0.8"`)은 SPEC의 값을 따른 것이다.

## 7. compile 산출물: CDN 인라인과 폰트

`compiled/index.html`(debug 사본, 3.0 MB)을 직접 열어 읽었다.

### 7.1 GSAP CDN

- 28번째 줄 근처 `<script>/* inlined: https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js */`로 시작하고 41번째 줄에 `//# sourceURL=https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js`가 붙는다(실행 확인). 템플릿의 `<script src="https://cdn...">`가 인라인 `<script>`가 됐다.
- 코드: `compileForRender`가 조립 뒤 `inlineExternalScripts(coalescedHtml)`를 부른다(`producer/src/services/htmlCompiler.ts:2304`). 함수 본문(`1401-1470`)은 `<script src="http(s)://...">`를 모아 인라인 `<script>`로 바꾸고 첫 줄에 `/* inlined: <src> */`, 끝에 `//# sourceURL=`을 쓴다(`1447`).
- 번들 GSAP이 먼저다: `downloads`의 비동기 함수가 `bundledScript(src)`를 먼저 부르고 integrity가 맞으면 그 바이트를 쓴다(`1415-1423`). `bundledScript`는 env `HYPERFRAMES_GSAP_VENDOR_DIR`이 있고 URL이 기본 CDN의 `gsap.min.js`일 때만 파일을 준다(`producer/src/services/bundledScripts.ts:9-14`). CLI `render`가 `resolveGsapVendorDir()`로 찾은 폴더를 그 env에 넣는다(`cli/src/commands/render.ts:1150-1153`, `cli/src/server/gsapVendor.ts:26-42`). 이 npx 설치에 `dist/vendor/npm/gsap@3.15.0/dist/gsap.min.js`가 있다(`ls`, 실행 확인).
- 그래서 이번 run은 네트워크 없이도 같은 결과였을 가능성이 높다. 그러나 "번들 바이트를 썼다 / 내려받았다"를 가르는 로그가 없다(`defaultLogger.debug("[Compiler] Inlined CDN script")`는 job 로거가 아니라 `render.log`에 없음: `grep -c "Inlined CDN"` 0). 그래서 어느 경로였는지는 `추론`이다.
- 템플릿의 CDN `<script>`는 `init`이 그대로 복사하고(cli-entry-init R-58) 렌더 때만 인라인된다. 즉 렌더 산출물 mp4만 보면 CDN을 썼는지 알 수 없고, `compiled/index.html`을 봐야 한다.

### 7.2 폰트: `assets/fonts/PretendardVariable.woff2` → data URI

- 장면 파일 6개가 각자 같은 `@font-face`(`src: url("assets/fonts/PretendardVariable.woff2") format("woff2")`)를 선언했다. `compiled/index.html`에는 `@font-face`가 **1개**이고 `src: url("data:font/woff2;base64,d09GMg...")`다. `compiled/compositions/*.html`(개별 장면 사본)은 원래 `assets/fonts/...` 경로 그대로다(실행 확인).
- 코드: 장면을 인라인하는 `inlineSubCompositions`가 같은 `@font-face` 규칙을 `dedupeFontFaceRules`로 한 번만 남긴다(`htmlCompiler.ts:1057`, 정의 `core/src/compiler/compositionScoping.ts:345`). 이어서 `embedLocalFontFaces`(`htmlCompiler.ts:1988-2060`, 호출 `2393`)가 `<style>`의 `@font-face`에서 프로젝트 안 로컬 `url()`을 찾아 파일을 읽고 `fontToDataUri(buffer, ext, { compressToWoff2: false })`로 `data:font/woff2;base64,...`로 바꾼다(`urlOccurrenceRe`로 `url(...)` 위치만 치환, `1960-1963`). 한 파일이 5 MiB를 넘으면 인라인하지 않고 파일 경로를 남긴다(`MAX_LOCAL_FONT_DATA_URI_BYTES`, `1969`, 번호 `1976-1982`의 `file-backed`). 이 폰트는 2,057,688 B라 인라인됐다. 읽기 실패는 렌더를 막지 않고 경고만 낸다(`2047-2057`).
- 같은 일을 하는 다른 코드가 프리뷰·린트용 번들러에 있다(`core/src/compiler/htmlBundler.ts:370`, 상한 2 MiB, `createAssetInliner` `404-475`). 렌더 경로는 이 번들러를 쓰지 않고(`compileForRender`는 `bundleToSingleHtml`을 부르지 않는다. composition-contract R-24, R-26) 위 `embedLocalFontFaces`를 쓴다. 상한이 5 MiB와 2 MiB로 다르다(코드 확인). 이 폰트(2.0 MiB 바로 아래)는 어느 쪽 상한에도 걸리지 않았다.
- `generated` 폰트(`fontData.generated.ts`)는 번들 폰트 이름(Inter 등)을 쓸 때 `injectDeterministicFontFaces`가 넣는 경로다. Pretendard는 프로젝트가 직접 선언한 family라 이 경로가 아니다. `injectDeterministicFontFaces`는 이미 선언된 family를 건너뛴다(`core/src/fonts/deterministicFonts.ts:2194-2207`, 코드 확인).
- 영향: 렌더 HTML이 3.0 MB라 mp4가 아니라 HTML 사본이 큰 것이다. `--debug` 없이도 같은 HTML이 매번 `workDir/compiled`에 쓰인다(render-orchestration R-06).

## 8. `--debug`: 어디에 쓰고 왜 `node_modules` 밑인가

- CLI `--debug`는 `debug: true`를 `RenderConfig`로 넘긴다(`cli/src/commands/render.ts:325-329`, plan `plan.ts:670`). 콘솔 로거도 `debug` 수준으로 올린다(`render.ts:1168`). 그래서 `[DEBUG] [Render] Auto-worker calibration kept baseline capture cost.` 같은 줄이 콘솔에 나온다.
- work 디렉터리: `executeRenderJob`이 `debug`이면 `join(resolveRenderDebugDir(), job.id)`를 만들고 지우지 않는다(`producer/src/services/renderOrchestrator.ts:3085-3093`, 정리 함수는 `3102`에서 `debug`이면 건너뜀). `render.log`도 여기에 쓴다(`3093-3099`). 성공 시 `perf-summary.json`(`5857-5866`)과 `output.mp4` 사본(`5868-5877`)을 넣는다.
- 위치: `resolveRenderDebugDir()`는 `PRODUCER_RENDERS_DIR`이 있으면 그 상위 폴더, 없으면 `resolve(dirname(fileURLToPath(import.meta.url)), "../..")`에 `.debug`를 붙인다(`3054-3060`). **프로젝트 폴더나 출력 폴더가 아니라 producer 코드가 설치된 위치 기준**이다. 이번 run은 `npx`가 `~/.npm/_npx/<해시>/node_modules/hyperframes/dist/` 안의 번들 파일에서 실행되므로 `../..`가 `node_modules`이고 결과가 `~/.npm/_npx/8b21623199562a88/node_modules/.debug/<jobId>/`다(경로 구성 코드 확인 + 실제 위치 실행 확인. 번들 파일의 정확한 위치는 `ls .../hyperframes/dist`로 확인했고 import.meta.url 값을 찍어 보지는 않았다: 파일 위치와의 일치는 `추론`). 소스 checkout(`packages/producer`)에서 돌리면 `packages/producer/.debug`가 된다(코드 확인).
- 이 위치는 사용자에게 두 번 불리하다. (1) CLI의 마지막 요약에 debug 폴더 경로가 나오지 않는다. 이번 run에서는 `[INFO] [Render] Debug artifacts enabled {"workDir": ...}` 한 줄만 단서다. (2) `npx` 캐시는 `npm cache` 정리나 버전 갱신으로 지워질 수 있다. 증거를 남기려면 `PRODUCER_RENDERS_DIR`을 주어 위치를 정하거나, 필요한 파일을 바로 복사해야 한다. 이번에는 `render/render.log`, `render/perf-summary.json`, 장면 compiled HTML을 `trace/render/` 등으로 복사했다. `.debug` 원본은 npx 캐시에 그대로 있다.
- debug 폴더에 `audio-source.wav`(11 MB, 믹스 PCM)와 `audio.duration-normalized.m4a`가 남는다. 오케스트레이터가 항상 `keepDeliverySource: true`로 오디오 단계를 부르고(`renderOrchestrator.ts:3768`) assemble 단계가 그 PCM을 쓴다(`5755`의 `audioPcmPath`). 평소에는 work 디렉터리가 지워지므로 보이지 않고 debug에서만 남는다(코드 확인 + 파일 존재 실행 확인).
- `capture-attempt-0/worker-0..4`, `capture-calibration/`는 디렉터리 이름만 확인했고 안쪽은 열지 않았다. `captured-frames/`에는 `frame_000000.jpg`부터 855장이 있다(실행 확인. 포맷은 기본 JPEG).

## 9. 산출물 검증

| 검증 | 출력 | 결과 | 수준 |
|---|---|---|---|
| `ffprobe` | `07-ffprobe.out` | video h264 1920x1080 `yuv420p` 30/1 `nb_frames=855`, audio aac 48000 Hz 2ch, `duration=28.500000`, 873,929 B | 실행 확인. 855 = 28.5 × 30 |
| 프레임 수와 길이 | | 28.5 s는 SPEC `OUTPUT`·`TIME`의 값, `index.html` `data-duration="28.5"`와 같다 | 실행 확인 |
| `audio --json` | `07-audio.json` | kind `sfx`(confidence 0.6), `onsets`, `silence`(0–9.8, 10.555–11.8, 12.555–13.8, 14.555–16.565, 18.475–28.5), LUFS -25.1, true peak -2.4 dBTP, clipping 0. 컷 3개는 start와 5 ms 안, chime은 6.2절의 0.41 s 앞 무음 | 실행 확인 |
| compiled HTML | `.debug/<jobId>/compiled/index.html` | GSAP 인라인(7.1), `@font-face` 1개와 data URI(7.2), `<audio>` 4개에 `data-hf-render-id`와 `data-end`가 붙음(`data-end="10.600000000000001"` 등 부동소수점 그대로) | 실행 확인 |
| QA 프레임 | `render/qa-frames.jpg` | 10칸 sheet. 이 sheet를 만든 명령과 칸별 프레임 번호는 trace에 남아 있지 않다 | 아래 참고 |

- QA sheet 읽기: 10칸 sheet다. SPEC의 QA 줄은 9개 frame(f60, f119, f160, f300, f360, f420, f540, f700, f850)이라 첫 칸(0.0초)은 SPEC 밖의 한 장이고 나머지는 순서대로 대응한다고 읽었다(칸 번호와 frame 번호의 대응은 sheet를 만든 명령이 남아 있지 않아 `추론`).
  - SPEC: `f300 / f360 / f420 (after each cut, counter 1.1 / 0.7 / 0.4)`. 렌더: 5~7번째 칸이 1.4초, 0.9초, 0.5초다. 8번째 칸(f540)이 0.4초다.
  - 원인은 렌더가 아니라 **SPEC 타이밍 오류**다. `compositions/fixes.html`(루트 기준 9.0초 시작)의 `cut(seg, at, from, to)`는 컷 시각 `at`에 막대를 줄이고, **카운터는 `at + 0.1`초에 시작해 0.4초(`power2.out`) 동안** 내려간다(`fixes.html:105-109`). 컷은 로컬 0.8/2.8/4.8초, 즉 절대 9.8/11.8/13.8초(프레임 294/354/414)이고 카운터 tween은 절대 9.9~10.3, 11.9~12.3, 13.9~14.3초다. QA frame 300/360/420은 절대 10.0/12.0/14.0초이므로 세 번 모두 tween 시작 0.1초 뒤, 즉 tween 25% 지점이다. 값이 안착하는 시점은 절대 10.3/12.3/14.3초(프레임 309/369/429 이후)다. 작성 agent가 "컷 직후"의 frame을 컷 시각이 아니라 tween 끝을 기준으로 적었어야 했다.
  - 산술로 보면 `power2.out` 25% 지점은 진행률 0.4375라서 f300은 1.8 - 0.7 × 0.4375 = 1.49(→ 1.5), f360은 1.1 - 0.4 × 0.4375 = 0.93(→ 0.9), f420은 0.7 - 0.3 × 0.4375 = 0.57(→ 0.6)이다. 칸의 값(1.4, 0.9, 0.5)과 f300, f420에서 0.1씩 다르다. 칸의 정확한 frame을 모르므로 이 차이는 설명하지 않았다(`미확인`). 어느 쪽이든 안착값(1.1/0.7/0.4)이 아니라는 결론은 같다.
  - 렌더 결함(프레임 누락, 시각 어긋남)은 보이지 않는다. 인접 칸 값이 단조롭고(1.8, 1.8, 1.4, 0.9, 0.5, 0.4) f540 이후 칸도 SPEC과 맞는다(8분, 마지막 문구).
- 2번째 칸(f60으로 읽음)은 1.5초이고 SPEC은 `counter ~0.9`다. 이것도 SPEC 값과 다르지만 `hook.html`의 tween을 읽지 않아 원인은 `미확인`이다.
- 소리 자체(들었을 때 자연스러운지)와 화면의 육안 품질(글꼴 두께, 안티앨리어싱)은 이번에 판단하지 않았다. sheet 한 장은 저해상도다.

## 10. 코드 추적 결과 (스펙과 다른 점)

1. **calibration 모드 라벨**: trace의 `captureMode: "drawelement"`는 probe 세션의 모드이고 calibration은 screenshot으로 잰다(3절). render-orchestration R-19·R-15와 새 R-48에 반영했다.
2. **GSAP 인라인**: cli-entry-init R-58의 서술(번들 우선, 내려받기 대체)이 실제 인라인 결과와 일치한다. 번들을 썼는지는 로그로 가르지 못한다.
3. **폰트 data URI**: 기존 어떤 스펙도 `embedLocalFontFaces`를 다루지 않았다(composition-contract 1.1은 "렌더 전용 후처리 ... 범위 밖, 행 5"라고만 적었다). render-orchestration R-47로 추가했다. 프리뷰 번들러의 2 MiB 인라이너와 다른 코드다.
4. **Apple GPU disk 변형**: render-orchestration R-18에는 변형이 서술돼 있으나 실제 값이 처음 관측됐다(힙 24, effectiveMax 8). 값을 R-18에 붙였다.
5. **`--debug` 위치**: render-orchestration R-04의 "`<producer 루트>/.debug`"를 npx 실행에서의 실제 위치로 보강했다.
6. **chime 0.4초**: 믹서가 앞 무음을 보존한다. audio-mix-fx R-36으로 추가했다.

## 11. 하지 않은 것과 한계

- `PRODUCER_EXPERIMENTAL_FAST_CAPTURE=true`로 다시 돌려 drawElement 병렬 캡처의 결과를 보지 않았다.
- GSAP을 번들에서 읽었는지 CDN에서 내려받았는지 구분하는 run(네트워크 차단)을 하지 않았다.
- drawElement가 clamp되기 전 probe 세션의 초기화 결과(`deRiskFrames` 등)는 로그에 없다.
- 이 run의 소요 시간(21.6 s)은 Apple M4·16 GB 한 대의 값이다. 일반화하지 않는다.
