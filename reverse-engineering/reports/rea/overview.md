---
sha: "2e59f08992271b10bedfe92b1d39fdfa521d2d21"
created: 2026-10-14
updated: 2026-11-28
summary: "Ghidra·IDA·JADX·Binwalk 등 외부 엔진과 자체 파서로 바이너리·앱을 분석해 Evidence로 반환하는 리버스 엔지니어링 CLI·MCP 서버"
tags: [reverse-engineering, binary-analysis, ghidra, mobile-re, evidence-record, mcp-server]
---

# REA (Reverse Engineer Anything) Analysis Overview

검증 수준: **코드 확인** / **문서 확인**(README·docs 기준, 코드 미대조) / **추론** / **미확인**

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/morluto/rea`
- **작업트리 상태**: Clean
- **분석 목적**: 학습 (MCP 서버 / Evidence 기반 도구 설계 이해). 1·2·4·6·7번 행처럼 목적에 닿는 곳은 잘게, 대상별 분석기는 묶어서 나눴다.
- **패키지**: `rea-agents` 6.10.1, Node `^22.23.4 || ^24.22.1 || >=26.12.1` (코드 확인: `package.json`)
- **라이선스**: MIT — `LICENSE`. 제3자 자료는 각자 라이선스: `THIRD_PARTY_NOTICES.md`, `licenses/`, `third_party/evmole/LICENSE`, `third_party/pwndbg/LICENSE.md`. Hopper·IDA·JEB 같은 상용 도구 사용권은 주지 않는다(문서 확인: README License)
- **분석 대상 제품**: 루트 패키지 하나(CLI + MCP 서버), `bridge/`(외부 도구 안에서 도는 Java·Python·Swift), `native/windows`, `website/`
- **스펙 범위**: feature map만 (2026-11-28 사용자 요청). 기능 스펙 미작성
- **방식**: 빌드·실행 없이 정적으로 읽었다

### 이전 기준(`60c0880`, 2026-10-14) 대비

| 항목 | 이전 6.4.0 | 현재 6.10.1 | 근거 |
|---|---|---|---|
| 규모 | — | 9697 files changed, +2,297,788 / −306,919 | `git diff --shortstat 60c0880..HEAD` |
| 구조 | — | `src/`에 `ports/`, `providers/`, `resources/`, `desktop/`, `uefi/`, `kuna/` 등 추가 | `git ls-tree` 비교 (코드 확인) |
| 대상 확대 (6.9) | — | standalone 실행 파일, firmware container, NTFS, API contract, V8 code cache, desktop task build, plugin 설치 | `CHANGELOG.md` (문서 확인) |
| 대상 확대 (6.10) | — | UEFI, Android boot/OTA, 패키지 metadata, ELF 진단 확대 | `CHANGELOG.md` (문서 확인) |
| 호환성 | — | **Evidence revision 2**(`evidence_format: 2`): 이전 Evidence·snapshot은 다시 만들어야 한다. MCP `full` schema profile 제거, `rea <command> --mcp` 대신 `rea mcp` | `CHANGELOG.md` 6.10.0 BREAKING (문서 확인) |

---

## 2. 프로젝트 개요

에이전트가 **로컬 대상(바이너리, 앱, 웹 캡처, 실행 중 동작)을 리버스 엔지니어링**하도록 해 주는 CLI·MCP 서버다. 외부 엔진(Hopper, Ghidra, IDA, Kuna, JADX, Binwalk 등, 사용자가 설치)을 감싸고, 많은 파일 형식은 자체 parser로 읽는다. 결과는 출처가 붙은 **Evidence**(관찰한 결과 기록)로 돌려주고, 의미 해석과 코드 작성은 호출한 에이전트가 한다. (문서 확인: README. Evidence의 `confidence`가 `observed | derived | inferred`인 것은 코드 확인: `src/domain/evidence.ts:253`)

### Feature map

| 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|
| 1. MCP 서버 기동·전송 | `rea mcp`(stdio) / `--http`(streamable HTTP) → 설정 해석 → 서버 연결·종료. tool 실행 내용은 제외 | `scripts/rea.mjs` · `src/main.ts` `run`, `runMcpHttpEntrypoint` · `src/main/deferredRuntime.ts` · `src/server/http/serveStreamableHttp.ts` | S4 | 핵심 | `capabilities/mcp-server-runtime.md` · 미작성 | 코드 확인(분기·기동 함수) |
| 2. tool 등록·노출 범위 | 계약 묶음 → family 19개 → 서버 등록. family 선택, schema profile, 점진 노출(`ProgressiveToolCatalog`) | `src/server/createServer.ts` · `src/contracts/toolContracts.ts`, `toolFamilyIds.ts` · `src/server/ProgressiveToolCatalog.ts` | S4 | 핵심 | `capabilities/tool-catalog.md` · 미작성 | 코드 확인(family·등록·hot tool 비활성화) |
| 3. CLI one-shot 실행 | argv → 필요한 command registrar만 load → 분석 1회 실행·출력·종료 | `src/cliOneShot.ts` `runOneShotCli` · `src/cli/cliCommandRegistrations.ts` · `src/application/DirectAnalysis.ts` `runDirectAnalysis` | 4, S1 | 핵심 | `capabilities/cli-one-shot.md` · 미작성 | 코드 확인(등록표·`runDirectAnalysis`) |
| 4. 분석 세션·provider 선택 | 대상 open → deep provider 하나 선택 + 겹치지 않는 보조 provider 라우팅 → 재사용·snapshot·close | `src/application/binary/BinarySession.ts` · `AnalysisProviderRegistry.ts` · `SessionProviderRouter.ts` | S2, S3 | 핵심 | `capabilities/analysis-session.md` · 미작성 | 코드 확인(registry·router 생성 규칙). 세션 수명·snapshot 본문은 미확인 |
| 5. native 분석 operation | 함수·참조·문자열·decompile 조회, 합성 workflow, 함수 matching. 엔진은 Hopper/Ghidra/IDA/Kuna | `src/application/EnhancedTools.ts` · `src/{ghidra,hopper,ida,kuna}/*Provider.ts` · `bridge/{ghidra,ida}`, `bridge/hopper_bridge.py` · `src/application/native/` | 4 | 핵심 | `capabilities/native-analysis.md` · 미작성 | 코드 확인(진입점 심볼). 엔진별 bridge protocol은 미확인 |
| 6. 결과 전달·budget·paging | 결과가 크면 요약·부분·페이지로 inline 크기를 줄이고 전체는 Evidence로 다시 읽기 | `src/server/ToolResultDelivery.ts` · `src/application/analysisView/AnalysisViewService.ts` `inspectAnalysisView` | 2, S1 | 핵심 | `capabilities/result-delivery.md` · 미작성 | 코드 확인(진입점 심볼) |
| 7. 조사 workflow | Evidence 누적·bundle import/export·비교·unknown 추적·재구현 의무 ledger, guided prompt·guidance 검색 | `src/application/investigation/` `EvidenceLedger`, `InvestigationWorkflows.ts` · `src/application/ReconstructionObligationLedgerService.ts` · `src/server/registerPrompts.ts` | S1 | 핵심 | `capabilities/investigation-workflows.md` · 미작성 | 코드 확인(`EvidenceLedger.record`의 중복·검증). 나머지는 진입점 심볼 |
| 8. artifact inventory·추출 | 디렉터리·archive·installer·standalone 실행 파일의 목록·추출·비교 | `src/artifacts/ArtifactProvider.ts` · `src/resources/` `SafeOutputTree`, `ZipArtifactReader` | S2 | 핵심 | `capabilities/artifact-inventory.md` · 미작성 | 코드 확인(진입점 심볼) |
| 9. 내장 정적 분석기(패밀리) | 외부 엔진 없이 파일 하나 읽기: ELF/PE 진단, Go·Rust·GPU·model·IL2CPP·WASM·EVM·SQLite·패키지(deb/nuget/vsix/OCI/maven)·pyc·V8 cache·signal 등 | `src/composition/capabilityServices.ts` `createCapabilityServices` · 대표 `src/application/binaryDiagnostics/`, `src/go/`, `src/wasm/` | 2, S1 | 핵심 | `capabilities/builtin-format-analyzers.md` · 미작성 | 코드 확인(서비스 조립 목록). 개별 parser는 미확인 |
| 10. 외부 명령·debugger session | objdump·Rizin·Cutter 1회 실행, GDB/Rizin 지속 session, pwntools·pwndbg | `src/application/reverse/ReverseEngineeringService.ts` · `src/contracts/{reverseEngineering,gdb,rizinDebug,cutter}ToolContracts.ts` | S3 | 핵심 | `capabilities/external-debuggers.md` · 미작성 | 코드 확인(tool 이름·서비스 class) |
| 11. JavaScript·Electron 정적 분석 | ASAR/디렉터리 → AST 기반 모듈·IPC 그래프, semantic trace, 버전 비교, source 복구 | `src/application/javascript/` `analyzeJavaScriptApplication`, `traceJavaScriptSemanticsEvidence`, `JavaScriptRecoveryService` | S1 | 핵심 | `capabilities/javascript-analysis.md` · 미작성 | 코드 확인(진입 함수) |
| 12. managed(.NET) | assembly metadata·CIL 읽기와 비교 | `src/dotnet/ManagedStaticProvider.ts` · `src/application/managed/` | S2 | 핵심 | `capabilities/managed-dotnet.md` · 미작성 | 코드 확인(진입점 심볼) |
| 13. 모바일 | APK(JADX)·Apktool·JEB·Flutter·adb 기기, Android/Apple/Harmony application graph | `src/application/android/AndroidAnalysisService.ts` · `ProviderOperationServices.ts` · `adb/AdbDeviceAnalysisService.ts` · `bridge/android/ReaJadxBridge.java` | S3 | 핵심 | `capabilities/mobile-analysis.md` · 미작성 | 코드 확인(진입점 심볼). Apple·Harmony graph는 tool 이름만 |
| 14. firmware·UEFI | Binwalk/Unblob 추출, UEFI volume·NVRAM 검사 | `src/firmware/FirmwareProvider.ts` · `src/uefi/UefiAnalysisProvider.ts` | S3 | 핵심 | `capabilities/firmware-uefi.md` · 미작성 | 코드 확인(진입점 심볼) |
| 15. web 관찰·capture | CDP로 page·bundle·scenario 관찰, script export·source 위치 추적, HAR·pcap·Playwright trace 해석 | `src/application/BrowserObservationService.ts`, `BrowserScenarioCaptureService.ts`, `WebNetworkCaptureService.ts`, `captures/PacketCaptureService.ts` | S1 | 핵심 | `capabilities/web-observation.md` · 미작성 | 코드 확인(진입점 심볼) |
| 16. runtime 관찰·계측 | process scenario capture·비교, Frida, JS Inspector, Electron page 관찰, desktop app state capture | `src/application/process/ProcessSessionCapture.ts` · `frida/FridaInstrumentationService.ts` · `javascript/JavaScriptRuntimeObservationService.ts` · `desktop/DesktopApplicationCapture.ts` | S3 | 핵심 | `capabilities/runtime-observation.md` · 미작성 | 코드 확인(진입점 심볼)(desktop capture는 파일명) |
| 17. agent environment(web) | HAR·scenario capture → environment bundle → MCP로 replay·상태 serve → 원본과 비교 | `src/application/environment/` `buildEnvironment`, `deriveEnvironmentState` · `src/cli/environmentCommands.ts` | 15, S1 | 핵심 | `capabilities/web-environment.md` · 미작성 | 코드 확인(진입 함수) / 동작은 `docs/getting-started/cli.md` 문서 확인 |
| 18. desktop build computer | 컨테이너 desktop에서 작업 녹화 → checkpoint → task 환경 export·채점 | `src/application/desktop/DesktopBuildComputers.ts`, `DesktopBuildCapture.ts` · `bridge/agentenv/` · tool `start_build_computer` 등 8개 | S3 | 핵심 | `capabilities/desktop-build.md` · 미작성 | 코드 확인(진입점 심볼) |
| 19. 설치·진단·갱신·제거 | MCP client 설정 수정·backup·복구, skill 설치, `doctor`, `update`, `uninstall` | `src/application/Setup.ts` `runSetup` · `Doctor.ts` · `Update.ts` · `Uninstall.ts` | 없음 | 부속 | `capabilities/setup-lifecycle.md` · 미작성 | 코드 확인(진입점 심볼) |
| 20. 문서 사이트·plugin 배포 | rea.tools 정적 사이트, Claude/Codex/Cursor plugin manifest | `website/` · `scripts/website.py` · `.claude-plugin/`, `.codex-plugin/`, `.cursor-plugin/` | 없음 | 부속 | `capabilities/distribution.md` · 미작성 | 추론(파일명) |

**공유 계약**

| 계약 | 쓰는 기능 | 진입점·처음 읽을 코드 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|
| S1. Evidence 기록(subject·location·authority·confidence) | 3, 6, 7, 9, 11, 15, 17 | `src/domain/evidence.ts` `evidenceSchema` | `capabilities/evidence-record.md` · 미작성 | 코드 확인(schema 일부) |
| S2. AnalysisProvider port | 4, 5, 8, 12 | `src/ports/AnalysisProvider.ts` · `src/application/binary/CompositeProvider.ts` | `capabilities/analysis-provider.md` · 미작성 | 코드 확인(export·구현 class) |
| S3. process 소유·deadline·정리 | 4, 10, 13, 14, 16, 18 | `src/process/OwnedCommand.ts`, `ProcessOwnership.ts` | `capabilities/process-ownership.md` · 미작성 | 추론(파일·export 이름) |
| S4. tool 계약(입출력 schema) | 1, 2, 3 | `src/contracts/toolContracts.ts` `toolContract` | `capabilities/tool-contract.md` · 미작성 | 코드 확인 |

**대조한 범위와 미탐색 영역**
- 대조: README, `package.json`, `scripts/rea.mjs` 분기, tool family 19개(`toolFamilies.ts`)와 계약 묶음(`toolContracts.ts`), CLI 등록표(`cliCommandRegistrations.ts`), capability 서비스 목록(`capabilityServices.ts`), `docs/`의 guide 파일명, `CHANGELOG.md` 6.5~6.10.1
- family와 행: direct·enhanced→5, native→5·10, artifact→8·9·15(capture), managed→12, firmware·uefi→14, android·apktool·jeb·adb·flutter→13, browser·pcap→15, frida·electron·javascript-runtime→16, application→7·11·17·18, session→4
- 문서와 구현의 차이: 확인하지 않음
- **미탐색: `src/domain/` 대부분(형식별 parser·schema), 각 provider의 bridge protocol, `native/windows`, `tests/`, `scripts/verify*`, `website/`, skill 본문(`.agents/skills/reverse-engineer-anything/references/`)**
- tool 개수와 CLI command 개수는 세지 않았다(`product-catalog.json`은 생성물이라 repo에 없음)

---

## 3. 아키텍처

이번 갱신에서는 그림을 그리지 않았다(2026-11-28 사용자 요청). `diagrams/`의 두 장은 **이전 기준 `60c0880`**이며 현재 구조와 대조하지 않았다.

| 다이어그램 (`60c0880`) | 원본 JSON | 시각화 HTML |
|---|---|---|
| 전체 모듈 구조도 | [structure.json](./diagrams/structure.json) | [structure.html](./diagrams/structure.html) |
| MCP `analyze_javascript_application` 흐름 | [flow.json](./diagrams/flow.json) | [flow.html](./diagrams/flow.html) |

### 읽는 순서
1. `scripts/rea.mjs` — 인자가 MCP(stdio/HTTP), `mcp doctor`, 일반 CLI 중 어디로 가는지 (코드 확인)
2. `src/main.ts` `run` — 기록된 catalog가 있으면 `runDeferred`(검증기를 늦게 load), 아니면 `runEager` (코드 확인, 분기 조건 전체는 미확인)
3. `src/server/createServer.ts` — family 순서대로 서비스 tool 등록 (코드 확인)
4. `src/application/binary/SessionProviderRouter.ts` — deep provider와 보조 provider가 같은 operation을 선언하면 생성 단계에서 오류 (코드 확인). `AnalysisProviderRegistry`는 client를 시작하지 않고 후보를 고르며 등록 순서는 선택에 영향이 없다 (코드 확인: class 주석·정렬)
5. `src/application/` → `src/domain/evidence.ts`

```text
CLI (cliOneShot) ─┐
                  ├─> application ─> provider/port ─> 외부 엔진 · 자체 parser
MCP (createServer)┘        └─> Evidence ─> ToolResultDelivery(MCP) / stdout(CLI)
```
(추론: 위 파일들의 import·export 이름 기준. 전체 의존 방향은 검증하지 않음)

### CLI와 MCP 차이

| 구분 | CLI | MCP |
|---|---|---|
| 프로세스 | 명령 1회 실행 후 종료 | 장시간 서버 (stdio 또는 streamable HTTP) |
| 상태 | 종료하면 소멸. snapshot 파일로 저장 가능(`runDirectAnalysis`의 `snapshotPath`) | 세션과 Evidence를 연결 동안 보유 |
| 결과 | stdout/JSON | 크기 budget에 맞춰 전달(6번 행) |

---

## 4. 질문 (Questions)

- [Q1: 12·14·15·16행은 무엇인가](./questions/q1-targets-12-14-15-16.md) - .NET·firmware는 파일 분석, 15는 브라우저에서 보이는 범위의 웹 분석, 16은 실행 중 동작 기록
- [Q2: 모바일 분석 방식](./questions/q2-mobile-analysis.md) - Android는 JADX·Apktool·JEB·adb, iOS·Harmony는 파일 목록 수준

후속 질문 후보는 [next.md](./next.md).

## 5. 다음 작업 및 연계 링크

- **다음 세션 계획**: [next.md](./next.md)
- **기능 스펙**: 2절 feature map의 "스펙·상태" 칸
- 이전 1차 분석(웹 분석 방식, "되돌린다"의 의미, 에이전트 역할 분담 설명)은 이 파일의 git 기록(`60c0880` 기준)에서, wiki 요약은 `git show b52364d:wiki/projects/rea.md`에서 본다
