# hyperframes 실행 trace 종합 (Step 0~7)

- 기준: `video/repos/hyperframes` `5979991`(0.9.59). CLI는 npm 배포판 `npx -y hyperframes@0.9.59`, skill은 clone의 `skills/`(같은 SHA)
- 실행 일자: 2026-11-19 (약 17:35 ~ 18:10)
- 환경: macOS, node v26.10.0, ffmpeg(Homebrew). telemetry·업데이트 확인을 끔(`HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1 HYPERFRAMES_NO_UPDATE_CHECK=1`, wrapper `video/repos/_scratch/bin/hf`)
- 입력: [`input/portfolio.md`](input/portfolio.md). ppt-master trace와 같은 가상 포트폴리오
- 결과: `video/repos/_scratch/portfolio-film/renders/portfolio-film_2026-11-19_18-08-42.mp4`. 28.5초, 1920×1080, 30fps, h264 + aac, 853 KB. 사본은 [`snapshots/`](snapshots/)
- 목적: 기본 경로(skill `hyperframes`의 Work loop)를 실제로 한 번 끝까지 실행하면서 단계마다 **무엇을 호출하고, 무엇이 필요하고, 무엇이 만들어지는지** 확인한다. agent 역할은 분석 세션의 Claude(Opus)가 했고, 코드 대조와 스펙 수정은 Sonnet subagent가 했다. "스펙만으로 재현되는가"는 검증 범위 밖이다.

## 1. 한눈에 보는 표

| Step | 누가 | 호출 | 필요한 것 | 만들어지는 것 | 문서 |
|---|---|---|---|---|---|
| 0 진입 | agent + CLI | SKILL.md 읽기, `--version`, `usage --json` (usage beacon `events`는 opt-out으로 생략) | npx 첫 설치(네트워크) | 없음. `usage`는 Claude Code plan 사용량을 반환 | [00-02](00-02-entry-init-story.md) |
| 1 init | CLI | `init <dir> --skip-skills --skill=hyperframes` | 프로젝트 이름 | `index.html`, `hyperframes.json`, `meta.json`, `package.json`(CLI 버전 고정), `AGENTS.md`=`CLAUDE.md` | 〃 |
| 2 기획 | agent + **사용자** | `types/explainer.md`, `story.md`, `spec.md`, `sound.md` 읽기, `STORYLINES.md` 작성 | 소스 | storyline 3개. 사용자가 A 선택(대화로) | 〃 |
| 3 SPEC·미디어·작성 | agent + CLI | `SPEC.md` 작성, `auth status`, `catalog --query`, `media-use resolve --type sfx` ×3, 폰트 내려받기, composition 7개 작성 | SPEC 템플릿, `format.md`, `motion.md` | `SPEC.md`, `.media/audio/sfx/*`, `assets/fonts/*`, `index.html` + `compositions/*.html` 6개 | [03-06](03-06-build-check-review.md) |
| 4 check | CLI | `check --json` ×4 | Chrome(캐시) | 마지막 회차 모든 section 0건 | 〃 |
| 5 review | CLI + agent | `snapshot --review`, `snapshot --at`, `REVIEW.md` 작성 | | beat·seam·phone sheet, P0 2개 발견·수정 | 〃 |
| 6 preview | CLI + **사용자** | `preview --background` → 사용자 승인 → `preview --stop` | | Studio `localhost:3002` | 〃 |
| 7 render | CLI | `render --quality delivery --debug`, 확인: `ffprobe`, `audio --json`, 컴파일된 HTML, frame 추출 | Chrome, ffmpeg | `renders/*.mp4`, debug 산출물(npx 캐시 아래) | [07-render](07-render.md) |

사용자가 직접 한 일은 두 번이다. storyline 선택(Step 2)과 preview 승인(Step 6). API 키나 HeyGen 로그인은 쓰지 않았다.

## 2. 구분해서 알아둘 것

### agent가 쓰는 것과 CLI가 하는 것

`STORYLINES.md`, `SPEC.md`, composition HTML, `REVIEW.md`는 모두 agent가 직접 쓴 파일이다. CLI가 하는 일은 뼈대 만들기(`init`), 검색(`catalog`), 미디어 조달(`media-use resolve`), 검사(`check`), 화면 확인(`snapshot`), 미리보기(`preview`), 렌더(`render`)다. ppt-master(agent가 SVG를 쓰고 script가 검사·변환)와 같은 구조다.

### 사용자 확인 지점이 화면이 아니라 대화다

ppt-master는 확인 화면 서버(Stage 1·2)가 `result.json`을 써서 확정을 받는다. hyperframes는 storyline 선택을 대화로 받고(`story.md` §2 "show the three and stop once until they pick"), 렌더 승인은 Studio preview를 본 사람의 말로 받는다. 상태를 기록하는 파일은 `STORYLINES.md`와 `SPEC.md`뿐이다.

### check와 snapshot은 잡는 것이 다르다

- `check`는 계약 위반과 측정 가능한 craft(읽기 시간, 대비, 겹침)를 잡는다. `ok`는 error가 0이면 true다(`--strict`일 때만 warning이 영향).
- 이번 P0 2개(9.3초 제목 4개 겹침·counter 0.7, 24.8초 이름 미리 보임)는 check 3회 모두 아무것도 내지 않았고 `snapshot --review`를 눈으로 봐서 잡았다. 첫 번째는 GSAP `fromTo`의 `immediateRender` 문제인데, 이를 잡는 lint 규칙(`gsap_repeated_fromto_without_baseline`)이 있어도 tween을 helper 함수로 감싸 selector가 인자가 되면 걸리지 않는다(lint-check 스펙 R-26~R-30).

### render는 네트워크 없이 돈다

템플릿 `index.html`은 GSAP를 jsDelivr에서 불러오지만, render 때 컴파일러가 CLI에 번들된 GSAP로 인라인하고(`/* inlined: https://cdn.jsdelivr.net/... */`), `@font-face` 파일도 base64 data URI로 넣는다(컴파일된 HTML로 실행 확인). preview(Studio)는 이 태그를 고치지 않는다(코드 확인, cli-entry-init R-58).

## 3. 이번 run에서 새로 알게 된 것

- `usage --json`은 HyperFrames 사용량이 아니라 **agent harness의 plan 사용량**이다. `CLAUDECODE` env로 Claude Code를 알아보고, macOS Keychain(`Claude Code-credentials`) 또는 `~/.claude/.credentials.json`의 OAuth 토큰으로 `api.anthropic.com/api/oauth/usage`를 호출한다(cli-entry-init R-57).
- 설치된 `~/.claude/skills/hyperframes*`는 CLI 0.9.59와 짝인 skill과 달랐다(`media-use`는 30개 파일 차이). skill과 CLI 버전이 따로 움직인다.
- 번들 글꼴에 한글이 없다. 한국어 영상은 `assets/fonts/`에 글꼴을 넣고 장면마다 `@font-face`를 선언해야 한다. skill 문서에 한국어 안내는 없다.
- `media-use resolve`는 파일을 `.media/<type>/`에 둔다(SKILL.md의 "assets/"와 다름, `resolve.md`·코드와는 일치). lint는 `.media/...` 경로를 허용하고, render에서 실제로 섞인다(`audio --json` onset 9.795 / 11.795 / 13.795 / 16.56초). 받은 파일은 전역 `~/.media/`로도 복사된다.
- HeyGen 로그인이 없으면 음악은 못 쓰지만 SFX는 Openverse(CC0/CC BY)와 번들 21개로 된다. CC BY 파일은 `CREDITS.md`에 표기 문구가 자동으로 남는다.
- `craft/line_unread`는 timeline 전체에서 같은 줄을 추적하지만 "텍스트가 정확히 같고 상자가 90% 이상 겹칠 때"만 이어 본다. 단어별 `<span>`과 공백 있는 한 덩어리 텍스트는 다른 줄로 본다. 장면 경계에서 같은 제목을 이어 보이려면 markup을 맞춰야 한다.
- 렌더는 21.6초(capture 11.6초, encode 4.9초). 로그의 `captureMode: "drawelement"`는 browser probe 세션의 라벨이고, worker가 5개로 정해지자 drawElement가 꺼져(`clampReason: "parallel"`) calibration과 capture 모두 `screenshot`으로 돌았다. `delivery`는 `libx264 crf 15, bframes 0`(출력 SEI로 확인). 상세는 [07-render](07-render.md).

## 4. 이 run에서 하지 않은 것과 규칙에서 벗어난 것

하지 않은 것: usage beacon(`events`, 사용자 결정으로 opt-out), HeyGen 로그인과 음악, voiceover·captions, registry 블록 설치(`add`), `.motion.json` 단언(그래서 check의 motion section이 비활성), `keyframes` 확인, `review.md`가 권하는 sub-agent 새 눈 리뷰, `check --strict`, desktop app(`hyperframes open`), `publish`, 사람이 소리를 직접 듣는 확인.

규칙에서 벗어난 것(agent):
- SKILL.md Work loop의 `history --since mine` 확인은 새 프로젝트라 건너뜀(규칙상 기존 프로젝트용).
- SPEC의 QA 기대값이 틀렸다. f300 / f360 / f420은 counter tween 도중(안착은 10.3 / 12.3 / 14.3초)이라 1.1 / 0.7 / 0.4가 아니라 1.4 / 0.9 / 0.5가 찍혔다. f60은 막대가 0.2~2.4초에 선형으로 자라므로 `~0.9`가 아니라 1.47이 맞다. 영상 결함이 아니라 SPEC 작성 실수다.
- media-use SKILL.md는 로그인이 없으면 "로그인을 요청하고 기다려라"라고 하지만, 사용자가 미리 "무료 출처가 없으면 무음"을 고른 것으로 보고 묻지 않았다.
- `REVIEW.md`의 P1(phone 폭에서 28~32px 라벨이 작음)과 P2 2개는 고치지 않고 남겼다.
- 렌더 뒤 `audio --json`으로 chime이 화면보다 약 0.45초 늦은 것을 찾았다(파일 앞 무음 0.403초). 다시 렌더하지 않고 `REVIEW.md` P1로 남겼다. 설명은 [Q1](../../../reports/hyperframes/questions/q1-run-roles-sync-guidance.md) 4절.

## 5. 파일 안내

| 파일 | 내용 |
|---|---|
| `00-overview.md` | 이 문서 |
| `00-02-entry-init-story.md` | 진입, init, storyline. 끝에 코드 추적 결과(usage, init, GSAP CDN) |
| `03-06-build-check-review.md` | SPEC, 미디어, composition, check 4회, review, preview. 끝에 코드 추적 결과(check, lint, snapshot, media-use) |
| `07-render.md` | render 단계, 구간별 시간, capture mode, 결과 확인 |
| `00-*.out`, `01-*`, `03-*`, `04-check-*.json`, `05-*.json`, `06-*.out`, `07-*.out/json` | 각 명령의 원 출력 |
| `07-*-probe-*.json` | 코드 추적 중 `/tmp` 사본으로 돌린 lint·check 확인 실행 |
| `render/` | `render.log`, `perf-summary.json`, `qa-frames.jpg`(mp4에서 뽑은 frame 10장) |
| `snapshots/project/` | 최종 `index.html`, `compositions/`, `SPEC.md`, `STORYLINES.md`, `REVIEW.md`, `hyperframes.json`, `package.json`, `.media` manifest와 `CREDITS.md` |
| `snapshots/review/` | 수정 전 beat sheet, 수정 후 contact sheet, review beat·seam·phone sheet |
| `snapshots/*.mp4` | 최종 영상 |
| `input/portfolio.md` | 입력 소스 |

## 6. 남은 것

- 수정 요청 경로: 사용자가 Studio에서 고친 뒤 `history --since mine`과 `catch-up`으로 agent가 이어받는 흐름 확인
- HeyGen 로그인 후 음악 bed와 `beats` 기반 타이밍
- registry 블록(`add`)을 쓰는 경로, `.motion.json` 단언으로 check의 motion section 켜기
- 별도 세션 재구현 검증(스펙만 받은 세션이 같은 결과를 만드는지)
