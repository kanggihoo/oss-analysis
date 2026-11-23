---
sha: "46dde54f521b4a21ee2c1ce2540cbed0a962b7a6"
created: 2026-11-20
updated: 2026-11-20
sources:
  - server/src/services/heartbeat/workspace-preparation.ts
  - server/src/services/workspace-runtime.ts
  - server/src/services/nested-repository-worktrees.ts
  - server/src/services/execution-workspace-policy.ts
  - server/src/services/execution-workspace-branch-ownership.ts
  - server/src/services/isolated-task-directory.ts
  - server/src/services/workspace-source-lock.ts
  - server/src/services/execution-workspaces.ts
  - server/src/services/heartbeat.ts
  - server/src/services/heartbeat/environment-selection.ts
  - server/src/services/heartbeat/workspaces.ts
  - server/src/services/heartbeat/retries.ts
  - server/src/modules/run-dispatch/domain/wake-context.ts
  - server/src/config.ts
  - packages/db/src/schema/execution_workspaces.ts
  - packages/db/src/schema/issues.ts
  - packages/shared/src/types/workspace-runtime.ts
  - server/src/services/persisted-workspace-source.ts
  - server/src/services/isolated-remote-workspace-source.ts
  - server/src/services/execution-workspace-source-roots.ts
  - server/src/services/task-workspace-lineage.ts
  - server/src/services/task-workspace-selection.ts
  - server/src/services/fresh-workspace-seed.ts
  - server/src/services/workspace-compaction.ts
  - server/src/services/terminal-workspace-work.ts
  - server/src/services/low-trust-runtime-containment.ts
  - server/src/services/heartbeat/queue.ts
  - server/src/routes/execution-workspaces.ts
  - server/src/routes/task-workspaces.ts
depends:
  - run-lifecycle.md   # 12행 선행 스펙. 작성 중이라 경로만 둔다
  - wake-queue.md      # 11행. 같은 이슈 run의 이슈 잠금·predecessor 검사(R-22·R-26)가 U-04의 답
  - issues.md          # 3행. checkout 잠금(R-44~R-46)
status: draft
---

# 실행 워크스페이스 (cwd 결정 · worktree 격리 · 바인딩 · 재사용 · 정리)

> run 하나가 시작될 때, (agent, issue, project 정책, 이슈에 저장된 바인딩)을 입력으로 받아 프로젝트 workspace 전략(`project_primary` / `git_worktree` 등)에 따라 에이전트가 쓸 cwd를 정하고, 그 결과를 `execution_workspaces` 행으로 저장해 이슈에 묶으며, 같은 이슈의 다음 run에서 그 행을 복원·재사용하고, 이슈가 끝나면 정리(archive)한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]
1. run 실행 준비(`heartbeat.ts`)가 먼저 이슈에 대기 중인 workspace 선택을 적용하고(R-29), 조상 이슈의 workspace에 묶인 이슈의 바인딩을 푼다(R-28). 이어서 `requestedExecutionWorkspaceMode`를 정한다. 이슈 설정 → 프로젝트 정책 → 기본값 순이다(R-01~R-03). 그다음 `workspaceStrategy`를 담은 실효 config를 만든다(R-04).
2. `selectHeartbeatEnvironment`가 이슈에 묶인 `execution_workspaces` 행을 읽고 재사용 여부를 정한다(R-14). 닫힌(archived 등) 행이 reopen 대상이면 먼저 reopen한다(R-25). 공유 workspace의 동시 실행 정책으로 이 run을 미룰지(defer) 정한다(R-20).
3. `prepareHeartbeatWorkspace`가 이슈 단위 DB advisory lock을 잡고(R-18) 준비 본체를 돈다.
4. 원본(source) cwd를 정한다: 프로젝트 workspace → 저장된 세션 cwd → 폴백(R-05). 재사용이고 전략이 `git_worktree`면 현재 프로젝트 설정이 아니라 행에 기록된 저장소에서 원본을 증명해 찾는다(R-32). fresh 재시도면 원본 자리에 커밋만 복제한 시드를 둔다(R-27).
5. 재사용이면 저장된 행의 cwd를 복원하고(R-15), 아니면 `realizeExecutionWorkspace`가 전략대로 cwd를 만든다. `git_worktree`면 이슈 기반 branch 이름으로 worktree를 만들거나 재사용한다(R-07~R-11).
6. `execution_workspaces` 행을 만들거나 갱신하고(R-12) 이슈에 바인딩한다(R-13). 이전 행은 `idle`로 내린다.
7. 환경 lease를 `acquireForRun`으로 얻고 `realizeForRun`으로 실현한 뒤 최종 workspace id를 이슈에 다시 바인딩한다(R-26). 이후 에이전트가 이 cwd에서 실행된다.
8. 이슈 트리가 모두 종료되면 정리 sweep이 일정 cooldown 뒤에 worktree를 제거하고 행을 `archived`로 닫는다(R-22, R-23). 종료 1시간 뒤에는 의존성·빌드 산출물 디렉터리만 먼저 치운다(R-31). 사람은 같은 일을 API로 직접 할 수 있다(R-30). 닫힌 행은 같은 이슈가 다시 열리면 reopen된다(R-25).

### 1.2 범위·통합 지점 [필수]
- 제공: 프로젝트 정책·이슈 설정에서 workspace mode/strategy를 풀어 내는 규칙, 원본 cwd 해석, `git_worktree` 실현(branch·경로·재사용·복원·정합 검증), `execution_workspaces` 영속화와 이슈 바인딩, 공유 workspace 동시성 처리, 종료 이슈의 정리와 reopen, 하위 저장소(nested repository) worktree 보조 규칙.
- 제외(이유):
  - 환경 lease(14행): `acquireForRun`·`realizeForRun`을 부르는 경계(R-26)까지만 쓴다. lease 내부는 다루지 않는다.
  - run 수명주기·wake queue·이슈(12·11·3행): 같은 이슈의 run이 둘 이상 `running`이 되지 않게 하는 잠금은 이 스펙 몫이 아니다. 접수 때 이슈의 활성 run을 정해 다른 wake를 합치거나 대기시키는 규칙(`wake-queue.md` R-08~R-10), claim 트랜잭션의 이슈 행 잠금·`executionRunId` 기록·predecessor 검사(같은 문서 R-22·R-26), 에이전트의 checkout 잠금(`issues.md` R-44~R-46)이 거기 있다. 이 보장의 범위가 이 스펙의 격리 결론에 주는 영향은 R-19에서 요약한다(U-04 해소). run 상태 전이와 준비 중 예외의 종결(`failRunSetup`)은 `run-lifecycle.md` R-05·R-21, `WorkspaceBusyDeferral`을 받은 run을 `scheduled_retry`로 미루고 깨우는 간격은 `wake-queue.md` R-24 몫이다.
  - 어댑터 계약(C5, `adapter-contract.md` R-17)의 `workspaceRestoreFailure` 닫힌 코드 5개(`restore_permission_denied`·`restore_lock_timeout`·`restore_unsafe_archive`·`restore_invalid_metadata`·`restore_failed`)는 어댑터가 실행이 끝난 뒤 샌드박스의 작업 파일을 되가져오다 실패했을 때 `withWorkspaceRestore`(`packages/adapter-utils/src/workspace-restore-result.ts`)가 채운다. 이 스펙 R-15의 "복원"은 실행 전에 서버가 저장된 worktree를 다시 붙이는 일이라 오류 표현이 다르다(`workspaceValidation.reason` 문자열과 `inherited_workspace_reuse_failed`/`_unavailable` 메시지). 두 코드 집합은 겹치지 않는다(검색 범위·한계는 2.1 R-15).
  - trust preset(`standard`/`low_trust_review`/`denied`)을 정하는 규칙은 `actor-authz.md` R-36 몫이다. 이 스펙은 판정 결과(`trustPreset.kind`)를 입력으로만 쓴다(R-03, R-17). 그 결과를 workspace 쪽에서 검사하는 사전 검사(`assertLowTrustWorkspaceIsolation`)는 어느 선행 스펙에도 없어 R-03에 쓴다.
  - PR 전달·delivery 증명과 diff plugin: 정리 판정에서 "머지됨" 입력으로만 언급한다(R-22).
  - 사용자가 범위에서 뺀 영역의 분기(U-03 해소). 모두 `prepareHeartbeatWorkspaceLocked`(`workspace-preparation.ts`) 안에서 로컬·비 controller 경로와 갈라지는 분기이고, 이 스펙은 갈라지는 조건과 건너뛰는 규칙(R-04, R-13, R-26)까지만 쓴다.
    - 원격 workspace 저장(`remoteWorkspace`, `reserveRemoteWorkspace`, 원격 writer가 있을 때의 `WorkspaceBusyDeferral`): feature map 14(실행 환경·sandbox·원격). 이 분기는 `realizeExecutionWorkspace`를 부르지 않는다.
    - plugin 저장소 provider·plugin task workspace(`providerType:"plugin"`, `plugin_workspace_strategy_unsupported`): feature map 20(plugin). 1.3의 `providerType` 값 목록에만 남긴다. 다만 plugin 저장소 정책이 있을 때 `operator_branch`의 전략이 살아남는 분기가 있어 R-04에 조건으로만 적는다.
    - native runner의 복구·재개·네이티브 채팅 task root(`nativeRecoveryExecutionWorkspaceId`, `persistedNativeExecutionInput`, `nativeChatWorkspaceScope`)와 `provider_api`·`.run` controller 전용 디렉터리(`<instanceRoot>/runtime/paperclip-runner/…`, 0700, 행·바인딩·잠금 없음): feature map 28(native runner).
    - fresh 재시도(`fresh_isolated_workspace`): workspace 쪽 효과만 이 스펙이 소유한다(R-03의 mode 강제와 바인딩 가리기, R-27의 시드). fresh를 고르는 판정(`fresh-workspace-continuation.ts`, `fresh-continuation-fallback.ts`)과 이전 시도의 파일을 보존·첨부하는 부분(`attachPreservedWorkspaceSnapshots`, `describeRetainedPriorWorkspace`가 만드는 `priorWorkspace`·`recoveredFiles` context)은 16행 recovery 소관이다. 현재 `recovery.md`는 이를 다루지 않는다(`grep -n -i fresh recovery.md`는 무관한 두 줄뿐). 선행 스펙에 영향 있는 사실로 보고한다.
    - 사람이 하는 branch 정합 API(`POST /execution-workspaces/:id/reconcile-branch`, mode `forward`/`override`/`quarantine_restore`, `routes/execution-workspaces.ts:1105-1194`)와 recovery action·rescue ref 연동: R-10이 실패로 끝낸 불일치를 board가 고치는 흐름이라 16행 recovery·18행 oversight 소관으로 두고 읽지 않았다.
  - 기본으로 꺼진 선택 기능: git cache 만료·base 만료·restore point(`PAPERCLIP_GIT_CACHE_EXPIRATION_ENABLED`·`PAPERCLIP_GIT_BASE_EXPIRATION_ENABLED`·`PAPERCLIP_GIT_RESTORE_POINTS_ENABLED`), isolated repository rehome, nested clone migration, task directory retention. 환경변수 기본값이 모두 꺼짐임을 `server/src/config.ts:399-424`에서 확인했다. 이 스펙은 꺼진 기본 구성의 동작만 쓴다. 켜면 sweep이 isolated worktree 행의 archive 대신 `expireReconstructableGitWorkspace`를 타므로(`execution-workspaces.ts` sweep 안의 `gitExpirationCandidate` 분기) R-22·R-23이 달라진다. `savedGitWorkspaceRestoration`·restore point 복원(`ensurePersistedExecutionWorkspaceAvailable` 안)은 행 metadata에 해당 기록이 없으면 동작하지 않는 분기로 보고 R-15에 넣지 않았다.
- 외부 의존·선행 계약: 호출자(`heartbeat.ts`)가 run·agent·issue·프로젝트 정책·trust preset을 입력으로 준다. DB(`issues`, `execution_workspaces`, `project_workspaces`, `heartbeat_runs`), 로컬 파일 시스템, `git` 실행 파일에 의존한다. run이 `running`인지 같은 run 상태 판단은 `run-lifecycle.md` 몫이다.
- 소유 상태·부작용: `execution_workspaces` 행(생성·갱신·상태 전이), `issues.execution_workspace_id`·`execution_workspace_preference`·`execution_workspace_settings`·`workspace_binding_revision`, 디스크의 worktree 디렉터리와 git branch·worktree 등록, 이슈 단위 advisory lock(트랜잭션 수명).

### 1.3 인터페이스와 데이터 의미 [필수]
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| `ExecutionWorkspaceMode` (이슈 설정·프로젝트 `defaultMode`의 값) | `inherit` \| `shared_workspace` \| `isolated_workspace` \| `operator_branch` \| `reuse_existing` \| `agent_default` (프로젝트 `defaultMode`는 `shared_workspace` \| `isolated_workspace` \| `operator_branch` \| `adapter_default`) | `inherit`·`reuse_existing`은 mode 해석에서 무시된다. 이슈 설정 파서는 `project_primary`→`shared_workspace`, `isolated`→`isolated_workspace` 별칭을 받는다. |
| workspace strategy `type` | `project_primary` \| `git_worktree` \| `adapter_managed` \| `cloud_sandbox` | 실제 cwd를 만드는 것은 `git_worktree`뿐이다. 그 외 값은 실현 단계에서 모두 `project_primary`(원본 cwd 그대로)로 처리된다(R-04). 부속 필드: `baseRef`, `branchTemplate`, `existingBranch`, `worktreeParentDir`, `provisionCommand`, `runtimeProvisionCommand`, `teardownCommand`. |
| 공유 workspace 동시성 | `auto` \| `serialize` \| `allow` (이슈 설정 → 프로젝트 정책 → `auto`) | R-20에서만 쓰인다. |
| `execution_workspaces` 행 | `id`, `companyId`, `projectId?`, `projectWorkspaceId?`, `sourceIssueId?`, `mode`, `strategyType`, `name`, `status`(기본 `active`), `cwd?`, `repoUrl?`, `baseRef?`, `branchName?`, `providerType`(기본 `local_fs`), `providerRef?`, `derivedFromExecutionWorkspaceId?`, `lastUsedAt`, `openedAt`, `closedAt?`, `cleanupEligibleAt?`, `cleanupReason?`, `metadata?`(jsonb), `createdAt`, `updatedAt` | `mode` 저장값: `shared_workspace` \| `isolated_workspace` \| `operator_branch` \| `adapter_managed`(+ `cloud_sandbox`). `status`: `active` \| `idle` \| `in_review` \| `archived` \| `cleanup_failed`. `providerType`: `local_fs` \| `git_worktree` \| `adapter_managed` \| `cloud_sandbox` \| `plugin`. `providerRef`는 worktree 경로다. 인덱스는 (company, project, status), (company, project_workspace, status), (company, source_issue), (company, last_used), (company, branch). |
| 이슈 쪽 바인딩 필드 | `execution_workspace_id`, `execution_workspace_preference`(`reuse_existing` \| `create_new` 등), `execution_workspace_settings`(jsonb), `workspace_binding_revision`(int, 기본 0), `workspace_selection`(typed intent) | 이슈가 workspace를 "소유"한다. 행이 아니라 이슈 쪽 포인터가 재사용 여부를 정한다(R-14). 바인딩이 바뀔 때만 revision이 오른다(R-13). |
| worktree 위치·이름 | `<worktreeParentDir 또는 <repoRoot>/.paperclip/worktrees>/<branchName>` | `branchName`은 `existingBranch` 또는 `branchTemplate`(기본 `{{issue.identifier}}-{{slug}}`)을 렌더한 뒤 정리한 값이다. 템플릿 변수: `issue.id/identifier/title`, `agent.id/name`, `project.id`, `workspace.repoRef`, `slug`. |
| `sanitizeBranchName` | string → string | 허용 문자 `[A-Za-z0-9._/-]`만 두고 나머지 연속 구간을 `-`로, 앞뒤 `-/.` 제거, 120자 절단, 빈 값이면 `paperclip-work`. C-03. |
| 환경변수 `PAPERCLIP_WORKSPACE_REAPER_COOLDOWN_DAYS` | 0 이상 숫자(일) | 정리 cooldown. 비었거나 음수·비숫자면 1일. 0이면 같은 sweep에서 정리. C-08. |
| 격리 task 디렉터리 | `<instanceRoot>/isolated-workspaces/<companyId>/<issueId>` (재시도 attempt는 `isolated-workspace-attempts/<companyId>/<issueId>/<runId>`) | git이 없는 격리 작업용. 모드 0700, 심볼릭 링크 거부. R-17. |
| run context 출력 | `context.executionWorkspaceId`, `heartbeat_runs.context_snapshot` | 준비가 끝나면 행 id를 run의 context에 쓴다. R-26. |

### 1.4 행동 규칙과 남은 질문 [필수]
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | mode 해석. 이슈 설정 `mode`가 `inherit`·`reuse_existing`이 아닌 값이면 그것을 쓴다. 없으면 프로젝트 정책이 `enabled`일 때 `defaultMode`(`isolated_workspace`/`operator_branch`/`adapter_default`→`agent_default`/그 외→`shared_workspace`). 둘 다 없고 레거시 `useProjectWorkspace === false`면 `agent_default`. 그 외 `shared_workspace` | 결과가 요청 mode. 기본은 공유(`shared_workspace`)다. C-02 | 코드 확인 |
| R-02 | 프로젝트 정책은 인스턴스 실험 플래그 `enableIsolatedWorkspaces`(또는 정책의 `storageProviderPluginId`)가 꺼져 있으면 `null`로 무시된다. 이슈 설정은 "runtime workspace selection"(레거시 UI 플래그 \|\| typed selection 존재 \|\| 이슈에 바인딩 존재)이 아니면 무시된다. 인스턴스 플래그 `enableIsolatedWorkspacesByDefault`와 `enableIsolatedWorkspaces`가 둘 다 켜져 있고 프로젝트에 workspace가 있으며 저장된 정책이 없을 때만 `{enabled:true, defaultMode:isolated_workspace}`가 대입된다. 저장된 정책은 `enabled:false`여도 우선한다. 두 플래그의 기본값은 모두 `false` | 플래그를 켜지 않으면 `defaultMode`·이슈 `mode`는 효과가 없고 모든 run은 공유 workspace다 | 코드 확인 |
| R-03 | trust preset이 `low_trust_review`이고 해석 결과가 `shared_workspace`면 요청 mode를 `isolated_workspace`로 올린다(mode 값만 바뀐다. 실제로 worktree가 생기는지는 R-04). `fresh_isolated_workspace` 재시도 run은 항상 `isolated_workspace`이고 이슈의 기존 바인딩을 `null`/`create_new`로 가린다(이 run 안에서만. 이슈 행은 안 바꾼다). 원본 cwd 해석 직전의 사전 검사(`workspace-preparation.ts:328` `resolveWorkspaceAfterLowTrustPreflight` → `assertLowTrustWorkspaceIsolation`)가 preset별로 run을 막는다. `denied`면 preset의 사유 코드로, `low_trust_review`면 아래를 이 순서로 검사해 하나라도 어긋나면 준비 중 오류(422)로 run이 실패한다: 격리 플래그(`enableIsolatedWorkspaces`) 꺼짐 → `low_trust_isolation_unavailable`, 요청 mode가 `isolated_workspace`가 아님 → `low_trust_requires_isolated_workspace`, 이슈가 trust boundary 밖 → `low_trust_boundary_mismatch`(사람이 지시한 이슈이거나 `isIssueWithinLowTrustBoundary`이거나 boundary 루트 이슈의 후손(깊이 상한 `LOW_TRUST_ISSUE_ANCESTRY_MAX_DEPTH`)이면 통과하고, boundary 판정 내부는 `actor-authz.md` R-36 몫), 선택된 환경 driver가 `sandbox`가 아님 → `low_trust_requires_sandbox_environment` | 격리 플래그가 꺼진 인스턴스에서는 저신뢰 run이 실행되지 않고 실패한다. 플래그가 켜져 있어도 mode만 올릴 뿐이라 프로젝트 정책·이슈 설정이 없으면 전략이 `project_primary`로 남는다(R-04). 저신뢰 run은 sandbox 환경만 허용되므로 로컬 공유 checkout을 직접 쓰는 일은 이 사전 검사가 막는다 | 코드 확인 |
| R-04 | 실효 config의 `workspaceStrategy`. workspace 통제(프로젝트 정책 enabled \|\| 이슈에 mode/strategy/runtime 설정 \|\| `useProjectWorkspace===false`)가 있을 때, mode가 `isolated_workspace`(또는 storage plugin 정책 + non-`agent_default`)면 전략은 다음 순서의 첫 값이다: 이슈 전략(프로젝트 전략과 type이 같으면 `{...프로젝트, ...이슈}`로 병합, 다르면 이슈 것만) → 프로젝트 전략 → (mode가 `isolated_workspace`일 때만) agent config 자신의 `workspaceStrategy` → 기본값 `{type: mode가 isolated_workspace면 "git_worktree", 아니면 "project_primary"}`. 이슈가 `existingBranch`만 고정하고 `branchTemplate`가 없으면 병합된 프로젝트의 `branchTemplate`는 지운다. 그 외 mode(`shared_workspace`·`operator_branch`·`agent_default`)면 `workspaceStrategy`를 지운다. 이 결과 위에 이슈 담당자 어댑터 override(`assigneeAdapterOverrides.adapterConfig`, `homeMode` 키만 제외)가 얕게 덮이므로 거기에 `workspaceStrategy`가 있으면 위 결과를 대체한다. 통제가 아예 없으면(조건 불충족) config를 바꾸지 않아 agent config의 `workspaceStrategy`가 그대로 남는다. 전략 type을 읽을 때 type 누락은 mode가 `agent_default`면 `adapter_managed`, 아니면 `project_primary`. `realizeExecutionWorkspace`는 type이 `git_worktree`가 아니면 어떤 값이든(`adapter_managed`·`cloud_sandbox` 포함) `strategy:"project_primary"`, `cwd = 원본 cwd`, branch·worktree 없음으로 반환하고, 그때 `existingBranch`가 있으면 `existing_branch_requires_git_worktree`로 실패한다 | 격리 worktree는 mode가 `isolated_workspace`(통제가 있을 때)이고 type이 `git_worktree`일 때만 생긴다. `operator_branch`는 이름과 달리 worktree를 만들지 않는다. mode가 `operator_branch`가 되려면 이슈 설정이나 프로젝트 정책이 있어야 하므로 항상 "통제가 있음"이고, 그러면 전략이 지워져 공유 프로젝트 cwd를 쓰며 행의 mode 표시만 `operator_branch`가 된다. 예외는 plugin 저장소 정책이나 담당자 어댑터 override가 전략을 다시 채우는 경우뿐이다(U-01 해소, 2.1 R-04) | 코드 확인 |
| R-05 | 원본 cwd 해석(`resolveAnchorWorkspaceForRun`). 재사용 요청이고 행의 cwd가 있으면 이 해석은 anchor를 미리 받아 쓴다: 행 전략이 `git_worktree`면 R-32가 anchor를 정하고, 그 밖이면 행의 `cwd`가 그대로 anchor(`source:"task_session"`)다. 그 외에는 프로젝트 workspace 행들을 (선호 workspace, createdAt, id) 순으로 훑어 첫 번째로 쓸 수 있는 것을 고른다: 행의 `cwd`(센티넬 `REPO_ONLY_CWD_SENTINEL` 제외)가 있으면 그 경로, 없으면 `repoUrl`로 관리형 checkout을 만들어 쓴다. 디렉터리로 존재하면 `source:"project_primary"`. mode가 `agent_default`이거나 task 디렉터리 강제면 프로젝트를 쓰지 않는다. 프로젝트 workspace 행이 하나라도 있는데 쓸 수 있는 것이 없으면 `WorkspaceValidationFailure`(`configured_workspace_unavailable` 또는 `git_worktree_base_materialization_failed`)로 실패한다. 프로젝트 workspace 행이 없으면: 저장된 세션 cwd(존재하고 시스템 temp 루트가 아님) → 설정된 cwd → 이슈가 있으면 격리 task 디렉터리 → 에이전트 홈 디렉터리 순의 폴백이고 경고가 붙는다 | 프로젝트가 설정돼 있으면 조용히 다른 경로로 폴백하지 않고 실패한다 | 코드 확인 |
| R-06 | `git_worktree` 기반 준비 전 검증(`assertGitWorktreeBaseWorkspaceReady`). mode가 `isolated_workspace`/`operator_branch`이고 전략이 `git_worktree`일 때: 원본이 `agent_home`이면 `git_worktree_base_agent_home`, 폴백이면서 materialization 실패가 있으면 `git_worktree_base_materialization_failed`, 원본이 git checkout이 아니면 `git_worktree_base_not_git_checkout`, 폴백 cwd면 `git_worktree_base_fallback_not_project_workspace`로 실패한다. 이 검사는 준비 단계의 run 실패(`WorkspaceValidationFailure`)다. 이와 별개로 "실행 불가 조합"(`isUnrunnableWorktreeCombo`)은 run을 만들기 전에 두 곳에서 막는다. 조건: mode가 `isolated_workspace`/`operator_branch`이고 전략 type이 `git_worktree`이고, 이슈에 `projectId`·`projectWorkspaceId`가 없고, 재사용할 수 있는 바인딩(`reuse_existing` 선호 + 행 id, wake 쪽은 실제로 존재하고 `archived`가 아닌 행)이 없고, 이전 세션의 쓸 수 있는 workspace도 없고(wake 쪽만. 이슈 쓰기 쪽은 항상 없다고 본다), fresh 재시도가 아님. ① 이슈 생성·수정 API(`issues.ts:417` `assertExplicitPinnedWorktreeIssueRunnable`)는 이슈의 `executionWorkspaceSettings.workspaceStrategy.type`이 명시된 `git_worktree`일 때만 422 `workspace_worktree_requires_project`를 돌려준다(mode만으로는 `git_worktree`로 보지 않는다, `execution-workspace-policy.ts:69` `resolvePinnedIssueWorkspaceStrategyType`). ② wake 접수(`heartbeat/queue.ts:4490-4640`)는 격리 플래그가 켜져 있고 활성 실행 run이 없고 이슈가 `cancelled`가 아니고 `done`이면 `queuedCommentInterruptId`가 있을 때만, 프로젝트 정책 없이 이슈 설정·agent config만으로 mode와 전략을 구해(mode가 `isolated_workspace`이고 이슈·agent에 전략이 없으면 기본 `git_worktree`) 같은 조건을 검사하고, 걸리면 wake를 `skipped`(사유 `workspace_worktree_requires_project`)로 남기고 이슈에 차단 댓글과 activity `issue.workspace_preflight_blocked`를 쓴다. 이 경로는 run을 만들지 않는다. 프로젝트 정책의 `defaultMode`는 ②에 쓰이지 않으므로(정책을 `null`로 넘긴다) 정책 기본으로만 격리가 되는 이슈는 ②에 안 걸리고 위 준비 단계 검사에서 run이 실패한다 | 엉뚱한 저장소에서 worktree를 만들지 않는다 | 코드 확인 |
| R-07 | worktree 정체성. `repoRoot`는 원본 cwd의 소유 저장소 루트(linked worktree면 공통 git dir의 부모)다. `branchName`은 R-1.3대로 정한다. 같은 이슈(같은 `identifier`/title)·같은 템플릿이면 항상 같은 branch와 같은 경로가 나온다. 경로가 `worktreeParentDir` 밖으로 벗어나면 `worktree_path_escapes_parent_dir`로 실패한다. 기본 템플릿에는 agent가 들어가지 않으므로 격리 단위는 에이전트가 아니라 이슈다. 템플릿에 `{{agent.id}}`/`{{agent.name}}`을 넣으면 에이전트별로도 나뉜다 | 이슈 담당자가 바뀌어도 같은 worktree를 쓴다. 서로 다른 이슈는 서로 다른 디렉터리·branch라 파일을 덮어쓰지 않는다 | 코드 확인 |
| R-08 | 실현 시 이미 있는 worktree 재사용. 경로가 이미 있으면 `git worktree`로 등록·저장소·branch를 검증해 유효하면 재사용하고, 유효하지 않으면(예외 메시지와 함께) 실패한다. 경로가 없는데 같은 branch가 다른 경로에 등록돼 있으면 그 경로를 검증해 재사용한다. 재사용할 때 `branch_mismatch`면 branch 정합 복구(R-10)를 먼저 시도한다. 재사용한 worktree가 "시작 안 됨"(base 대비 추가 commit 없음 + 깨끗한 tree(untracked 포함))이고 base가 remote-tracking ref면 `reset --hard`로 최신 base로 당긴다. `existingBranch` 모드에서는 당기지 않는다. 재사용 후에도 provision 명령을 `created:false`로 실행한다 | 진행 중인 작업은 base 갱신으로 지워지지 않는다 | 코드 확인 |
| R-09 | 실현 시 새로 만들기. 재사용할 것이 없으면 base ref를 해석한다. 요청 ref는 `strategy.baseRef`, 없으면 프로젝트 workspace의 `repoRef`다. 해석 순서(`resolveAuthoritativeBaseRef`): 비었거나 `HEAD`면 원격 기본 branch(`detectDefaultBranch`), 못 찾으면 `HEAD`. `origin/x`처럼 remote-tracking ref가 이미 풀리면 그대로 쓰고, 안 풀리면 한 번 fetch한 뒤 다시 본다(그래도 없으면 실패). 로컬 branch 이름이면 `origin/<이름>`을 fetch해 있으면 그것을 쓰고(없으면 로컬 ref를 쓰며 "unpushed commit이 포함될 수 있다" 경고), 이미 풀리는 SHA·태그는 그대로 쓰고, 그 밖의 이름은 `origin/<이름>`을 fetch해 쓴다. 해석 실패면 worktree 생성 없이 `UnresolvedWorkspaceBaseRefError`로 중단한다(사람 소유 구성 오류). 해석되면 `git worktree add -b <branch> <path> <baseRef>`를 한다. 그 branch가 이미 있어 실패(`already exists`)하면 `git worktree add <path> <branch>`로 기존 branch를 붙이고 `branchCreatedByRuntime=false`로 둔다. 그것도 `already checked out`이면 다른 곳에 등록된 checkout을 재사용한다. 새로 만든 뒤 provision 명령을 `created:true`로 실행한다 | 한 branch는 한 worktree에만 붙는다(git 제약). 같은 이슈의 다른 run이 이미 만든 worktree를 재사용한다 | 코드 확인 |
| R-10 | `existingBranch`(정확한 branch 고정) 모드. 로컬 branch가 없으면 `existing_branch_not_found`, 경로가 이미 있는데 재사용 불가면 `existing_branch_worktree_not_reusable`, 붙이기 실패면 `existing_branch_attach_failed`로 실패하고, 다른 branch나 공유 checkout으로 폴백하지 않는다. branch는 만들거나 옮기거나 reset하지 않는다. 새 worktree여도 `branchCreatedByRuntime=false`(사람 소유). branch 정합 복구(`ensureGitWorktreeBranchCoherent`)는 기록된 branch와 현재 HEAD branch가 다를 때: 더러우면(실험 플래그 `enableWorkspaceDirtyQuarantineRepair`) 구조 branch로 격리 후 복구, 깨끗하고 기록 branch가 현재 branch의 조상이면(플래그 `enableWorkspaceBranchReconcileForward`) 현재 branch를 채택, 깨끗하면 기록 branch를 checkout, detached HEAD가 기록 branch의 후손이면 기록 branch를 그 HEAD로 옮겨 다시 붙인다. 그 외는 `WorkspaceRuntimeValidationFailure`. 복원 경로(R-15)에서는 런타임이 만든 branch에만 이 복구를 적용한다 | 사람이 만든 branch는 이름·끝점을 바꾸지 않고 불일치면 실패한다 | 코드 확인 |
| R-11 | branch 소유권. 실현 결과의 `branchCreatedByRuntime`은 `-b`로 직접 만들었을 때만 `true`이고(재사용 시에는 기록된 소유권 branch가 같을 때만 승계), 행 metadata에 `createdByRuntime`과 `gitBranchOwnershipVersion: 1`로 저장된다. 정리와 복원은 `createdByRuntime === true`이고 버전 표식이 있는 행만 "런타임 소유"로 본다. 표식 없는 옛 행의 branch는 사람 소유로 취급한다. C-05 | 정리 때 사람이 만든 branch는 삭제되지 않는다 | 코드 확인 |
| R-12 | 영속화. 준비가 끝나면: 재사용(복원) 요청이 유효하면 기존 행을 갱신(`cwd`, `repoUrl`, `baseRef`, `branchName`, `providerType`(`git_worktree` 또는 `local_fs`), `providerRef`=worktree 경로, `status:"active"`, `lastUsedAt`, metadata), 아니고 프로젝트나 이슈가 있으면 새 행을 만든다(`mode`: `isolated_workspace`→`isolated_workspace`, `operator_branch`→`operator_branch`, `agent_default`→`adapter_managed`, 그 외→`shared_workspace`; `strategyType`: `git_worktree` 또는 `project_primary`; `name`: branch 이름 ∥ 이슈 identifier ∥ `workspace-<agentId 앞 8자>`; `sourceIssueId`=이슈 id). 프로젝트도 이슈도 없으면 행을 만들지 않는다. 한 run에 shared workspace도 행이 하나 생긴다 | 격리를 쓰지 않는 공유 모드도 행이 생겨 이슈에 묶인다 | 코드 확인 |
| R-13 | 이슈 바인딩. 행을 만든 뒤(그리고 환경 실현 뒤 R-26에서 한 번 더) `bindTaskWorkspace`가 한 트랜잭션에서 이슈와 행을 `FOR NO KEY UPDATE`로 잠그고 `issues.execution_workspace_id`를 행 id로 설정한다. 바뀐 경우에만 `workspace_binding_revision`을 1 올린다. 이슈에 id가 있으면 항상 `execution_workspace_preference="reuse_existing"`과 설정의 `mode`(행 mode의 역매핑)도 쓴다. 이슈가 가리키던 프로젝트 workspace가 다르면 갱신한다. 같은 트랜잭션에서 행 metadata의 `_issuePrivacySources[이슈 id]`를 `true`로 쓴다(행 읽기 권한이 이 표식으로 이슈 privacy를 따른다, `actor-authz.md` R-49). 이번 run이 재사용 후보였던 행(`active`)이 아닌 다른 행에 저장됐으면(예: 복원 대신 새 행) 앞의 행은 바인딩 전에 `idle`로 내리고 `cleanupReason`을 비운다(`workspace-preparation.ts:1380-1393`). 네이티브 복구 run(`nativeRecoveryExecutionWorkspaceId`)과 controller 전용 run은 바인딩하지 않는다 | 첫 run 이후 이슈는 항상 "같은 행을 재사용" 선호 상태가 된다 | 코드 확인 |
| R-14 | 재사용 판정. `issue.execution_workspace_preference === "reuse_existing"`이고 `execution_workspace_id`가 있으며(`existingBranch`가 고정돼 있으면 그 행의 `branchName`이 같을 때만) 행이 존재하고 `archived`가 아니면 재사용 대상이다. `existingBranch`가 다른 branch를 고정하면 이슈의 기존 바인딩은 낡은 것으로 취급돼 재사용되지 않고 고정 branch가 새로 실현된다. C-06 | 담당 에이전트가 달라도 이슈 바인딩이 같으면 같은 행을 쓴다 | 코드 확인 |
| R-15 | 재사용 복원(`ensurePersistedExecutionWorkspaceAvailable`). 행에 cwd가 없으면 `null`. `project_primary`면 디렉터리가 있어야 하고 없으면 `null`. `git_worktree`면: 원본 checkout 경로(R-32가 정한 anchor)가 비어 있거나 디렉터리가 아니면 오류. worktree 디렉터리가 있으면 정합 복구(런타임 소유 branch만) → `validateLinkedGitWorktree`(`missing_worktree`·`not_a_git_checkout`·`git_inspection_failed`·`not_registered`·`wrong_repository_root`·`branch_mismatch`)로 검증해 실패하면 `git_worktree_not_reusable`로 실패 → base ref를 remote-tracking이면 fetch하고, 런타임 소유 branch가 "시작 안 됨"이면 R-08처럼 base로 당김 → provision 명령 재실행. 디렉터리가 없으면 `git worktree prune` 후 기록된 branch로 `git worktree add <path> <branch>`로 다시 붙이고, branch가 사라졌고 런타임 소유면 baseRef(없으면 기본 branch나 HEAD)에서 `-b`로 다시 만든다. 사람 소유 branch가 사라졌으면 복원 불가로 실패한다. 복원이 `null`이거나 예외면 새로 만들기로 폴백하지 않고 "inherited workspace reuse failed/unavailable" 오류로 run을 실패시킨다(`code`가 `workspace_validation_failed`인 오류는 `WorkspaceValidationFailure`든 `WorkspaceRuntimeValidationFailure`든 그대로 전달하고, 그 밖의 예외만 `inherited_workspace_reuse_failed` 메시지로 감싼다. 둘 다 준비 단계 오류라 `run-lifecycle.md` R-21의 `failRunSetup`이 run을 종결한다) | 재사용 요청이 있으면 조용히 새 worktree를 만들지 않고 실패한다 | 코드 확인 |
| R-16 | config freshness. 재사용 요청 시 저장된 `configFingerprint`(범주별 해시)와 이번 run의 fingerprint를 비교한다. 범주: `mode`, `projectWorkspace`, `strategy`, `repo`, `lifecycleCommands`, `runtimeServices`, `environment`, `realization`. 바뀐 범주에 `mode`·`projectWorkspace`·`strategy`·`repo`·`environment`·`realization`이 있으면 판정이 `replace`, 나머지만 바뀌면 `refresh`, 같으면 `reuse`, 저장된 지문이 없고 추정 지문과 같으면 `reuse`+스냅샷 갱신, 버전이 다르거나 저장·추정 지문이 둘 다 없으면 `replace`, 이번 run의 지문이 계산되지 않았으면(`nextMetadata` 없음) 비교 없이 `reuse`. 그러나 `replace`여도 복원 정책은 `shouldRestoreExistingWorkspace = 재사용 요청`이라 기존 행을 그대로 복원한다. `replace`일 때는 새 config 지문·스냅샷을 행에 쓰지 않고, `workspace_config_freshness` 작업 기록만 남긴다(`reused execution workspace after config freshness check`). C-07 | 이름과 달리 `replace`는 workspace를 교체하지 않는다. 설정이 바뀌어도 기존 worktree를 유지한다 | 코드 확인 |
| R-17 | 격리 task 디렉터리(`isolated-workspaces`). trust preset `low_trust_review` + 환경 `sandbox` + mode `isolated_workspace` + 프로젝트 workspace 없음 + 전략 설정이 모두 비어 있을 때 쓴다. 경로는 `<instanceRoot>/isolated-workspaces/<companyId>/<issueId>`로 회사·이슈 id가 `[a-zA-Z0-9_-]+`여야 하고 각 단계가 0700의 진짜 디렉터리(심볼릭 링크·realpath 불일치 거부)여야 한다. 행은 `mode:isolated_workspace`, `strategyType:project_primary`, `providerType:local_fs`, `repoUrl`·`branchName` 없음, metadata `source:"task_session"`으로 저장된다. 재사용 시 행이 이슈·회사·경로와 일치하지 않으면 `isolated_task_directory_binding_mismatch`로 실패한다. 담당 에이전트가 바뀌어도 같은 디렉터리다. fresh 재시도 run이 재사용 바인딩 없이 시작하면(R-03) `isolated-workspace-attempts/<companyId>/<issueId>/<runId>`에 attempt 디렉터리를 새로 만들고(이후 그 행이 이슈의 현재 task 디렉터리가 된다), 같은 run이 서버 재시작 뒤 다시 준비되면 자기가 만들어 묶은 attempt 디렉터리를 다시 쓴다. 다른 바인딩이 있는 fresh run은 같은 오류(`isolated_task_directory_binding_mismatch`)로 실패한다. 이 행은 기본 설정에서 sweep이 archive하지 않는다(R-22) | git 없는 격리는 이슈 단위 디렉터리다 | 코드 확인 |
| R-18 | 준비 잠금. `prepareHeartbeatWorkspace`는 (근원 이슈 id, 작업 이슈 id) 집합에 대해 키 `isolated_repository_source:<companyId>:<issueId>`의 `pg_advisory_xact_lock`을 정렬 순서로 잡고(블로킹) 트랜잭션 안에서 준비 본체를 실행한다. 잠금은 준비가 반환될 때 풀린다(에이전트 실행 동안 유지되지 않는다). 다른 이슈의 준비는 서로 막지 않는다. 최대 128키. 근원 이슈가 없으면 회사 단위로만 감싼다. 외부 대화/`provider_api` run은 잠금 없이 진행한다. 키가 `managed_project_source:<companyId>:<projectId>`인 프로젝트 잠금도 있으나 try-only다(이미 다른 곳이 쥐면 `workspace_source_busy`) | 같은 이슈의 준비는 직렬화되고 다른 이슈는 병렬이다. 실행 중 상호 배제는 잠금이 아니라 R-19·R-20이 한다 | 코드 확인 |
| R-19 | 격리 방식 요약(학습용). `isolated_workspace`+`git_worktree`에서는 이슈 하나가 worktree 하나(경로·branch는 이슈에서 파생)를 쓰고, git 레벨 잠금은 git 자체 lock 외에 두지 않는다(`realizeExecutionWorkspace` 경로에 프로세스 잠금 없음, 같은 저장소의 서로 다른 branch worktree 생성은 병렬 가능). 정리 중에만 index·HEAD·branch ref 파일 lock을 `wx`로 직접 잡는다(R-23). 이슈 간에는 worktree 분리가, 같은 이슈 안에서는 이슈 실행 잠금(12행)이 쓰기를 막는다고 읽히나 후자는 확인하지 않았다(U-04) | 에이전트별 worktree는 없다. 이슈별 worktree다 | 추론 |
| R-20 | 공유 workspace 동시성(`shared_workspace`, run이 프로젝트 workspace를 가진 이슈일 때). 다른 이슈의 `running` run이 같은 `projectWorkspaceId`를 쥐고 있고(마지막 출력·시작·생성 시각이 1시간 이내이거나 소유 fence가 살아 있음 — stale 기준 `WORKSPACE_BUSY_HOLDER_STALE_AFTER_MS`=1h) 그 이슈 설정 mode가 격리 mode가 아니면 holder다(격리 선택이 켜져 있을 때만 격리 이슈를 제외). 환경이 `local`/`ssh`면 정책이 `serialize`여도 미루지 않고 그대로 병행 실행하며 task markdown에 "shared workspace is concurrently held by run … coordinate via commits" 문장을 덧붙인다. 환경이 local/ssh가 아니거나 Kubernetes 강제면: `allow`면 `shared_realization_unsupported`로 실패, 그 외엔 `WorkspaceBusyDeferral`로 run을 미루고 holder가 끝나면 다시 깨운다. 재사용 중인 공유 행(예: 부모 run이 살아 있는 자식 이슈)에 대해서도 같은 환경 조건에서 같은 holder 검사를 하고, 1시간 넘게 조용한 holder는 free로 보지 않고 `shared_realization_unsupported`로 실패한다 | 로컬 공유 workspace에서는 에이전트 둘이 같은 디렉터리를 동시에 쓸 수 있다. 서버는 쓰기 충돌을 막지 않고 알림만 준다 | 코드 확인 |
| R-21 | 하위 저장소 worktree. 프로젝트에 anchor와 다른 저장소의 workspace가 더 있으면 task cwd 아래 `.paperclip` 관리 디렉터리에 저장소별 checkout을 만든다. 공유 관리 base checkout이 검증되면 그 base에서 `git worktree add`로 task별 linked worktree를 만든다. branch는 `paperclip/<canonical cwd sha256 앞 12자>/<branch>`이고 그 branch가 이미 checked out이면 `…/r<n>/<branch>`로 올린다. base별 직렬화는 프로세스 안의 promise 체인(`withNestedRepositoryBaseLock`)이고 프로세스 간 잠금은 없다. 활성 목록에서 빠진 checkout은 `.paperclip-runtime/detached-repositories/<uuid>`로 옮겨 보존한다. 정리 때는 push되지 않은 commit이 없고 checked out이 아닌 branch ref만 삭제한다 | 같은 base 저장소를 쓰는 task들이 branch 이름 충돌 없이 worktree를 나눈다 | 코드 확인 |
| R-22 | 종료 이슈 정리 sweep(`sweepTerminalWorkspaces`). 후보는 `sourceIssueId`가 있고 `active`/`idle`/`in_review`(closedAt 없음)인 행이다. archive 조건(모두): 근원 이슈와 그 하위 트리가 모두 `done`/`cancelled`, 트리 중 가장 늦은 종료 시각 + cooldown(기본 1일)이 지났음, 이 행에 연결된 이슈의 `queued`/`running` run이 없음, reopen 대기 표식이 없음, 작업 tree가 깨끗(tracked 변경·untracked 없음)이고 delivery 상태가 `merged_via_pr` 또는 `merged_by_ancestry`. 더럽거나(`local_data`) 머지되지 않았으면(`unmerged`) 유지한다(사람이 만든 변경은 보존). 조건을 만족하면 행을 `archived`로 쓰고 `closedAt`, `cleanupEligibleAt`, `cleanupReason="issue_terminal"`을 기록하며, 쓰는 문장에서 조건을 다시 확인해 reopen과의 경합을 막는다. cooldown 0이면 같은 sweep에서 한다. delivery 판정 내부(PR/ancestry 증명)는 범위 밖이다 | 종료 후 최소 cooldown 동안, 그리고 머지되고 깨끗하다는 증거가 있을 때만 worktree가 사라진다 | 코드 확인 |
| R-23 | 정리 실행(`cleanupExecutionWorkspaceArtifacts`, terminal sweep에서는 `forceWorktreeRemoval:false`). git worktree면 `git worktree remove`(terminal은 `--force` 없음)를 하고, 행이 런타임 소유 branch(R-11)면 그 branch를 삭제한다. terminal sweep에서는 정리 직전 HEAD를 검증하고 index·HEAD·branch ref lock 파일을 `wx`로 잡아 HEAD가 바뀌면 실패하게 한 뒤, 삭제는 검증한 tip에서만 `branch -d`한다. `local_fs`는 `createdByRuntime`이고 프로젝트 workspace를 포함하지 않을 때만 디렉터리를 지운다(task 디렉터리·사람 소유 경로는 보존하며 "정리 완료"로 본다). 하위 저장소 worktree도 함께 해제한다(R-21). 정리가 끝났는데 경고가 있으면 `cleanupReason`에 덧붙이고, 디렉터리가 남았으면 `status:"cleanup_failed"`. `shared_workspace` 행이 정리되면 그 행을 가리키던 이슈의 `execution_workspace_id`를 `null`로 지운다. sweep은 한 번에 50행이고 중복 실행은 건너뛴다 | 사람이 만든 branch와 로컬 디렉터리는 지워지지 않는다 | 코드 확인 |
| R-24 | 준비 중 실패. worktree를 이번 run이 새로 만들었는데(`created`) 행 저장에서 예외가 나면 만든 artifact를 정리하려 시도하고(실패는 로그만) 예외를 다시 던진다. 재사용으로 이미 있던 worktree는 지우지 않는다 | 반쯤 만들어진 worktree를 남기지 않으려 한다 | 코드 확인 |
| R-25 | reopen. 이슈가 아직 닫힌(`archived`/`cleanup_failed`) 행에 바인딩돼 있고 `cleanupReason`이 `issue_terminal`로 시작하는 등 조건이 맞으면, 다음 run의 환경 선택 단계에서 `reopenClosedIsolatedExecutionWorkspaceForIssue`로 reopen한다. 대상은 `mode=isolated_workspace` 행(또는 task 디렉터리 보존 표식 행)뿐이다. `ensurePersistedExecutionWorkspaceAvailable`로 worktree를 다시 만들고(R-15) 성공하면 `active`, `closedAt`/`cleanupReason`/`cleanupEligibleAt` 초기화, 생명주기 generation 증가, reopen 대기 표식(5분 grace)을 쓴다. 실패하면 행은 닫힌 채 `cleanupReason=reopen_failed`, `cleanupEligibleAt=null`로 두고 run은 오류로 끝난다. 정리 sweep은 reopen 대기 표식이 있는 행을 건너뛴다 | 종료된 이슈가 다시 열려도 같은 branch·worktree가 복원된다 | 코드 확인 |
| R-26 | 환경 lease 경계. 영속화 뒤 `envOrchestrator.acquireForRun`을 `(companyId, 선택 환경, adapterType, issueId, heartbeatRunId, agentId, persistedExecutionWorkspace)`로 호출한다(실행 allowlist로 환경이 거부되면 run을 실패시킨다). 이어 `realizeForRun`이 돌려준 `persistedExecutionWorkspace`(샌드박스는 이 단계에서 바뀔 수 있음)를 이슈에 다시 바인딩한다. 반환값: `executionWorkspace`(cwd·branch·warnings·created), `persistedExecutionWorkspace`, lease, `projectRepositoryPaths` 등. 행 id는 `context.executionWorkspaceId`와 `heartbeat_runs.context_snapshot`에 기록된다 | lease 내부는 14행 소관이다 | 코드 확인 |

- 불변식: 같은 이슈에 대해 기본 설정(branchTemplate 기본값)에서는 branch·worktree 경로가 이슈 identifier/title로만 정해진다(R-07). 런타임이 만들지 않은 branch는 정리 단계에서 삭제되지 않는다(R-11, R-23). 재사용 요청이 있으면 실패 시 조용히 새 workspace로 대체하지 않는다(R-15).
- 미결정: 아래 표.

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-04 | `operator_branch` mode의 의도와 실제 동작. 통제가 있으면 전략이 지워져 원본 cwd를 쓰는데, 검증(R-06)과 영속화는 `operator_branch`+`git_worktree`를 전제로 한다 | 구현자가 operator_branch를 worktree로 구현할지 공유 cwd로 구현할지 추측해야 함 | 이슈 설정이 없는 agent config에 `workspaceStrategy`가 직접 있는 경로(통제 없음)와 `buildExecutionWorkspaceAdapterConfig` 호출 결과를 테스트 사례로 확인 |
| U-02 | R-15 | 재사용 시 원본 anchor를 정하는 `resolveReusedGitWorkspaceAnchor`(`heartbeat/workspaces.ts:3381`)의 규칙 | git_worktree 재사용 시 `base.baseCwd`가 어디서 오는지 | 해당 함수와 호출 조건을 읽는다 |
| U-03 | 1.2 | fresh 재시도 격리 attempt(`materializeFreshWorkspaceSeed`, `fresh_isolated_workspace`), 원격 workspace, plugin provider, native 복구 분기의 규칙 | 이 스펙은 해당 run에서 일어나는 일을 설명하지 못함 | `fresh-workspace-seed.ts`, `remote-workspaces.ts`, `plugin-workspaces.ts`, `native-runtime/*` 별도 행으로 분리해 읽는다 |
| U-04 | R-19 | 같은 이슈에 에이전트 둘의 run이 동시에 `running`이 될 수 없게 하는 곳과 그 보장 범위 | "이슈별 worktree가 안전한가"의 마지막 퍼즐. 같은 worktree에 동시 쓰기가 가능한지 | `run-lifecycle.md`의 이슈 실행 잠금(`executionRunId`/`checkoutRunId`)을 확인 |
| U-05 | R-22 | git이 아닌 `project_primary` 공유 행과 기본 branch 위의 공유 행이 정리 sweep을 통과해 `archived`가 되는지(delivery 상태가 `unknown`이면 "unmerged"로 보류되는 것으로 읽힘) | 정리 대상 범위 | `listDeliveryPullRequestReferences`, `git?.isMergedIntoBase` 계산(`inspectWorkspace`)을 비git 행으로 추적 |

- 확인 한계: 코드를 읽고 쓴 것이며 서버·git을 실행하지 않았다. 환경 lease(14행)·원격/플러그인 workspace·fresh 재시도는 읽지 않았다(U-03). 테스트는 열지 않았다.

### 1.5 필수 코드 참조 [필수]
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `server/src/services/workspace-source-lock.ts:79-122` `withWorkspaceSourceLocks` | 키 형식, 정렬, 128 상한, try-only와 blocking, 이미 쥔 scope 재사용 | R-18 |
| C-02 | `server/src/services/execution-workspace-policy.ts:381-405` `resolveExecutionWorkspaceMode` | mode 우선순위 | R-01 |
| C-03 | `server/src/services/workspace-runtime.ts:792-826` `renderWorkspaceTemplate`, `sanitizeBranchName` | 템플릿 변수와 branch 이름 정리 | R-07 |
| C-04 | `server/src/services/execution-workspace-policy.ts:440-487` `buildExecutionWorkspaceAdapterConfig` | 전략 유지·삭제 규칙과 기본 `git_worktree` | R-04 |
| C-05 | `server/src/services/execution-workspace-branch-ownership.ts:1-14` | branch 소유권 표식과 판정 | R-11 |
| C-06 | `server/src/services/heartbeat/workspaces.ts:2247-2281` `resolveExecutionWorkspaceReuseRequestForIssue` | 재사용 요청 판정 | R-14 |
| C-07 | `server/src/services/heartbeat/workspaces.ts:2435-2443`, `3032-3165` | replace 범주 집합, freshness 판정 표 | R-16 |
| C-08 | `server/src/config.ts:303-316` | cooldown 환경변수 파싱과 기본 1일 | R-22 |
| C-09 | `server/src/services/workspace-runtime.ts:3474-3501` `realizeExecutionWorkspace`(비git 분기) | 비 `git_worktree` 전략은 원본 cwd 그대로 | R-04 |
| C-10 | `server/src/services/workspace-runtime.ts:3503-3553, 3700-3746, 3808-3901` `realizeExecutionWorkspace`(git 분기) | branch·경로 결정, 재사용 분기, 새로 만들기 순서 | R-07~R-10 |
| C-11 | `server/src/services/execution-workspace-policy.ts:366-379`, `431-438` | 저장 mode → 이슈 설정 mode 역매핑, 동시성 우선순위 | R-13, R-20 |
| C-12 | `server/src/services/heartbeat/environment-selection.ts:391-470` | 공유 workspace holder 검사와 defer/실패/병행 분기 | R-20 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출(테스트 미열람). 실제 git·DB 실행으로 검증하지 않았다.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01, R-02 | 실험 플래그 `enableIsolatedWorkspaces=false`, 프로젝트 정책 `defaultMode:isolated_workspace` | 요청 mode는 `shared_workspace`, cwd는 프로젝트 workspace 경로 |
| T-02 | R-04, R-07, R-09 | 플래그 켬, 프로젝트 `defaultMode:isolated_workspace`, 이슈 `PAP-12` "Fix login", 기본 템플릿 | branch `PAP-12-fix-login`, worktree `<repoRoot>/.paperclip/worktrees/PAP-12-fix-login`, 행 `mode:isolated_workspace`, `strategyType:git_worktree`, `providerRef`=그 경로, metadata `createdByRuntime:true`, 이슈 `execution_workspace_id`=행 id, `preference:reuse_existing` |
| T-03 | R-07, R-14 | T-02 이후 같은 이슈를 다른 에이전트에게 재할당해 새 run | 같은 worktree·같은 행 재사용, 새 행 없음 |
| T-04 | R-07 | 이슈 `PAP-13`에 대해 동시에 준비 | `PAP-12`와 다른 branch·디렉터리, 서로 독립. 서로 다른 이슈 준비는 advisory lock을 공유하지 않음 |
| T-05 | R-15 | T-02의 worktree 디렉터리를 수동 삭제한 뒤 새 run | `git worktree prune` 후 `git worktree add <path> PAP-12-fix-login`으로 복원, 행 `active` 유지 |
| T-06 | R-15 | 위에서 branch까지 삭제됐고 행이 런타임 소유 | baseRef에서 `-b`로 재생성. 사람 소유 branch였다면 "operator-owned branch no longer exists" 오류로 run 실패 |
| T-07 | R-10 | `existingBranch:"feat/x"`인데 로컬 branch `feat/x` 없음 | `existing_branch_not_found`로 실패, 새 branch 안 만듦 |
| T-08 | R-09 | 기본 branch `PAP-12-fix-login`이 이미 존재(워크트리 없음) | 기존 branch를 붙여 worktree 생성, `branchCreatedByRuntime=false`, 이후 정리에서 branch 삭제 안 함 |
| T-09 | R-20 | 공유 workspace, 로컬 환경, 다른 이슈의 run이 같은 `projectWorkspaceId`로 30분 전 출력 | 새 run은 미루지 않고 시작, task markdown에 concurrently held 문장이 붙음 |
| T-10 | R-20 | 같은 조건이나 환경이 sandbox이고 정책이 `auto` | `WorkspaceBusyDeferral`로 run 미룸. 정책이 `allow`면 `shared_realization_unsupported`로 실패 |
| T-11 | R-22 | 근원 이슈 `done`이고 하위 모두 종료, 종료 0.5일 경과, 기본 cooldown 1일 | 정리 보류(`skippedCooldown`). 1일 경과 + 깨끗 + 머지됨이면 worktree 제거, branch(런타임 소유) 삭제, 행 `archived`/`issue_terminal` |
| T-12 | R-22, R-23 | 종료 이슈 worktree에 미커밋 파일이 있음 | 유지, 행 `active` 그대로(`skippedUndelivered`) |
| T-13 | R-25 | T-11 이후 이슈를 reopen해 새 run 시작 | 같은 branch·경로로 worktree 재생성, 행 `active`로 복귀. 실패 시 행은 `archived` 유지, `cleanupEligibleAt=null` |
| T-14 | R-16 | 재사용 요청, 저장 지문이 있고 `strategy` 범주가 바뀜 | 판정 `replace`이나 기존 행·worktree를 그대로 복원하고 새 지문은 쓰지 않음 |
| T-15 | R-06 | mode `isolated_workspace`+`git_worktree`인데 프로젝트·바인딩 없는 이슈 | worktree를 만들지 않고 `git_worktree_base_agent_home` 등으로 실패 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]
| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`, 실행 기록 링크) | 확인 방법·한계 |
|---|---|---|
| R-01 | C-02. 호출: `server/src/services/heartbeat.ts:2830-2835` | 직접 읽음. |
| R-02 | `execution-workspace-policy.ts:164-170, 200-210`, `heartbeat.ts:2486-2490, 2667-2696`, `server/src/services/instance-settings.ts:252-254, 313-319`(기본값 false) | 직접 읽음. 이슈 설정 무시는 `heartbeat.ts:2688-2696`. |
| R-03 | `heartbeat.ts:2836-2859` | 직접 읽음. |
| R-04 | C-04, C-09, `execution-workspace-policy.ts:55-67`, `workspace-runtime.ts:3474-3501` | "type이 git_worktree가 아니면 모두 project_primary"는 `realizeExecutionWorkspace` 한 함수 읽기로 확인. 호출처 전수(예: plugin 경로 우회)는 `workspace-preparation.ts:926-933`에서 plugin·remote·controller 분기가 이 함수를 건너뜀을 확인. |
| R-05 | `heartbeat/workspaces.ts:3469-3735` `resolveAnchorWorkspaceForRun` (전체 읽음), `workspace-preparation.ts:482-521` | plugin·remote 분기(3547-3558)는 읽었으나 규칙화하지 않음(U-03). |
| R-06 | `heartbeat/workspaces.ts:929-1055`, `execution-workspace-policy.ts:13-20, 87-110`, 호출 `workspace-preparation.ts:769-779` | 직접 읽음. 실행 불가 조합이 어디서 차단되는지(`isUnrunnableWorktreeCombo` 호출처)는 읽지 않음. |
| R-07 | C-03, C-10(`workspace-runtime.ts:3503-3553`), `workspace-runtime.ts:2767-2779` `resolveGitOwnerRepoRoot` | "agent가 템플릿에 없으면 이슈 단위"는 기본값(`{{issue.identifier}}-{{slug}}`) 읽기로 확인. 호출처가 agent 이름을 별도로 섞지 않는지는 `workspace-preparation.ts:1004-1034`에서 `agent`를 그대로 넘기는 것만 확인. |
| R-08 | C-10(`3576-3746`), `workspace-runtime.ts:2654-2712` `refreshUnstartedWorktreeToBase` | 직접 읽음. `validateReusableWorktree` 내부 `validateLinkedGitWorktree`는 이유 코드만 확인(`2998-3030`, `2905-2992`). |
| R-09 | C-10(`3808-3901`) | 직접 읽음. |
| R-10 | `workspace-runtime.ts:3505-3526, 3708-3720, 3748-3806`(existingBranch), `2183-2490` `ensureGitWorktreeBranchCoherent` | 정합 복구는 분기 구조만 읽었고 `inspectGitWorktreeBranchIncoherence`의 판정 세부는 읽지 않음. |
| R-11 | C-05, `workspace-runtime.ts:3646-3649, 3824, 3864`, `heartbeat/workspaces.ts:209-267` `mergeExecutionWorkspaceMetadataForPersistence`, `workspace-preparation.ts:1131-1154` | 직접 읽음. |
| R-12 | `workspace-preparation.ts:1247-1310` | 직접 읽음. 스키마 `packages/db/src/schema/execution_workspaces.ts:1-68`. |
| R-13 | `workspace-preparation.ts:1085-1130`, `execution-workspaces.ts:1827-1846` `bindTaskWorkspace`, C-11 | `|| Boolean(issueId)`로 `shouldSwitchIssueToExistingWorkspace`가 이슈가 있으면 항상 참인 것은 `workspace-preparation.ts:1094-1098`. |
| R-14 | C-06, `environment-selection.ts:135-196` | 직접 읽음. |
| R-15 | `workspace-runtime.ts:3915-4281` `ensurePersistedExecutionWorkspaceAvailable`, `heartbeat/workspaces.ts:2332-2411` `provisionExecutionWorkspaceForFreshnessDecision`, `workspace-preparation.ts:933-1036` | 직접 읽음. git cache 복원(`savedGitWorkspaceRestoration`, restore point)은 R-ID에서 제외(U-03). |
| R-16 | C-07, `heartbeat/workspaces.ts:2283-2300, 2591-2632` | 직접 읽음. `shouldRestoreExistingWorkspace = requestedShouldReuseExisting`(2290 부근)로 replace여도 복원됨을 확인. 이름(`replace`)과 동작이 다르다. |
| R-17 | `isolated-task-directory.ts:1-83`, `workspace-preparation.ts:406-462` | 직접 읽음. 사용 조건 `shouldUseIsolatedTaskDirectory` 호출처는 읽지 않음. |
| R-18 | C-01, `workspace-preparation.ts:184-206` | 직접 읽음. "잠금이 준비 구간에서만 유지된다"는 `action`이 `prepareHeartbeatWorkspaceLocked`임을 확인한 추론이 아닌 읽기(트랜잭션 콜백 종료 시 xact lock 해제는 PostgreSQL 의미). 실제 에이전트 실행 시점 이후 잠금이 없다는 점은 `prepareHeartbeatWorkspace` 호출처(`heartbeat.ts:2946` 부근)를 열지 않았다. |
| R-19 | `workspace-runtime.ts:3455-3902`(프로세스 잠금 부재), `4283-4333`(정리 lock) | 부재 주장. 검색: `grep -n "lock\|Lock" server/src/services/workspace-runtime.ts`를 `realizeExecutionWorkspace` 구간(3455-3902)에서 직접 읽어 확인했다. 놓칠 수 있는 곳: `runGit` 내부 공정성 키(`runExpensiveGitStatus` fairnessKeys)는 동시성 제한일 수 있으나 상호 배제는 아님. 학습 요약이라 추론. |
| R-20 | C-12, `heartbeat/retries.ts:1528-1590` `findSharedWorkspaceHolder`, `1593-1630` `findExecutionWorkspaceHolder`, `modules/run-dispatch/domain/wake-context.ts:49`, `heartbeat/retries.ts:233-237, 262-270` | 직접 읽음. "local/ssh는 `serialize`여도 안 미룸"은 `shouldSerialize` 식(`environment-selection.ts:451-457`)과 주석(`:429-432`)으로 확인. |
| R-21 | `nested-repository-worktrees.ts:65-70, 83-86, 134-150, 164-230, 292-330`, `heartbeat/workspaces.ts:503-596` | 직접 읽음. 프로세스 간 잠금 부재는 `withNestedRepositoryBaseLock` 구현(Map+Promise)으로 확인. 다른 호출처(`git-workspace-contents.ts`, `isolated-repository-rehome.ts`)의 사용은 읽지 않음. |
| R-22 | `execution-workspaces.ts:1922-1925, 2163-2230, 3639-3700, 3985-4090, 4160-4262, 4343-4410`, `429-439`, C-08 | 직접 읽음. delivery 증명 내부·plugin 분기·compaction·git cache 만료는 제외. cooldown 앵커는 `assessDelivery`의 `cooldownAnchor`. |
| R-23 | `workspace-runtime.ts:4283-4333, 4383-4590`, `execution-workspaces.ts:2780-2822` | 직접 읽음. `forceWorktreeRemoval:false`와 `runCleanupCommands:false`는 terminal sweep 호출부(`execution-workspaces.ts:~2800`)에서 확인. |
| R-24 | `workspace-preparation.ts:1311-1363` | 직접 읽음. |
| R-25 | `environment-selection.ts:138-169`, `execution-workspaces.ts:204-207, 4980-5080`, 상수 `:174` | reopen의 원격·plugin 분기와 `rehomeExpiredIsolatedRestoration`은 읽지 않음. |
| R-26 | `workspace-preparation.ts:1468-1614, 1443-1452, 1694-1714`, 경계 시그니처 `server/src/services/environment-run-orchestrator.ts:305` | 호출 경계만 확인. lease 내부는 14행. |
| T-01~T-15 | 구현에서 도출 | 사례는 위 R-ID의 코드 경로를 따라 도출했고 실행하지 않았다. T-08은 `workspace-runtime.ts:3841-3875`, T-12는 `execution-workspaces.ts:4216-4230`. |

### 2.2 코드 읽는 순서 [선택]
1. `heartbeat.ts:2667-2860`(mode·policy·issueRef 조립) → `heartbeat/environment-selection.ts:135-470`(재사용 판정, reopen, 공유 holder).
2. `heartbeat/workspace-preparation.ts:184-1715`: 진입 잠금 → 원본 cwd(`resolveWorkspace` 콜백 351-533) → 재사용 복원/새 실현(922-1036) → 행 저장(1247-1310) → 바인딩(1085-1130, 1395, 1614) → lease(1468-1614). 이 함수의 대부분은 remote·plugin·native·fresh 분기라 위 R-ID 경로(local, 비-controller)만 따라가면 된다.
3. `workspace-runtime.ts:3455-3902`(실현) → `3915-4281`(복원) → `4383-4590`(정리).
4. 정리·reopen: `execution-workspaces.ts:3639-4500`(sweep, archive), `4980-5080`(reopen).

### 2.3 비교·재사용 출처 [선택]
없음.

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검(2026-11-20). 미결정 5건이 남아 draft 유지
- 대조한 R-ID: R-02 일치(`heartbeat.ts:2484-2490`, `instance-settings.ts:252-254, 313-319`, 두 플래그 기본 false·기본 격리는 둘 다 필요)
- 대조하지 않은 R-ID: 그 외 전부
- 재구현: 미수행

## 적용 메모 [선택]
| 관련 R-ID | 원본과 다르게 할 점 | 이유 | 바뀌는 인터페이스·흐름·사례 |
|---|---|---|---|
| R-16 | 없음 (참고) 원본의 `replace` 판정은 복원을 막지 않는다. 재구현 시 이름대로 "교체"를 기대하면 안 된다 | 원본 동작을 그대로 따른다 | 해당 없음 |
