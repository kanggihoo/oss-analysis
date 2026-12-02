---
sha:
  rea: "2e59f08992271b10bedfe92b1d39fdfa521d2d21"
  craft-anything: "8374ad71544f2cc44698ea74ef990aa31600bac6"
created: 2026-11-29
updated: 2026-12-01
sources:
  - rea/README.md
  - rea/docs/reference/supported-targets.md
  - rea/src/contracts/toolFamilyIds.ts
  - rea/src/application/ReconstructionObligationLedgerService.ts
  - rea/src/application/investigation/InvestigationWorkflows.ts
  - craft-anything/README.md
  - craft-anything/docs/tools.md
  - craft-anything/crates/engines/src/lib.rs
  - craft-anything/crates/engines/src/table.rs
  - craft-anything/crates/engines/src/cdp.rs
  - craft-anything/crates/engine/src/tools/browser_tools.rs
  - craft-anything/crates/engine/src/tools/web_tools.rs
  - rea/src/browser/CdpCaptureEvents.ts
  - rea/src/browser/PlaywrightScenarioBrowser.ts
  - rea/src/browser/history/MitmproxyCaptureAdapter.ts
---

# REA vs Craft Anything 비교 및 장단점

- 개별 분석: [rea overview](./rea/overview.md) · [craft-anything overview](./craft-anything/overview.md)
- frontmatter `sha`는 레포별 기준 SHA다(멀티 레포 비교 문서이므로 맵 형식으로 표기).
- **검증 수준 범례**: `코드 확인`(소스·스펙에서 직접 확인), `문서 확인`(README·docs·`docs/tools.md` 기준, 코드 본문 미대조), `추론`(구조·시그니처·설계 비교로 도출), `미확인`(실행·테스트 미수행 영역).

---

## 1. 한눈에 보는 결론 및 전체 비교표

**결론**: **`rea`는 외부 코딩 에이전트에 꽂아 쓰는 리버스 엔지니어링 전용 MCP/CLI 도구 모음**이고, **`craft-anything`은 조사 → 코드 생성 → 원본 비교 → 수정 반복(Study → Build → Check → Refine)까지 직접 오케스트레이션하는 올인원 리빌드 앱**이다. 둘 다 대상을 분석해 증거를 남긴다는 점은 닮았지만, `rea`는 **증거·원장 반환까지**를 책임지고 `craft-anything`은 **Clean room 기본값과 자동 재구현·검증 루프**까지 내장한다 (`코드 확인`).

| 비교 항목 | `rea` (`morluto/rea`) | `craft-anything` (`storytold/craft-anything`) | 검증 수준 |
|---|---|---|---|
| **버전 / 성숙도** | v6.10.1 (`package.json`, Node `^22.23.4 \|\| ^24.22.1 \|\| >=26.12.1`) | v0.6.1 (`Cargo.toml`, **early alpha** — `README.md`) | 코드·문서 확인 |
| **구현 스택** | Node.js / TypeScript + 외부 브리지(`bridge/`) + `native/windows` | **100% Rust** 워크스페이스(13개 library crate + 3개 앱 + `xtask/`) | 코드 확인 |
| **핵심 역할** | 대상 내부 정밀 분석 후 **Evidence·원장 반환** (해석·코드 작성은 호출 에이전트 몫) | 대상 조사 → 코딩 에이전트로 **새 프로젝트 빌드** → **원본 대조 검사·재다듬기 반복** | 코드·문서 확인 |
| **조사 범위 모드** | **Deep 전제** (바이너리·코드·IPC·네트워크 내부 열람 기본) | **Clean room 기본값** (내부 열람 차단) + **`--deep` / `deep_mode` 스위치**로 Deep 전환 | 코드 확인 |
| **네이티브 분석 엔진** | 자체 디컴파일러 없음. **Hopper·Ghidra·IDA·Kuna** 4대 외부 엔진 브리지 래핑 | **자체 Rust 디스어셈블러·pseudo-C 디컴파일러(`crates/disasm`)** 내장 + 외부는 Ghidra·Rizin·Cutter·GDB 선택 연동 | 코드 확인 |
| **기록 모델** | `EvidenceLedger` + `UnknownEvidence` + 호출경로·비교·재구성 의무 원장(`ReconstructionObligationLedgerService`) | `Evidence` + `Unknown` 위에 **`brief → plan → hypothesis → finding(증거 ID 필수) → handoff → journal → report`** 강제 기록 | 코드 확인 |
| **재구현·검증 지원** | 내장 빌드/리파인 루프 없음. 대신 웹·데스크톱 **RL/agent environment** 캡처·replay 제공 | **Study → Build → Check → Refine** 루프 내장 + 사람 질문/승인 인박스(`person-inbox`) | 코드 확인 |
| **제공 인터페이스** | CLI + MCP 서버(stdio / streamable HTTP) | **데스크톱 GUI(`egui`: Simple / Advanced)** + CLI + MCP 서버 + 웹 WASM 뷰어 | 코드 확인 |
| **라이선스** | MIT (`LICENSE`, 제3자 자료 별도) | `MIT OR Apache-2.0` (`LICENSE-MIT`, `LICENSE-APACHE`, 브랜드 상표·`vendor/wgpu-hal/` 별도) | 코드 확인 |

---

## 2. 공통점 (왜 비슷해 보이는가)

두 프로젝트는 모두 **"AI 에이전트가 대상을 추측하지 않고 검증된 근거 위에서 동작하게 한다"**는 같은 문제를 풀기 때문에 핵심 설계 패턴이 상당히 겹친다 (`추론`).

1. **신뢰도·한계가 붙은 Evidence 모델**:
   - `rea`: `confidence`가 `observed | derived | inferred`로 나뉘며 `authority`·`limitations`·`evidence_links`가 붙는다 (`코드 확인`: [rea/overview.md](./rea/overview.md#L36), `ReconstructionObligationLedgerService.ts`).
   - `craft-anything`: `Evidence`가 `Confidence(observed/derived/inferred)`·`Authority(5종)`·`Coverage(examined/total/next_offset)`·`Limitation`·`Environment(clean_room 플래그)`를 가진다 (`코드 확인`: [evidence-record.md](./craft-anything/capabilities/evidence-record.md)).
2. **큰 결과 요약 + 페이징 전달**:
   - `rea`: `ToolResultDelivery`와 `inspectAnalysisView`로 큰 결과를 inline budget에 맞춰 요약·페이지로 줄이고 전체는 Evidence로 다시 읽는다 (`코드 확인`: [rea/overview.md](./rea/overview.md#L47)).
   - `craft-anything`: 큰 결과를 요약 먼저 반환하고 `core_evidence_browse`로 페이징 조회한다 (`문서 확인`: `craft-anything/README.md`).
3. **Unknown(미해결 질문) 분리 추적**:
   - 둘 다 분석 중 확정하지 못한 사실을 억지로 결론내지 않고 `Unknown`으로 분리 기록해 후속 프로브·검증 대상으로 남긴다 (`코드 확인`: `InvestigationWorkflows.ts`, [unknown-ledger.md](./craft-anything/capabilities/unknown-ledger.md)).
4. **MCP 도구 점진 노출**:
   - 수백 개 도구를 한 번에 모델 컨텍스트에 싣지 않는다. `rea`는 19개 tool family(`toolFamilyIds.ts`)와 `ProgressiveToolCatalog`로, `craft-anything`은 `core` 툴셋(36개)을 먼저 공개하고 `enable_toolset`으로 17개 툴셋을 확장한다 (`코드 확인`: [rea/overview.md](./rea/overview.md#L43), [craft-anything/overview.md](./craft-anything/overview.md#L41)).
5. **겹치는 분석 도메인**:
   - 네이티브 바이너리, JavaScript/Electron, 웹(CDP/네트워크 캡처), .NET, Android(JADX/Apktool/ADB), Apple, 펌웨어, 패킷 캡처, Frida/GDB/Rizin 런타임 계측까지 조사 대상 스펙트럼이 대부분 겹친다 (`코드 확인`).

---

## 3. 조사 파트 심층 비교 (`craft-anything --deep` vs `rea`)

겉만 보는 Clean room 모드를 제외하고 **내부를 뜯어보는 조사 파트(`craft-anything --deep` vs `rea`)만 떼어놓고 비교해도** 4가지 구조적 차이가 있다.

### 3.1 네이티브 분석 엔진: 외부 4대 엔진 브리지 vs 자체 Rust 엔진 내장

- **`rea`**: 네이티브 디스어셈블·디컴파일을 자체 구현하지 않고, 사용자가 설치한 **Hopper, Ghidra, IDA, Kuna** 4대 상용·오픈소스 엔진에 `bridge/`를 통해 연결한다 (`코드 확인`: [rea/overview.md](./rea/overview.md#L46), `문서 확인`: `supported-targets.md`). 이미 IDA나 Hopper 환경이 갖춰진 리버서에게 유리하다.
- **`craft-anything`**: `crates/formats`(I/O 없는 파서)·`crates/disasm`(자체 디스어셈블러·pseudo-C 디컴파일러)·`crates/js`를 **100% Rust로 내장**해 외부 엔진을 하나도 설치하지 않아도 바로 디컴파일·정적 분석이 돌아간다 (`코드 확인`: [craft-anything/overview.md](./craft-anything/overview.md#L102-L110)). 외부 엔진은 선택 사항(`crates/engines/src/table.rs`: Ghidra, adb, JADX, Apktool, Chromium, Java, Rizin, Vineflower, plus `gdb.rs`, `cutter.rs`, `frida.rs`)이며 **Hopper·IDA·Kuna는 연결하지 않는다** (`코드 확인`).

### 3.2 조사 범위 제어: Clean room 3중 방어막 vs Deep 전용

- **`rea`**: 대상 내부를 깊이 파는 것이 전제이므로 별도의 Clean room 제한 계층이 없다 (`문서 확인`: `rea/README.md`).
- **`craft-anything`**: 기본값이 Clean room이며, 아래 **3개 층**으로 내부 열람을 막는다 (`코드 확인`: [clean-room-mode.md](./craft-anything/capabilities/clean-room-mode.md)):
  1. **정적 허용 목록(`clean_room::TOOLS`, 109개)**: `Engine::call`이 동의·사용 가능성 검사보다 먼저 `!allows(id)`를 `feature_missing`으로 거부하고, MCP `tools/list`·CLI 목록에서도 숨긴다.
  2. **허용 도구 내 자체 축소**: 예컨대 `web_site_capture`는 Clean room일 때 `include_html`을 `false`로 강제하고, `css_variables`·`font_faces`·`class` 이름 등을 제거한 뒤 방문자가 보는 스크린샷·텍스트·측정 레이아웃만 남긴다.
  3. **빌더용 `off_limits` 검사**: `core_action_approve`·`build_command_run` 등이 원본 폴더 경로나 원본 사이트 호스트에 닿는 `Read`/`Write`/`Glob`/`Grep`/`Bash`/`WebFetch`를 승인 정책보다 먼저 거부한다.
  - **구현상의 허점(코드 확인)**: `settings_set`이 허용 목록에 있고 동의가 필요 없어, `deep_for_run` 플래그로 고정되지 않은 세션에서는 에이전트가 `settings_set{deep_mode: true}`로 모드를 풀 수 있다 ([clean-room-mode.md](./craft-anything/capabilities/clean-room-mode.md) R-09).

### 3.3 기록·작업 기억 모델: 증거 원장 중심 vs 조사 사고 흐름 강제

- **`rea`**: `EvidenceLedger`·`UnknownEvidence`와 함께 이미 수집된 증거를 조합하는 분석 워크플로(`buildCallPathEvidence`, `correlateStaticAndRuntime`, `findChangedBehavior`, `verifyReconstruction`, `ReconstructionObligationLedgerService`)를 제공한다 (`코드 확인`: `InvestigationWorkflows.ts`, `ReconstructionObligationLedgerService.ts`). 단, 조사 계획이나 최종 리포트 서술은 호출한 에이전트가 맡는다.
- **`craft-anything`**: 증거와 Unknown 위에 **조사 작업 기억 자체를 엔진 도구로 강제**한다 (`코드 확인`: [investigation-memory.md](./craft-anything/capabilities/investigation-memory.md), [investigation-report.md](./craft-anything/capabilities/investigation-report.md)):
  - `core_brief_write` → `core_plan_update` → `core_hypothesis_record` → `core_finding_record`(**원장에 존재하는 증거 ID가 없으면 기록 거부**, 단 내용·신뢰도 일치까지는 검증 안 함) → `core_handoff_write`
  - 모든 도구 호출은 `Engine::call`이 `journal`로 자동 보존해 `core_journal_read`로 재조회 가능
  - `core_report_write`가 finding·가설·질문·증거를 묶어 Markdown/HTML 보고서를 자동 생성

### 3.4 특화 분석 대상 비교

| 영역 | `rea` 특화/강점 (`문서 확인`: `supported-targets.md`) | `craft-anything` 특화/강점 (`문서 확인`: `docs/tools.md`) |
|---|---|---|
| **네이티브·시스템** | **IDA·Hopper·Kuna·Ghidra**, Linux 크래시(pwntools/pwndbg), 커널 모듈(`.modinfo`), ELF 하드닝·DWARF, Windows shortcut(`.lnk`) | 자체 Rust pseudo-C, DOS load image, **함수 간 value flow / build 매칭(`app_builds_line_up`)**, Ghidra·Rizin·Cutter·GDB |
| **펌웨어·하드웨어·패키지** | **Binwalk·Unblob·UEFI NVRAM**, Switch NSO/NRO·NDS ROM, **sigrok 라디오/로직 신호**, deb·NuGet·VSIX·OCI·PyInstaller·Deno, GPU code object(PTX/CUBIN)·AI 모델(GGUF/safetensors) | `firmware_regions_list`·`firmware_image_extract`, **AI 모델 가중치(`formats_ai_weights_show`)**, 라디오 디코더(`radio_recording_decode`), sBPF(Solana) |
| **게임·에셋** | IL2CPP(`global-metadata.dat`), Godot PCK | **Unreal pak/IoStore 목록·추출·텍스처 내보내기**, **Unity bundle/assets 목록·에셋 내보내기** + IL2CPP |
| **웹·Electron** | CDP·HAR/SAZ·mitmdump, AST 모듈/IPC 그래프, semantic trace, **웹·데스크톱 RL/agent environment 빌드·replay** | **웹 리빌드용 다중 폭 캡처(`web_site_capture`)**, 메뉴/다이얼로그 상태 캡처(`web_page_states_capture`), **stand-in 백엔드 생성**, **픽셀 비교(`web_pixels_compare`)**, JS 코드 커버리지 |
| **모바일·관리형 언어** | Android JADX·Apktool·**JEB MCP**·Flutter·adb, .NET CIL 정적 분석, Apple·Harmony graph | Java **Vineflower 디컴파일**, .NET **ILSpy 디컴파일**·재구성 검사, Apple **NIB/Asset catalog 디코드·UI action trace**, Android/Apple/Harmony app graph |

---

### 3.5 웹 네트워크 캡처: proxy가 아니라 browser의 CDP

**둘 다 직접 proxy를 띄워 traffic을 가로채지 않는다.** live 관찰은 Chromium의 CDP(Chrome DevTools Protocol)에서 network event를 받고, proxy 도구는 **이미 저장된 capture 파일**을 읽는 데만 관여한다 (`코드 확인`: 아래 파일, proxy 실행 코드가 없다는 점은 `mitm`·`proxy` 검색 기준).

| 구분 | `rea` | `craft-anything` |
|---|---|---|
| live 관찰 | `inspect_web_page`: 지정한 CDP endpoint에 attach(`src/browser/CdpCaptureEvents.ts`). browser scenario: `playwright-core`로 launch 또는 `connectOverCDP`, `request`·`response` event 수집(`PlaywrightScenarioBrowser.ts`, `PlaywrightScenarioEvents.ts`) | 자체 Rust CDP client(`crates/engines/src/cdp.rs`). `web_walkthrough_record`는 endpoint가 없으면 Chromium을 띄우고 `Network.enable`(`browser_tools.rs`) |
| HAR | 저장된 HAR 읽기 | CDP event를 HAR 1.2로 저장(`har_from_network`), 웹 Study의 `original.har` → `web_standin_*`가 loopback stand-in 백엔드로 응답 |
| mitmproxy | 저장된 `.mitm` flow 해독만. 사용자가 준비한 `mitmdump` 12.3.1을 `--no-server`로 실행(`MitmproxyCaptureAdapter.ts`, `bridge/mitmproxy/capture.py`), Linux 전용 | 실행하지 않음. engine 목록의 manual 항목(`crates/engines/src/table.rs:475`)뿐이고, `.mitm` 입력은 HAR로 export하라는 오류(`web_tools.rs:301`) |
| 그 밖의 capture | Fiddler SAZ, aioquic qlog. packet capture는 TShark(Linux)로 기존 파일 읽기 | packet capture 읽기(`packets_*`, TShark는 선택) |

한계(`추론`): CDP 방식은 그 browser 안의 traffic만 본다. native app·mobile app의 HTTPS를 가로채려면 mitmproxy 같은 proxy를 따로 띄워 capture를 만든 뒤 입력해야 한다.

---

## 4. 조사 이후 흐름: 재구현·검증 루프

### `rea`: 증거·의무 원장까지 담당
- `rea`는 `build_reconstruction_obligation_ledger` 등으로 재구현해야 할 대상의 의무 항목과 근거 링크를 정리해 줄 뿐(`코드 확인`: `ReconstructionObligationLedgerService.ts`), **실제로 코드를 생성하고 컴파일·실행·비교하는 루프는 내장하지 않는다**.
- 대신 웹(`buildEnvironment`)과 데스크톱(`DesktopBuildComputers`) 대상을 녹화해 **재현·채점 가능한 에이전트 환경(RL environment)**으로 내보내고 replay하는 기능을 둔다 (`코드 확인`: [rea/overview.md](./rea/overview.md#L58-L59)).

### `craft-anything`: Study → Build → Check → Refine 자동 루프 내장
- [rebuild-loop.md](./craft-anything/capabilities/rebuild-loop.md) 기준, 대상 종류(`TargetKind`: 웹사이트·게임·앱·자체 앱)를 판별한 뒤 아래 사이클을 자동으로 돈다 (`코드 확인`):
  1. **Study**: 조사 도구로 `capture/` 생성 (Clean room이면 방문자 시점만).
  2. **Build**: 외부 코딩 에이전트(Claude Code, ACP 호환 Copilot/Grok/Codex 등) 또는 내장 API 에이전트를 호출해 `app/` 디렉터리만 수정하게 함 ([builder-brief.md](./craft-anything/capabilities/builder-brief.md)).
  3. **Check**: `TargetKind`에 맞는 검사 목록 실행 (`CheckResult`에서 **작동 여부 `passed`**와 **원본 일치도 `good`**를 분리 평가하며, 비교하지 못한 것은 통과로 치지 않음 — [check-contract.md](./craft-anything/capabilities/check-contract.md)).
  4. **Refine**: 고칠 수 있는 실패(`can_refine=true`)가 남으면 측정된 차이를 다음 턴 메시지로 되돌림.
- **멈춤 조건 3종**: 재다듬기 상한(`max_rounds`: 앱 기본 6, CLI·도구 기본 2), 작동하지 않는 라운드 연속 10회, `app/` 파일 해시 무변경 턴 연속 2회 (`코드 확인`: [rebuild-loop.md](./craft-anything/capabilities/rebuild-loop.md)).
- **사람 개입 채널**: 파일 기반 인박스(`<id>.request.json`/`<id>.answer.json`)로 질문·행동 승인을 주고받고, 사람이 작업 중 남긴 중간 노트를 턴 중/턴 뒤에 주입한다 ([person-inbox.md](./craft-anything/capabilities/person-inbox.md)).
- **코드 확인으로 드러난 한계/버그** ([craft-anything/overview.md](./craft-anything/overview.md#L77-L81)):
  - 재구성 원장(`rebuild-ledger`)이 리빌드 루프와 연결돼 있지 않고 별도 도구로만 호출된다.
  - `game-self-test` 판정이 반대로 구현돼 있다(`kinds/self_test.rs:87-101`).
  - `max_rounds`가 실행을 넘어 영속화되지 않으며, `rebuild_start` 도구는 설정의 `good_enough` 값을 읽지 않는다.

---

## 5. 레포별 장단점

### `rea` (`morluto/rea`)

**강점**
- **리버싱 전문 엔진 커버리지**: Hopper·IDA·Ghidra·Kuna 4대 엔진을 모두 지원해, 이미 쓰는 상용/전문 디컴파일러와 바로 결합된다 (`문서 확인`).
- **시스템·바이너리·펌웨어 깊이**: 펌웨어(UEFI/Binwalk/Unblob), 리눅스 크래시·커널 모듈·pwntools/pwndbg, 다양한 패키지/단독 실행 파일(PyInstaller/Deno/ROM/GPU PTX)까지 포맷 지원이 매우 넓다 (`문서 확인`).
- **가볍고 성숙한 배포**: v6.10.1로 버전이 높고 `npx rea-agents setup` 한 줄로 Node.js 환경의 기존 에이전트에 MCP/스킬을 연결한다 (`문서 확인`).
- **재현 환경(RL/Desktop) 수출**: 웹·데스크톱 시나리오를 캡처해 replay/채점 환경으로 만드는 데 특화돼 있다 (`코드 확인`).

**약점·한계**
- **외부 엔진 의존성**: 자체 네이티브 디컴파일러가 없어 네이티브 바이너리 심층 분석 시 Hopper/Ghidra/IDA/Kuna 중 하나가 별도로 필요하다 (`코드 확인`).
- **재구현 자동화 부재**: 코드를 직접 생성하고 원본과 반복 비교·수정해 주는 리빌드 루프나 GUI 워크벤치가 없다 (`코드 확인`).
- **Clean room 격리 없음**: 내부 열람을 막는 모드가 없어, 법적/설계상 클린룸 구현이 필요한 워크플로에는 별도 방화벽이 필요하다 (`추론`).

### `craft-anything` (`storytold/craft-anything`)

**강점**
- **무의존성 올인원 Rust 엔진**: 외부 디컴파일러 없이 자체 디스어셈블러·pseudo-C·파서가 바로 동작하며, 데스크톱 GUI(Simple/Advanced)·CLI·MCP·웹 WASM까지 한 엔진(`ToolSpec`)으로 구동된다 (`코드 확인`).
- **Clean room 기본값 + Deep 전환**: 기본적으로 원본 내부를 가리고 겉모습만으로 재구현하도록 강제하며, 필요 시 `--deep`으로 전환할 수 있다 (`코드 확인`).
- **엔드투엔드 자동 리빌드 루프**: Study → Build → Check → Refine, `passed`/`good` 분리 판정, 멈춤 조건 3종, 사람 승인/노트 인박스까지 재구현 파이프라인이 완성돼 있다 (`코드 확인`).
- **구조화된 조사 작업 기억**: `brief → plan → hypothesis → finding(증거 ID 필수) → journal → report`로 에이전트의 조사 사고 과정을 강제 기록한다 (`코드 확인`).
- **게임·웹 리빌드 특화**: Unreal/Unity 에셋 추출, 웹 다중 폭/상태 캡처, stand-in 백엔드, 픽셀 비교 등 "다시 만들기"에 바로 쓰이는 도구가 많다 (`문서 확인`).

**약점·한계**
- **초기 알파 단계(v0.6.1)**: 소스 코드에서 `game-self-test` 판정 반전, `rebuild-ledger`와 루프 미연결, `settings_set`으로 Clean room을 풀 수 있는 구멍 등 미성숙한 지점이 확인된다 (`코드 확인`).
- **빌드·실행 진입 장벽**: Rust 1.97+ 등 빌드 요구사항이 높고, 리빌드 루프는 외부 코딩 에이전트(Claude Code 등) 설치·인증이 필요하다 (`문서 확인`).
- **Hopper·IDA·Kuna 미지원**: 상용/전문 네이티브 디컴파일러 브리지는 Ghidra·Rizin·Cutter·GDB에 비해 폭이 좁다 (`코드 확인`).

---

## 6. 선택 기준 및 2중 구조(병행) 설계 가이드

### 상황별 선택 기준

| 사용 목적 | 추천 | 이유 |
|---|---|---|
| 기존 코딩 에이전트에 **바이너리·펌웨어·시스템 리버싱 도구**만 붙여 쓰고 싶을 때 | **`rea`** | IDA/Hopper/Ghidra/Kuna 브리지 + 시스템/펌웨어/패키지 파서 성숙도 |
| **"이 웹/앱/게임을 비슷하게 새로 만들어줘"**를 Clean room·자동 비교 루프로 돌릴 때 | **`craft-anything`** | Clean room 기본값 + Study→Build→Check→Refine + GUI |
| 외부 엔진 설치 없이 **함수·pseudo-C·증거를 GUI로 보며** 조사하고 싶을 때 | **`craft-anything --deep`** | 자체 Rust 디컴파일러 + Advanced 워크벤치 GUI |
| 웹·데스크톱 작업을 **에이전트 평가/RL 환경**으로 캡처·replay하고 싶을 때 | **`rea`** | `buildEnvironment`·`DesktopBuildComputers` 내장 |

### `rea` + `craft-anything` 2중 구조에 대한 판단

**`rea`로 수집한 원시 증거를 그대로 `craft-anything` Clean room에 넘기는 직결 2중 구조는 적합하지 않다** (`추론`):
1. **Clean room 전제 훼손**: `rea` 증거는 디컴파일·JS 소스·IPC 등 원본 내부(Deep) 정보다. 이를 구현 단계에 넘기면 도구를 Clean room으로 돌려도 이미 내부 구현이 오염된다.
2. **증거 포맷 비호환 및 도구 중복**: `rea`(`evidence_format: 2`, [rea/overview.md](./rea/overview.md#L30))와 `craft-anything`(`craft-anything-evidence-bundle` v1, [evidence-record.md](./craft-anything/capabilities/evidence-record.md))은 스키마가 호환되지 않으며, 웹·Electron·모바일 등 대다수 도구가 겹친다.

**2중 구조가 실제로 유효한 방식 — "원시 증거 전달"이 아니라 "동작 스펙 정제"로 끊는 2단계** (`추론`, [craft-anything/overview.md](./craft-anything/overview.md#L71) 개선안 I와 동일 원리):
1. **1단계 (Deep 분석 → 동작 스펙 정제)**: `rea`(특히 IDA·Hopper·펌웨어·커널 등 고난도 대상) 또는 `craft-anything --deep`으로 원본을 분석한 뒤, 내부 코드·심볼·구현 세부는 제거하고 **외부에서 관찰 가능한 동작 규칙·입출력·경계 조건만 스펙 문서로 정리**한다.
2. **2단계 (격리된 구현·대조 검증)**: 원본 파일과 1단계 원시 증거를 읽을 수 없는 별도 세션에 정제된 스펙만 넣어 구현하고, 검증은 `craft-anything` 방식처럼 **원본과 재구현물의 실행 결과·화면·테스트 출력만 비교**한다.

---

## 7. 확인 한계

- 두 레포 모두 **정적 코드·문서 읽기만 수행**했고 실제 빌드·도구 실행·벤치마크는 하지 않았다 (`미확인`).
- `rea`는 `2e59f08` 기준 feature map(20행 + 공유 계약 4)과 README·`supported-targets.md`·일부 진입점 파일만 확인했으며, 개별 포맷 파서와 `bridge/` 프로토콜 본문은 미탐색이다.
- `craft-anything`은 `8374ad7` 기준 승인 범위 1~11행 기능 스펙(`ready` 11개)과 `docs/tools.md`·`crates/engines/`를 확인했으며, 행 12~20(도구 본체, 에이전트 어댑터 개별 구현, UI, 플러그인) 본문은 미탐색이다.
