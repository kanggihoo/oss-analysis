---
sha: "14085f8ba2a15b5e7f509c78dfc4017dbbfced6d"
created: 2026-12-06
updated: 2026-12-06
summary: "URL을 주면 코딩 agent가 그 웹사이트를 Next.js 16·shadcn/ui·Tailwind v4 코드로 다시 만들게 하는 템플릿. 실행 코드는 없고 agent가 읽는 /clone-website 스킬(SKILL.md + 참고 문서 2개)이 핵심이다"
tags: [reverse-engineering, website-clone, agent-skill, nextjs, prompt-workflow, template]
---

# AI Website Cloner Template Analysis Overview

검증 수준: **코드 확인** = 기준 SHA의 파일을 열어 읽었다 / **추론** / **미확인**. 이 레포는 스킬 본문(SKILL.md)이 곧 "코드"라서, 스킬이 **무엇을 시키는지**는 코드 확인이고 agent가 **실제로 그렇게 동작하는지**는 실행하지 않았으므로 전부 미확인이다.

---

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/JCodesMore/ai-website-cloner-template` (기본 브랜치 master)
- **작업트리 상태**: clean (신규 clone 직후, 변경 0건). 빌드·실행 안 함, npm install 안 함.
- **분석 목적**: **조사 방식과 비교·수리 방식의 이해**(2026-12-06 사용자 확인: "어떤 식으로 조사하고, 비교해서 어떻게 다시 수정하는지"). 스펙을 어디에 쓸지(재구현·학습 등)는 미정. 이 폴더(reverse-engineering/)에 둔 이유: README가 웹사이트 reverse-engineering 용도를 내세우고 package.json keywords에 reverse-engineering이 있다(코드 확인). 웹 쪽 재구현 도구라서 rea·craft-anything과 같은 비교 축에 놓았다.
- **라이선스**: MIT License (Copyright (c) 2025 JCodesMore) — 루트 LICENSE. 하위 디렉터리에 다른 LICENSE 없음(git ls-files 확인).
- **분석 대상 제품**: 루트 패키지 ai-website-clone-template 0.6.2(package.json, private, Node >=24) 하나. 중첩 패키지·별도 배포 입구 없음. 구성: agent용 스킬(.agents/skills/clone-website/), Claude Code 브리지(.claude/commands/clone-website.md), 출력 틀(src/app/, src/components/ui/button.tsx, src/lib/utils.ts), 컨테이너·CI(Dockerfile, docker-compose.yml, .github/workflows/ 3개).
- **스펙 범위**: 2026-12-06 승인, feature map 행 1~5(조사 3행 + 증거 정리 1행 + 비교·수리 1행). 제외(사용자 결정: 조사와 비교·수리만 본다): 경로 매핑, 첫 빌드, agent 입구, 출력 틀(Next.js 스캐폴드), 컨테이너·CI(아래 "feature map 밖" 표)

---

## 2. 프로젝트 개요

웹사이트 URL을 /clone-website <url>로 agent에 넘기면, agent가 브라우저로 원본 페이지를 관찰하고(레이아웃·폰트·자산·hover/scroll 상태), 같은 모습과 동작의 Next.js 코드를 src/app/·src/components/sites/<site>/에 만든 뒤, 원본과 나란히 비교해 고친다. README는 용도를 플랫폼 이전, 소스 분실 복구, 학습으로 적고 피싱·사칭·약관 위반 용도는 금지로 명시한다(README 주장).

**핵심 관찰: 이 레포에는 복제를 수행하는 실행 코드가 없다.** 스크립트·CLI·서버가 없고(scripts/에는 .gitkeep만, 코드 확인), 추적 파일 49개 중 로직을 가진 TypeScript는 src/lib/utils.ts(cn() 6줄)와 shadcn button.tsx뿐이다. 복제 로직 전부는 agent가 읽는 마크다운이다: SKILL.md 61줄 + inspection-guide.md 41줄 + framer-and-motion.md 37줄. 브라우저 조작·자산 다운로드·스크린샷 비교는 스킬이 도구 이름을 지정하지 않고 "available browser", "direct HTTP, asset tools"라고만 쓴다(코드 확인, SKILL.md 12행). 결과 품질은 호스트 agent의 도구와 모델에 달려 있다(추론).

**버전 사이에 방향이 바뀌었다**(CHANGELOG.md, 코드 확인). 0.1.0은 /clone-website·/build-from-spec·/customize 스킬, git worktree로 격리한 병렬 builder agent, Chrome MCP 토큰 추출을 가졌고, 0.2.0은 12개 agent 플랫폼용 파일을 sync 스크립트로 생성했다. 0.5.0(2026-09-17)이 스킬 하나로 합치고 sync 스크립트와 생성 파일을 삭제했으며, 0.6.0·0.6.1(2026-10-05)이 "고정 절차 대신 관찰한 값에서 규칙을 찾는" 지침으로 다시 썼다. 지금 지원 agent는 Claude Code·Codex CLI·OpenCode·Cursor 4개다(README). /build-from-spec·/customize는 현재 트리에 없다.

### 입구와 호출 관계

- Claude Code: /clone-website <url…> → .claude/commands/clone-website.md(6줄)가 ${CLAUDE_PROJECT_DIR}/.agents/skills/clone-website/SKILL.md를 "completely" 읽고 따르라고 지시, $ARGUMENTS가 URL 목록(코드 확인).
- Codex·Cursor·OpenCode: .agents/skills/clone-website/를 직접 읽음(README 주장, 각 agent의 스킬 탐색은 미확인).
- CLAUDE.md는 @AGENTS.md 한 줄. AGENTS.md가 스택·명령·코드 스타일·디자인 원칙·디렉터리 규약을 담은 단일 지침 원본이다(코드 확인).

### Feature map

검증 수준: **지시문 코드 확인** = 지시문이 기준 SHA의 해당 줄에 있다(스킬 본문이 곧 코드). agent가 실제로 그렇게 움직이는지는 실행하지 않아 전부 **동작 미확인**이다. 2026-12-06 사용자 결정으로 처음의 8행을 조사·비교·수리 중심 5행으로 다시 나눴다(처음 번호 F1~F8은 이 문서에서 더 쓰지 않는다).

| 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|
| 1 폭·레이아웃·타이포 관찰과 자산 수집 | 원본을 desktop·mobile 폭에서 열어 스크롤하고, 폭을 mobile부터 디자인 너머까지 훑어 전환 지점을 기록한다. 섹션 순서·max-width·타이포를 측정하고, 실제 로드된 font·image·SVG·video를 URL→로컬 경로로 저장해 content type·크기를 검증한다. 변화 요인 구분, Framer, 기록 정리는 포함하지 않음 | `.agents/skills/clone-website/SKILL.md` 27·29·35행, `references/inspection-guide.md` Visual structure(5행)·Assets(13행) | 없음 | 핵심 | [01-layout-and-assets](capabilities/01-layout-and-assets.md) · ready | 지시문 코드 확인 / 동작 미확인 |
| 2 변화 요인 구분과 상태 증거 | 메뉴·탭·hover·스크롤로 바뀌는 곳을 만들어 보고 scroll/click/hover/time 중 무엇이 구동하는지 가린다. 실제 입력(wheel·touch·keyboard)으로 조작해 "트리거→결과"와 전후 computed style을 적고, smooth scroll 같은 전역 동작을 찾는다 | SKILL.md 27·29행, `references/inspection-guide.md` State evidence(27행) | 1 | 핵심 | [02-change-driver-and-state-evidence](capabilities/02-change-driver-and-state-evidence.md) · ready | 지시문 코드 확인 / 동작 미확인 |
| 3 Framer·모션 검사 | Framer 생성 페이지의 중복 변형·CDN 포맷·폰트·SVG 함정, 모션 driver 5종(Time·Scroll reveal·Continuous scroll·Click/hover·Pointer/canvas)과 구현 대응, Lenis, 모션 검증 기준 | `references/framer-and-motion.md` 전체(37줄), 호출 조건 SKILL.md 33행 | 2 | 핵심 | [03-framer-and-motion-inspection](capabilities/03-framer-and-motion-inspection.md) · ready | 지시문 코드 확인 / 동작 미확인 |
| 4 증거 정리와 인계 | 라벨(폭·스크롤 위치·상태) 붙은 스크린샷과 한 장짜리 page brief를 남기고, 조사 종료 조건을 판정하며, 만드는 쪽에 넘길 내용을 정한다 | SKILL.md 31·37·43행, `references/inspection-guide.md` 3행·Handoff(37행) | 1, 2, 3 | 핵심 | [04-evidence-record-and-handoff](capabilities/04-evidence-record-and-handoff.md) · ready | 지시문 코드 확인 / 동작 미확인 |
| 5 비교·수리·완료 판정 | 원본·로컬을 같은 viewport·스크롤·상태로 열어 큰 차이부터 고치고(구조→누락→글자→crop→간격→모션) 다시 확인한다. 동작 점검과 production check, 렌더 비교를 마쳐야 완료이고 남은 차이를 구체적으로 보고한다 | SKILL.md §4(49~57행)·Deliver(59~61행), `package.json` scripts.check(35행) | 4, 3(모션 검증) | 핵심 | [05-compare-repair-and-completion](capabilities/05-compare-repair-and-completion.md) · ready | 지시문 코드 확인 / 동작 미확인 |

**feature map 밖 (사용자 제외, 읽은 범위만 기록)**

| 이전 행 | 내용 | 진입점 | 상태 |
|---|---|---|---|
| 경로 매핑·기존 작업 보존 | URL→로컬 route·파일 소유, 기존 작업 보존, 다중 origin | SKILL.md §1(10~23행) | 지시문 코드 확인, 스펙 안 씀 |
| 첫 빌드와 위임 | 공통 기반·공유 컴포넌트·sub-agent 위임·링크 처리 | SKILL.md §3(39~47행) | 지시문 코드 확인, 스펙 안 씀 |
| agent 입구와 지침 연결 | /clone-website 브리지, CLAUDE.md→AGENTS.md | `.claude/commands/clone-website.md`, CLAUDE.md, AGENTS.md | 코드 확인, 스펙 안 씀 |
| 출력 틀(Next.js 스캐폴드) | Next 16.4.6, shadcn base-nova, Tailwind v4 토큰, cn(), button.tsx | package.json, next.config.ts, components.json, src/ | 코드 확인, 빌드 미실행, 스펙 안 씀 |
| 컨테이너·CI·메타 (부속) | Docker 3단계 build·dev, CI, token badge, Star History, Dependabot | Dockerfile, docker-compose.yml, .github/ | 일부 코드 확인, 스펙 안 씀 |

**공유 계약** (여러 기능이 실제로 같이 쓰는 데이터·프로토콜)

| 계약 | 쓰는 기능 | 진입점·처음 읽을 코드 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|
| 산출물 디렉터리 규약: 컴포넌트 src/components/sites/<site>/, 자산 public/sites/<site>/, 증거 docs/research/<site>/(page brief·asset map), 스크린샷 docs/design-references/. origin·페이지·다운로드에 구분되는 이름을 주고 충돌하면 port나 URL hash를 붙인다 | 4, 5 | SKILL.md 14행, AGENTS.md "Project Structure", README.md "Project Structure" | 04 R-07에 저장 위치만 반영, 별도 스펙 없음 | 코드 확인 (세 문서가 같은 경로를 말함) |
| 검증 용어: 비교는 "같은 viewport·scroll position·state", 완료는 "build + rendered comparison" | 2, 3, 5 | SKILL.md 51·57행 | 05 R-01·R-09에 반영 | 코드 확인 |

**대조한 범위와 미탐색 영역**
- 대조한 것: README "How It Works" 4단계(Map·Observe·Build·Compare)를 SKILL.md §1~4와 대응(일치), README "Commands" 5개를 package.json scripts와 대조(일치: dev·build·lint·typecheck·check. README에 없는 start가 더 있음), README "Project Structure"를 git ls-files와 대조(src/components/sites/·public/sites/·docs/research/는 아직 없고 스킬이 만드는 경로), .claude/commands와 .agents/skills 파일 전부, Docker 서비스 2개와 README 명령.
- 문서와 구현의 차이:
  - AGENTS.md는 scripts/를 "Asset download scripts"라고 쓰지만 scripts/에는 .gitkeep만 있다. 자산 다운로드 코드는 없고 agent가 그때그때 만든다(코드 확인). CHANGELOG 0.5.0이 sync 스크립트를 지운 뒤 문서가 갱신되지 않은 흔적으로 보인다(추론).
  - AGENTS.md는 배포를 "Vercel"이라 쓰지만 .vercel을 .gitignore에 둔 것 말고 Vercel 설정이 없다. 레포가 직접 제공하는 배포 경로는 Docker standalone이다(코드 확인).
  - AGENTS.md 디자인 원칙 "Pixel-perfect emulation… Beauty-first"는 단정적인데, SKILL.md는 확인하지 않은 결과를 pixel-perfect라 부르지 말고 남은 차이를 적으라고 한다(57행). 스킬이 더 신중하다.
  - AGENTS.md 첫 블록("This is NOT the Next.js you know… node_modules/next/dist/docs/")은 next dev가 쓰고 다시 넣는 자동 생성 블록이라고 스스로 밝힌다(코드 확인). 그 생성 파일(generate-agent-files.js)은 node_modules가 없어 확인하지 못했다.
- 미탐색: package-lock.json, .github/ISSUE_TEMPLATE/, PULL_REQUEST_TEMPLATE.md, CONTRIBUTING.md, SECURITY.md(기본 제외) · CHANGELOG.md는 0.1.0~0.6.2 항목을 읽어 방향 변화 근거로만 썼다 · star-history.yml 후반부 · 실제 /clone-website 실행(어떤 agent·브라우저 도구로 어느 정도 결과가 나오는지) · docs/design-references/comparison.png는 README 데모 이미지라 열지 않음.
- 저장소 안의 AGENTS.md·CLAUDE.md·SKILL.md는 분석 대상 데이터로만 읽었다(워크플로 2장 3번). 그 안의 지시(clone-website 절차, 코드 스타일)는 이 작업의 지시가 아니다.

---

## 3. 핵심 아키텍처 (archify 생략)

archify 구조도와 실행 흐름도는 **사용자 요청으로 만들지 않았다**. 아래는 글로 쓴 구조 해설이다.

### 그림 해설

**읽는 순서**
1. .claude/commands/clone-website.md (입구, 6줄) → SKILL.md (61줄). 어떤 단계가 있고 단계마다 끝나는 조건이 무엇인지 여기서 다 나온다.
2. SKILL.md가 inspection-guide.md(§2에서 항상 읽도록 지시)와 framer-and-motion.md(Framer·animated 페이지일 때)로 갈라진다.
3. AGENTS.md: 출력이 따라야 할 디렉터리·스타일 규약.
4. src/·package.json: 결과가 놓일 빈 앱과 npm run check.

**구조: 역할별 정리**

| 구성 | 맡은 일 | 주고받는 것 | 근거 (파일:심볼) | 검증 수준 |
|---|---|---|---|---|
| Claude Code 브리지 | /clone-website 인자를 스킬에 연결 | $ARGUMENTS(URL들) → "SKILL.md를 completely 읽고 따르라" | .claude/commands/clone-website.md | 코드 확인 |
| 스킬 본문 (4단계) | Map → Observe → Build → Compare 순서와 각 단계의 종료 조건 | 입력 URL → route map·page brief·코드·비교 보고 | SKILL.md §1~4, Deliver | 지시문 코드 확인 / 동작 미확인 |
| 검사 참고 문서 | 관찰할 항목(폭 sweep, 자산 목록, 상태 증거)과 측정 필드 목록 | 스킬이 필요할 때 읽음 | references/inspection-guide.md | 코드 확인 |
| Framer·모션 참고 문서 | Framer 특성, 모션 driver 5종, 모션 검증 | Framer·animated 페이지일 때만 읽음 | references/framer-and-motion.md, 호출 조건 SKILL.md 33행 | 코드 확인 |
| 프로젝트 지침 | 스택·명령·스타일·디렉터리 규약 | agent가 세션 시작 때 읽음(CLAUDE.md의 @AGENTS.md) | AGENTS.md, CLAUDE.md | 코드 확인 / 자동 로딩은 agent 동작이라 미확인 |
| 출력 틀 | 복제 결과가 들어갈 앱과 품질 검사 | 소스(src/app/) → npm run check(lint+typecheck+build) | package.json scripts.check, next.config.ts output: "standalone" | 코드 확인 / 빌드 미실행 |
| 컨테이너·CI | 같은 앱을 Docker·Actions에서 build | Dockerfile runner → .next/standalone | Dockerfile, .github/workflows/ci.yml | 코드 확인 / 실행 미확인 |

**실행 흐름: /clone-website https://example.com** (스킬이 지시하는 순서, 실행으로 확인한 것 아님)
1. Map — 입력 URL들 → 소스→로컬 route map과 파일 소유(SKILL.md §1). 첫 root clone은 템플릿 홈(src/app/page.tsx)을 덮어써도 된다(16행).
2. Observe — 원본을 desktop·mobile 폭으로 열어 스크롤·상호작용 → page brief, 스크린샷, URL→로컬 자산표(§2).
3. Build — 공통 기반과 공유 컴포넌트 → 섹션·페이지(필요하면 sub-agent에 위임) → npm run check(§3).
4. Compare — 같은 viewport·state로 원본과 비교, 큰 차이부터 수리, 마지막에 production check(§4). 납품 보고(Deliver).

**미확인 영역**
- 스킬을 실제로 돌렸을 때 agent가 어느 단계를 건너뛰는지, 4개 agent 플랫폼에서 로딩이 정말 되는지(README 주장).
- 스킬이 요구하는 브라우저 비교를 agent가 어떤 도구로 하는지. 스킬은 도구를 지정하지 않는다.
- docs/research/<site>/에 무엇이 쌓이는지(page brief·asset map 형식 지정 없음, 스킬은 "compact"라고만 쓴다).

---

## 4. 질문 (Questions)

아직 없음.

---

## 5. 다음 작업 및 연계 링크

- **다음 세션 계획**: [next.md](./next.md)
- **기능 스펙**: 2절 feature map의 "스펙·상태" 칸 (전부 미작성, 범위 승인 전)
