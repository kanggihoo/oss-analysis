---
sha: "46dde54f521b4a21ee2c1ce2540cbed0a962b7a6"
created: 2026-11-20
updated: 2026-11-20
sources:
  - server/src/routes/attention.ts
  - server/src/services/attention.ts
  - server/src/services/attention-already-closed.ts
  - server/src/services/attention-source-eligibility.ts
  - server/src/routes/inbox-dismissals.ts
  - server/src/services/inbox-dismissals.ts
  - server/src/routes/inbox-agent-policy.ts
  - server/src/services/inbox-agent-policy.ts
  - server/src/routes/issues.ts
  - server/src/routes/agents.ts
  - server/src/routes/sidebar-badges.ts
  - server/src/services/sidebar-badges.ts
  - server/src/services/inbox-mine-read.ts
  - server/src/services/issue-participation.ts
  - server/src/services/issues.ts
  - server/src/services/authorization.ts
  - server/src/routes/dashboard.ts
  - server/src/services/dashboard.ts
  - server/src/services/company-search.ts
  - server/src/services/company-search-rate-limit.ts
  - server/src/routes/activity.ts
  - server/src/services/activity.ts
  - server/src/services/activity-log.ts
  - server/src/services/agent-action-audit.ts
  - packages/shared/src/types/attention.ts
  - packages/shared/src/validators/attention.ts
  - packages/shared/src/validators/search.ts
  - packages/shared/src/types/search.ts
  - packages/shared/src/validators/agent.ts
  - packages/shared/src/constants.ts
  - packages/shared/src/heartbeat-inbox.ts
depends:
  - ../capabilities/actor-authz.md
  - ../capabilities/approvals.md
  - ../capabilities/issues.md
status: draft
---

# 감독: inbox·attention·검색·dashboard·activity

> 사람(board)이 여러 에이전트의 일을 한눈에 보고 개입할 곳을 찾도록, 회사 단위로 (1) 개인 inbox(`inbox/mine`, archive·dismiss), (2) 출처별 규칙으로 모은 attention 카드 피드와 claim·close·transfer, (3) 회사 검색, (4) dashboard 집계, (5) activity 조회·audit CSV를 제공한다.

선행 스펙 `actor-authz.md`(C2), `approvals.md`(5행), `issues.md`(3행)는 작성 중이라 `depends`에 경로만 둔다. 권한 판정은 "어떤 함수를 부르고 어떤 결과가 나오는지"까지만 쓰고 판정 규칙은 C2 몫이다. 질문·승인 카드의 생성과 답변 처리는 5행 몫이다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

대표 흐름: 에이전트가 사람에게 질문을 올리고, 사람이 inbox에서 보고 처리한다.

1. 에이전트 쪽 동작(5행)이 `issue_thread_interactions` 행(`status = pending`, `addresseeUserId` 등)이나 `approvals` 행(`pending`)을 만든다. 이 스펙의 코드는 이 행을 만들지 않고 읽기만 한다.
2. 사람이 `GET /companies/:companyId/attention?view=mine`을 부르면 `attentionService.list`가 출처 9종을 각자의 조건으로 읽어 카드로 만든다(R-10, R-11). `dedupKey` 기준으로 중복을 합치고, 카드마다 "누구에게 보이는가"(audience)를 한 번 정한다(R-12). 이슈를 읽을 권한이 없는 카드는 빠진다(R-13).
3. view 필터(mine / unassigned / company / archived / all)와 개인 숨김(archive·snooze)을 적용하고 정렬·페이지로 자른다. 응답에는 view별 개수(`viewCounts`)와 배지 수(`deskBadgeCount` = mine 개수)가 같이 간다(R-15).
4. 사람이 카드를 `claim`(주인 없는 카드를 자신에게), `transfer`(다른 사람에게), `close`(withdraw 요청 취소 / archive·snooze 개인 숨김)로 다룬다(R-20~R-27). 각 동작은 `activity_log`에 한 줄을 남긴다.
5. 질문에 답하거나 승인하는 것은 이 스펙의 route가 아니라 5행의 route다. 답이 끝나면 source 행이 pending을 벗어나 다음 읽기에서 카드가 사라진다(`exitRule`).
6. 이슈 중심 inbox는 별개 경로다. `GET /companies/:companyId/inbox/mine`이 "내가 참여한 이슈" + "실패한 run" + "부모 이슈 문맥"을 한 응답으로 준다(R-01~R-05). 이슈 단위 inbox 숨김은 `POST /issues/:id/inbox-archive`다(R-06~R-08).
7. 감독 보조: `/companies/:companyId/search`(R-40~), `/companies/:companyId/dashboard`(R-50~), `/companies/:companyId/activity`·audit(R-60~).

### 1.2 범위·통합 지점

- 제공:
  - inbox 두 경로: (a) 이슈 중심 Mine 스냅샷·archive·읽음 표시, (b) 출처별 attention 카드 피드.
  - 개인 숨김 두 장치: `inbox_dismissals`(itemKey 단위, 구 inbox 및 attention 공용 키 공간)와 이슈 단위 `issue_inbox_archives`.
  - 에이전트가 사람의 inbox를 관리하는 정책(`user_inbox_agent_policies`: open / disabled / allowlist).
  - 회사 검색, dashboard 요약, activity 목록, agent action audit 목록·CSV, sidebar 배지.
- 제외:
  - 질문·승인·결정 카드의 생성과 답변(5행), 이슈 CRUD(3행), 권한 판정 규칙(C2). 여기서는 호출 지점과 거부 결과만 쓴다.
  - UI 페이지 렌더(`ui/src/pages/Inbox.tsx` 등). 단, 서버가 필터하지 않고 UI가 필터하는 규칙은 R-05에 사실로 남긴다.
  - decision 대기열·triage(`decision-queues` route, `decisionQueueService`, `decisionTriage`)와 decision/approval retention(`decision-retention*.ts`, `attention-retention.ts`, `approval-retention.ts`)의 내부 규칙. 카드에 붙는 결과 필드만 R-17에서 다룬다(U-01, U-02).
  - `attention/history` 응답(`decisionHistoryService`)과 `receipts`(`attention-receipts.ts`)의 내부 규칙. route 입력만 R-35에 쓴다(U-03).
  - `recovery-observability` 보고서(`dashboard.ts`의 두 번째 route), 이슈 하위의 `/issues/:id/runs`·`/context-usage`·`/heartbeat-runs/:runId/issues`(run 텔레메트리), `search/extract`(`company-search-extract.ts`).
  - `activity_log` 쓰기 전체 목록. `logActivity` 호출 경계만 R-62에 쓴다.
- 외부 의존: DB(`issue_thread_interactions`, `approvals`, `decisions`, `join_requests`, `issue_recovery_actions`, `issues`, `heartbeat_runs`, `budget_incidents`, `agents`, `activity_log`, `inbox_dismissals`, `issue_inbox_archives`, `user_inbox_agent_policies` 등). 권한: `issueReadSqlCondition`·`projectReadSqlCondition`·`access.decide`(C2). 시계는 서비스 옵션 `now()`가 있으면 그것, 없으면 `Date.now()`.
- 소유 상태·부작용:
  - 이 스펙이 만들고 바꾸는 상태: `inbox_dismissals` 행, `issue_inbox_archives` 행, `user_inbox_agent_policies` 행, `issue_thread_interactions.addresseeUserId/addresseeAgentId`(claim·transfer만), 그리고 위 동작마다 `activity_log` 행.
  - attention 카드 자체는 저장하지 않는다. 매 요청마다 source 행에서 계산하는 파생 뷰다(R-10). 단 `list` 안에서 `decisionQueueService.materializeSeededQueues`(대기열 행 생성)와 `decisionRetentionService.syncItems`(retention 행 동기화)가 읽기 중에 쓰기를 한다(`attention.ts:2733-2737`, `:740`; U-01).

#### actor별 차이 (사람 vs 에이전트)

| 경로 | board(사람) | agent |
|---|---|---|
| `/companies/:id/attention*`(feed·summary·tasks·history·claim·close·transfer) | 허용 | 거부. `assertBoard`가 `board_access_required`를 던진다(R-36) |
| `/companies/:id/inbox/mine` | 허용 | 거부(`assertBoard`) |
| `/companies/:id/inbox-dismissals`(GET/POST/DELETE) | 허용(userId 필요) | 403 `Board authentication required` |
| `POST·DELETE /issues/:id/inbox-archive` | 자기 자신의 inbox만 | `inbox:manage` 판정을 통과하면 대상 user의 inbox(R-07) |
| `GET /agents/me/inbox-lite` | 해당 없음 | 자기에게 할당된 todo·in_progress·blocked 이슈 목록(R-09) |
| `GET /agents/me/inbox/mine?userId=` | 해당 없음 | 지정한 사용자의 Mine 이슈를 에이전트의 read 판정으로 걸러서 반환(R-09) |
| `/companies/:id/users/me|:userId/inbox-agent-policy` | 본인 / 관리자 | `users:manage_permissions` 보유 에이전트만 관리 경로(R-08) |
| dashboard, search, activity, sidebar-badges | 허용 | 허용(회사 접근 + 각자의 판정) |

즉 attention 피드와 개인 숨김은 사람 전용이고, 에이전트가 쓰는 inbox 기능은 "자기 할당 목록 읽기", "대리(responsible user)로 이슈 inbox 아카이브", "사용자 Mine 이슈 읽기" 셋이다.

### 1.3 인터페이스와 데이터 의미

경로 이름은 모두 외부 계약이라 원문 그대로 쓴다.

**Inbox (이슈 중심)**

| 연산 | 입력 → 출력 | 의미·제약 |
|---|---|---|
| `GET /companies/:companyId/inbox/mine` | 쿼리 없음 → `{userId, issues, contextIssues, failureRuns, failureIssueIds, failureError?, contextError?}` | 쿼리 문자열이 하나라도 있으면 400. board user 필수. `Cache-Control: private, no-store`, 동시 요청 한도 초과 시 429 + `Retry-After`(R-01) |
| `POST /issues/:id/inbox-archive` | body `{userId?}`(strict, 기본 `{}`) → archive 행 | 대상 사용자 결정은 R-07 |
| `DELETE /issues/:id/inbox-archive` | 같은 body → 삭제된 행 또는 `{ok:true,userId}` | 행이 없어도 성공 |
| `GET /agents/me/inbox-lite` | → 이슈 요약 배열 | 에이전트 전용(R-09) |
| `GET /agents/me/inbox/mine` | query `{userId(필수), status(기본 INBOX_MINE 6상태)}` | 에이전트 전용(R-09) |
| `GET /companies/:id/sidebar-badges` | → `{inbox, approvals, failedRuns, joinRequests, unreadIssueIds}` | R-30 |
| `GET·POST /companies/:id/inbox-dismissals`, `DELETE …/:itemKey` | R-31 | board user 전용 |
| `GET·PUT /companies/:id/users/me/inbox-agent-policy`, `…/users/:userId/inbox-agent-policy` | `{mode: open|disabled|allowlist, allowedAgentIds}` | 행이 없으면 `{mode:"open", allowedAgentIds:[], materialized:false}`(`inbox-agent-policy.ts:7-27`) |

**Attention**

| 연산 | 입력 → 출력 | 의미·제약 |
|---|---|---|
| `GET /companies/:companyId/attention` | query: `view`(mine/unassigned/company/archived/all, 기본 all), `includeDismissed`, `archived`, `all`, `activitySince/Until`(ISO), `queue`, `sort`(activity/decide), `cursor`, `limit` → `{companyId, generatedAt, totalCount, deskBadgeCount, viewCounts, nextCursor, countsBySourceKind, items, receipts?}` | 정의는 R-14~R-19. `receipts`는 `view=mine`일 때만 붙는다 |
| `GET …/attention/summary` | → 위 응답에서 `items`·`nextCursor` 뺀 요약 | `countsOnly` 모드(전체 스냅샷, 페이지 없음) |
| `GET …/attention/tasks` | → 요약 + `taskIds` | `summaryOnly` 모드. 카드가 걸린 이슈 id 중복 제거 |
| `GET …/attention/history` | strict query(`cursor,limit(1-100),search,outcome,agentId,projectId,sort,since,handledForMe,scope`) | `decisionHistoryService.list`로 위임(R-35) |
| `POST …/attention/:sourceKind/:sourceId/claim` | → `{sourceKind, sourceId, claimedByUserId, alreadyClaimed}` | R-20 |
| `POST …/attention/:sourceKind/:sourceId/close` | body `{mode: withdraw|archive|snooze, reason?, until?, fingerprint?}` strict → `{sourceKind, sourceId, mode, closedByUserId, issueId, until}` | R-22~R-25 |
| `POST …/attention/:sourceKind/:sourceId/transfer` | body `{userId, reason?}` strict → `{sourceKind, sourceId, transferredToUserId, previousAddresseeUserId, alreadyTransferred}` | R-26, R-27 |

`sourceKind`(경로 값)는 `ATTENTION_SOURCE_KINDS` 11종 중 하나여야 하고 `sourceId`는 UUID다(`cardRequest`, `attention.ts:54-66`). 11종 중 `productivity_review`는 읽기만 되는 과거 값이고 카드를 만들지 않는다(C-04).

카드(`AttentionItem`)의 핵심 필드: `id`(`itemId(sourceKind, dedupKey)`), `dismissalKey`(`attention:<dedupKey>`), `sourceKind`, `subject`, `whyNow`, `decisionVerbs`, `inlineResolvable`, `entryRule/exitRule`(사람이 읽는 문장), `severity`, `activityAt/createdAt/updatedAt`, `audience{kind: user|pool|company, userId, reason}`, `stale{reason}`, `required`, `changeFingerprint`, `dismissal{kind, dismissedAt, snoozedUntil, isActive}`, `closeModes`, `obligationKey/LeadId`, `queues`, `shelf/keep/archivedAt`, `decideBy`, `rank`.

**검색**

`GET /companies/:companyId/search` query(모두 선택): `q`(200자 초과분 잘림), `scope`(`all|issues|comments|documents|artifacts|agents|projects`, 기본 all), `limit`(1-50, 기본 20), `offset`(0-200), `status[]`, `displayStatus[]`, `priority[]`, `assigneeAgentId`, `assigneeUserId`(`me` 허용), `projectId`, `labelId`, `updatedWithin`(`^[1-9]\d{0,2}(h|d|w|m)$`), `updatedAfter`, `sort`(`relevance|updated|created|priority`, 기본 relevance). 응답: `{query, normalizedQuery, scope, sort, limit, offset, results[], countsByType, filterOptionCounts, zeroResults, hasMore}`. 잘못된 값은 첫 오류 메시지와 함께 400.

**Dashboard**: `GET /companies/:companyId/dashboard` → `{companyId, agents{active,running,paused,error}, tasks{open,inProgress,blocked,done}, costs{monthSpendCents, monthBudgetCents, monthUtilizationPercent}, pendingApprovals, budgets{activeIncidents, pendingApprovals, pausedAgents, pausedProjects}, runActivity[14일]}`(R-50~R-54).

**Activity**: `GET /companies/:id/activity`, `GET /issues/:id/activity`, `POST /companies/:id/activity`, `GET /companies/:id/audit/agent-actions`, `GET …/audit/agent-actions.csv`(R-60~R-66).

### 1.4 행동 규칙과 남은 질문

#### A. 이슈 중심 inbox (`inbox/mine`, archive, 에이전트 경로)

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `GET /companies/:id/inbox/mine`. board가 아님 / 회사 접근 없음 / 쿼리 문자열 존재 / userId 없음 | 각각 거부(`assertBoard`·`assertCompanyAccess`), 400 `The Mine snapshot does not accept query parameters`, 401. 통과하면 한 요청 안에서 issues·failures·context 세 읽기를 합쳐 반환한다. 같은 요청 키의 동시 읽기는 합쳐지고(`coordinateIssueListGet`), 한도를 넘으면 429 | 코드 확인 |
| R-02 | Mine의 `issues` 선정 | `touchedByUserId = 본인`, `touchedCandidates = "participation"`, `inboxArchivedByUserId = 본인`, 상태 `INBOX_MINE_ISSUE_STATUSES`(backlog, todo, in_progress, in_review, blocked, done), 갱신 시각 내림차순 최대 100건, 루틴 실행 이슈 포함. 모든 이슈는 `issueReadSqlCondition`(본인 read 범위)을 통과해야 한다 | 코드 확인 |
| R-03 | "참여한 이슈"(touched)의 정의 | 아래 중 하나: (a) 본인이 직접 만든 사람 생성 이슈(`createdByAgentId IS NULL`·`createdByUserId` 있음·`originKind ∈ HUMAN_TASK_ORIGIN_KINDS`), (b) 담당자(`assigneeUserId`), (c) 본인 앞으로 pending인 요청(interaction: `pending`·활성·addressee가 본인·addressee 에이전트 없음·`not_creator` 정책이면 생성자가 본인이 아님·이슈가 done/cancelled가 아님), (d) 본인이 actor인 이슈 activity 중 허용 목록(C-01)에 있는 action, (e) 본인이 쓴 "직접 사람 댓글"(에이전트·run·외부 채널 유입이 아닌 것). 허용 목록 밖 action(읽기·미리보기·거부된 요청 audit 등)은 참여로 치지 않는다("fail closed"). 멘션은 (a)~(e)에 없다 | 코드 확인 |
| R-04 | 이슈 단위 inbox archive(`issue_inbox_archives`)의 해제 조건 | 아카이브 행이 있어도 아래 중 하나가 아카이브 시각 이후에 생기면 이슈가 다시 보인다: ask/suggest/confirm 계열 interaction 생성, 본인 앞 pending 요청, `issue.updated`로 상태가 in_review·blocked·done으로 바뀜(이전 상태와 다르고, 아카이브가 이미 완료 이후이면 done은 제외), 다른 사람(에이전트가 아닌 user)의 댓글, 본인을 `](user://<id>)`로 멘션한 댓글. 즉 멘션의 효과는 "이미 Mine에 있던 이슈의 아카이브를 해제"하는 것뿐이고, 멘션만으로 이슈가 Mine에 들어오지는 않는다(C-03) | 코드 확인 |
| R-05 | Mine의 `failureRuns` | 서버는 회사의 최근 run 200건(summary)에서 "에이전트별 최신 run이 failed/timed_out인 것"만 고른다(`latestFailedRunsByAgent`). 이 읽기는 `company_scope:read` 판정이 없으면 이 부분만 403(응답은 `failureError`로 내려가고 issues는 정상 반환). run별 읽기 권한이 없으면 행을 redact한다. **서버는 `responsibleUserId`로 거르지 않는다.** "내 것만" 거르는 `isHeartbeatRunVisibleInMine`은 UI(`Inbox.tsx`)가 적용한다. 실패 run이 가리키는 이슈(`run.issueId`, 없으면 `contextSnapshot.issueId|taskId`)와 이슈의 부모는 `contextIssues`로 100개씩 배치 조회한다. 배치 실패는 `contextError`로 내려가고 전체 요청은 실패하지 않는다. 주 이슈 읽기가 실패하면 전체 실패 | 코드 확인 |
| R-06 | `POST /issues/:id/inbox-archive` 성공 | `issue_inbox_archives`에 (company, issue, user) upsert. 더 늦은 시각의 기존 행이 있으면 덮어쓰지 않고 기존 행을 반환(`setWhere archivedAt <=`). 이슈 행을 `FOR SHARE`로 잠근다. `archivedByActorType`·`archivedByAgentId`·`archivedByRunId`에 누가 했는지 기록하고 `issue.inbox_archived` activity를 남긴다. 이슈가 없으면 404. 별도로, 사람이 이슈를 done으로 바꾸는 업데이트는 같은 트랜잭션에서 그 사람 inbox를 자동 아카이브하고 같은 activity를 남긴다. `DELETE`는 행을 지우고 `issue.inbox_unarchived`를 남긴다(행이 없어도 activity와 `{ok:true}`) | 코드 확인 |
| R-07 | inbox-archive의 대상 사용자와 권한 | board: 항상 본인(userId 없으면 403 `inbox_target_user_unresolved`). agent: `body.userId` 우선, 없으면 `onBehalfOfUserId`; 둘 다 없으면 403. 그 뒤 `access.decide({action:"inbox:manage", scope:{userId}})`가 거부하면 403이고 오류 코드는 `inbox_management_disabled` / `inbox_agent_not_allowed`(`deny_low_trust_boundary` 포함) / `inbox_target_user_unresolved` / `inbox_cross_user_grant_required`(대상이 책임 사용자가 아닐 때)로 나뉜다. 이 판정은 대상 사용자가 회사의 active 멤버여야 하고, 본인 대리면 정책이 `disabled`·allowlist 밖일 때만 막으며, 타인 대상이면 명시 grant(`inbox:manage`, `responsibleUserOnly` 아님) → 대상의 정책(`disabled` 거부 / allowlist / open 허용) → grant 범위 밖이면 거부 순이다(C-13, C2 소유). **route는 이 판정 전에 이슈 `issue:read` 판정을 하지 않고** 회사 접근만 확인한다(U-05) | 코드 확인 |
| R-08 | 정책 관리 `/users/me|:userId/inbox-agent-policy` | 본인 경로는 board user만(`selfUserId`, 아니면 401). 타인 경로는 instance admin·local_implicit board, `users:manage_permissions`를 가진 board user 또는 agent만(아니면 403 `inbox_agent_policy_admin_required`), 대상은 active 멤버여야 함(아니면 404). `allowlist`의 에이전트가 다른 회사 소속이면 422 `inbox_agent_policy_invalid_agents`. `allowlist`가 아니면 목록은 비워 저장. 변경마다 `inbox.agent_policy_updated`를 남긴다(이전 mode 포함). 본인 경로 `PUT`은 에이전트 key로도 `selfUserId`에서 401이다 | 코드 확인 |
| R-09 | 에이전트 inbox | `inbox-lite`: 에이전트 인증 필수(401), 자기 할당 이슈 중 `todo,in_progress,blocked`, read 조건 적용, 기본 한도, 의존성 준비 여부·미해결 blocker·활성 recovery action 포함. worktree 런타임이면 활성화 cutoff 이후 생성분만(armed 아니면 빈 목록). `inbox/mine`: `userId`는 호출자가 임의로 지정하고, 에이전트의 `decideReads` 결과가 허용한 이슈만 반환한다. **이 경로에는 `inbox:manage` 판정이 없다**(U-06) | 코드 확인 |

#### B. attention 카드 피드

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-10 | 카드의 정체 | 저장되지 않는 파생 뷰. 호출 때마다 source 행을 읽어 `AttentionItem`을 만든다. 카드 id는 `itemId(sourceKind, dedupKey)`이고 개인 숨김 키는 `attention:<dedupKey>`다 | 코드 확인 |
| R-11 | 카드가 생기는 출처 9종과 조건 | **approval**: `approvals.status='pending'` (연결 이슈가 있으면 본인이 읽을 수 있어야 함). **issue_thread_interaction**: `status='pending'`, 활성 요청이고 kind가 `suggest_routine`·`propose_responsibility_bar`·`propose_automation`·`propose_dashboard_changes`가 아니며 대시보드 대화 이슈가 아닌 것. 호출 가능한 에이전트가 addressee인 요청은 제외(사람 카드가 아님), 같은 이슈의 pending `request_confirmation`은 최신 하나로 접는다. **decision**: `decisions.status='open'`(기본 500건 상한). **join_request**: `pending_approval`이고 초대와 같은 회사. **recovery_action**: `active`/`escalated`이고 owner가 user·board. **blocker_attention**: blocked 이슈에 사람 소유 `unblockDescriptor`(owner가 board이거나 본인)가 있고 막 blocked로 전이한 것, 또는 terminal blocker가 non-live 상태(stalled/needs_attention). **review**: `in_review`이고 사람 reviewer 단계 / 사용자 담당 / 연결된 pending approval / stalled 중 하나. **failed_run**: 최신 run이 재시도 소진으로 끝났고 같은 이슈·에이전트의 더 새 run이 없음. **budget_alert**: 열린 budget incident가 hard이거나, soft이면 사용률이 85% 이상. **agent_error_alert**: `agents.status='error'`. 각 카드의 `entryRule`/`exitRule` 문장이 조건을 요약한다. 이 중 board 질문·승인·멘션형 출처는 위 approval·interaction·decision뿐이며, **멘션은 카드 출처가 아니다**(2.1) | 코드 확인 |
| R-12 | 카드의 audience(누구에게 보이는가) | `resolveAttentionAudience`: 회사 운영 알림(`companyScoped`: failed_run·budget·agent_error·join_request·board 소유 recovery)은 `company`(budget hard stop은 budget owner에게도 개인 카드 + Company 유지). 그 외 첫 매칭: 명시 addressee → 요청자(`requestedByUserId`) → source owner → 채팅 사용자 → 현재 review 참가자 / 사람 담당자 → 이슈 사슬의 instigator(가장 가까운 사람 생성 조상의 생성자) → 프로젝트 decision owner / 회사 기본 decision owner → 아무도 없으면 `pool`(Unassigned) (C-05). 여기서 정해지는 것은 "어디에 보이나"뿐이고 "누가 답할 수 있나"는 resolver 정책이 따로 정한다 | 코드 확인 |
| R-13 | 접근 필터 | 이 서비스가 거르는 것은 이슈 `readCondition`뿐이다. 연결 이슈를 읽을 수 없으면 approval·interaction·decision·recovery 카드가 빠진다(이슈 없는 approval은 남는다). 명시 addressee가 있는 카드는 addressee 본인(또는 stale 에스컬레이션 후의 소유자/Company)에게만 목록에 나온다. **board 사용자의 역할(viewer 등)·`joins:approve`·budget 권한에 따른 출처 필터는 이 서비스에도 route에도 없다**(U-04) | 코드 확인 (범위: `attention.ts` 전체와 `routes/attention.ts`에서 `decide(`·`canUser(`·`hasPermission(` 검색, 0건) |
| R-14 | view 의미 | `mine`: audience가 본인. `unassigned`: pool. `company`: company(또는 `alsoInCompany`). `all`(기본): 위 모든 것. `archived`: 본인이 숨긴(활성 dismissal) 카드만. mine/unassigned/company/all은 본인이 숨긴 카드를 빼고, `includeDismissed=true`면 포함한다 (C-04). 잘못된 `view`·`sort`·`limit`(정수 아님)은 400 | 코드 확인 |
| R-15 | 개수 | `viewCounts`는 view·날짜·queue 필터와 페이지 적용 전에 센다. 본인이 숨기거나 snooze 중인 카드는 mine/unassigned/company/all에서 빼고 `archived`에서 센다. obligation(R-16)은 lead 하나만 센다. `deskBadgeCount = viewCounts.mine`(날짜 경계 없음) | 코드 확인 |
| R-16 | obligation(한 의무 = 카드 한 장) | 같은 의무에 속한 카드들(approval과 그에 매달린 review, blocked 이슈 카드와 그 이슈의 failed_run 등)은 lead 카드 하나로 묶인다. 근거(evidence) 카드는 lead와 함께 보이고 숨는다. 정렬 후에도 한 obligation은 붙어 있다 | 코드 확인 |
| R-17 | 개인 숨김의 복귀 규칙 | 카드마다 `changeFingerprint = hash(sourceKind, 중요 내용) + (viewer에게 향하는가 ? ".me" : ".other")`. dismissal에 저장된 fingerprint가 있으면: 해시가 다르면 복귀, 해시가 같아도 "남에게 갔다가 viewer에게 오게 됨"이면 복귀, 그 외 숨김 유지. fingerprint가 없는 옛 행은 `dismissedAt >= activityAt`일 때만 숨김. snooze는 `snoozedUntil`이 미래이고 위 조건이 `false`가 아닐 때만 숨김 (C-06). 별개로 `decisionTriage.snoozedUntil`(미래면)·retention `archivedAt`이 있으면 기본 목록에서 빠진다(`archived=true`면 반대)(U-01, U-02) | 코드 확인 |
| R-18 | stale·에스컬레이션 | `done`/`cancelled` 이슈의 카드와 만료가 80% 지난 decision과 30일 변화 없는 카드와 7일 넘게 주인 없는 pool 카드는 `stale`로 라벨된다. 주인 없는 pool 카드가 7일 지나면 Company로, **필수 카드**(approval·governed 요청)가 사용자에게 30일 머물면 escalation owner(프로젝트 → 회사 기본 decision owner), 없으면 Company로 옮겨진다. 카드는 사라지지 않고 상태도 바뀌지 않는다 (C-05) | 코드 확인 |
| R-19 | 정렬·페이지 | `sort=activity`(기본): `activityAt` 내림차순 → severity → source 순위 → dedupKey. `sort=decide`: decideBy(today/this_week/날짜) → whenever → 미지정 순, 이어서 expiresAt·severity. 페이지 `limit` 1~100(기본 50), cursor가 현재 필터 결과에 없으면 400. `all=true`는 `queue` 없이도 route에서 허용되며 cursor·limit과 함께 쓰면 400. 서비스 직접 호출의 `all`은 queue가 없으면 400(`allowUnscopedAll` 없을 때) | 코드 확인 |
| R-35 | `attention/history`와 `receipts` | `history`는 strict query 검증 후 `decisionHistoryService.list`로 위임한다. `view=mine` 피드 응답에만 `receipts`(다른 사람이 내 카드를 처리/취소/이관했다는 영수증, 활동 로그 `details.receipt`에서 읽음, 별도 테이블 없음)가 붙는다 | 코드 확인(route), 미확인(내부, U-03) |
| R-36 | board 전용 | attention 모든 route는 `assertCompanyAccess` 후 `assertBoard`다. 에이전트는 `board_access_required`. `req.actor.userId`가 없으면 403 `Board user context required` | 코드 확인 |

#### C. claim · close · transfer

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-20 | claim 대상 | `ATTENTION_CLAIMABLE_SOURCE_KINDS = ["issue_thread_interaction"]`만. 그 외 sourceKind는 422 `This card has no addressee to claim`. `userId`는 로그인 사용자여야 함(아니면 403). claim·transfer 공통으로 board user여야 하고(아니면 403), 이슈 read 조건과 `issue:mutate` 판정을 통과해야 한다(못 찾으면 404, 쓰기 권한 없으면 403) | 코드 확인 |
| R-21 | claim 처리 | 트랜잭션 안에서 이슈 행·interaction 행을 `FOR UPDATE`로 잠근다. pending이 아니면 409 `Already answered`(`attention_already_closed`, 누가 처리했는지 포함). 이미 내가 addressee면 `alreadyClaimed:true`(활동 기록 없음). 다른 사람이 addressee거나 audience가 이미 user면 409. addressee가 에이전트이고 그 에이전트가 아직 호출 가능하면 409(멈춘 에이전트의 요청만 claim 가능). 통과하면 `addresseeUserId = 나`, `addresseeAgentId = null`로 쓰되 `status=pending ∧ addresseeUserId IS NULL` 조건부 update라서 동시에 두 사람이 claim하면 한 명만 성공하고 다른 쪽은 409. 성공하면 `attention.claimed` activity | 코드 확인 |
| R-22 | close 모드 | `closeModes`: withdraw 가능한 것은 interaction·decision·approval(단 `hire_agent` 승인은 제외, reject해야 함). 모든 카드가 archive·snooze 가능(`productivity_review`는 없음). withdraw 불가 소스에 withdraw를 요청하면 422 `attention_close_mode_unsupported`와 가능한 mode 목록 (C-07) | 코드 확인 |
| R-23 | close 입력 | body strict. `snooze`는 `until`(오프셋 있는 ISO, 미래) 필수, 다른 mode에 `until`이 있으면 422. `withdraw`에 `fingerprint` 불가. `reason`은 최대 4000자(trim 후 빈 문자열은 null) | 코드 확인 |
| R-24 | withdraw | 소스 소유자의 취소 흐름을 실행한다: interaction → `withdrawIssueThreadInteractionAndNotify`, approval → `cancelApprovalAndNotify`, decision → `decisions.cancel`. 이 흐름이 자기 activity를 남기고 에이전트를 깨운다(5행 몫). 처리 전에 "원래 누구 앞이었는지"를 읽어 영수증(`handledFor`)을 details에 담는다. 두 사람이 동시에 처리하면 먼저 한 쪽이 이기고 다른 쪽은 409 "Already answered by …" | 코드 확인 |
| R-25 | archive·snooze | 카드를 본인의 `view=all, includeDismissed` 피드에서 찾는다(못 찾고 소스가 이미 닫혔으면 409, 아니면 404). obligation evidence 카드면 lead 카드의 키로 숨긴다. `closeModes`에 없는 mode면 422. fingerprint는 요청값 또는 카드의 현재 값. `inbox_dismissals`에 upsert(키 `attention:…`) 하고 소스는 그대로 열려 있어 다른 사람에게는 계속 보인다. 모든 close(세 mode)는 `attention.closed` activity를 한 줄 남긴다(entity는 이슈가 있으면 issue, 없으면 company) | 코드 확인 |
| R-26 | transfer 대상·권한 | interaction만(`ATTENTION_CLAIMABLE_SOURCE_KINDS`, 아니면 422). 현재 addressee가 다른 사람이면 호출자는 본인이 addressee이거나 `attention:route` 판정(회사 owner/admin, instance admin)을 통과해야 한다(아니면 403). 채팅 질문(`ask_user_questions`에 대화 에이전트·사용자가 있는 것)은 채팅 소유자에게 고정이라 422. 수신자는 그 이슈를 읽을 수 있어야 하고(아니면 422) 자기 resolver 정책·review 규칙을 만족해야 한다 | 코드 확인 |
| R-27 | transfer 처리 | 대상이 이미 addressee면 `alreadyTransferred:true`(활동 기록 없음). 잠근 뒤 읽은 addressee가 관찰값과 다르면 409. addressee 에이전트가 호출 가능하면 409. 조건부 update(이전 addressee 비교-후-설정)라서 동시 라우팅은 한 명만 성공. 성공하면 `attention.transferred` activity에 이전 addressee, reason, 영수증을 담는다(같은 사람에게 돌려보내는 경우 영수증 없음) | 코드 확인 |

#### D. 레거시 inbox 키·배지

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-30 | `GET sidebar-badges` | 회사 접근 필요. `inbox = 처리 가능한 approval 수(pending·revision_requested, 읽기 조건 적용, 본인 dismissal 제외) + 실패 run 수 + 처리 가능한 join request 수 + 안 읽은 참여 이슈 수`. 실패 run: 회사 최근 200건에서 에이전트별 최신 run이 failed/timed_out이고, board user면 `responsibleUserId`가 본인인 것(local-board는 미지정 포함), 에이전트 actor는 `onBehalfOfUserId`. dismissal은 `dismissedAt >= 항목 갱신시각`이면 숨김, snooze 중이면 숨김. join 수는 `joins:approve` 보유자에게만 중복 인간 요청을 접어서 센다. attention 피드와 별개의 계산이다 | 코드 확인 |
| R-31 | `inbox-dismissals` | board user만(아니면 403). `itemKey`는 `^(approval|join|run|attention):.+$`. `kind=dismiss`는 `snoozedUntil` 금지, `snooze`는 미래 ISO 필수. `fingerprint`는 `attention:` 키에만. POST는 (company, user, itemKey) upsert로 201과 `inbox.dismissed|snoozed` activity. 같은 키로 fingerprint 없이 다시 숨기면 옛 fingerprint를 지운다. DELETE는 행이 있었을 때만 `inbox.restored`를 남기고 항상 204. 실행 주체가 agent여도 위의 board 검사로 막힌다 | 코드 확인 |

#### E. 검색

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-40 | 검색 입구 | `assertCompanyAccess` → `company_scope:read` 판정 실패 시 403 `Company search is outside this actor's authorization boundary` → 쿼리 검증(400) → `assigneeUserId=me`는 board user만(아니면 403, user id로 치환) → 속도 제한 → 검색. 속도 제한은 회사·actorType(agent/board)·actorId별 60초 창 60회, 프로세스 메모리 안 구현이고 초과 시 429 + `Retry-After`, 모든 응답에 `X-RateLimit-Limit/Remaining`. 검증에 실패한 요청은 한도를 소모하지 않는다 | 코드 확인 |
| R-41 | 대상과 권한 필터 | 대상은 이슈(제목·식별자·설명)·댓글·문서·artifact(work product)·agent·project. 이슈 계열과 artifact는 `issueReadSqlCondition`(호출자 read 범위), project는 `projectReadSqlCondition`과 `archivedAt IS NULL`을 적용한다. **agent 결과는 같은 회사의 모든 에이전트이며(이름·role·title·capabilities 텍스트 일치) read 필터가 없다**(U-07). `scope`는 결과 종류를 좁히고 `countsByType`은 종류별 개수다 | 코드 확인 |
| R-42 | 빈 검색 | 검색어가 없고 이슈 전용 필터(`status`·`displayStatus`·`priority`·`assigneeAgentId`·`assigneeUserId`·`projectId`·`labelId`·`updatedWithin|After`)도 없으면 빈 결과(`results:[]`, 개수 0)를 200으로 돌려준다. 검색어가 없어도 이슈 전용 필터가 있으면 이슈를 필터만으로 나열하되 `comments`·`documents` scope는 빈 결과다. agent·project·artifact는 검색어가 있고 이슈 전용 필터가 없을 때만 나온다 | 코드 확인 |
| R-43 | 정렬·페이지·zero result | `sort`: relevance(점수 → 갱신 → id), updated, created, priority(critical→low). `limit`·`offset`은 R-40 범위이고, 결과는 `offset + limit + 1`까지만 가져와 `hasMore`를 만든다. 필터 때문에 0건이면 `zeroResults{unfilteredTotal, loosenSuggestions[{filter, values, resultCount, additionalCount}]}`를 준다(필터 하나씩 풀었을 때의 개수, 추가 개수 내림차순) | 코드 확인 |

#### F. dashboard

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-50 | 입구 | `GET /companies/:id/dashboard`는 `assertCompanyAccess`만 한다(보드·에이전트 모두). 회사가 없으면 404. `company_scope:read` 판정이 **없다**(activity·search와 다름)(U-08). DB 일시 끊김은 읽기 쿼리별로 재시도한다 | 코드 확인 |
| R-51 | `agents` | 상태별 개수. `idle`은 `active`에 합산. 키는 active·running·paused·error 네 개(그 외 상태는 별도 키로 덧붙음) | 코드 확인 |
| R-52 | `tasks` | `executionIssueCondition`에 맞는 이슈만. `open` = done·cancelled 제외 전부, `inProgress`, `blocked`, `done` | 코드 확인 |
| R-53 | `costs`·`budgets`·`pendingApprovals` | `monthSpendCents`는 UTC 달 시작~지금의 `cost_events.costCents` 합. `monthBudgetCents`는 회사 월 예산, 사용률은 예산 > 0일 때만 `(지출/예산)×100`(소수 둘째 자리, 아니면 0). `pendingApprovals`는 회사의 `approvals.status='pending'` 개수(읽기 조건 없음). `budgets`는 `budgetService.overview`의 열린 incident 수·승인 대기 수·정지된 agent·project 수 | 코드 확인 |
| R-54 | `runActivity` | 최근 14개 UTC 날짜 버킷(오래된 날짜부터, 오늘 포함)별 run 집계. `succeeded`는 succeeded. `failed`/`timed_out`는 재시도 체인의 후손 중 성공이 있으면(`recovered`) `recovered`, 아니면 `failed`(+`failedByErrorCode`, 코드 없으면 `unknown`). `interrupted`도 recovered이면 `recovered`, 아니면 `other`. 나머지는 `other`. `total`은 모두 합. 체인 탐색은 14일 창 안으로 제한 (C-08) | 코드 확인 |

#### G. activity

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-60 | `GET /companies/:id/activity` | 회사 접근 + `company_scope:read`(실패 403). 필터 `agentId`·`entityType`·`entityId`, `limit`(기본 100, 최대 500, 비숫자는 100, 최소 1). `createdAt` 내림차순. 이슈 entity 행은 보이는 이슈이고 호출자가 읽을 수 있을 때만, `case` entity는 case 읽기 조건이 있을 때만, 스킬 activity는 skill 접근 조건을 통과해야 한다. 응답에 `actorName`을 붙인다 | 코드 확인 |
| R-61 | `GET /issues/:id/activity` | 이슈가 호출자 회사 것이 아니면 404, 이슈 `issue:read` 거부면 403. `view=recent`는 50건, 기본은 전체. `view=comment-inputs`는 `commentIds`(최대 100 UUID)로 댓글 입력 사실만 반환 | 코드 확인 |
| R-62 | activity가 만들어지는 경계 | 단일 관문이 아니다. 대부분 route·service가 변경 직후 `logActivity`(DB 기록 + `activity.logged` live event + 매핑되는 plugin event)를 **명시적으로 호출**한다. 서버 코드에 비테스트 `logActivity(` 호출 725곳(routes 386, services 313, modules 26)이 있고 `persistActivity` 직접 호출 119곳, `activityLog`에 직접 insert하는 곳도 있다(`auth.ts` 등). 즉 "이 동작이 기록된다"는 호출 지점 하나하나의 사실이다. 이 스펙의 동작 중 기록되는 것: `attention.claimed|closed|transferred`, `inbox.snoozed|dismissed|restored`, `inbox.agent_policy_updated`, `issue.inbox_archived|inbox_unarchived`, `issue.read_marked|read_unmarked`, `audit.exported`(조회는 기록하지 않음) | 코드 확인 |
| R-63 | `logActivity` 처리 | (1) details를 `sanitizeRecord`로 비밀값 제거하고, 설정(`censorUsernameInLogs`)이 켜져 있으면 현재 사용자 이름을 가린다. (2) `responsibleUserId`를 override → actor가 user면 그 id → run의 `responsibleUserId` → 이슈의 `responsibleUserId`/`createdByUserId` → agent API key의 값 → 회사 `defaultResponsibleUserId` 순으로 정한다. (3) 행 insert(이슈 entity면 트랜잭션 안에서 delivery 알림을 먼저 건다). (4) `postCommitPublications`를 넘기면 live event 발행을 미루고, 아니면 즉시 발행 | 코드 확인 |
| R-64 | `POST /companies/:id/activity` | board 전용. body `{actorType(기본 system), actorId, action, entityType, entityId, agentId?, details?}`. `details`만 `sanitizeRecord`. `activityService.create`로 직접 insert해서 `responsibleUserId` 해석·live event·plugin event가 없다 | 코드 확인 |
| R-65 | `GET /companies/:id/audit/agent-actions` | `actorScope`(기본 `agents`). `agents`: board + (local_implicit·instance admin·`audit:view_agent_actions`)만, 검증보다 권한 검사가 먼저. 에이전트 actor(`agentId` 있는 행)만 반환, `accessTier:"full"`. `all`: `company_scope:read`만 필요. 권한이 없으면 attribution 필터(`agentId`·`responsibleUserId`·`runId`, case가 아닐 때 entityType·entityId·action·actorType·from·to)를 쓰면 403이고, 결과의 `agentId`·`runId`·`responsibleUserId`·`details`를 null로 지우며 `accessTier:"basic"`. 쿼리: `limit` 1~200(기본 50), `cursor`(createdAt+id, base64url, 잘못되면 400), `action`은 접두 일치, 정렬은 createdAt·id 내림차순 | 코드 확인 |
| R-66 | CSV export | 항상 `audit:view_agent_actions` 수준(`assertAgentAuditPermission`, `actorScope=all`이어도). `cursor`·`limit`은 무시하고 200건씩 최대 10,000행을 모은다. 응답 `text/csv`, 파일명 `agent-audit-<companyId>.csv`, 열 13개(C-11), 줄 끝 CRLF, `= + - @ \t \r`로 시작하는 셀은 앞에 `'`를 붙이고 `, " \r \n`이 있으면 따옴표로 감싼다. 내보내기 자체를 `audit.exported`(형식·행 수·`truncated`·필터)로 기록한다 | 코드 확인 |

- 불변식: attention 카드는 어떤 close·claim·transfer·dismiss에도 source 행을 삭제하지 않는다(소스를 바꾸는 것은 withdraw뿐이고 그것은 소유자의 취소 흐름이 한다). 개인 숨김은 본인에게만 적용된다. `inbox_dismissals`와 `issue_inbox_archives`는 서로 독립이다(R-04, R-25).
- 미결정: 아래 표.

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-17, 1.2 | `decisionRetentionService.syncItems`가 `archivedAt`·`keep`을 정하는 규칙(기본 90일 `DEFAULT_DECISION_ARCHIVE_DAYS`, shelf 30일)과 `attention-retention.ts`·`approval-retention.ts`의 sweep이 무엇을 언제 닫는가 | `archived=true` 목록과 기본 목록에서 빠지는 시점을 재현할 수 없다 | `decision-retention.ts`, `decision-retention-sweep.ts`, `attention-retention.ts` 열람 |
| U-02 | R-17, R-19 | `decisionTriage`(`decideBy`·`snoozedUntil`)를 누가 어떻게 설정하는가(`decision-queues` route) | `sort=decide` 순서와 triage snooze가 어디서 채워지는지 모름 | `server/src/routes/decision-queues.ts`와 `decisionQueueService` 열람 |
| U-03 | R-35 | `attentionReceiptService.list`의 선택 규칙(받는 사람 판정, `RECEIPT_LIMIT=20`, `ATTENTION_RECEIPT_DAYS`, outcome 종류)과 `decisionHistoryService.list` | `receipts`·`history` 응답을 재현할 수 없다 | `attention-receipts.ts` 본문, `decision-history.ts` 열람 |
| U-04 | R-13 | attention 피드가 viewer 역할·`joins:approve`·budget 권한과 무관하게 join_request·budget_alert·failed_run·agent_error 카드를 모든 board 멤버에게 보이는 것이 의도인가 (`all`·`company` view에서) | 권한 낮은 멤버에게 회사 운영 정보가 노출되는 범위 | 다른 미들웨어(`app.ts` 등록 순서, 회사 멤버 role 가드)와 `attention-close.test.ts`·`attention-service.test.ts` 사례 확인 |
| U-05 | R-07 | `POST·DELETE /issues/:id/inbox-archive`가 이슈 `issue:read` 판정 없이 회사 접근만으로 (board가) 아카이브 행을 만들 수 있는데, private 이슈에서도 같은가 | 읽을 수 없는 이슈 id에 대해 행 생성·`issue.inbox_archived` activity가 남는지 | `getAccessibleResource`와 `svc.getById`가 private 이슈를 가리는지, `inbox-archive-routes.test.ts` 사례 확인 |
| U-06 | R-09 | `GET /agents/me/inbox/mine?userId=`가 `inbox:manage` 판정 없이 임의 사용자의 참여 이슈 집합을 에이전트 read 판정만으로 반환해도 되는가 | 타 사용자의 참여 이력이 read 가능한 이슈 범위 안에서 에이전트에 노출 | 에이전트 inbox 계약 문서·테스트(`inbox-mine-routes.test.ts` 등) 확인 |
| U-07 | R-41 | agent 검색 결과에 `agent:read` 류 판정이 없는 것이 의도인가(`status` 무시, terminated 포함) | 에이전트 목록 노출 범위 | `assertAgentReadAllowed` 사용 위치와 `company-search-service.test.ts` 확인 |
| U-08 | R-50 | dashboard가 `company_scope:read` 판정 없이 회사 접근만으로 열리는 것이 의도인가(low-trust 경계 actor 포함) | 경계가 좁은 actor에 회사 집계가 노출되는지 | C2 스펙의 `company_scope:read` 적용 범위와 `dashboard-service.test.ts` 확인 |
| U-09 | R-43 | `parseTaskSearch`(토큰화, 최대 8토큰, 접두/퍼지 규칙)와 `taskSearchScore` 알고리즘 | relevance 순서·매칭 필드를 재현할 수 없다. 필터·scope·권한·페이지 규칙은 영향 없음 | `server/src/services/task-search.ts`, `company-search-service.test.ts` 확인 |

- 확인 한계: 실행·DB 없이 코드만 읽었다. SQL 조건(R-03, R-04, R-54)은 구문으로 읽었고 실행 결과는 보지 않았다. UI가 attention 응답을 어떻게 쓰는지(Mine / For you 탭 구성)는 보지 않았다.

### 1.5 필수 코드 참조

라이선스: overview 1절을 따른다(인용 가능 여부는 구현자가 확인).

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `server/src/services/issue-participation.ts:10-63` `ISSUE_USER_PARTICIPATION_ACTIVITY_ACTIONS` | Mine "참여" 판정에 쓰는 activity action 허용 목록(목록 밖은 참여 아님) | R-03 |
| C-02 | `server/src/services/issue-participation.ts:80-177` `humanCreatedIssueCondition`, `directHumanCommentCondition`, `pendingUserRequestRowCondition`, `userParticipationActivityCondition`, `touchedByUserCondition` | 참여 이슈 SQL 정의(사람 생성·직접 댓글·pending 요청·사용자 activity) | R-03 |
| C-03 | `server/src/services/issues.ts:3133-3195` `inboxVisibleForUserCondition` | 이슈 inbox archive가 풀리는 4가지 조건(요청 생성, pending 요청, 상태 전이, 타인 댓글·멘션) | R-04 |
| C-04 | `server/src/services/attention.ts:1359-1380` `audienceMatchesView`, `packages/shared/src/types/attention.ts:8-21` `ATTENTION_SOURCE_KINDS`, `:288`, `:306`, `:328` | view 매칭, source 11종, 개인 view 목록, claim 가능 source, close mode | R-12, R-14, R-20, R-22 |
| C-05 | `server/src/services/attention.ts:1325-1357` `resolveAttentionAudience`, `:1384-1495` stale·escalation 상수와 `resolveAttentionStale`·`escalateStaleAudience` | audience 6단계 순서와 stale/에스컬레이션 규칙(30일·7일·80%) | R-12, R-18 |
| C-06 | `server/src/services/attention.ts:215-243` `activeDismissalState`, `:1404-1438` `attentionChangeFingerprint`·`dismissalCoversChange` | 개인 숨김이 유지·복귀되는 규칙 | R-17 |
| C-07 | `server/src/services/attention.ts:432-441` `attentionCloseModes` | close 가능 mode 계산 | R-22 |
| C-08 | `server/src/services/dashboard.ts:59-88`(agent·task 집계), `:114-190`(recovered run SQL과 버킷 분류) | dashboard 집계 규칙 | R-51, R-52, R-54 |
| C-09 | `server/src/services/attention.ts:1689-1709` `lockAttentionRoutingSource` | claim·transfer 공통 잠금·권한 준비(board user, read, `issue:mutate`, 행 `FOR UPDATE`) | R-20, R-26 |
| C-10 | `packages/shared/src/heartbeat-inbox.ts:1-17` | Mine 실패 run 선정(`latestFailedRunsByAgent`)과 UI 쪽 본인 필터 `isHeartbeatRunVisibleInMine` | R-05, R-30 |
| C-11 | `server/src/routes/activity.ts:20-95` | CSV 열 목록·셀 escape·행 상한·CRLF | R-66 |
| C-12 | `server/src/routes/inbox-dismissals.ts:8-40` `ITEM_KEY_RE`, `inboxDismissalSchema` | itemKey 형식과 dismiss/snooze/fingerprint 검증 | R-31 |
| C-13 | `server/src/services/authorization.ts:2456-2595` `inbox:manage` 분기 | 에이전트의 inbox 관리 판정 순서(C2 소유, 결과 reason만 이 스펙이 사용) | R-07 |
| C-14 | `packages/shared/src/constants.ts:215-223` `INBOX_MINE_ISSUE_STATUSES` | Mine 상태 목록 6개 | R-02 |

### 1.6 수락 사례

출처: 모두 구현에서 도출(원본 테스트 미열람; 파일명 존재만 확인).

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | board가 `GET /inbox/mine?limit=5` | 400 `The Mine snapshot does not accept query parameters` |
| T-02 | R-03, R-04 | A가 이슈 X를 만들지 않고 단지 열람만 함(`issue.read_marked`만 있음) | X는 A의 Mine에 없다. A가 X에 직접 댓글을 쓰면 들어온다 |
| T-03 | R-04 | A가 X를 inbox archive한 뒤, 다른 사용자가 X에 댓글 | X가 A의 Mine에 다시 나타난다. 에이전트의 댓글이면 나타나지 않는다 |
| T-04 | R-04 | A가 archive한 뒤 에이전트가 댓글에서 `](user://A)`로 A를 멘션 | 멘션은 에이전트 댓글이어도 `POSITION(...)` 조건에 걸려 X가 다시 나타난다(작성자 조건이 `OR`로 묶여 있음, `issues.ts:3180-3187`) |
| T-05 | R-07 | 에이전트(책임 사용자 U)가 `POST /issues/X/inbox-archive` 본문 `{}` | U의 정책이 `disabled`면 403 `inbox_management_disabled`. 그 외에는 U의 inbox에 아카이브, details에 `targetResolvedFrom:"responsible_user"` |
| T-06 | R-07 | 에이전트가 body `{userId: V}`(V는 책임 사용자가 아님), V에 정책 행 없고 grant 없음 | 403 `inbox_cross_user_grant_required`(`deny_missing_grant`) |
| T-07 | R-11, R-12 | pending `ask_user_questions` interaction에 addressee 없음, 이슈 담당자 없음, 사람 생성 조상 없음, 기본 decision owner 없음 | 카드는 `audience.kind=pool`이라 `view=unassigned`에만 나온다. 7일이 지나면 Company로 이동 |
| T-08 | R-21 | 같은 카드를 두 사람이 동시에 claim | 한 명만 200(`alreadyClaimed:false`), 다른 쪽은 409 |
| T-09 | R-22, R-24 | `hire_agent` approval 카드에 `close` mode `withdraw` | 422 `attention_close_mode_unsupported`(`closeModes:["archive","snooze"]`) |
| T-10 | R-17 | 본인이 카드를 archive(fingerprint `h.me`). 이후 approval payload가 바뀌어 해시가 달라짐 | 카드가 mine에 복귀. 해시는 그대로이고 담당만 남에게 갔다 다시 나에게 오면(`h.other`→`h.me`) 역시 복귀 |
| T-11 | R-18 | pool 카드가 8일간 변화 없음 | `stale.reason="unowned"`이고 audience는 company |
| T-12 | R-40 | 같은 agent key가 60초 안에 61번 검색 | 61번째는 429 + `Retry-After`, 앞선 60번은 `X-RateLimit-Remaining` 감소 |
| T-13 | R-42 | `GET /search?q=` (필터 없음) | 200, `results:[]` |
| T-14 | R-54 | 어제 run A가 `failed`, 그 retry run B가 `succeeded` | 어제 버킷에서 A는 `recovered`로 세고 `failed`·`failedByErrorCode`에는 들어가지 않는다 |
| T-15 | R-65 | `audit:view_agent_actions` 없는 board가 `actorScope=all&agentId=…` | 403 `Audit filters require permission: audit:view_agent_actions` |
| T-16 | R-66 | action 값이 `=cmd`인 행 | CSV 셀은 `'=cmd`로 나온다 |
| T-17 | R-31 | `POST /inbox-dismissals` `{itemKey:"foo:1"}` | 400(`Unsupported inbox item key`) |

## 2부. 근거

### 2.1 요구사항별 근거 feature map

| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `server/src/routes/issues.ts:8655-8722` `router.get(".../inbox/mine")`, `server/src/services/inbox-mine-read.ts:20-77` `readInboxMine` | 진입점에서 호출 경로까지 읽음. 동시성 코디네이터 내부(`coordinateIssueListGet`)는 미열람 |
| R-02 | `issues.ts:8667-8672` `listFilters`, C-14, `issues.ts:6717-6779`·`:8618-8690` (touched·archive 필터 적용) | 코드 확인 |
| R-03 | C-01, C-02, `issues.ts:3091-3127` `mineParticipationIssueIds`(UNION 4갈래가 `touchedByUserCondition` 분기와 같다고 주석) | SQL을 구문으로 읽음. "멘션 없음"은 부재 주장: `grep -rn "user://" server/src packages/shared/src --include='*.ts'`(테스트 제외)에서 `issues.ts:3186`(archive 해제)와 `realtime/task-toast-eligibility.ts:40`(UI 토스트)만 나옴. 동적 문자열·플러그인 경로로 멘션을 inbox에 넣는 곳은 못 찾음(`server/src`, `packages/shared/src` 범위, 놓쳤을 가능성: `ui/`, `packages/plugins` 미검색) |
| R-04 | C-03 | SQL 구문 판독. 완료 이후 아카이브 예외 조건(`completedAt`)까지 확인 |
| R-05 | `issues.ts:8683-8714`(loadFailures), C-10, `ui/src/pages/Inbox.tsx:1561` | 서버가 responsibleUser로 거르지 않는다는 것은 `issues.ts:8685-8700`에 해당 필터가 없음으로 확인. 부재 주장: `grep -rn isHeartbeatRunVisibleInMine server/src ui/src packages`에서 서버 사용처 0건 |
| R-06 | `server/src/services/issues.ts:8456-8531` `archiveInbox`, `:9152-9168` `unarchiveInbox`, `:12625-12670` 사람의 done 처리 자동 아카이브, `routes/issues.ts:12743-12830` | 코드 확인. 자동 아카이브의 정확한 상위 경로(`update`)는 해당 분기만 읽음 |
| R-07 | `routes/issues.ts:12678-12741` `resolveInboxArchiveTarget`, C-13 | `decide` 내부는 C2 소유. 이 스펙은 reason→오류 코드 매핑만 인용 |
| R-08 | `server/src/routes/inbox-agent-policy.ts:7-103`, `services/inbox-agent-policy.ts:7-58` | 코드 확인. `PUT …/me`를 에이전트 key로 호출하면 `selfUserId`가 401을 던지는 것은 구문 판독 |
| R-09 | `server/src/routes/agents.ts:4187-4256` `inbox-lite`, `inbox/mine`; `packages/shared/src/validators/agent.ts:249-252` | worktree 활성 상태 해석(`resolveWorktreeRunExecutionActivationState`)은 미열람 |
| R-10 | `attention.ts:481-519` `createItem`, `:416-418` `itemId` | 코드 확인 |
| R-11 | `attention.ts:1760-1967`(approval·interaction), `:1969-2032`(decision), `:2034-2098`(join), `:2100-2170`(recovery), `:2174-2322`(blocker), `:2325-2448`(review), `:2451-2527`(failed run), `:2529-2597`(budget), `:2599-2655`(agent error); `attention-source-eligibility.ts`(`requiresReviewAttention`, `terminalBlockerRequiresAttention`, `collapsePendingConfirmationsToNewest`, `ATTENTION_BUDGET_WARNING_PERCENT=85`) | 출처별 `entryRule` 문자열과 쿼리를 대조. blocker·review의 세부 판정 함수(`isProspectiveBlockedTransition`, `listReviewAttention`, `listAttentionExhaustedRuns`)와 `evaluateAgentInvokability`는 이름·반환 사용만 확인했고 내부는 미열람(8행 호출 가능성은 다른 스펙 몫). "9종/멘션 아님"은 부재 주장: `sourceKind: "` 검색(`attention.ts`)에서 위 9곳만 나옴. `attention.ts` 안에서 `user://`·`mention` 검색 0건. 범위: `server/src/services/attention*.ts` |
| R-12 | C-05, `attention.ts:1250-1322`, `:2658-2713` 후처리 | 코드 확인. instigator 조회(`resolveIssueAudienceContextMap` `:1590`)는 시그니처·주석만 |
| R-13 | `attention.ts:1716-1724`(readCondition), `:938-1030` `issueSummaryMap`, `:2703-2711` addressee 비공개 | 부재 주장 확인: `sed`로 `attention.ts:1716-2750`에서 `authoriz|decide(|canUser|hasPermission|joins:approve|company_scope` 검색 0건, `routes/attention.ts` 전체에도 `decide(`·`canUser` 없음. 놓침 가능성: `app.ts`의 상위 미들웨어, `auth.ts`의 board 역할 제한은 이 검색 밖(U-04) |
| R-14 | C-04, `attention.ts:2752-2778`, `routes/attention.ts:109-153` | 코드 확인 |
| R-15 | `attention.ts:2781-2802` | 코드 확인 |
| R-16 | `attention.ts:1500-1588` `assignAttentionObligations`·`keepObligationsTogether`, `:2753-2755` | 선택 규칙의 세부(`obligationLeadRank`)는 이름만. 구현자는 `:1500-1588`을 보라 |
| R-17 | C-06, `attention.ts:2715-2729`, `:740-753`(`shelf`, `keep`, `archivedAt`) | retention 내부는 미열람(U-01) |
| R-18 | C-05 | 코드 확인 |
| R-19 | `attention.ts:521-529`, `:597-621`, `:2804-2832`, `routes/attention.ts:109-153` | 코드 확인 |
| R-35 | `routes/attention.ts:84-107`, `:152-155` | 내부 미열람(U-03) |
| R-36 | `routes/attention.ts:54-66`, `:68-82`, `authz.ts:168-172` `assertBoard` | 코드 확인 |
| R-20 | `attention.ts:2912-2930`, C-09, `packages/shared/src/types/attention.ts:306` | 코드 확인 |
| R-21 | `attention.ts:2931-2986`, `routes/attention.ts:162-194` | 코드 확인. `assertInteractionRoutingRecipientAllowed`(resolver 정책)는 이름만 |
| R-22 | C-07, `attention.ts:3042-3071` `withdrawTarget`, `:3174-3187` `WITHDRAW_UNSUPPORTED_TEXT` | 코드 확인 |
| R-23 | `packages/shared/src/validators/attention.ts:11-43` | 코드 확인 |
| R-24 | `routes/attention.ts:203-262`(withdraw 분기) | 각 취소 함수 내부는 5행 몫 |
| R-25 | `attention.ts:2989-3040` `hideForUser`, `routes/attention.ts:262-289` | 코드 확인 |
| R-26 | `attention.ts:3091-3158`, `authorization.ts:2064`, `:2102-2110` `attention:route` | 코드 확인 |
| R-27 | `attention.ts:3118-3192`, `routes/attention.ts:290-343` | 코드 확인 |
| R-30 | `server/src/services/sidebar-badges.ts:27-136`, `routes/sidebar-badges.ts:28-104` | 코드 확인. UI의 inbox 탭 구성은 범위 밖 |
| R-31 | C-12, `server/src/services/inbox-dismissals.ts:7-80`, `routes/inbox-dismissals.ts:42-142` | 코드 확인 |
| R-40 | `routes/issues.ts:8342-8393`, `:2174-2187` `companySearchRateLimitActor`, `company-search-rate-limit.ts:1-60`, `validators/search.ts:136-195` | 속도 제한이 프로세스 로컬(Map)이라는 것은 구현에서 확인 |
| R-41 | `company-search.ts:554-566`, `:902-1043`(agents·projects·artifacts), `:1034-1043`, `routes/issues.ts:8386-8390` | 이슈 branch의 read 적용은 `taskSearchCtes(…, issueReadCondition)`(`:753`)와 `:954`로 확인. `taskSearchCtes`·`task-search.ts` 내부는 미열람(U-09). agent 쿼리에 read 조건 없음은 `:914-929`에서 확인 |
| R-42 | `company-search.ts:566-590`, `:914-916`, `:931-933`, `:1034-1036`, `:1137-1160` | 코드 확인 |
| R-43 | `company-search.ts:635-650`(정렬), `:1137-1165`(zeroResults), `:1182` | 코드 확인 |
| R-50 | `routes/dashboard.ts:27-33`, `services/dashboard.ts:30-50` | 부재 주장: `routes/dashboard.ts` 전체에서 `access.decide`·`company_scope` 없음 |
| R-51~R-54 | C-08, `dashboard.ts:191-222` | `executionIssueCondition`·`budgetService.overview` 내부는 미열람 |
| R-60 | `routes/activity.ts:231-248`, `services/activity.ts:419-456` | `skillAccessService.activityCondition`·`caseActivityReadSqlCondition` 내부는 미열람 |
| R-61 | `routes/activity.ts:355-370` | 코드 확인 |
| R-62 | `activity-log.ts:234-246`, `auth.ts:215`, `:244`, `:970`, `:1114`의 직접 insert. 부재/전칭 주장 방법: `grep -rn "logActivity(" server/src --include='*.ts'`에서 `.test.`·`__tests__` 제외 → 725건(routes 386, services 313, modules 26), `persistActivity(` 119건, `insert(activityLog)` 직접 11곳 중 앞 10곳 확인 | 동적 호출·다른 패키지(`packages/`, `plugins/`)에서 쓰는 곳은 검색하지 않았다. 따라서 "모두 기록된다"가 아니라 "호출 지점마다 기록 여부가 다르다"만 주장한다 |
| R-63 | `activity-log.ts:94-150`, `:167-232`, `:152-165` | 코드 확인 |
| R-64 | `routes/activity.ts:343-353`, `services/activity.ts:800-804` | 코드 확인 |
| R-65 | `routes/activity.ts:109-129`, `:132-230`, `:249-285`, `services/agent-action-audit.ts:41-120` | 페이지 후 enrichment(코멘트·문서·이슈 excerpt)는 첫 120줄 이후 미열람 |
| R-66 | `routes/activity.ts:287-342`, C-11 | 코드 확인 |
| T-01~T-17 | 해당 R-ID의 근거 | 구현에서 도출. 원본 테스트 파일(`attention-*.test.ts`, `inbox-*.test.ts`, `company-search-*.test.ts`, `dashboard-service.test.ts`, `activity-routes.test.ts`)은 열지 않았다. T-04는 코드 구문 판독이라 사례 실행으로 확인되지 않았다 |
| 검색 범위 (부재 주장 총괄) | 기준 SHA `46dde54f`. `server/src`, `packages/shared/src`. 놓침 가능성: `ui/`·`packages/*` 다른 패키지, 플러그인이 `/api`를 통해 호출하는 경로 | 문서(README 등)와 구현이 다른 지점은 찾지 못함(문서는 읽지 않음) |

### 2.2 코드 읽는 순서

1. `routes/attention.ts`(347줄) → 입구와 activity 기록 위치.
2. `services/attention.ts`의 `list`(1716~2832): 출처별 수집(`add`) → 중복 제거 → audience 후처리 → obligation → fingerprint·dismissal → enrich(대기열·triage·retention) → view 필터 → 개수 → 정렬·페이지. 그 뒤 `claim`·`hideForUser`·`withdrawTarget`·`transfer`.
3. inbox: `routes/issues.ts:inbox/mine` → `inbox-mine-read.ts` → `issue-participation.ts` → `issues.ts`의 `inboxVisibleForUserCondition`.
4. 구현 전략: 피드는 파생 뷰라 재계산 비용이 크다. 그래서 `summaryOnly`/`countsOnly` 모드로 카운트 전용 읽기를 따로 두고(`summary`·`tasks` route), 요청 단위 캐시 대신 `coordinateIssueListGet`으로 같은 읽기를 합친다.

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검(2026-11-20). 미결정 9건이 남아 draft 유지
- 대조한 R-ID: R-50 일치(`routes/dashboard.ts`의 권한 호출은 `assertCompanyAccess` 29·36행뿐)
- 대조하지 않은 R-ID: 그 외 전부
- 재구현: 미수행

## 적용 메모

없음(원본 동작만 기록).
