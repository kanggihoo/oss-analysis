---
sha: "1b375941783ff0b1503b91afa079cdf59a966523"
created: 2026-11-24
updated: 2026-11-24
sources:
  - skills/stack-diagram/scripts/build.py
  - skills/stack-diagram/SKILL.md
depends:
  - ./icons-manifest.md
  - ./template-contract.md
status: ready
---

# 5. 빌드: 자산 inline

> 초안 HTML(또는 TSX)의 폰트·아이콘 플레이스홀더를 로컬 폰트·아이콘 파일의 base64 data URI로 치환해 외부 네트워크 없이 동작하는 단일 파일을 빌드한다.

## 1부. 동작 설명

### 1.1 한눈에 보는 흐름
1. CLI 인자(`DRAFT`, `ICONDIR`, `OUT`, 선택적 `--fonts FONTSDIR`)를 파싱한다.
2. `DRAFT` 파일을 UTF-8 텍스트로 읽는다.
3. `--fonts`가 주어지면 `Geist.woff2`와 `JetBrainsMono.woff2`를 base64로 인코딩해 `%%FONT_DISPLAY%%`, `%%FONT_JBM%%`을 치환한다.
4. `ICONDIR` 내 지원 확장자 이미지 파일을 이름순으로 순회하며 `%%ICON_<stem>%%` 토큰을 `data:<mime>;base64,...`로 치환한다.
5. 치환 후 남아 있는 `%%[A-Za-z0-9_-]+%%` 토큰이 하나라도 있으면 오류 메시지와 함께 종료 코드 1로 실패한다.
6. 이상이 없으면 `OUT`에 UTF-8로 기록하고 KB 단위 크기를 출력한다.

### 1.2 범위·통합 지점
- 제공: 폰트·아이콘 base64 inline 치환 및 미해결 토큰 검증.
- 제외: 아이콘 다운로드(행 2·3), HTML 좌표·마크업 생성(행 4), built HTML 편집 시 base64 축약(`SKILL.md` 에이전트 규칙).
- 외부 의존·선행 계약: 로컬 파일시스템, 선행 스펙 [C1 icons-manifest](./icons-manifest.md), [C2 template-contract](./template-contract.md).
- 소유 상태·부작용: `OUT` 파일 생성/덮어쓰기.

### 1.3 인터페이스와 데이터 의미
| 연산·데이터 | 입력·출력 / 타입 | 의미·제약 |
|---|---|---|
| CLI 호출 | `python3 build.py DRAFT ICONDIR OUT [--fonts FONTSDIR]` | `--fonts` 추출 후 위치 인자가 정확히 3개가 아니면 docstring 출력 후 `exit(1)` |
| `MIME` 매핑 | `map<string, string>` | `svg→image/svg+xml`, `png→image/png`, `webp→image/webp`, `jpg/jpeg→image/jpeg` |
| 출력 로그 | stdout string | 성공 시 `built <OUT> (<size_kb> KB)` 출력 |

### 1.4 행동 규칙과 남은 질문
| ID | 조건·입력 | 반드시 관찰될 결과·사후 상태 | 검증 수준 |
|---|---|---|---|
| R-01 | `--fonts FONTSDIR` 지정 및 토큰 존재 | `%%FONT_DISPLAY%%`가 HTML에 있으면 `FONTSDIR/Geist.woff2`, `%%FONT_JBM%%`이 있으면 `FONTSDIR/JetBrainsMono.woff2`를 base64로 치환한다(토큰이 없으면 파일을 읽지 않는다) | 코드 확인 |
| R-02 | `ICONDIR` 파일 순회 | `sorted(icondir.iterdir())` 순서로 `MIME`에 등록된 확장자 파일만 읽어 `%%ICON_<stem>%%`를 `data:<mime>;base64,<b64>`로 치환한다 | 코드 확인 |
| R-03 | 미해결 토큰 잔존 | 치환 후 `%%[A-Za-z0-9_-]+%%` 패턴이 하나라도 남으면 `OUT`을 쓰지 않고 `unresolved tokens: ...`와 함께 `exit(1)`로 종료한다 | 코드 확인 |
| R-04 | Built HTML 재편집 규칙 | 폰트 두 줄만 약 80K자이므로 에이전트는 built HTML을 통째로 읽지 않고, 초안을 고쳐 재빌드하거나 `sed`로 base64를 축약해 편집한 뒤 `build.py`를 다시 통과시킨다 | 코드 확인 |

- 불변식: 성공 종료(exit 0)한 `OUT` 파일에는 `%%[A-Za-z0-9_-]+%%` 형태의 미해결 토큰이 0개다.
- 미결정: 없음.

### 1.5 필수 코드 참조
| C-ID | 파일:줄 범위 · 심볼 | 가져올 규칙 | 관련 R-ID |
|---|---|---|---|
| C-01 | `skills/stack-diagram/scripts/build.py:16-49` `MIME`, `b64`, `main` | 스크립트 전체 구현 (인자 파싱, 폰트·아이콘 치환, 미해결 토큰 검사, 파일 쓰기) | R-01~R-03 |
| C-02 | `skills/stack-diagram/SKILL.md:91-95` `Step 4` | Built HTML 전체 읽기 금지 및 `sed` 축약 명령 | R-04 |

### 1.6 수락 사례
출처: 모두 구현에서 도출

| T-ID | 관련 R-ID | 사전 상태·입력·동작 | 출력·사후 상태 |
|---|---|---|---|
| T-01 | R-01, R-02 | `template.html`의 모든 `%%ICON_*%%`에 대응하는 파일이 `ICONDIR`에 있고 `--fonts` 전달 | `OUT` 생성, `built <OUT> (... KB)` 출력, exit 0 |
| T-02 | R-03 | `--fonts`를 빼고 `%%FONT_DISPLAY%%`가 남은 초안 전달 | `OUT` 미생성, `unresolved tokens: %%FONT_DISPLAY%%` 출력 후 exit 1 |

## 2부. 근거

### 2.1 요구사항별 근거 feature map
| R-ID / T-ID | 근거 (repo@1b37594 `파일:줄` `심볼`) | 확인 방법·한계 |
|---|---|---|
| R-01 | `C-01` (`build.py:31-34`) | `build.py` 전체(51줄) 직접 열람 |
| R-02 | `C-01` (`build.py:16-17,36-41`) | `build.py` 직접 열람 |
| R-03 | `C-01` (`build.py:43-48`) | `build.py` 직접 열람 |
| R-04 | `C-02` (`SKILL.md:91-95`) | `SKILL.md` 직접 열람 |
| T-01~T-02 | `C-01` | 코드 정적 추적 (미실행) |

### 2.4 검토 기록
- 방식: 메인 점검 (사용자 요청에 따라 독립 검토 서브에이전트 미실행)
- 대조한 R-ID: R-01, R-03, R-04 (모두 일치)
- 대조하지 않은 R-ID: R-02
- 재구현: 미수행
