---
sha: "6dfdcf048a82491e556b8635eaafb7cb557a902a"
created: 2026-11-20
updated: 2026-11-20
sources:
  - internal/controller/well_known_controller.go
  - internal/service/oidc_service.go
depends: [oidc-token-userinfo.md]
status: draft
---

# OIDC discovery·JWKS·webfinger

> OIDC client에게 issuer metadata와 공개 서명 키를 제공하고 webfinger resource에서 issuer를 찾는다.

## 1부. 동작 설명
### 1.1 한눈에 보는 흐름
1. 설정된 OIDC client가 있으면 서비스가 HTTPS AppURL에서 issuer의 scheme과 host를 구성한다.
2. RSA key pair를 읽거나 생성하고 일치 여부를 확인한다.
3. client가 discovery endpoint를 호출해 endpoint와 지원 목록을 받는다.
4. JWKS endpoint는 ID token 검증용 public key를 반환한다.
5. webfinger는 resource 형식을 검증하고 요청 rel에 따라 issuer link를 반환한다.

### 1.2 범위·통합 지점
- 제공: 세 well-known GET endpoint, issuer와 RSA key 초기화.
- 제외: 실제 authorize/token 처리 및 client 사용은 선행 스펙.
- 의존: OIDC client 설정, HTTPS AppURL, RSA key 파일·filesystem, 암호 라이브러리.
- 상태·부작용: 키 파일이 없으면 private key 생성 및 public key 도출·저장. key pair와 issuer는 서비스 수명 동안 메모리에 유지.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| GET `/.well-known/openid-configuration` | JSON metadata | issuer 기반 authorize, token, userinfo, jwks URI와 지원값(C-01) |
| GET `/.well-known/jwks.json` | JSON `{keys:[JWK]}` | public RSA key 한 개, alg RS256, use sig, kid는 공개키 PKCS1 DER의 SHA-256을 padded base64url 인코딩 |
| GET `/.well-known/webfinger` | query `resource`, 반복 가능 `rel` → JRD JSON | subject는 입력 그대로, links는 조건부 issuer link. CORS `*` |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | 초기화 | client가 없으면 service nil. 있으면 AppURL scheme은 HTTPS여야 하고 issuer는 scheme+host만 사용. private/public 경로 필수. 없는 private key는 RSA 2048 생성, 없는 public key는 private에서 도출. 읽기·파싱·생성 오류나 key pair 불일치는 초기화 오류 | 코드 확인 |
| R-02 | discovery 또는 JWKS | service nil이면 500 `OIDC service not configured`. discovery 값은 C-01, JWK 직렬화 오류는 500; 성공은 키 한 개를 keys 배열에 넣는다 | 코드 확인 |
| R-03 | webfinger | `acct:`는 비지 않은 username과 domain을 정확히 하나의 `@`로 구분, `http:`·`https:`는 URL 파싱 및 host 필요. 다른 형식은 400 invalid resource. domain이 issuer와 같은지는 확인하지 않는다 | 코드 확인 |
| R-04 | webfinger rel | service가 있고 rel이 없거나 OIDC issuer rel을 포함하면 issuer link 하나; 그렇지 않으면 빈 links. 유효 resource 응답은 200, content-type `application/jrd+json`, CORS `*` | 코드 확인 |

- 미결정: 없음.
- 확인 한계: 파일 권한과 key 생성·HTTP는 실행하지 않았다.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `internal/controller/well_known_controller.go:27-43,68-95`, `internal/service/oidc_service.go:35-39` | metadata 필드와 지원 목록 | R-02 |
| C-02 | `internal/service/oidc_service.go:195-319,867-885` | 키 로딩·생성·pair 검증과 JWK 구성 | R-01, R-02 |
| C-03 | `internal/controller/well_known_controller.go:125-182` | webfinger resource 검증 및 rel 응답 | R-03, R-04 |

### 1.6 수락 사례
출처: 모두 구현에서 도출.
| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01 | OIDC client 설정, AppURL `http://example.com` | 초기화 오류 |
| T-02 | R-02 | OIDC 미설정, JWKS 요청 | 500 및 설정되지 않았다는 JSON |
| T-03 | R-03, R-04 | service 활성, resource `acct:user@other.example`, rel 생략 | 200, 입력 subject와 issuer link 하나 |
| T-04 | R-03 | resource `acct:a@b@c` | 400 invalid resource |
| T-05 | R-04 | 유효 resource, 다른 rel만 요청 | 200, 빈 links |

## 2부. 근거
### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@SHA) | 확인 방법·한계 |
|---|---|---|
| R-01, T-01 | C-02 | 초기화 분기와 파일 접근 확인 |
| R-02, T-02 | C-01, C-02, `internal/controller/well_known_controller.go:97-123` | nil·직렬화 오류 및 wrapper 확인 |
| R-03, T-03, T-04 | C-03 | resource 검증의 전체 분기 확인 |
| R-04, T-03, T-05 | C-03 | rel 포함 여부와 header 확인 |

### 2.4 검토 기록

- 방식: 독립 교차 검토(읽기 전용), 초기화·키 및 응답 오류 분기 대조.
- 대조한 R-ID: R-01~R-04 일치.
- 대조하지 않은 R-ID: 없음. 파일 생성 및 HTTP 실행은 하지 않았다.
- 재구현: 미수행.
