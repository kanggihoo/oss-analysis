---
sha: "5979991d5f0af542fbb02ba906bdba4de52b2b64"
created: 2026-11-19
updated: 2026-11-19
sources:
  - packages/studio/package.json
  - packages/studio/src/main.tsx
  - packages/studio/src/hooks/
  - packages/studio/src/components/editor/
  - packages/studio/src/utils/sdkEditTransaction.ts
  - packages/studio/src/webmcp/useStudioAgentTools.ts
  - packages/studio-server/src/routes/files.ts
  - packages/studio-server/src/routes/history.ts
  - packages/studio-server/src/helpers/sourceMutation.ts
  - packages/studio-server/src/history/projectHistory.ts
  - packages/parsers/src/gsapParserAcorn.ts
  - packages/parsers/src/gsapInline.ts
  - packages/parsers/src/gsapWriterAcorn.ts
  - packages/core/src/editing/affordances.ts
  - packages/sdk/src/engine/serialize.ts
  - packages/cli/src/commands/preview.ts
  - packages/cli/src/commands/history.ts
  - packages/cli/src/commands/catch-up.ts
  - packages/cli/src/server/studioServer.ts
  - docs/studio/index.mdx
  - docs/studio/canvas.mdx
  - docs/studio/timeline.mdx
  - video/artifacts/hyperframes/trace/snapshots/project/
---

# Q2. `npx hyperframes preview`의 브라우저 편집기에서 사람은 정확히 무엇을 편집할 수 있나

- **상위 개요**: [overview.md](../overview.md) (feature map 행 9 Studio·preview, 행 10 편집 엔진·인스펙터)
- **방법**: 코드만 읽었다. Studio·`hyperframes preview`를 실행하지 않았고, 설치·빌드도 하지 않았다. 아래 경로는 모두 `video/repos/hyperframes`(기준 SHA `5979991`, v0.9.59) 기준이다. `docs/studio/*.mdx`는 후보로 읽고 코드와 맞춰 봤다.
- **선행**: Q1은 이 질문과 겹치지 않는다. 우리 예제 프로젝트는 [snapshots/project/](../../../artifacts/hyperframes/trace/snapshots/project/)(`index.html` + `compositions/*.html` 6개)다.
- **용어**: *composition 파일* = 프로젝트의 `.html` 하나. *tween* = GSAP `tl.to/from/fromTo/set` 호출 하나. *provenance* = 파서가 tween마다 붙이는 출처 표지(`literal`·`helper`·`loop`·`runtime-dynamic`, [gsapSerialize.ts:15](../../../repos/hyperframes/packages/parsers/src/gsapSerialize.ts)). *SDK 경로* = 브라우저 안에서 `@hyperframes/sdk`의 `Composition` 세션이 문서를 바꾸고 직렬화해 저장하는 경로. *REST 경로* = studio-server의 `file-mutations`·`gsap-mutations` 라우트가 파일을 바꾸는 경로.

## 결론

1. 이 편집기는 **프로젝트의 HTML 파일을 직접 고치는 도구**다. 캔버스·Design 패널·타임라인에서 한 편집은 결국 (a) 요소의 inline `style`·`data-*`·텍스트 patch, (b) `<script>` 안 GSAP tween 호출 문장의 부분 수정·추가·삭제, (c) 파일 단위 PUT 중 하나로 디스크에 쓰인다. 별도의 프로젝트 모델 파일은 없다. (`코드 확인`: [sourceMutation.ts:246](../../../repos/hyperframes/packages/studio-server/src/helpers/sourceMutation.ts), [files.ts:1798](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts), [files.ts:2939](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts))
2. 사람이 할 수 있는 것: 요소 선택·이동·크기·회전·crop·텍스트·스타일, 클립 이동·trim·split·삭제·트랙 변경, **정적으로 읽히는 tween**의 속성·시간·ease·keyframe, 오디오 `data-*`(volume·fade·automation·FX), 변수 선언·바인딩, 원본 코드(CodeMirror), 파일 생성·이름 변경·삭제·업로드, 렌더 큐(mp4·webm·mov·gif). (`코드 확인`, 근거는 1절 표)
3. 사람이 **할 수 없는 것**: 값이 코드에서 계산되는 tween(`runtime-dynamic`), 파서가 펼치지 못하는 helper·loop가 만든 tween, 대상 selector를 정적으로 못 푸는 tween, `onUpdate`·`onComplete` 같은 callback 로직. 이런 tween을 건드리면 편집은 쓰기 전에 거부되고 "Edit it in the Code tab" 류 안내가 뜬다. (`코드 확인`: [gsapEditOutcome.ts:72](../../../repos/hyperframes/packages/studio/src/hooks/gsapEditOutcome.ts), [ComputedTweenNotice.tsx:20](../../../repos/hyperframes/packages/studio/src/components/editor/ComputedTweenNotice.tsx))
4. 쓰기 방식: GSAP script 편집은 **편집한 구간만 byte 단위로 끼워 넣고**(magic-string) 나머지 script는 그대로 둔다. 반면 요소 patch·SDK 직렬화는 문서를 파싱했다가 **파일 전체를 다시 직렬화**하고, 그때 `data-hf-id`가 모든 요소에 심긴다. (`코드 확인`: [gsapWriterAcorn.ts:1](../../../repos/hyperframes/packages/parsers/src/gsapWriterAcorn.ts), [sourceMutation.ts:389](../../../repos/hyperframes/packages/studio-server/src/helpers/sourceMutation.ts), [serialize.ts:65](../../../repos/hyperframes/packages/sdk/src/engine/serialize.ts))
5. 되돌리기: Cmd+Z는 studio-server의 **project history**(`~/.cache/hyperframes/history`의 blob 저장소)를 쓰고, 이것은 `hyperframes history --since mine`이 읽는 것과 **같은 저장소**다. Studio 편집은 `who = "You"`(person)로 기록된다. (`코드 확인`: [usePersistentEditHistory.ts:247](../../../repos/hyperframes/packages/studio/src/hooks/usePersistentEditHistory.ts), [projectHistory.ts:77](../../../repos/hyperframes/packages/studio-server/src/history/projectHistory.ts), [history.ts:144](../../../repos/hyperframes/packages/cli/src/commands/history.ts))
6. 에이전트 인계("Describe a change to the agent")는 **클립보드에 prompt 문자열을 복사**할 뿐이다. 네트워크 호출도 파일 쓰기도 없다. docs가 말하는 ⌘K 단축키의 handler는 코드에서 찾지 못했다(라벨만 있다). `hyperframes catch-up`은 이 브라우저 편집기가 아니라 **desktop app**의 turn 기록을 읽는다. (`코드 확인`: [useAskAgentModal.ts:96](../../../repos/hyperframes/packages/studio/src/hooks/useAskAgentModal.ts); ⌘K 부재는 7절 범위의 `코드 확인`, [catch-up.ts](../../../repos/hyperframes/packages/cli/src/commands/catch-up.ts))
7. 우리 프로젝트: 장면 6개의 **리터럴 tween**(대부분의 `tl.fromTo("#id", …)`)은 편집 가능, `fixes.html`의 `titleSwap`·`cut` helper와 `causes.html`의 `steps.forEach` loop가 만든 tween, 그리고 `onUpdate` 카운터는 편집 불가로 보인다(5절, `추론`: 코드 규칙은 `코드 확인`, 우리 파일에 대한 결과는 실행하지 않았으므로 `추론`).

## 0. 스택 확인 (사용자가 확인한 내용, 정정 포함)

| 항목 | 결과 | 근거 | 검증 수준 |
|---|---|---|---|
| React 19, `createRoot` | 맞음. `react`·`react-dom`은 `peerDependencies`에 `"19"` | [package.json:146](../../../repos/hyperframes/packages/studio/package.json), [main.tsx:113](../../../repos/hyperframes/packages/studio/src/main.tsx) | `코드 확인` |
| Vite 6 | 맞음. `vite ^6.4.5`는 devDependency | [package.json:141](../../../repos/hyperframes/packages/studio/package.json) | `코드 확인` |
| Tailwind 4 | 맞음. `tailwindcss ^4.3.3` + `@tailwindcss/vite`, devDependency | [package.json:138](../../../repos/hyperframes/packages/studio/package.json) | `코드 확인` |
| Zustand 5 | 맞지만 **dependency가 아니라 devDependency(`^5.0.0`) + peerDependency(`^4 \|\| ^5`)**다 | [package.json:143](../../../repos/hyperframes/packages/studio/package.json) | `코드 확인` |
| dockview-react 8.3.1 | 맞음(정확히 고정) | [package.json:124](../../../repos/hyperframes/packages/studio/package.json) | `코드 확인` |
| CodeMirror 6 (HTML/CSS/JS/Markdown) | 맞음. `lang-html`·`lang-css`·`lang-javascript`·`lang-markdown`, 편집기는 `SourceEditor.tsx` | [package.json:105](../../../repos/hyperframes/packages/studio/package.json), [SourceEditor.tsx:15](../../../repos/hyperframes/packages/studio/src/components/editor/SourceEditor.tsx) | `코드 확인` |
| `@base-ui/react`, Phosphor, `@tanstack/react-virtual` | 맞음(`1.7.0` 고정, `^2.1.10`, `^3.14.13`) | [package.json:101](../../../repos/hyperframes/packages/studio/package.json), `:120`, `:121` | `코드 확인` |
| `.tsx` 약 574개 | **전체 574개는 맞지만 테스트 포함**이다. 테스트(`*.test.tsx`)를 빼면 292개 | `find packages/studio/src -name '*.tsx'` 와 `grep -v '\.test\.'` | `코드 확인` |
| studio-server는 Hono 4 | 맞음. `hono ^4.13.16` | [studio-server/package.json:229](../../../repos/hyperframes/packages/studio-server/package.json) | `코드 확인` |
| "Vite adapter로 mount, `preview.ts`로 mount" | **절반만 맞다.** 기본 `npx hyperframes preview`는 Vite가 아니라 **미리 빌드된 SPA를 `cli`의 Hono 서버가 서빙**한다(embedded). Vite(`vite.config.ts`)는 local studio 모드(소스 checkout이거나 `HYPERFRAMES_LOCAL_STUDIO=1`)와 dev 모드에서만 쓴다 | [preview.ts:660](../../../repos/hyperframes/packages/cli/src/commands/preview.ts) (`previewLaunchMode`: background → dev → local → embedded), [studioServer.ts:1169](../../../repos/hyperframes/packages/cli/src/server/studioServer.ts), [vite.config.ts:210](../../../repos/hyperframes/packages/studio/vite.config.ts) | `코드 확인` |

## 1. UI가 할 수 있는 편집 작업

각 편집의 저장 경로는 2절에서 묶어 설명한다. 표의 "쓰는 것"이 디스크에 남는 모양이다.

### 1.1 캔버스·DOM 편집

| 작업 | 쓰는 것 | 근거 | 검증 수준 |
|---|---|---|---|
| 선택(미리보기 클릭, Layers 패널) | 쓰기 없음. 선택 가능 여부·편집 가능 범위는 `resolveCapabilities`가 정한다(아래 가드 참고) | [affordances.ts:120](../../../repos/hyperframes/packages/core/src/editing/affordances.ts) | `코드 확인` |
| 이동 (드래그, 화살표 nudge) | 경로 3가지 중 하나. **plain CSS**(GSAP이 그 요소의 position을 쓰지 않을 때: inline 오프셋), **static `tl.set`**(GSAP hold가 position을 쥐고 있을 때), **keyframe**(이미 position tween이 있을 때). 경로는 gesture 시작 시 live `__timelines`를 읽어 한 번 정한다 | [gsapRuntimeKeyframes.ts:457](../../../repos/hyperframes/packages/studio/src/hooks/gsapRuntimeKeyframes.ts), [gsapRuntimeBridge.ts:191](../../../repos/hyperframes/packages/studio/src/hooks/gsapRuntimeBridge.ts), [useGsapAwareEditing.ts:153](../../../repos/hyperframes/packages/studio/src/hooks/useGsapAwareEditing.ts) | `코드 확인` (plain CSS가 쓰는 정확한 속성은 `미확인`, 7절) |
| 크기 조절 | 같은 3경로. 크기는 `width`/`height`(또는 `scale`) | [useGsapAwareEditing.ts:217](../../../repos/hyperframes/packages/studio/src/hooks/useGsapAwareEditing.ts) | `코드 확인` |
| 회전 | 같은 3경로. GSAP이 회전을 쥐지 않으면 `tl.set("#el",{rotation})` 또는 CSS | [gsapRuntimeBridge.ts](../../../repos/hyperframes/packages/studio/src/hooks/gsapRuntimeBridge.ts) (회전 commit 주석 "STATIC case"), [useGsapAwareEditing.ts:379](../../../repos/hyperframes/packages/studio/src/hooks/useGsapAwareEditing.ts) | `코드 확인` |
| crop | `clip-path: inset(… round Npx)`. 이미지·영상·sub-composition host까지 가능 | [clipPathHelpers.ts:97](../../../repos/hyperframes/packages/studio/src/components/editor/clipPathHelpers.ts), [affordances.ts](../../../repos/hyperframes/packages/core/src/editing/affordances.ts) (`canCrop`) | `코드 확인` |
| 텍스트 | `text-content`(요소 텍스트) 또는 `rich-text`(서식 run). 서버는 `rich-text`를 sanitize하고 새 자식에 `data-hf-id`를 심는다. 필드가 2개 이상인 요소는 제자리 편집이 막히고 Design 패널로만 필드별 편집 | [sourceMutation.ts:246](../../../repos/hyperframes/packages/studio-server/src/helpers/sourceMutation.ts), [domEditInlineText.ts:17](../../../repos/hyperframes/packages/studio/src/components/editor/domEditInlineText.ts) | `코드 확인` |
| 스타일 | **요소의 inline `style` 속성**을 바꾼다. 패널 파일에 나오는 속성 리터럴: `align-items`, `background-color`, `background-image`, `backdrop-filter`, `border-{color,radius,style,width}`와 모서리별 radius, `bottom/left/right/top`, `box-shadow`, `clip-path`, `color`, `filter`, `flex-direction`, `font-{family,size,style,weight}`, `gap`, `height/width`, `justify-content`, `letter-spacing`, `line-height`, `mix-blend-mode`, `object-fit`, `object-position`, `opacity`, `overflow`, `text-align`, `text-transform`, `z-index`. `<style>` 안 class 규칙은 고치지 않는다(SDK에 `setClassStyle` op이 있지만 `packages/studio/src`는 호출하지 않는다, 7절 범위) | [propertyPanelFlatLayoutSection.tsx](../../../repos/hyperframes/packages/studio/src/components/editor/propertyPanelFlatLayoutSection.tsx), [propertyPanelFlatStyleSections.tsx](../../../repos/hyperframes/packages/studio/src/components/editor/propertyPanelFlatStyleSections.tsx), [propertyPanelFlatTextSection.tsx](../../../repos/hyperframes/packages/studio/src/components/editor/propertyPanelFlatTextSection.tsx), [sdkOpMapping.ts](../../../repos/hyperframes/packages/studio/src/utils/sdkOpMapping.ts) | 리터럴 존재 `코드 확인`, "이것이 전부" 보장은 아님(패널 파일 10개를 문자열 추출한 것) |
| 3D transform, 색 보정(grade), effects, motion blur | Design 패널 섹션과 파일이 있다 | `propertyPanel3dTransform.tsx`, `propertyPanelColorGrading*.tsx`, `propertyPanelFlatEffectsSection.tsx`, [MotionBlurPanel.tsx](../../../repos/hyperframes/packages/studio/src/components/panels/MotionBlurPanel.tsx) | 파일 존재 `코드 확인`, 동작 `미확인` |
| z-order, group/ungroup, 복사·붙여넣기·복제 | `z-index` 재배열, `wrap-elements`/`unwrap-elements`, `duplicate` | [files.ts:3588](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts), [files.ts:3665](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts), [useDomEditZOrder.ts](../../../repos/hyperframes/packages/studio/src/components/editor/useDomEditZOrder.ts) | `코드 확인` |

### 1.2 타임라인 편집

| 작업 | 쓰는 것 | 근거 | 검증 수준 |
|---|---|---|---|
| 클립 이동 | `data-start`(+ 트랙을 옮기면 `data-track-index`). 그 요소 id를 겨냥한 tween이 있으면 `shift-positions` mutation으로 tween 위치도 같이 민다 | [useTimelineClipTimingEditing.ts:130](../../../repos/hyperframes/packages/studio/src/hooks/useTimelineClipTimingEditing.ts), [timelineTimingSync.ts:355](../../../repos/hyperframes/packages/studio/src/hooks/timelineTimingSync.ts) | `코드 확인` |
| trim (양쪽 가장자리) | `data-start`, `data-duration`, 미디어면 in-point(`data-media-start` 또는 `data-playback-start`). tween이 있으면 `scale-positions`로 시간 비율을 조정 | [useTimelineClipTimingEditing.ts:244](../../../repos/hyperframes/packages/studio/src/hooks/useTimelineClipTimingEditing.ts), [timelineTimingSync.ts:362](../../../repos/hyperframes/packages/studio/src/hooks/timelineTimingSync.ts) | `코드 확인` |
| split (playhead, Split 도구, 전체 split) | `split-batch`/`split-element` 라우트. 요소를 **복제**해 id를 새로 매기고(`-split`), 앞뒤 `data-start`·`data-duration`을 쓰고, 미디어·sub-composition이면 두 번째 반쪽의 in-point를 `첫 반쪽 길이 × rate`만큼 전진시킨다. 거부 사유 4개: `target-not-found`, `reference-without-range`, `no-duration`, `outside-clip` | [sourceMutation.ts:421](../../../repos/hyperframes/packages/studio-server/src/helpers/sourceMutation.ts), [sourceMutation.ts:565](../../../repos/hyperframes/packages/studio-server/src/helpers/sourceMutation.ts), [files.ts:3226](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts) | `코드 확인` |
| 삭제 | `remove-element(s)` 라우트. 요소를 지우면서 그 요소를 겨냥한 GSAP tween도 함께 지운다(`removeElementWithGsapCascade`). 삭제로 사라진 opacity는 필요하면 inline `opacity`로 굳혀 둔다(`bakeVisibilityOnDelete`) | [files.ts:3172](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts), [files.ts:1340](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts) | `코드 확인` |
| 트랙(lane) 변경 | `data-track-index` | [useTimelineClipTimingEditing.ts:132](../../../repos/hyperframes/packages/studio/src/hooks/useTimelineClipTimingEditing.ts) | `코드 확인` |
| root 길이 | 이동·trim 뒤 root `data-duration`을 **가장 늦게 끝나는 클립 끝**으로 다시 쓴다(늘리기·줄이기 모두). 변경이 없으면 안 쓴다 | [timelineEditingHelpers.ts:281](../../../repos/hyperframes/packages/studio/src/hooks/timelineEditingHelpers.ts), [timelineAssetDrop.ts:145](../../../repos/hyperframes/packages/studio/src/utils/timelineAssetDrop.ts), [timelineElementHelpers.ts:112](../../../repos/hyperframes/packages/studio/src/player/lib/timelineElementHelpers.ts) | `코드 확인` |
| 편집 가능 조건 | `data-timeline-locked`면 이동·trim 모두 불가. 대상을 가리킬 `id`/`data-hf-id`/selector 중 하나가 있어야 한다. 이동은 길이가 유한하거나 composition host·미디어(결정적 window)여야 한다 | [timelineEditCapabilities.ts:35](../../../repos/hyperframes/packages/studio/src/player/components/timelineEditCapabilities.ts), [timelineElementSplit.ts:23](../../../repos/hyperframes/packages/studio/src/utils/timelineElementSplit.ts) | `코드 확인` |
| 미디어 드롭, composition 삽입, freeze-frame | `insert-composition`, 에셋 drop, `freeze-frame` 라우트 | [files.ts:3090](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts), [freezeFrame.ts:189](../../../repos/hyperframes/packages/studio-server/src/routes/freezeFrame.ts) | 라우트 존재 `코드 확인`, 동작 `미확인` |
| Ripple, Linked selection, beat marker, Snapping | docs가 말하는 기능. Linked selection은 `data-media-link` 계열 코드(`MEDIA_LINK_ATTR`)가 있다. Ripple·beat의 저장 형식은 읽지 않았다 | [timeline.mdx](../../../repos/hyperframes/docs/studio/timeline.mdx), [mediaAudioEdits.ts:27](../../../repos/hyperframes/packages/studio/src/components/editor/mediaAudioEdits.ts) | Linked 일부 `코드 확인`, 나머지 `미확인` |

### 1.3 애니메이션·keyframe: 수동 편집이 GSAP tween이 되는 과정

**편집 가능한 tween 속성**: 파서가 알고 있는 목록 `SUPPORTED_PROPS` = `x y scale scaleX scaleY rotation skewX skewY z rotationX/Y/Z perspective transformPerspective transformOrigin opacity visibility autoAlpha width height color backgroundColor borderColor borderRadius fontSize letterSpacing filter clipPath innerText`. ([gsapConstants.ts:12](../../../repos/hyperframes/packages/parsers/src/gsapConstants.ts), `코드 확인`)

**mutation 종류**: 서버 `GsapMutationRequest`는 35종이다. 속성(`update-property(ies)`, `add/remove-property`), 메타(`update-meta`: duration·ease·easeEach·position), tween 추가·삭제(`add`, `delete`, `delete-all-for-selector`), keyframe(`add/remove/move/update-keyframe`, `resize-keyframed-tween`, `convert-to-keyframes`, `remove-all-keyframes`, `materialize-keyframes`, `add-with-keyframes`, `replace-with-keyframes`), motion path(`set-arc-path`, `update-arc-segment`, `add/update/remove-motion-path-point`, `remove-arc-path`), 구조(`split-animations`, `split-into-property-groups`, `consolidate-position-writes`, `unroll-timeline`), 타이밍(`shift-positions(-batch)`, `scale-positions`). SDK에는 같은 계열의 `EditOp`(`setGsapTween`, `addGsapKeyframe`, `convertToKeyframes`, `unrollDynamicAnimations` 등)가 있다. ([files.ts:1354](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts), [gsapMutationCapabilities.ts:28](../../../repos/hyperframes/packages/studio-server/src/routes/gsapMutationCapabilities.ts), [types.ts:110](../../../repos/hyperframes/packages/sdk/src/types.ts), `코드 확인`)

**수동 편집 하나가 쓰는 코드**:

| 상황 | 파일에 들어가는 것 | 근거 | 검증 수준 |
|---|---|---|---|
| 새 tween 추가 / static `set` | 마지막 `tl.*` 문장 뒤에 새 문장 한 줄을 끼운다: `tl.set("#sel", { x: 120, y: 40 }, 0);` 꼴. `to`/`from`/`fromTo`는 `duration`·`ease`·`position`을 함께 쓴다 | [gsapWriterAcorn.ts:73](../../../repos/hyperframes/packages/parsers/src/gsapWriterAcorn.ts) (`buildTweenStatementCode`), [gsapWriterAcorn.ts:294](../../../repos/hyperframes/packages/parsers/src/gsapWriterAcorn.ts) (`findInsertionPoint`) | `코드 확인` |
| keyframe 추가·변환 (Auto-record on, K 키) | tween이 **percent keyframe 객체 문법**으로 바뀐다: `tl.to("#box", { keyframes: { "0%": { x: 0 }, "50%": { x: 50, ease: "power2.in" }, "100%": { x: 100 }, easeEach: "none" }, duration: 1 }, 0);` | [gsapWriterAcorn.ts:1882](../../../repos/hyperframes/packages/parsers/src/gsapWriterAcorn.ts), 출력 예 [gsapWriter.acorn.test.ts:341](../../../repos/hyperframes/packages/parsers/src/gsapWriter.acorn.test.ts) | `코드 확인` |
| 속성 값·duration·ease 수정 | 기존 문장에서 **그 값의 byte 구간만** 덮어쓴다. 구간 밖(주석·`onUpdate` 같은 다른 키 포함)은 그대로 | [gsapWriterAcorn.ts:1](../../../repos/hyperframes/packages/parsers/src/gsapWriterAcorn.ts) (머리 주석: "Every byte outside the edited span is preserved verbatim") | `코드 확인` |
| 속성 그룹 분리 | 위치(`x y`), scale, size, rotation(+skew), opacity 계열은 **독립된 tween**으로 나눠 쓴다. 한 속성을 고쳐도 다른 그룹 tween이 오염되지 않게 하려는 설계다 | [gsapConstants.ts:82](../../../repos/hyperframes/packages/parsers/src/gsapConstants.ts) (`PROPERTY_GROUPS`), [useAnimatedPropertyCommit.ts:49](../../../repos/hyperframes/packages/studio/src/hooks/useAnimatedPropertyCommit.ts) | `코드 확인` |

**Auto-record는 docs 설명보다 좁다.** `autoKeyframeEnabled` 기본값은 `true`다([editingModeSlice.ts:42](../../../repos/hyperframes/packages/studio/src/player/store/editingModeSlice.ts), 토글은 [TimelineToolbar.tsx:352](../../../repos/hyperframes/packages/studio/src/components/TimelineToolbar.tsx)). 하지만 drag의 `dragRoute`는 그 요소에 **움직이는(non-hold) position tween이 없으면 `static`**, 즉 keyframe이 아니라 `tl.set`(또는 plain CSS)으로 쓴다. keyframe이 생기는 것은 이미 position tween이 있는 요소를 playhead에서 움직일 때고, auto-record를 끄거나 Option을 누르면 `whole-path`(tween 전체를 이동)가 된다. docs의 "모든 변경이 keyframe이 된다"는 읽기보다 "이미 애니메이션된 요소에서만"이 맞다. ([gsapRuntimeBridge.ts:191](../../../repos/hyperframes/packages/studio/src/hooks/gsapRuntimeBridge.ts), [useAnimatedPropertyCommit.ts:1](../../../repos/hyperframes/packages/studio/src/hooks/useAnimatedPropertyCommit.ts), `코드 확인`)

### 1.4 미디어·오디오

| 작업 | 쓰는 것 | 근거 | 검증 수준 |
|---|---|---|---|
| 볼륨 | `data-volume` | [mediaAudioEdits.ts:37](../../../repos/hyperframes/packages/studio/src/components/editor/mediaAudioEdits.ts) | `코드 확인` |
| fade in/out | `data-fade-in`, `data-fade-out` | [audioFade.ts:3](../../../repos/hyperframes/packages/core/src/audioFade.ts) | `코드 확인` |
| volume·FX parameter automation | `data-automation` (lane 직렬화) | [audioAutomation.ts:18](../../../repos/hyperframes/packages/core/src/audioAutomation.ts), [useVolumeAutomation.ts](../../../repos/hyperframes/packages/studio/src/components/editor/useVolumeAutomation.ts) | `코드 확인` |
| 효과 체인, 음성 carve, 공용 bus | `data-fx-chain`, `data-fx-carve`, `data-audio-group` | [audioFx.ts:17](../../../repos/hyperframes/packages/core/src/audioFx.ts), [audioCarve.ts:22](../../../repos/hyperframes/packages/core/src/audioCarve.ts), [audioGroups.ts:18](../../../repos/hyperframes/packages/core/src/audioGroups.ts) | `코드 확인` |
| 소스 교체, 배속, 루프, 음소거 | `src`(미디어는 `replacementTimelineAssetId`로 id 갱신), `playback-rate`, `loop`, `muted` | [sourceMutation.ts:354](../../../repos/hyperframes/packages/studio-server/src/helpers/sourceMutation.ts), [propertyPanelFlatMediaSection.tsx](../../../repos/hyperframes/packages/studio/src/components/editor/propertyPanelFlatMediaSection.tsx) | `코드 확인` |
| 배경 제거, 음량 normalize | `media/remove-background`, `loudness/normalize` 라우트 | [media.ts:172](../../../repos/hyperframes/packages/studio-server/src/routes/media.ts), [loudness.ts:84](../../../repos/hyperframes/packages/studio-server/src/routes/loudness.ts) | 라우트 존재 `코드 확인`, 동작 `미확인` |

### 1.5 변수

`Variables` 패널은 `<html data-composition-variables>`에 변수 **선언**(`declareVariable`·`updateVariableDeclaration`·`removeVariableDeclaration`)을 쓰고, 요소 **바인딩**은 `data-var-src`/`data-var-text` 속성이나 style 속성으로 쓴다. 패널에서 입력한 "값"은 **preview 전용 store**(`previewVariablesStore`)이고, 렌더용 값은 `npx hyperframes render <comp> --variables '<json>'` 명령 문자열을 만들어 복사한다. 렌더 라우트는 `variables`를 받아 `window.__hfVariables`로 주입한다. (`코드 확인`: [VariablesPanel.tsx:211](../../../repos/hyperframes/packages/studio/src/components/panels/VariablesPanel.tsx), [VariablesBindElement.tsx:171](../../../repos/hyperframes/packages/studio/src/components/panels/VariablesBindElement.tsx), [types.ts:141](../../../repos/hyperframes/packages/sdk/src/types.ts), [render.ts:123](../../../repos/hyperframes/packages/studio-server/src/routes/render.ts))

### 1.6 코드 편집·파일·캡션·린트·렌더

| 작업 | 쓰는 것 | 근거 | 검증 수준 |
|---|---|---|---|
| 원본 코드 편집 | CodeMirror(`html`·`css`·`markdown`·`javascript`) → **파일 전체 PUT**. `If-Match` 버전이 서버와 다르면 409 "file conflict"와 현재 내용을 돌려주고, UI는 충돌 배너를 띄운다 | [SourceEditor.tsx:15](../../../repos/hyperframes/packages/studio/src/components/editor/SourceEditor.tsx), [files.ts:2939](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts) | `코드 확인` |
| 파일 생성 | `POST /files/*` (이미 있으면 409) | [files.ts:3048](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts) | `코드 확인` |
| 이름 변경·이동 | `PATCH /files/*` + `newPath`. 다른 파일 안의 옛 경로 참조도 `referenceRewriter`로 같이 고친다 | [files.ts:3750](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts), [files.ts:856](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts) | `코드 확인` (docs 경고는 "참조가 깨질 수 있다"인데 코드는 일부를 고치려 한다. 범위는 `미확인`) |
| 삭제 | `DELETE /files/*`. 쓰기 전에 `.hyperframes/backup`에 복사 | [files.ts:3068](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts) | `코드 확인` |
| 복제 | `POST /duplicate-file` | [files.ts:3789](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts) | `코드 확인` |
| 에셋 업로드 | `POST /projects/:id/upload` (multipart, 상한 500 MiB, 하위 폴더 지정 가능) | [files.ts:2681](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts), [files.ts:3824](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts) | `코드 확인` |
| registry block 설치 | `POST /projects/:id/registry/install` | [registry.ts:16](../../../repos/hyperframes/packages/studio-server/src/routes/registry.ts) | 라우트 `코드 확인`, 동작 `미확인` |
| 캡션 | 전사 단어 배열에서 `captions.html` composition 전체를 **생성**하고(`<template id="captions-template">`), 기존 caption 컴포지션은 acorn으로 단어 배열을 읽어 되돌린다 | [generator.ts:31](../../../repos/hyperframes/packages/studio/src/captions/generator.ts), [parser.ts:1](../../../repos/hyperframes/packages/studio/src/captions/parser.ts) | `코드 확인` |
| Lint | `GET /projects/:id/lint` → 모달, "Copy to Agent"는 클립보드 복사 | [lint.ts:74](../../../repos/hyperframes/packages/studio-server/src/routes/lint.ts), [LintModal.tsx:116](../../../repos/hyperframes/packages/studio/src/components/LintModal.tsx) | `코드 확인` |
| 렌더·export | `POST /projects/:id/render`: format `mp4`·`webm`·`mov`·`gif`, fps(gif는 30 상한), quality `draft`/`standard`/`high`, resolution, variables, gpu. 진행은 SSE `/render/:jobId/progress`, 취소·다운로드·삭제 라우트 | [render.ts:100](../../../repos/hyperframes/packages/studio-server/src/routes/render.ts), [render.ts:129](../../../repos/hyperframes/packages/studio-server/src/routes/render.ts), [useRenderQueue.ts:328](../../../repos/hyperframes/packages/studio/src/components/renders/useRenderQueue.ts) | `코드 확인` |

## 2. 편집이 디스크에 닿는 길

### 2.1 경로가 둘이다

```text
편집 (캔버스·Design·타임라인)
  ├─ SDK 경로 (기본 ON)   브라우저의 Composition 세션이 EditOp를 dispatch
  │                        → serialize() → PUT /projects/:id/files/*  (If-Match)
  │                        → POST /history/claim
  └─ REST 경로 (kill switch 또는 SDK가 거절한 편집의 fallback)
        POST /file-mutations/patch-element | split-batch | remove-elements | wrap/unwrap | …
        POST /gsap-mutations | gsap-mutations-batch
        → 서버가 파일을 읽어 patch → 쓰기 직전 .hyperframes/backup 복사 → 쓰기
```

- SDK 경로는 **기본 ON**이다. `STUDIO_SDK_CUTOVER_ENABLED`의 기본값이 `true`이고 `VITE_STUDIO_SDK_CUTOVER_ENABLED=false`나 `VITE_STUDIO_SDK_CUTOVER_FAMILIES`로 family(`dom`·`timing`·`gsap-animation`·`gsap-keyframe`·`lifecycle`)별로 끌 수 있다. 어느 family도 아직 "graduated"는 아니다. (`코드 확인`: [manualEditingAvailability.ts:45](../../../repos/hyperframes/packages/studio/src/components/editor/manualEditingAvailability.ts), [sdkCutoverPolicy.ts:1](../../../repos/hyperframes/packages/studio/src/utils/sdkCutoverPolicy.ts))
- SDK 경로가 처리하는 patch op은 `inline-style`·`text-content`·`attribute`·`html-attribute` 4종뿐이고, 자식 요소를 겨냥한 op, 텍스트 자식이 둘 이상이거나 `svg`·`math`인 요소의 `text-content`, 예약 속성(`data-start`·`data-end`·`data-hf-id` 등) 쓰기는 **SDK가 거절하고 서버 경로로 보낸다**. (`코드 확인`: [sdkCutoverEligibility.ts:12](../../../repos/hyperframes/packages/studio/src/utils/sdkCutoverEligibility.ts))
- 두 경로가 쓰는 GSAP writer는 같다. 서버 라우트는 `HYPERFRAMES_GSAP_WRITER`(기본 `acorn`, 선택 `recast`)로 고르고, `recast`는 기본값이 아니다. (`코드 확인`: [gsapMutationCapabilities.ts:74](../../../repos/hyperframes/packages/studio-server/src/routes/gsapMutationCapabilities.ts))

### 2.2 무엇이 파일 내용을 만드나

| 편집 | 방식 | 결과 | 근거 | 검증 수준 |
|---|---|---|---|---|
| GSAP script (`gsap-mutations`) | `<script>`의 텍스트를 꺼내 acorn으로 파싱 → magic-string으로 **그 문장·값 구간만 splice** → 그 script를 HTML에 되넣고 문서를 `document.toString()`으로 직렬화 | script 자체는 byte 보존. 하지만 HTML 문서는 linkedom이 다시 직렬화한다 | [files.ts:1087](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts), [files.ts:1798](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts) | `코드 확인` |
| 요소 patch (`patch-element`) | linkedom으로 문서를 파싱해 대상 요소를 찾고 op를 적용, `ensureHfIds`로 id를 심은 뒤 **문서 전체를 문자열로 되돌림** | 바뀐 것이 없으면(`html === originalHtml`) 원본 그대로 반환 | [sourceMutation.ts:307](../../../repos/hyperframes/packages/studio-server/src/helpers/sourceMutation.ts), [sourceMutation.ts:389](../../../repos/hyperframes/packages/studio-server/src/helpers/sourceMutation.ts) | `코드 확인` |
| SDK 직렬화 | 살아 있는 linkedom `Document`를 `<!DOCTYPE html>\n` + `documentElement.outerHTML`(조각이면 `body.innerHTML`)로 직렬화 | 파일 전체가 다시 쓰인다 | [serialize.ts:65](../../../repos/hyperframes/packages/sdk/src/engine/serialize.ts) | `코드 확인` |
| 코드 편집, 업로드 | 요청 body 그대로 | 파일 전체 교체 | [files.ts:2939](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts) | `코드 확인` |

- **`data-hf-id` 부작용**: 편집 경로는 모두 `ensureHfIds`를 거쳐 요소에 `data-hf-id`를 심는다. 미리보기 서빙은 id를 메모리에서만 심고(`preview.ts`), 디스크에 쓰는 `stampProjectHfIds`는 export만 있고 `packages/cli/src`에서 호출하는 곳을 찾지 못했다. 그래서 **첫 Studio 편집 때 그 파일의 요소 전체에 `data-hf-id`가 생긴다**. (`코드 확인`: [hfIdPersist.ts:17](../../../repos/hyperframes/packages/studio-server/src/helpers/hfIdPersist.ts), 호출처 부재는 7절 범위)
- **동시 쓰기 방어**: 모든 쓰기는 읽은 시점의 내용과 쓰기 직전 내용을 비교해 달라졌으면 409 `file changed`(`conflict: true`)를 반환한다. GSAP 다단계 transaction이 실패하면 `gsap-mutation-rollback` 라우트가 "내가 쓴 바이트 그대로일 때만" 복원한다. (`코드 확인`: [files.ts:557](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts), [files.ts:3932](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts))

### 2.3 undo·history

| 층 | 저장소 | 누가 쓰나 | 근거 | 검증 수준 |
|---|---|---|---|---|
| **project history** (Cmd+Z, 목록, 복원, pin) | blob 저장소 `~/.cache/hyperframes/history`(`HYPERFRAMES_HISTORY_ROOT`로 변경). 항목마다 `who`·label·파일별 before/after hash | Studio가 **쓴 뒤에** `POST /history/claim`으로 자기 변경을 항목으로 claim. 누가 쓴 것도 아니면 `"Changed outside the app"`(who `outside`) | [projectHistory.ts:77](../../../repos/hyperframes/packages/studio-server/src/history/projectHistory.ts), [projectHistory.ts:190](../../../repos/hyperframes/packages/studio-server/src/history/projectHistory.ts), [usePersistentEditHistory.ts:247](../../../repos/hyperframes/packages/studio/src/hooks/usePersistentEditHistory.ts) | `코드 확인` |
| Cmd+Z / Shift+Z | `POST /history/step`(또는 `/undo`) → 서버가 파일을 되돌려 쓴다. 되돌릴 대상은 "자기 + 바깥 변경"(`undoScope`) | [usePersistentEditHistory.ts:283](../../../repos/hyperframes/packages/studio/src/hooks/usePersistentEditHistory.ts), [projectHistory.ts:169](../../../repos/hyperframes/packages/studio-server/src/history/projectHistory.ts) | `코드 확인` |
| 파일별 백업 | `<project>/.hyperframes/backup/`, 파일당 최근 10개, 쓰기 직전에 복사 | [backupJournal.ts:15](../../../repos/hyperframes/packages/studio-server/src/helpers/backupJournal.ts), [backupJournal.ts:33](../../../repos/hyperframes/packages/studio-server/src/helpers/backupJournal.ts) | `코드 확인` |
| SDK 세션 내부 undo | 브라우저 메모리의 JSON patch 스택 | [history.ts:1](../../../repos/hyperframes/packages/sdk/src/history.ts) | `코드 확인` (디스크 영속 아님) |

**`hyperframes history --since mine`이 읽는 것은 위 첫 줄(project history)이다.** CLI는 실행 중인 preview 서버가 있으면 그 라우트로, 없으면 같은 `DEFAULT_HISTORY_ROOT`를 직접 열어 읽는다. `--since mine --who claude`는 "`who.name`이 `claude`인 마지막 항목 이후의 항목"이라서 Studio 편집(`who = You`)이 그 뒤에 있으면 나온다. 에이전트가 `history begin`·`end`로 묶지 않고 파일을 직접 고치면 그 변경은 `Outside` 항목으로 남는다. (`코드 확인`: [history.ts:144](../../../repos/hyperframes/packages/cli/src/commands/history.ts), [historyOwner.ts:242](../../../repos/hyperframes/packages/cli/src/utils/historyOwner.ts), [studioServer.ts:511](../../../repos/hyperframes/packages/cli/src/server/studioServer.ts), [history.ts:13](../../../repos/hyperframes/packages/studio-server/src/routes/history.ts))

### 2.4 미리보기 iframe 갱신

서버는 프로젝트 폴더를 fs watcher로 보고, 변경마다 SSE 이벤트 `file-change`(`path`, `version`, `affectsPreview`, 영향받는 composition 목록, Studio 자기 쓰기 receipt)를 `/api/events`로 보낸다. 클라이언트는 `EventSource("/api/events")`(Vite 모드는 HMR `hf:file-change`)로 받아 iframe을 다시 읽는다. 자기 쓰기는 write token으로 알아봐서 중복 reload를 피한다. 일부 GSAP 편집은 iframe 전체 reload 없이 `softReload`로 적용한다. (`코드 확인`: [studioServer.ts:1061](../../../repos/hyperframes/packages/cli/src/server/studioServer.ts), [useExternalFileChangeCoordinator.ts:133](../../../repos/hyperframes/packages/studio/src/hooks/useExternalFileChangeCoordinator.ts), [gsapSoftReload.ts](../../../repos/hyperframes/packages/studio/src/utils/gsapSoftReload.ts))

## 3. 편집할 수 없는 것과 편집기가 거부하는 방식

### 3.1 GSAP tween 쪽 가드

파서는 tween마다 provenance를 붙이고 `editabilityForProvenance`가 편집 전략 3가지로 접는다.

| provenance | editability | UI 문구 | 근거 | 검증 수준 |
|---|---|---|---|---|
| `literal` (또는 없음) | `direct`: source와 1:1, 제자리 편집 | 없음 | [gsapSerialize.ts:44](../../../repos/hyperframes/packages/parsers/src/gsapSerialize.ts) | `코드 확인` |
| `helper`, `loop` | `unroll`: **"Unroll to edit"**를 눌러 helper·loop를 명시적 tween으로 펼친 뒤에만 편집. 그 전엔 `unroll-required` 거부: "This motion comes from a helper or loop. Choose Unroll to edit it explicitly." | [ComputedTweenNotice.tsx:20](../../../repos/hyperframes/packages/studio/src/components/editor/ComputedTweenNotice.tsx), [gsapEditOutcome.ts:72](../../../repos/hyperframes/packages/studio/src/hooks/gsapEditOutcome.ts) | `코드 확인` |
| `runtime-dynamic` | `source`: **"Computed value. Edit it in the Code tab."** (`source-uneditable`) | 같음 | `코드 확인` |
| keyframes 또는 selector를 정적으로 못 풂 | `hasUnresolvedKeyframes`/`hasUnresolvedSelector`도 `source-uneditable`로 거부 | [gsapEditOutcome.ts:122](../../../repos/hyperframes/packages/studio/src/hooks/gsapEditOutcome.ts) | `코드 확인` |

거부는 **쓰기 전에** 일어난다. drag·resize·rotate·Design 편집은 모두 "fail-closed" 소유권 검사(`directEditOutcomeForProperties`)를 먼저 거치고, 거부되면 `GsapEditBlockedError`로 이유와 문구를 돌려준다. 그 밖에 `no-selector`(이 layer에 안정적 selector가 없음), `keyframes-uneditable`(keyframe에 자체 delay·callback·repeat·stagger·계산값·상대값·`random()`이 있어 편집 때 의미가 바뀜), `mixed-files`(선택된 layer들의 애니메이션이 서로 다른 파일에 있음)도 있다. (`코드 확인`: [gsapEditOutcome.ts:72](../../../repos/hyperframes/packages/studio/src/hooks/gsapEditOutcome.ts), [gsapEditOutcome.ts:102](../../../repos/hyperframes/packages/studio/src/hooks/gsapEditOutcome.ts))

### 3.2 파서가 helper·loop를 펼치는 범위

`inlineComputedTimelines`가 helper 호출과 유한 loop를 펼친다. 펼침 대상은 다음으로 좁다.

- helper는 **Program 최상위 문장**(`program.body`)에 선언된 함수만 후보다. `collectInlinableHelpers`와 `gatherHelperCandidates`가 `program.body`만 훑는다. 호출도 최상위 `ExpressionStatement`여야 한다. (`코드 확인`: [gsapInline.ts:358](../../../repos/hyperframes/packages/parsers/src/gsapInline.ts), [gsapInline.ts:472](../../../repos/hyperframes/packages/parsers/src/gsapInline.ts), [gsapInline.ts:788](../../../repos/hyperframes/packages/parsers/src/gsapInline.ts))
- 같은 규칙의 테스트: IIFE `(function () { fade("#z", 5); })();` 안 호출은 **펼쳐지지 않는다**. ([gsapUnroll.test.ts:111](../../../repos/hyperframes/packages/parsers/src/gsapUnroll.test.ts), `코드 확인`)
- 파라미터는 Identifier·기본값·rest만 지원한다. 구조분해(`([sel, color, at]) =>`)는 펼치지 않는다. `forEach`는 `[리터럴 배열].forEach(콜백)`만 펼친다(배열이 변수면 불가). helper가 다른 helper를 부르는 체인도 펼치지 않는다. (`코드 확인`: [gsapInline.ts:79](../../../repos/hyperframes/packages/parsers/src/gsapInline.ts) "Destructured bindings aren't inlined", [gsapInline.ts:711](../../../repos/hyperframes/packages/parsers/src/gsapInline.ts), [gsapInline.ts:722](../../../repos/hyperframes/packages/parsers/src/gsapInline.ts), [gsapUnroll.test.ts:104](../../../repos/hyperframes/packages/parsers/src/gsapUnroll.test.ts))
- 펼침 예산 `MAX_DEPTH 8`, `MAX_ITERS 512`, `MAX_EXPANDED_NODES 250,000`을 넘으면 펼치지 않고 원본 그대로 둔다. (`코드 확인`: [gsapInline.ts:42](../../../repos/hyperframes/packages/parsers/src/gsapInline.ts))

### 3.3 callback과 proxy tween

- `onComplete`·`onStart`·`onUpdate`·`onRepeat`은 파싱 모델에서 **버려진다**(`DROPPED_VAR_KEYS`). `stagger`·`yoyo`·`repeat`·`repeatDelay`·`snap`·`overwrite`·`immediateRender`는 `extras`로 보존된다. (`코드 확인`: [gsapConstants.ts:55](../../../repos/hyperframes/packages/parsers/src/gsapConstants.ts))
- 쓰기 쪽이 byte splice라서, 같은 tween의 다른 값을 고칠 때 `onUpdate` 텍스트는 건드리지 않는다. tween 자체를 삭제·변환(`convert-to-keyframes`)하면 callback은 사라지거나 의미가 바뀔 수 있다(바뀌는 정확한 범위는 `미확인`). (`코드 확인`: splice 규칙, `추론`: 변환 시 callback 처리)
- DOM이 아닌 객체를 대상으로 한 tween(`tl.to(clock, {v: 1.8, onUpdate})`)은 selector가 풀리지 않는다. 파서는 `onUpdate` 본문이 `setAttribute`나 `el.style.x = …`를 쓰면 `proxy → <채널>`로, 그렇지 않으면 `proxy (unresolved DOM association)`로 이름을 붙이고, 빈 객체 대상이면 `dwell/hold`로 붙인다. 요소에 묶이지 않으므로 캔버스에서 집을 수 없다. (`코드 확인`: [gsapParserAcorn.ts:635](../../../repos/hyperframes/packages/parsers/src/gsapParserAcorn.ts))
- 타임라인 변수를 못 찾거나 `gsap.timeline`이 여러 개면 결과에 `unsupportedTimelinePattern`·`multipleTimelines`가 붙는다. 이 신호를 UI가 어떻게 쓰는지는 읽지 않았다. (`코드 확인`: 신호 존재, `미확인`: UI 반응)

### 3.4 요소·편집 가능 범위 가드 (`resolveCapabilities`)

| 조건 | 결과 | 문구 | 검증 수준 |
|---|---|---|---|
| 안정적 patch 대상이 없거나 잠긴 composition 안 | 선택은 되지만(잠기면 선택도 불가) 스타일·이동·크기·crop 모두 불가 | "This element belongs to a locked composition." / "Studio could not resolve a stable patch target for this element." | `코드 확인` ([affordances.ts:120](../../../repos/hyperframes/packages/core/src/editing/affordances.ts)) |
| 소스에 없는(스크립트가 만든) 요소 | 선택만 가능 | "This element is generated by a script and cannot be edited visually." | `코드 확인` ([affordances.ts:147](../../../repos/hyperframes/packages/core/src/editing/affordances.ts)) |
| root composition | 스타일은 가능, 이동·크기·crop 불가 | "The root composition defines the preview bounds." | `코드 확인` |
| 마스터 뷰의 composition host | 스타일·manual 이동·크기·회전 불가, **crop만 가능**(host 안쪽을 고치려면 장면을 열어야 한다. host의 시간 위치는 타임라인에서 바꾼다) | "Select an internal layer to transform it." | `코드 확인` |
| 직접 `left/top/width/height` 편집(`canMove`/`canResize`) | `position: absolute`/`fixed` + px `left/top`이 있고 transform이 identity일 때만 | 없음(캔버스 drag는 `canApplyManualOffset`을 쓴다) | `코드 확인` |

### 3.5 타임라인 쪽 가드

- 편집 중 녹화 상태면 "Cannot edit timeline while recording" 토스트로 거부한다. ([timelineEditPermission.ts](../../../repos/hyperframes/packages/studio/src/hooks/timelineEditPermission.ts), `코드 확인`)
- host가 `canEdit`을 넘기면 요소마다 거부 이유를 토스트로 띄운다(Studio 단독일 때는 항상 허용). (`코드 확인`: 같은 파일)
- split은 대상 id가 없거나, 길이가 없거나, 배속이 유효하지 않거나, `data-timeline-locked`이면 불가다. (`코드 확인`: [timelineElementSplit.ts:23](../../../repos/hyperframes/packages/studio/src/utils/timelineElementSplit.ts))

## 4. 에이전트 인계

| 항목 | 내용 | 근거 | 검증 수준 |
|---|---|---|---|
| "Describe a change to the agent" | 선택된 요소를 대상으로 모달을 연다. 제출하면 `buildElementAgentPrompt`가 prompt 문자열을 만들어 **클립보드에 복사**한다. 파일·history·네트워크에는 아무것도 쓰지 않는다 | [useAskAgentModal.ts:96](../../../repos/hyperframes/packages/studio/src/hooks/useAskAgentModal.ts), [useAskAgentModal.ts:106](../../../repos/hyperframes/packages/studio/src/hooks/useAskAgentModal.ts) | `코드 확인` |
| prompt에 들어가는 것 | DOM id, selector와 index, tag, label, bounds, 미디어 src, 텍스트, 현재 시간, 타임라인 블록, 원본 파일의 태그 조각, 원본 파일 절대 경로, 사용자 문장, 그리고 **guardrail 문구**("이 요소만 바꿔라", "다른 요소의 `data-*`·위치는 건드리지 마라", 타임라인 편집은 `hyperframes timeline` 명령을 써라, 기존 inline style·CSS 규칙을 우선하라) | [domEditingAgentPrompt.ts:29](../../../repos/hyperframes/packages/studio/src/components/editor/domEditingAgentPrompt.ts) | `코드 확인` |
| 진입점 | Design 패널의 "Ask agent about this element", 선택이 없을 때의 빈 패널 안내 "Describe a change to the agent ⌘K" | [StudioRightPanels.tsx:232](../../../repos/hyperframes/packages/studio/src/components/StudioRightPanels.tsx), [PropertyPanelEmptyState.tsx:41](../../../repos/hyperframes/packages/studio/src/components/editor/PropertyPanelEmptyState.tsx) | `코드 확인` |
| ⌘K 단축키 | 빈 패널의 **라벨**은 있지만 `⌘K`/`Mod+K`를 `handleAskAgent`에 연결하는 handler는 찾지 못했다. `k` 키는 "keyframe 추가/재생 정지"(`studioKeyDefaults.ts`)에 쓰인다. docs가 말하는 ⌘K는 이 repo의 코드로 확인되지 않는다(desktop app 쪽일 수 있음, `미확인`) | 7절 검색 범위 | 부재 `코드 확인`(범위 한정), 원인 `미확인` |
| Lint "Copy to Agent" | 같은 방식으로 클립보드 복사 | [LintModal.tsx:116](../../../repos/hyperframes/packages/studio/src/components/LintModal.tsx) | `코드 확인` |
| 에이전트가 브라우저 편집기를 직접 구동 | WebMCP 도구 12개(`studio_look`·`select`·`seek`·`frame`·`inspect`·`set_text`·`set_style`·`transform`·`add_animation`·`update_animation`·`add_keyframe`·`delete_animation`)가 `EditorShell`에서 항상 mount된다. 외부 에이전트가 브라우저 쪽 `navigator.modelContext`를 통해 붙는 경로가 있는지는 읽지 않았다 | [useStudioAgentTools.ts:144](../../../repos/hyperframes/packages/studio/src/webmcp/useStudioAgentTools.ts), [EditorShell.tsx:314](../../../repos/hyperframes/packages/studio/src/components/EditorShell.tsx) | 도구 목록 `코드 확인`, 외부 연결 `미확인` |
| 에이전트의 파일 편집 | 에이전트는 파일을 직접 고치거나 `hyperframes timeline`(`move`·`delete`·`set`·`apply`·`undo`)을 쓴다. `packages/cli/src`는 `@hyperframes/sdk`를 import하지 않으므로 이 명령은 SDK 세션이 아니라 CLI 자체 구현(`timeline/*`)이다 | [timeline.ts:52](../../../repos/hyperframes/packages/cli/src/commands/timeline.ts) | `코드 확인` (import 부재는 7절 범위) |
| history 연동 | Studio 편집은 `You`, 에이전트는 `history begin --who claude`로 묶은 항목은 자기 이름, 묶지 않은 직접 수정은 `Outside`. `history --since mine --who claude`로 "내 마지막 turn 이후 누가 무엇을 바꿨는지"를 본다 | 2.3절 | `코드 확인` |
| `catch-up` | **desktop app**이 `.hyperframes/app-history.jsonl`에 쓰는 turn(`asked`·`did`·`files`)을 읽어 "마지막으로 본 뒤 앱에서 한 일"을 보여 준다. 핸드오프(`hyperframes open`)가 없었으면 "nothing to catch up on". 브라우저 편집기의 변경은 이 기록과 무관하고 history로 본다 | [catch-up.ts:64](../../../repos/hyperframes/packages/cli/src/commands/catch-up.ts), [appHistory.ts:20](../../../repos/hyperframes/packages/cli/src/utils/appHistory.ts) | `코드 확인` |

## 5. 우리 프로젝트 대입 (추론)

전제(`코드 확인`): scene 6개는 모두 `<template>` 안의 `#root[data-composition-id]` + `<style>` + IIFE로 감싼 `<script>`다. root `index.html`은 scene host 6개(`data-composition-src`)와 `<audio>` 4개, 비어 있는 `main` timeline을 가진다. 아래 "가능/불가"는 위 3절의 규칙을 우리 파일에 대입한 결과이므로 모두 `추론`이다. 실행해서 확인하지 않았고, 대입이 맞으려면 두 가정이 필요하다. (가정 1) `parseGsapScriptAcorn`이 IIFE 안의 `const tl`과 그 tween을 찾는다. 파서 테스트에 실제 IIFE 스크립트 사례가 있다([gsapParserAcorn.full.test.ts:718](../../../repos/hyperframes/packages/parsers/src/gsapParserAcorn.full.test.ts)). (가정 2) `findTimelineScript`가 `<template>` 안 script를 고른다([files.ts:1087](../../../repos/hyperframes/packages/studio-server/src/routes/files.ts)).

### 5.1 파일별

| 파일 | 할 수 있음 | 할 수 없음 | 근거 규칙 |
|---|---|---|---|
| `index.html` (root) | scene host 6개 이동·trim·split·삭제·트랙 변경, `<audio>` 4개의 볼륨·fade·automation·FX·이동·trim, 에셋 drop. 이동·trim 뒤 root `data-duration`이 가장 늦은 클립 끝(지금 28.5)으로 다시 쓰인다 | root composition의 이동·크기·crop. scene을 **안에서** 고치려면 장면을 열어야 한다(마스터 뷰의 host는 스타일·manual 이동·크기·회전 불가, crop만 가능). `main` timeline은 tween이 없어 keyframe 대상이 없다 | 1.2, 3.4 |
| `hook.html` | `#hook-title span`(5개 단어 span)의 literal tween 2개(`fromTo("#hook-title span", …stagger…)`, `fromTo("#hook-bar", {scaleX:0}, …)`)의 시간·ease·`filter`·`opacity`·`scaleX` 값. `stagger`는 `extras`로 보존만 된다(편집 UI 없음, 추론). 요소 스타일(inline). `#hook-counter` 텍스트 | `clock` 카운터 tween(`onUpdate`로 `counter.textContent`를 씀): 요소에 묶이지 않는 proxy tween이라 캔버스에서 집을 수 없고, `onUpdate`는 모델에서 버려진다. `#hook-counter`의 `0.0초` 텍스트를 고쳐도 재생 중에는 `onUpdate`가 덮어쓴다 | 1.3, 3.3 |
| `causes.html` | literal tween 6개(`causes-title-old`, `causes-title span`, `causes-n1/idx/rep`의 `x`, `causes-note`)의 값·시간 | `steps.forEach(([sel, color, at]) => …)`가 만드는 9개 tween(`sel + " .bar"` 등). 이유 둘: 배열이 변수(`steps`)이고 콜백 파라미터가 구조분해다. 둘 다 펼치기 규칙을 벗어나고, IIFE 안이라 최상위도 아니다. selector가 문자열 연결이라 정적으로 안 풀려 `source-uneditable` 후보 | 3.2 |
| `fixes.html` | `fromTo("#fixes-idx"|"#fixes-rep", {x:0}, {x:-628…}, 1.15)`, `to("#fixes-rep", {x:-990…}, 3.15)`, `fromTo("#fixes-note", …, 5.4)`의 literal tween 4개. `#fixes-idx/rep`에서 auto-record가 on이면 playhead에서의 이동이 그 tween의 keyframe이 된다. `fixes-t1~t3` 텍스트(단일 텍스트). `#fixes-t0`(span 4개)은 Design 패널에서 **필드별**로만 | `titleSwap(…)` 3회와 `cut(…)` 3회가 만드는 tween 전부(제목 교체 6개, 분할 막대 2개씩 + 카운터 1개씩). helper가 **IIFE 안**에 있어 펼침 후보가 아니고, 본문의 `tl.fromTo(from, …)`는 대상이 파라미터라 selector를 정적으로 못 푼다. 그래서 "Unroll to edit"도 못 받고 `source-uneditable`(Edit it in the Code tab)로 거부될 가능성이 크다. `clock` 카운터 tween(`onUpdate: show`, `show`는 식별자 참조)도 편집 불가 | 3.1, 3.2, 3.3 |
| `payoff.html` | literal tween 4개의 값·시간(`backgroundColor`, `color`, `opacity`, `filter`) | 없음(helper·loop·callback 없음). `#payoff-counter`는 정적 텍스트라 일반 텍스트 편집 | 1.3 |
| `deploy.html` | literal tween 9개의 값·시간, `#deploy-bar`의 `scaleX`·`backgroundColor` | 없음(전부 literal). 정적 텍스트는 일반 편집 | 1.3 |
| `claim.html` | literal tween 3개(`stagger`는 `extras`로 보존) | 없음 | 1.3 |

### 5.2 읽을 때 알아 둘 점

- **IIFE가 편집 가능성을 가른다.** helper를 같은 방식으로 정의했더라도 IIFE 밖 최상위에 있었다면 `helper` provenance로 펼쳐져 "Unroll to edit"을 받을 수 있었다는 것이 코드 규칙이다(3.2). 우리 `fixes.html`의 helper는 그 규칙 밖이다. 이것은 지금 구조가 Studio 편집과 맞지 않는다는 뜻이지, 렌더 결과와는 무관하다. 어느 쪽이 나은지는 `미확인`이다(전역 `tl` 이름 충돌 때문에 IIFE를 쓴 것으로 보인다. 추론).
- **inline style이 class 규칙을 덮는다.** 우리 scene의 글꼴·위치는 `<style>` 안 class(`.fixes-title`, `.fixes-seg` 등)에 있다. Studio가 스타일을 바꾸면 그 요소의 `style="…"` 속성에 쓰이고 class 규칙은 그대로이므로, 같은 class를 쓰는 다른 요소에는 번지지 않는다(1.1, `추론`: 우리 파일 결과).
- **첫 편집이 파일 전체를 다시 쓴다.** 어떤 요소를 한 번 고치면 그 scene 파일은 linkedom으로 다시 직렬화되고 모든 요소에 `data-hf-id`가 생기며, `<template>` 안쪽도 같은 방식으로 처리된다고 코드가 주장한다(`ensureHfIds`의 중첩 template 처리). 우리 파일의 diff가 실제로 얼마나 커지는지(들여쓰기, 속성 표기, `data-layout-allow-overlap` 같은 값 없는 속성)는 실행하지 않아 `미확인`이다.
- **history에서 보이는 모양.** 이 편집은 `You`의 항목으로 쌓이고, 에이전트가 이어서 고칠 때 `hyperframes history --since mine --who claude`로 앞선 사람 편집을 볼 수 있다. 에이전트가 begin 없이 직접 고친 변경은 `Outside`로 보인다(2.3).

## 6. docs와 코드의 차이

| docs의 말 | 코드에서 확인된 것 | 판정 |
|---|---|---|
| Auto-record가 기본 ON이라 "한 프레임에서 옮기면 조용히 애니메이션이 된다" | 이미 position tween이 있는 요소에서만 playhead keyframe이 된다. 정적 요소는 `tl.set`/plain CSS다 | 부분 일치(1.3) |
| "Describe a change to the agent (⌘K)" | prompt 복사 모달은 있다. ⌘K handler는 못 찾았다 | 부분 일치(4절) |
| "Unroll to edit turns supported cases into ordinary keyframes" | `unroll-timeline` mutation이 있고 provenance가 `helper`/`loop`일 때 버튼이 뜬다. 지원 범위는 3.2의 좁은 규칙이다 | 일치하되 범위가 좁다 |
| "Creating, renaming, moving, deleting a file can break references" | 이름 변경·이동에는 `referenceRewriter`가 있어 다른 파일의 참조를 일부 고친다. 삭제는 참조를 고치지 않는다 | 코드가 docs보다 낫다(범위 `미확인`) |
| "Don't edit the same file here and in another tool at once. … your save is refused" | PUT에 `If-Match`, 불일치면 409 + 현재 내용. 일치 | 일치 |
| "Edits save automatically and can be undone" | 일치(2.3). 단 undo 범위는 `undoScope`(자기 + 바깥 변경) | 일치 |

## 7. 부재·전칭 주장의 검색 범위

모두 기준 SHA `5979991`, 읽기 전용 grep이다. 매크로·동적 호출·문자열로 조립된 키는 놓칠 수 있다.

| 주장 | 검색 | 놓쳤을 가능성 |
|---|---|---|
| ⌘K를 `handleAskAgent`로 잇는 handler가 없다 | `grep -rnE '"k"\|KeyK\|⌘K\|Cmd\+K\|Mod\+K'`를 `packages/studio/src`, `packages/core/src`, `packages/player/src`(`*.test.*` 제외)에서. 히트: `studioKeyDefaults.ts`(`addKeyframe: "k"`, `pause: "k"`)와 `PropertyPanelEmptyState.tsx:41`(라벨)뿐 | desktop app(이 repo 밖), `matchCombo`로 조립되는 키 정의, `@hyperframes/core/key-combo` 경유 설정 |
| Studio가 `setClassStyle`을 호출하지 않는다 | `grep -rn setClassStyle packages/studio/src`(테스트 제외) 0건 | 다른 이름의 래퍼 |
| `stampProjectHfIds`의 호출처가 없다 | `grep -rn stampProjectHfIds`를 `packages/studio-server/src`, `packages/cli/src`, `packages/studio/*.ts`(테스트 제외). 정의와 `index.ts` export만 | 외부 host app(desktop app)은 호출할 수 있다(주석이 "A host runs it once"라고 쓴다) |
| `packages/cli/src`는 `@hyperframes/sdk`를 import하지 않는다 | `grep -rln '@hyperframes/sdk' packages/cli/src packages/cli/package.json` 0건 | 동적 import 문자열 조합 |
| `.tsx` 292개(테스트 제외) | `find packages/studio/src -name '*.tsx' \| grep -v '\.test\.'` | 없음 |
| helper가 IIFE 안이면 펼치지 않는다 | [gsapInline.ts:358](../../../repos/hyperframes/packages/parsers/src/gsapInline.ts)의 `program.body` 순회와 [gsapUnroll.test.ts:111](../../../repos/hyperframes/packages/parsers/src/gsapUnroll.test.ts)의 기대. 파서 진입 전에 IIFE를 벗기는 단계가 있는지 `gsapParserAcorn.ts`·`files.ts`·`gsapInline.ts`에서 `iife` 검색(주석 1건뿐) | `findTimelineScript`나 SDK 쪽에서 script 텍스트를 가공할 가능성(읽지 않음) |
| Studio가 쓰는 CSS 속성 목록 | 패널 파일 10개의 소문자 따옴표 리터럴 추출 | 동적으로 조립되는 속성명, `PropertyPanel*.tsx` 외 파일 |

## 8. `미확인`과 다음 단계

- **미확인**: 실제 실행 결과(편집이 우리 파일을 얼마나 바꾸는지, "Unroll to edit"이나 `source-uneditable`이 `fixes.html`에서 정말 뜨는지). plain CSS 이동이 쓰는 정확한 속성(`translate`·`--hf-studio-offset-*`·`left`/`top` 중 요소 조건별 선택). Ripple·beat marker·Linked selection·slideshow·색 보정의 저장 형식. `unsupportedTimelinePattern`에 대한 UI 반응. 외부 에이전트가 WebMCP 도구에 붙는 경로. ⌘K의 출처.
- **다음 단계(실행이 허용되면)**: 우리 `snapshots/project/`를 `_scratch`에 복사해 `preview`를 띄우고, ① `#fixes-idx`를 drag한 뒤 `fixes.html` diff, ② `titleSwap`으로 만든 제목을 선택했을 때의 문구, ③ `hyperframes history --since mine`의 출력을 확인한다. 실행 허용이 필요하다.
- **스펙 후보**: 행 9·10(Studio·preview, 편집 엔진·인스펙터)의 진입점(라우트 표 2.1, preview launch 4모드)과 실패 처리(3절 거부 사유·409 충돌·rollback)가 이 문서로 확인됐다. 기능 스펙 후보 근거로 [next.md](../next.md) 3절에 적었다. 스펙은 쓰지 않았다.

## 9. 브라우저 쪽 패키지 지도 (후속 질문 "주요 frontend 모듈")

`packages/*/package.json`의 description·의존성과 디렉터리 목록으로 확인했다(`코드 확인`: 파일·선언 위치. 동작은 이 문서 앞 절과 다른 스펙 근거).

| 패키지 | 어디서 도나 | 기술 | 역할 | 근거 |
|---|---|---|---|---|
| `@hyperframes/core` runtime | composition 페이지 안(preview iframe, render 브라우저, player) | 프레임워크 없는 TS, IIFE로 빌드(`build:hyperframes-runtime`) | 시계·seek·clip 표시 창·sub-composition 로드·변수 바인딩·runtime adapter(GSAP 등)·편집 bridge(`editing*.ts`) | `core/src/runtime/`, `core/package.json:1119` |
| `@hyperframes/studio` | 브라우저(편집기 화면) | React 19, Tailwind 4, Zustand, dockview, CodeMirror 6 | browser editor. `components/nle`(타임라인), `panels`, `dock`, `editor`, `player`(미리보기 iframe 제어), `captions`, `storyboard`, `webmcp`(`studio_*` 도구) | `studio/src/` 디렉터리 |
| `@hyperframes/sdk` | 브라우저(Studio 안) 또는 Node | 프레임워크 중립 TS | "Headless, framework-neutral composition editing engine": `session`, `document`, `history`, `persist-queue`. Studio의 SDK 저장 경로가 이것 | `sdk/package.json` description, `sdk/src/` |
| `@hyperframes/player` | 아무 웹페이지 | Web Component(`class HyperframesPlayer extends HTMLElement`, Shadow DOM), React 없음 | `<hyperframes-player>`로 composition을 페이지에 끼워 재생·seek | `player/src/hyperframes-player.ts:97,172,1682` |
| `@hyperframes/shader-transitions` | composition 페이지 안 | WebGL | 장면 사이 셰이더 전환 | `shader-transitions/package.json` description |
| `@hyperframes/studio-server` | Node(로컬) | Hono | Studio가 부르는 API(파일, history, 렌더 등). 기본 `preview`는 CLI의 Hono가 빌드된 SPA와 함께 제공 | 0절 |
| `@hyperframes/sdk-playground` | 브라우저 | GSAP + sdk | SDK 예제 놀이터 | `sdk-playground/package.json` 의존성 |

브라우저가 아닌 쪽(참고): `engine`(Puppeteer + FFmpeg 캡처), `producer`(렌더 조율), `cli`, `lint`, `parsers`, `inspector`(Puppeteer로 요소 위치 찾기), `aws-lambda`·`gcp-cloud-run`(분산 렌더), `share`(리뷰 공유).

정리: 화면이 둘이다. **영상 자체**는 프레임워크 없는 HTML + core runtime(+ GSAP 같은 작성자 라이브러리)로 돌고, **편집기**만 React다. 편집기는 영상 페이지를 iframe으로 띄우고 runtime의 편집 bridge로 요소를 고른다(추론: `editingPort.ts`·`bridge.ts` 이름 기준, 상세는 앞 절).
