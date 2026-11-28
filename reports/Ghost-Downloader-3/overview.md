---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-24
updated: 2026-11-27
summary: "엔진 코어와 Feature Pack 구조로 HTTP·BT·FTP·스트리밍·사이트 파생 다운로드를 지원하는 멀티 프로토콜 다운로더"
tags: [downloader, bittorrent, http-range, plugin-pack, aria2-rpc, browser-extension]
---

# Ghost-Downloader-3 Analysis Overview

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/XiaoYouChR/Ghost-Downloader-3` (branch `main`, 기준 커밋 날짜 2026-11-23)
- **작업트리 상태**: `clean`
- **분석 목적**: PySide6 UI를 떼어내고 핵심 Feature Pack(HTTP·FTP·M3U8/DASH·FFmpeg·YouTube·ZIP·사이트 파생)을 재사용하기 위한 엔진 코어와 pack 계약 파악
- **라이선스**: GNU General Public License v3 (Version 3, 29 June 2007) — `LICENSE`. 하위 디렉터리의 다른 LICENSE 없음 (`git ls-files | grep -i licen`으로 확인). `browser_extension/upstream`은 git submodule(`xifangczy/cat-catch`, clone 안 됨)이라 그 라이선스는 미확인
- **분석 대상 제품**: Python 3.13 / PySide6 데스크톱 앱 본체(`Ghost-Downloader-3.py`, `app/`), 기능 팩 13개(`features/*_pack/`, 팩 zip은 `dist/packs/`에도 커밋됨)와 카탈로그 팩 `features/jack_yao/`, 브라우저 확장(`browser_extension/app/`, MV3 + React, manifest 2.3.4), 보조 실행 파일(`tools/ghd/ghd.c`, `tools/updater/updater.c`), 배포 스크립트(`scripts/`). 앱 버전 `4.5.11`(`app/config/constants.py`)
- **스펙 범위**: 승인: 행 1~10 / 제외: 행 11·12·13·16·17·18·20(사용자 제외: pack 그대로 재사용), 행 14·15·19·21~24(사용자 제외)

---

## 2. 프로젝트 개요

자칭 "The only downloader you need". HTTP, magnet/BT, FTP, M3U8·MPEG-DASH, eD2k, YouTube, Bilibili, GitHub·HuggingFace를 한 앱에서 받는 멀티 프로토콜 다운로더다. 핵심 구조는 **엔진(`app/`) + Feature Pack(`features/`)**이다. 엔진은 Task 큐·저장·이름 충돌·외부 입구(브라우저 확장 WebSocket, aria2 RPC, CLI)를 맡고, 프로토콜별 동작은 pack이 `TaskParser`·`Task`·`TaskStep` 서브클래스로 등록한다. 검증 수준: README 주장은 `미확인`이고, 구조 주장은 아래 표에서 행마다 붙인다.

초기화 단계에서 `git ls-files`와 일부 본문으로 본 구조: Python 274파일 약 4.96만 줄(테스트 포함, `artifacts/Ghost-Downloader-3/static-analysis/tokei.txt`), `features/` pack 코드 약 1.65만 줄(`wc -l`), 테스트 75파일(`tests/`), ADR 32개(`docs/adr/`), 번역 17언어(`app/assets/i18n/`).

### Feature map

<!--
OSS_ANALYSIS_WORKFLOW.md 2장 4번. 한 행 = 스펙 하나의 작업 단위(디렉터리가 아니라 사용 목적과 검증 경계로 묶은 동작).
- 11~20행은 pack마다 고유한 상태·외부 의존이 있어 행을 나눴다. 12행만 같은 계약(HTTP Task 재사용)을 쓰는 pack 4개를 묶은 패밀리다.
- 24행이 20행을 넘는 이유: 엔진 7 + 입구 3 + pack 10 + 주변 4. 목적이 정해지면 목적 밖 행을 패밀리로 더 묶는다.
- 상태: 미작성(파일 없음, 경로는 코드 표기) / draft / ready.
-->

| # | 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|---|
| 1 | 부팅·엔진 조립·단일 인스턴스 | 앱 실행 → 이미 실행 중이면 argv를 기존 인스턴스로 넘김 → `Engine`이 서비스를 조립하고 시작·종료 순서를 정함. 개별 서비스 내부 제외 | `Ghost-Downloader-3.py`, `app/startup.py` `createEngine`, `app/engine.py` `Engine.start`·`stop`, `app/platform/instance.py` `open`·`PrimaryInstance` | 없음 | 핵심 | [boot-engine.md](./capabilities/boot-engine.md) · ready | 코드 확인(`Engine` 전문: 서비스 8개 조립, `start`/`stop` 순서) / 단일 인스턴스·`startup.py`는 시그니처만(추론) |
| 2 | Feature Pack 시스템 | pack 폴더 → `manifest.toml` 검증 → `gdMinVersion` 미달 pack 스킵 → 의존 위상 정렬(순환·누락 의존 pack은 로그 후 스킵) → 모듈 로드·클래스 인스턴스화 → `FeatureService.register`가 parser·설정·파일/URI 연결 등록. 번들 pack을 사용자 폴더에 버전 비교로 복사(seed). 개별 pack 동작 제외 | `app/loader.py` `loadPacks`·`orderedByDependency`·`loadManifest`·`seedPacks`, `app/models/pack.py` `PackManifest`·`FeaturePack`·`PackConfig`, `app/services/feature_service.py` `register` | 없음 | 핵심 | [feature-pack.md](./capabilities/feature-pack.md) · ready | 코드 확인(`loader.py` 전문, `FeatureService` 전문, `FeaturePack` 확장점) / `PackConfig`·`BinaryRuntime` 본문 미확인 |
| 3 | 링크 해석·parser 라우팅 | URL(+옵션) → parser를 `priority` 오름차순으로 `match` → 사전 probe 전이면 첫 후보만 `parse`, probe 후(`isProbed`)면 앞 후보 실패 시 다음으로 폴백하고 마지막은 일반 파일. 호스트당 동시 parse 5개. 클립보드용 `matchPassive`. 호스트별 `clientProfile`·UA 프리셋 | `feature_service.py` `_parse`·`match`·`matchPassive`·`toPresetOptions`, `app/client.py` `buildClient`·`toEmulation`·`matchIdentityPreset` | 2 | 핵심 | [link-routing.md](./capabilities/link-routing.md) · ready | 코드 확인(`_parse`·`match`·`toPresetOptions` 전문, parser 우선순위 14개) / `client.py` 본문 미확인 |
| 4 | Task·Step·옵션 모델 | Task(상태 5개, `steps`, `files`, 선택 여부, `checksums`, `shouldSeed`)와 `TaskStep`(상태 집계, 실행, 직렬화), `TaskOptions` 계열(`ResourceTaskOptions`·`PageTaskOptions`·`MergeTaskOptions`), `TaskError` 단일 오류 경계. 서브클래스는 `__init_subclass__`로 레지스트리 등록 | `app/models/task.py` `Task`·`TaskStep`·`TaskFile`·`TaskOptions`, `app/models/serialization.py` | 없음 | 핵심 | [task-model.md](./capabilities/task-model.md) · ready | 코드 확인(`TaskStep` 전문, `Task` 필드) / `Task` 메서드(`updateStatus`·`run`·`runSeeding`), 직렬화 본문 미확인 |
| 5 | 실행 큐·상태 전이·후처리 | `add`·`start`·`pause`·`delete`(파일 삭제 여부)·`redownload`·`edit`·`updateSelection`·`startAll`·`pauseAll`. 동시 실행 수 `cfg.maxTaskNum`을 넘으면 WAITING으로 되돌리고 `_pump`가 대기열에서 채움. 완료 파일 감시(Missing 자동 제거), 체크섬 계산, 시딩 시작·중지, 디바운스 저장 | `app/services/task_service.py` `TaskService`·`TaskQueue`, `speed_meter.py`, `coroutine_runner.py` | 4, 6 | 핵심 | [task-queue.md](./capabilities/task-queue.md) · ready | 코드 확인(`_dispatch`·`_rebalance`·`_pump` 본문) / 나머지는 시그니처만(추론) |
| 6 | 이름 충돌·Placeholder·저장 복원 | add 시 Output Folder에서 디스크 기준 이름 점유 확인, 선택(둘 다 유지·덮어쓰기[휴지통]·묻기) 적용, 최종 경로마다 Placeholder 생성, `{최종경로}.ghd` Part Path에 미완 데이터. 저장 파일 로드 후 재개 | `task_service.py` `TaskStore.add`·`_createPlaceholders`·`flush`·`loadSaved`, `app/services/name_conflict_queue.py`, `docs/adr/0014`·`0015`, `GLOSSARY.md` | 4 | 핵심 | [name-conflict.md](./capabilities/name-conflict.md) · ready | 코드 확인(`flush`·`loadSaved`: `tasks.jsonl` 줄 단위 저장, 임시 파일 교체, `loadSaved`가 Placeholder 복원; `TaskService.add`가 `TaskStore.add` 결과로 충돌·덮어쓰기 실패를 신호로 내보냄) / 충돌 판정·Placeholder 생성 본문은 추론(`GLOSSARY.md`·ADR 제목) |
| 7 | Task Draft·카테고리·출력 폴더 | 여러 URL 입력 → 병렬 parse → 항목별 수정·재시도 → `confirm`이 add. 카테고리(파일명 매칭, 폴더)로 출력 폴더 결정 | `app/services/task_draft.py` `TaskDraft`, `app/services/category_service.py` `CategoryService` | 3, 5 | 핵심 | [task-draft.md](./capabilities/task-draft.md) · ready | 추론(시그니처만) |
| 8 | 브라우저 확장 연동 서버 | 확장 ↔ 앱 WebSocket(`PROTOCOL_VERSION = 2`): pair 요청·승인, hello, 작업 구독·스냅샷, `create_task`(download·resource·resource_merge·page_media), `task_action`(일시정지·취소·제거·재다운로드·파일/폴더 열기). 후보 포트 5개 | `app/services/browser_service.py` `BrowserService`·`MessageType`·`TaskSource`, `port_listener.py`, `websocket_stream.py` | 3, 5 | 핵심 | [browser-bridge.md](./capabilities/browser-bridge.md) · ready | 코드 확인(enum·상수·핸들러 이름) / 핸들러 본문 미확인 |
| 9 | aria2 호환 RPC | HTTP·WebSocket JSON-RPC 요청(`aria2.addUri` 등) → parse → add, CORS preflight 처리. 지원하는 메서드 범위는 미확인 | `app/services/aria2_rpc.py` `Aria2RpcService.handle`·`_runMethod`·`_addUri` | 3, 5 | 핵심 | [aria2-rpc.md](./capabilities/aria2-rpc.md) · ready | 추론(시그니처만) |
| 10 | CLI `ghd` | `probe·add·tasks·task·pause·start·remove·wait` 8개 명령. 두 번째 프로세스가 primary 인스턴스에 요청을 보내고 JSON 응답을 받음. Windows는 전달용 exe, CLI 설치 | `app/cli.py` `Cli`·`buildParser`, `app/platform/instance.py` `Invocation`·`Reply`, `app/platform/cli_install.py`, `tools/ghd/ghd.c` | 1, 3, 5 | 핵심 | [cli.md](./capabilities/cli.md) · ready | 코드 확인(`Cli` 명령 메서드 8개, `ghd.c` 앞부분) / 본문 미확인 |
| 11 | HTTP(S) 다운로드 | probe(`Range: bytes=1-1` → `content-range`/`content-length`, 실패 시 `bytes=0-0` 폴백) → 파일명·크기·Range 가능 여부 → 가능하면 분할 subworker가 `pwrite`로 한 파일에 씀(분할 파일 병합 없음), 불가하면 단일 스트림. `{출력}.ghd` 기록으로 재개. 헤더·프록시 변경 | `features/http_pack/pack.py` `probe`·`HttpParser`, `features/http_pack/task.py` `HttpTask`·`HttpTaskStep`·`matchRange` | 2, 3, 4 | 핵심 | `capabilities/http-download.md` · 미작성 | 코드 확인(`probe` 앞부분, `HttpParser`, `HttpTaskStep`의 Range·`pwrite` 분기 grep) / 분할 재배치 알고리즘 본문 미확인 |
| 12 | URL 변환·사이트 파생 패밀리 | wrapped_link(thunder 등 감싼 링크를 내부 URL로 풀어 재 parse), GitHub(프록시 사이트 후보 URL 시도), HuggingFace(리포지토리 파일 선택), arXiv(PDF·소스 병렬 probe). 모두 `http_pack` 의존 | `features/wrapped_link_pack/pack.py`, `features/github_pack/pack.py` `GitHubParser`, `features/huggingface_pack/pack.py`, `features/arxiv_pack/pack.py` | 11 | 핵심 | `capabilities/site-derived-http.md` · 미작성 | 코드 확인(parser `match`·`parse` 앞부분) / task·설정 카드 본문 미확인 |
| 13 | FTP/FTPS | `ftp://`·`ftps://` URL → 다중 파일 Task(`FtpFile`). aioftp 기반 | `features/ftp_pack/pack.py` `FtpParser`, `features/ftp_pack/task.py` `FtpStep`·`FtpTask` | 2, 3, 4 | 핵심 | `capabilities/ftp.md` · 미작성 | 코드 확인(`FtpParser.match`) / task 본문 미확인 |
| 14 | BitTorrent·magnet | magnet·`.torrent`(URL·로컬 파일) → libtorrent 세션 → 파일 선택·진행·시딩, tracker 목록, swarm | `features/bittorrent_pack/pack.py` `TorrentParser`, `session.py`(645줄), `task.py` `BTTask`·`BTTaskStep`, `swarm.py` | 2, 3, 4, 5 | 핵심 | `capabilities/bittorrent.md` · 미작성 | 코드 확인(`TorrentParser.match`) / 세션·시딩 본문 미확인 |
| 15 | eD2k | `ed2k://` 링크 → 자체 클라이언트 `kelpie`로 다운로드. 서버·노드 목록(`server.met`·`nodes.dat`)을 앱이 받아 옴(ADR 0016·0018) | `features/ed2k_pack/pack.py` `ED2kParser`, `session.py`, `kelpie/`, `app/bootstrap_list.py` | 2, 3, 4 | 핵심 | `capabilities/ed2k.md` · 미작성 | 코드 확인(`ED2kParser.match`) / kelpie·목록 갱신 추론(ADR 제목) |
| 16 | M3U8·MPEG-DASH | 매니페스트 URL → 세그먼트 수집·병합, 라이브 녹화(중단 시 COMPLETED), Vimeo, 자막은 side file(ADR 0036) | `features/m3u8_pack/pack.py` `M3U8Parser`, `task.py` `M3U8Task`, `vimeo.py` | 11, 17 | 핵심 | `capabilities/m3u8-dash.md` · 미작성 | 코드 확인(`M3U8Parser.match`) / 본문 미확인 |
| 17 | FFmpeg 병합·컨테이너 인덱스 | `MergeTaskOptions`(video+audio)를 받아 두 스트림을 받고 ffmpeg로 합침. 영상 파일은 컨테이너 인덱스(`probeContainerIndex`)를 읽어 리소스 step과 FFmpeg step 두 개짜리 Task를 만듦(`VideoParser`). ffmpeg 런타임 설치. 인덱스 파싱의 사용 목적은 미확인 | `features/ffmpeg_pack/pack.py` `MergeParser`·`VideoParser`, `container.py`(1,274줄), `task.py` `FFmpegTask`·`FFmpegStep` | 2, 11 | 핵심 | `capabilities/ffmpeg-merge.md` · 미작성 | 코드 확인(두 parser `match`·`parse`) / `container.py`·`FFmpegStep` 본문 미확인 |
| 18 | YouTube (yt-dlp) | YouTube 호스트 URL(재생목록 `list=` 포함) → yt-dlp 라이브러리로 추출 → 포맷 선택 → 다운로드·병합(ADR 0007) | `features/yt_dlp_pack/pack.py` `YouTubeParser`, `task.py` `YouTubeTask`·`YouTubeExtractStep`, `choices.py` | 11, 17 | 핵심 | `capabilities/youtube.md` · 미작성 | 코드 확인(`YouTubeParser.match`) / 추출·포맷 선택 본문 미확인 |
| 19 | Bilibili | 영상·번들·시즌·즐겨찾기 URL 및 단축 URL → 다중 페이지 Task, 계정(로그인)·화질 선택, 자막·danmaku side file | `features/bili_pack/pack.py` `BilibiliParser`, `parse.py`, `stream.py`, `account.py`, `danmaku.py`, `task.py` `BilibiliTask` | 11, 17 | 핵심 | `capabilities/bilibili.md` · 미작성 | 코드 확인(`BilibiliParser.match`·`matchPassive`) / 본문 미확인 |
| 20 | ZIP 부분 추출 | Range 가능한 원격 `.zip`의 끝(central directory)만 받아 항목 목록 → 선택한 항목만 받아 추출 | `features/zip_pack/pack.py` `ZipParser`, `sparse.py`, `task.py` `ZipTask`·`ZipExtractStep` | 11 | 핵심 | `capabilities/zip-partial.md` · 미작성 | 코드 확인(`ZipParser.match`·`parse` 앞부분) / 추출 step 본문 미확인 |
| 21 | 데스크톱 UI 조립 | 작업 페이지·설정 페이지·첫 실행(OOBE)·드로어·다이얼로그·트레이·독·팝업·클립보드 감시. pack이 카드 클래스를 주입하는 seam: `FeatureService.taskCard`·`draftCard`·`optionCards`·`editCards`·`detailCards`·`createPage` | `app/view/windows/main_window.py`, `app/view/pages/task_page.py`, `app/view/shell/`, `feature_service.py` 카드 메서드 | 2, 5 | 핵심 | `capabilities/desktop-ui.md` · 미작성 | 코드 확인(`FeatureService` 카드 seam, `main_window` 페이지 등록) / UI 본문 약 1.2만 줄 미탐색 |
| 22 | 플랫폼 통합·설정·i18n | 파일 연결, URL scheme, 로그인 시 실행, 알림, 작업표시줄, 절전 방지, 그림자(`app/platform/`). 설정 모델 `cfg`(385줄)와 pack별 `PackConfig`. 번역 17언어(Crowdin이 유일한 쓰기 경로, ADR 0035). Android 훅(`app/platform/android.py`, 각 pack `android.py`) | `app/platform/`, `app/config/cfg.py`, `app/i18n.py` | 없음 | 부속 | `capabilities/platform-config.md` · 미작성 | 추론(파일 이름·ADR 제목) / `android.py` 앞부분만 확인 |
| 23 | 브라우저 확장 소스 | MV3 확장: 다운로드 가로채기, 페이지 리소스 스니핑(cat-catch 연동), 페이지 미디어 버튼·귀속(attribution), popup/side panel UI, 앱과의 브리지 | `browser_extension/app/src/background.ts`, `background/desktop-bridge.ts`, `page-media/`, `popup/`, `public/manifest.json` | 8 | 부속 | `capabilities/extension-source.md` · 미작성 | 추론(`manifest.json` 권한·파일 이름) |
| 24 | 업데이트·배포·카탈로그 pack | 앱·pack 업데이트 확인·다운로드·적용(`versions.json`, 바이너리 패치, `updater.c`), pack zip 빌드·해시(`build_pack.py`, `jack_yao`는 제외 목록), 설치기·macOS 번들 스크립트, 카탈로그 페이지 pack `jack_yao` | `app/services/update_service.py`, `app/update.py`, `app/sources.py`, `scripts/build_pack.py`, `scripts/deploy.py`, `tools/updater/updater.c`, `features/jack_yao/pack.py` | 2 | 부속 | `capabilities/update-release.md` · 미작성 | 코드 확인(`build_pack.py` 상수, `versions.json` 구조, `UpdateService` 메서드 이름) / 본문 미확인 |

**parser 우선순위** (낮을수록 먼저 `match`. `feature_service.py` `register`가 `priority`로 정렬한다. 코드 확인)

| priority | parser (pack) | match 조건 |
|---|---|---|
| 10 | `WrappedLinkParser` (wrapped_link) | `toScheme(url) in SCHEMES` |
| 45 | `ED2kParser` (ed2k) | `ed2k://` 시작 |
| 50 | `BilibiliParser` (bili) | `bilibili.com` 호스트(`api.` 제외) 또는 단축 URL |
| 60 | `MergeParser` (ffmpeg) | `options`가 `MergeTaskOptions` |
| 70 | `YouTubeParser` (yt_dlp) | YouTube 호스트 |
| 75 | `GitHubParser` (github) | 설정 켜짐 + GitHub 파일 URL + probe 전 |
| 80 | `ArxivParser` (arxiv), `M3U8Parser` (m3u8) | arXiv ID 파싱 / `.m3u`·`.mpd`·MIME·확장자 |
| 85 | `TorrentParser` (bittorrent), `HuggingFaceParser` (huggingface) | magnet·`.torrent` / HF URL 파싱 |
| 95 | `FtpParser` (ftp) | `ftp`·`ftps` |
| 96 | `ZipParser` (zip) | probe 후 + Range 가능 + 크기 > 0 + zip 타입 |
| 97 | `VideoParser` (ffmpeg) | probe 후 + Range 가능 + 크기 > 0 + 영상 타입 |
| 100 | `HttpParser` (http) | `http`·`https` |

arXiv 우선순위 주석(`features/arxiv_pack/pack.py:99`): HuggingFace(85)보다 먼저 와야 `huggingface.co/papers/{번호}`가 모델 리포지토리로 오인되지 않는다.

**공유 계약** (여러 기능이 실제로 같이 쓰는 데이터·프로토콜)

| 계약 | 쓰는 기능 | 진입점·처음 읽을 코드 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|
| `TaskOptions`·`RemoteFile` (URL, 헤더, `clientProfile`, `isProbed`, `file`) | 3, 8, 9, 10, 11~20 | `app/models/task.py` `TaskOptions`·`RemoteFile` | 미작성 | 코드 확인(`options.file.matchType`·`fileSize`·`canUseRangeRequests`가 parser에서 쓰임) / 정의 본문 미확인 |
| HTTP 클라이언트·TLS 프로필 (`wreq`) | 3, 11~20 | `app/client.py` `buildClient`·`toEmulation` | 미작성 | 추론(import와 호출 확인, 본문 미확인) |
| 브라우저 확장 프로토콜 메시지 | 8, 23 | `browser_service.py` `MessageType`·`TaskAction`, `browser_extension/app/src/shared/popup-protocol.ts` | 미작성 | 코드 확인(앱 쪽 enum) / 확장 쪽 대응은 미확인 |
| Binary Runtime(외부 실행 파일 설치·상태) | 17, 18 외 pack은 미확인 | `app/models/pack.py` `BinaryRuntime`, `app/services/runtime_status.py`, ADR 0017 | 미작성 | 추론(클래스 이름·ADR 제목) |

**스펙 범위 권장안** (목적이 정해지기 전의 기본안)

- 권장: 행 1~7(엔진 공통 계약. 모든 pack이 의존), 8(확장 연동 프로토콜), 11(HTTP 분할 다운로드, 가장 중심 pack), 14(BitTorrent: 다중 파일·시딩 확장 사례). 이유는 "엔진 + 대표 pack 2개"로 구조의 뼈대와 확장 방식이 다 보이기 때문이다.
- 제외 기본: 9·10(작은 외부 입구, 필요하면 추가), 12·13·15~20(나머지 pack), 21(UI), 부속 22~24.

**대조한 범위와 미탐색 영역**
- 대조: README 기능 목록(HTTP·Magnet/BT·FTP·M3U8·DASH·eD2k·YouTube·Bilibili·GitHub·HuggingFace → 모두 `features/*_pack/` parser 존재 확인, DASH는 M3U8 pack의 `.mpd` 분기), README CLI 8개 명령 ↔ `Cli` 메서드 8개 일치, aria2 RPC·확장 연동 모듈 존재, `manifest.toml` 14개와 `dist/packs/*.zip` 13개(`jack_yao` 제외).
- 본문을 읽은 곳: `app/engine.py`, `app/loader.py`, `app/services/feature_service.py` 전문, `app/models/pack.py`·`task.py` 일부, `task_service.py`의 `_dispatch`~`_pump`, `browser_service.py` 상단 enum, `http_pack/pack.py` 1~120줄, 13개 parser의 `match`·`parse` 앞부분, `scripts/build_pack.py` 상단, `app/platform/android.py`, `browser_extension/app/public/manifest.json`, 레포의 `CLAUDE.md`·`GLOSSARY.md`·`GLOSSARY-MAP.md`·`tests/CLAUDE.md`.
- 문서와 구현의 차이:
  - `pyproject.toml`의 `version = "4.5.1"`과 `app/config/constants.py`·`versions.json`의 `4.5.11`이 다르다(코드 확인). 어느 쪽이 배포 기준인지는 미확인.
  - `GLOSSARY-MAP.md`가 `android/GLOSSARY.md`(Compose Android 앱)를 가리키고 README는 Android 지원을 주장하지만, 이 레포에 `android/` 폴더는 없다(`git ls-files`로 확인). Android 본체가 레포 밖에 있는지는 미확인(추론). 이 레포 안의 Android 관련은 `app/platform/android.py`, 각 pack의 `android.py`, `tests/import_android_packs.py`·`tests/test_android.py`다.
  - 레포의 `CLAUDE.md`는 이 레포 개발자용 코딩 규약(명명·동사표)이라 이 분석 작업의 지침으로 따르지 않았다. 다만 용어(Task, Placeholder, Part Path 등)는 `GLOSSARY.md` 정의를 읽는 기준으로 썼다.
- 미탐색: `app/view/` 본문(약 1.2만 줄), `tests/`(75파일), `docs/adr/` 본문(제목만), 번역 파일, `browser_extension/app/src/` 본문(tokei 기준 TypeScript 약 11.6만 줄, 어느 파일이 큰지·생성물인지 미확인), `features/*/cards.py`·`setting_cards.py`·`config.py`, `app/platform/` 본문, `scripts/`·`tools/` 본문, `browser_extension/upstream` submodule(clone 안 됨).
- 분할은 제안이다: 5·6행은 `task_service.py`(707줄) 안에서 `TaskStore`와 `TaskService`를 나눈 것이고, 4장에서 합칠지 판단한다.

---

## 3. 핵심 아키텍처 feature map (archify Diagrams)

archify로 도출한 주요 구조도(필수)와 대표 실행 흐름 다이어그램(선택)입니다.

| 다이어그램 | 원본 JSON | 시각화 HTML | 설명 |
|---|---|---|---|
| 전체 모듈 구조도 | [structure.json](./diagrams/structure.json) | [structure.html](./diagrams/structure.html) | 입구 서비스 → FeatureService → pack parser → TaskService → pack Task 실행. http_pack만 실행 내부까지 그림 |

### 그림 해설

**읽는 순서**
1. 입구 3종(브라우저 확장·aria2·`ghd`)이 요청을 "입구 서비스"로 보낸다.
2. 입구 서비스가 `FeatureService.parse`로 URL을 Task로 바꾼다. parser는 pack이 등록한 것이다.
3. `TaskService.add`가 Task를 큐에 넣고, `task.run()`이 pack의 Step 코드를 실행한다.

**구조도: 모듈별 역할**

| 모듈 | 맡은 일 | 주고받는 것 | 근거 (`파일:심볼`) | 검증 수준 |
|---|---|---|---|---|
| 입구 서비스 3종 | 외부 요청을 `TaskOptions`로 바꿔 parse하고, 결과 Task를 add(또는 draft 요청) | 입: WebSocket·JSON-RPC·argv, 출: `parse(options)`, `add(Task)` | `app/engine.py:44-52`, `browser_service.py:468-500` `_onCreateTask`, `aria2_rpc.py:253-277` `_addUri`, `cli.py:208-245` `_add` | 코드 확인 |
| ghd 명령 | 두 번째 프로세스가 primary 인스턴스에 argv를 보내고 응답을 출력. 응답이 없으면 프로세스를 띄워 재시도 | argv → `Reply` | `app/platform/instance.py:80-98` `request` | 코드 확인 |
| Pack 로더 | manifest 검증·의존 정렬·모듈 로드 후 `register`로 parser를 `priority`순으로 등록 | pack 객체 → parser 목록 | `app/loader.py:44-70` `loadPacks`, `feature_service.py:76-99` `register` | 코드 확인 |
| FeatureService | `match`된 parser 중 첫 후보(또는 probe 후 폴백 체인)로 parse. 호스트당 동시 5개 | `TaskOptions` → `Task` | `feature_service.py:101-121` `parse`·`_parse` | 코드 확인 |
| Pack TaskParser | URL을 판정하고 Task와 Step을 만든다(http는 probe 후 `buildTask`) | `TaskOptions` → `Task` | `features/http_pack/pack.py:195-228` | 코드 확인(http), bittorrent는 `match`만 |
| TaskService | add 시 카테고리·이름 충돌 처리 후 큐에 넣고, 동시 실행 수에 맞춰 dispatch·재배치 | `Task` → `task.run(reportSpeed, waitForSpeedLimit)` | `task_service.py:344-373` `add`, `575-583` `_dispatch`, `639-657` `_rebalance`·`_pump` | 코드 확인 |
| Pack Task·TaskStep | 실제 전송. http는 `Range` 요청 후 `pwrite`로 한 파일에 쓰고 `{출력}.ghd`에 진행 기록 | 원격 서버 응답 → 출력 파일 | `features/http_pack/task.py:306-322`, `479-483` `run`, `148-150` `recordPath` | 코드 확인(`run` 앞부분과 Range 경로) |
| tasks.jsonl | `flush`가 Task 레코드를 임시 파일에 쓴 뒤 교체, `loadSaved`가 줄마다 `Task.fromDict` | `Task.toDict` ↔ JSONL | `task_service.py:178-219` `flush`·`loadSaved` | 코드 확인 |

**미확인 영역**
- 데스크톱 UI, 플랫폼 통합, 업데이트, 브라우저 확장 소스는 그림에 넣지 않았다(feature map 21~24행).
- http 외 pack(BitTorrent, M3U8, FFmpeg, yt-dlp 등)의 실행 내부와 `TaskStore`의 이름 충돌 처리, 입구 서비스의 draft 경로(`taskDraftRequested`)는 그리지 않았다.
- 검증: archify `finalize` 4개 gate(validate·deliver·check·browser-check) 통과. 시각 검토는 하지 않았다.

---

## 4. 질문 (Questions)

사용자 질문의 답입니다. 확정된 동작은 기능 스펙에 반영하고 여기서는 결론만 적습니다.

- [Q1: aria2 기반인지 여부 및 차별점](./questions/q1-aria2-and-differentiators.md) — aria2를 백엔드로 쓰지 않고(`aria2_rpc.py`는 외부 요청 수신용 호환 서버) `wreq` TLS 에뮬레이션·`pwrite` 동적 분할·링크 교체·원격 ZIP 부분 추출 등 자체 엔진과 13개 Feature Pack으로 구현했다(`코드 확인`).

---

## 5. 다음 작업 및 연계 링크

- **다음 세션 계획**: [next.md](./next.md)
- **기능 스펙**: 2절 feature map의 "스펙·상태" 칸
