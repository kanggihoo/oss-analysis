# stack-diagram — 로고와 템플릿으로 아키텍처 다이어그램을 만드는 에이전트 스킬 {#overview}

사용자가 기술 스택을 한 문장으로 말하면, 에이전트가 공식 로고를 받아 HTML 템플릿에 좌표를 직접 배치해 자체 완결 HTML과 라이트·다크 PNG를 만든다.[](source:skillmd)

- ① 대표 동작: 스택 설명에서 노드·그룹·화살표를 정하고 로고 수집, 템플릿 편집, 자산 inline, PNG 캡처·육안 검증 순서로 다이어그램을 만든다.[](source:skillmd)
- ② 구조 한 줄: 다이어그램을 그리는 코드 엔진 없이 `SKILL.md` 규칙과 Python 스크립트 4개(`skills/stack-diagram/`)가 스킬 본체를 맡고, 공개 갤러리(`site/`)가 별도 배포 단위로 분리돼 있다.[](source:fetch)
- ③ 분석 범위: 목적 미정 · feature map 14행(핵심 7 · 부속 7), 공유 계약 4건 · 스펙 0개(범위 승인 대기)
- ④ 범위 밖: 갤러리 웹 화면·투표·관리자(`site/` 대부분)와 네트워크·Playwright 실행 결과는 열거나 실행하지 않았다.

@answer scope="stack-diagram · 기준 1b37594 · 정적 코드·문서 읽기 (스크립트·네트워크·브라우저 미실행)"
@meta locale=ko repo_url=https://github.com/caru-ini/stack-diagram repo_revision=1b375941783ff0b1503b91afa079cdf59a966523
@source skillmd title="SKILL.md: 7단계 워크플로와 규칙" path=skills/stack-diagram/SKILL.md lines=18:126
@source fetch title="fetch_icons.py: 로고 출처 체인과 공식 세트" path=skills/stack-diagram/scripts/fetch_icons.py lines=478:586
@source build title="build.py: 폰트·아이콘 data URI 치환" path=skills/stack-diagram/scripts/build.py lines=21:49
@source renderpng title="render_png.py: Playwright PNG 캡처" path=skills/stack-diagram/scripts/render_png.py lines=27:96
@source share title="share.py: 갤러리 PoW 풀이와 업로드" path=skills/stack-diagram/scripts/share.py lines=27:66

## 스택 설명에서 다이어그램 한 장이 어떻게 만들어지나 {#flow span=12}

에이전트가 좌표와 겹침 여부를 직접 판단하고, 스크립트는 로고 수집·치환·캡처만 수행한다. `render_png.py`가 만든 PNG에서 화살표가 글자를 지나거나 노드가 겹치면 에이전트가 초안 HTML 좌표를 고쳐 `build.py`부터 다시 실행한다.[](source:skillmd)

@workflow id=flow-diagram title="다이어그램 생성과 갤러리 공유 경로"
| lane agent | 에이전트 설계 |
| lane scripts | 스킬 스크립트 |
| lane output | 전달·공유 |
| n-content | 내용 정하기 | backend | agent | source:skillmd |
| n-icons | 로고 수집 | backend | scripts | source:fetch |
| n-layout | 좌표·HTML 작성 | frontend | agent | source:skillmd |
| n-build | 자산 inline | backend | scripts | source:build |
| n-render | PNG 캡처·육안 확인? | security | scripts | source:renderpng |
| n-deliver | 형식별 전달 | frontend | output | source:skillmd |
| n-share | 갤러리 업로드 | cloud | output | source:share |
| n-content > n-icons | 기술 목록 |
| n-icons > n-layout | manifest.json |
| n-layout > n-build | 초안 HTML |
| n-build > n-render | out.html |
| n-render > n-layout | 겹침 있음 | dashed |
| n-render > n-deliver | 통과 | emphasis |
| n-deliver > n-share | 동의 시 | dashed |

@steps id=flow-steps
| s-n-content | 내용 정하기 | **입력** 사용자 스택 설명 · **코드** `SKILL.md:Step 1` · **출력** 노드·그룹·3종 화살표 목록. **처리** 기술마다 노드 하나를 배정하고 공유 런타임·벤더 단위로 그룹을 묶는다.[](source:skillmd) **검증** 코드 확인 | flow-diagram | n-content |
| s-n-icons | 로고 수집 | **입력** 아이콘 spec 인자 · **코드** `fetch_icons.py:main` · **출력** 로고 파일과 `manifest.json`. **처리** `CNCF_PROJECTS` 기본명과 벤더·커뮤니티 공식 세트를 확인한 뒤 svgl, devicon, gilbarbara 순으로 내려받는다.[](source:fetch) **검증** 코드 확인 | flow-diagram | n-icons |
| s-n-layout | 좌표·HTML 작성 | **입력** `template.html`과 `geometry.md` 규칙 · **코드** `SKILL.md:Step 3` · **출력** `%%ICON_<name>%%` 토큰이 든 초안 HTML. **처리** 에이전트가 노드 크기와 간격 규칙에 맞춰 그룹·화살표·노드 좌표를 직접 쓴다.[](source:skillmd) **검증** 코드 확인 | flow-diagram | n-layout |
| s-n-build | 자산 inline | **입력** 초안 HTML과 icons 폴더 · **코드** `build.py:main` · **출력** 자체 완결 HTML. **처리** 폰트와 아이콘 파일을 base64 data URI로 치환하고 미해결 `%%...%%` 토큰이 남으면 실패한다.[](source:build) **검증** 코드 확인 | flow-diagram | n-build |
| s-n-render | PNG 캡처·육안 확인? | **입력** built HTML · **코드** `render_png.py:main` · **출력** 라이트·다크 PNG 쌍. **처리** Playwright Chromium으로 `.canvas`를 캡처하고 에이전트가 이미지를 열어 겹침과 흰색 로고 가시성을 확인한다.[](source:renderpng) **검증** 코드 확인 **다음** 겹침이 보이면 초안 HTML 좌표를 고쳐 다시 빌드한다 | flow-diagram | n-render |
| s-n-deliver | 형식별 전달 | **입력** 검증된 built HTML과 PNG · **코드** `SKILL.md:Step 6` · **출력** HTML, PNG, TSX 또는 artifact. **처리** built HTML을 단일 원본으로 삼아 요청 형식에 맞춰 내보내고 footer에 아이콘 출처를 표기한다.[](source:skillmd) **검증** 코드 확인 | flow-diagram | n-deliver |
| s-n-share | 갤러리 업로드 | **입력** 라이트·다크 PNG와 메타데이터 · **코드** `share.py:submit` · **출력** 게시물 URL과 delete key. **처리** 사용자의 명시적 동의를 두 번 받은 뒤 PoW 챌린지(최대 26비트)를 풀어 갤러리에 업로드한다.[](source:share) **검증** 코드 확인 | flow-diagram | n-share |

## 모듈은 어떻게 나뉘나 {#structure span=12}

@architecture id=module-map title="stack-diagram 모듈 구조"
| m-skill | SKILL.md · 참조 문서 | backend |
| m-fetch | fetch_icons.py | backend |
| m-build | build.py · template.html | backend |
| m-render | render_png.py | frontend |
| m-share | share.py | backend |
| m-sources | 외부 로고 출처 | external |
| m-gallery | 갤러리 Worker (site/) | cloud |
| m-skill > m-fetch | spec 규칙 |
| m-sources > m-fetch | SVG · PNG · zip |
| m-fetch > m-build | icons 폴더 · manifest |
| m-build > m-render | 자체 완결 HTML |
| m-render > m-share | 라이트 · 다크 PNG |
| m-share > m-gallery | PoW · multipart POST |

| 모듈 | 맡은 일 | 주고받는 것 | 코드 | 검증 |
|---|---|---|---|---|
| SKILL.md · 참조 문서 {#mod-skill} | 워크플로 7단계, 좌표·화살표 규칙, TSX 변환 규칙 제공 | 에이전트에게 절차와 레이아웃 제약 전달 | `skills/stack-diagram/SKILL.md` | 코드 확인[](source:skillmd) |
| fetch_icons.py {#mod-fetch} | 공식 세트와 브랜드 체인을 순회해 로고 파일과 `manifest.json` 생성 | 입력 spec → 아이콘 파일, `manifest.json` | `skills/stack-diagram/scripts/fetch_icons.py` | 코드 확인[](source:fetch) |
| build.py · template.html {#mod-build} | 템플릿 토큰을 폰트·아이콘 base64 data URI로 치환해 단일 HTML 빌드 | 초안 HTML + icons 폴더 → 자체 완결 HTML | `skills/stack-diagram/scripts/build.py` | 코드 확인[](source:build) |
| render_png.py {#mod-render} | Headless Chromium으로 `.canvas`를 라이트·다크 PNG 두 장으로 캡처 | 자체 완결 HTML → `out.png`, `out-dark.png` | `skills/stack-diagram/scripts/render_png.py` | 코드 확인[](source:renderpng) |
| share.py {#mod-share} | PNG 크기·해상도 검사, PoW 풀이 후 갤러리 업로드 및 delete key 저장 | PNG 쌍 + 메타 → 게시물 URL, `gallery.json` | `skills/stack-diagram/scripts/share.py` | 코드 확인[](source:share) |
| 갤러리 Worker (site/) {#mod-gallery} | 챌린지 발급, R2 이미지 저장, Workers AI 심사, 목록·투표·관리자 제공 | multipart 업로드 → 공개 갤러리 페이지 | `site/src/features/` | 코드 확인(제출 경로 위주) |

## 어떤 기능이 있고 어디까지 확인했나 {#features span=12}

| 기능 | 사용자 동작 | 진입점 | 스펙 | 검증 |
|---|---|---|---|---|
| 콘텐츠 설계 규칙 {#f-content} | 기술 목록 → 노드·그룹·3종 화살표 결정 | `SKILL.md:28~39` | 미작성 | 코드 확인 |
| 로고 수집: 브랜드 체인 {#f-brands} | slug → CNCF 기본명·svgl·devicon·gilbarbara 순 수집 | `fetch_icons.py:main` | 미작성 | 코드 확인 |
| 로고 수집: 벤더·커뮤니티 공식 세트 {#f-vendors} | `aws/`·`gcp/`·`azure/`·`databricks/`·`k8s/`·`cncf/` → 공식 세트 일치 | `fetch_icons.py:sources` | 미작성 | 코드 확인 |
| 레이아웃 규칙과 템플릿 {#f-layout} | `template.html` 복사 후 좌표·그룹·화살표 수동 배치 | `references/geometry.md` | 미작성 | 코드 확인 |
| 빌드: 자산 inline {#f-build} | 초안 HTML의 `%%...%%` 토큰을 data URI로 치환 | `build.py:main` | 미작성 | 코드 확인 |
| PNG 렌더 {#f-render} | `.canvas`를 라이트·다크 PNG 쌍으로 캡처 | `render_png.py:main` | 미작성 | 코드 확인 |
| 전달 형식과 검증 절차 {#f-deliver} | HTML·PNG·TSX·artifact 내보내기 및 육안 체크리스트 | `SKILL.md:97~126` | 미작성 | 코드 확인 |
| 갤러리 공유 클라이언트 {#f-share} | PoW 풀이 후 PNG·메타 업로드 및 delete key 보관 | `share.py:submit` | 부속 | 코드 확인 |
| 갤러리 제출 intake {#f-intake} | 챌린지 발급, PoW 검증, multipart·PNG 크기 검사 | `site/src/features/submit/server/intake.ts` | 부속 | 코드 확인 |
| 갤러리 게시와 심사 {#f-publish} | WebP·JPEG 변환, R2 저장, Workers AI 심사, Neon insert | `site/src/features/submit/server/submit.ts` | 부속 | 코드 확인 |
| 갤러리 읽기: 목록·상세·OG·파일 {#f-read} | 게시된 스택 목록, 상세, OG 이미지, 캐시 서빙 | `site/src/server.ts` | 부속 | 코드 확인(일부) |
| 갤러리 투표·신고 {#f-vote} | voter pass 쿠키 기반 추천 및 누적 신고 숨김 | `site/src/features/stack/server/vote.ts` | 부속 | 추론 |
| 갤러리 관리자 {#f-admin} | 대기열 심사, 제출 모드(`open`·`review`·`closed`) 전환 | `site/src/features/admin/server/moderate.ts` | 부속 | 추론 |
| 갤러리 계정·내 글·삭제 {#f-account} | GitHub 로그인 프록시, 내 글 관리, delete key 삭제 | `site/src/lib/auth.ts` | 부속 | 추론 |

## 더 자세히 읽으려면 {#more span=12}

공개된 상세:

- 아직 없음 (참고: 별도 작성된 [워크플로 흐름 설명](page:workflow.html))

상세 후보(요청하면 만든다):

- 로고 수집 벤더·커뮤니티 공식 세트 — 기능 2·3 · AWS/GCP/Azure/Databricks/k8s/CNCF 매칭 규칙과 별칭 표가 길어 개요에서 생략
- 갤러리 제출·심사 파이프라인 — 기능 8~10 · PoW 검증, R2 저장, Workers AI 심사 분기는 부속 배포 단위라 개요에서 생략

@callout level=open-question title="확인하지 못한 것"
| `site/src/components/`와 페이지 컴포넌트(`*-page.tsx`), `fetch_icons.py` 상단 별칭 표(60~254행), `moderation.ts` 64행 이후 AI 모델 설정은 읽지 않았다.
| 외부 로고 API 응답, Playwright 렌더, 갤러리 서버 호출은 실행하지 않아 정적 코드·문서 기준이다.

분석 문서: `visualization/reports/stack-diagram/overview.md`, 기능 스펙 0개(범위 승인 대기), 질문 0개.
