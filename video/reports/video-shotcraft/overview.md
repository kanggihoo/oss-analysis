---
sha: "28c4648da7ad101cfdce7dd0576d646dca8dc439"
created: 2026-12-01
updated: 2026-12-01
summary: "프론트엔드 프로젝트·웹페이지를 Remotion으로 시네마틱 제품 홍보 영상으로 만드는 agent skill. 샷 레시피 카드 124장, demo 구현, Ink Press 템플릿, Freesound SFX, 편집 워크벤치를 묶음"
tags: [video-generation, remotion, agent-skill, motion-design, product-promo, shot-library, sound-design]
---

# video-shotcraft Analysis Overview

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/Vincentwei1021/video-shotcraft`
- **작업트리 상태**: Clean (`video/artifacts/video-shotcraft/repo-metadata.txt`). 기준 커밋 `28c4648` (main, 2026-11-29). 추적 파일 1,228개. 로컬 clone은 `video/repos/video-shotcraft`(Git 추적 제외).
- **분석 목적**: **미정**. [video/GUIDE.md](../../GUIDE.md)의 "영상을 만드는 쪽" 비교 대상이다. 같은 축의 `hyperframes`(HTML 렌더링)와 렌더 엔진이 다르고(이쪽은 Remotion), 레포 안의 README 애니메이션은 HyperFrames로 만들었다(`videos/readme-workflow/hyperframes.json`, 코드 확인). 목적이 없어서 feature map은 "구조 이해용 중간 세밀도"로 썼다.
- **라이선스**: Apache-2.0 — `LICENSE`(파일 확인, 하위 LICENSE 파일 없음). `.claude-plugin/plugin.json` `license`도 Apache-2.0. 별도 고지: BGM 5곡은 `assets/audio/ATTRIBUTION.md`, 샷 카드 출처는 `references/shots/ATTRIBUTION.md`(둘 다 본문 미열람). 렌더 엔진 Remotion은 자체 라이선스(회사 규모에 따라 유료)라고 `SKILL.md` "交付收尾"이 적는다(문서 근거).
- **분석 대상 제품**: 레포 자체가 agent skill 하나(`SKILL.md`, name `video-shotcraft`)다. 배포 메타는 Claude Code plugin(`.claude-plugin/plugin.json` `skills: "./"`)과 Codex UI 메타(`agents/openai.yaml`). 안에 든 별도 실행 단위: 렌더 가능한 Remotion 템플릿 프로젝트(`template/package.json` `promo-template`), 편집 워크벤치(`workbench/package.json` `shotcraft-workbench`, Vite+Remotion Player), 루트 vitest(`package.json` `video-shotcraft-tests`), README 애니메이션 HyperFrames 프로젝트(`videos/readme-workflow/package.json`), Python 스크립트(`assets/scripts/sfx-source.py`, `jianying-export/*.py`, `publish/upload_post.py`), 정적 갤러리(`gallery/`, GitHub Pages).
- **스펙 범위**: feature map만(2026-12-01 요청). 범위 승인·구조도(archify)는 하지 않았다.

---

## 2. 프로젝트 개요

agent(Claude Code·Codex)가 사용자의 **프론트엔드 프로젝트나 웹페이지를 받아 Remotion 코드로 제품 홍보 영상을 만들도록** 이끄는 skill이다. 코드보다 문서 비중이 크다: `SKILL.md`가 작업 모드를 고르게 하고, `references/`의 절차 문서(8단계 파이프라인, 공동 창작 확인 절차, 비트 싱크, 사운드, 최종 검수)와 **샷 레시피 카드 124장**(`references/shots/<분류>/<카드>.md`, 10분류)이 agent가 따를 규칙이다. 각 카드는 `demos/`의 조율된 Remotion TSX 구현(현행 152파일)을 "参考实现"으로 가리키고, agent는 카드 이름만 보고 새로 쓰지 말고 이 demo 코드를 복사·적응하라고 지시받는다(`SKILL.md` 核心理念 6, 문서 근거).

코드로 된 부분은 그 주변 도구다: 실제 페이지 캡처 스크립트, 재사용 컴포넌트(`assets/lib/`), 완성된 36.2초 템플릿 영상(Ink Press), Freesound SFX 검색·다운로드 CLI, 완성 영상을 다중 트랙으로 분해해 다시 편집·내보내는 웹 워크벤치, 剪映(CapCut 중국판) 초안 내보내기, Upload-Post API 소셜 발행.

**사용 흐름**(`SKILL.md` "调用时先判断任务范围", 문서 근거): 요청 판별 → (a) 기존 영상의 SFX만 다루면 `sound-design.md`+`sfx-sourcing.md`로 바로 감 / (b) 홍보 영상 전체면 세 모드 중 하나 — ① Ink Press 템플릿 교체(`template/TEMPLATE.md`), ② 자율 창작(`references/pipeline.md` 단계 0~7을 확인 없이 연속 진행), ③ 공동 창작(`references/guided-free-creation.md`로 단계 0~3을 사용자 확인 후 pipeline 단계 4부터) / (c) 단일 샷이면 카드 + demo로 바로. 모드 미정이면 읽기 전용 제품 점검 후 추천 모드를 묻고 멈춘다. 완성 후에는 워크벤치를 자동으로 열고, 작성자 언급·쇼케이스 투고·剪映 내보내기를 한 번씩 안내한다.

### Feature map

기준: `git ls-files` 전체 이름, `SKILL.md` 전문, `README.md` 절 제목, 매니페스트 4개(`package.json` 루트·`template/`·`workbench/`·`videos/readme-workflow/`), Python CLI의 `add_parser`/`add_argument` 목록, workbench `src/` export 목록과 `vite.config.ts` 미들웨어를 대조했다. 절차 문서는 제목(목차)까지만 읽었고 본문 규칙은 대부분 **미확인**이다.

| # | 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|---|
| 1 | skill 진입·모드 라우팅 | 요청 → SFX 전용 / 템플릿 / 자율 창작 / 공동 창작 / 단일 샷 중 하나로 분기, 모드 미정이면 읽기 전용 제품 점검 후 질문하고 멈춤. 예외 2개(Ink Press 지명, 카드 지명). 완성 후 안내 3건 | `SKILL.md` 전체("何时读哪个文件" 표), `.claude-plugin/plugin.json`, `agents/openai.yaml` | 없음 | 핵심 | `capabilities/skill-routing.md` · 미작성 | 문서 전문 읽음 코드 확인(문서가 곧 구현) |
| 2 | 자율 창작 파이프라인(단계 0~7) | 제품 이해·실행 제약 → 비주얼 방향·styleframe → 기능→샷 매핑 → 분镜·제작 승인 → 최종 소재 캡처 → 샷별 구현(`npx remotion still` 자체 검수) → 사운드 → 독립 종검. 중간 확인 없이 연속 | `references/pipeline.md`(382행), `references/sequences/promo-energy-arc.md`, `references/aesthetic-rules.md` | 1 | 핵심 | `capabilities/autonomous-pipeline.md` · 미작성 | 목차 코드 확인 / 단계 규칙 미확인 |
| 3 | 공동 창작 확인 절차 | 제품 브리프 → 요구→실행 결정표 → 비주얼 방향 → 기능→샷 매핑 → Gallery 이름 해석 → 분镜 확인, 매 턴 질문 1~3개. 승인 뒤 2의 단계 4로 넘김 | `references/guided-free-creation.md`(199행) | 2 | 핵심 | `capabilities/guided-creation.md` · 미작성 | 목차 코드 확인 / 규칙 미확인 |
| 4 | 샷 레시피 카드 라이브러리 | 카드 124장(frontmatter: `name`·一句话·适用·时长·能量, 본문: 意图·动效核心·参考实现·已知坑). 분镜 단계에서 frontmatter로 고르고 구현 때 전문을 읽음. `gallery/api/library.json`이 이름·style-key 색인 | `references/shots/<분류>/*.md`, `gallery/api/library.json`(cards 124 / styles 150), `gallery/sync-from-cards.py` `parse_card`·`main` | 없음 | 핵심 | `capabilities/shot-card-library.md` · 미작성 | 카드 1장·색인 구조 코드 확인 / 나머지 추론 |
| 5 | demo 구현 패밀리 | 카드별 자족형 Remotion 컴포넌트(`export const <Stem>` + `<STEM>_DURATION`, 30fps 1920×1080, 결정적 렌더). 공용 `_fixtures/`(Look·Polish·Brand·Motion·PageCam2D·Fixtures), `_textures/`. `_legacy/`는 내린 66개 샷의 동결 보관 | `demos/README.md`, `demos/<분류>/<카드>/*.tsx`, `demos/_fixtures/Look.tsx`, `assets/scripts/smoke-render-demos.py` | 4 | 핵심 | `capabilities/demo-implementations.md` · 미작성 | 디렉터리·export 규약 코드 확인(README·gen-index) / 개별 demo 미열람 |
| 6 | 재사용 컴포넌트·결정적 helper | 새 프로젝트에 **복사해서** 쓰는 부품: `PageCam`(2.5D 페이지 카메라), `ClipCard`, `DigitRoll`, `FlashCut`, `Caption`, `FlatPanel`(three.js), `VerticalTicker`, helper `mulberry32`·`velocityAt`·`lagged`·`dampedSettle`·`handheld`·`Rig` | `assets/lib/*.tsx`, `assets/lib/helpers/*.ts`, 테스트 `assets/lib/helpers/__tests__/helpers.test.ts`(루트 `npm test`) | 없음 | 핵심 | `capabilities/shared-components.md` · 미작성 | export 목록 코드 확인 / 내부 미확인 |
| 7 | 실제 페이지 캡처 | 로컬로 띄운 제품 → 라우트별 전체 페이지 2x 스크린샷 + 요소별 투명 PNG + `layout.json` bbox. 가짜 데이터 주입이 전제 | `assets/scripts/capture-template.mjs` `CONFIG`(puppeteer), pipeline 단계 4 | 없음 | 핵심 | `capabilities/page-capture.md` · 미작성 | 머리 주석·CONFIG 코드 확인 / 본문 미확인 |
| 8 | Ink Press 템플릿과 테마 | 완성 36.2초(1085f) 홍보 영상 프로젝트. 샷 10개 타임라인(`AIFL_SHOTS`), 타이틀 카드·자막·플래시컷·SFX 표, 컴포지션 `AiflPromo`. 테마 9종(`palettes.json` 단일 원천, `foreignObject` SVG로 UI 재채색)과 제품 교체 가이드 | `template/src/Root.tsx` `Root`, `template/src/aifl/Main.tsx` `AIFL_SHOTS`·`AIFL_TOTAL`·`CAPTIONS`·`SFX`, `template/src/themes/visual-theme.tsx` `resolveTheme`, `template/TEMPLATE.md`, `template/THEMES.md` | 6, 7 | 핵심 | `capabilities/ink-press-template.md` · 미작성 | 진입·타임라인 상수 코드 확인 / 장면 내부 미확인 |
| 9 | BGM 비트 싱크 | 사용자가 고른 BGM → librosa 비트 격자 최소제곱 피팅(BPM·위상), kick/snare/hihat 3분류, 격자 검수 → 타임라인을 박자 번호 `beatF(n)`로 작성 → 렌더 후 음트랙 재측정(오차 ≤3f). 스크립트 없이 문서 안 코드 조각 | `references/music-beat-sync.md`(257행) | 2 | 핵심 | `capabilities/music-beat-sync.md` · 미작성 | 목차·코드 주석 코드 확인 / 수치 문서 근거 |
| 10 | 사운드 디자인·Freesound SFX | 화면 동작을 소리 요구로 적기 → Freesound 공개 페이지 검색(JSON 후보) → ID 다운로드(라이선스 재확인, 기본 CC0, 매니페스트·크레딧·해시) → 디코딩 측정(10ms RMS). BGM 5곡 후보 | `assets/scripts/sfx-source.py` `main`(서브커맨드 `search`·`get`·`analyze`), `search`·`get`·`download_one`·`check_license`·`analyze`, `references/sound-design.md`, `references/sfx-sourcing.md`, `assets/audio/bgm/` | 없음 | 핵심 | `capabilities/sfx-sourcing.md` · 미작성 | CLI 표면 코드 확인 / 파싱·라이선스 규칙 추론 |
| 11 | 독립 최종 검수 | 완성 영상·키프레임·브리프·결정표·분镜·카드·demo TSX를 깨끗한 컨텍스트의 subagent에 넘겨 P·F·V·S·B·D·A·Q 8축으로 프레임 번호 증거 보고 | `references/final-review.md`(121행), `references/aesthetic-rules.md`(193행) | 2 | 핵심 | `capabilities/final-review.md` · 미작성 | 목차 코드 확인 / 항목 내용 미확인 |
| 12 | 워크벤치 열기·연결·색인 생성 | `open.mjs <영상 프로젝트>` → 프로젝트 `src/`·`public/`을 심볼릭 링크 → `gen-index.mjs`로 demo·legacy 정적 색인 생성 → Vite dev server(5198) 기동·pid 관리 → 브라우저 열고 자동 가져오기 | `workbench/scripts/open.mjs`, `link.mjs` `linkDir`, `gen-index.mjs`, `public-assets.mjs` `syncProjectPublic` | 13 | 핵심 | `capabilities/workbench-launch.md` · 미작성 | 호출 순서 코드 확인 / 세부 분기 추론 |
| 13 | 워크벤치 편집기 | 다중 트랙 타임라인(이동·트림·분할·복제·스냅), 소재 라이브러리 4탭(성편 단위·demo 150·SFX·배경), schema 기반 속성 패널, 테마 패널, Remotion Player 미리보기, localStorage 자동 저장(800ms)·undo/redo, en/zh/ru | `workbench/src/store.ts` `useStore`, `cards/registry.ts` `CARDS`, `cards/types.ts` `CardDef`·`PropField`, `projectImport.ts` `buildProjectFromManifest`, `timeline/Timeline.tsx`, `panels/Inspector.tsx`, `preview/PreviewPanel.tsx`, `i18n.ts` | 6, 8 | 핵심 | `capabilities/workbench-editor.md` · 미작성 | export 목록 코드 확인 / UI 동작은 README 근거 |
| 14 | 워크벤치 영상 내보내기 | 편집 JSON → `POST /api/export` → dev server가 `@remotion/cli`로 `src/remotion/index.ts` 렌더 → `GET /api/export/:id` 진행 폴링, `/reveal`로 Finder 표시. `npm run parity`로 원본과 프레임 일치 확인 | `workbench/vite.config.ts` `/api/export` 미들웨어, `workbench/src/App.tsx` 내보내기 핸들러, `src/remotion/Root.tsx`·`zodFromCard.ts`, `scripts/parity.mjs` | 13 | 핵심 | `capabilities/workbench-export.md` · 미작성 | 엔드포인트 코드 확인 / 렌더 인자 미확인 |
| 15 | 剪映 초안 내보내기 | 완성 프로젝트 → 배경 plate 렌더 + 타임라인 추출 → pyJianYingDraft로 트랙 구성(SFX 겹침은 탐욕 분배, 이중 언어 자막 2트랙) → 剪映 초안 라이브러리에 설치. Mac 실측, Windows 미검증 | `references/jianying-export.md`, `jianying-export/mac_draft.py` `macify`·`install`·`uninstall`, `windows_draft.py` `install`, `aifl_promo.py` `build`(템플릿 전용 예), `smoke_test.py` | 8 | 핵심 | `capabilities/jianying-export.md` · 미작성 | 함수 목록 코드 확인 / 내부 추론 |
| 16 | 소셜 플랫폼 발행 | 사용자가 요청할 때만: mp4 + 문구 → Upload-Post API로 TikTok·Instagram·YouTube·LinkedIn·X 등에 업로드(예약·AI 생성 표시·플랫폼별 옵션). dry-run 먼저, 실패·unknown이면 재실행 금지하고 `--status`로만 조회 | `publish/upload_post.py` `build_parser`·`submit_upload`·`wait_for_result`·`probe_submission`, `references/publish-upload-post.md`, 환경변수 `UPLOAD_POST_API_KEY`·`UPLOAD_POST_USER` | 없음 | 핵심 | `capabilities/social-publish.md` · 미작성 | CLI 표면 코드 확인 / 재시도 규칙 문서 근거 |
| 17 | 갤러리 사이트·쇼케이스 투고 | 카드·샘플 영상 정적 사이트(검색·다중 선택·카드 이름 복사, SEO), 사용자 투고 issue → 영상 정규화·release 자산 저장·Pages 재배포 | `gallery/index.html`·`library.html`·`app.js`, `build-seo.py`, `fetch-media.sh`, `.github/scripts/showcase-publish.py`, `.github/workflows/showcase-publish.yml`·`deploy-pages.yml` | 4 | 부속 | — | 파일 이름·머리 docstring만 / 미확인 |
| 18 | 저장소 유지 도구 | demo 리디자인 비교 페이지·결정 기록(`shot-polish/`: `sheet.py`, `build-compare.py`, `decisions.json`, notes 216·final-notes 150), README 애니메이션 HyperFrames 프로젝트(`videos/readme-workflow/`), README 커버 빌드 | `shot-polish/BRIEF.md`, `shot-polish/sheet.py`, `videos/readme-workflow/README.md`, `assets/scripts/build-readme-cover.mjs` | — | 부속 | — | 문서 머리만 / 미확인 |

**공유 계약** (여러 기능이 같이 쓰는 데이터·형식)

| 계약 | 쓰는 기능 | 진입점·처음 읽을 코드 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|
| 워크벤치 매니페스트(`src/workbench.ts` `WORKBENCH`) | 8, 12, 13, 14, 15 | `workbench/src/cards/manifest.ts` `WorkbenchManifest`·`UNIT_KINDS`(shot·transition·caption·overlay), `template/src/workbench.ts`(예시: `AIFL_SHOTS` 등 Main.tsx 표를 그대로 import해 이중 기록 없음), `references/workbench.md` §2~3, `workbench/proj-stub/workbench.ts` | `capabilities/workbench-manifest.md` · 미작성 | 타입·예시 코드 확인 |
| 카드 정의 `CardDef`·`PropField` schema | 5, 8, 13, 14 | `workbench/src/cards/types.ts` `CardDef`·`PropField`·`CARD_FPS`(30), `workbench/src/remotion/zodFromCard.ts` | (위 매니페스트 스펙에 포함 제안) | 타입 이름 코드 확인 / 필드 미확인 |
| 카드 이름 ↔ style-key ↔ demo 경로 | 3, 4, 5, 13, 17 | `gallery/api/library.json` `cards[].name`·`styles[].key`·`source`, 카드 본문 "参考实现", `workbench/scripts/gen-index.mjs`(demo stem 중복 검사·`*_DURATION` 추출) | (4 스펙에 포함 제안) | 구조 코드 확인 |
| 결정적 렌더 규칙 | 5, 6, 8 | `assets/lib/helpers/rand.ts` `mulberry32`, `SKILL.md` 核心理念 9(`Date.now()`·`Math.random()` 금지) | (6 스펙에 포함 제안) | helper 코드 확인 / 전수 준수 미확인 |

**대조한 범위와 미탐색 영역**
- 대조: `SKILL.md` "何时读哪个文件" 표의 문서·스크립트가 모두 존재함을 `git ls-files`로 확인했다. README의 "What it does / Install / Use / Shot library / Motion Workbench / What you get / Showcase" 절과 행 1·4·5·8·10·12~17이 대응한다. CLI는 `sfx-source.py`(search·get·analyze), `upload_post.py`(argparse 플래그), workbench `package.json` scripts(dev·build·studio·open·parity·gen·test:*)를 봤다.
- 문서와 구현의 차이: README·`workbench/README.md`는 demo "150개", 현행 `demos/`(`_legacy`·`_fixtures` 제외) TSX는 152개다. 한 카드에 demo 여러 개(style)가 붙는 구조라 숫자 기준이 다를 수 있다(`library.json` stats `styleCount: 150`). 152와 150의 차이는 **미확인**.
- 미탐색: 절차 문서 본문(`references/*.md`), 카드 123장 본문, demo 개별 구현, template 장면 6개(`template/src/aifl/live/Scene*.tsx`), workbench UI 컴포넌트 내부, 번역 README 5개, `.github/` CI(`pr-checks.yml`은 `SKILL.md` 설명상 tsc·vitest·smoke 렌더 실행, 문서 근거). 실행은 하지 않았다(npm install·렌더·Freesound 접속 없음).

---

## 3. 구조 해설

구조도(archify)는 그리지 않았다(요청 범위 밖). 글로만 적는다.

**읽는 순서**
1. `SKILL.md` — 라우팅과 "何时读哪个文件" 표가 레포 전체 지도다.
2. `references/pipeline.md` 목차 → 단계마다 호출되는 문서·스크립트(단계 4 캡처 `capture-template.mjs`, 단계 5 카드+demo+`assets/lib`, 단계 6 `sfx-source.py`, 단계 7 `final-review.md`).
3. 카드 하나(`references/shots/ui-entrance/card-stack.md`) → 그 "参考实现" demo → `demos/_fixtures/`.
4. `template/src/aifl/Main.tsx` `AIFL_SHOTS` → `template/src/workbench.ts` → `workbench/scripts/open.mjs`.

**층별 역할**

| 층 | 맡은 일 | 주고받는 것 | 근거 (`파일:심볼`) | 검증 수준 |
|---|---|---|---|---|
| 규칙층(문서) | agent가 따를 절차·미감 규칙·샷 어휘 | 입력: 사용자 요청·제품 프로젝트 / 출력: agent가 쓰는 사용자 쪽 Remotion 프로젝트 | `SKILL.md`, `references/*.md`, `references/shots/**` | 코드 확인(존재·목차) |
| 구현 참조층 | 조율된 동작 원본. 사용자 프로젝트에 복사됨(import 아님) | demo TSX·컴포넌트 → 사용자 `src/` | `demos/**`, `assets/lib/**`, `SKILL.md` "资产使用方式" | 코드 확인(export) / 복사 규칙은 문서 근거 |
| 완성 예시층 | 그대로 렌더 가능한 기준 영상과 워크벤치 연결 예시 | `npx remotion render src/index.ts AiflPromo` → mp4 | `template/src/Root.tsx` `Root`, `template/src/workbench.ts` | 코드 확인 |
| 소재 도구층 | 페이지 캡처, SFX 수집·측정 | 로컬 dev server·Freesound → `public/textures`·`public/audio/sfx`·매니페스트 | `capture-template.mjs` `CONFIG`, `sfx-source.py` `main` | 코드 확인(입구) |
| 후반 편집층 | 완성 영상 분해·재편집·재렌더 | 사용자 프로젝트 `src/workbench.ts` → 다중 트랙 JSON → `/api/export` → mp4 | `open.mjs`, `projectImport.ts` `buildProjectFromManifest`, `vite.config.ts` `/api/export` | 코드 확인(입구·엔드포인트) |
| 배포·출구층 | 剪映 초안, 소셜 발행 | mp4·타임라인 → 剪映 초안 폴더 / Upload-Post API | `mac_draft.py` `install`, `upload_post.py` `submit_upload` | 코드 확인(함수 존재) |

**미확인 영역**
- 워크벤치가 사용자 프로젝트의 장면 컴포넌트를 어떻게 번들에 넣는지(`vite.config.ts` preserveSymlinks 주석만 봄, 추론: 심볼릭 링크 `proj` 경로 import).
- `hyperframes`와의 비교: 렌더 방식(Remotion React vs HTML+GSAP), 샷 라이브러리 형식 차이는 아직 대조하지 않았다.

---

## 4. 질문 (Questions)

- [Q1: 입력 영상을 어떻게 분석하나](./questions/q1-video-input-analysis.md) - *입력 영상 분석 코드는 없음. 참고 영상이 있을 때만 agent가 ffmpeg로 약 100프레임 contact sheet를 보고 동작을 분해*

---

## 5. 다음 작업 및 연계 링크

- **다음 세션 계획**: [next.md](./next.md)
- **기능 스펙**: 2절 feature map의 "스펙·상태" 칸
