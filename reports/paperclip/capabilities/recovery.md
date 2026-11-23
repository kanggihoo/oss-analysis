---
sha: "46dde54f521b4a21ee2c1ce2540cbed0a962b7a6"
created: 2026-11-20
updated: 2026-11-20
sources:
  - server/src/index.ts
  - server/src/services/heartbeat/recovery.ts
  - server/src/services/heartbeat/retries.ts
  - server/src/services/heartbeat/run-completion.ts
  - server/src/services/heartbeat/scheduling.ts
  - server/src/services/heartbeat/run-control.ts
  - server/src/services/heartbeat.ts
  - server/src/services/recovery/service.ts
  - server/src/services/recovery/assigned-work-invariant.ts
  - server/src/services/recovery/assigned-work-sweep.ts
  - server/src/services/recovery/blocker-stall-wakeups.ts
  - server/src/services/recovery/task-automatic-attempts.ts
  - server/src/services/recovery/automatic-run-brake.ts
  - server/src/services/execution-recovery-attempt.ts
  - server/src/services/system-recovery-state.ts
  - server/src/services/task-retry.ts
  - server/src/modules/active-run-watchdog/index.ts
  - server/src/modules/active-run-watchdog/domain/policy.ts
  - server/src/modules/active-run-watchdog/application/use-cases.ts
  - server/src/modules/active-run-watchdog/adapters/deadline-work.ts
  - server/src/modules/active-run-watchdog/adapters/postgres.ts
  - server/src/routes/issues.ts
  - server/src/routes/agents.ts
  - packages/shared/src/validators/issue.ts
  - server/src/modules/wake-queue/application/use-cases.ts
  - server/src/modules/wake-queue/domain/policy.ts
  - server/src/modules/wake-queue/adapters/postgres.ts
  - server/src/services/fresh-continuation-fallback.ts
  - server/src/services/fresh-continuation-eligibility.ts
  - server/src/services/continuation-cause.ts
  - server/src/services/legacy-execution-recovery.ts
  - server/src/services/recovery/legacy-continuation.ts
  - server/src/services/recovery/disposition-repair.ts
  - server/src/services/recovery/work.ts
  - server/src/services/recovery/review-path-recovery-escalation.ts
  - server/src/services/recovery/wake-request-claimed-settlement.ts
  - server/src/services/native-runtime/native-finalization-reconciler.ts
  - server/src/services/native-runtime/provider-limit-resume.ts
  - server/src/services/heartbeat/restart-interrupted-turn.ts
  - packages/adapters/codex-local/src/server/output-inactivity-monitor.ts
depends:
  - adapter-contract.md
  - wake-contract.md
  - wake-queue.md
  - run-lifecycle.md
status: draft
---

# 복구·감시 (16행)

> 서버가 재시작되거나 run이 멈추거나 실패했을 때, 사람 개입 없이 (a) 고아 `running` run을 정리하고, (b) 출력이 끊긴 run을 표시·정리하고, (c) 실패한 run을 횟수·간격이 제한된 retry로 이어 가고, (d) 일감이 방치된 할당 이슈를 다시 깨우고 종결 직후 recovery run·처분 repair·fresh continuation으로 이어 주며, (e) 한도가 소진되면 이슈를 `blocked`로 두고 사람(board)에게 넘기는 서버 내부 기능과, 사람이 누르는 이슈 Retry(`POST /api/issues/:id/retry`).

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름 [필수]

"자동으로 일어나는 것"에서 "사람에게 넘어가는 것"까지 한 줄기로 보면 다음과 같다. 각 단계는 독립된 주기·deadline 작업이라 고정 순서가 아니고, 아래 번호는 어떤 단계가 어느 앞 단계의 실패를 받는지를 보인다.

1. **시작 시(서버 재시작)**: 서버가 요청을 받기 전에 native run 재시작 복구(실패하면 기동 중단)와 hot-restart adoption(실패해도 기동 계속)을 먼저 하고, 준비되면 주기 작업(고아 run 복구 `recoverActiveExecutions`, 출력 침묵 감시, 이슈 상태 복구, 예약 retry 승격 등)을 등록한다(R-01).
2. **고아 run**: `status=running`인데 소유 서버가 사라졌다고 증명되거나 5분 넘게 갱신이 없는 run은 `failed`/`process_lost`로 닫는다. 자식 프로세스가 아직 살아 있으면 닫지 않고 `process_detached`로만 표시한다. 닫힌 legacy run은 대부분(provider 작업이 시작됐고 "시작 전" 증거가 없음) 재조정이 필요해 retry 없이 이슈 execution lock을 풀고 board 소유 hold를 남기며, 그 hold는 시스템이 fresh continuation으로 이어 간다(R-05, R-72). 준비 중 재시작·conversation adapter처럼 재조정이 면제되는 경우에만 retry 1회를 예약한다(R-03~R-06).
3. **출력 침묵(watchdog)**: 실행 중 run의 마지막 출력(없으면 시작) 시각에서 5분이 지나면 `suspicious`, 15분이면 `critical`로 표시된다. 이 모듈은 run을 죽이거나 이슈를 만들지 않는다. 원본 이슈가 이미 같은 run 안에서 닫혔다는 증거가 있을 때만 run을 `succeeded`/`cancelled`로 접는다(fold). 나머지는 표시와, board 또는 지정 복구 담당 에이전트가 남기는 snooze/continue/dismiss 결정이다(R-10~R-15).
4. **실패한 run의 bounded retry**: 실패 run이 일시적 업스트림 장애(`errorFamily`가 `transient_upstream`/`provider_quota`)로 분류되면 30초·60초 근방(±20%) 간격으로 최대 2회 `scheduled_retry` run을 만든다. 공급자가 `retryNotBefore`를 주면 그 시각 이후로 미룬다. 서버 재시작으로 끊긴 run은 실패 예산을 쓰지 않는 별도 lane에서 1시간당 6회까지 이어진다(R-20~R-27).
5. **retry 소진·retry 대상 아님과 종결 직후 꼬리**: retry 함수 자체는 소진 때 run 이벤트(`retry_exhausted`)만 남긴다(R-24). 같은 종결 경로의 release 복구 꼬리는 이슈가 `todo`/`in_progress`이고 다른 실행 경로가 없으면 recovery run 1건을 큐잉하거나 이슈를 `blocked`로 쓴다(R-70). 성공으로 끝났지만 처분이 없는 legacy run은 처분 repair wake를 최대 2회 보내고 소진되면 `blocked`다(R-71). 그 뒤는 6단계의 sweep이 받는다.
6. **방치된 할당 이슈 sweep**: 열린 할당 이슈마다 "살아 있는 run / 곧 시작될 durable 의도 / 남의 차례임을 밝힌 닫힌 목록의 대기 사유" 셋 중 하나가 있어야 하고, 없으면 시스템이 `issue_continuation_needed` wake 1건으로 고친다. 이슈당 1시간에 6회, 간격 2→4→8→15분으로 제한된다(R-30~R-32).
7. **사람에게 넘기기**: 이슈를 `blocked`로 쓰고 board 소유 recovery action과 시스템 댓글("Retry needed" 계열)을 남기는 경로는 넷이다. release 꼬리의 blocked 판정(R-70), stranded sweep(R-33), 처분 repair 소진(R-71), review path repair 소진(R-74). 사람 몫인 원인(person-owned 오류 코드·사람 Stop·승인/질문 대기·`in_review`)은 시스템이 이어 가지 않는다(R-72). 사람은 이슈 Retry(`POST /api/issues/:id/retry`)로 receipt를 만들고, 서버가 그 receipt를 일반 wake 경로로 승격한다(R-60~R-63).
8. **주변 복구 wake**: 막힌 이슈를 기다리는 부모·의존 이슈 담당자를 한 번 깨우고(R-40), 만료·소진된 이슈 monitor는 정책에 따라 담당자 wake / 복구 이슈 생성 / board 댓글로 처리하며(R-50), 켜져 있던 session goal은 시작 시 다시 깨운다(R-51).
9. **소유자 없는 기록 정리**: 백그라운드 ownership reconciliation 패스가 소유 run이 끝났는데 `claimed`로 남은 wake receipt를 닫고, 잃어버린 사용자 댓글 wake·승격되지 않은 deferred wake·dispatch 안 된 queued run을 다시 건드린다(R-73).

### 1.2 범위·통합 지점 [필수]
- 제공: 위 9단계의 조건·한도·결과 상태, 종결 직후 release 복구 꼬리 판정(R-70), legacy 처분 repair(R-71), fresh continuation(R-72), ownership reconciliation 패스의 `wake_request_claimed` 정리(R-73), watchdog 결정 route, 이슈 Retry와 scheduled retry 즉시 실행 route의 admission 규칙.
- 제외(native 내부): native runner 재부착(`recoverNativeRunsAfterRestart`), hot-restart adoption(`reconcileHotRestartAdoption`, `prepareHotRestartShutdown`), native 완료 결과 finalization·workspace 보존·환경 lease 정리(`sweepOrphanedActiveLeases` 등). 호출 위치와 분기 존재만 R-07에 쓴다. native 전용 자동 Retry 발동자 둘(`restart-interrupted-turn`, `provider-limit-resume`)도 발동 조건 요약만 R-63에 둔다.
- 제외(11행 `wake-queue.md`): `scheduled_retry` run을 `queued`로 올리는 승격 루프(`promoteDueScheduledRetries`), wake coalesce·claim·slot. 여기서는 "예약 run을 만든다"까지. release 사전 판정·drain·successor·인계(11행 R-12)와 claim 직전 brake 보류(11행 R-19)도 11행이고, 이 스펙은 승격할 wake가 없을 때 도는 꼬리 판정(R-70)과 brake 상태 기계(R-34)를 소유한다.
- 제외(12행 `run-lifecycle.md`·C5 `adapter-contract.md` R-14): run 상태 기계, `completeRun`의 outcome 판정, 어떤 adapter 결과가 `errorFamily`/`retryNotBefore`/`executionRecovery`를 싣는가. 이 스펙은 run 행의 `errorCode`·`resultJson.errorFamily`·`resultJson.retryNotBefore`·`resultJson.executionRecovery`를 읽는 쪽이다.
- 경계(12행 R-03·R-14·R-26): legacy 비성공 종결 write 안의 reconciliation 트랜잭션(이슈 lock 해제 + board hold upsert, 참 조건 C5 R-24·12행 C-12)과 종결 직후 호출 순서는 12행이 소유한다. 이 스펙은 그 결과로 남은 hold를 이어 가는 판정(R-05, R-72), release 복구 꼬리 판정(R-70), 처분 repair(R-71), review path repair 소진(R-74), `claimed` wake 정리 패스(R-73)를 소유한다. 12행 R-14·R-26의 같은 서술은 요약이고 판정 규칙의 원문은 여기다.
- 제외(adapter): codex-local의 output inactivity monitor(기본 30분, `null`로 비활성, `codex_output_inactivity_monitor`)는 adapter 안에서 자식 프로세스를 죽이는 기능이고 C5 소유다. 여기서는 그 errorCode를 읽는 쪽만 다룬다(R-11, R-33). `POST /agents/:id/wakeup`의 `failedRunId`(`retry_failed_run`) exact 재시도는 wake-contract C4 R-13·11행이 소유하고 이슈 Retry와 입구가 다르다(R-60).
- 제외(다른 기능): 이슈에 사람이 설정하는 task watchdog(`reconcileTaskWatchdogs`, `doc/TASK-WATCHDOG.md`, `/api/issues/:id/watchdog`)는 이름만 같은 별개 기능이다. monitor 정상 dispatch(`issue_monitor_due`) 자체는 R-50·R-52의 복구 분기만 다룬다.
- 외부 의존: `heartbeatRuns`·`agentWakeupRequests`·`issues`·`issueRecoveryActions` 등 DB, `enqueueWakeup`(wake-contract), 소유 증명(`proveOwnerGone` 등, 내부 미확인), 시계. 선행: `wake-contract.md`, `adapter-contract.md`.
- 소유 상태·부작용: run 행의 상태·`errorCode`·`resultJson`·`contextSnapshot.executionRetryAccounting`, `scheduled_retry` run 행, `agent_wakeup_requests`(Retry receipt·복구 wake), 이슈 상태(`blocked`)와 시스템 댓글, `issue_recovery_actions`(fresh continuation은 `resolved`/`restored`로 닫음), watchdog decision 행, 이슈 monitor 컬럼, release 꼬리가 만드는 recovery wake receipt·`queued` run과 이슈 `executionRunId`.

### 1.3 인터페이스와 데이터 의미 [필수]

| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| `POST /api/heartbeat-runs/:runId/watchdog-decisions` | body `{decision: "snooze"\|"continue"\|"dismissed_false_positive", evaluationIssueId?: string, reason?: string(≤4000자로 잘림), snoozedUntil?: ISO datetime}` → decision 행 | 그 밖의 `decision`은 400 `Unsupported watchdog decision`. `snooze`는 `snoozedUntil`이 미래 시각이어야 하며 아니면 400. 권한은 R-14 |
| `POST /api/issues/:id/retry` | body `{idempotencyKey: guid, observedRunId: guid\|null, retryAction?: "move_forward"}`(strict) → receipt `{requestId, accepted, stale, observedRunId, chatActionId?, scheduledRetryRunId?, finalizeRunId?, alreadyMovedOn?, refused?, scheduledRetry?, presentation}` | 보드(사람) 전용. 202 = 접수되고 admission이 거절하지 않음, 200 = 그 밖(stale·거절 포함). R-60~R-62 |
| `POST /api/issues/:id/scheduled-retry/retry-now` | 인증된 board → `retryScheduledRetryNow` 결과 `{outcome, message, scheduledRetry?}` | 기다리는 `scheduled_retry` run을 지금 승격. `outcome`: `already_promoted`, `no_scheduled_retry` 등(R-27) |
| run `errorCode` (이 스펙이 쓰는 값) | string | `process_lost`, `process_detached`, `server_shutdown_interrupted`, `timeout`, `adapter_failed`, `setup_failed`, `provider_quota`, `codex_transient_upstream`, `claude_transient_upstream`, `codex_harness_crash`, `controller_lease_lost`, `codex_output_inactivity_monitor` 외 |
| `resultJson.errorFamily` / `resultJson.retryNotBefore` | string / ISO·epoch | 재시도 계약 입력. `retryNotBefore ?? transientRetryNotBefore`를 읽고 파싱 불가면 null(R-22) |
| `contextSnapshot.executionRetryAccounting` | `{version:1, failureRetries, maxTurnContinuations, interruptedPreparations?, storageWaits?, agentDirectoryWaits?, serverRestarts?, serverRestartWindowStartedAt?}` | retry 체인의 서버 소유 카운터. 후속 run에 그대로 복사·증가(R-21) |
| `RunOutputSilenceSummary` | `{lastOutputAt, lastOutputSeq, lastOutputStream, silenceStartedAt, silenceAgeMs, level, suspicionThresholdMs, criticalThresholdMs, snoozedUntil, evaluationIssueId/Identifier/AssigneeAgentId}` | run 조회 응답에 붙는 침묵 요약. `level`: `not_applicable`/`ok`/`snoozed`/`suspicious`/`critical` |
| wake reason | `issue_continuation_needed`, `issue_assigned`, `issue_assignment_recovery`(release 꼬리의 todo 이슈), `issue_disposition_repair`, `issue_recovery_action_restored`(fresh continuation), `issue_blocker_stalled`, `issue_monitor_recovery`, `issue_monitor_recovery_issue`, `goal_control`, `task_retry`, `transient_failure_retry` | 이 스펙의 기능이 `enqueueWakeup`에 싣거나 recovery run으로 직접 만드는 reason. 요청자(wake-contract C4 호출자 표와 같음): assigned-work sweep·stranded sweep·`recovery/service.ts`·release 꼬리는 `system`+id `null`, blocker stall은 `system`+`issue-blocker-stall`, fresh 이어가기 wake(`execution-recovery-resolution`)는 `system`+`execution-recovery`, goal 복구는 `system`(id 없음), monitor 복구 wake는 monitor dispatch의 행위자(자동 timer는 `system`+`heartbeat_scheduler`), 이슈 Retry 승격만 `user` |

### 1.4 행동 규칙과 남은 질문 [필수]

**A. 시작 시 정리**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 서버 기동, 스케줄러 억제(`resolveSchedulingSuppression`)가 아닐 때 | 서버가 ready 되기 전에 순서대로: ①`recoverNativeRunsAfterRestart`(실패하면 예외를 다시 던져 기동 중단, "failed closed") ②`reconcileHotRestartAdoption`(실패는 로그만, 복구 deadline은 남음) ③`recoverPendingSessionGoalActions`·`recoverActiveSessionGoals`(각 실패는 로그만). ready 이후 `heartbeatSchedulerEnabled`이면 각각 격리된 pass로 ResidualRecovery(`recoverActiveExecutions` 등)·ActiveRunSilence·IssueStateRecovery·DeferredReceipt·ProviderLimitResume·RunDispatch 등 deadline queue를 등록한다. 한 pass가 던져도 뒤 pass는 계속된다. ownership reconciliation 패스(R-73)는 이 pass 목록이 아니라 ResidualRecovery 바로 뒤에서 `void`로 띄운다(readiness를 기다리지 않고 실패는 경고 로그만). 억제 중이면 위 시작 복구 전체를 건너뛴다 | 코드 확인 |
| R-02 | `reapOrphanedRuns`의 호출처 | 기준 SHA에서 `reapOrphanedRuns`는 `recoverActiveExecutions({}, {staleThresholdMs, resumedRunIds})` 뒤에 pending cleanup lease sweep·stranded agent status 정리를 붙인 래퍼이고, `heartbeat.ts`가 노출만 할 뿐 호출하는 프로덕션 코드가 없다(테스트만 호출. 주석 "Reap orphaned runs before timer ticks"는 현재 코드와 다르다). 실제 고아 run 복구는 R-01의 ResidualRecovery 큐(`registerResidualRecoveryWork`의 `active`)가 `recoverActiveExecutions(scope)`를 부르고, assigned-work sweep의 `run_owner_gone` 수리(R-31)가 `settleLostRunProcess`로 같은 함수를 부른다 | 코드 확인(검색 범위 2.1) |
| R-03 | `recoverActiveExecutions`가 `status=running` run을 훑음 | 다음은 건너뛴다(닫지 않음): native 시작 정리 중, shutdown hand-off된 legacy run, 질문 취소 요청 중, remote 복구 대상, 다른 서버가 준비 중(소유자 생존 증명), native 소유권 유지·workspace finalization 대기, 이 프로세스가 추적 중(`runningProcesses`/`activeRunExecutions`/현 controller lease), 이미 재개된 run, 다른 서버의 유효한 legacy lease. 그 외 legacy run은 소유 서버 부재 증명(`controllerBootId` 불일치 + 증명 `gone`) 또는 프로세스 증명 `gone`이 아니면 `updatedAt`이 5분(`staleThresholdMs` 기본 `5*60_000`) 안이면 deadline만 예약하고 넘긴다 | 코드 확인(native 분기의 세부는 추론) |
| R-04 | 닫을 후보인데 자식 프로세스/그룹이 아직 살아 있음(legacy는 증명이 `alive`·`unprovable`) | run을 닫지 않는다. `errorCode`가 아직 `process_detached`가 아니면 `status` 그대로 `running`에 `error="Lost in-memory process handle, ..."`·`errorCode=process_detached`만 기록하고 `lifecycle` warn 이벤트를 남긴다. 30초 뒤 재확인. hot-restart adoption 메타가 있으면 마찬가지로 30초 뒤 재확인 | 코드 확인 |
| R-05 | 닫을 후보이고 프로세스가 없음/증명 `gone` | `failed`로 CAS(`running`→`failed`) 하며 `errorCode="process_lost"`, `error=<메시지>`(재시도하면 `"; retrying once"` 접미), `finishedAt`, `processLossDiagnostic`. wake request를 `failed`로, 환경 lease를 풀고, retry가 없으면 `releaseIssueExecutionAndPromote`, 에이전트 상태를 `failed`로 갱신하고 `startNextQueuedRunForAgent`. `shouldRetry`는 (대기 중 case handoff 없음) AND (예산 안 소진: controller가 교체됐으면 server-restart 예산, 아니면 실패 예산) AND (추적되는 로컬 자식 프로세스 있었음 OR 준비 중 재시작 OR monitor dispatch 분실 OR controller 교체+conversation adapter)이고 이 값은 `error`의 "; retrying once" 접미 여부만 정한다. 실제 재시도 호출 `enqueueProcessLossRetry`는 native run·chat completion outbox 소유 run·`legacyExecutionNeedsReconciliationWithEvidence`가 참인 run이면 `null`(retry 없음)이고, 아니면 `scheduleBoundedRetryForRun(run, agent, {now})`이다. **legacy run은 provider 작업이 시작됐고 `executionRecovery` bootstrap 증거가 없으면 재조정이 필요하므로(C5 R-24·12행 R-03) 실제로 retry가 예약되는 경우는 재조정 면제일 때뿐이다**: 준비 중 재시작(같은 쓰기가 `executionRecovery={bootstrap, providerWorkStarted:false}`를 싣고 `isReplacedPreparation`으로 면제)과 conversation adapter(`conversationContinuation` 정책으로 면제)다. 그 밖의 legacy 고아 run(추적되던 로컬 자식 프로세스가 사라진 일반 adapter 포함)은 같은 CAS 쓰기(`terminalizeLegacyExecution`, `reconcileIfNeeded`)가 이슈 execution·checkout lock을 풀고 board 소유 hold(`active_run_watchdog`, cause `legacy_execution_requires_reconciliation`)를 남기며, 그 hold의 이어가기는 R-72다. 재시도하지 않는 경우에도 interaction continuation 인프라 retry 후보면 예약을 시도한다 | 코드 확인 |
| R-06 | retry run이 만들어지지 않은 고아 run(`shouldRetry` 거짓이거나 `enqueueProcessLossRetry`가 `null`) | 이 경로는 사람에게 알리지 않지만 이슈를 방치하지도 않는다. retry run이 없으면 `releaseIssueExecutionAndPromote(finalizedRun)`을 `suppressImmediateRecovery` 없이 부르므로 R-70 꼬리가 돈다: 이슈가 `todo`/`in_progress`·같은 담당이고 다른 실행 경로가 없으면 `process_lost`는 재시도 불가 코드가 아니므로(R-33 분류 "default") 보통 recovery run 1건이 즉시 큐잉된다. legacy 재조정 hold가 남은 run은 11행 R-12 사전 판정("legacy 실행 재조정 필요")으로 `released`이고 이어가기는 R-72가 맡는다. 남은 "살아 있는 경로 없음" 상태는 R-30~R-31 sweep과 R-33이 받는다. **고아 run 종결 자체는 이슈를 `blocked`로 쓰지 않는다**(`blocked` 쓰기는 R-70·R-33·R-71·R-74 경로뿐) | 코드 확인(U-02 해소) |
| R-07 | native 재부착·hot restart·graceful shutdown | 분기만 있다(내부 제외): 시작 시 `recoverNativeRunsAfterRestart`가 hot-restart intent 유무로 `restartKind`를 `hot`/`hard`로 가르고 run별 disposition·claim을 돌려준다. `reconcileHotRestartAdoption`은 intent가 없으면 `not_requested`, 읽기 실패면 `read_error`를 반환한다. 우아한 종료는 `drainRunningRunsForShutdown`이 실행 중 legacy run을 `interrupted`/`server_shutdown_interrupted`로 닫고 wake를 `cancelled` 처리하며, 이 run의 이어받기는 server-restart lane(R-21)이다 | 코드 확인(분기 존재), 미확인(native 내부) |

**B. 출력 침묵 감시(watchdog)**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-10 | run의 침묵 시계 | 시작점 = `lastOutputAt ?? processStartedAt ?? startedAt ?? createdAt`. `silenceAgeMs = max(0, now − 시작점)`(시작점 없으면 null). `level`: `status≠running` → `not_applicable`; 사용자가 `dismissed_false_positive` 결정 → `not_applicable`; 유효한 snooze/continue 결정 → `snoozed`; `age ≥ critical` → `critical`; `age ≥ suspicion` → `suspicious`; 그 외 `ok` (C-01) | 코드 확인 |
| R-11 | 기준 시간 | `ACTIVE_RUN_OUTPUT_SUSPICION_THRESHOLD_MS = 5분`, `CRITICAL = 15분`, `CONTINUE_REARM_MS = 30분`. 설정·env로 바꾸는 경로는 저장소 전체에서 찾지 못했다(상수를 `recoveryService`가 모듈에 주입) (C-02). 서버에는 무출력 run을 죽이는 감시가 없다. 죽이는 것은 adapter 자체 모니터뿐이다: codex-local `outputInactivityTimeoutMs`(미설정·비양수는 30분, `null`이면 비활성, 만료 시 SIGTERM 후 5초 뒤 SIGKILL, run은 `failed`/`codex_output_inactivity_monitor`)는 C5 소유이고, 이 코드는 R-33 분류에서 "default"(시도 1회)이며 시스템 소유 원인이라 R-72 대상이다 | 코드 확인(검색 범위 2.1) |
| R-12 | scan(`scanSilentActiveRuns`) 후보 | 후보 = `status=running`이고 시작점이 `now−5분` 이하인 run, `createdAt` 오름차순 최대 100건. run마다 순서대로: 유효 snooze/continue면 `snoozed`로 세고 끝 → 에이전트가 같은 회사에 없으면 skip → 원본 이슈가 recovery origin(`stranded_issue_recovery` 등)이면 skip → 원본 이슈가 `done`/`cancelled`이고 **이 run 안의** 종료 증거가 있으면 fold(R-13) → 원본이 `blocked`면 skip → `dismissed_false_positive`면 skip → 열린 `stale_active_run_evaluation` 이슈가 있으면 `existing`, 없으면 `skipped`. 결과 카운터 `created`·`escalated`는 모듈 안에서 증가하는 곳이 없다. 이 평가 이슈를 만드는 코드는 저장소 전체에 없다(U-01 해소, 2.1): UI는 이 originKind를 "legacy" 부모 링크로만 읽고 fold는 남아 있는 행을 `done`으로 닫는다. 이 SHA의 감시는 표시와 결정 저장, fold까지다. **scan은 run을 취소·kill하지 않고 이슈를 만들지 않는다** | 코드 확인(검색 범위 2.1) |
| R-13 | fold: 원본 이슈 종료 + 같은 run의 종료 증거(`shouldFoldTerminalSource`) | 런타임 settlement가 대기 중이 아닐 때: 먼저 run 프로세스를 정리(`cleanupRunProcess`)하고, 한 트랜잭션에서 run을 `succeeded`(원본이 `cancelled`면 `cancelled`)로 바꾸며 `error/errorCode=null`, `resultJson.sourceResolvedWatchdogFold`(원본 이슈·증거·침묵 시간·정리 결과)를 병합, wake request를 `completed`/`cancelled`로, 이슈의 execution lock 컬럼을 비운다. 조건 `status=running`(CAS)이 틀리면 `stale`. 프로세스에 종료 신호를 보냈는데 아직 살아 있으면 30초 뒤 재시도 deadline. 같은 트랜잭션 후반(U-04 해소): 열린 평가 이슈가 있으면 `done`으로 바꾸고 "Source-resolved watchdog fold" 댓글을 달며, 원본 이슈의 활성 recovery action이 `active_run_watchdog`이면 `resolved`/`false_positive`로 닫는다. `dismissed_false_positive` decision 행, `lifecycle` run 이벤트, 활동 `heartbeat.output_stale_source_resolved`를 남기고 에이전트 status를 `running`(다른 running run이 있을 때)/`idle`로 맞춘다(paused·terminated·lifecycle 비ready 제외). 원본 이슈의 status·댓글은 바꾸지 않는다. 커밋 뒤 이슈 post-commit action을 실행하고 telemetry는 기다리지 않는다 | 코드 확인 |
| R-14 | watchdog decision 기록 | 허용 행위자: board, 또는 `originKind=stale_active_run_evaluation`·`originId=이 run`·숨김 아님·종료 아님·담당자가 그 에이전트인 평가 이슈의 담당 에이전트(복구 담당). 에이전트는 `evaluationIssueId` 필수. 그 외 403(`not_authorized`·`creator_run_invalid`·`evaluation_issue_mismatch`), run·평가 이슈 없음 404. `continue` → `snoozedUntil = max(요청값(미래일 때), now+30분)`, `snooze` → 요청값, `dismissed_false_positive` → null(이후 `not_applicable`) | 코드 확인 |
| R-15 | 감시 스케줄 | `running` run마다 `due = 시작점 + 5분`(deadline). due가 되면 재조회해 아직 `running`이고 유효 snooze가 없으면 해당 run 1건에 scan을 돌린다. 스케줄 억제 중이면 아무것도 하지 않는다. 30초마다 전체 재구성, 한 번에 100건 페이지 | 코드 확인 |

**C. Bounded retry**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-20 | run이 `failed`로 완료됨(`completeRun`, run 상태는 12행) | 순서대로 하나만: ①max-turn 소진 run이면 에이전트 max-turn continuation 정책(`enabled`·`maxAttempts>0`)대로 `max_turns_continuation` retry, 정책이 꺼졌으면 이벤트만 ②`readTransientRecoveryContractFromRun`이 non-null이면 `scheduleBoundedRetryForRun(run, agent)` ③그 외(재조정 필요 아님)는 interaction continuation 인프라 retry 후보만 확인. setup 실패 경로(`setup_failed` 계열)는 transient 준비 실패 코드이면 같은 함수로 예약한다. `timed_out`/`cancelled`는 이 분기에서 retry를 만들지 않는다 | 코드 확인 |
| R-21 | 재시도 lane·예산 | lane은 `retryReason`으로 갈린다. 기본 `transient_failure`: 최대 `BOUNDED_TRANSIENT_HEARTBEAT_RETRY_DELAYS_MS.length = 2`회, n번째 지연 = `round(30_000 · 2^(n−1) · (0.8 + 0.4·random))`ms(≈24~36초, ≈48~72초). 실패 예산을 쓰는 것은 이 lane뿐이다(`executionRetryAccounting.failureRetries`). 실패 예산을 쓰지 않는 lane(자체 카운터): `server_restart`(서버 교체·재시작으로 끊김, 1시간 창 안 최대 6회, 1회차는 즉시·이후 transient 지연표, 창이 지나면 새 창), `interrupted_preparation`(provider 작업 전 준비 중 재시작, 1회차 즉시, 이후 백오프), `workspace_busy`, `ai_connection_busy`, `ai_connection_pool_wait`, agent-directory wait, runner revision 불일치, storage 불가, 환경 provider 대기. 같은 이슈의 자동 시도가 태스크 상한에 닿으면(R-23) 새 예약이 없다 | 코드 확인 |
| R-22 | `errorFamily`·`retryNotBefore` | 재시도 계약은 `errorFamily ∈ {transient_upstream, provider_quota}`일 때만 성립한다. `errorFamily`는 `resultJson.errorFamily`가 우선이고, 없으면 `errorCode`로 도출(`provider_quota`→`provider_quota`; `codex_transient_upstream`·`claude_transient_upstream`·`codex_harness_crash`→`transient_upstream`). 예약 `dueAt` = `retryNotBefore`가 파싱되고 기본 `dueAt`보다 늦으면 `retryNotBefore`, 아니면 기본 `dueAt`(더 빠르게 당기지는 않는다). 후속 run `contextSnapshot`에 `errorFamily`·`transientRetryNotBefore`(provider_quota면 `providerQuotaRetryNotBefore`)·`wakeReason=transient_failure_retry`·`retryReason`·`scheduledRetryAttempt/At`이 실린다. `executionRecovery`는 `{kind:"bootstrap", providerWorkStarted:false}`일 때 준비 중단 lane 판정에 쓰인다(R-21) | 코드 확인 |
| R-23 | 예약하지 않는 경우(`not_scheduled`) | 아래면 예약 없이 이유와 `errorCode`를 돌려준다: durable case handoff가 후속을 소유, 외부 실행 provider(`openai_dot`·`muse`)의 외부 중지 미확인, `NATIVE_SANDBOX_DISK_FULL`, `provider_tool_definition_invalid`, chat completion outbox가 retry 예산 소유, legacy 실행 재조정 필요(`legacy_execution_requires_reconciliation`), 에이전트가 invokable이 아님(`agent_not_invokable`, max-turn 제외), 이슈 gate 거절(이슈 없음·재배정·취소·종료·`in_progress` 아님·execution lock 변경 등, 준비 중단·서버 종료·conversation·max-turn lane 등에 적용). 이슈 태스크 상한: `transient_failure` lane이고 이슈에 속한 run이면 최근 1시간 안 자동 연속 시도(`continuations`)가 있고 `started ≥ 6`이면 예약하지 않는다(자동 시도가 0이면 이 상한은 걸리지 않는다) | 코드 확인 |
| R-24 | 예산 소진(`nextAttempt > maxAttempts` 또는 상한 소진) | `retry_exhausted`를 돌려주고 해당 run에 `lifecycle` warn 이벤트 `"Bounded retry exhausted after N scheduled attempts; no further automatic retry will be queued"`(`retryExhaustion` payload)만 남긴다. 사용자 알림·이슈 상태 변경은 없다. 예외: interaction continuation / plan-approval 재개 lane이면 "needs attention"으로 승격한다. 이슈가 `in_progress`에 살아 있는 경로 없이 남으면 R-30~R-33이 받는다 | 코드 확인 |
| R-25 | 예약 성공 | 한 트랜잭션에서 이슈·실패 run 행을 `for update`로 잠근 뒤, 이미 같은 `retryOfRunId`의 후속 run이 있으면 재사용(중복 예약 없음), 없으면 `status="scheduled_retry"`, `retryOfRunId`, `scheduledRetryAt`, `scheduledRetryAttempt`, `scheduledRetryReason`를 가진 run과 wake receipt를 만들고 `executionRetryAccounting`을 갱신한다. 이 run을 `queued`로 올리는 것은 11행(due 순 최대 50건/sweep) | 코드 확인 |
| R-26 | codex 에이전트 + `transient_upstream` | 시도 번호별 fallback 모드를 후속 `contextSnapshot.codexTransientFallbackMode`에 싣는다: 1=`same_session`, 2=`safer_invocation`, 3=`fresh_session`, 4+=`fresh_session_safer_invocation` | 코드 확인 |
| R-27 | `POST /api/issues/:id/scheduled-retry/retry-now` | board·`issue:mutate` 권한. `scheduled_retry` run이 있으면 즉시 승격, 없는데 `queued`/`running` 후속이 있으면 `already_promoted`, 둘 다 없으면 `no_scheduled_retry`. 결과를 `issue.scheduled_retry_retry_now` 활동으로 기록 | 코드 확인(승격 내부는 11행) |

**D. 방치된 할당 이슈 sweep과 사람에게 넘기기**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-30 | assigned-work invariant 판정(`evaluateAssignedWork`) | 대상: 사용자 담당 아님·숨김 아님·`todo`/`in_progress`/`blocked`이면서 담당 에이전트가 있는 이슈. 판정: ①`queued`/`running` run이 있고 소유자가 `gone`·`stalled`가 아니면 ok(`blocked`인데 대기 사유가 없으면 `blocked_with_live_run` 위반) ②소유 서버가 증명상 사라진 `running` run → `run_owner_gone`, native 정체(5분 갱신 없음) → `native_run_stalled` ③durable 의도(`queued_wake`, `scheduled_retry`, `scheduled_monitor`, `native_recovery`, `pending_handoff`, `session_goal`, `system_recovery_working`, `saved_work_recovery`) 하나라도 있으면 ok ④방금 끝난 run은 90초(최대 5분) 유예 후 재판정(`settling`) ⑤닫힌 목록 `WAITING_REASONS`(question, approval, dependency, review, provider_limit, budget, credential, agent_paused, company_paused, user_stop, assignee_declared_block, conversation, awaiting_first_message, board_confirmation) 중 하나면 ok ⑥그 외 위반: `no_pending_path`, `retry_offered`, `recovery_block`, `unknown_block`, `saved_work_recovery_overdue`, `queued_run_stalled`. `blocked`가 7일을 넘으면 `stale`로 보고만 하고 자동 이어가기 안 함 (C-03) | 코드 확인 |
| R-31 | 위반 수리(`assignedWorkSweep.act`) | `settling`은 재확인 deadline. `run_owner_gone`은 lost-run 정리(`settleLostRunProcess`)로 넘기고 90초 뒤 재확인. `native_run_stalled`는 native 복구 몫으로 두고 보고만. `queued_run_stalled`는 사람 일감·교체 run이 아니면 정체 run을 취소하고 새로 큐잉. 그 외: 프로세스 전체 분당 10건 상한(`ASSIGNED_WORK_REPAIRS_PER_MINUTE`)과 자동 run 해제 상한을 통과하면 이슈당 연속 허용량(R-32)을 확인한 뒤 `enqueueWakeup(assignee, {source: latest run 있음?"automation":"assignment", triggerDetail:"system", reason: latest run 있음?"issue_continuation_needed":"issue_assigned", requestedByActorType:"system", payload:{issueId, mutation:"assigned_work_invariant"}})`을 호출한다. 활동 `issue.assigned_work_continued`로 기록하고, wake가 거절되면 같은 상태에서 2분·2배(최대 6시간) 간격으로 재시도한다. 저장된 작업에서 이어갈 수 있으면 fresh continuation으로 대체한다 | 코드 확인(저장 작업 복구·review 복원 하위 분기는 추론) |
| R-32 | 이슈당 자동 연속 허용량(`continuationAllowance`) | 1시간 창 안에 최대 6회(`CONTINUATION_CAP = SERVER_RESTART_RETRY_MAX_ATTEMPTS`). 상한 미만에서는 직전 연속 이후 `min(15분, 2분·2^(창 안 횟수−1))`가 지나야 한다. 상한에 닿으면 창 안 가장 오래된 시도 + 1시간 후로 미룬다(`deferred_cap`). `transient_failure` retry(R-23)는 같은 창을 공유한다 | 코드 확인 |
| R-33 | stranded 이슈 sweep(`reconcileStrandedAssignedIssues`)과 사람에게 넘기기 | 대상: 사용자 담당 아님·숨김 아님·`todo`/`in_progress`/`in_review`(담당 에이전트 있거나 `in_review`) 이슈. 마지막 run이 실패/종료면 `classifyContinuationFailure`로 분류: 재시도 불가 코드(`project_access_denied`, `native_provider_model_rejected`, `provider_tool_definition_invalid`, `adapter_engine_unavailable`, `agent_not_invokable`, `agent_not_found`, `budget_blocked`, `budget_exhausted`, `issue_paused`, `issue_dependencies_blocked`, `setup_failed`, workspace git scan 계열, 인증 차단 등) → 즉시 에스컬레이션; 일시 오류 코드(`adapter_failed`, `codex_transient_upstream`, `codex_harness_crash`, `claude_transient_upstream`, `provider_quota`, `timeout`, `controller_lease_lost`) → 최대 3회, 직전 완료 후 `60초·2^(연속−1)` 간격; 그 밖 → 최대 1회. 에스컬레이션 = 한 트랜잭션에서 이슈 상태·담당·lock이 관찰 시점과 같을 때만: 이슈를 `blocked`로 바꾸고(기존 blocker 유지), `issue_recovery_actions` 1건(`ownerType:"board"`, `routingPolicy:"board_escalation_no_takeover_v1"`; provider quota·환경 provider 대기만 `system`)을 만들거나 재사용하고, 첫 시도에 한해 시스템 댓글(원인·"Retry needed" 계열·가능하면 다음 행동)을 남기고, 활동 `issue.updated`(source `recovery.reconcile_*`)를 기록한다. retry가 소진되어 후속이 없거나 연속이 거절된 이슈는 매 sweep 건너뛰지 않고 이 경로로 `blocked`가 된다 | 코드 확인(분류 상수·에스컬레이션 트랜잭션), 추론(candidate 루프 전체) |
| R-34 | 자동 run brake | 회사별로 최근 10분 창에서 자동(복구) run이 12건 이상이고 시작 전 실패 비율이 80% 이상이거나 provider 거절이 5회 연속이면 brake가 열려 자동 run 생성을 보류하고, 2분 이상 열린 뒤 probe 성공 2회로 풀린다. sweep의 `automaticRunCreationHeldUntil` 보류가 이 brake다. 사람이 누른 Retry·사람 wake는 자동 run이 아니라 대상이 아니다 | 추론(상수·판정 함수 헤더만 읽음, U-05) |

**E. 막힌 이슈를 기다리는 쪽 깨우기, monitor·goal 복구**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-40 | blocker stall wake(`blocker-stall-wakeups.ts`) | stall = 종료 아닌 이슈의 최신 recovery action이 board를 필요로 하는 상태(열린 action이 board 소유/escalated, 또는 board 소유로 `outcome=blocked`로 해소됐고 이슈가 여전히 `blocked`). 대기자 = 그 이슈의 부모와 그 이슈가 `blocks`하는 이슈 중 열린(`todo`/`in_progress`/`in_review`/`blocked`) 에이전트 담당 이슈. 대기자마다 stall당 1회 `enqueueWakeup(waiterAgent, {source:"automation", reason:"issue_blocker_stalled", idempotencyKey:"issue_blocker_stalled:<waiter>:<stalled>:<recoveryActionId>", requestedByActorType:"system", requestedByActorId:"issue-blocker-stall", allowRunCoalescing:false, issueStateGuard})`. 이미 전달·대기 중이면 건너뜀. 거절(wake-on-demand 꺼짐·에이전트 paused/terminated/pending_approval)은 10분 뒤 재시도, 그 stall wake의 run이 3회 실패하면 포기(대기자 페이지에는 남음), 실패 사이 대기는 10분·2배. 읽을 권한이 없는 대기자에게는 stall 상세를 가린 context를 준다 | 코드 확인 |
| R-41 | `issue_blocker_stalled` wake의 신뢰 | reason 문자열만으로 신뢰하지 않는다. wake가 system 요청이고, context의 recovery action이 그 이슈의 현재 stall이며, 그 이슈가 대기자의 자식·blocker일 때만 미해결 blocker 앞에서도 실행된다(서버 생성 retry는 context로 승계). 아니면 일반 의존 gate | 코드 확인 |
| R-50 | 이슈 monitor 한도 소진 | monitor의 `timeoutAt`이 지났거나 `nextAttemptCount > maxAttempts`이면 clear reason `timeout_exceeded`/`max_attempts_exhausted`로 monitor를 지운다. `recoveryPolicy`(기본 `wake_owner`): `wake_owner` → 지우기 전에 `issue_monitor_recovery` wake(키 `issue-monitor-recovery:<issue>:<scheduledAt>`, status_only context; 거절되면 monitor를 풀고 `monitor_recovery_deferred`); `create_recovery_issue` → 지운 뒤 `todo`/`high` 복구 자식 이슈(`originKind=stranded_issue_recovery`, 담당 = 원 담당)를 만들거나 열린 것을 재사용하고 그 담당을 `issue_monitor_recovery_issue`로 깨움; `escalate_to_board` → 지우면서 시스템 성격의 댓글("inspect the external service state…")과 활동 `issue.monitor_escalated_to_board`. 모두 활동 `issue.monitor_exhausted`를 남긴다 | 코드 확인 |
| R-51 | session goal 복구 | 시작 시(R-01) `goalDesiredState=active`·`goalStatus=active`이고 이슈가 열려 있고 같은 에이전트가 담당인 task session마다 `reason:"goal_control"`, 키 `goal_recovery:<sessionId>:<revision>`로 wake. 대기 중(`pending`/`delivering`/`delivered`) goal action은 payload가 유효하고 진행 중 run에 같은 `goalControlRequestId`가 없을 때 키 `goal_control_recovery:<actionId>`로 wake, payload가 깨졌으면 action을 실패 처리. 스케줄러 억제 중이면 둘 다 하지 않는다 | 코드 확인 |
| R-52 | monitor dispatch 분실 | 고아 run(R-03~R-05)의 wakeReason이 `issue_monitor_due`이고 이슈의 `monitorNextCheckAt`이 없거나 이미 지났으면 `monitorDispatchLostWithoutFutureWake`로 `shouldRetry`를 참으로 만든다(예산이 남아 있을 때) | 코드 확인 |

**F. 이슈 Retry (사람)**

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-60 | `POST /api/issues/:id/retry` 접근 | 실제 위치는 `server/src/routes/issues.ts:10053`(`doc/task-recovery.md`의 서술과 일치). board 인증 필수, 이슈 읽기·`issue:mutate` 권한 필요. 대화(conversation) 이슈면 대화 소유 사용자만 가능(403). 본문은 `taskRetrySchema`(strict) | 코드 확인 |
| R-61 | admission(`requestTaskRetry`): 이슈 행 잠금 후 | ①같은 `task-retry:<idempotencyKey>` receipt가 있으면 새로 만들지 않고 기존 결과(다른 이슈·다른 사용자 키면 409) ②stale: 이슈가 `done`/`cancelled`이거나 담당 에이전트가 없거나, 가장 최근 run이 없거나 담당 에이전트의 것이 아니거나, `observedRunId ≠ 가장 최근 run id`면 `{accepted:false, stale:true}`(run·receipt 없음) ③`move_forward`인데 최신 run이 `queued`/`running`이 아니고 미전달 continuation도 없으면 `alreadyMovedOn` ④최신 run이 `queued`/`running`/`scheduled_retry`면 receipt를 `coalesced`로 그 run에 붙임(`scheduled_retry`면 `scheduledRetryRunId`) ⑤그 외 `agent_wakeup_requests`에 `reason:"task_retry"`, `source:"on_demand"`, `triggerDetail:"manual"`, `status:"deferred_issue_execution"`, `payload.taskRetry`(`schema:"paperclip.task-retry.v1"`, `sourceRunId`, `strategy:"evaluate"` …)를 저장한다. 이 트랜잭션은 provider를 부르지 않고 활동 `issue.retry_requested`를 남긴다. 저장된 성공 결과의 finalization만 실패한 native run이면 새 provider run 대신 재-finalize(`finalizeRunId`)로 처리한다 | 코드 확인(chat·workspace 복구 하위 분기는 추론) |
| R-62 | route의 후처리·응답 | `scheduledRetryRunId`가 있으면 `retryScheduledRetryNow`를 이어 실행한다. 일반 접수면 `resumeTaskRetry`를 시작해 최대 5초(`TASK_RETRY_ANSWER_ADMISSION_WAIT_MS`) 기다리고, 그 안에 끝났으면 거절 사유(`refused`)를 읽어 `accepted:false`로 바꾼다. 응답 202(접수·거절 없음) 또는 200. 5초 안에 끝나지 않은 admission은 응답 뒤에도 계속되고, 서버가 멈추면 유지보수 루프가 재전달한다. `resumeTaskRetry`는 `deferred_issue_execution` receipt를 `enqueueWakeup(reason:"task_retry", requestedByActorType:"user", issueStateGuard.statuses ∈ [todo,in_progress,in_review,blocked], idempotencyKey:"task-retry-dispatch:<id>")`로 일반 wake 경로(11행)에 태운다 | 코드 확인 |
| R-63 | 자동 Retry 발동자 | `requestTaskRetry`는 `initiatedBy ∈ {restart_recovery, provider_limit_reset}`이면 같은 receipt 로직을 시스템 행위자(`restart-recovery`/`provider-limit-reset`, 책임 사용자는 원 사용자)로 부른다. 이 둘은 route가 아니라 서버 내부 호출(`restart-interrupted-turn.ts`, `provider-limit-resume.ts`, `budget-resume-continuation.ts`)이다. 이들이 어떤 조건에서 호출되는지는 이 스펙 범위 밖(U-06) | 코드 확인(호출처 존재), 미확인(조건) |

- 불변식: 한 실패 run에는 후속 `scheduled_retry` run이 최대 하나다(R-25). 이슈당 자동 연속(sweep·transient retry)은 1시간 창에 6회를 넘지 않는다(R-32, 단 R-23의 "자동 시도 0이면 상한 없음" 예외). watchdog scan은 run 상태를 바꾸는 유일한 경우가 fold이고 그 전제는 "원본 이슈가 이 run 안에서 이미 종료됨"이다(R-13).
- 미결정:

| U-ID | 관련 R-ID | 질문 | 구현 영향 | 확인 방법 |
|---|---|---|---|---|
| U-01 | R-12, R-14 | `stale_active_run_evaluation` 이슈(watchdog 평가 이슈)를 만드는 코드는 이 SHA에 없다. 평가 이슈의 생성자·시점·`critical`일 때 누가 무엇을 하는지는 어디에도 구현되지 않았거나 다른 곳(플러그인·외부 agent·UI)에 있다 | 침묵 감시가 "표시+사람/에이전트 결정"까지인지 "자동 평가 이슈 생성"이 있는지 구현자가 추측해야 한다 | `grep -rn "stale_active_run_evaluation\|staleActiveRunEvaluation"`를 plugins·skills·UI·SQL migration까지 넓힌다. UI `IssueDetail.tsx:7575`가 `originKind`를 읽는 맥락 확인 |
| U-02 | R-06, R-33 | `reapOrphanedRuns`가 쓰이지 않는 지금, `process_lost`로 닫혔지만 `shouldRetry`가 거짓인 run의 이슈가 어느 sweep 주기에서 `blocked`가 되는지(주기·`assignedWorkSweepOwnsFailedRun`의 판정) | "고아 run → 사람에게 넘기기"까지의 지연 시간을 정할 수 없다 | `reconcileStrandedAssignedIssues` 후보 루프 중 `assignedWorkSweepOwnsFailedRun`과 `registerIssueRecoveryWork`(`server/src/services/recovery/work.ts`)의 주기를 읽는다 |
| U-03 | R-21, R-24 | `provider_quota` 일시 오류는 bounded retry(최대 2회, `retryNotBefore`)와 recovery 분류(`classifyAdapterFailureForRecovery`, 기본 60분 대기·system 소유 recovery action·monitor)가 모두 있다. 두 경로가 어느 쪽이 먼저·어떻게 합쳐지는지 | quota 실패가 어디서 "대기(자동)"가 되고 어디서 "사람에게"가 되는지 | `ensureProviderQuotaWaitRecoveryMonitor`·`scheduleProviderQuotaRecoveryMonitor` 호출 조건과 `run-completion`의 호출 순서를 읽는다 |
| U-04 | R-13 | fold 트랜잭션 후반(issue lock 컬럼 정리 이후, post-commit action)에서 이슈 상태·댓글이 바뀌는지 | fold가 이슈를 바꾸는지 run만 바꾸는지 | `postgres.ts:350-540` 뒷부분을 끝까지 읽는다 |
| U-05 | R-34 | 자동 run brake가 어디서 호출되어 무엇을 막는지(Retry·wake 승격·sweep 중 어느 것), `AUTOMATIC_RUN_BRAKE` 상수가 실제 판정에 쓰이는 방식 | brake가 bounded retry에도 걸리는지 | `automatic-run-brake.ts` 본문과 호출처(`reserveAutomaticRunCreation`, `automaticRunCreationHeldUntil`)를 읽는다 |
| U-06 | R-63 | `restart_recovery`·`provider_limit_reset` 자동 Retry가 언제 어떤 조건으로 발동하는지 | 재시작 후 사람 클릭 없이 이어지는 경로의 범위 | `restart-interrupted-turn.ts`·`native-runtime/provider-limit-resume.ts`를 읽는다 |
| U-07 | R-60 | wake-contract가 말한 board Retry(`POST /agents/:id/wakeup`의 `failedRunId`·`reason: retry_failed_run`, `routes/agents.ts:6269` 부근)와 이슈 Retry(`task_retry`)의 역할 분담. 같은 사용자 동작의 두 입구인지 | UI가 어느 경로를 쓰는지에 따라 구현 대상이 달라진다 | UI의 호출처(`ui/src/api`)와 `agents.ts:6269` 분기를 읽는다 |

- 확인 한계: 실행·테스트는 하지 않았다. `recovery.ts`(3264줄)·`service.ts`(7009줄)·`retries.ts`(2229줄)는 함수 단위로 읽었고, native 재부착·hot-restart·workspace/환경 lease 정리·chat/handoff 하위 분기·`reconcileStrandedAssignedIssues` 후보 루프 전체(약 1300줄)는 읽지 않았다. `scheduleBoundedRetryForRun`의 트랜잭션 INSERT 세부(약 1100~1430줄)는 읽지 않고 필드명만 grep으로 확인했다.

### 1.5 필수 코드 참조 [필수]
라이선스: MIT(overview 1절), 인용 가능.

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `server/src/modules/active-run-watchdog/domain/policy.ts:1-91` | 침묵 시작점·나이·level 분류, 억제 우선순위, "종료 원본은 같은 run 증거가 있을 때만 fold" | R-10, R-12, R-13 |
| C-02 | `server/src/services/recovery/service.ts:241-243` | 5/15/30분 상수 | R-11 |
| C-03 | `server/src/services/recovery/assigned-work-invariant.ts:22-124, 226-367` | 의도·대기 사유·위반 사유 목록, 상수(`SETTLING_GRACE_MS`, `STALE_BLOCK_MS`, `NATIVE_STALL_MS`), `evaluateAssignedWork`·`pendingIntent`·`waitingReason`·`continuationAllowance` | R-30, R-32 |
| C-04 | `server/src/services/execution-recovery-attempt.ts:12-31, 113-170` | server-restart lane(6회/60분), 실패 예산을 쓰지 않는 lane 집합, 카운터 읽기·증가 | R-21 |
| C-05 | `server/src/services/heartbeat/retries.ts:148-160, 317-351, 433-471` | transient 지연표·최대 횟수, `errorFamily` 도출, `retryNotBefore` 읽기, 준비 중단 lane 스케줄 | R-21, R-22 |
| C-06 | `server/src/services/system-recovery-state.ts:10-12` `infrastructureRetryDelayMs` | 지연 공식 `30_000·2^(n−1)·(0.8+0.4·sample)` | R-21 |
| C-07 | `server/src/services/recovery/service.ts:603-640, 665-667, 768-802` | 재시도 불가·일시 오류 코드 집합, 최대 시도·기본 백오프, `classifyContinuationFailure` | R-33 |
| C-08 | `server/src/services/heartbeat/retries.ts:700-722` | `retryNotBefore`로 `dueAt`을 미루는 병합 | R-22 |
| C-09 | `server/src/modules/active-run-watchdog/application/use-cases.ts:226-233` | continue/snooze/dismiss의 유효 snooze 시각 계산 | R-14 |
| C-10 | `server/src/services/recovery/automatic-run-brake.ts:8-33` `AUTOMATIC_RUN_BRAKE` | brake 상수 | R-34 |

### 1.6 수락 사례 [필수]
출처: 모두 구현에서 도출(테스트 미열람). 시간은 `now` 기준 상대값.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-10 | `running` run, `lastOutputAt`이 4분 59초 전 / 5분 전 / 15분 전 | `ok` / `suspicious` / `critical` |
| T-02 | R-10, R-12 | 위 run이 `lastOutputAt` null, `processStartedAt`은 7분 전, `startedAt`은 10분 전 | 시계는 `processStartedAt`부터 7분 → `suspicious` |
| T-03 | R-12, R-14 | 침묵 10분 run에 board가 `continue`(`snoozedUntil` 없음) | `snoozedUntil = now+30분`, 그 동안 scan은 `snoozed`로 세고 건너뜀 |
| T-04 | R-13 | 침묵 10분 run의 원본 이슈가 `done`이고 이 run이 쓴 종료 증거(활동)가 있음, settlement 대기 없음 | run → `succeeded`, `resultJson.sourceResolvedWatchdogFold` 기록, 이슈 execution lock 해제. 증거가 다른 run의 것이면 아무 변화 없음 |
| T-05 | R-03, R-05 | legacy run `running`, `updatedAt` 3분 전, 소유 서버·프로세스 증명 없음 | 이번 tick에 건드리지 않고 `updatedAt+5분`에 재확인 |
| T-06 | R-04 | 고아 후보인데 `processPid`가 살아 있음 | run은 `running` 유지, `errorCode=process_detached`, 30초 뒤 재확인. `failed`로 닫지 않음 |
| T-07 | R-05, R-21 | 추적되던 로컬 자식 프로세스가 사라진 legacy run, 예산 남음 | run `failed`/`process_lost`("; retrying once"), `scheduled_retry` 후속 1건(첫 transient 지연 ≈24~36초) |
| T-08 | R-21, R-22 | `errorFamily=transient_upstream`, `retryNotBefore = now+10분` | 후속 `scheduledRetryAt = now+10분`(기본 ≈30초보다 늦으므로). `retryNotBefore = now+5초`면 기본 ≈30초 유지 |
| T-09 | R-21, R-24 | 같은 체인에서 transient retry를 이미 2회 썼고 또 실패 | `retry_exhausted`, run 이벤트만. 새 run 없음 |
| T-10 | R-23 | 에이전트가 `paused`(invokable 아님)인 상태에서 transient 실패 | 예약 없음, `agent_not_invokable`, run 이벤트 "Scheduled retry suppressed because the agent is not invokable" |
| T-11 | R-30, R-31 | `in_progress` 이슈, 담당 에이전트 있음, run·wake·retry·대기 사유 없음, 마지막 run은 5분 전 종료 | `no_pending_path` → `issue_continuation_needed` wake 1건(활동 `issue.assigned_work_continued`) |
| T-12 | R-32 | 같은 이슈에 최근 1시간 안 자동 연속 6회 | 새 wake 없이 가장 오래된 것 + 1시간 뒤로 `deferred_cap` |
| T-13 | R-30 | `blocked` 이슈가 8일 전에 blocked 됨, 대기 사유 없음 | `stale`로 보고만, wake 없음 |
| T-14 | R-33 | 마지막 run이 `errorCode=budget_exhausted`로 실패한 `in_progress` 이슈 | 재시도 없이 `blocked`, `ownerType:"board"` recovery action 1건, 시스템 댓글 1건 |
| T-15 | R-40 | 자식 이슈가 board 소유 recovery action으로 `blocked`, 부모 담당 에이전트가 정상 | 부모 담당에 `issue_blocker_stalled` wake 1건. 같은 stall로 sweep을 다시 돌려도 추가 wake 없음. 담당 에이전트가 wake-on-demand 끔이면 wake 없이 10분 뒤 재확인 |
| T-16 | R-61 | 이슈 Retry 본문의 `observedRunId`가 최신 run id와 다름 | 200 `{accepted:false, stale:true}`, receipt·run 없음 |
| T-17 | R-61, R-62 | 최신 run `failed`, 같은 담당, `observedRunId` 일치 | 202, `task_retry` receipt가 `deferred_issue_execution`으로 저장 → `resumeTaskRetry`가 `enqueueWakeup`으로 승격. 같은 `idempotencyKey` 재요청은 같은 `requestId` |
| T-18 | R-61 | 최신 run이 `running`일 때 Retry | receipt `coalesced`(그 run에 붙음), 새 run 없음 |
| T-19 | R-50 | monitor `maxAttempts=3`, 4번째 시도 도래, `recoveryPolicy` 생략 | clear reason `max_attempts_exhausted`, `issue_monitor_recovery` wake 후 monitor 해제 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map [필수]

| R-ID / T-ID | 근거 (repo@SHA `파일:줄` `심볼`, 실행 기록 링크) | 확인 방법·한계 |
|---|---|---|
| R-01 | `server/src/index.ts:1791-1860`(시작 복구, `precondition`), `1862-1960`(pass 등록) | 직접 읽음. 억제 시 건너뜀은 `else` 분기에서 확인 |
| R-02 | `server/src/services/heartbeat/recovery.ts:3075` `reapOrphanedRuns`, `server/src/services/heartbeat.ts:1113, 4694`, `index.ts:1796` 주석 | `grep -rn "reapOrphanedRuns" server cli packages scripts --include='*.ts' --include='*.tsx' --include='*.js'`(테스트·node_modules 제외)에서 노출 두 줄과 정의뿐. 놓칠 수 있는 곳: 동적 접근(`heartbeat["reapOrphanedRuns"]`), 다른 디렉터리(plugins·skills 미검색), `.test.ts`(제외했으나 존재 가능) |
| R-03 | `recovery.ts:2534-2830` `recoverActiveExecutions` | 건너뛰기 조건은 코드에서 열거. native 분기(`nativeRecoveryState`·lease)는 요지만 확인 |
| R-04 | `recovery.ts:2833-2870` | 직접 읽음 |
| R-05 | `recovery.ts:442-458` `enqueueProcessLossRetry`, `2873-3050`(`shouldRetry`, `setRunStatusFromLive("failed")`, 후속 처리) | 직접 읽음 |
| R-06 | `recovery.ts:3030-3060` `releaseIssueExecutionAndPromote`, `recovery/service.ts:6006` `assignedWorkSweepOwnsFailedRun` 호출 | 추론: 두 경로의 연결은 호출 지점만 확인 |
| R-07 | `recovery.ts:663-700, 968-1010, 1329-1440`, `index.ts:1796-1840` | 분기 존재만. native 내부는 읽지 않음 |
| R-10 | C-01 `policy.ts`, `use-cases.ts:34-79` `createBuildRunOutputSilences` | 직접 읽음 |
| R-11 | C-02. `grep -rn "suspicionThresholdMs:\|criticalThresholdMs:\|continueRearmMs:\|ACTIVE_RUN_OUTPUT_[A-Z_]* =" server/src` | 상수 외 설정 경로는 이 검색 범위(server/src) 안에서 없음. `packages/`·`cli/`·env 이름 직접 검색은 하지 않음 |
| R-12 | `use-cases.ts:268-375` `createScanSilentActiveRuns`, `adapters/postgres.ts:103-144` `findCandidateSilentRuns` | `created`·`escalated` 증가 없음: `grep -n "created\|escalated" use-cases.ts`(결과에 counters 초기화만). 이슈 생성 코드 없음: `grep -rn "stale_active_run_evaluation\|staleActiveRunEvaluation" server/src packages ui/src --include='*.ts' --include='*.tsx'`(테스트 제외) 결과 상수·스키마·UI 읽기뿐. 놓칠 수 있는 곳: plugins/·skills/·SQL migration·외부 서비스 |
| R-13 | `use-cases.ts:116-140`, `postgres.ts:350-420` | 트랜잭션 앞 70줄만 읽음(U-04) |
| R-14 | `use-cases.ts:143-257`, `routes/agents.ts:7615-7650`, `recovery/service.ts:2554-2585` | 직접 읽음 |
| R-15 | `adapters/deadline-work.ts:1-62`, `heartbeat.ts:4717-4720` | 직접 읽음 |
| R-20 | `run-completion.ts:984-1018, 1840-1900` | 직접 읽음. `timed_out` 제외는 `outcome === "failed"` 조건에서 도출 |
| R-21 | C-04, C-05, C-06, `retries.ts:538-640` | 직접 읽음. 지연 수치는 공식에서 계산 |
| R-22 | C-05, C-08, `retries.ts:617-640, 700-722` | 직접 읽음. `retryNotBefore`를 만드는 adapter 쪽은 C5 몫 |
| R-23 | `retries.ts:510-560, 580-600, 660-760`, `recovery/task-automatic-attempts.ts:34-37` | 직접 읽음. 태스크 상한의 "자동 시도 0이면 통과"는 `attempts.continuations.length === 0 \|\| started.length < CONTINUATION_CAP`에서 도출 |
| R-24 | `retries.ts:643-680` `reportRetryExhausted` | 직접 읽음 |
| R-25 | `retries.ts:880-930`, `1215-1270`(필드), `modules/run-dispatch/application/use-cases.ts:30-50` | 트랜잭션 INSERT 본문은 필드명 grep만 |
| R-26 | `retries.ts:300-316, 617-632` | 직접 읽음 |
| R-27 | `routes/issues.ts:14084-14125`, `retries.ts:2007-2040` | 응답 분기 일부만 읽음 |
| R-30 | C-03 | 직접 읽음 |
| R-31 | `recovery/assigned-work-sweep.ts:60-120, 596-720, 744` | 직접 읽음. `continueFromSavedWork`·`liftBlockBehindLiveRun`·`startSavedWorkRecovery` 내부는 읽지 않음 |
| R-32 | C-03 `continuationAllowance`, `assigned-work-invariant.ts:121-125` | 직접 읽음 |
| R-33 | C-07, `recovery/service.ts:2142-2230, 4226-4420, 5990-6110` | 후보 루프의 초반(4810-5000)·중반은 읽지 않음. "retry 소진이면 에스컬레이션"은 6073-6105에서 확인 |
| R-34 | C-10, `automatic-run-brake.ts:1-70`, `assigned-work-sweep.ts:665-715` | 상수·헤더만(U-05) |
| R-40 | `recovery/blocker-stall-wakeups.ts:1-60, 300-455` | `readStalls` SQL(80-300줄)은 읽지 않음 |
| R-41 | `blocker-stall-wakeups.ts:430-455` `verifyBlockerStallWake` | 직접 읽음 |
| R-50 | `heartbeat/scheduling.ts:197-210, 287-470, 473-570` | 직접 읽음. `tickDueIssueMonitors`(1030)·`dispatchClaimedIssueMonitor`(643)는 읽지 않음 |
| R-51 | `scheduling.ts:1137-1296`, `index.ts:1815-1860` | 직접 읽음 |
| R-52 | `recovery.ts:2883-2925` | 직접 읽음 |
| R-60 | `routes/issues.ts:10053-10075`, `packages/shared/src/validators/issue.ts:647-651`, `doc/task-recovery.md:9` | route 위치 확인: `grep -n '"/issues/:id/retry"\|/retry"' server/src/routes/*.ts`. 문서와 구현 일치 |
| R-61 | `services/task-retry.ts:274-520` `requestTaskRetry`/`admitTaskRetry` | chat·workspace recovery 하위 분기(380-515)는 요지만 |
| R-62 | `routes/issues.ts:10076-10120, 3624`, `heartbeat/run-control.ts:914-940` `resumeTaskRetry`, `run-control.ts:727-735` | 직접 읽음 |
| R-63 | `task-retry.ts:58, 248-258`, `grep -rn "requestTaskRetry" server/src/services` 결과(`budget-resume-continuation.ts:306`, `native-runtime/provider-limit-resume.ts:235`, `heartbeat/restart-interrupted-turn.ts`) | 호출 조건은 미확인(U-06) |
| T-01~T-19 | 구현에서 도출 | 테스트 미열람 |

문서와 구현 차이: ① `index.ts`의 "Reap orphaned runs before timer ticks" 주석은 현재 구조(R-02)와 다르다. ② `doc/TASK-WATCHDOG.md`는 silent active-run watchdog을 "별개 메커니즘"으로 구분하고 이 모듈이 "무출력 임계"에 발동한다고만 말한다. 구현은 표시·fold·결정 저장까지이며 알림·kill은 없다(R-12).

### 2.2 코드 읽는 순서 [선택]
1. 시작: `index.ts:1796`(R-01) → `heartbeat/recovery.ts:recoverActiveExecutions`(R-03~R-05) → `heartbeat/retries.ts:scheduleBoundedRetryForRun`(R-21~R-25).
2. 감시: `modules/active-run-watchdog/index.ts` → `domain/policy.ts` → `application/use-cases.ts` → `adapters/deadline-work.ts`.
3. 방치 sweep: `recovery/assigned-work-invariant.ts`(순수 판정) → `assigned-work-sweep.ts:act` → `recovery/service.ts:reconcileStrandedAssignedIssues`·`escalateStrandedAssignedIssue`.
4. Retry: `routes/issues.ts:10053` → `services/task-retry.ts:admitTaskRetry` → `heartbeat/run-control.ts:resumeTaskRetry`.
구현 전략: 거의 모든 복구는 "주기 pass + 개별 deadline queue(`onDeferredDeadline`)"로 돌며, 판정(순수 함수)과 수리(`enqueueWakeup` 한 번)를 분리하고, 같은 실패를 두 군데가 처리하지 않도록 idempotency key·잠금·`assignedWorkSweepOwnsFailedRun` 같은 소유권 검사를 둔다.

### 2.3 비교·재사용 출처 [선택]
다른 레포의 같은 기능 스펙은 아직 없다. 원본 코드를 복사하지 않았다.

### 2.4 검토 기록 [필수, ready 스펙]
- 방식: 메인 점검(2026-11-20). 미결정 7건이 남아 draft 유지
- 대조한 R-ID: R-02 일치(`grep -rn reapOrphanedRuns server/src cli/src packages` 비테스트 결과 정의 `recovery.ts:3075`와 export `recovery.ts:3256`, `heartbeat.ts:1113, 4694`뿐), R-60 Retry route 위치 일치(`routes/issues.ts:10053`, `assertBoard`)
- 대조하지 않은 R-ID: 그 외 전부
- 재구현: 미수행

## 적용 메모 [선택]
(없음. 본문은 원본 동작이다.)
