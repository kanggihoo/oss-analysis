---
sha: "46dde54f521b4a21ee2c1ce2540cbed0a962b7a6"
created: 2026-11-20
updated: 2026-11-20
sources:
  - server/src/middleware/auth.ts
  - server/src/types/express.d.ts
  - server/src/routes/authz.ts
  - server/src/services/access.ts
  - server/src/services/authorization.ts
  - server/src/services/authorization-read-scope.ts
  - server/src/services/company-member-roles.ts
  - server/src/services/board-auth.ts
  - server/src/agent-auth-jwt.ts
  - server/src/agent-run-cancellation.ts
  - server/src/middleware/cloud-control.ts
  - server/src/middleware/board-mutation-guard.ts
  - server/src/middleware/local-agent-process-boundary.ts
  - server/src/middleware/agent-run-authentication.ts
  - server/src/middleware/cloud-warm-standby.ts
  - server/src/routes/issues.ts
  - server/src/lib/agent-permissions.ts
  - server/src/services/owner-chat-instruction-authority.ts
  - server/src/services/connection-management-policy.ts
  - server/src/middleware/error-handler.ts
  - server/src/services/run-identity.ts
  - server/src/services/trust-preset-resolver.ts
  - server/src/services/human-directed-work.ts
  - server/src/services/responsible-user-denial-run-outcomes.ts
  - server/src/services/public-mcp/capabilities.ts
  - packages/shared/src/trust-policy.ts
  - packages/shared/src/validators/trust-policy.ts
  - server/src/services/public-mcp/oauth.ts
  - server/src/app.ts
  - packages/shared/src/validators/agent.ts
  - packages/shared/src/constants.ts
depends: []
status: ready
---

# Actor·권한 검사 (공유 계약 C2)

> 요청의 인증 수단(session, board API key, agent API key, run JWT 등)을 `req.actor`(board / agent / none)로 바꾸고, route의 `assert*` 함수와 서비스의 `authorizationService.decide`가 그 actor의 회사·이슈·동작 접근을 허용하거나 거부한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

1. `actorMiddleware`(`app.ts:660`에서 `boardMutationGuard`·`api` router보다 앞에 mount)가 `req.actor`를 정한다. 그보다 앞에 mount된 라우터(`/api/liveness`·`/api/ready`, cloud warm standby, customer-success, muse transport, public MCP ingress, workload identity, runtime connection intent, native run MCP, runner attachment 다운로드, voice webhook)는 이 middleware를 거치지 않고 각자 인증한다(warm standby만 `req.actor = none`을 직접 대입, `cloud-warm-standby.ts:14,22`). 기본값은 local_trusted면 암묵 board(`local-board`), 그 외엔 `none`이다. (R-01)
2. `Authorization: Bearer`가 없으면 cloud tenant 헤더 → better-auth session 순으로 board actor를 만들고, 둘 다 없으면 기본값을 유지한다. (R-04, R-05)
3. Bearer가 있으면 이 순서로 판정한다: run JWT 서명 검증 → (JWT가 아니면) board API key 조회 → (JWT가 아니면) agent API key 조회 → JWT면 agent actor. 어디에도 해당하지 않으면 401. (R-07~R-10)
4. route handler가 `assertCompanyAccess(req, companyId)`·`assertBoard`·`assertInstanceAdmin` 등으로 "이 종류의 actor가 이 회사·이 route에 들어올 수 있는가"를 거친다. 리소스를 id로 먼저 조회하는 route는 `hasCompanyAccess`/`getAccessibleResource`로 "없음"과 "다른 회사"를 같은 404로 만든다. (R-20~R-28)
5. 동작 단위 권한(이슈 읽기·댓글·수정·할당, 에이전트 설정, 시크릿 등)은 `accessService.decide`(= `authorizationService.decide`)가 판정한다: ① actor 종류별 기본 판정(`decideBase`) → ② 에이전트의 "책임 사용자(responsible user)" 교집합 → ③ 외부 authorizing user 교집합 → ④ 에이전트 간 상호작용 정책 → ⑤ 프로젝트·이슈 프라이버시. 하나라도 거부면 거부다. (R-30~R-46)
6. 목록 조회는 `issueReadSqlCondition`이 만든 SQL 조건으로 읽을 수 없는 이슈를 쿼리에서 뺀다. (R-47)

### 1.2 범위·통합 지점

- 제공: actor 판정 규칙, actor 종류별 접근 범위("에이전트 vs board"), route용 assert 함수, 서비스용 decide 함수와 이슈·프로젝트 읽기 SQL 조건.
- 제외(경계만 적는다):
  - **17행 `capabilities/agent-identity.md`**: agent API key·run JWT의 발급·저장·폐기, `agent-permission-grants`·`agent-interaction-permissions` route. 여기서는 키·JWT를 "읽어서 actor로 바꾸는 규칙"과, 이미 저장된 grant·정책을 "읽어서 판정에 쓰는 규칙"만 쓴다. `agentInteractionDenial`의 내부 규칙, `principal_permission_grants`를 쓰는 쪽(`setPrincipalGrants` 등 `accessService`의 멤버·grant 변경 메서드)은 쓰지 않는다.
  - 사람 로그인 화면·초대·가입, board API key의 challenge 발급 흐름(`boardAuthService`의 발급 부분).
  - 이슈 privacy 쓰기 경로(access grant 부여, break-glass 읽기 기록 `recordIssueBreakGlassRead`)는 3행 이슈 스펙 몫이다. 여기서는 읽기 판정에 들어가는 규칙과 break-glass가 거부를 되돌리는 조건(R-27)만 쓴다.
  - Cloud 전용 경로(`cloud_tenant` 헤더 동기화, `cloud_control` assertion 검증)는 actor 모양과 판정 차이만 쓰고 동기화·서명 검증 세부는 쓰지 않는다(배포 단위가 별도).
  - Muse native tool 검증(R-10 (d), `authorizing_user_id` claim 재검증: `muse-runner-broker`·`parseNativeExecutionInput`). native runner 영역(feature map 범위 밖)이고, 이 검증이 실패하면 403 `Muse native tool authority is unavailable`이라는 결과만 R-10에 둔다. 이 claim이 없는 일반 JWT·key 경로는 영향이 없다.
  - public MCP의 grant 발급·consent·tool 목록(`public-mcp/*`). `mcp_oauth` actor가 route에 붙는 지점은 R-13에 쓴다.
- 외부 의존: DB 테이블(`agents`, `agent_api_keys`, `board_api_keys`, `company_memberships`, `principal_permission_grants`, `instance_user_roles`, `heartbeat_runs`, `issues`, `projects`, `issue_access_grants`, `project_access_members`), `verifyLocalAgentJwt`(서명·만료 검증), better-auth `resolveSession`, 환경변수(`PAPERCLIP_ISSUE_PRIVACY_MODE`, `PAPERCLIP_RESPONSIBLE_USER_AUTHZ_MODE/SHADOW`, `PAPERCLIP_RESPONSIBLE_USER_AUTHZ_CACHE_TTL_MS`, `PAPERCLIP_CLOUD_TENANT_SERVER_TOKEN`).
- 소유 상태·부작용: 인증 중에 `agent_api_keys.last_used_at`, board key `last_used_at` 갱신, `activity_log`에 감사 행(`auth.agent_jwt_run_header_mismatch`, `auth.agent_key_missing_responsible_user`) 기록. 판정 함수 자체는 DB를 읽기만 한다. 다만 run JWT 인증 중 대기 identity context가 있으면 `resolveRequestRunIdentity`→`captureRunIdentity`→`acceptSteeredIdentity`가 `run_identity_contexts`를 `accepted`로 바꾸고 run의 활성 context를 바꾼다(R-10 (e)). 오류 응답 처리 중에는 `heartbeat_runs.error_code`를 갱신한다(R-53). 그 외 상태는 소유하지 않는다.

### 1.3 인터페이스와 데이터 의미

**`req.actor`** (C-01 원문). `actorMiddleware` 뒤(`app.ts:660` 이후)의 요청은 항상 값을 가진다. 그 앞에 mount된 라우터(1.1 단계 1)는 값이 없을 수 있다.

| 필드 | 누가 채우나 | 의미 |
|---|---|---|
| `type` | 전부 | `"board"`(사람) \| `"agent"` \| `"none"`(미인증). |
| `source` | 전부 | `local_implicit`, `session`, `board_key`, `agent_key`, `agent_jwt`, `mcp_oauth`, `cloud_tenant`, `cloud_control`, `none`. |
| `userId`, `userName`, `userEmail` | board | 사람 id(local_trusted는 `"local-board"`). |
| `companyIds`, `memberships[{companyId, membershipRole, status}]` | board | 이 사람의 **active** 회사 멤버십. `assertCompanyAccess`가 쓴다. |
| `isInstanceAdmin` | board | 인스턴스 관리자 여부(session·board key는 `instance_user_roles` 조회 결과). |
| `sessionId` / `keyId` | session board / board key·agent key | 인증 수단 식별자. |
| `agentId`, `companyId` | agent | 에이전트는 **회사 하나**에 묶인다(`companyId` 단수). |
| `keyScope` | agent | `{kind:"standard"}` \| `task_bridge`(project/parent issue 경계 필수, 허용 assignee 목록) \| `skill_test`(issueId 하나). 알 수 없는 값은 `standard`로 정규화된다. |
| `runId` | agent(JWT는 claim, key는 헤더 `X-Paperclip-Run-Id`), board(헤더) | 요청이 속한 heartbeat run. |
| `onBehalfOfUserId`, `onBehalfOfMemberships` | agent | 에이전트가 "누구를 대신하는가"(책임 사용자)와 그 active 멤버십. 판정 교집합에 쓴다. |
| `authorizingUserId` | agent JWT | 내부 native tool용 서명 claim. 있으면 교집합이 하나 더 붙는다. |
| `identityContextId` | agent JWT | run의 활성 identity context id(없으면 `null`). 이 context가 있으면 `onBehalfOfUserId`를 정한다(R-10 (e)). |
| `canManageExperimentalSettings` | cloud tenant board | cloud stack role이 admin이면 true. |

**route 헬퍼** (`routes/authz.ts`, 모두 throw 방식이며 HTTP 오류는 `HttpError`):

| 함수 | 통과 조건 | 실패 |
|---|---|---|
| `assertAuthenticated(req)` | `type !== "none"` | 401 |
| `assertBoard(req, controlPage?)` | `type === "board"` | 403 `Board access required`. agent면 코드 `board_access_required`와 "사람에게 넘겨라" remediation 문구를 붙인다. |
| `assertBoardOrgAccess(req)` | board이고 (local_implicit 또는 instance admin 또는 `companyIds`가 비어있지 않음) | board가 아니면 `assertBoard`의 403, 조건 미달이면 403 `Company membership or instance admin access required` |
| `assertBoardOrAgent(req)` | agent 또는 `assertBoardOrgAccess` 통과 | board 조건 미달은 위 403, `none`은 403 `Board or agent access required` |
| `assertInstanceAdmin(req)` | board이고 (local_implicit 또는 `isInstanceAdmin`) | 403 |
| `assertCompanyAccess(req, companyId)` | R-24, R-25 | 401/403 |
| `hasCompanyAccess(req, companyId)` | boolean. 쓰기 규칙은 보지 않는다 | — |
| `getAccessibleResource(req, res, resource, msg, body?)` | 있고 `hasCompanyAccess`면 `assertCompanyAccess` 후 반환 | 없음·다른 회사 모두 같은 404 본문, `null` 반환 |
| `getActorInfo(req)` | 활동 로그용 `{actorType: "agent"|"user", actorId, agentId, runId, agentApiKeyId, actorSource}`. user일 때는 `sessionId`(`req.actor.sessionId ?? null`)도 포함 | none이면 401 |

**오류 응답** (R-53): 위 함수가 던지는 `HttpError`는 `errorHandler`가 `{error: message, code?, remediation?, details?}` JSON과 해당 status로 바꾼다.

**서비스 판정** (`authorizationService(db).decide({actor, action, resource, scope?})`, `accessService`가 `decide`·`decideReads`·`hasPermission`·`canUser`·`isInstanceAdmin`·`getMembership`으로 감싸서 노출한다):

- `action`: `PermissionKey`(아래 C-05의 권한 키 목록 + `tasks:assign` 등) 또는 가상 action `issue:read|comment|mutate`, `project:read`, `project:write_workspace`, `agent:read|wake`, `agent_config:read|update`, `agent_instructions:update`, `skill_config:update`, `company_scope:read`, `decision_queue:*`, `decision_triage:manage`, `runtime:manage`, `runtime:confirm_owner_stop`, `secrets:read|propose`, `attention:route`, connection management action.
- `resource`: `company` / `agent`(`agentId?`) / `project`(`projectId?`) / `issue`(`issueId?`, `projectId?`, `parentIssueId?`, `assigneeAgentId?`, `assigneeUserId?`, `originKind?`, `originId?`, `status?`) / connection_management 중 하나, 항상 `companyId` 포함. 새 자식 이슈 생성처럼 `issueId`가 없는 판정은 `parentIssueId`로 대상을 표현한다.
- `decide`의 두 번째 인자 `options?: {interactionPolicy: "defer_to_mutation"}`이면 에이전트 상호작용 정책 단계(R-30 ④)를 건너뛴다(호출자가 변경 단계에서 따로 검사하는 경우).
- 결과: `{allowed, action, reason, explanation, code?, grant?, interactionDenial?, inboxPolicyMode?}`. `inboxPolicyMode`는 `inbox:manage` 판정에서 `open`/`allowlist`/`disabled` 정책 값 또는 `grant_override`. `code`는 `RESPONSIBLE_USER_UNAUTHORIZED`·`RESPONSIBLE_USER_UNAVAILABLE`·`agent_interaction_denied`. `reason`은 `allow_*` 17종, inbox 전용 `inbox_target_user_unresolved`·`inbox_management_disabled`·`inbox_agent_not_allowed`(R-42), `deny_*` 계열(`deny_unauthenticated`, `deny_company_boundary`, `deny_missing_membership`, `deny_missing_grant`, `deny_no_grant`, `deny_missing_consent`, `deny_scope`, `deny_policy_restricted`, `deny_low_trust_boundary`, `deny_agent_interaction`, `deny_issue_private`, `deny_project_private`, `deny_unsupported_action`)이다(`authorization.ts:137-188`). route는 거부 시 보통 `forbidden(decision.explanation, authorizationDeniedDetails(decision))`로 403을 만든다.
- 이슈 읽기 필터: `issueReadSqlCondition(db, actor)` → drizzle `SQL` 조건. 프로젝트용 `projectReadSqlCondition`, 승인용 `approvalReadSqlCondition`, 실행 workspace용 `executionWorkspaceReadSqlCondition`이 같은 조건을 재사용한다.

### 1.4 행동 규칙과 남은 질문

**A. actor 판정 (`actorMiddleware`)**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 모든 요청의 시작 | `deploymentMode === "local_trusted"`면 `{type:board, userId:"local-board", isInstanceAdmin:true, source:"local_implicit"}`, 아니면 `{type:none, source:none}`로 시작한다. 이후 단계가 덮어쓴다. local_trusted에서도 유효한 Bearer가 오면 그 판정이 암묵 board를 덮어쓴다. | 코드 확인 |
| R-02 | `POST /api/routine-triggers/public/<24 hex>/fire` | 무조건 `none`. Bearer·session을 해석하지 않는다(routine ingress가 자체 인증). | 코드 확인 |
| R-03 | Bearer가 있고 경로가 `/mcp/gateways/gw_<32 hex>`(public MCP gateway) | Bearer를 해석하지 않고 기본 actor를 유지한 채 `X-Paperclip-Run-Id`만 `runId`에 복사한다. 이 우회는 그 경로 하나에만 적용된다. | 코드 확인 |
| R-04 | Bearer 없음 | ① `authenticated` 모드이고 `resolveSession`이 주어졌으면 cloud tenant 헤더 actor(R-12)를 먼저 시도 → 있으면 그것. ② 없으면 session 조회(예외는 로그만 남기고 무시) → R-05. ③ 어느 쪽도 아니면 기본 actor 유지. ④ 이때 actor가 `local_implicit`이면 `localBoundary.grantsImplicitBoard(socket)`이 거짓일 때(소켓 없음 또는 연결한 로컬 프로세스가 에이전트 run으로 분류됨) `none`으로 내린다. 분류는 C-14: `findPeerPids`가 소켓 소유자를 pid / `null`(소유자 없음) / `{candidates}`(linux에서 `/proc/<pid>/fd`를 못 읽은 같은 사용자 프로세스 pid 목록) / `unsupported`로 돌려준다. `unsupported`(플랫폼이 linux·darwin이 아님, 조회 명령 실패, darwin `netstat -anv -p tcp` 출력 헤더에 `process:pid`가 없어 그 소켓을 못 읽음)는 `unsupported` 분류(= 암묵 board 허용, 경고 1회). 소켓 주소·포트 누락, 소유자 `null`, 분류 중 예외는 `agent_run`(= 거부). 단일 pid는 서버 자신·조상이면 `operator`, 아니면 조상 체인을 읽어 체인을 못 읽었거나(`null`) `chainBelongsToAgentRun`이면 `agent_run`, 아니면 `operator`. `{candidates}`는 후보가 있고 전원이 `operator`이며 각 체인 길이가 2 이상일 때만 `operator`, 아니면 `agent_run`. `chainBelongsToAgentRun`: 체인 항목 중 실행 파일 basename이 `paperclip-runnerd`인 항목은 체인 index가 0보다 클 때만 true(그 항목의 환경변수는 보지 않음), 그 외 항목은 `PAPERCLIP_RUN_ID`·`PAPERCLIP_AGENT_ID`·`PAPERCLIP_AGENT_KEY_ID`·`PAPERCLIP_RUNNER_INSTANCE_ID` 중 비어 있지 않고 서버 자신의 값과 다른 것이 있으면 true. ⑤ 헤더 `X-Paperclip-Run-Id`가 있으면 `runId`에 넣는다. | 코드 확인 |
| R-05 | 유효한 session(`user.id`와 `session.id` 모두 있음) | `{type:board, source:"session", userId, sessionId, companyIds·memberships = 이 사용자의 active 멤버십, isInstanceAdmin = instance_user_roles에 instance_admin 행 존재}`. 멤버십·관리자 여부는 매 요청 DB에서 읽는다. | 코드 확인 |
| R-06 | `Bearer` 뒤 토큰이 비어 있음 | 401 `Empty bearer token…`. | 코드 확인 |
| R-07 | Bearer 토큰 판정 순서 | ① `verifyLocalAgentJwt(token)` 성공이면 JWT 경로. ② JWT가 아니면 `boardApiKeys`(해시 일치·미폐기·미만료)에서 찾고, 사용자(`authUsers`)가 있으면 board 경로(R-08). 사용자가 없으면 다음으로 **넘어간다**. ③ JWT가 아니면 `agentApiKeys`(해시 일치·미폐기) 조회 → agent key 경로(R-09). ④ 셋 다 아니면 401. 만료된 JWT는 메시지만 `Expired agent token…`으로 구분하고 나머지는 `Agent token did not verify…`. | 코드 확인 |
| R-08 | board API key | `{type:board, source:"board_key", userId:key.userId, keyId, companyIds·memberships·isInstanceAdmin = resolveBoardAccess(userId)의 현재 값}`. 키 `lastUsedAt`을 갱신한다(프로세스 메모리에서 같은 키 60초 debounce, 갱신 실패는 전파). `runId`는 헤더. | 코드 확인 |
| R-09 | agent API key (`source:"agent_key"`) | (a) 키 `lastUsedAt`을 **검증보다 먼저** 갱신한다. (b) 에이전트 행이 없거나 `agent.companyId !== key.companyId` → 401. (c) `lifecycleHolds`에 `"setup"` 포함, `status === "terminated"`, `status === "pending_approval"` 각각 401(메시지 다름). `paused` 등 다른 상태는 인증을 통과한다. (d) 키에 `responsibleUserId`가 없으면 `activity_log`에 `auth.agent_key_missing_responsible_user`를 남기고 403 `RESPONSIBLE_USER_UNAVAILABLE`. (e) 통과하면 `{type:agent, agentId, companyId, keyId, keyScope = normalize(key.scopeConfig), onBehalfOfUserId = key.responsibleUserId, onBehalfOfMemberships = 그 사용자의 이 회사 active 멤버십(authUsers에 존재해야 함), runId = 헤더 값}`. | 코드 확인 |
| R-10 | run JWT (`source:"agent_jwt"`) | (a) 에이전트 상태 검사는 R-09 (b)(c)와 같고, 추가로 `agent.companyId !== claims.company_id`도 401. 순서는 (a)→(b)→(c)→(e)→(d)→(f)다. (b) 헤더 `X-Paperclip-Run-Id`(앞뒤 공백 제거 후)가 있고 claim의 `run_id`와 다르면 `auth.agent_jwt_run_header_mismatch` 감사 후 422 `agent_jwt_run_id_mismatch`. (c) 그 run이 "쓰기 회수됨"(`status==="cancelled"`, fresh continuation에 대체됨, 취소 요청 state `requested`)이고 메서드가 GET/HEAD/OPTIONS가 아니면 403(`agent_run_superseded` / `conversation_turn_cancelled` / `agent_run_cancelled`). 읽기는 통과한다. (c)와 (d)의 403은 `res.status(403).json(...)`으로 직접 응답한다: (c) 본문 `{error, code}`, (d) `{error:"Muse native tool authority is unavailable"}`. `errorHandler`를 거치지 않으므로 R-53의 run `errorCode` 기록도 없다. (d) `authorizing_user_id` claim이 있으면 run이 `running`·native 모드이고 binding이 일치하는지 매 요청 재검증, 실패 시 403(검증 내부는 1.2 제외). (e)는 (c) 다음, (d) 앞에서 실행된다. (e) run 행은 `(run_id, company_id, agent_id)`가 모두 맞는 `heartbeat_runs` 한 행이고 없으면 `identityRun`이 비어 있다. 행이 있으면 `resolveRequestRunIdentity`가 `(activeIdentityContextId, responsibleUserId)`를 다시 정한다: ① run 행에 활성 context(`activeIdentityContextId`)가 없거나 `status !== running`이면 행에 저장된 두 값 그대로(대기 context가 있어도 보지 않는다). ② 활성 context가 있고 `running`이며 대기(`pending`) context도 있으면 `captureRunIdentity`(트랜잭션, 같은 run 행 `no key update` 잠금): run이 `running`이 아니면 403 `Credential acquisition requires this agent's active run`, 그 context의 steering 수신 확인(`steering_acknowledgement` 이벤트)이 없으면 409 `Message acceptance is being reconciled; retry credential acquisition`, 있으면 그 context를 `accepted`로 바꾸고 run의 활성 context로 삼아 그 `responsibleUserId`를 쓴다. ③ 활성 context가 있고 `running`이며 대기 context가 없으면 활성 context의 `responsibleUserId`. run의 issue/task id(`nativeIssueId ?? issueId ?? contextSnapshot.issueId ?? taskId`)가 uuid 모양이 아니면 403 `Run task identity is invalid`: ③은 `resolveRequestRunIdentity`가 직접(`assertRunTaskIdentity`), ②는 `captureRunIdentity` 안의 `lockIdentityTask`가 같은 함수로 검사한다. 그 위에서 `onBehalfOfUserId`: 결과 `activeIdentityContextId`가 있으면 그 `responsibleUserId`(null일 수 있고 이때 claim으로 되돌아가지 않는다), 없으면 claim `responsible_user_id`(키가 있을 때), 키도 없고 `run_id`가 uuid 모양이면 run 행의 `responsibleUserId`, 아니면 `null`. (f) 결과 `{type:agent, source:"agent_jwt", agentId:sub, companyId:claim, keyId:undefined, keyScope = normalize(claim.key_scope), runId:claim.run_id, onBehalfOfUserId, onBehalfOfMemberships, authorizingUserId?, identityContextId}`. **JWT는 responsible user가 없어도 거부되지 않는다**(키와 다름). | 코드 확인 |
| R-11 | 유효한 Cloud control assertion 헤더 (`actorMiddleware` 다음 middleware) | 그 요청의 actor를 `{type:board, userId:"paperclip-cloud", isInstanceAdmin:true, source:"cloud_control"}`로 **교체**한다. 허용된 endpoint·method 조합이 아니면 400, 검증 실패면 401. `companyIds`가 없어서 `assertCompanyAccess`는 통과하지 못한다(R-25). | 코드 확인(교체·응답), 추론(assertCompanyAccess 결과는 R-25 코드의 귀결) |
| R-12 | Cloud tenant 헤더(`PAPERCLIP_CLOUD_TENANT_SERVER_TOKEN` 설정 + 일치하는 `x-paperclip-cloud-tenant-token`) | `{type:board, source:"cloud_tenant"}`. `companyIds`는 stack 전용 회사 + 사용자 자신의 active 멤버십 합집합. `isInstanceAdmin`은 DB가 아니라 "stack owner이면서 owner-admin 플래그가 켜진 경우"에만 true이고, 오래된 `instance_user_roles`(instance_admin) 행은 그 사용자의 active 멤버십 조회 결과가 비어 있거나 stale 표시 행이 있거나 조회가 실패했을 때만 삭제한다(`auth.ts:683-694`; 요청마다 무조건 삭제가 아니다). 필수 헤더(`x-paperclip-cloud-user-id`·`-user-email`·`-stack-id`) 누락은 `HttpError`가 아닌 일반 `Error`를 던진다(`errorHandler`의 일반 오류 경로로 가며 500으로 응답된다는 연결은 추론). 동기화·역할 매핑 세부는 쓰지 않는다. | 코드 확인(결과 모양), 미확인(동기화 세부, 범위 밖) |
| R-13 | `mcp_oauth` actor | `actorMiddleware`가 만들지 않는다. `public-mcp/oauth.ts:actorForGrant`가 grant에서 만든다: 개인 grant(`purpose === "personal"`) → board(`companyIds:[grant.companyId]` 하나, `memberships:[그 active 멤버십]`이라 viewer면 R-25의 쓰기 검사가 막고, `isInstanceAdmin:false`), agent grant(`purpose === "agent"`이고 scope에 `paperclip:agent`) → `{type:agent, source:"mcp_oauth", agentId, companyId}`(키·`onBehalfOf*`·`keyScope` 없음이라 R-24 사용자 검사와 R-44 교집합이 적용되지 않고 에이전트 권한만 쓴다. 단 connection management action은 책임 사용자가 없으면 R-44에서 거부된다), `agentId`가 없는 agent grant → `{type:"none", source:"mcp_oauth", companyId}`(Muse 연결이면 `invalid_grant`). `invalid_grant`는 grant 폐기, `grant.resource` 불일치, 사용자·active 멤버십·회사 없음 또는 회사 archived, 개인/agent purpose 불일치, agent grant의 멤버가 viewer, 에이전트가 없거나 terminated·pending_approval일 때다(`oauth.ts:127-155`). access token 만료는 `authenticateToken`이 token 행의 `expiresAt`과 `kind==="access"`로 판정한다(`oauth.ts:410-413`). 이 actor는 `authenticateToken`(MCP access token의 해시로 grant를 찾아 `actorForGrant` 호출, 실패하면 401 `invalid_token`)이 `principal.actor`로 돌려주고, `createMcpApiDispatch`가 요청마다 새 Express app에 `req.actor = principal.actor`를 미리 대입한 뒤 `/api` router를 in-process(light-my-request)로 호출한다. 그래서 `actorMiddleware`·`boardMutationGuard`는 이 경로에서 실행되지 않고, route의 `assert*`·`decide`만 이 actor에 적용된다. upstream 오류 본문은 `code` 등 4개 키만 남기고 버린다. | 코드 확인 |
| R-14 | board 쓰기 요청(안전 메서드 제외)이 session 출신 | `boardMutationGuard`가 trusted origin(Origin/Referer 허용 목록)이 아니면 403 `Board mutation requires trusted browser origin`. `local_implicit`·`board_key`·`mcp_oauth`·`cloud_tenant`·`cloud_control` source와 agent·none actor는 검사하지 않는다. trusted origin = 요청의 `Origin`(없으면 `Referer`)에서 뽑은 `scheme://host`가 허용 집합에 있는 것. 허용 집합은 C-15: `http://localhost:3100`·`http://127.0.0.1:3100`, 요청 Host(직접 peer가 `trust proxy`로 신뢰될 때만 `X-Forwarded-Host` 첫 값을 Host 대신 사용)의 `http://`·`https://` 두 형태, 설정돼 있으면 `PAPERCLIP_PUBLIC_URL`의 origin. 값은 소문자로 비교한다. `Origin`이 있어도 허용 집합에 없으면(`"null"` 포함, 파싱 실패 시 무시) `Referer`를 이어 검사하고, 둘 다 불허면 거부한다. 거부는 `res.status(403).json({error})`로 직접 응답한다(`errorHandler`를 거치지 않음). | 코드 확인 |

**B. route 단 검사 (`routes/authz.ts`)**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-20 | `assertAuthenticated` / `assertBoardOrAgent` | `none`은 `assertAuthenticated`에서 401, `assertBoardOrAgent`에서는 403 `Board or agent access required`. | 코드 확인 |
| R-21 | `assertBoard`를 agent가 호출 | 403 `Board access required` + `code:"board_access_required"` + "이 거부는 최종이며 다른 경로를 찾지 말고 사람에게 요청하라"는 `remediation`. 링크는 호출자가 넘긴 `controlPage`, 없으면 거부된 경로(`/api` 접두 제거)를 먼저 plugin(`/plugins…`)·environment 패턴에, 이어 `BOARD_CONTROL_PAGES`(C-04) 순서대로 맞춘 첫 페이지다: company secrets, budgets, costs, 연결 설정(`prompt-injection-prevention`·`decision-model`), members(`members`·`invites`·`join-requests`), tool gateways, approval, project access settings, agent 프로필과 탭(keys·permissions·budgets·identity·runtime), company settings, Experimental settings(숨김 설정이 아닐 때만). 페이지를 못 찾으면 링크 없이 "route를 찾지 말라"는 일반 문구를 쓰고, plugin·environment 경로는 관리 범위 안내 문장이 붙는다. agent가 아닌 actor(`none` 포함)는 remediation 없는 403. | 코드 확인 |
| R-22 | `assertInstanceAdmin` | board가 아니면 R-21, board이나 `source !== local_implicit`이고 `isInstanceAdmin`이 거짓이면 403 `Instance admin access required`. | 코드 확인 |
| R-23 | `assertBoardOrgAccess` | board가 아니면 R-21, board이고 (local_implicit 또는 instance admin 또는 `companyIds.length > 0`)가 아니면 403 `Company membership or instance admin access required`. cloud_control actor는 `isInstanceAdmin:true`라 통과한다. | 코드 확인 |
| R-24 | `assertCompanyAccess`, actor가 **agent** | ① `none`이면 401. ② `actor.companyId !== companyId` → 403 `Agent key cannot access another company`. ③ `onBehalfOfUserId`가 있으면: 그 사용자의 이 회사 active 멤버십이 `onBehalfOfMemberships`에 없으면 `RESPONSIBLE_USER_UNAVAILABLE` 403, 안전 메서드가 아닌데 멤버십 role이 `viewer`면 `RESPONSIBLE_USER_UNAUTHORIZED` 403. 두 거부는 `PAPERCLIP_RESPONSIBLE_USER_AUTHZ_MODE=shadow`(또는 `…_SHADOW` = 1/true/yes)면 경고 로그만 남기고 통과한다. `onBehalfOfUserId`가 없으면(JWT에서 가능, `mcp_oauth` agent actor는 항상 없음) 사용자 검사 없음. | 코드 확인 |
| R-25 | `assertCompanyAccess`, actor가 **board** | `local_implicit`이면 모든 회사 통과. 그 외: `companyIds`에 없으면 403 `User does not have access to this company`(instance admin도 마찬가지: 회사 멤버가 아니면 blanket 접근 없음). 안전 메서드가 아니고 instance admin이 아니며 `memberships`가 배열이면: 해당 회사 멤버십이 없거나 `status !== "active"`면 403 `User does not have active company access`, role이 `viewer`면 403 `Viewer access is read-only`. 읽기(GET/HEAD/OPTIONS)는 `companyIds` 포함만 본다. | 코드 확인 |
| R-26 | `hasCompanyAccess` | `none`은 false, agent는 `companyId` 일치, `local_implicit` board는 true, 그 외 board는 `companyIds` 포함. instance admin도 비멤버 회사는 false(R-25와 같은 의미를 유지하도록 주석으로 명시). 쓰기 멤버십 검사(viewer 등)는 하지 않는다. | 코드 확인 |
| R-27 | `getAccessibleResource` / 이슈 조회 404 | 리소스가 없거나 `hasCompanyAccess`가 거짓이면 동일 404와 `null`. 접근 가능하면 `assertCompanyAccess`(쓰기 규칙 포함)를 거쳐 리소스를 반환한다. `issueNotFoundBody(req)`는 actor가 agent일 때만 `{error:"Issue not found", code:"issue_not_visible", remediation}`(삭제됨·비공개·다른 회사 모두 같은 응답이니 다른 경로로 찾지 말라는 문구)이고 그 외 actor는 `{error:"Issue not found"}`다. 이 본문을 쓰는 곳은 `routes/issues.ts` 4곳이다(`:5398`, `:8493`, `:8496`, `:9756`): `GET /issues/:ref/chat-bootstrap`(`:8490-8498`)과 `GET /issues/:id`(`:9748-9759`)의 조회 404, 그리고 `assertIssueReadAllowed`가 `finalForAgents:true`로 불린 이 두 route(`:8498`, `:9759`)의 거부 404(`:5398`). `assertIssueReadAllowed`는 `issue:read` 판정이 거부면 404를 쓰되 `finalForAgents`가 아니면 agent에게도 `{error:"Issue not found"}`만 준다(그 외 모든 호출처). break-glass 예외: `allowBreakGlass:true`(`GET /issues/:id` 하나)이고 쿼리 `breakGlass=true`이며 거부 reason이 `deny_issue_private`이고 actor가 board의 해당 회사 active `owner`/`admin` 멤버(`canUseIssueBreakGlass`)이면 거부를 되돌려 허용하고 읽기를 기록한다(기록 방식은 3행 몫). | 코드 확인 |
| R-28 | `getActorInfo` / `buildActorSecretContext` | agent → `actorType:"agent"`, `actorSource`는 `agent_jwt` 또는 그 외 전부 `agent_key`. board → `actorType:"user"`, `actorId = userId ?? "board"`, `sessionId = actor.sessionId ?? null`, source는 local_implicit·board_key·cloud_tenant·mcp_oauth 외엔 모두 `session`으로 접힌다(`cloud_control`도 `session`). 시크릿 컨텍스트의 `responsibleUserId`는 서버가 `req.actor.userId ?? onBehalfOfUserId ?? null`로만 정하고 요청 body로 못 바꾼다. | 코드 확인 |

**C. 서비스 판정 (`decide`)**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-30 | `decide` 파이프라인 | 순서: `decideBase` → `applyResponsibleUserIntersection` → `applyAuthorizingUserIntersection` → (허용이고 상호작용 주체 agent가 있고 `options.interactionPolicy !== "defer_to_mutation"`이면) `agentInteractionDenial` → (`project:read`·resource `project`+`projectId`가 허용이면) 프로젝트 privacy → (`issue:read`·resource `issue`+`issueId`가 허용이면) 이슈 privacy. 앞 단계가 거부면 뒤 단계는 건너뛴다. 상호작용 주체는 `currentPluginInteractionOrigin()?.agentId ?? (actor가 agent면 actor.agentId)`다(plugin이 agent 이름으로 시작한 요청은 board actor여도 대상). 상호작용 정책은 action이 assign(`tasks:assign` on issue) / comment / edit(`issue:mutate`·`project:write_workspace` on issue) / configure(`agent_config:update`·`agent_instructions:update`)일 때만 적용되고 거부 시 `deny_agent_interaction`. 정책 내용은 17행 몫. | 코드 확인 |
| R-31 | actor가 `none` | `deny_unauthenticated`. `attention:route`·`runtime:confirm_owner_stop`은 board가 아니면 `deny_unsupported_action`. | 코드 확인 |
| R-32 | board 기본 판정 순서 | ① `local_implicit` → `allow_local_board`(모든 action). ② `ignoreInstanceAdmin`이 아니고 `source !== mcp_oauth`이며 (`actor.isInstanceAdmin` 또는 (`cloud_tenant`가 아니고 DB `instance_user_roles` 조회가 참)) → `allow_instance_admin`. ③ `attention:route`·`runtime:confirm_owner_stop`은 회사 owner/admin 멤버십이면 `allow_role_default`, 아니면 `deny_missing_grant`(여기서 끝난다). ④ `cloud_tenant` + active 멤버십이면 읽기류 action은 허용, `issue:comment/mutate`·`decision_*:manage`는 `viewer`가 아니면 허용(`allow_company_member`). ⑤ `userId`가 없으면 `deny_unauthenticated`. 이후 R-33. **instance admin은 `decide` 단에서 회사 멤버십을 보지 않고 전 action 허용**이다(route의 `assertCompanyAccess`가 따로 회사 경계를 건다). | 코드 확인 |
| R-33 | board, 위 ①~⑤에서 안 끝난 경우 | `tasks:assign`·`project:write_workspace`(후자는 issue resource에 `projectId`가 있어야 하고 없으면 `deny_unsupported_action`): ① 이슈 resource의 `assigneeAgentId`가 있으면 그 에이전트가 같은 회사·비-terminated·비-pending이어야 하고, 없고 `assigneeUserId`가 있으면 그 사용자의 active 멤버십이 있어야 하며, 어긋나면 `deny_company_boundary`. ② 할당 정책 분류(C-19, R-54)가 `blocked`·`unknown`이면 즉시 `deny_policy_restricted`. `none`·`restricted`는 통과. ③ 분류가 `none`이고 active non-viewer 멤버면 `allow_simple_company_member`. ④ 그 외(restricted, viewer, 비멤버)는 `tasks:assign` grant, 없으면 `tasks:assign_scope` grant 검사(비멤버면 즉시 `deny_missing_membership`). 허용이면 그 결과, 아니고 분류가 `restricted`면 `deny_policy_restricted`, 아니면 grant 거부 결과. `issue:comment/mutate`: 이슈 resource 필드(`issueId`·`status`·`assigneeAgentId`·`assigneeUserId`)가 모두 주어져야 하고 active non-viewer 멤버면 허용(viewer는 `deny_missing_grant`, 비멤버는 `deny_missing_membership`). `agent:read`·`company_scope:read`·`issue:read`·`project:read`·`decision_queue:read`: active 멤버(viewer 포함)면 허용. `agent:wake`·`runtime:manage`·`secrets:read`·`decision_*:manage`는 non-viewer만. `secrets:propose`는 viewer도 허용. `agent_config:read`는 `agents:read`/`agents:configure`/`agents:suggest-changes` 중 하나. `agent_config:update`·`agent_instructions:update`는 `agents:configure`(직접) 또는 `agents:suggest-changes`(+`scope.consentedChange`)로 `allow_direct_change`/`allow_consented_change`, suggest만 있고 동의가 없으면 `deny_missing_consent`. `skill_config:update`는 `skills:create`/`skills:suggest-changes`로 같은 방식. 나머지 permission key는 `decidePrincipalGrant`(R-43). | 코드 확인 |
| R-34 | agent 기본 판정의 진입 검사 | 순서대로: `agentId` 없으면 `deny_unauthenticated`; `actor.companyId !== resource.companyId` → `deny_company_boundary`; DB에서 에이전트를 읽어 없거나 회사가 다르면 `deny_company_boundary`. | 코드 확인 |
| R-35 | agent `keyScope` 제한 | `skill_test`: 회사·peer·프로젝트·runtime·secret·`tasks:assign` action은 `deny_scope`, `issue:read/comment/mutate`는 `issueId === scope.issueId`인 이슈만 `allow_explicit_grant`, 그 외 action 전부 거부. `task_bridge`(키 id 필요): 회사·peer·프로젝트·runtime·secret 계열 거부, `project:write_workspace`도 거부, `tasks:assign`은 issue resource여야 하고 (a) 이슈 `projectId`가 scope `projectId(s)`에 있거나, (b) `parentIssueId`가 scope `parentIssueId(s)` 중 하나이거나 그 후손이거나, (c) 부모 이슈의 `projectId`가 scope 프로젝트에 있을 때만 경계 안이며(C-22), 경계 밖이면 거부, `assigneeUserId`가 있으면 거부, `assigneeAgentId`가 있고 자기 자신도 `allowedAssigneeAgentIds`에도 없으면 거부, 그 외(assignee가 없거나 자기 자신·허용 목록)는 `allow_explicit_grant`. `issue:*`는 현재 assignee가 자기이거나 `origin_kind==="task_bridge"`·`origin_id===keyId`인 이슈만 허용, 나머지 action은 거부. connection management는 두 scope 모두 거부. scope 결정이 허용이면 `decideBase`가 그 결과를 즉시 반환하므로 R-36 low-trust 단계, R-37~R-41의 판정, `decideVisibleIssueWrite`를 거치지 않는다. 이후 `decide`의 R-44~R-46 교집합과 R-30 상호작용·privacy 단계는 계속 적용된다. scope 결정이 `null`인 action은 없다(skill_test·task_bridge 모두 모든 action을 허용 또는 거부로 끝낸다). | 코드 확인 |
| R-36 | agent trust preset | `resolveCoreTrustPreset`이 에이전트·프로젝트·이슈·run의 `authorizationPolicy`를 합쳐 `standard` / `low_trust_review`(경계 필수) / `denied`를 낸다. `denied`면 모든 action이 `deny_policy_restricted`(explanation은 resolver detail). `standard`면 low-trust 단계(`decideLowTrustAccess`)는 건너뛴다. `low_trust_review`면 action별로(`authorization.ts:1359-1514`, C-16): `agent_instructions:update`는 별도 분기로 대상이 자기 자신이고 `hasOwnerChatInstructionAuthority`(C-24: `runId`·`onBehalfOfUserId`가 있고, run이 그 에이전트가 담당하는 conversation 이슈의 run이며 활성 identity context가 `accepted`로 그 사용자 책임이고, 그 사용자가 Agent Chat으로 보낸 최신 메시지에 대응하는 `issue.comment` wakeup 요청(`conversation-comment:<messageId>` 멱등 키, 취소·skipped 제외)이 이 run 또는 서버가 연결한 재시도 사슬에 있을 때만 true)면 일반 판정(R-40)으로 계속하고 아니면 `deny_low_trust_boundary`. `agents:create`·`company_scope:read`·`decision_queue:read|manage`·`decision_triage:manage`·`agent_config:read|update`·`skill_config:update`·`inbox:manage`·`runtime:manage`·`secrets:read|propose`·connection management는 무조건 `deny_low_trust_boundary`. `agent:read`·`agent:wake`는 agent resource여야 하고 대상이 자기이거나 `allowedAgentIds`에 있어야 한다. `project:read`는 프로젝트가 `projectIds`에 있거나 `rootIssueId` 이슈의 프로젝트일 때만. `issue:read|comment|mutate`는 issue resource여야 하고 ① `humanDirectedIssueId`와 같은 이슈면 허용, ② `issue:comment`가 직속 부모 보고 대상이면 멘션 grant가 있을 때만 `allow_issue_mention_grant`, 아니면 `deny_low_trust_boundary`, ③ 경계 안 이슈면 허용, ④ `issue:mutate`가 아니고 멘션 grant가 있으면 허용, ⑤ 그 외 거부. `tasks:assign`·`project:write_workspace`는 대상 이슈가 경계 안(새 자식은 `parentIssueId`가 `rootIssueId` 자신 또는 후손이고, 자식의 프로젝트가 있으면 경계 안 프로젝트여야 함)이어야 하고, `assigneeUserId`가 있으면 거부, assignee 에이전트가 자기도 `allowedAgentIds`도 아니면 거부. 그 밖의 action은 판정하지 않는다(`null`). 허용 결과는 `agent:read|wake`·`company_scope:read`·`decision_queue:read`·`issue:comment|read`·`project:read`·`runtime:manage`·`secrets:read|propose`일 때만 즉시 반환한다(`authorization.ts:2416-2431`). `issue:mutate`·`tasks:assign`·`project:write_workspace`의 low-trust 허용은 반환하지 않고 이후 agent 단계(R-38·R-39)로 계속하며, visible-write 단계는 standard에만 있으므로 low-trust 에이전트가 다른 에이전트 담당 이슈를 `issue:mutate`하면 마지막 `deny_missing_grant`(`No agent permission mapping`)에 닿는다(자기 담당·담당 에이전트 없는 이슈는 R-38 (a)(b)로 허용). 정책 해석은 C-16(코드가 글보다 정확): 입력 5곳(agent `permissions`, project·workspace source project `executionWorkspacePolicy`, issue·run `executionPolicy`; `decide`는 workspace source project를 넣지 않는다)에서 각각 정책 최상위의 `trustPreset`·`reviewPreset`, `authorizationPolicy`(스키마로 파싱)의 `trustPreset`·`reviewPreset`·`trustBoundary`를 스키마(C-17)로 파싱하고 하나라도 실패하면 `denied`, 한 곳이라도 `low_trust_review` 프리셋이거나 `trustBoundary`가 있으면(`impliesLowTrust`) 전체가 low-trust, 소스의 `companyId`나 `trustBoundary.companyId`가 요청 회사와 다르면 `denied`(`cross_company_boundary`). low-trust인데 경계가 없거나 project·rootIssue·issueIds 중 아무 범위도 없으면 `denied`. 경계 병합은 목록 필드를 교집합(한쪽이 없으면 다른 쪽), `rootIssueId`는 서로 다르면 `denied`, 먼저 있는 값 유지. 이슈가 경계 안인지는 id가 root·issueIds이거나 projectId가 projectIds에 있을 때, 또는 `rootIssueId`의 후손(부모 사슬 최대 12단계)일 때다. 인간이 정확한 이슈를 지시했는지(`humanDirectedIssueId`)는 `withHumanDirectedWork`(C-18)가 run이 `running`이고 현재 assignee가 그 에이전트인 이슈에 대해, 사용자가 직접 한 `issue.*` 출처 wakeup 요청(취소·skipped 제외, 외부 chat 수신 제외)이나 conversation 이슈로 확인될 때만 정한다. | 코드 확인 |
| R-37 | agent 읽기 | 같은 회사이면 `agent:read`·`company_scope:read`·`decision_queue:read`·`issue:read`·`project:read`·`runtime:manage`·`secrets:read`·`secrets:propose`를 `allow_company_agent`로 허용한다(R-35·R-36 거부가 먼저 적용되고, 이후 R-46·R-48의 privacy가 `issue:read`·`project:read`를 다시 거를 수 있음. R-36 low-trust가 허용한 읽기 action도 여기서 끝나지 않고 즉시 반환된다). `decision_queue:manage`·`decision_triage:manage`는 상태가 terminated·pending_approval이 아니어야 허용. `agent:wake`는 자기 자신일 때만 `allow_self`(그 외는 grant 경로로 떨어져 `deny_missing_grant`일 수 있음). | 코드 확인 |
| R-38 | agent 이슈 쓰기 (`issue:comment`, `issue:mutate`), standard trust | 먼저 `decideVisibleIssueWrite`: 대상 이슈(`issueId`가 없고 `parentIssueId`만 있으면 그 부모 이슈를 읽어 회사가 다르면 `deny_company_boundary`, 둘 다 없으면 `company_scope:read`)에 대해 **`decideBase(issue:read)`**를 같은 actor로 호출해 허용이어야 한다(거부면 그 거부를 action만 바꿔 반환). 이 호출은 `decide`가 아니라 `decideBase`이므로 keyScope·low-trust·`agent:read` 계열 기본 판정은 반영되지만 **privacy(R-46)는 들어가지 않는다**. 그 뒤 순서대로: (0) 댓글이고 대상이 현재 run 이슈의 직속 부모이면 `allow_direct_parent_report`(아래 (a)(b)보다 앞); (a) 이슈 assignee가 자기 → `allow_self`; (b) assignee 에이전트가 없음 → `allow_company_agent`; (c) 댓글이고 멘션 grant가 있음 → `allow_issue_mention_grant`; (d) 그 외 → `allow_visible_issue_write`. 즉 **standard 에이전트는 자기 `decideBase` 기준으로 읽을 수 있는 같은 회사의 어떤 이슈에도 댓글·수정을 할 수 있다**(default-open, 다른 에이전트에게 할당된 이슈 포함). privacy는 `decide()`가 `action === "issue:read"`일 때만 확인하므로, **private 이슈에서 접근 권한 없는 standard 에이전트의 `issue:comment`·`issue:mutate`는 `decide` 단에서 `allow_visible_issue_write`가 될 수 있다**(읽기만 `deny_issue_private`). 이 쓰기를 막는 것은 R-44·R-45 교집합과 R-30 상호작용 정책이고, route가 쓰기 전에 읽기 판정(`assertIssueReadAllowed`)을 따로 부르는지는 route마다 다르다(`routes/issues.ts` 표본만 확인). low-trust(R-36)나 `denied`면 이 단계가 없어 (a)(b)(c) 외에는 마지막 `deny_missing_grant`다. 단 R-36 low-trust 허용 결과는 `issue:comment`만 즉시 반환된다. | 코드 확인 |
| R-39 | agent `tasks:assign` / `project:write_workspace` | 행위 에이전트가 terminated·pending_approval이면 거부, 대상 에이전트가 회사 밖·terminated·pending이거나(assignee가 사용자면 그 사용자의 active 멤버십이 없으면) `deny_company_boundary`(R-33 ①과 같은 검사), 정책(R-54)이 blocked/unknown이면 `deny_policy_restricted`, 정책이 restricted이면 `tasks:assign`(→`tasks:assign_scope`) grant가 있어야 하고 없으면 `deny_policy_restricted`, 제한이 없으면 standard trust에서 `decideVisibleIssueWrite`(R-38), 아니면 `allow_simple_company_member`. 즉 기본(제한 정책 없음)에서는 **에이전트가 권한 grant 없이 같은 회사 다른 에이전트에게 이슈를 할당할 수 있다**. | 코드 확인 |
| R-40 | agent 설정·지시문·skill | `agent_config:read`: 자기 자신이면 `allow_self`, 아니면 `agents:read|configure|suggest-changes` grant. `agent_config:update`: 자기 자신이고 `scope.requiresChangeGrant`가 아니면 `allow_self`, 그 외 `agents:configure`/`agents:suggest-changes`(동의 필요, R-33과 같은 규칙). `agent_instructions:update`: 에이전트가 활성이고 `onBehalfOfUserId`가 있어야 하며, 명시적 configure/suggest 제한이 있으면 그 결과, 제한이 없을 때(`deny_no_grant`)만 자기 지시문에 한해 `allow_self`. `skill_config:update`: `skills:create`/`skills:suggest-changes`. | 코드 확인 |
| R-41 | agent의 나머지 permission key | `decidePrincipalGrant(agent)`가 허용이면 그 결과. 아니면 `agents:create`는 `canCreateAgentsLegacy`(`normalizeAgentPermissions(permissions, {role})`의 `canCreateAgents`, C-21)면 `allow_legacy_agent_creator`; `tasks:manage_active_checkouts`는 `role==="ceo"`면 reason `allow_legacy_agent_creator`로, 또는 대상 이슈 assignee가 있고 행위 에이전트가 그 `reportsTo` 상위 체인에 있으면(`isManagerOf`, **자기 자신도 true**, 체인 깊이 50까지) `allow_manager_chain`으로 허용. `canCreateAgents` 값은 저장된 boolean이 우선이되 값이 없을 때 기본값은 role이 `ceo`이고 low-trust가 아닐 때만 true, 그 외 role은 false다(`stored` 문맥은 fail-closed). CEO에 저장된 `false`는 `ceoHiringDeniedBy` 기록이 함께 있을 때만 제한으로 인정하고, 기록이 없으면 low-trust(`permissionsImplyLowTrust`: 최상위·`authorizationPolicy`의 `trustPreset`/`reviewPreset`이 low_trust_review이거나 `trustBoundary`가 있음)가 아닌 한 true로 되돌린다. 신규 표준 에이전트에게 심는 기본 grant 목록(`NEW_STANDARD_AGENT_DEFAULT_GRANT_KEYS`)은 `lib/agent-permissions.ts:4-21`에 있고 심는 쪽은 17행 몫이다. 그 외 `deny_missing_grant`("Missing permission: …" 또는 "No agent permission mapping"). | 코드 확인 |
| R-42 | `inbox:manage` (agent) | 행위 에이전트가 terminated·pending_approval이면 `deny_missing_membership`. 대상 사용자는 `scope.userId`, 없으면 `onBehalfOfUserId`이고 둘 다 없으면 `inbox_target_user_unresolved`. 대상이 active 회사 멤버가 아니면 `deny_missing_membership`. 대상이 책임 사용자 본인이면 사용자 inbox 정책(`disabled`면 `inbox_management_disabled`, `allowlist`에 에이전트가 없으면 `inbox_agent_not_allowed`, 그 외 `allow_self`). 다른 사용자면 `responsibleUserOnly`가 아니고 scope가 맞는 `inbox:manage` grant가 있으면 `allow_explicit_grant`(정책 `disabled`보다 우선), 없으면 그 사용자 정책이 `disabled`·`allowlist`에 없음이면 위 두 reason으로 거부, `open`/`allowlist`(포함)이면 `allow_user_inbox_policy`; 정책 행이 없을 때는 grant가 있었다면(scope 불일치) `deny_scope`, grant도 없으면 `deny_missing_grant`. 책임 사용자 교집합(R-44)은 이 action에는 적용하지 않는다. | 코드 확인 |
| R-43 | `decidePrincipalGrant`와 grant scope | principal(user 또는 agent)의 이 회사 **active 멤버십**이 없으면 `deny_missing_membership`(에이전트도 `company_memberships` 행이 필요). grant 행(회사·principal·키 일치)이 없으면 `deny_missing_grant`. 단 user가 `tools:*` 키이고 owner/admin이며 역할 기본 grant에 그 키가 있으면 행 없이 `allow_role_default`. grant가 있으면 `scopeAllows`: grant scope가 비었거나 null이면 허용(단 `tasks:assign_scope`는 구조화된 scope 필수), 요청 scope가 없으면 거부, connection/profile/gateway/provider/purpose/operation·project·assignee/target agent·user·관리 subtree 제약을 걸 수 있고 하나라도 어긋나면 `deny_scope`, 알려지지 않은 키는 제약하지 않는다. 인식하는 제약 키(예: `provider`, `connectionId(s)`)가 grant scope에 존재하는데 값이 비어 있으면 요청과 무관하게 거부한다(`authorization.ts:508-513`). | 코드 확인 |
| R-44 | 책임 사용자 교집합 (`applyResponsibleUserIntersection`) | agent actor의 기본 판정이 허용이고 `onBehalfOfUserId`가 있고 action이 `inbox:manage`가 아니면: 그 사용자가 존재하고 이 회사 active 멤버이면 **그 사용자를 board actor(session, `ignoreInstanceAdmin`)로 같은 action·resource에 `decideBase`** 해서 허용이어야 에이전트 판정이 유지된다. 사용자가 없거나 멤버가 아니면 `deny_missing_membership` + `RESPONSIBLE_USER_UNAVAILABLE`, 사용자 쪽이 거부면 같은 `reason` + `RESPONSIBLE_USER_UNAUTHORIZED`. 예외: ① 사용자 쪽이 `deny_unsupported_action`이고 action이 `issue:comment/mutate`이며 사용자가 non-viewer 멤버면 에이전트 판정 유지; ② `skill_config:update`가 에이전트 자신의 `skills:create|suggest-changes` grant로 허용됐고 사용자가 non-viewer 멤버면 유지; ③ connection management action은 `onBehalfOfUserId`가 없으면 즉시 거부. `shadow` 모드면 로그만 남기고 에이전트 판정을 유지하나, `agent_instructions:update`와 connection management는 shadow에서도 거부한다. `onBehalfOfUserId`가 `null`이면 교집합이 없다(= 에이전트 권한만 적용). **에이전트의 권한은 책임 사용자의 권한을 넘지 못한다**가 핵심 불변식이다. | 코드 확인 |
| R-45 | authorizing user 교집합 | `authorizingUserId`(JWT claim)가 있고 기본 판정이 허용이면 그 사용자를 active 멤버 조건과 함께 board actor로 `decideBase`해 허용이어야 한다. 책임 사용자와 달리 shadow·예외 없이 현재 멤버십을 DB에서 읽는다. | 코드 확인 |
| R-46 | 읽기 판정에서 privacy 확인 | `issue:read`(issueId 있음) 또는 `project:read`(projectId 있음)가 허용된 뒤, 결과가 `allow_instance_admin`·`allow_local_board`가 아니고 (`authorizingUserId`가 있거나 `PAPERCLIP_ISSUE_PRIVACY_MODE !== "off"`)이면 R-47의 privacy 조건으로 다시 확인해 거부면 `deny_issue_private` / `deny_project_private`. mode가 `shadow`면 로그만 남기고 허용(단 `authorizingUserId`가 있으면 shadow 없음). | 코드 확인 |
| R-54 | 할당 정책 분류 (`assignmentPolicyEffect`, C-19) | 입력 정책 객체는 대상 에이전트 `permissions.authorizationPolicy`("Target agent"), 이슈의 프로젝트 `executionWorkspacePolicy.authorizationPolicy`("Target project"), 대상 이슈 `executionPolicy.authorizationPolicy`("Target issue"), `parentIssueId`가 `issueId`와 다르면 부모 이슈 것("Parent issue")이다(`project:write_workspace`는 프로젝트 정책만). 객체 하나는 이렇게 분류된다: 없거나 비어 있으면 `none`. 알려진 최상위 키(`agentVisibility`·`assignmentPolicy`·`protectedAgent`·`managedBy`·`trustPreset`·`trustBoundary`·`reviewPreset`) 밖의 키가 있거나, trust 3개 키가 스키마(C-17)에 안 맞거나, `agentVisibility`·`assignmentPolicy`·`protectedAgent`·trust 관련 키가 하나도 없거나, `agentVisibility.mode`가 `discoverable`/`private`이 아니거나, `assignmentPolicy.mode`가 `company_default`/`protected`가 아니면 `unknown`. `protectedAgent.blockAssignment`·`protectedAgent.requiresApproval`·`assignmentPolicy.protectedAgentRequiresApproval` 중 하나가 `true`면 `blocked`(승인 흐름은 없고 하드 차단). `agentVisibility.mode === "private"`·`hiddenFromDefaultDirectory === true`·`assignmentPolicy.mode === "protected"`면 `restricted`, 그 외 `none`. 여러 입력의 결과는 `unknown` > `blocked` > `restricted` > `none` 순으로 가장 앞선 것 하나를 쓴다. `blocked`·`unknown`은 R-33·R-39에서 즉시 거부이고 `restricted`는 `tasks:assign`(→`tasks:assign_scope`) grant가 있어야 통과한다. | 코드 확인 |
| R-55 | connection management action(`connections:read|configure|profiles|gateway|audit|runtime|test`, resource `connection_management`) | **board**(instance admin·local board는 R-32 ①②에서 먼저 허용): active 멤버십이 없거나, `readOnly`가 아니고 action이 `connections:read`도 아닌데 role이 `viewer`면 `deny_missing_membership`. `readOnly`이거나 `connections:read`면 active 멤버 모두 `allow_company_member`. resource의 `selfServiceUserId`가 본인이고 action이 read·configure·profiles면 `allow_self`. `connections:profiles`이고 `selfServiceAgentInstalls`면 `agents:configure` grant 판정. 그 외에는 grant 판정이고 필요한 키는 action 표(C-20)의 값, 단 `connections:gateway`는 `tools:admin`, `connections:profiles`의 operation 문자열에 `/delegations`가 있으면 `tools:manage_connections`. `connections:test`는 grant가 없으면(`deny_missing_grant`) `tools:manage_connections`로 한 번 더, `connections:profiles`는 grant가 없고 owner/admin이면 `tools:admin`으로 한 번 더 본다. **agent**: `skill_test`·`task_bridge` keyScope면 `deny_scope`, R-36 low-trust·`denied`면 거부, 그 외에는 R-41의 일반 grant 경로(에이전트 자신의 표 키 grant, 없으면 `deny_missing_grant`)다. 모든 agent 판정은 R-44에서 `onBehalfOfUserId`가 없으면 거부(`RESPONSIBLE_USER_UNAVAILABLE`)이고 허용이어도 사용자 쪽 `decideBase`(위 board 규칙)가 허용해야 하며 snapshot memo 없이 매번 DB를 읽고 shadow에서도 거부한다. | 코드 확인 |
| R-57 | action → permission key 매핑 (`permissionForAction`, C-20) | connection management action은 표의 키. `project:write_workspace`는 `tasks:assign`. 키가 없는(`null`) action: `agent_config:read|update`, `agent_instructions:update`, `skill_config:update`, `attention:route`, `agent:read|wake`, `company_scope:read`, `decision_queue:read|manage`, `decision_triage:manage`, `issue:read|comment|mutate`, `project:read`, `runtime:manage|confirm_owner_stop`, `secrets:read|propose`. 이 action들은 위 R-32~R-42의 전용 분기에서 판정하고, 분기에 없으면 board는 `deny_unsupported_action`, agent는 마지막 `deny_missing_grant`("No agent permission mapping")다. 그 외 action은 `PermissionKey` 자신이 키이고 `decidePrincipalGrant`(R-43)로 판정한다. | 코드 확인 |

**D. 읽기 SQL 조건과 privacy**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-47 | `issueReadSqlCondition(db, actor)` | 순서: ① `authorizingUserId`가 있으면 항상 privacy 조건. ② `PAPERCLIP_ISSUE_PRIVACY_MODE`가 `enforce`가 아니면(`off`·`shadow`) `true`(필터 없음; 기본값은 `enforce`). ③ `local_implicit` 또는 `actor.isInstanceAdmin`이면 `true`. ④ `ignoreInstanceAdmin`이 아닌 `cloud_tenant` 외 board가 DB에서 instance admin이면 `true`. ⑤ 그 외 privacy 조건. `projectReadSqlCondition`도 같은 구조. 회사 경계는 이 조건에 없다: 회사 필터는 호출 쪽 쿼리와 `assertCompanyAccess`가 맡는다. | 코드 확인 |
| R-48 | privacy 조건 (`issuePrivacyCondition`) | 주체는 board의 `userId` 또는 agent의 `agentId`. 한 이슈는 (a) `visibility='open'`이고 `privacy_parent_issue_id`가 null이고 `project_id`가 null이거나(빠른 경로, 재귀 생략), (b) 후보 노드 집합이 그 이슈 자신과 `privacy_parent_issue_id`를 따라 올라가되 **부모가 제한일 때만**(부모가 `private`이거나 부모의 프로젝트가 `private`) 한 단계씩 포함하는 연속 구간(UNION으로 순환 방지, 첫 부모 한 건만)이고, 그 집합에 **제한 노드가 없거나**(자기 자신 포함), (c) 주체가 그 집합의 어느 노드에 대한 암묵 주체(agent: `assignee_agent_id`; user: `responsible_user_id`·`created_by_user_id`·`assignee_user_id`), 활성 `issue_access_grants`(미폐기) 수혜자, 또는 private 프로젝트의 `project_access_members`일 때 읽을 수 있다. 제한 = 이슈 `visibility='private'` 또는 소속 프로젝트가 `private`. 권한은 조상에서 후손으로만 흐른다. **agent actor는 자기 조건 AND(책임 사용자·authorizing user 각각의 board 조건 + 그 사용자의 active 회사 멤버십)**을 모두 만족해야 한다. 프로젝트 privacy(`projectPrivacyCondition`, C-09)는 `visibility='open'`이거나 `project_access_members`에 주체(`subject_type`·`subject_id`)가 있음이고, agent는 같은 방식의 AND(책임 사용자·authorizing user의 board 조건 + active 회사 멤버십). | 코드 확인 |
| R-49 | 파생 조건 | `approvalReadSqlCondition`: 승인 payload의 `issueId`/`sourceIssueId`가 가리키는 이슈나 연결된 `issue_approvals`의 이슈를 하나라도 못 읽으면 승인도 못 읽고, payload가 같은 회사에 없는 이슈 id를 가리켜도 못 읽는다. `executionWorkspaceReadSqlCondition`: 연결된 프로젝트·이슈(및 `_issuePrivacySources` 메타) 중 읽을 수 없는 게 있으면 못 읽는다. | 코드 확인 |

**E. `accessService`, 역할 기본 grant, 읽기 캐시**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-50 | `accessService`의 판정 메서드 | `decide`·`decideReads`·`projectDiscoveryCandidateIds`는 `authorizationService`에 위임. `hasPermission(companyId, type, id, key)` = `decidePrincipalGrant`의 `allowed`. `canUser(companyId, userId, key)` = `{type:"board", userId}`(source 없음)로 `decide(company)`. `isInstanceAdmin(userId)`는 `instance_user_roles` 직접 조회. `getMembership`은 status 필터 없이 행을 돌려준다(active만 보는 것이 아님). | 코드 확인 |
| R-51 | 사람 역할별 기본 grant | `owner`/`admin`/`operator`/`viewer` 4개 역할(`member`는 `operator`로 정규화). 역할이 가진 기본 grant 목록은 C-05. 이 목록은 멤버십 생성·cloud tenant 동기화 때 `principal_permission_grants`에 심어진다(`ensureHumanRoleDefaultGrants`). 판정 시 grant 행이 없으면 `tools:*` owner/admin 예외(R-43)를 빼고는 기본 목록으로 대신하지 않는다. 단 R-33·R-38의 "simple mode" 허용은 grant가 아니라 멤버십 role로 판정한다. | 코드 확인 |
| R-52 | 요청 단위 읽기 캐시 | GET/HEAD 요청 동안만 열리는 `authorizationReadScope`가 instance-admin·멤버십 조회를 최대 2초 재사용한다. 응답 헤더·본문 쓰기 시작 또는 종료 때 닫는다. session board의 `isInstanceAdmin` 값은 시작 시 미리 채워 DB를 다시 읽지 않는다. 책임 사용자 스냅샷은 actor 객체의 memo에 보관하고(connection management action은 memo 없이 매번 DB), `onBehalfOfUserId`가 조회 대상 사용자와 같고 `onBehalfOfMemberships`에 이 회사의 active 항목이 있을 때만 DB를 읽지 않는다. `PAPERCLIP_RESPONSIBLE_USER_AUTHZ_CACHE_TTL_MS`(기본 5000ms)는 `responsibleUserSnapshotTtlMs`로 선언만 있고 호출처가 없으며, 모듈 수준 `responsibleUserSnapshotCache` 맵(`authorization.ts:603`)도 선언만 있고 읽고 쓰는 곳이 없다. 동작에 영향이 없다. | 코드 확인 |
| R-53 | 인증·route·판정에서 `HttpError`가 던져짐 (`errorHandler`) | 응답은 그 status에 `{error, code?(details.code가 문자열일 때), remediation?, details?}`(`board_access_required`는 `details`를 빼고 `code`·`remediation`만). `ZodError`는 400 `Validation error`. 요청 actor가 agent이고 details `code`가 `RESPONSIBLE_USER_UNAUTHORIZED`/`RESPONSIBLE_USER_UNAVAILABLE`이면 오류 응답과 별개로 `runId`가 가리키는 `queued`·`running` run(agentId·companyId 일치)의 `errorCode`를 그 코드로 갱신하고 `heartbeat.run.status` live event를 낸다(응답을 막지 않는 fire-and-forget). 인증 단계 거부(R-09 (d))는 그 시점 actor가 아직 agent가 아니라 기록하지 않는다. | 코드 확인 |
| R-56 | 읽기 batch 판정 (`decideReads`/`decideReadsForActors`, C-23) | `decideReads(actor, resources)`는 issue → `issue:read`, project → `project:read`, company → `company_scope:read`로 resource마다 `decide`를 한 번씩 부르되(동시 최대 8) 먼저 이슈·프로젝트 행과 agent actor의 run 정책(uuid 모양 `runId`만, 500개씩)을 한꺼번에 읽고 privacy 가능 여부를 SQL에서 actor별로 미리 계산해 `decide`의 privacy 단계가 그 값을 재사용한다. 입력 순서대로 결과를 돌려주고 한 판정이 실패하면 나머지를 시작하지 않고 실패를 전파한다. `decideReadsForActors(actors, resources)`는 여러 actor를 같이 판정하는데 privacy 계산을 `[type, agentId, userId, onBehalfOfUserId]`가 같은 actor끼리 공유하고 키에 `authorizingUserId`·`source`가 없으므로, 이 값만 다른 두 actor는 먼저 나온 actor의 가시성 결과를 공유한다. 비테스트 코드에서 `decideReadsForActors`를 직접 부르는 곳은 `decideReads`(actor 하나)뿐이라(`grep -rn decideReadsForActors server/src`, 호출처는 정의와 `__tests__` 3개 파일) 이 공유가 실제로 일어나는 경로는 이 SHA의 server/src에 없다. | 코드 확인 |
| R-58 | 인증 중 감사 행 (`activity_log`) | `auth.agent_jwt_run_header_mismatch`(R-10 (b))와 `auth.agent_key_missing_responsible_user`(R-09 (d)) 모두 `companyId`, `actorType:"agent"`, `actorId`=agent id, `agentId`(agent id가 uuid 모양일 때만), `details:{method, url=originalUrl}`을 가진다. 전자는 `entityType:"heartbeat_run"`, `entityId`=claim의 `run_id`, `details`에 `claimRunId`·`headerRunId`가 더 들어가고 `runId` FK 열은 그 `run_id`가 uuid 모양이고 `heartbeat_runs`에 실제로 있을 때만 채운다(없으면 FK 위반으로 insert가 실패하기 때문). 후자는 `entityType:"agent_api_key"`, `entityId`=key id. 두 insert 모두 실패해도 경고 로그만 남기고 이어서 요청을 거부한다. | 코드 확인 |

- 불변식:
  1. 에이전트 actor는 항상 `companyId` 하나에만 속하고 다른 회사의 resource는 `assertCompanyAccess`(R-24)와 `decideBase`(R-34) 두 곳에서 모두 거부된다.
  2. agent 권한 ≤ 책임 사용자 권한(R-44), 단 `onBehalfOfUserId`가 없는 JWT, `mcp_oauth` agent actor(항상 없음, R-13), shadow 모드는 예외.
  3. `task_bridge`·`skill_test` key scope는 `decideBase` 앞쪽에서 허용·거부를 모두 즉시 반환한다. 거부는 grant로 되살릴 수 없고, 허용은 R-36(low-trust)·R-37~R-41 판정을 대체하며(건너뜀) 이후 `decide`의 R-44~R-46 교집합·R-30 상호작용·privacy 단계만 계속 적용된다. 허용되는 action 집합 자체는 standard보다 좁다(R-35).
- 미결정: 없음.

- 확인 한계: 실행·테스트를 하지 않았다. Cloud 전용 경로(R-11, R-12) 세부는 범위 밖이라 읽지 않았다. R-04의 소유 프로세스 탐색은 OS 도구 의존이라(linux `/proc/net/tcp*`·`/proc/<pid>/fd`, darwin `netstat -anv -p tcp`·`ps`) 실제 OS에서 정확히 식별되는지는 실행하지 않아 확인하지 못했다. 개별 route가 어떤 assert·action을 선택하는지(route 약 300곳)는 표본(`routes/issues.ts`의 `assertCanAssignTasks`·`decideIssueAccess`·`assertIssueReadAllowed`)만 봤다.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `server/src/types/express.d.ts:8-36` `Request.actor` | actor 필드 전체와 `source` 값 목록 | R-01, 1.3 |
| C-02 | `server/src/routes/authz.ts:8-25, 168-257` `throwOrShadowResponsibleUserCompanyAccessDeny`·`assertBoard`·`hasBoardOrgAccess`·`assertBoardOrgAccess`·`assertBoardOrAgent`·`assertInstanceAdmin`·`assertCompanyAccess`; `server/src/services/authorization.ts:772-776` `responsibleUserAuthzShadowMode` | board/agent별 회사·역할·shadow 검사 | R-21~R-25 |
| C-03 | `server/src/routes/authz.ts:147-162, 293-332` `issueNotFoundBody`·`hasCompanyAccess`·`getAccessibleResource` | 404 oracle 제거 패턴과 agent용 본문 | R-26, R-27 |
| C-04 | `server/src/routes/authz.ts:36-145` `AGENT_PROFILE_TABS`·`BOARD_CONTROL_PAGES`·`boardAccessRequired` | agent용 board-only remediation 문구와 링크 매핑표 | R-21 |
| C-05 | `server/src/services/company-member-roles.ts:11-79` `normalizeHumanRole`·`grantsForHumanRole`; `packages/shared/src/constants.ts:1181-1204` `PERMISSION_KEYS` | 사람 역할별 기본 grant와 권한 키 전체 | R-51 |
| C-06 | `server/src/agent-auth-jwt.ts:10-24` `LocalAgentJwtClaims`, `:157-275` `verifyLocalAgentJwt` | JWT claim 필드와 서명·만료·iss·aud·instance 검증(키 파생·발급은 17행) | R-07, R-10 |
| C-07 | `packages/shared/src/validators/agent.ts:198-240` | key scope 3종 스키마와 `normalizeAgentApiKeyScope`(잘못된 값 → standard) | R-35 |
| C-08 | `server/src/services/authorization.ts:488-583` `scopeAllows` | grant scope 매칭 알고리즘 | R-43 |
| C-09 | `server/src/services/authorization.ts:638-731` `projectPrivacyPrincipalCondition`·`projectPrivacyCondition`·`canActorReadProjectPrivacy`·`issuePrivacyPrincipalCondition`·`issuePrivacyCondition`·`canActorReadIssuePrivacy` | 이슈·프로젝트 privacy 조건(재귀 SQL 포함) | R-48 |
| C-10 | `server/src/services/authorization.ts:743-764` `issueReadSqlCondition`·`projectReadSqlCondition` | 읽기 필터 분기 순서 | R-47 |
| C-11 | `server/src/services/authorization.ts:2804-2941` `applyResponsibleUserIntersection`·`applyAuthorizingUserIntersection` | 교집합과 예외 | R-44, R-45 |
| C-12 | `server/src/services/authorization.ts:2943-3066` `decide` | 단계 순서, 상호작용 매핑, privacy 재확인 | R-30, R-46 |
| C-13 | `server/src/agent-run-cancellation.ts:8-22` | "쓰기 회수된 run" 판정 | R-10 |
| C-14 | `server/src/middleware/local-agent-process-boundary.ts:6-15, 97-120, 184-222, 337-441` `AGENT_RUN_ENVIRONMENT_MARKERS`·`chainBelongsToAgentRun`·`classifyBatch`·`grantsImplicitBoard` | local 프로세스 `operator` / `agent_run` / `unsupported` 분류 | R-04 |
| C-15 | `server/src/middleware/board-mutation-guard.ts:3-109` | trusted origin 집합, `Origin`→`Referer` 판정, 거부 응답, source별 면제 | R-14 |
| C-16 | `server/src/services/trust-preset-resolver.ts:14, 89-361` `resolveCoreTrustPreset`·`parseSource`·`mergeBoundary`·`isIssueWithinLowTrustBoundary`; `server/src/services/authorization.ts:1263-1514` `resolveActorTrust`·`issueIdIsDescendantOf`·`issueResourceWithinLowTrustBoundary`·`projectWithinLowTrustBoundary`·`agentWithinLowTrustBoundary`·`decideLowTrustAccess` | trust 정책 해석, 경계 병합, 경계 안 판정, low-trust action별 판정 | R-36 |
| C-17 | `packages/shared/src/validators/trust-policy.ts:9-60`, `packages/shared/src/trust-policy.ts:1-40` | `trustPreset`·`reviewPreset`·`trustBoundary` 스키마 | R-36 |
| C-18 | `server/src/services/human-directed-work.ts:11-70` `withHumanDirectedWork` | 사람이 직접 지시한 정확한 이슈 판정 SQL | R-36 |
| C-19 | `server/src/services/authorization.ts:362-446` `evaluateAuthorizationPolicyForAssignment`, `:1692-1752` `assignmentTargetIsInCompany`·`assignmentPolicyEffect` | 할당 정책 `none`/`restricted`/`blocked`/`unknown` 분류와 우선순위, 대상 검사 | R-33, R-39, R-54 |
| C-20 | `server/src/services/authorization.ts:241-266` `permissionForAction`; `server/src/services/connection-management-policy.ts:4-17` | action → permission key 매핑(`null`인 action 목록 포함), connection management action 표 | R-55, R-57 |
| C-21 | `server/src/lib/agent-permissions.ts:36-127` `permissionsImplyLowTrust`·`defaultAgentPermissions`·`normalizeAgentPermissions`; `server/src/services/authorization.ts:268-277` `canCreateAgentsLegacy` | `canCreateAgents` 기본값(CEO 규칙)과 low-trust 표지 | R-41 |
| C-22 | `server/src/services/authorization.ts:1516-1690` `taskBridgeScopeIds`·`issueMatchesTaskBridge*Boundary`·`decideTaskBridgeAccess`·`decideSkillTestAccess` | keyScope별 action 판정과 task_bridge 경계 | R-35 |
| C-24 | `server/src/services/owner-chat-instruction-authority.ts:9-87` `hasOwnerChatInstructionAuthority` | low-trust run의 자기 지시문 수정 허용 조건 SQL | R-36 |\n| C-23 | `server/src/services/authorization.ts:845-932` `mapWithConcurrency`·`decideReads`·`decideReadsForActors` | 읽기 batch 판정의 사전 조회·privacy 공유 키·동시성 | R-56 |

### 1.6 수락 사례

출처: 모두 구현에서 도출(원본 테스트는 열지 않았다).

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01, R-04 | authenticated 모드, Bearer·session 없음 | `req.actor = {type:none, source:none}`, `assertAuthenticated` 401 |
| T-02 | R-01, R-04 | local_trusted, 로컬 프로세스가 에이전트 run이 아님 | `local-board` instance admin. 연결 프로세스가 `PAPERCLIP_RUN_ID` 등 표식을 가진 에이전트 하위 프로세스면 `none` |
| T-03 | R-09 | terminated 에이전트의 유효 agent key | 401 `Agent is terminated…`, 단 key `lastUsedAt`은 이미 갱신됨 |
| T-04 | R-09 | `responsibleUserId`가 null인 agent key | 403 `RESPONSIBLE_USER_UNAVAILABLE` + 감사 행 |
| T-05 | R-10 | JWT claim `run_id=A`, 헤더 `X-Paperclip-Run-Id: B` | 422 `agent_jwt_run_id_mismatch` + 감사 행 |
| T-06 | R-10 | 취소된 run의 JWT로 `GET`과 `POST` | GET은 통과, POST는 403 `agent_run_cancelled` |
| T-07 | R-07 | board key로 유효하지만 사용자가 삭제됨 | board 경로 실패 후 agent key 조회로 넘어가고, 거기에도 없으면 401 |
| T-08 | R-24 | agent(회사 A)가 회사 B의 id로 `assertCompanyAccess` | 403 `Agent key cannot access another company` |
| T-09 | R-25 | instance admin session이 멤버가 아닌 회사에 GET | 403 (blanket 접근 없음). `decide`에서는 같은 사람이 `allow_instance_admin` |
| T-10 | R-25 | `viewer` 멤버 session이 POST | 403 `Viewer access is read-only`, GET은 통과 |
| T-11 | R-27 | 다른 회사의 이슈 id를 agent가 GET | 존재하지 않는 id와 동일한 404, 본문에 `issue_not_visible` + remediation |
| T-12 | R-38 | standard trust 에이전트 X가 다른 에이전트에게 할당된 같은 회사 이슈에 `issue:comment` | `decide` 결과 `allow_visible_issue_write`. 이슈가 private이고 X가 수혜자가 아니어도 `issue:comment`는 같은 결과다(privacy는 `issue:read` 판정에서만 확인). 같은 이슈의 `issue:read`는 `deny_issue_private` |
| T-13 | R-44 | 책임 사용자가 `viewer`인 agent가 `issue:mutate`(resource에 `issueId`·`status`·`assigneeAgentId`·`assigneeUserId`가 모두 있음. 하나라도 `undefined`면 사용자 쪽이 `deny_unsupported_action`이 되어 viewer는 그 reason으로 거부) | 거부: 사용자 쪽 `decideBase`가 `deny_missing_grant`, 최종 `code:"RESPONSIBLE_USER_UNAUTHORIZED"` |
| T-14 | R-35 | `skill_test` 키 agent가 다른 이슈를 `issue:read` | `deny_scope` |
| T-15 | R-47 | privacy mode 기본(`enforce`), 일반 멤버 board가 목록 조회 | private 이슈는 암묵 주체·grant·project member일 때만 목록에 나온다. instance admin이면 조건 `true` |

## 2부. 근거

### 2.1 요구사항별 근거 feature map

| R-ID / T-ID | 근거 (paperclip@46dde54) | 확인 방법·한계 |
|---|---|---|
| R-01 | `server/src/middleware/auth.ts:281-291`, `server/src/app.ts:659-668` (mount 순서) | 직접 읽음 |
| R-02 | `server/src/middleware/auth.ts:271, 295-299` | 직접 읽음 |
| R-03 | `server/src/middleware/auth.ts:273, 312-316` | 직접 읽음 |
| R-04 | `server/src/middleware/auth.ts:318-372`, `server/src/middleware/local-agent-process-boundary.ts:6-15, 120-135, 184-335, 337-441` | 분류 알고리즘·linux·darwin inspector를 직접 읽음. 실제 OS에서 식별이 맞는지는 실행하지 않아 확인하지 못함(확인 한계) |
| R-05 | `server/src/middleware/auth.ts:339-363`, `:140-149` | 직접 읽음 |
| R-06 | `server/src/middleware/auth.ts:374-378` | 직접 읽음 |
| R-07 | `server/src/middleware/auth.ts:380-417`, `server/src/services/board-auth.ts:136-149` | 직접 읽음 |
| R-08 | `server/src/middleware/auth.ts:382-404`, `server/src/services/board-auth.ts:19, 72-110, 136-170` | 직접 읽음. debounce 상수 `BOARD_API_KEY_TOUCH_DEBOUNCE_MS = 60_000`(`board-auth.ts:19`) |
| R-09 | `server/src/middleware/auth.ts:531-588`, `:84-93`(에이전트 조회 필드: companyId·status·lifecycleHolds), `:95-125`(멤버십 조회) | 직접 읽음. 에이전트 status 값 전체 목록은 확인하지 않았다(`paused` 등이 통과하는 것은 위 세 분기만 거부한다는 읽기 결과) |
| R-10 | `server/src/middleware/auth.ts:419-528`(순서: (b) `:440-457` → (c) `:459-473` → (e) `:475-478` → (d) `:479-501` → `onBehalfOfUserId` `:502-510`), `server/src/middleware/agent-run-authentication.ts:9-43`, `server/src/services/run-identity.ts:94-107, 594-650, 686-703`, C-13, C-06 | (e)를 위 파일의 `agentRunAuthenticationQuery`·`resolveRequestRunIdentity`·`captureRunIdentity`·`assertRunTaskIdentity`까지 직접 읽어 확정. 던져진 오류가 403/409로 나가는 것은 Express 5(`server/package.json:106`)가 async handler의 reject를 error handler로 넘기고 `HttpError`를 `errorHandler`가 status로 바꾼다는 읽기 결과이고 실행 확인은 없다. (d) Muse 검증 내부는 1.2 제외 |
| R-11 | `server/src/middleware/cloud-control.ts:55-90`, `server/src/app.ts:664-668` | 응답·교체만. assertion 검증기 내부는 읽지 않음 |
| R-12 | `server/src/middleware/auth.ts:151-169`(stale 표시 조회), `:644-700`(token 검사·필수 헤더·instance_admin 삭제 조건), `:878-884`(`requiredCloudHeader`) | 반환 actor 모양, stale 행 삭제 조건, 필수 헤더 오류를 읽음. 동기화(`syncCloudTenantWrites`) 세부는 범위 밖으로 읽지 않음. 헤더 누락 오류가 500이 되는 것은 `errorHandler` 말미(`error-handler.ts:341` 근처)를 읽은 추론이고 실행 확인은 없다 |
| R-13 | `server/src/services/public-mcp/oauth.ts:126-157`(`:127` 폐기·resource, `:136` agentId 없음, `:139-141` agent 상태, `:149` agent actor, `:155` purpose), `:410-420`(token 만료), `server/src/services/public-mcp/capabilities.ts:25-61`, `server/src/app.ts:1127-1140` | 검색: `grep -rn 'actorForGrant\|mcp_oauth' server/src --include='*.ts'`(테스트 제외)에서 `actor` 대입은 `oauth.ts:126-157`의 반환값뿐이고, 그 반환은 `authenticateToken`(`:418`)→`principal.actor`→`capabilities.ts:40` 한 곳에서만 `req.actor`에 들어간다. 다른 호출처(`oauth.ts:307, 389, 703, 722`)는 grant 유효성 재검증용이고 `muse-identity.ts:182`는 principal을 다른 용도로 받는다(이 파일은 그 용도를 따라가지 않음). 그 외 `req.actor.source === "mcp_oauth"` 비교(이슈·agents route, secrets, case-handoff)는 소비처이고 대입이 아니다. 동적 대입·`server/src` 밖 패키지는 검색하지 않았다 |
| R-14 | `server/src/middleware/board-mutation-guard.ts:3-109`(Origin→Referer `:65-74`, 직접 403 `:96-109`) | 직접 읽음(`requestHost`·`trustedOriginsForRequest`·`trustedBoardMutationOrigin`·`boardMutationGuard` 전부) |
| R-20~R-23 | `server/src/routes/authz.ts:27-31, 36-145, 147-209` | 직접 읽음. R-21의 `BOARD_CONTROL_PAGES`·plugin·environment 패턴 목록(`:36-145`)도 전부 읽고 R-21에 옮김 |
| R-24, R-25 | `server/src/routes/authz.ts:211-257`, `:8-25`, `server/src/services/authorization.ts:772-776`(`responsibleUserAuthzShadowMode`) | 직접 읽음. R-25에서 `memberships`가 배열이 아닌 board(예: cloud_control)는 viewer/비active 검사를 건너뛰고 `companyIds` 포함만 본다는 것도 코드 그대로 |
| R-26, R-27 | `server/src/routes/authz.ts:147-162, 293-332`, `server/src/routes/issues.ts:5320-5400`(`canUseIssueBreakGlass`·`assertIssueReadAllowed`), `:8486-8498`, `:9748-9759` | 검색: `grep -rn 'issueNotFoundBody\|allowBreakGlass' server/src`(테스트 제외 전체)에서 `issueNotFoundBody` 사용처는 `routes/issues.ts` 4곳(`:5398`, `:8493`, `:8496`, `:9756`), `allowBreakGlass:true`는 `:9759` 한 곳. `routes/activity.ts`·`routes/issue-tree-control.ts`의 같은 이름 `assertIssueReadAllowed`는 별도 함수라 열지 않았다(`routes/issues.ts` 것만 근거). 동적 호출·다른 repo 패키지는 못 봤을 수 있다 |
| R-28 | `server/src/routes/authz.ts:334-427` | 직접 읽음. `sessionId` 필드와 `unknown-agent` 대체값 포함 |
| R-30, R-31 | C-12, `server/src/services/authorization.ts:2943-2976`(`options.interactionPolicy`·`interactionActorId`·operation 매핑), `:2056-2068` | 직접 읽음. 상호작용 정책 내부(`agentInteractionDenial`)는 17행 경계. `currentPluginInteractionOrigin`은 `services/plugin-interaction-context.ts:15`의 AsyncLocalStorage류 조회로 정의만 확인했고 plugin 쪽 설정은 읽지 않았다. `defer_to_mutation`을 넘기는 호출처는 검색하지 않았다 |
| R-32, R-33 | `server/src/services/authorization.ts:2037-2046`(`denyForAssignmentPolicyIfNeeded`), `:2071-2335`, `:1692-1706`(대상 검사), `:1929-1950`(`decideWithTaskAssignmentGrants`), `:1029-1117` | 직접 읽음 |
| R-34 | `server/src/services/authorization.ts:2337-2360` | 직접 읽음 |
| R-35 | `server/src/services/authorization.ts:1516-1690, 2361-2392`, C-07 | 직접 읽음. scope 결정 즉시 반환은 `:2361-2392`의 `if (taskBridgeDecision) return` 구조 |
| R-36 | `server/src/services/authorization.ts:1170-1190, 1263-1340, 1359-1514`, `server/src/services/trust-preset-resolver.ts:1-361`(전체), `server/src/services/human-directed-work.ts:11-70`, `packages/shared/src/validators/trust-policy.ts`, `packages/shared/src/trust-policy.ts` | resolver·스키마·`withHumanDirectedWork`·`resolveActorTrust`를 전부 읽음. `decide`가 `workspaceSourceProject` 없이 resolver를 부르는 것은 `authorization.ts:1276, 3074` 두 호출. `grep -rn 'resolveCoreTrustPreset(' server/src`의 다른 호출자(workspace·native runtime·GitHub 등)는 이 스펙 밖이라 열지 않았다 |
| R-37~R-41 | `server/src/services/authorization.ts:1845-1925`(`decideVisibleIssueWrite`), `:2395-2802`, `:462-486`(`isAgentInSubtree`), `server/src/lib/agent-permissions.ts:36-127` | 직접 읽음. "`standard` agent가 모든 읽을 수 있는 이슈를 쓸 수 있다"는 `:2434-2453`(visibleIssueWriteDecision, direct parent)과 `:2688-2723`을 연결한 결론. private 이슈에서 comment/mutate가 `decide` 단에서 허용될 수 있다는 것은 `decide`의 privacy 단계가 `action !== "issue:read"`면 반환하는 조건(`:3015-3023`)과 `decideVisibleIssueWrite`가 `decideBase(issue:read)`를 쓰는 것(`:1902-1914`)을 연결한 읽기 결과이고 실행 확인은 없다 |
| R-42 | `server/src/services/authorization.ts:2456-2593` | 직접 읽음. reason `inbox_*` 3종은 `:155-157` 타입과 `:228-231` 문구 |
| R-43 | C-08, `server/src/services/authorization.ts:1049-1117` | 직접 읽음. `scopeAllows` 마지막 줄 `!constrained ? true : constrained`은 항상 true(앞선 분기가 이미 실패를 반환). 인식하는 키가 있는데 값이 빈 경우의 거부는 `:508-513` |
| R-44, R-45 | C-11, `server/src/services/authorization.ts:961-1027, 778-815` | 직접 읽음 |
| R-46 | C-12 (`:2975-3066`), `:626-631`(`issuePrivacyMode`) | 직접 읽음 |
| R-47~R-49 | C-09, C-10, `server/src/services/authorization.ts:638-762, 3096-3140`(`:686-687` 빠른 경로, `:703` 재귀 조건) | 직접 읽음. "회사 경계가 이 조건에 없다"는 SQL 본문에 `company_id` 비교가 `privacy` 재귀 내부(조상 탐색)에만 있고 바깥에 actor 회사 비교가 없다는 읽기 결과 |
| R-50 | `server/src/services/access.ts:399-461, 1215-1249` | 직접 읽음. 멤버·grant 변경 메서드는 읽지 않음(범위 밖) |
| R-51 | C-05, `server/src/services/authorization.ts:1049-1085` | 직접 읽음. `ensureHumanRoleDefaultGrants` 본문은 읽지 않았고 호출처(`auth.ts:189`, `access.ts:1044-1056`)만 확인 |
| R-52 | `server/src/services/authorization-read-scope.ts:1-57`, `server/src/services/authorization.ts:766-770, 993-1027` | 직접 읽음. TTL 함수는 `grep -rn 'responsibleUserSnapshotTtlMs\|RESPONSIBLE_USER_AUTHZ_CACHE' --include='*.ts' .`(repo 전체)에서 정의(`:766`)만 나오고 호출처가 없다. 동적 접근·문자열 조립은 못 봤을 수 있다. 문서와 구현 차이: `releases/v2026.1023.0.md:51`은 이 변수가 책임 사용자 권한 스냅샷 수명을 정한다(기본 5000)고 쓰지만 구현은 읽지 않는다(메인 점검에서 재확인) |
| R-53 | `server/src/middleware/error-handler.ts:120-143, 160-268`, `server/src/services/responsible-user-denial-run-outcomes.ts:15-45`, `packages/shared/src/responsible-user-denial.ts:16-40`, `server/src/middleware/auth.ts:553-570` | 직접 읽음. R-09 (d)에 기록이 없다는 것은 `req.actor`가 `:573` 부근에서야 agent로 대입된다는 코드 순서에서 나온 읽기 결과 |
| R-54 | `server/src/services/authorization.ts:362-446`, `:1233-1249`(프로젝트·이슈 정책 로드), `:1708-1752`, `:1857-1859`(`requestedAssignmentPolicy`) | 직접 읽음. `readPolicyObject`(`:313-317`)는 일반 객체가 아니면 `null`(= `none`) |
| R-55 | `server/src/services/authorization.ts:2165-2198`, `:2361-2363`, `:2806-2830`, `:1408`; `server/src/services/connection-management-policy.ts:4-17` | 직접 읽음. `tools:*` 키별 사용처는 `connections:*` action 표 밖은 읽지 않았다 |
| R-56 | `server/src/services/authorization.ts:845-932`, `:3088`(export) | 직접 읽음. 검색: `grep -rn 'decideReadsForActors\|decideReads(' server/src`(테스트 제외)에서 `decideReadsForActors` 직접 호출은 없고 `decideReads` 호출처는 `routes/agents.ts:4252`, `routes/issues.ts:5898`, `routes/cases.ts`, `services/case-context.ts`, `services/heartbeat-run-privacy.ts` 전부 actor 하나. 테스트 3개 파일은 여러 actor를 넘긴다. repo 밖·동적 호출은 못 봤을 수 있다 |
| R-57 | `server/src/services/authorization.ts:241-266`, `server/src/services/connection-management-policy.ts:4-17` | 직접 읽음 |
| R-58 | `server/src/middleware/auth.ts:198-263`, `:553-570`, `:440-457` | 직접 읽음 |
| T-01~T-15 | 위 R-ID의 근거에서 도출 | 실행하지 않음. T-13: viewer 멤버에게 사용자 `decideBase`가 `deny_missing_grant`를 내므로(`server/src/services/authorization.ts:2236-2257`) `deny_unsupported_action` 예외(R-44)는 타지 않는다 |

**문서와 구현의 차이**: R-52의 `PAPERCLIP_RESPONSIBLE_USER_AUTHZ_CACHE_TTL_MS`만 있다(위 R-52 행). 그 밖에는 이 영역을 설명하는 README·docs를 읽지 않았다. 코드가 기준.

**"없다·전부다" 주장 검색 범위**: ① R-13 `mcp_oauth` 대입처(위). ② R-21 board-only 경로가 `BOARD_CONTROL_PAGES`에 없으면 일반 문구를 쓴다는 것은 `authz.ts:138-140` 직접 확인. ③ R-52 TTL 미사용(위 R-52 행). ④ "agent는 회사 하나"는 `Request.actor.companyId` 단수형과 `agent_api_keys.companyId`(`auth.ts:538`) 비교로 확인했고, 다중 회사 agent 경로는 `server/src/middleware`·`routes/authz.ts`에서 찾지 못했다(다른 디렉터리는 검색하지 않음).

### 2.2 코드 읽는 순서

1. `server/src/types/express.d.ts` → `server/src/middleware/auth.ts:275-605`(`actorMiddleware`) → `agent-auth-jwt.ts:verifyLocalAgentJwt`
2. `server/src/routes/authz.ts`(`assertCompanyAccess` → `getAccessibleResource`)
3. `server/src/services/authorization.ts`: `decide`(2943) → `decideBase`(1845; board 2071, agent 2337 이후) → `applyResponsibleUserIntersection`(2804) → `issueReadSqlCondition`(743)
4. `server/src/routes/issues.ts:5220-5400`에서 route가 두 층을 어떻게 이어 쓰는지 본다.

원본의 전략: 판정 함수는 `batchRead`·`readOncePerRequest`로 같은 요청 안의 반복 DB 읽기를 합치고, 목록은 `decideReads`로 한 번에 판정한다(읽지 않음, 구조만 확인).

### 2.3 비교·재사용 출처

없음.

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 둘 다(메인 점검 + 독립 검토 1회, 2026-11-20)
- 미결정 해소: U-01~U-04를 코드로 닫음(작성 subagent). 4장 4번 점검으로 R-53 추가
- 독립 검토: R-01~R-53 대조. 불일치(R-04·10·12·13·14·27·30·32·33·35·36·37·38·41·42·43·48·52 일부)와 누락 7건 → 작성 subagent가 근거 줄을 다시 열어 수정, R-54~R-58·C-14~C-24 추가. R-38은 결론이 바뀜(쓰기 판정의 가시성 검사에 privacy가 없다)
- 메인 대조: R-07·R-09·R-39(1차), R-52(TTL 미사용, 릴리스 노트와 차이), 검토 지적 R-14·R-33·R-38 재확인, 수정 후 R-10(uuid 검사가 `captureRunIdentity` → `lockIdentityTask` → `assertRunTaskIdentity`로 닿음, `run-identity.ts:116-131, 594-601`)·R-56(`decideReadsForActors` 비테스트 호출은 `authorization.ts:869` 단일 actor뿐) 일치
- 대조하지 않은 R-ID: R-12 동기화 세부
- 재구현: 미수행

## 적용 메모

없음.
