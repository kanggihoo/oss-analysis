---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
sources:
  - internal/bootstrap/db_bootstrap.go
  - internal/repository/store.go
  - internal/repository/models.go
  - internal/repository/memory/session_queries.go
  - internal/repository/memory/oidc_queries.go
  - internal/repository/sqlite/store.go
  - internal/repository/postgres/store.go
  - sql/sqlite/session_queries.sql
  - sql/sqlite/oidc_queries.sql
  - sql/postgres/session_queries.sql
  - sql/postgres/oidc_queries.sql
  - internal/assets/migrations/sqlite/000010_oidc_rework.up.sql
  - internal/assets/migrations/postgres/000002_oidc_rework.up.sql
depends: []
status: draft
---

# 저장소

> 설정된 backend에 세션과 OIDC 세션·동의를 저장하고 공통 Store 연산을 제공한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름

1. driver와 path를 받아 memory, SQLite 또는 Postgres를 선택한다.
2. SQL backend는 연결을 열고 내장 migration을 적용한다.
3. 호출자는 Store로 세션, OIDC 세션, 동의를 생성·조회·갱신·삭제한다.
4. 만료 정리는 호출자가 기준 시각을 전달해 실행한다.
5. memory는 프로세스 메모리에, SQL backend는 데이터베이스에 상태를 보관한다.

### 1.2 범위·통합 지점

- 제공: Store 생성, migration과 세 데이터 종류의 저장 계약.
- 제외: 쿠키 발급, 토큰 검증 및 정리 실행 주기(호출 서비스의 책임).
- 외부 의존: SQLite 파일시스템, Postgres 서버, SQL driver와 migration 라이브러리. 호출자는 context와 기준 시각을 제공한다.
- 소유 상태·부작용: SQL 연결과 테이블; memory는 잠금으로 보호하는 세 map. SQL 연결 수명은 bootstrap이 관리한다.

### 1.3 인터페이스와 데이터 의미

| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| SetupStore | driver, path → Store 또는 오류 | `memory`, `sqlite` 또는 빈 문자열, `postgres`; path는 SQLite 경로 또는 Postgres URL. |
| Store | context와 매개변수 → 레코드/오류 | 정확한 연산과 필드명은 C-01. 문자열과 boolean, int64 시각으로 구성. 세션은 UUID, OIDC 세션은 Sub, 동의는 (Username, ClientID)로 식별. |
| 시간 | int64 | 호출 서비스는 Unix 초를 사용한다. 저장소는 주어진 정수를 비교하며 자체적으로 현재 시각을 구하지 않는다. |
| ListOIDCConsents | → list | 정렬 보장 없음. memory는 map 순회, SQL은 ORDER BY 없음. |

### 1.4 행동 규칙과 남은 질문

| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | driver 선택 | memory는 빈 store, SQLite는 디렉터리 생성 후 연결 한 개로 제한, Postgres는 URL로 연결한다. 알 수 없는 driver는 오류다. | 코드 확인 |
| R-02 | SQL 초기화 | 각 내장 migration을 Up으로 적용한다. NoChange는 성공이고 다른 오류는 연결을 닫고 반환한다. 성공 시 연결을 bootstrap에 남긴다. | 코드 확인 |
| R-03 | session 생성·조회·갱신·삭제 | C-02의 필드와 조건을 따른다. 갱신은 CreatedAt을 보존한다. 조회·갱신 대상이 없으면 ErrNotFound, 삭제 대상이 없어도 성공한다. memory에서 중복 UUID 생성은 덮어쓰고 SQL의 primary key 충돌은 오류다. | 코드 확인 |
| R-04 | OIDC 세션 | Sub 또는 두 token hash로 조회하고 Sub로 갱신·삭제한다. 생성 시 Sub와 두 hash는 각각 유일해야 한다. memory 갱신은 다른 레코드 hash와의 중복을 검사하지 않지만 SQL은 unique 제약을 적용한다. | 코드 확인 |
| R-05 | 만료 정리 | 일반 세션의 Expiry가 기준보다 작을 때 삭제. OIDC는 access와 refresh 양쪽 expiry가 각 기준보다 작을 때만 삭제한다. 같으면 남는다. | 코드 확인 |
| R-06 | OIDC 동의 | 사용자와 client 쌍으로 upsert하며 기존 scope와 CreatedAt을 교체한다. client ID로 일괄 삭제한다. 없는 조회는 ErrNotFound다. | 코드 확인 |
| R-07 | SQL 오류 | SQL wrapper는 sql.ErrNoRows를 ErrNotFound로 바꾸고 나머지 오류는 전달한다. memory는 context를 사용하지 않는다. | 코드 확인 |
| R-08 | 이전 OIDC schema에서 migration | SQLite 10, Postgres 2는 기존 oidc_tokens·oidc_userinfo·oidc_codes를 삭제하고 새 oidc_sessions를 만든다. 기존 데이터가 보존되지 않는다. | 코드 확인 |

- 미결정: 없음.
- 확인 한계: 실제 SQLite/Postgres 서버와 migration 실행은 하지 않았다. 데이터베이스별 오류 문구와 동시성 세부 보장은 driver에 의존한다.

### 1.5 필수 코드 참조

| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `internal/repository/store.go:8-36` `Store`, `internal/repository/models.go:6-105` | 전체 연산·필드 | R-03~R-07 |
| C-02 | `sql/sqlite/session_queries.sql:1-43`, `sql/sqlite/oidc_queries.sql:1-74`; `sql/postgres/session_queries.sql:1-43`, `sql/postgres/oidc_queries.sql:1-74` | SQL 연산·조건·갱신 필드 | R-03~R-06 |
| C-03 | `internal/repository/memory/session_queries.go:9-63`, `internal/repository/memory/oidc_queries.go:10-139` | memory 동작과 SQL과의 차이 | R-03~R-07 |

### 1.6 수락 사례

출처: 모두 구현에서 도출.

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | 알 수 없는 driver | 오류를 반환한다. |
| T-02 | R-03 | 같은 UUID로 memory 세션을 두 번 생성 | 두 번째 값이 저장된다. |
| T-03 | R-05 | OIDC expiry가 각각 10과 20, 기준 11과 20 | refresh가 기준과 같아 삭제되지 않는다. |
| T-04 | R-06 | 같은 사용자·client로 다른 scope와 CreatedAt을 upsert | 새로운 두 값으로 조회된다. |

## 2부. 근거

### 2.1 요구사항별 근거

| R-ID / T-ID | 근거 (repo@SHA) | 확인 방법·한계 |
|---|---|---|
| R-01, R-02, T-01 | `internal/bootstrap/db_bootstrap.go:23-127` | 선택과 실패별 정리 확인. |
| R-03, T-02 | C-02, C-03; `internal/assets/migrations/sqlite/000001_init_sqlite.up.sql:1-10`, `internal/assets/migrations/postgres/000001_init_postgres.up.sql:1-13` | 두 SQL과 memory 대조. |
| R-04 | C-02, C-03; `internal/assets/migrations/sqlite/000010_oidc_rework.up.sql:18-28`, `internal/assets/migrations/postgres/000002_oidc_rework.up.sql:18-28` | 생성·갱신과 unique 제약 대조. |
| R-05, T-03 | C-02, C-03 | 비교 조건 대조. |
| R-06, T-04 | C-02, C-03; `internal/assets/migrations/sqlite/000011_oidc_consent.up.sql:1-7` | upsert 키 확인. |
| R-07 | `internal/repository/sqlite/store.go:22-33`, `internal/repository/postgres/store.go:22-33`; C-03 | wrapper와 memory 인자 확인. |
| R-08 | `internal/assets/migrations/sqlite/000010_oidc_rework.up.sql:1-28`, `internal/assets/migrations/postgres/000002_oidc_rework.up.sql:1-28` | migration 본문 확인. feature map의 SQLite 7개 추정과 달리 11개 up 파일이 존재한다. |

### 2.4 검토 기록

- 방식: 독립 교차 검토(읽기 전용). 상태 변경·오류 관련 주장을 구현 및 호출자와 대조했다.
- 대조한 R-ID: R-01~R-08 일치.
- 대조하지 않은 R-ID: 없음. 실제 DB 및 migration 실행은 하지 않았다.
- 재구현: 미수행.
