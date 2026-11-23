# hyperframes 실행 trace: Step 0~2 (진입 → init → storyline)

- 기준: `video/repos/hyperframes` `5979991`(0.9.59). CLI는 `npx -y hyperframes@0.9.59`(npm 배포판). skill은 clone의 `skills/`(같은 SHA)를 읽었다.
- 실행 일자: 2026-11-19
- 입력: [`input/portfolio.md`](input/portfolio.md). ppt-master trace와 같은 가상 포트폴리오다.
- 작업 폴더: `video/repos/_scratch/portfolio-film/`(git 추적 제외). 사본은 `snapshots/`에 둔다.
- 환경: macOS, node v26.10.0, ffmpeg(Homebrew). 모든 명령에 `HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1 HYPERFRAMES_NO_UPDATE_CHECK=1`을 붙였다.
- 실행 주체: 이 세션의 agent가 skill을 읽고 직접 실행했다. 따라서 "스펙만으로 재현되는가"는 이 trace의 검증 범위가 아니다.

## 사전 정리 (trace 전)

- 이 Mac의 clone은 루트 `repos/hyperframes`, `b7fa007`(0.8.181)에 있었다. lock(`video/repos.lock.tsv`)과 스펙의 `sha`는 `5979991`이다. `video/repos/hyperframes`로 옮긴 뒤 fetch하고 `5979991`로 checkout했다(detached HEAD). GUIDE.md의 "옮겨 왔다"는 기술이 이제 실제와 맞는다.
- `~/.claude/skills/hyperframes*`에 설치된 skill은 `5979991`의 `skills/`와 다르다(`diff -rq` 차이 파일 수: hyperframes 7, hyperframes-cli 3, core·animation·creative 각 1, registry 2, media-use 30). 설치본은 2026-10-20·11-14에 만들어졌다. trace는 CLI 0.9.59와 짝이 맞는 clone의 skill을 따른다.

## Step 0. 진입 (SKILL.md)

| 호출 | 필요한 것 | 결과 | 확인 |
|---|---|---|---|
| `skills/hyperframes/SKILL.md` 읽기 | | Contract 12개, Work loop, "What to read" 표 | 문서 읽기 |
| `npx hyperframes events --skill=hyperframes` (usage beacon) | | **실행하지 않음**. 사용자 결정으로 telemetry opt-out. `events.ts` 주석은 `DO_NOT_TRACK`·opt-out을 따른다고 적는다 | 코드 일부 확인 |
| `npx -y hyperframes@0.9.59 --version` | 네트워크(첫 npx 설치) | `0.9.59`, 약 3.9초 | 실행 확인 (`00-version.out`) |
| `npx hyperframes usage --json` | | `{"status":"known","harness":"claude-code","session":{"usedPercent":41,...},"weekly":{"usedPercent":23,...},"planTier":"team"}` | 실행 확인 (`00-usage.out`) |
| `npx -y hyperframes@0.9.59` (인자 없음, `video/repos/_scratch`에서) | | stderr `No command specified.`, stdout 0바이트, 종료 코드 2. root help는 나오지 않는다 | 실행 확인 (`00-noargs.out`) |

- `usage --json`은 HyperFrames 계정 사용량이 아니라 **지금 agent를 돌리는 harness(Claude Code)의 plan 사용량**을 돌려줬다. SKILL.md가 "the person's remaining plan usage"라고 부르는 것이 이것이다. 어디서 읽는지는 코드 추적 결과를 아래에 덧붙인다.

## Step 1. init

| 호출 | 출력 | 종료 |
|---|---|---|
| `npx -y hyperframes@0.9.59 init portfolio-film --skip-skills --skill=hyperframes` (stdin `/dev/null`) | 파일 6개 생성과 "Get started" 안내 6단계 | 0 |

만들어진 파일(`01-tree-after-init.txt`):

| 파일 | 내용 |
|---|---|
| `index.html` | 1920×1080 루트 composition 한 장. `#root`에 `data-composition-id="main"`, `data-duration="10"`. `#title`(`class="clip"`, `data-track-index="0"`) 하나. GSAP 3.15.0을 jsDelivr CDN `<script>`로 불러오고, paused timeline을 `window.__timelines["main"]`에 등록한 뒤 `tl.seek(0)` |
| `hyperframes.json` | registry URL(GitHub raw `main/registry`), `paths`(blocks→`compositions`, components→`compositions/components`, assets→`assets`), `media.autoProxy: true`, `authoringSkill: "hyperframes"` |
| `meta.json` | `id`, `name`, `createdAt` |
| `package.json` | `dev`/`check`/`render`/`publish` 스크립트가 모두 `npx --yes hyperframes@0.9.59 <cmd>`. 이 프로젝트는 CLI 버전을 init 때 버전으로 고정한다 |
| `AGENTS.md`, `CLAUDE.md` | 같은 내용. skill 목록, "skill 설치·갱신은 사람이 할 일" 규칙, 명령 목록(`preview --background`, `check`, `snapshot --at`, `render`, `publish` 등) |

- `--skip-skills`라서 skill 설치 단계는 없었다. `node_modules`도 만들지 않는다(의존성 없음).
- `compositions/`, `assets/` 폴더는 init이 만들지 않는다. `hyperframes.json`의 `paths`만 정해 둔다.
- 템플릿의 GSAP는 CDN에서 불러온다. Contract 4번의 "network fetches 금지"와 어떻게 맞는지(렌더 때 로컬로 바꾸는지)는 코드 추적 결과를 아래에 덧붙인다.

## Step 2. 기획: storyline 3개 → 사용자 선택

| 호출 | 필요한 것 | 결과 | 확인 |
|---|---|---|---|
| `references/types/explainer.md` 읽기 | 요청 유형(explainer) | spine은 "구체 예시 하나를 끝까지", 보통 30~90초, 내레이션이 없으면 큰 문장(10단어 이내)이 이끈다 | 문서 읽기 |
| `references/story.md` 읽기 | | 15초 넘는 영상은 storyline 3개(world·device·form이 서로 다른 영화)를 말로만 쓰고, 사람이 있으면 **고를 때까지 멈춘다**. 추천을 첫째로, `STORYLINES.md`에 저장 | 문서 읽기 |
| `references/spec.md`, `sound.md` §1 읽기 | | 선택된 것만 `SPEC.md`로. 15초 넘는 영상은 음악 bed가 기본이고, 음악 출처(HeyGen 로그인·로컬 모델)가 없으면 무음으로 납품 | 문서 읽기 |
| `STORYLINES.md` 작성 | 소스, device·form 표 | A(1.8초 막대가 줄어드는 worked example, 추천), B(요청 한 건의 여행), C(숫자 kinetic type, bold) | agent 작성 |

- 이 단계에서 스크립트 호출은 없다. ppt-master의 Stage 1처럼 사용자 확인 화면이 있는 것이 아니라 **대화로 고른다**.
- 이번 run은 사용자 선택을 기다린다. 선택 결과와 `SPEC.md`는 다음 문서에 적는다.

## 코드 추적 결과

기준 `5979991`(0.9.59). 경로는 clone 루트 기준이다. 스펙 반영: [`cli-entry-init.md`](../../../reports/hyperframes/capabilities/cli-entry-init.md) R-08(실행 확인으로 승격), R-45 보강, R-57(`usage`), R-58(GSAP CDN).

### Q1. `usage --json`은 어디서 읽는가

| 주장 | 근거 | 검증 수준 |
|---|---|---|
| 이 명령은 HyperFrames 계정이 아니라 구동 중인 harness의 구독 사용량을 읽는다 | `packages/cli/src/commands/usage.ts:7`(description "Read remaining harness subscription usage without telemetry"), `:18-19` | 코드 확인 |
| harness 판별은 환경변수다: `CODEX_THREAD_ID`→codex, `GROK_AGENT=1`→grok, `CLAUDECODE`→claude-code, 그 밖은 unknown. `--harness`로 덮을 수 있다 | `usage.ts:10-14`, `26-31` | 코드 확인 |
| 이번 출력이 `claude-code`였던 것은 `CLAUDECODE`가 설정돼 있었기 때문일 것이다 | 출력은 `00-usage.out`. `CLAUDECODE`를 Claude Code가 설정한다는 것은 이 repo 밖 사실이다 | 추론 |
| `ANTHROPIC_API_KEY`·`ANTHROPIC_AUTH_TOKEN`·`ANTHROPIC_BASE_URL`·`CLAUDE_CODE_CUSTOM_OAUTH_URL`·`USE_LOCAL_OAUTH`·`USE_STAGING_OAUTH` 중 하나라도 있으면 아무것도 읽지 않고 `unsupported_auth`다 | `packages/cli/src/utils/harnessUsage.ts:59-70` | 코드 확인 |
| 읽는 자격 증명: macOS는 `/usr/bin/security find-generic-password -s "Claude Code-credentials" [-a <사용자명>] -w`(Keychain, `CLAUDE_CONFIG_DIR`가 있으면 서비스명에 경로 해시 8자 추가, 2초 제한), 그 다음 `<CLAUDE_CONFIG_DIR 또는 ~/.claude>/.credentials.json`. 여기서 `claudeAiOauth.accessToken`, `scopes`(`user:profile` 필요), `expiresAt`, `subscriptionType`을 쓴다 | `harnessUsage.ts:89-119`, `176-190` | 코드 확인 |
| 호출하는 곳은 `GET https://api.anthropic.com/api/oauth/usage` 하나다. 헤더 `Authorization: Bearer <OAuth accessToken>`, `anthropic-beta: oauth-2025-04-20`, 5초 제한, 리디렉션 거부. 응답의 `five_hour`→session, `seven_day`→weekly, `utilization`→usedPercent, `remainingPercent=100-utilization`. `planTier`는 서버 응답이 아니라 자격 증명의 `subscriptionType`이다(출력의 `"team"`) | `harnessUsage.ts:245-285`, `packages/cli/src/utils/usageBudget.ts:47-63` | 코드 확인. 응답 필드의 의미는 Anthropic 비공개 API라 클라이언트의 가정이다(`미확인`) |
| HyperFrames나 제3자 서버로 내보내는 것은 없다. 전송은 위 요청 하나(자격 증명은 Anthropic으로만 간다)다. telemetry(`trackCommand`)와 업데이트 확인도 `usage`는 제외한다 | `harnessUsage.ts`의 `fetch`는 `requestProvider`(`:274-285`) 한 곳. `packages/cli/src/cli.ts:281-316` | 코드 확인. 전역 `fetch`를 감싸는 코드는 검색하지 않았다 |
| 이 run에서 Keychain 후보와 파일 후보 중 어느 쪽에서 토큰이 나왔는지, macOS가 Keychain 접근 확인 창을 띄웠는지는 기록하지 않았다 | | 미확인 |
| 명령은 skill 문서가 부른다: "at the start of a new video, `npx hyperframes usage --json` reports the person's remaining plan usage" | `skills/hyperframes/SKILL.md:12` | 코드 확인(문서 문장) |

### Q2. `init`이 파일을 만드는 곳

| 주장 | 근거 | 검증 수준 |
|---|---|---|
| `index.html`은 `scaffoldProject`가 번들 템플릿 `templates/blank/`을 `copyDirSync`로 복사한 것이다(`--video/--audio`가 없으면 `blank`). 미디어 자리표시자·캔버스 크기 치환이 있지만 이 run에서는 해당 없음 | `packages/cli/src/commands/init.ts:668-684`, 템플릿 id 결정 `:69-74`, `packages/cli/src/templates/blank/index.html` | 코드 확인 |
| `meta.json`은 `{id, name, createdAt}`(`new Date().toISOString()`). `id`·`name`은 입력한 폴더 이름 | `init.ts:686-698` | 코드 확인 |
| `hyperframes.json`은 파일이 없을 때만 `DEFAULT_PROJECT_CONFIG`로 쓴다(registry URL, `paths`, `media.autoProxy: true`) | `init.ts:700-715`, `packages/cli/src/utils/projectConfig.ts:86-97`, `208-213` | 코드 확인 |
| `package.json`은 없을 때만 `{name, private, type: "module", scripts}`. scripts 4개는 `npx --yes hyperframes@<VERSION> <preview\|check\|render\|publish>`이고 `VERSION`은 실행 중인 CLI 버전(0.9.59). 개발 빌드(`0.0.0-dev`)는 버전을 붙이지 않는다 | `init.ts:358-404`(`getHyperframesPackageSpecifier`, `hyperframesScript`) | 코드 확인 |
| `AGENTS.md`, `CLAUDE.md`는 `templates/_shared/`의 파일을 항상 덮어쓰며 복사한 것이다 | `init.ts:717-728`, `packages/cli/src/templates/_shared/` | 코드 확인 |
| `--skill=hyperframes`는 `scaffoldProject`의 `authoringSkill` 인자로 들어가 slug 정규식(`^[a-z0-9][a-z0-9-]{0,63}$`)을 통과하면 `hyperframes.json`에 `"authoringSkill": "hyperframes"`를 더할 뿐이다. 스킬 설치와는 무관하다. 설치를 건너뛴 것은 `--skip-skills`다 | `init.ts:848-854`, `1010`, `702-713`, `packages/cli/src/telemetry/skill.ts:11-22`, 설치 단계 `init.ts:732-768`, `880` | 코드 확인 |
| `authoringSkill`은 이후 `render`의 telemetry 귀속용이라고 주석이 말한다. 읽는 쪽 코드는 열지 않았다 | `projectConfig.ts:63-70` | 추론 |
| `compositions/`와 `assets/`는 `init`이 만들지 않는다. `hyperframes.json`의 `paths`는 이후 `add`가 파일을 놓을 목표 경로일 뿐이다 | `init.ts`가 만드는 것은 `mkdirSync(destDir)`와 위 파일들뿐이다. `rmSync` 등 폴더 생성 검색은 하지 않았고 `registry/installer.ts`가 `add` 때 폴더를 만드는지는 열지 않았다 | 코드 확인(`init.ts` 범위), 폴더 부재는 실행 확인(`01-tree-after-init.txt`) |

### Q3. 템플릿의 jsDelivr GSAP 태그

| 주장 | 근거 | 검증 수준 |
|---|---|---|
| `init`은 태그를 건드리지 않고 그대로 복사한다 (`index.html`에 `https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js`) | `templates/blank/index.html:6`, `init.ts:675-684` | 코드 확인 |
| `render`는 렌더 직전에 외부 `<script src="http(s)://...">`를 내용이 든 인라인 `<script>`로 바꾼다(`inlineExternalScripts`, 주석 "so rendering works without network access"). 조립 파이프라인 끝에서 부른다 | `packages/producer/src/services/htmlCompiler.ts:1398-1470`, 호출 `:2300-2304` | 코드 확인 |
| 인라인 내용은 우선 번들된 GSAP이다: `render`가 `resolveGsapVendorDir()`로 찾은 폴더를 `HYPERFRAMES_GSAP_VENDOR_DIR`에 넣고, `bundledScript(url)`이 기본 CDN의 `gsap.min.js` URL과 같고 `integrity`가 맞을 때 그 파일을 쓴다. 번들이 없거나 URL이 다르면 `fetchPublicHttpsBytes`로 내려받는다(실패하면 경고만 쓰고 CDN 태그를 남긴다) | `packages/cli/src/commands/render.ts:1150-1153`, `packages/producer/src/services/bundledScripts.ts:9-14`, `packages/cli/src/server/gsapVendor.ts:26-42`, `htmlCompiler.ts:1386-1440` | 코드 확인 |
| 배포 패키지 0.9.59에 번들 GSAP이 들어 있다: `dist/vendor/npm/gsap@3.15.0/dist/{gsap,CustomEase,MotionPathPlugin}.min.js` | `packages/cli/scripts/build-copy.mjs:74-100`. 이 Mac의 `npx` 캐시 `hyperframes@0.9.59`에 파일 3개가 있다 | 실행 확인(파일 존재) |
| 따라서 skill의 "network fetches 금지"는 CLI가 작성자 태그를 렌더 때 로컬 파일 내용으로 바꿔 주기 때문에 GSAP에 한해 지켜진다. 이 run에서 실제로 렌더해 인라인된 HTML을 확인하지는 않았다 | | 추론 (렌더 실행은 이 문서 범위 밖, `미확인`) |
| `preview`는 작성자의 `<script src>`를 다시 쓰지 않는다. `<head>`에 GSAP 로드 실패 시 CDN에서 재시도하는 fallback 스크립트를 넣고, Studio가 직접 넣는 GSAP·MotionPathPlugin 태그만 번들이 있으면 `/api/vendor/npm`으로, 없으면 jsDelivr로 가리킨다. 그래서 템플릿 그대로의 preview는 브라우저가 jsDelivr에서 GSAP를 받는 것으로 보인다 | `packages/studio-server/src/routes/preview.ts:205-215`, `309-345`, `482-496`, `packages/cli/src/server/studioServer.ts:198`, `1017-1033` | 코드 확인(재작성 코드 없음, 검색은 `preview.ts` 중심), 브라우저 동작은 추론 |
| `core`의 `gsapCdnDist`는 URL을 만드는 함수일 뿐 캐시·인라인은 하지 않는다. `HYPERFRAMES_GSAP_BASE_URL`로 미러를 바꿀 수 있다 | `packages/core/src/gsapCdn.ts:1-48`, `htmlCompiler.ts:1376-1384` | 코드 확인 |
| `engine`은 CDN 스크립트 로드 실패를 분류만 한다(재작성·캐시 없음) | `packages/engine/src/services/frameCapture.ts:2957-2985` | 코드 확인 |
