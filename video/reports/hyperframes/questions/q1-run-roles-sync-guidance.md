---
sha: "5979991d5f0af542fbb02ba906bdba4de52b2b64"
created: 2026-11-19
updated: 2026-11-19
sources:
  - video/artifacts/hyperframes/trace/00-overview.md
  - video/artifacts/hyperframes/trace/07-render.md
  - video/artifacts/hyperframes/trace/07-audio.json
  - skills/hyperframes/SKILL.md
  - skills/hyperframes/references/
  - skills/media-use/SKILL.md
  - skills/media-use/references/audio.md
  - packages/core/src/runtime/adapters/
---

# Q1. 실행해 보니: AI와 스크립트의 역할, GSAP 직접 작성과의 차이, 런타임·음성·싱크, 작성 지침

- **상위 개요**: [overview.md](../overview.md)
- **근거 run**: [실행 trace](../../../artifacts/hyperframes/trace/00-overview.md) (2026-11-19, CLI 0.9.59, 가상 포트폴리오 → 28.5초 mp4)
- **질문 순서**: 사용자가 trace를 마친 뒤 물은 다섯 가지를 한 문서로 묶었다. (1) 과정에서 AI 몫과 스크립트 몫, (2) 그냥 GSAP로 직접 하는 것과 무엇이 다른가, (3) GSAP만 쓰나, Three.js·Remotion은, 음성은 어떻게 만드나, (4) 애니메이션과 소리의 싱크는 어떻게 맞추나, (5) 문서·코드를 쓸 때 지침이 있나

## 결론

- 영상의 원본(storyline, `SPEC.md`, 장면 HTML/GSAP, `REVIEW.md`)은 **전부 AI가 쓴다**. CLI는 뼈대(`init`), 검색·조달(`catalog`, `media-use resolve`), 검사(`check`), 캡처(`snapshot`), 미리보기(`preview`), 렌더(`render`)만 한다. 사람은 storyline 선택과 preview 승인 두 번 결정한다. (`실행 확인`)
- GSAP 코드를 쓰는 부분은 직접 하는 것과 같다. hyperframes가 더하는 것은 **seek 기반 결정적 렌더**(frame마다 seek → 캡처 → 오디오 믹스 → 인코딩)와 그 앞뒤의 검사·리뷰·편집 도구, 그리고 두꺼운 작성 지침이다. 단순 모션 그래픽이면 차이가 작고, 영상 클립·여러 장면·사람의 후속 편집·변수 배치 렌더에서 커진다. (`실행 확인` + `추론`)
- GSAP는 기본값이다. seek 가능한 라이브러리는 runtime adapter로 붙는다(Anime.js, CSS, WAAPI, Lottie, Three.js, TypeGPU, D3, 지도 4종). Remotion은 같은 층의 다른 프레임워크라 함께 쓰지 않고 `remotion-to-hyperframes` skill로 옮긴다. (`코드 확인`: adapter 파일 목록과 skill 폴더)
- 싱크는 **같은 초 단위 좌표에 숫자로 놓아서** 맞춘다. 재생 중 동기화 장치는 없다. 누가 시계인지(목소리·음악·화면)를 정하고 나머지를 거기에 맞추는 것은 AI 몫이다. 이번 run에서 chime이 파일 앞 무음 때문에 화면보다 약 0.45초 늦었고, `check`는 이를 잡지 않았다. (`실행 확인`)
- 작성 지침은 많다(`skills/hyperframes/references/` 37개 문서, 약 5,100줄 + registry 448개 + frame preset 13개). 지침은 규칙·숫자·재료를 주고, 이 영상만의 장치를 설계해 코드로 조립하는 일은 AI가 한다. (`코드 확인`: 파일 목록과 줄 수)

## 1. 과정에서 AI 몫과 스크립트 몫

| # | 단계 | AI | 스크립트(CLI) | 사람 |
|---|---|---|---|---|
| 0 | 진입 | `SKILL.md`를 읽고 영상 종류 판단 | `usage --json`(사용량 조회) | |
| 1 | init | | `init` → 파일 6개 | |
| 2 | 기획 | storyline 3개를 글로 작성 | 없음 | 하나 고름 |
| 3a | 설계 | `SPEC.md`(색 hex, 글꼴 px, 장면별 초·frame, ease) | 없음 | |
| 3b | 재료 | 필요한 소리·블록 판단, 결과 고르기 | `auth status`, `catalog`, `media-use resolve` | |
| 3c | 장면 | HTML/CSS/GSAP 직접 작성(루트 + 장면 6개) | 없음 | |
| 4 | 검사 | 결과 해석, 고칠지 이유를 남길지 판단, 수정 | `check --json` | |
| 5 | 리뷰 | 캡처를 보고 결함 찾아 수정, `REVIEW.md` | `snapshot --review` | |
| 6 | 미리보기 | | `preview --background` | 승인 |
| 7 | 렌더 | 결과 확인 | `render`, `ffprobe`, `audio --json` | |

검증 수준: 표 전체 `실행 확인`(trace 원 출력).

- 이번 영상의 핵심 장치("1.8초 막대가 원인별로 잘려 0.4초가 됨")는 CLI에 해당 기능이 없어 AI가 `fixes.html`에 직접 썼다. registry 검색(`catalog --query "bar chart counter"`)에서 맞는 블록이 없었다. (`실행 확인`)
- 스크립트는 화면을 판단하지 않는다. 9.3초의 P0(제목 4개 겹침, counter 0.7초)는 `check` 3회 모두 아무것도 내지 않았고, AI가 `snapshot` 이미지를 보고 찾았다. (`실행 확인`, 원인 분석은 [lint-check](../capabilities/lint-check.md) R-26~R-30)
- 사람 확인은 화면 서버가 아니라 대화다. ppt-master는 확인 서버가 `result.json`을 쓰지만 hyperframes는 `story.md` §2대로 agent가 묻고 멈춘다. (`실행 확인` + 문서 읽기)
- ppt-master와 같은 구조다: AI가 원본(SVG / HTML)을 쓰고, 스크립트가 검사한 뒤 최종 포맷(pptx / mp4)으로 바꾼다. 결과 품질은 AI가 지침을 얼마나 따르느냐에 크게 달려 있다. (`추론`)

## 2. 그냥 GSAP로 직접 하는 것과의 차이

GSAP로 만든 결과물은 웹페이지다. mp4가 되려면 화면 녹화(frame 누락, 실행마다 다름)나 직접 캡처 스크립트(`tl.seek(t)` → screenshot → ffmpeg concat → `adelay` 믹스)가 필요하다. `render`가 하는 일이 후자이고, 이번 run에서 다음을 처리했다(`실행 확인`, [07-render](../../../artifacts/hyperframes/trace/07-render.md)):

- 855 frame을 정확히 seek해 캡처(worker 5, 21.6초)
- 장면 6개 sub-composition을 각자 시간에 마운트·seek
- `<audio>` 4개를 `data-start` 위치에 믹스해 aac로
- CDN GSAP 인라인, `@font-face` 파일을 base64 data URI로 넣어 네트워크 없이 렌더

render 밖에서 더해 준 것:

| 도구 | 이번 run | 직접 하면 |
|---|---|---|
| `check` | 0프레임 숨김(`tl.set`) 문제, 겹침, 읽기 시간, 대비 36개 측정 | 눈으로 보거나 검사기를 직접 작성 |
| `snapshot --review` | 장면 시작·중간, 컷 전후 5장, 폰 폭 sheet | 시점을 직접 계산해 캡처 |
| `media-use` | SFX 검색·다운로드, CC BY 출처 자동 기록 | 직접 찾고 라이선스 관리 |
| Studio | 사람이 타임라인을 보며 수정 | 코드 수정만 |
| skill 문서 | 금지 기본값, 숫자 기준, 기획 절차 | 작성자의 기본값 |

판단(`추론`):

- 이번 같은 도형·텍스트·효과음 영상은 Puppeteer + ffmpeg 100줄 안팎과 직접 리뷰로 비슷한 결과가 나온다.
- 차이가 커지는 경우: 영상 클립 삽입(seek마다 영상 frame 맞추기를 frame 추출로 처리), 여러 장면을 사람이 이어 고치기(Studio, `history`, `catch-up`), 변수만 바꾼 여러 편(`--variables`, `--batch`), 매번 같은 결과가 필요할 때.
- `immediateRender` P0는 직접 GSAP로 해도 똑같이 생긴다. hyperframes는 막지 못했고 보기 쉽게 했을 뿐이다.

## 3. GSAP만 쓰나, Three.js·Remotion, 음성

### 3.1 runtime adapter

`packages/core/src/runtime/adapters/`(`코드 확인`, 파일 목록):

| 종류 | adapter |
|---|---|
| 일반 모션 | `gsap`(기본), `animejs`, `css`, `waapi` |
| 벡터 | `lottie` |
| 3D / GPU | `three`, `typegpu` |
| 차트 | `d3` |
| 지도 | `mapbox`, `maplibre`, `leaflet`, `google-maps` |

공통 원리는 seek다. adapter가 render 때 frame 시각에 맞춰 각 라이브러리의 시간을 맞춘다(상세 [runtime-adapters](../capabilities/runtime-adapters.md), `draft`). 이번 run은 GSAP만 썼고 다른 adapter는 실행하지 않았다(`미확인`).

### 3.2 Remotion

Remotion은 모션 라이브러리가 아니라 React 컴포넌트로 영상을 만들고 자체 렌더러로 mp4를 뽑는 프레임워크다. hyperframes 안에서 같이 쓰지 않고, `skills/remotion-to-hyperframes`가 Remotion 코드를 hyperframes로 옮겨 원본과 frame 단위로 비교하는 경로를 준다(`코드 확인`: skill 폴더 존재. 내용은 읽지 않음). Remotion 쪽 설명은 이 레포 밖 지식이라 `추론`.

| | hyperframes | Remotion |
|---|---|---|
| 작성 | HTML/CSS/JS + `data-*` | React 컴포넌트, `useCurrentFrame()` |
| 모션 | adapter로 아무 라이브러리 | 주로 frame 번호로 계산 |
| 편집 | Studio에서 사람이 수정 | 코드 |

### 3.3 음성(voiceover)

이번 run에는 넣지 않았다. `SKILL.md`: 요청이나 소스가 요구할 때만. 경로는 `media-use` SKILL.md 표와 `references/audio.md`(문서 읽기, 실행 `미확인`):

| 방법 | 조건 | 비용 |
|---|---|---|
| HeyGen Voice Turbo | `auth login` | 무료 플랜 월 3분, 이후 credits |
| HeyGen 다른 목소리·복제 | 로그인 + 유료 | credits |
| `npx hyperframes tts`(Kokoro) | 로컬, 사람이 요청할 때만 | 무료 |
| Gemini TTS | `provider: "gemini"` + 키 | Google 과금 |
| 내 녹음 | 파일을 프로젝트에 복사 | 무료 |

흐름: AI가 대사를 줄 단위(`lines: [{id, text}]`, 장면당 약 19단어)로 정리 → 스크립트가 `assets/voice/<id>.wav`와 `audio_meta.json`(줄 길이, 단어별 시작·끝)을 만든다 → AI가 wav를 `<audio>` clip으로 놓고 단어 시각에 화면을 맞춘다 → 자막이 필요하면 단어 타임스탬프로 만든다(`tts-to-captions.md`).

## 4. 애니메이션과 소리의 싱크

render는 실시간 재생이 아니다(`실행 확인` + 코드 확인은 [audio-mix-fx](../capabilities/audio-mix-fx.md)·[render-orchestration](../capabilities/render-orchestration.md)):

- 화면: frame n마다 t = n/30초로 seek해 캡처
- 소리: 각 `<audio>`를 `data-start`만큼 `adelay`로 밀어 한 트랙으로 믹스
- 둘 다 "0초 기준 몇 초" 좌표라 숫자가 맞으면 싱크가 맞는다

예: 첫 컷은 장면 시작 9.0초 + 장면 안 0.8초 = 9.8초, 가위 소리 `data-start="9.8"`. `audio --json` onset 9.795초. (`실행 확인`)

누가 시계인가(`sound.md` §2, 문서 읽기):

| 경우 | 시계 | 맞추는 법 |
|---|---|---|
| 내레이션 | 목소리 | `audio_meta.json` 단어 시각에 화면 요소 등장 |
| 음악만 | 음악 | `npx hyperframes beats`로 박자를 뽑아 컷·payoff를 강박에 |
| 효과음 | 화면 | 화면 이벤트 시각에 `<audio data-start>` (이번 run) |

이번 run의 어긋남(`실행 확인`):

- payoff에서 막대가 주황으로 바뀌는 것은 16.1초(장면 16.0 + 0.1). chime은 `data-start="16.15"`.
- `sfx_003.mp3`는 앞 0.403초가 무음이고 믹서는 이를 자르지 않는다. 실제 소리는 16.56초, 화면보다 약 0.45초 늦다.
- `check`(audio section 0건)는 이 어긋남을 잡지 않았다. 측정 도구(`audio --json`, `silencedetect`)는 있지만 화면 이벤트와 비교하는 것은 AI 몫이다.
- 고치는 법: `data-start`를 약 15.75로 앞당기거나 `data-media-start="0.4"`로 앞부분을 잘라 낸다(`추론`, 실행하지 않음).
- Studio preview는 브라우저 실시간 재생이라 싱크가 대략이다. 판단은 render 결과로 한다(`추론`).

## 5. 작성 지침이 있나

있다. 규칙·숫자·재료를 주고, 조립은 AI가 한다. 파일 목록과 줄 수는 `코드 확인`, 내용 요약은 이번 run에서 읽은 문서 기준이다.

문서 작성(`skills/hyperframes/references/`):

| 문서 | 정해 주는 것 | 이번 사용 |
|---|---|---|
| `story.md` | storyline 3개 형식, device·form 표, hook 2초, beat 비율, 금지 문구 | `STORYLINES.md` |
| `spec.md` | SPEC 템플릿, 형용사→숫자 표, 금지 기본값 목록 | `SPEC.md` |
| `types/*.md` 7종 | 영상 종류별 뼈대 | `explainer.md` |
| `look.md`, `sound.md` | 색·글꼴, 음악·효과음 기본값 | 무음 결정 |
| `review.md` | 리뷰 순서, 질문표, P0/P1/P2, `REVIEW.md` 항목 | `REVIEW.md` |
| `storyboard*.md` | storyboard 형식 | 사용 안 함 |

코드 작성:

| 문서 | 내용 |
|---|---|
| `SKILL.md` Contract 12개 | `class="clip"`, paused timeline 등록, 비결정 요소 금지 등 |
| `format.md` | 장면 파일 예시 코드, `data-*` 표, track 배치, 폰트, 자주 나오는 lint 에러 |
| `motion.md` | 움직임 길이, 역할별 ease, 제목 등장 6가지, 전환 9종 수치, 생성 티 나는 기본값 |
| `runtimes.md` | GSAP 외 런타임 |
| `captions.md`, `overlays.md` | 자막, 카드 |

재료: registry 448개(`catalog`, `add`. 이름 있는 효과는 직접 짜기 전에 검색하라는 규칙), frame preset 13개(`assets/frame-presets/*/FRAME.md`), `.motion.json` 의도 단언.

지침이 다루지 않은 것(이번 run):

- 한글 글꼴: 번들 18종에 한글이 없고 문서에 한국어 안내가 없다. AI가 Pretendard를 넣어 해결했다.
- `fromTo` 여러 개가 겹칠 때의 `immediateRender` 부작용: `format.md`는 "`fromTo`를 써라"까지만 말한다.

## 6. 설치된 skill과 clone skill의 구조 차이

- `5979991`의 `skills/`에는 `hyperframes-core`, `hyperframes-animation`, `hyperframes-creative`, `hyperframes-keyframes` 폴더가 없다. README "all 9 published skills"와 맞는 9개 구조다(overview 2절). (`코드 확인`)
- 이 PC의 `~/.claude/skills/`에는 이 네 개가 아직 설치돼 있고(2026-10-20 설치), 분석 세션의 skill 목록에도 보인다. (`실행 확인`)
- 그래서 설치본을 따르는 agent는 이번 trace와 다른 문서를 읽는다. 갱신(`npx hyperframes skills update`)은 init이 만든 `AGENTS.md` 규칙상 사람이 할 일이다. (`실행 확인` + 문서 읽기)

## 7. 기능 스펙 반영과 트리거

- 반영한 것: 이번 run의 실행 사실은 [cli-entry-init](../capabilities/cli-entry-init.md)(R-57, R-58), [lint-check](../capabilities/lint-check.md)(R-26~R-30), [render-orchestration](../capabilities/render-orchestration.md)(R-47, R-48), [audio-mix-fx](../capabilities/audio-mix-fx.md)(R-36), [capture-encode-engine](../capabilities/capture-encode-engine.md)에 반영돼 있다.
- 트리거: `media-use`(음성·음악·SFX 조달)와 check의 브라우저 section·`snapshot --review`는 소유 스펙이 없다. 이미 [next.md](../next.md) 3절 후보로 올라가 있어 다시 묻지 않는다.

## 8. 다른 영상 스킬과의 비교

같은 축(렌더 루프 주인, 소리 출처, 싱크 시계, 렌더 뒤 검증, 지침 깊이)으로 skills-analize `video/` 컬렉션 12개 스킬을 비교한 문서: `/Users/kkh/Desktop/skills-analize/skill-explainers/video/hyperframes-axis-comparison.md`(2026-11-19). 요약: 렌더 원리(순수 함수 + seek 캡처)는 모두 같고, 렌더 뒤 소리를 측정하는 스킬은 `sound-effects` 하나뿐이다.

## 9. 웹에서 편집할 수 있나 (localhost:3002의 정체)

- trace Step 6의 `localhost:3002`는 `npx hyperframes preview`가 띄운 **browser editor**(Studio 웹 UI)다. 내 컴퓨터에서 도는 로컬 서버이고 프로젝트 파일을 직접 고친다(`docs/studio/index.mdx`, 문서 읽기). 이번 run에서는 띄우고 사용자가 보기만 했고 편집 기능은 쓰지 않았다(`실행 확인`: 기동·종료만).
- 편집 수단은 세 가지다(`docs/faq.mdx` "What is the difference between the Studio app and the browser editor?", 문서 읽기):

| | browser editor | Studio app(desktop) | hosted connector |
|---|---|---|---|
| 여는 법 | `npx hyperframes preview` | `npx hyperframes open .` 또는 설치 앱 | Claude.ai·ChatGPT의 MCP connector |
| 어디서 도나 | 로컬 서버 + 브라우저 | 데스크톱 앱(Mac·Windows·Linux), agent 채팅 + preview + 편집기 | HeyGen 계정(서버) |
| 편집 | 손으로: 요소 클릭 후 Design·Layers, 타임라인 clip 이동·trim·split, keyframe(수동 편집을 keyframe으로 자동 기록이 기본 켜짐) | 말이나 그림으로 agent에게 요청(Framey) | 로컬 프로젝트 폴더와 Studio를 쓰지 못함 |
| 로그인 | 필요 없음 | 필요 | 필요 |

- 인터넷 주소로 들어가 편집하는 호스팅 웹 편집기는 이 레포 문서에서 확인되지 않았다. 웹에 올리는 쪽은 `share`(렌더된 영상을 리뷰용으로 공유, `commands/share.ts:26`)와 예전 방식 `publish`(`commands/publish.ts:71` "Legacy source publishing")다(`코드 확인`: description 문자열. 서버 측 동작은 범위 밖).
- 사람이 browser editor에서 고친 뒤 agent가 이어받는 흐름(`history --since mine`, `catch-up`)은 실행하지 않았다. feature map 행 9(Studio·preview)·10(편집 엔진)은 스펙 미작성이다.
