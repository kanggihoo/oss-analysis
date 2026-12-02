---
sha: "28c4648da7ad101cfdce7dd0576d646dca8dc439"
created: 2026-12-01
updated: 2026-12-01
---

# Next Session Plan: video-shotcraft

- **상위 개요**: [overview.md](./overview.md)

---

## 1. 이번 세션에서 확인한 범위

- [x] clone(`28c4648`)·라이선스 기록, feature map 18행(핵심 16/부속 2)·공유 계약 4건(overview 2절)
- [ ] 분석 목적 결정
- [ ] 구조도(archify)
- [ ] 사용자 스펙 범위 승인(overview 1절 "스펙 범위"는 "feature map만")

## 2. 해결되지 않은 남은 질문

- [ ] 목적이 없다. 후보: (a) agent skill 설계 학습(행 1~3·11 — 문서가 곧 구현), (b) `hyperframes`와 "만드는 쪽" 비교(행 4·5·8과 렌더 방식), (c) 워크벤치 재구현(행 12~14 + 매니페스트 계약).
- [ ] demo 수 152(파일) vs 150(README·`library.json` styleCount) 차이.
- [ ] 실행 확인 없음. 템플릿 렌더는 `template/`에서 `npm install`과 Chromium 다운로드가 필요해 허용이 필요하다.

## 3. 기능 스펙 후보

목적이 없어서 권장 범위를 내지 못했다. 임시 제안: 1(라우팅)·2(파이프라인)·4(카드 라이브러리)·10(SFX)과 공유 계약 "워크벤치 매니페스트".

## 4. 다음에 볼 파일 및 함수 (Next Entry Points)

`references/pipeline.md` 본문(단계 0~7) → `references/guided-free-creation.md` §5 "Gallery 镜头名称解析" → `references/workbench.md` §2 → `workbench/src/projectImport.ts` `buildProjectFromManifest` → `assets/scripts/sfx-source.py` `search`·`get`.
