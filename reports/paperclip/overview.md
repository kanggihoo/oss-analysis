---
sha: "46dde54f521b4a21ee2c1ce2540cbed0a962b7a6"
created: 2026-11-20
updated: 2026-11-20
summary: "여러 AI 에이전트를 회사 조직도·예산·승인·이슈 큐·깨우기 계약으로 조율하는 제어 평면(control plane)"
tags: [agent-orchestration, control-plane, budget-governance, task-queue, approval-workflow, wake-contract]
---

# paperclip Analysis Overview

## 1. 기본 정보 (Code Baseline)

- **Repo URL**: `https://github.com/paperclipai/paperclip.git` (기본 branch `master`)
- **작업트리 상태**: `clean`
- **분석 목적**: 학습. 사람과 에이전트가 서로 어떻게 동작하는지(할당·질문·승인·조율), 여러 에이전트를 어떻게 관리하는지(조직·대기열·실행·예산·신원) 이해한다(2026-11-20 사용자 지정). 처음에는 "feature map만"으로 시작해 세밀도를 repo 자체 feature map(`maps/feature-map/README.md`, 35개 기능) 수준으로 잡았다.
- **라이선스**: MIT License, `LICENSE` (Copyright (c) 2025 Paperclip AI). 하위 LICENSE도 모두 MIT다: `packages/adapters/hermes/LICENSE`(Nous Research), `packages/shared/src/cliplab/LICENSE`(Jérémy Perret, Tonio), `packages/teams-catalog/catalog/optional/communications/speko-company-phone-agent/LICENSE`(Paperclip AI), `skills/complain/LICENSE`·`skills/suggestion-box/LICENSE`(Denver Technologies), `ui/public/brands/adapters/LICENSE`(LobeHub). `tests/runner-e2e/fixtures/accessibility-source/LICENSE.md`는 테스트 fixture라 열지 않았다.
- **분석 대상 제품**: pnpm workspace(`pnpm-workspace.yaml`). 핵심은 `cli`(bin `paperclipai`), `server`(`@paperclipai/server`), `ui`(빌드된 SPA asset), `packages/db`, `packages/shared`, `packages/adapters/*`(13개), `packages/adapter-utils`, `packages/plugins/sdk`, `packages/skills-catalog`, `packages/teams-catalog`다. 부속은 `packages/paperclip-runner`(Rust runnerd와 PRP 프로토콜), `packages/mcp-server`, `packages/tailscale-https-broker`, `packages/paperclip-eval-kernel`, demo MCP server 2개, `packages/plugins/sandbox-providers/*`(workspace 밖), `create-paperclip-plugin`과 example plugin, `docs/`(Mintlify), `ui/storybook`, `Dockerfile`·`docker/`, `integrations/assistant-plugins`, 릴리스 스크립트다.
- **규모**: TypeScript 약 264만 줄, TSX 약 59만 줄(tokei, `artifacts/paperclip/static-analysis/tokei.txt`). `server/src/services` 아래 파일만 1,422개다.
- **스펙 범위**: 2026-11-20 사용자 승인: 행 2, 3, 4, 5, 7, 10, 11, 12, 13, 15, 16, 17(에이전트 신원·에이전트 권한만, 사람 로그인·초대 제외), 18, 21. 선행 공유 계약 C2·C4·C5·C6을 별도 스펙으로 먼저 쓴다. 스펙 작성자는 Sonnet subagent(사용자 지정). · 제외: 1, 6, 8, 9, 14, 19, 20, 22, 23 — 사용자 제외. 24~30 — 사용자 제외(배포 단위 불필요).

---

## 2. 프로젝트 개요

Paperclip은 여러 AI 에이전트(Claude Code, Codex, Cursor, Gemini CLI, OpenClaw 등)를 "회사"처럼 운영하는 control plane이다. Node.js 서버와 React UI로 되어 있다. 사람(board)은 회사·목표·프로젝트를 만들고 에이전트를 채용해 조직도에 배치한다. 이슈(task)를 할당하면 서버가 담당 에이전트를 깨워(heartbeat wake) adapter로 에이전트 CLI를 실행한다. 에이전트는 run 전용 JWT로 Paperclip REST API와 MCP tool gateway를 호출해 일한다. 예산, 승인, 질문, 감사 기록이 그 주위를 감싼다. README 표현으로는 "If OpenClaw is an employee, Paperclip is the company"다.

이 분석은 subagent 4개가 영역별(실행 엔진 / 작업 도메인 / 통합·권한 / 배포 단위)로 진입점을 열어 확인했다. 메인 세션은 아래 표의 대표 심볼 40개를 grep으로 다시 확인했다(모두 존재, 줄 번호는 3절 구조도 근거에 적었다). 나머지 `코드 확인`은 subagent가 연 범위다. 큰 파일(`routes/issues.ts` 약 2.07만 줄, `services/issues.ts` 약 1.5만 줄, `native-session-executor.ts` 1.6만 줄 이상)은 진입점과 호출만 봤고, 끝까지 읽지 않았다.

### Feature map

경로는 모두 `repos/paperclip/` 기준이다. 승인 범위(1절)의 행과 공유 계약 C2·C4·C5·C6은 2026-11-20에 스펙을 썼다(모두 `draft`). 나머지는 미작성이다.

| # | 기능 | 사용자 동작·경계 | 진입점·처음 읽을 코드 | 선행 | 구분 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|---|---|---|
| 1 | 회사·이식(portability) | 회사 생성(호출자가 owner), 설정·브랜딩, archive(에이전트 정지 cascade), 영구 삭제(에이전트 terminate 후 의존 행 순서대로 삭제), zip export·import preview·apply. 회사별 decision model·fast response 같은 설정 화면은 제외 | `server/src/routes/companies.ts:companyRoutes`, `server/src/services/companies.ts:companyService`, `server/src/services/company-deletion.ts:deleteCompany`, `server/src/services/company-portability.ts:companyPortabilityService` | 17, C1, C2 | 핵심 | `capabilities/companies.md` · 미작성 | 코드 확인(route·service), 추론(portability 내부) |
| 2 | 에이전트 채용·조직·지시문·수명주기 | hire 요청 → 회사 설정이 요구하면 `hire_agent` 승인 → approve(`pending_approval → preparing`, worker가 verifying을 거쳐 `ready`)/pause/resume/terminate. 상태는 `status`와 `lifecycleState`(11개) 두 축이다. `reportsTo`로 조직도(`/org`, svg/png), instructions bundle·config revision rollback. adapter·로그인·API key는 제외 | `server/src/routes/agents.ts:handleAgentHire`, `server/src/modules/agent-lifecycle/index.ts:createAgentLifecycle`, `server/src/services/agent-hiring.ts:prepareAgentHire` | 1, 5 | 핵심 | [capabilities/agents.md](./capabilities/agents.md) · ready | 코드 확인(hire·lifecycle), 추론(instructions 서비스) |
| 3 | 이슈(task) 생성·속성·댓글·프라이버시 | 이슈 생성 → 담당 에이전트 wake. PATCH로 상태·담당·프로젝트 변경(상태는 execution policy 전이를 거침), 댓글 → 관련 에이전트 wake, checkout/release, label, private task와 access grant. 상태는 `ISSUE_STATUSES` 7개 | `server/src/routes/issues.ts:issueRoutes`, `server/src/services/issues.ts:issueService`, `server/src/services/issue-assignment-wakeup.ts:queueIssueAssignmentWakeup`, `server/src/services/authorization.ts:issueReadSqlCondition` | 1, 2, C1, C4 | 핵심 | [capabilities/issues.md](./capabilities/issues.md) · ready | 코드 확인(route·wake 경로), 추론(`update` 내부) |
| 4 | 작업 조율·제어 | 하위 task 위임(`/issues/:id/children`), `blocks` 의존과 해소 시 wake, 부모는 자식 완료 시 wake, review stage signoff(`DEFAULT_MAX_REVIEW_ROUNDS = 3`), 트리 단위 hold·release, steering(queued comment 순서·steer·interrupt). steering은 같은 "진행 중 작업 제어"라 여기에 묶었다 | `server/src/services/issue-execution-policy.ts:applyIssueExecutionPolicyTransition`, `server/src/routes/issue-tree-control.ts:issueTreeControlRoutes`, `server/src/services/issue-tree-control.ts:issueTreeControlService`, `server/src/services/issue-dependency-wakeups.ts` | 3, 11 | 핵심 | [capabilities/task-coordination.md](./capabilities/task-coordination.md) · ready | 코드 확인(진입점), 추론(의존·steering 내부 규칙) |
| 5 | 질문·승인·결정 카드 | 이슈 thread interaction(`ask_user_questions`, `request_confirmation` 등): 생성 시 수신 에이전트에 `interaction_pending` wake, 질문 답은 항상 담당 에이전트를 `issue_commented`로 wake, 확인·판정 계열은 `continuationPolicy`(기본 `wake_assignee`, `request_confirmation`만 `none`)를 따른다. board 승인 4종(`APPROVAL_TYPES`): approve·cancel만 요청 에이전트를 wake하고, reject는 review 경로가 멈춘 연결 이슈의 담당 에이전트만 wake한다(revision·resubmit은 wake 없음, 2026-11-20 스펙에서 정정). 결정 카드 decide → 원래 에이전트 wake. tool review와 connection intent는 21행 | `server/src/routes/approvals.ts:approvalRoutes`, `server/src/services/approvals.ts:approvalService`, `server/src/services/issue-thread-interactions.ts:issueThreadInteractionService`, `server/src/services/decisions.ts:decisionService` | 2, 3 | 핵심 | [capabilities/approvals.md](./capabilities/approvals.md) · draft | 코드 확인(승인·interaction 종류), 추론(결정 카드 일부) |
| 6 | 목표·프로젝트 | goal(`GOAL_LEVELS` 4단계, parent·owner)과 project(archive, private project member) CRUD. 이슈는 `goalId`·`projectId`로 연결된다. 프로젝트 저장소·워크스페이스 설정은 15행 | `server/src/routes/goals.ts:goalRoutes`, `server/src/routes/projects.ts:projectRoutes`, `packages/db/src/schema/goals.ts:goals` | 1 | 핵심 | `capabilities/goals-projects.md` · 미작성 | 코드 확인(route), 추론(service 내부) |
| 7 | 예산·비용 | agent·model·provider·project별 비용 보고, company·project·agent budget policy, incident resolve. 집행은 run 접수 시 `getInvocationBlock` 검사와 비동기 worker의 threshold hold | `server/src/routes/costs.ts:costRoutes`, `server/src/services/budgets.ts:budgetService`, `server/src/services/costs.ts:costService`, `server/src/services/budget-enforcement-worker.ts:registerBudgetEnforcementWork` | 1, 2, 11 | 핵심 | [capabilities/budgets-costs.md](./capabilities/budgets-costs.md) · draft | 코드 확인(진입점, `heartbeat/queue.ts:1180`의 gate), 추론(threshold 계산) |
| 8 | 루틴·status card | routine 정의·revision, trigger(schedule·webhook·public fire), run now, 기록. 실행은 이슈를 만들고 wake한다. status card(실험 플래그 `enableStatusCards`) refresh도 "generating issue"를 만든다 | `server/src/routes/routines.ts:routineRoutes`, `server/src/services/routines.ts:dispatchRoutineRun`·`tickScheduledTriggers`, `server/src/services/status-cards.ts:statusCardService` | 2, 3 | 핵심(status card는 실험) | `capabilities/routines.md` · 미작성 | 코드 확인 |
| 9 | 문서·첨부·work product·case | 이슈 문서(버전·annotation·restore·lock), 첨부, work product, artifact library, case(실험 플래그 `enableCases`). run evidence와 워크스페이스 파일은 제외 | `server/src/services/documents.ts:documentService`, `server/src/routes/issues.ts`(`documentService`·`workProductService` 생성부), `server/src/routes/cases.ts` | 3 | 핵심(case는 실험) | `capabilities/documents.md` · 미작성 | 코드 확인(route), 추론(service 내부) |
| 10 | 감독: inbox·attention·검색·dashboard·activity | `/inbox/mine`, inbox archive·dismiss, attention item claim·close·transfer, 회사 검색, dashboard, activity feed와 CSV export | `server/src/routes/activity.ts:activityRoutes`, `server/src/routes/attention.ts:attentionRoutes`, `server/src/services/company-search.ts:companySearchService`, `server/src/routes/dashboard.ts`, inbox·검색은 `server/src/routes/issues.ts`(`inbox/mine` 8655, `inbox-archive` 12743, `/companies/:id/search` 8342), `server/src/routes/inbox-dismissals.ts` | 3, 5, C2 | 핵심 | [capabilities/oversight.md](./capabilities/oversight.md) · draft | 코드 확인(route), 추론(service 내부) |
| 11 | Wake 접수·실행 대기열 | 할당·댓글·Run now·타이머 → `agent_wakeup_requests`와 queued `heartbeat_runs`. 같은 이슈 wake는 합쳐질 수 있고, 에이전트별 `maxConcurrentRuns` 안에서 claim된다. retry 승격, stale run 취소 포함. 프로젝트 동시 실행 상한은 아직 집행되지 않는다(`server/src/modules/README.md`) | `server/src/services/heartbeat/queue.ts:createHeartbeatQueue`(`enqueueWakeup`·`claimQueuedRun`·`startClaimedRun`), `server/src/modules/wake-queue/index.ts:createWakeQueue`, `server/src/modules/run-dispatch/index.ts:createRunDispatch` | C2, C4 | 핵심 | [capabilities/wake-queue.md](./capabilities/wake-queue.md) · ready | 코드 확인 |
| 12 | Run 실행 수명주기·로그 | claim된 run → 워크스페이스·환경 준비 → runtime 선택(legacy/native, `adapterType === "paperclip_runner"`) → `adapter.execute` → `completeRun`(succeeded/failed/timed_out/cancelled), 서버가 에이전트 신원으로 완료 댓글 작성, task session upsert, run log finalize, 다음 run 승격. cancel, run 이벤트·로그 조회. 주입 내용은 C6 | `server/src/services/heartbeat.ts:executeRunAttempt`, `server/src/services/heartbeat/runtime-execution.ts:executeHeartbeatRuntime`, `server/src/services/heartbeat/run-completion.ts:createHeartbeatRunCompletion`, `server/src/services/run-log-store.ts:createDurableRunLogStore` | 11, 13, C5 | 핵심 | [capabilities/run-lifecycle.md](./capabilities/run-lifecycle.md) · draft | 코드 확인, 미확인(UI run 페이지) |
| 13 | Adapter 패밀리 | 에이전트의 adapter 타입·설정 → `getServerAdapter(type).execute(ctx)`(미등록 type은 `process`로 대체). 내장 type 16개(`builtin-adapter-types.ts`). claude·codex·gemini·kimi는 `config.engine`이 `cli`가 아니면 ACP engine(`adapter-utils/src/acpx-engine`)이 기본이다. 패밀리: (a) 로컬 CLI 9개(claude·codex·cursor·gemini·grok·kimi·opencode·pi-local, hermes), (b) gateway(openclaw-gateway WebSocket, hermes-gateway는 deprecated shim), (c) cursor-cloud, (d) 서버 내장 process·http, (e) `paperclip_runner` sentinel. 외부 adapter plugin이 내장을 덮어쓸 수 있다 | `server/src/adapters/registry.ts:getServerAdapter`·`registerBuiltInAdapters`, `packages/adapter-utils/src/types.ts:ServerAdapterModule`, `packages/adapters/claude-local/src/server/execute.ts:execute` | C5 | 핵심 | [capabilities/adapters.md](./capabilities/adapters.md) · ready | 코드 확인(계약·registry·claude-local), 추론(gateway·cloud 내부) |
| 14 | 실행 환경·sandbox lease | 프로젝트·에이전트에 환경(local·ssh·sandbox·plugin) 지정 → run마다 `acquireForRun` → `realizeForRun` → `releaseForRun`. sandbox provider(e2b·daytona·modal·k8s·cloudflare 등)는 plugin worker가 RPC로 처리 | `server/src/services/environment-run-orchestrator.ts:environmentRunOrchestrator`, `server/src/services/environment-runtime.ts:environmentRuntimeService`, `packages/plugins/sandbox-providers/e2b/src/plugin.ts` | 20 | 핵심(provider plugin은 부속) | `capabilities/environments.md` · 미작성 | 코드 확인(e2b 외 provider는 미확인) |
| 15 | 실행 워크스페이스 | 프로젝트 workspace 전략(`project_primary`, `git_worktree` 등)에 따라 cwd 결정 → `execution_workspaces`에 바인딩. 재사용·재오픈·branch 정합·복원. PR 전달과 diff plugin은 제외 | `server/src/services/heartbeat/workspace-preparation.ts:prepareHeartbeatWorkspace`, `server/src/services/workspace-runtime.ts:realizeExecutionWorkspace`, `server/src/services/nested-repository-worktrees.ts` | 6, 14 | 핵심 | [capabilities/workspaces.md](./capabilities/workspaces.md) · draft | 코드 확인(진입점), 추론(서비스 내부 대부분) |
| 16 | 복구·감시 | 재시작 시 native run 재부착, hot-restart adoption, 고아 run 정리. 출력이 끊긴 run 감시(watchdog), bounded retry, 방치된 할당 작업 sweep, 이슈 Retry | `server/src/services/heartbeat/recovery.ts:createHeartbeatRecovery`(재시작 정리는 `recoverActiveExecutions`. `reapOrphanedRuns`는 호출처 없음), `server/src/routes/issues.ts:10053`(이슈 Retry), `server/src/services/heartbeat/retries.ts:createHeartbeatRetries`, `server/src/services/recovery/service.ts:recoveryService`, `server/src/modules/active-run-watchdog/index.ts:createActiveRunWatchdog` | 11, 12, 14 | 핵심 | [capabilities/recovery.md](./capabilities/recovery.md) · draft | 코드 확인 |
| 17 | 로그인·멤버십·에이전트 신원 | better-auth session(local_trusted면 암묵 `local-board`), board claim, 초대·가입 요청·권한, CLI 인증 challenge·board API key. 에이전트는 agent API key 또는 run JWT(`PAPERCLIP_API_KEY`로 주입) | `server/src/middleware/auth.ts:actorMiddleware`, `server/src/routes/access.ts:accessRoutes`, `server/src/routes/auth.ts:authRoutes`, `server/src/agent-auth-jwt.ts:createLocalAgentJwt` | 없음 | 핵심 | [capabilities/agent-identity.md](./capabilities/agent-identity.md) · ready(에이전트 신원·권한만. 사람 로그인 쪽 `capabilities/access.md` · 미작성) | 코드 확인 |
| 18 | Secrets | 회사 secret 생성·rotate, provider(local encrypted, AWS Secrets Manager), user secret 정의와 값, 에이전트 secret proposal → 검토. run 때는 bind된 참조만 adapter env로 resolve | `server/src/routes/secrets.ts:secretRoutes`, `server/src/services/secrets.ts:secretService`(`resolveAdapterConfigForRuntime`), `server/src/secrets/provider-registry.ts:getSecretProvider` | 17 | 핵심(AWS provider는 배포별) | [capabilities/secrets.md](./capabilities/secrets.md) · ready | 코드 확인(proposal 만료 sweep은 `server/src/index.ts:2021` 등록) |
| 19 | Skill·team catalog | skill catalog 설치, GitHub·프로젝트 repo에서 가져오기, 편집·fork·버전·diff, Skill Studio test run, skill policy. team catalog preview·install(team skill 준비 포함), MCP 제공 skill 승인. run에는 `paperclipRuntimeSkills`로 전달 | `server/src/routes/company-skills.ts:companySkillRoutes`, `server/src/services/company-skills.ts:companySkillService`, `server/src/routes/teams-catalog.ts:teamsCatalogRoutes`, `server/src/services/teams-catalog.ts:teamsCatalogService` | 17 | 핵심(team catalog UI는 route 없음) | `capabilities/skills-teams.md` · 미작성 | 코드 확인(route·run 주입), 추론(skill source sync) |
| 20 | Plugin host·SDK | instance admin이 npm `paperclip-plugin-*`나 로컬 경로로 설치(cloud는 번들만) → enable·config·health·job. plugin은 페이지·UI contribution·tool·webhook을 기여한다. SDK와 host는 같은 JSON-RPC worker 프로토콜의 양 끝이라 한 행 | `server/src/routes/plugins.ts:pluginRoutes`, `server/src/services/plugin-loader.ts:pluginLoader`, `server/src/services/plugin-worker-manager.ts:createPluginWorkerManager`, `packages/plugins/sdk/src/define-plugin.ts:definePlugin` | 17, 18 | 핵심(scaffolder·example·개별 plugin은 부속) | `capabilities/plugins.md` · 미작성 | 코드 확인(host·SDK 진입), 미확인(example plugin) |
| 21 | 앱 연결·도구 거버넌스 | 앱 연결(gallery → preflight → OAuth·machine sign-in·MCP JSON import → finish), 에이전트에 grant, action별 off/ask/allowed(별도 필드가 아니라 profile include entry와 `require_approval` policy의 조합), 새 tool 검토, test call, profile·policy, gateway·token·audit. run의 tool call → `policy.decide` → ask면 사람 승인 후 run 재개. 에이전트의 connection intent 포함 | `server/src/routes/tool-access.ts:toolAccessRoutes`, `server/src/routes/tool-gateway.ts:toolGatewayRoutes`·`mcpGatewayProtocolRoutes`, `server/src/services/tool-gateway.ts:createToolGatewayService`, `server/src/services/tool-access-policy.ts:toolAccessPolicyService` | 17, 18 | 핵심(provider별 setup은 부속) | [capabilities/tool-governance.md](./capabilities/tool-governance.md) · ready | 코드 확인(route·decide 호출), 미확인(provider별 흐름) |
| 22 | Paperclip을 MCP endpoint로 | 외부 assistant가 OAuth(dynamic client registration)나 device login으로 등록 → 회사·scope 동의 → Paperclip capability 호출(호출마다 grant·scope 재검사, mutation은 receipt로 멱등). 연결 목록·revoke. 이 경로에는 tool policy가 적용되지 않는다 | `server/src/routes/public-mcp.ts:publicMcpIngressRoutes`, `server/src/services/public-mcp/capabilities.ts:createPublicMcpExecutor`, `server/src/services/public-mcp/oauth.ts:createPublicMcpOAuth`, `cli/src/commands/mcp.ts` | 17 | 핵심(활성화 시) | `capabilities/public-mcp.md` · 미작성 | 코드 확인 |
| 23 | 외부 채팅 채널 | endpoint·credential 설정 → 외부 사용자 identity 연결 → inbound webhook → 에이전트 wake → 같은 thread로 답장(첨부·form·reaction). provider는 `CHAT_PROVIDERS`(Slack·Discord·Teams·Telegram·GitHub·iMessage-Photon 등)이고, email(AgentMail)·voice(Speko)는 별도 webhook이지만 같은 wake 패턴이라 이 행에 묶었다 | `server/src/routes/chat-channels.ts:chatWebhookRoutes`, `server/src/services/chat-channels.ts:chatChannelService`, `server/src/routes/email.ts`, `server/src/routes/voice-sessions.ts` | 17, 18, 11 | 핵심(iMessage-Photon·Speko voice는 실험) | `capabilities/chat-channels.md` · 미작성 | 코드 확인(route·provider 목록·wake), 미확인(provider 내부) |
| 24 | 서버 부트스트랩·설정·배포 모드·deadline 작업 | 서버 실행 → config(cloud면 `loadCloudBootstrapConfig`) → `DATABASE_URL`이 없으면 embedded Postgres → migration 검사 → `createApp` → listen → startup recovery → `registerScheduledWork`. deployment mode `local_trusted`·`authenticated`(private/public). 주기 작업은 cron이 아니라 `pg_notify`로 깨는 in-process deadline scheduler 하나다 | `server/src/index.ts:startServer`, `server/src/config.ts:loadConfig`, `server/src/config-file.ts:resolveDeploymentMode`, `server/src/services/delivery-work-coordinator.ts:createDeliveryWorkCoordinator`, `server/src/services/work-scheduler.ts:createWorkScheduler` | C1 | 핵심 | `capabilities/server-bootstrap.md` · 미작성 | 코드 확인, 추론(tailscale broker 내부) |
| 25 | CLI `paperclipai` | `onboard`·`run`으로 로컬 instance 설치·설정·실행(`run`은 server `startServer()`를 같은 프로세스로 import). 도메인 명령(company·issue·agent·secrets·skills·plugin·cost·mcp 등)은 REST 호출, `worktree`는 git worktree별 instance, `service`는 launchd·systemd | `cli/src/index.ts`(commander `program`), `cli/src/commands/run.ts:runCommand`, `cli/src/commands/onboard.ts:onboard`, `cli/src/client/http.ts:PaperclipApiClient` | 24 | 핵심 | `capabilities/cli.md` · 미작성 | 코드 확인 |
| 26 | Web UI shell·실시간 갱신 | SPA 로드 → React Query로 `/api/*` 조회, `/api/companies/:id/events/ws` 구독(재연결, 실패 시 polling). 서버가 static 또는 vite-dev로 서빙. 개별 페이지는 다른 행의 UI다 | `ui/src/main.tsx`, `ui/src/App.tsx:boardRoutes`, `ui/src/api/client.ts:api`, `ui/src/context/LiveUpdatesProvider.tsx`, `server/src/realtime/live-events-ws.ts:setupLiveEventsWebSocketServer` | C3 | 핵심 | `capabilities/web-ui-shell.md` · 미작성 | 코드 확인 |
| 27 | 온보딩·built-in 에이전트 | CLI onboarding wizard와 `auth bootstrap-ceo`, UI onboarding chat이 bundled markdown asset으로 첫 CEO 에이전트와 첫 task를 만든다. built-in 에이전트(briefs·learning·reflection-coach·summarizer)를 회사별로 provision·reset | `cli/src/onboard-service.ts:handleOnboardService`, `server/src/routes/onboarding-chat.ts`, `server/src/routes/built-in-agents.ts:builtInAgentRoutes`, `server/src/services/built-in-agents.ts` | 2, 3, 25 | 핵심 | `capabilities/onboarding.md` · 미작성 | 코드 확인(route·asset) |
| 28 | Native Paperclip Runner | adapter가 `paperclip_runner`이고 instance 실험 플래그가 켜졌을 때만 native 경로. 서버가 Rust `paperclip-runnerd`를 로컬·SSH·sandbox에 띄우고 PRP(WebSocket)로 session·turn·checkpoint·reattach를 관리 | `server/src/services/native-runtime/runtime-mode.ts:resolveNativeRuntimeMode`, `server/src/services/native-runtime/native-session-executor.ts:executePaperclipNativeSession`, `server/src/realtime/runner-prp-ws.ts:setupRunnerPrpWebSocketServer`, `packages/paperclip-runner/runner/crates/runner-core/src/bin/paperclip-runnerd.rs` | 12, 14 | 부속(실험, 별도 배포 단위) | `capabilities/native-runner.md` · 미작성 | 코드 확인(진입점), 미확인(Rust 내부) |
| 29 | Cloud managed hosting·idle sleep | `PAPERCLIP_CLOUD_TENANT_SERVER_TOKEN` 등으로 managed mode 감지 → 전제조건 검증, config qualification, warm standby, `/api/cloud/stacks` proxy. hosting 계층이 `POST /api/instance/task-drain`(`purpose: "idle"`)과 sleep-safety 조회로 instance를 재운다. `doc/idle-*.md` 약 35개는 이 sleep-safety 보고 규칙이다 | `server/src/services/cloud-instance.ts:isCloudManagedInstance`, `server/src/managed-cloud-prerequisites.ts`, `server/src/qualify-cloud-configuration.ts`, `server/src/routes/cloud.ts:cloudRoutes`, `server/src/routes/instance-settings.ts`(task-drain) | 24 | 부속 | `capabilities/cloud-hosting.md` · 미작성 | 코드 확인(진입점), 추론(내부) |
| 30 | 문서·storybook·릴리스·패키징·보조 패키지 | Mintlify `docs/`, `ui/storybook`, `scripts/release.sh` 계열, `Dockerfile`·`docker/*`(compose·ECS·quadlet), `integrations/assistant-plugins`(Claude·Codex plugin 생성), `packages/mcp-server`(stdio → REST), demo MCP server, `tailscale-https-broker`, `paperclip-eval-kernel` | `docs/docs.json`, `ui/storybook/.storybook/main.ts`, `scripts/release.sh`, `integrations/assistant-plugins/build.mjs`, `packages/mcp-server/src/stdio.ts:runServer` | 24 | 부속 | — (패밀리, 스펙 대상 아님) | 추론(파일 수준) |

**공유 계약** (여러 행이 실제로 같이 쓰는 것)

| 계약 | 쓰는 기능 | 진입점·처음 읽을 코드 | 스펙·상태 | 검증 수준 |
|---|---|---|---|---|
| C1. DB schema·공유 enum·validator | 거의 전부 | `packages/db/src/schema/*`(`issues.ts`, `agents.ts`, `heartbeat_runs.ts`, `agent_wakeup_requests.ts`, `execution_workspaces.ts`, `environment_leases.ts` 등), `packages/db/src/client.ts:createDb`, `packages/shared/src/constants.ts`(`ISSUE_STATUSES`, `APPROVAL_TYPES`, `DEPLOYMENT_MODES`), `packages/shared/src/validators/*` | 미작성 | 코드 확인 |
| C2. Actor·권한 검사 | 1~10, 17~23 | `server/src/middleware/auth.ts:actorMiddleware`(`req.actor`), `server/src/routes/authz.ts:assertCompanyAccess`·`assertBoard`·`assertInstanceAdmin`, `server/src/services/access.ts:accessService`, `server/src/services/authorization.ts:authorizationService` | [capabilities/actor-authz.md](./capabilities/actor-authz.md) · ready | 코드 확인 |
| C3. Activity log·live event | 1~10, 26, 20 | `server/src/services/activity-log.ts:logActivity`(행 저장 → `activity.logged` live event와 plugin domain event), `server/src/services/live-events.ts:publishLiveEvent` | 미작성 | 코드 확인 |
| C4. Wake 계약 | 3, 4, 5, 8, 11, 23 | `server/src/services/heartbeat.ts:heartbeatService`의 `wakeup`(= `heartbeat/queue.ts`의 `trackWakeup` → `enqueueWakeup`), `server/src/services/issue-assignment-wakeup.ts:queueIssueAssignmentWakeup`(담당 에이전트가 없거나 `backlog`이면 아무것도 안 함) | [capabilities/wake-contract.md](./capabilities/wake-contract.md) · ready | 코드 확인 |
| C5. Adapter 실행 계약 | 12, 13, 28 | `packages/adapter-utils/src/types.ts:ServerAdapterModule`·`AdapterExecutionContext`·`AdapterExecutionResult` | [capabilities/adapter-contract.md](./capabilities/adapter-contract.md) · ready | 코드 확인 |
| C6. Run 주입 계약(JWT·secret·skill·MCP) | 12, 17, 18, 19, 21 | `server/src/services/heartbeat/runtime-execution.ts`(`createLocalAgentJwt` 279행), `server/src/services/heartbeat/run-preparation.ts`(`resolveAdapterConfigForRuntime` 508행, `buildPaperclipRuntimeMcpServers` 905행) | [capabilities/run-injection.md](./capabilities/run-injection.md) · ready | 코드 확인 |
| C7. Plugin manifest·worker RPC | 14, 20, 21 | `packages/shared/src/types/plugin.ts:PaperclipPluginManifestV1`, `packages/shared/src/validators/plugin.ts:pluginManifestV1Schema`, `packages/plugins/sdk/src/worker-rpc-host.ts:startWorkerRpcHost` | 미작성 | 코드 확인(진입점) |

**스펙 통합 검토 (2026-11-20, 워크플로 4장 6번)**

- 범위: 승인 14행(2·3·4·5·7·10·11·12·13·15·16·17·18·21)과 공유 계약 4개(C2·C4·C5·C6), 모두 18개 스펙을 썼다. 작성은 Sonnet subagent가 했고, 메인 세션은 스펙마다 고위험 R-ID 1~3개를 원본과 대조했다(각 스펙 2.4). 18개 모두 미결정이 남아 `draft`다. 독립 검토와 재구현 검증은 하지 않았다.
- 대조에서 고친 것:
  - C4 `wake-contract`: 승인 reject의 wake 대상, `enqueueWakeup`의 앞단 게이트 4개.
  - C5 `adapter-contract`: `onCancellationReady` 호출 adapter 목록, 세션 상태 우선순위.
  - C6 `run-injection`: runtime-tools token의 `github_credentials` scope(30일), JWT TTL 문구.
  - `secrets`: 인용 설명. `budgets-costs`: case handoff 조기 반환.
- 선행 관계: `agents` ↔ `approvals`가 서로 걸려 있었다. `approvals`의 `depends`에서 `agents`를 뺐다. 채용 승인의 효과는 2행이 소유하고, `approvals`는 본문 설명에서만 참조한다. 나머지 `depends` 경로는 모두 존재한다.
- 경계 결정:
  - 키·JWT를 actor로 바꾸는 규칙은 C2가, 발급·폐기와 에이전트 간 권한은 17행이 맡는다.
  - 이슈 실행 잠금 해제와 대기 wake 승격은 11행이, 그 호출과 run 종료 후 이슈 부작용(서버가 쓰는 완료 댓글, reopen·blocked)은 12행이 맡는다.
  - retry 예약 시점·횟수는 16행이, 예약된 retry를 queued로 올리는 것은 11행이 맡는다.
  - runtime-tools token과 `/api/mcp/project-tools`는 발급을 C6이, 인증·소비를 21행이 맡는다.
  - 질문·승인 카드의 정의는 5행이 소유하고, 3·10·21행이 읽는다.
- 대표 흐름 (사람 → 에이전트 → 사람 → 에이전트). 근거는 각 스펙 R-ID다.
  1. 사람이 이슈를 만들고 에이전트에게 할당한다. 같은 부모·같은 제목의 이슈를 48시간 안에 다시 만들면 기존 이슈가 돌아온다([issues](./capabilities/issues.md) R-10). `backlog`가 아니면 `queueIssueAssignmentWakeup`이 wake를 낸다([wake-contract](./capabilities/wake-contract.md) R-03).
  2. `enqueueWakeup`이 게이트를 차례로 지난다. 앞단 게이트(interaction 배달 보류·mention 무시·preflight·receipt 재생) 다음에 회사 active, 예산, invokable, 정책, tree hold를 본다. 이슈 잠금 안에서는 새 run / 합치기 / 실행 중인 run 뒤 대기 중 하나로 정해진다([wake-queue](./capabilities/wake-queue.md) R-10). 같은 이슈의 처리는 직렬이고, 다른 이슈·다른 에이전트는 병렬이다. 동시 실행 상한은 에이전트별 `maxConcurrentRuns`(기본 20) 하나다(R-26, R-17).
  3. claim된 run은 워크스페이스를 정한다. 격리 플래그가 꺼진 기본 설정이면 모두 shared이고, 켜면 이슈별 git worktree가 된다([workspaces](./capabilities/workspaces.md) R-02). 서버는 run 전용 JWT(`PAPERCLIP_API_KEY`, 기본 48h), bind된 secret, MCP gateway token을 넣는다([run-injection](./capabilities/run-injection.md) R-01, R-12, [secrets](./capabilities/secrets.md) R-18).
  4. `adapter.execute`가 에이전트 CLI를 띄운다. claude·codex·gemini·kimi는 ACP engine이 기본이다([adapters](./capabilities/adapters.md) R-10). 에이전트는 JWT로 같은 REST API를 불러 댓글·상태를 남긴다. 다른 에이전트의 이슈에 쓰거나 할당하는 것도 기본으로 열려 있고, interaction permission·trust preset·제한 정책으로 좁힌다([actor-authz](./capabilities/actor-authz.md) R-38·R-39, [agent-identity](./capabilities/agent-identity.md)).
  5. 에이전트가 사람에게 묻는다(`ask_user_questions` 카드). 서버는 run을 붙들지 않아 run은 끝나고, 카드는 이슈 상태를 바꾸지 않는다([approvals](./capabilities/approvals.md) R-31). 도구 호출이 `require_approval`에 걸려도 run은 멈추지 않는다. gateway가 409 `approval_required`를 돌려주고, 이슈에 `request_confirmation` 카드가 생긴다([tool-governance](./capabilities/tool-governance.md)).
  6. run이 끝나면 서버가 최종 응답을 에이전트 신원 댓글로 남긴다([run-lifecycle](./capabilities/run-lifecycle.md) R-13). 그다음 이슈 실행 잠금을 풀고 대기 중인 wake를 올린다([wake-queue](./capabilities/wake-queue.md)).
  7. 사람이 inbox·attention에서 카드를 보고 답한다([oversight](./capabilities/oversight.md)). 질문 답은 정책과 상관없이 담당 에이전트를 `issue_commented`(`mutation:"interaction"`)로 깨운다. 도구 승인이면 서버가 저장된 인자로 도구를 직접 실행한 뒤 깨운다([approvals](./capabilities/approvals.md) R-27, [tool-governance](./capabilities/tool-governance.md)). 새 run이 1~6을 반복한다.
  8. 실패하면 일시적 업스트림 오류는 최대 2회 자동 retry한다. 재시작으로 끊긴 run은 별도 lane에서 이어진다. 그래도 안 되면 sweep이 이슈를 `blocked`로 바꾸고 board 소유 recovery action을 남긴다. 사람은 `POST /api/issues/:id/retry`로 다시 시작한다([recovery](./capabilities/recovery.md)). 예산 hard stop은 run을 취소하고 incident를 열며, 사람이 한도를 올리면 이어진다([budgets-costs](./capabilities/budgets-costs.md) R-17, R-21).
- 스펙에서 나온 새 행 후보(아직 feature map에 넣지 않음, 사용자 결정 대기):
  - ACP engine: `packages/adapter-utils/src/acpx-engine`, 약 6,000줄. 주요 adapter의 기본 실행 경로다.
  - trust preset·low-trust 경계: `services/trust-preset-resolver.ts`.
  - 권한 grant 모델: `principal_permission_grants`, `PATCH /agents/:id/permissions`.
  - 질문 응답 delivery outbox와 결정 카드 효과 실행.
  - Ask-first 도구 승인 수명주기와 connection intent.
  - 자동 run brake: `recovery/automatic-run-brake.ts`.
  - decision queue·retention.
  - task watchdog.
  - 교차 이슈 쓰기 상한: `cross-issue-influence-limit.ts`.

**대조한 범위와 미탐색 영역**
- 대조: repo 자체 feature map `maps/feature-map/README.md`의 35개 기능과 capability ID 목록, `server/src/app.ts`의 route import·mount(약 130개 route 파일), `pnpm-workspace.yaml`과 각 `package.json`의 `bin`·`exports`, `cli/src/index.ts`의 명령 등록. repo feature map의 35개 기능은 모두 위 행 어딘가에 들어간다. `navigation-preferences`와 `developer-labs`는 UI 전용이라 26행과 30행에 굵게 넣었다.
- 문서와 구현의 차이:
  - `doc/TASKS.md`는 스스로 "target model, some aspirational"이라고 쓴다. Initiative·Milestone·Team, `related`·`duplicate` 관계를 설명하지만 코드의 관계 타입은 `blocks` 하나이고 해당 테이블도 없다(subagent 보고, 코드 확인).
  - `doc/CHANNELS.md`는 채팅 채널이 아니라 릴리스 채널 문서다. 채팅 문서는 `doc/chat-connector-development.md`다.
  - `doc/decision-models.md`의 "decision model"은 회사의 LLM 연결 설정이다. 5행의 결정 카드(`decisions`)와 다르다.
  - `docs/built-in-agents.md`는 built-in이 `briefs`·`learning`이라고 하지만 코드 registry에는 `reflection-coach`·`summarizer`도 있다.
  - Secret provider registry의 `gcp_secret_manager`·`vault`는 stub(`server/src/secrets/external-stub-providers.ts`)이다.
  - `google-sheets-mcp-server`는 "demo"로 불리지만 서버의 tool gateway가 stdio 명령으로 실제 띄운다(`server/src/services/tool-gateway.ts` 677행 부근).
  - execution admission 모듈은 테이블만 있고 프로덕션에서 쓰지 않는다(`server/src/modules/README.md`, "Nothing writes admissions or caps in production yet").
  - `paperclip_runner` adapter의 `execute`는 항상 오류를 내는 sentinel이다. native 실행은 heartbeat의 native 분기가 맡는다.
  - `server/src/app.ts`가 `heartbeatService(db, …)`를 여러 번 생성한다(635·971·973·1085행 부근). 인스턴스별 메모리 상태가 공유되지 않을 수 있다(추론).
- 미탐색: 개별 UI 페이지, 채팅 provider 내부, Rust runner-core 내부, e2b 외 sandbox provider, `adapter-utils/src/acpx-engine`, session compaction, responsibilities(약 15개 route 파일, 실험), workflows·folders·decision queue·decision training, agent chat·board chat, 외부 에이전트 모듈(`server/src/modules/external-agents`), adapter 로그인·계정 흐름, `server/src/maintenance/*`(migration 유틸로 보임), `resource-memberships`·`agent-permission-grants`·`workload-identity` route. 목적이 정해지지 않아 넓이만 맞추고 깊이는 진입점에서 멈췄다.

---

## 3. 핵심 아키텍처 feature map (archify Diagrams)

| 다이어그램 | 원본 JSON | 시각화 HTML | 설명 |
|---|---|---|---|
| 전체 모듈 구조도 | [structure.json](./diagrams/structure.json) | [structure.html](./diagrams/structure.html) | 진입 채널 4개 → HTTP 서버 → 도메인 → heartbeat → adapter → 에이전트 프로세스, 에이전트의 REST·tool 호출 |

검증: archify `finalize` 4개 gate(validate·deliver·check·browser-check) 통과, `--repo-root`로 `sources` 인용 검증 포함(자동 검사). **시각 검토는 하지 않았다.**

### 그림 해설

**읽는 순서**
1. 왼쪽 진입 채널: Web UI, CLI, 외부 assistant(MCP), 채팅 provider(webhook)가 모두 HTTP 서버 하나로 들어온다.
2. HTTP 서버 → 도메인 서비스 → `wakeup()` → Heartbeat. 이슈 같은 상태 변경이 에이전트 실행으로 넘어가는 지점이 이 화살표 하나다.
3. Heartbeat → Adapter registry → Agent CLI 프로세스. 에이전트 프로세스는 run JWT로 다시 HTTP 서버를 호출하고(오른쪽 아래에서 왼쪽으로 가는 선), 외부 도구는 Tool gateway를 거친다.

**구조도: 모듈별 역할**

| 모듈 | 맡은 일 | 주고받는 것 | 근거 (`파일:심볼`) | 검증 수준 |
|---|---|---|---|---|
| Web UI | board SPA. REST 조회와 회사별 live event 구독 | 입력: 사용자 조작. 출력: `/api/*` fetch, `/api/companies/:id/events/ws` | `ui/src/api/client.ts:8`(`BASE = "/api"`), `ui/src/main.tsx:141`(`LiveUpdatesProvider`) | 코드 확인 |
| paperclipai CLI | 설치·실행·도메인 명령 | `run`은 server를 같은 프로세스로 import, 나머지는 HTTP | `cli/src/index.ts:63`, `cli/src/client/http.ts:53`(`PaperclipApiClient`) | 코드 확인 |
| 외부 assistant | Paperclip을 MCP 서버로 쓰는 클라이언트 | OAuth·device grant 후 capability 호출 | `server/src/routes/public-mcp.ts:43`(`publicMcpIngressRoutes`), `server/src/app.ts:1133` | 코드 확인 |
| 채팅 provider | Slack 등 외부 대화 | webhook → `chatChannelService.handleWebhook` → wake | `server/src/routes/chat-channels.ts:795`, `server/src/services/chat-channels.ts:1297` | 코드 확인 |
| HTTP 서버 | Express app. `/api` router, actor 판정, live events WS, MCP ingress, plugin UI static | 입력: 모든 채널 요청. 출력: 도메인 서비스 호출, WS 이벤트 | `server/src/app.ts:1149`(`app.use("/api", api)`), `server/src/middleware/auth.ts:275`(`actorMiddleware`), `server/src/index.ts:1095`(live events WS) | 코드 확인 |
| 도메인 서비스 | 회사·에이전트·이슈·승인·루틴·예산 상태와 규칙 | 입력: route 호출. 출력: Postgres 쓰기, `logActivity`, `heartbeat.wakeup` | `server/src/services/issues.ts:7164`, `server/src/services/issue-assignment-wakeup.ts:26-54`, `server/src/services/approvals.ts:173` | 코드 확인 |
| Postgres | 모든 상태. `DATABASE_URL`이 없으면 embedded Postgres | Drizzle SQL, `pg_notify` work signal | `packages/db/src/client.ts:619`(`createDb`) | 코드 확인 |
| Heartbeat | wake 접수·대기열·claim, run 실행과 완료 처리, budget gate | 입력: `wakeup(agentId, opts)`. 출력: `heartbeat_runs`, adapter 호출, 다음 run 승격 | `server/src/services/heartbeat/queue.ts:2774`(`enqueueWakeup`), `queue.ts:1180`(`getInvocationBlock`), `server/src/services/heartbeat.ts:1965`(`executeRunAttempt`), `heartbeat/run-completion.ts:402` | 코드 확인 |
| Native runner | 실험 경로. Rust runnerd를 띄우고 PRP로 관리 | heartbeat의 native 분기에서만 | `server/src/services/heartbeat/runtime-execution.ts:661`, `native-runtime/native-session-executor.ts:10569` | 코드 확인(진입점) |
| Adapter registry | adapter 타입 → `ServerAdapterModule` | `execute(ctx)` → `AdapterExecutionResult` | `server/src/adapters/registry.ts:1164`, `packages/adapter-utils/src/types.ts:508`, `heartbeat/runtime-execution.ts:897` | 코드 확인 |
| 환경·워크스페이스 | 환경 lease 확보와 작업 디렉터리(worktree 등) 결정 | 입력: run·프로젝트 정책. 출력: lease, cwd | `server/src/services/heartbeat/workspace-preparation.ts:658`(`acquireForRun`), `:1004`(`realizeExecutionWorkspace`) | 코드 확인 |
| Agent CLI 프로세스 | 실제 에이전트(Claude Code 등) | adapter가 띄움. run JWT(`PAPERCLIP_API_KEY`)로 REST, MCP gateway로 tool 호출 | `packages/adapters/claude-local/src/server/execute.ts:1003`, `heartbeat/runtime-execution.ts:279`(`createLocalAgentJwt`) | 코드 확인(spawn·JWT), 추론(결과를 REST로 남긴다는 것) |
| Tool gateway | 에이전트 tool 호출의 정책 판정과 중계 | `POST /mcp/gateways/:publicId` → `policy.decide` → upstream 앱이나 plugin tool | `server/src/routes/tool-gateway.ts:267`, `server/src/services/tool-gateway.ts:1522` | 코드 확인 |
| Plugin workers | plugin을 자식 worker로 띄워 JSON-RPC로 호출 | tool·environment hook·UI contribution | `server/src/services/plugin-worker-manager.ts:4072`, `packages/plugins/sdk/src/define-plugin.ts:625` | 코드 확인 |

**실행 흐름: 이슈 할당 → 에이전트 실행** (흐름도는 따로 그리지 않음)
1. 이슈 생성 route가 `queueIssueAssignmentWakeup`을 fire-and-forget으로 부른다(`server/src/routes/issues.ts:13479`). 담당 에이전트가 있고 `backlog`가 아니면 `heartbeat.wakeup`(`issue-assignment-wakeup.ts:54`). 코드 확인.
2. `enqueueWakeup`이 wake-queue 모듈로 admission을 정한다: 새 run, 합치기, 또는 실행 중인 run 뒤에 대기. budget gate(`getInvocationBlock`)도 여기서 검사한다(`heartbeat/queue.ts:2774`, `:1180`). 코드 확인.
3. claim된 run은 `executeRun`으로 간다(`queue.ts:2703`). `executeRunAttempt`가 워크스페이스·환경을 준비한다(`heartbeat.ts:2946` → `workspace-preparation.ts:658`, `:1004`). 코드 확인.
4. runtime을 고른다. `paperclip_runner`가 아니면 legacy(`native-runtime/runtime-mode.ts:88`). secret을 resolve하고(`run-preparation.ts:508`) MCP gateway token을 만든다(`run-preparation.ts:905`). 코드 확인.
5. `adapter.execute(ctx)`(`runtime-execution.ts:897`) → 로컬 CLI adapter는 `runAdapterExecutionTargetProcess`로 CLI를 띄운다(`claude-local/src/server/execute.ts:1003`). 코드 확인.
6. `completeRun`이 결과를 판정하고 log를 마감한 뒤 다음 queued run을 승격한다(`run-completion.ts:402`). 실패하거나 출력이 끊기면 retry·watchdog이 이어받는다(16행). 코드 확인.

**미확인 영역**
- (2026-11-20 해소) 에이전트는 REST·MCP로 댓글·상태를 남기고, run이 끝나면 서버도 최종 응답을 에이전트 신원 댓글로 쓴다(`run-completion.ts:905-940`, [run-lifecycle](./capabilities/run-lifecycle.md) R-13). 이슈 상태는 서버가 직접 바꾸지 않고, 잠금 해제 경로에서 reopen·blocked만 쓴다(R-14).
- 그림에서 뺀 것: deadline scheduler(routines·timers·retry가 heartbeat와 도메인을 깨움, 24행), heartbeat의 DB 쓰기, 환경 → plugin sandbox RPC(`environment-runtime.ts:2017`), secret·skill 주입 경로(C6), cloud·tailscale broker·docs.

---

## 4. 질문 (Questions)

아직 없다.

---

## 5. 다음 작업 및 연계 링크

- **다음 세션 계획**: [next.md](./next.md)
- **기능 스펙**: 18개 `draft`(2절 feature map·공유 계약 표의 링크, 통합 검토는 2절 "스펙 통합 검토").
