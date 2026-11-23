# hyperframes 실행 trace: Step 3~6 (SPEC → 미디어 → composition → check → review → preview)

- 기준: `5979991`(0.9.59), CLI `npx -y hyperframes@0.9.59`를 감싼 `video/repos/_scratch/bin/hf`(telemetry·업데이트 확인 env 고정)로 호출했다.
- 실행 일자: 2026-11-19
- 사용자 선택: storyline A "1.8초가 0.4초가 되기까지".
- 결과 프로젝트 사본: [`snapshots/project/`](snapshots/project/). review sheet: [`snapshots/review/`](snapshots/review/).

## 1. 한눈에 보는 표

| Step | 누가 | 호출 | 필요한 것 | 만들어지는 것 | 확인 |
|---|---|---|---|---|---|
| 3a SPEC | agent | `SPEC.md` 직접 작성 | `spec.md` 템플릿, 고른 storyline | `SPEC.md`(GOAL·OUTPUT·TIME·LOOK·OBJECTS·MOTION·SHOTS·SOUND·BANNED·QA) | agent 작성 |
| 3b 출처 확인 | CLI | `auth status` | | 종료 1, "Not signed in to HeyGen. Ask the person to run ! npx hyperframes auth login" | 실행 확인 (`03-auth-status.out`) |
| 3c registry 검색 | CLI | `catalog --query "bar chart counter" --json` | | 448개 중 23개 표시(`tier: words`, 로컬 단어 일치). 막대 차트 카드·bar race는 있으나 "구간이 잘려 나가는 막대"는 없어 직접 작성 | 실행 확인 (`03-catalog-bar.json`) |
| 3d SFX | CLI | `media-use resolve --type sfx --intent "<의도>" --project .` ×3 | 네트워크(Openverse) | `.media/audio/sfx/sfx_00{1,2,3}.mp3`, `.media/manifest.jsonl`, `.media/index.md`, CC BY용 `CREDITS.md` | 실행 확인 (`03-sfx-resolve.out`) |
| 3e 폰트 | agent | Pretendard Variable woff2 내려받기(jsDelivr) | 한글 글꼴 | `assets/fonts/PretendardVariable.woff2` (2.1 MB) | 실행 확인 |
| 3f composition | agent | `index.html` + `compositions/{hook,causes,fixes,payoff,deploy,claim}.html` 직접 작성 | `format.md`, `motion.md`, SPEC | 루트(장면 host 6개 + `<audio>` 4개), 장면 파일 6개 | agent 작성 |
| 4 check | CLI | `check --json` ×3 | Chrome(캐시된 `~/.cache/hyperframes/chrome`) | 1회차 error 0 / warning 4 / info 10, 3회차 error 0 / warning 2(유지) | 실행 확인 (`04-check-{1,2,3}.json`) |
| 5 review | CLI + agent | `snapshot --review --json`, `snapshot --at …`, sheet 읽기, `REVIEW.md` 작성 | | `review-beats.jpg`, `review-seam-01..05.jpg`, `review-phone.jpg`, 장면별 PNG | 실행 확인 |
| 6 preview | CLI + **사용자** | `preview --background`, `preview --status` | | Studio `http://localhost:3002/#project/portfolio-film`, PID, 로그 경로 | 실행 확인 (`06-preview-start.out`). 사용자 승인 대기 |

- 사용자가 직접 할 일은 두 번이다. storyline 선택(Step 2)과 preview 승인(Step 6). HeyGen 로그인은 음악이 필요할 때만 묻는데, 이번 run은 이미 정한 "무료 출처가 없으면 무음"을 따라 묻지 않았다.
- `composition`, `SPEC.md`, `REVIEW.md`는 모두 agent가 직접 쓴 파일이다. 만들어 주는 명령은 없다. CLI가 하는 일은 검색(`catalog`), 미디어 조달(`media-use resolve`), 검사(`check`), 화면 확인(`snapshot`), 미리보기(`preview`)다. ppt-master와 같은 구조다(agent가 쓰고 script가 검사·변환).

## 2. Step 3 세부

### 3a. SPEC.md

`spec.md`의 템플릿을 그대로 채웠다. 형용사 대신 숫자를 쓰라는 규칙이라 색(hex), 글꼴 크기(px), ease 이름과 길이(s), 장면별 frame 범위를 적었다. 소스에 없는 숫자(1.8초를 원인별로 나눈 비율)는 `story.md` §1 규칙대로 "설명용 예시"로 화면에 표시하기로 SPEC에 적었다.

### 3b·3d. 미디어

- `auth status`가 로그인하지 않았다고 알려 주고, 사람에게 `! npx hyperframes auth login`을 치게 하라고 안내한다. `media-use` SKILL.md도 "로그인을 요청하고 기다려라, 로컬 도구는 사람이 요청할 때만"이라고 한다.
- 음악(bgm)은 HeyGen 카탈로그(로그인 필요)나 로컬 MusicGen뿐이라 쓰지 않았다. `sound.md` §3 "음악 출처가 없으면 무음으로 납품하고 한 줄로 알린다"를 따랐다.
- SFX는 로그인 없이 됐다. `resolve.md` 표대로 Openverse(CC0/CC BY) → 번들 21개 순서다. 결과:

| id | 의도 | 출처 | 길이 | 라이선스 |
|---|---|---|---|---|
| sfx_001 | soft mouse click | Openverse "Light Taps" | 11.1 s | CC0 (사용 안 함, 길이가 의도와 맞지 않음) |
| sfx_002 | scissors snip cut | Openverse "scissors" | 2.3 s | CC BY 3.0 → `CREDITS.md`에 표기 문구 자동 기록 |
| sfx_003 | bright chime success | 번들 `chime` | 2.5 s | 번들 |

- 문서와 다른 점: `media-use` SKILL.md는 "Media lands as a local file in the project's `assets/`"라고 쓰지만, 실제 파일은 `.media/audio/sfx/`에 생겼다(`resolve.md` 예시 출력과는 일치). `index.html`에서 `.media/...` 경로로 참조했고 `check`는 이를 문제 삼지 않았다(SKILL.md Contract 10 "Asset paths: `assets/...`"와도 다르다). 코드를 보면 `assets/`만 허용하는 규칙은 없고 lint는 파일이 있는지만 본다(아래 "코드 추적 결과" Q4).
- 첫 resolve에서 "1 similar cached asset already exists"가 나왔다. 새 프로젝트인데 이렇게 나온 것은 전역 캐시 `~/.media/`에 이미 있던 sfx 기록과 단어(`soft`)가 겹쳤기 때문이다. 이 줄은 자동 재사용(`resolve.md` 3번)이 아니라 "받기 직전 힌트"라서 새로 받는 것이 정상 동작이다(아래 Q4, 코드 확인).

### 3e. 한글 글꼴

번들 글꼴 18종에 한글이 없다(`format.md` "Fonts": CJK는 Noto Sans JP뿐이고 Latin 위주). 그래서 `@font-face`로 `assets/fonts/` 파일을 장면마다 선언했다. skill 문서에는 한국어 안내가 없다(`grep` 결과 frame preset의 CJK 짝은 중국어 글꼴뿐).

### 3f. composition 구조

- 루트 `index.html`: GSAP CDN `<script>`, `#root`(`data-duration="28.5"`) 안에 장면 host 6개(`data-composition-src`, `data-track-index="0"`, `data-track-kind="graphics"`)와 `<audio class="clip">` 4개(`data-track-index="1"`). 루트 timeline은 빈 paused timeline이다.
- 장면 파일: `<template>` 안에 `<style>`(`@font-face`, `#root { position:absolute; inset:0 }`), `#root[data-composition-id=<장면>]`, IIFE `<script>`에서 `gsap.timeline({ paused: true })`를 만들고 `window.__timelines["<장면>"]`에 등록한다. host id = 장면 id = timeline key(`format.md` 규칙, 다르면 장면마다 45초 대기).
- 장면 안의 요소에는 `class="clip"`을 달지 않았다. 장면이 보이는 동안 항상 있는 요소이고 opacity로만 나타나고 사라진다. `check`가 이를 문제 삼지 않았다.
- counter 숫자는 `{v}` 객체를 tween하고 `onUpdate`에서 `textContent`를 바꾼다. seek로 시간이 정해지므로 결정적이다.

## 3. Step 4: check

`check --json` 출력 최상위 키: `ok, strict, browserSkipped, lint, runtime, layout, motion, contrast, craft, audio, hdr, snapshots, saved, _meta`. 실행 약 6초. 보고서가 `.hyperframes/artifacts/checks/<uuid>.json`에도 저장된다.

| 회차 | 결과 | 조치 |
|---|---|---|
| 1 | lint warning 2 `gsap_timeline_set_initial_hide`(`tl.set(..., {opacity:0}, 0)`은 playhead가 정확히 0일 때 렌더되지 않아 frame 0에 숨기지 않은 상태가 보임), layout info 10(`container_overflow`, `escaped_container`: 라벨 상자를 일부러 좌우 200px 넓힘), craft warning 2 `line_unread` | 숨김 초기값을 inline `style="opacity:0"`으로 옮김, 라벨에 `data-layout-allow-overflow` |
| 2 | layout info 1 `content_overlap`(`#fixes-t1`과 `#fixes-t2`: 같은 자리에 겹친 제목, 하나만 보임) | 제목 4개에 `data-layout-allow-overlap` |
| 3 | lint 0, runtime 0, layout 0, motion 0(비활성, `.motion.json` 없음), contrast 36/36 통과, craft warning 2, audio 0 | craft 2개는 유지(아래) |

- `craft/line_unread` 2건: `#causes-title-old`("피크 시간, 주문 조회 p95", 0.27초)와 `#fixes-t0`("측정해 보니, 원인은 셋", 0.64초). 둘 다 실제로는 앞 장면에서 이미 3.9초·4.7초 보인 제목이 장면 경계를 넘어 이어진 것이다. 처음에는 "check가 장면 안의 시간만 재고 앞 장면을 이어서 보지 않는다"고 적었으나 코드와 다르다. check는 sub-composition과 무관하게 전 timeline의 표본에서 같은 줄을 이어 붙이고, 이 경우만 이어 붙이지 못했다. 앞 장면은 제목을 단어 `<span>`으로, 새 장면은 한 텍스트 노드로 써서 두 block의 텍스트가 달랐기 때문이다(아래 Q1, 실행 확인). `review.md` "warning은 질문"에 따라 이유를 `REVIEW.md`에 적고 남겼다.
- **check가 잡지 못한 결함**: 아래 Step 5의 P0 두 개는 check 3회 모두 error·warning이 없었다. check는 계약 위반과 측정 가능한 craft를 잡고, "겉보기에 틀린 화면"은 snapshot으로 봐야 잡힌다. 첫 P0의 `fromTo`/`immediateRender` 문제는 lint 규칙(`gsap_repeated_fromto_without_baseline`)이 있지만, 제목 교체를 helper 함수 인자로 썼기 때문에 발동하지 않았다(아래 Q2, 실행 확인).

## 4. Step 5: review

`snapshot --review`는 장면마다 시작+0.3초와 가운데 frame(12장), 컷마다 −0.2~+0.2초 5장 strip(5개), 같은 beat frame을 360px 칸으로 줄인 phone sheet를 만든다(가운데 frame은 시작+0.3초에서 0.5초 이상 떨어진 장면에만 생긴다. 아래 Q3). 약 9초. 기본 출력은 `.hyperframes/artifacts/snapshots/<uuid>/`이고 `-o`로 바꿀 수 있다.

| 결함 | 원인 | 고침 |
|---|---|---|
| P0 t=9.3s: fixes 장면 시작에 제목 4개가 겹쳐 보이고 counter가 1.8이 아니라 0.7초 ([before](snapshots/review/before-fix-review-beats.jpg) 5번) | GSAP `fromTo`의 `immediateRender` 기본값 true. timeline을 만들 때 나중에 추가된 `fromTo`의 시작값(제목 opacity 1, counter 0.7)이 즉시 적용되고, 아직 시작하지 않은 tween은 seek가 덮어쓰지 않는다 | 제목 교체·counter tween에 `immediateRender: false` |
| P0 t=24.8s: 이름이 opacity 0.3으로 막대 위에 미리 보임 | 글자별 시작값을 0.3으로 둔 작성 실수 | 시작값 0 |

고친 뒤 `snapshot --at 9.3,10,12,14.5,15.5,24.8,28.4`로 바뀐 곳만 다시 봤다([fix-contact-sheet](snapshots/review/fix-contact-sheet.jpg)). 남은 P1·P2와 유지한 warning은 [`REVIEW.md`](snapshots/project/REVIEW.md)에 있다.

- 관찰: `snapshot`의 기본 출력 폴더를 처음 `ls`했을 때 비어 보였지만 실제로는 파일이 있었다(셸 쪽 문제). 재실행은 불필요했다.
- `review.md`는 sub-agent에게 `STORYBOARD.md`와 sheet 3개만 주고 새 눈으로 보게 하라고 권한다. 이번 run은 하지 않았다. `STORYBOARD.md`는 이 경로에서 만들지 않는다(`story.md`는 storyboard가 있을 때만 언급).

## 5. Step 6: preview

- `preview --background`: Studio를 `http://localhost:3002/#project/portfolio-film`에 띄우고 바로 돌아온다. 출력에 "Keep editing by chatting with Framey in the desktop app: hyperframes open ." 안내가 있다. SKILL.md "The HyperFrames desktop app" 절이 이 줄을 사람에게 전하라고 한다.
- 로그: `~/.local/state/hyperframes/previews/<hash>.log`. 끄기: `preview --stop`.
- SKILL.md Work loop: "Render when the person approves the Studio preview, asks for the file or asks for no stops". 지금 사용자 승인을 기다린다.

## 코드 추적 결과

- 기준: `repos/hyperframes` `5979991`(0.9.59). 경로는 모두 `video/repos/hyperframes/` 아래 상대 경로다. 줄 번호는 이 SHA 기준이다.
- 검증 수준: `코드 확인`(구현부를 읽음), `실행 확인`(trace 출력 또는 이번 probe 실행으로 확인), `추론`, `미확인`.
- probe는 `trace/snapshots/project/`를 `/tmp`에 복사해 돌렸다(원본 `_scratch/portfolio-film`은 건드리지 않았다). 복사본에는 글꼴과 `.media` 파일이 없어 `audio_src_not_found` lint error 1건이 더 나지만 `check`의 브라우저 단계는 정상 실행됐다(`browserSkipped:false`). 결과: `07-lint-probe-helper-fn.json`, `07-lint-probe-literal.json`, `07-check-probe-control.json`, `07-check-probe-span-markup.json`.

### Q1. `check --json`

**섹션별 실행 주체** (`packages/cli/src/utils/checkPipeline.ts` 중심)

| 섹션 | 채우는 코드 | 켜지는 조건 | 검증 수준 |
|---|---|---|---|
| lint | `runCheckPipeline`(1733)이 `lintProject(dir, undefined, {}, {includeUnmounted})`를 가장 먼저 부름(`1744-1746`, `2495`). `buildLintSection`(2062-2078)이 `CheckFinding`으로 변환 | 항상. 루트에 `root_missing_composition_id` error가 있으면 브라우저 단계를 건너뛰고 빈 결과(`1727-1774`) | 코드 확인 |
| runtime | `checkBrowser.ts` `wireRuntimeListeners`(874-915)가 `console` error/warn, `pageerror`를 모음. 페이지가 열린 뒤 `clip_media_fit`(521), `gsap_tween_tail`(525, `gsapTweenTails.ts`), motion blur(527) 초안을 더함 | 브라우저 단계 | 코드 확인 |
| layout | `collectSampleAt`(527-566)이 격자 시점마다 `collectLayout` → 페이지의 `window.__hyperframesLayoutAudit`(`layout-audit.browser.js:2883`). 같은 섹션에 sweep 정지·회전 피벗 drift 판정(1640-1702)이 합쳐짐 | 항상(`--layout` 옵션으로 조정) | 코드 확인 |
| motion | `resolveMotionSpec`(2362)이 `*.motion.json` sidecar를 찾고(`motionSpec.ts:116-130`), 있을 때만 `evaluateMotion`(`motionAudit.ts:222`)을 돌림 | sidecar 있음. 우리 프로젝트는 없어서 `enabled:false, samples:0` | 코드 확인 + 실행 확인(`04-check-3.json`) |
| contrast | `collectContrastAt`(674) → `contrast-audit.browser.js`(주입 `checkBrowser.ts:1229`). `buildContrastResults`(2011)가 AA 판정. 실패가 2개 이상 표본에서 이어질 때만 error, 한 표본이면 warning(`contrastFailureHeld` 1995) | `--no-contrast`가 아니면. 표본 5개 | 코드 확인 + 실행 확인(36/36) |
| craft | `collectMotionOverlapSamples`(795-846)가 0.125초(8 fps) 간격으로 `__hyperframesCraftSample`(`layout-audit.browser.js:3108`)을 부르고 `auditCraft`(`craftAudit.ts:74`)가 판정 | `--no-craft`·`--range`가 아니면(`craftEnabled` 668) | 코드 확인 + 실행 확인(표본 간격 0.125초) |
| audio | `inspectAudio`(`checkPipeline.ts:2478` → `checkAudio.ts:102`)가 브라우저와 겹쳐 돎 | 항상 | 코드 확인(본문 미열람) |
| hdr | finding 섹션이 아니라 정보 필드. `inspectHdrAutoPromotion`(`hdrPromotion.ts:13`) 결과 | 항상 | 코드 확인 |

- 곁들이는 키: `snapshots`(`--snapshots` 때만 활성), `saved`와 `_meta`는 `check.ts`(94)가 붙인다. 코드 확인, 실행 확인(`04-check-3.json`에 모두 있음).

**`ok` 판정** (`checkPipeline.ts:2121-2123`, `check.ts:273-277`, `513`)

- `errorCount`는 lint·audio·runtime·layout·motion·contrast·craft 7개 섹션의 error 합이다. `ok = errorCount === 0 && (!strict || strictWarningCount === 0)`. 코드 확인.
- 기본(non-strict)에서 warning은 `ok`에 영향이 없다. 실행 확인: 1회차 `ok:true`인데 lint warning 2개, 3회차 `ok:true`인데 craft warning 2개(`04-check-1.json`, `04-check-3.json`).
- `strict`는 `--strict` 플래그 값이다(`check.ts:273`, `513`). 켜면 `strictWarningCount = 전체 warning − craft warning − outside_safe_zone(layout guidance)`가 0이어야 `ok`다. 그래서 `--strict`여도 craft 경고(`line_unread` 등)는 `ok`를 못 뒤집는다. info는 항상 제외다. 코드 확인(`--strict` 실행은 안 했다).
- 종료 코드는 `ok ? 0 : 1`(`checkExitCode` 1985). 코드 확인.

**`line_unread`의 화면 시간 계산** (`craftAudit.ts`)

- 정정: 장면(sub-composition)별로 재지 않는다. 표본은 전 timeline(0.125초 격자)이고, 읽을 수 있는 text block(opacity ≥ 0.5, 높이 ≥ 30 px@1080)을 표본마다 모은 뒤 `trackBlocks`(260)가 block들을 track으로 잇는다. 코드 확인.
- 이음 조건 `trackContinuedBy`(283-303): 직전 표본 또는 그 앞 표본의 block과 텍스트가 정확히 같고 상자 겹침이 90% 이상이면 같은 track이다. "앞 장면에 같은 글이 이미 있었음"을 보는 장치가 이것이고 장면 경계에서도 동작한다. 코드 확인.
- block 텍스트는 `readingBlock`(`layout-audit.browser.js:2994`)이 정한 가장 가까운 block 조상의 `innerText`다(3079). 단어를 `<span>`으로 쪼갠 제목은 한 줄로 묶이지만 `innerText`에는 span 사이 공백이 없다. 코드 확인.
- 우리 false positive의 원인: `hook`·`causes`의 새 제목은 `<span>` 5개 구조, `#causes-title-old`는 "피크 시간, 주문 조회 p95" 단일 텍스트 노드라서 텍스트가 달라 이어지지 않았다. 실행 확인: 같은 프로젝트 복사본에서 `#causes-title-old`와 `#fixes-t0`를 앞 장면과 같은 span 구조로 바꾸자 `line_unread` 2건이 모두 사라졌다. 구조를 바꾸지 않은 복사본은 같은 0.273초·0.641초를 다시 냈다(`07-check-probe-*.json`). 두 block의 `innerText` 실제 문자열은 출력하지 않았다(추론).
- 시간 계산: 시작·끝을 격자에서 찾고(`runWindow` 340) 최대 24개 후보를 이분 탐색 4회로 약 8 ms까지 다시 잰다(`refineWindow` 398). 바닥은 2단어 이하 0.4초, 그 외 `0.75 × (0.5 + 0.3 × 단어 수)`초, 마지막 줄은 2초 이상, 허용 오차 1/30초(`craftAudit.ts:12-34`, `55-60`). 코드 확인.
- 따라서 REVIEW.md의 "the checker measures only the time inside the new scene"(`trace/snapshots/project/REVIEW.md` 21행)도 같은 오류다. 원본 `_scratch` 쪽 파일은 읽기 전용 제약이라 고치지 않았다.

### Q2. GSAP `fromTo` `immediateRender` 덮어쓰기를 잡는 규칙

- 있다. `gsap_repeated_fromto_without_baseline`(`packages/lint/src/rules/gsap.ts:1216-1264`): 같은 selector에 `immediateRender: false`가 아닌 `fromTo`가 둘 이상이고 from 속성이 겹치며, 앞선 비전역 `set` 기준선이 없으면 warning이다. 메시지가 우리 P0 원인을 그대로 설명한다("마지막으로 작성된 `fromTo`의 from 값이 첫 tween 전 seek의 상태가 된다. `immediateRender` 때문"). 코드 확인.
- 실행 확인: 리터럴 selector와 숫자 위치로 같은 요소에 `fromTo`를 두 번 쓴 복사본은 이 규칙이 `#fixes-t1`에 발동했다(`07-lint-probe-literal.json`).
- 그런데 우리 P0는 못 잡았다. `fixes.html`이 `titleSwap(from, to, at)` helper 안에서 `tl.fromTo(from, ..., at)`를 불러서 selector와 위치가 함수 인자다. 원래 형태(`immediateRender: false`만 지운 복사본)는 lint가 gsap finding을 하나도 내지 않았다(`07-lint-probe-helper-fn.json`, 실행 확인). 원인 후보: window 목록이 위치를 숫자로 못 정한 tween을 버리고(`gsap.ts:160-163`), selector를 못 푼 tween은 이 규칙에서 제외한다(`gsap.ts:98`, `1220`). 파서 안에서 어디서 풀리지 않는지는 따라가지 않았다(추론).
- 런타임 쪽 `gsap_tween_tail`(`gsapTweenTails.ts`)은 "앞 tween이 뒤 tween보다 0.25초 이내로 늦게 끝나 끝값이 남는" 경우만 본다. 이 결함과 무관하다. 코드 확인.
- `gsap_timeline_set_initial_hide`가 맞는 것(`gsap.ts:2494-2560`): 한 `gsap.timeline` 스크립트에서 첫 비즉시 tween보다 소스 순서상 앞에 있는 즉시 구간(`set` 또는 길이 0인 `to`·`fromTo`) 중 위치가 정확히 0이고, 값이 숨김(opacity·autoAlpha 0, visibility hidden, display none, `scale:0`, 0이 아닌 `strokeDashoffset`)인 것. 전역 `gsap.set`, `immediateRender: true`, 이미 CSS·인라인 style·standalone `gsap.set`으로 숨겨진 대상은 제외한다. 이유는 코드 주석에 있다: 일시정지된 timeline에서 위치 0의 0초 `set`은 playhead가 정확히 0일 때 렌더되지 않는다. 즉 `fromTo` `immediateRender` 문제를 잡는 규칙이 아니고 우리 1회차 warning(`#deploy-c40, #deploy-c8`)과만 맞는다. 코드 확인, 발동 1건 실행 확인(`04-check-1.json`).

### Q3. `snapshot --review`

- 진입점: `snapshot.ts:1134-1145`가 `resolveReviewTimeline` → `planReview`를 부르고, 마지막 seek 시각은 `min(window끝, duration) − 1/30`이다(렌더의 마지막 frame 직전). 코드 확인.
- scene: 루트의 최상위 timed 요소와 sub-composition host 중 track 종류가 video·graphics인 것(자막·오디오 제외). 시작·길이는 런타임의 start resolver로 구한다(`snapshotReview.ts:68-123`). 우리 6개 장면이 이렇게 잡혔다. 코드 확인 + 실행 확인(`05-snapshot-review.json`의 `scenes`).
- beat 시각(`139-152`, `154-174`): 장면마다 `시작 + 0.3초`(장면이 짧으면 가운데), 그리고 가운데 시각이 시작+0.3초보다 0.5초 이상 뒤일 때만 가운데 frame을 더한다. `data-beat` 요소는 `data-start`가 있을 때 그 시작+0.3초에 더한다(없으면 건너뛰고 note를 남김). 0.05초 안의 beat는 합친다. 장면 시작이 2개 미만이면 5개를 고르게 편다. 우리 6개 장면은 모두 1.6초 이상이라 12장(예: 0.3, 2.0, 4.3, 6.5, …)이다. 코드 확인 + 실행 확인.
- seam strip(`198-211`): 창 안의 모든 장면 시작과, 다른 장면이 시작하지 않는 장면 끝이 컷이다. 컷마다 `−0.2, −0.1, 0, +0.1, +0.2초` 5장(`REVIEW_SEAM_OFFSETS`)이다. 우리는 시작 4, 9, 16, 20, 24.5에서 5개이고, 끝(28.5)은 창 끝이라 제외다. 코드 확인 + 실행 확인(`review-seam-01..05.jpg`).
- phone: `REVIEW_PHONE_WIDTH = 360`(`snapshotReview.ts:16`). 새로 360 px 뷰포트로 렌더하지 않고, 같은 beat 사진을 `createContactSheet`의 칸 너비 360 px로 줄여 한 장에 모은다(최대 16장씩 쪽 나눔, 열은 최대 4). 즉 "폰에서 어떻게 보이나"는 같은 레이아웃의 축소이고 반응형 재배치는 보지 않는다(`writeReviewSheets` 279-336). 코드 확인 + 실행 확인(`review-phone.jpg`).
- `--review`는 `--frames`를 무시하고 `--composition`으로 범위를 좁힌다(`snapshot.ts:1862`, `1904`). 코드 확인.

### Q4. `media-use resolve`

- 왜 `.media/<type>/`인가: 저장 경로를 만드는 곳은 `allocateId`(`packages/cli/src/media-use/lib/manifest.mjs:266-270`) 하나이고 `` `.media/${typeSubdir(type)}/${id}${ext}` ``로 고정이다. `typeSubdir`는 `sfx → audio/sfx`, `image·icon·logo → images`, `grade·lut → luts` 같은 표(22-35)다. `assets/`에 쓰는 경로는 없다. `assets/`는 읽기 쪽에서만 나온다: 이미 있는 파일을 intent의 단어로 찾아 등록하는 `findExistingAsset`(`lib/adopt.mjs:123-140`)과 `--adopt`다. 코드 확인.
- SKILL.md의 "lands in `assets/`"와 `references/resolve.md`의 예시(`.media/...`)가 서로 다르고 코드는 `resolve.md`를 따른다. SKILL.md가 낡은 문구인지는 이력을 보지 않아 추론이다.
- render/compile이 `.media/...` src를 받는가: lint는 `audio`·`video`·`img`·`source`의 로컬 src가 파일로 존재하는지만 본다(`project.ts:552-600`의 `audio_src_not_found`, `602-670`의 `missing_local_asset`). `assets/` 접두사를 요구하는 규칙은 없다. 실행 확인: 우리 프로젝트의 `.media/audio/sfx/*.mp3` 참조는 lint·check에서 문제가 없었고, 파일이 없는 `/tmp` 복사본에서는 `audio_src_not_found`가 났다(경로가 아니라 파일 유무 문제). 해석은 `resolveProjectRelativeSrc`(`parsers/src/assetResolution.ts:230-250`)가 프로젝트 기준 상대 경로를 그대로 이어 붙인다. Studio 쪽 비공개 경로 규칙은 점으로 시작하는 폴더를 숨기되 루트의 `.media`는 예외로 둔다(`parsers/src/privatePath.ts:101-119`). 이 예외는 `.media`가 의도된 위치라는 증거다. 코드 확인. 렌더(`render`)를 돌려 `.media` 오디오가 믹스에 들어가는 것까지는 이번 trace에서 실행하지 않았다(미확인).
- `~/.media` 전역 캐시 승격: 새로 받은 자산은 `cachePut`(`lib/cache.mjs:102-125`)이 파일 내용 hash(sha)로 `~/.media/mu-v1-<sha 앞 16자>/`에 복사하고, 전역 manifest(`~/.media/manifest.jsonl`)에 `reusable:true`로 기록한다. 같은 sha가 이미 있으면 중복을 만들지 않는다. 호출 지점은 `resolve.mjs:607`(검색 결과), `722`(색), `963`(`--from` 가져오기)이고, 실패해도 resolve는 성공한다("best-effort"). `variant`가 있으면 승격하지 않는다. 위치는 `HYPERFRAMES_MEDIA_HOME`으로 바꿀 수 있다(`lib/media-home.mjs`). 코드 확인. 실행 확인: 이번 3번의 resolve 뒤 `~/.media/manifest.jsonl`에 "soft mouse click", "scissors snip cut", "bright chime success"가 `reusable:true`로 있다.
- "1 similar cached asset already exists"가 났는데 받은 이유: 자동 재사용은 `cacheGet`(`cache.mjs:79-91`)이 정규화한 prompt가 **정확히 같을 때만** 한다. 힌트는 그 뒤, 실제로 받기 직전에 `listCandidates`(`lib/candidates.mjs:51-61`)가 센 `similar`(길이 3 이상 단어가 하나라도 겹치는 후보 수)로 출력한다(`resolve.mjs:445-455`). 힌트일 뿐 재사용도 중단도 아니다. 코드 확인. 이번 힌트의 원인은 전역 캐시에 있던 "soft UI pop, short notification blip"와 "soft mouse click"이 `soft`를 공유한 것으로 보인다. resolve 전의 캐시 상태는 남기지 않아 직접 재현하지는 못했다(추론). 두 번째·세 번째 resolve에는 힌트가 없었고(`03-sfx-resolve.out`) 이는 겹치는 단어가 없다는 설명과 맞는다.
- 부수 관찰: 매번 나온 "heygen CLI not found" 줄은 `heygen` CLI가 없다는 안내이고 sfx 결과에는 영향이 없었다(실행 확인, `03-sfx-resolve.out`).

## 후속: line_unread 해소 (실행 확인)

코드 추적 결과에 따라 `#causes-title-old`와 `#fixes-t0`를 앞 장면 제목과 같은 단어별 `<span>` 구조로 바꿨다. `check --json` 4회차(`04-check-4.json`)는 모든 section이 error 0 / warning 0 / info 0이다. `REVIEW.md`의 "유지한 warning" 항목도 고쳤고, 사본(`snapshots/project/`)을 갱신했다.
