---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-24
updated: 2026-11-27
---

# Next Session Plan: Ghost-Downloader-3

- **상위 개요**: [overview.md](./overview.md)

---

## 1. 이번 세션에서 확인한 범위

- [x] 2장 1~6번: 분석 목적 확정(PySide6 UI 분리 + 핵심 pack 재사용을 위한 엔진 코어·계약 파악) 및 범위 승인(행 1~10).
- [x] 4장: 승인 범위 **행 1~10 기능 스펙 10건 모두 `ready`** (`boot-engine`, `feature-pack`, `link-routing`, `task-model`, `task-queue`, `name-conflict`, `task-draft`, `browser-bridge`, `aria2-rpc`, `cli`), Q1(`q1-aria2-and-differentiators.md`) 작성.
  - 검토 방식: `feature-pack`, `task-model`, `link-routing`, `name-conflict`, `task-queue`는 `lean-reviewer` 독립 검토 + 메인 점검, `boot-engine`, `task-draft`, `browser-bridge`, `aria2-rpc`, `cli`는 메인 점검, 재구현 미수행.

---

## 2. 해결되지 않은 남은 질문 (Unresolved Questions)

- [ ] PySide6 없이 재사용할 pack(`http_pack`, `ftp_pack`, `m3u8_pack`, `ffmpeg_pack`, `yt_dlp_pack`, `zip_pack`, 사이트 파생)의 `cards.py`/`setting_cards.py` import 위치(최상단 vs 지연 import) 점검.
- [ ] `pyproject.toml` 버전 `4.5.1` vs `constants.py`·`versions.json` `4.5.11`.

---

## 3. 기능 스펙 후보

없음(승인 범위 1~10행 완료).

---

## 4. 다음에 볼 파일 및 함수 (Next Entry Points)

| 대상 파일 경로 | 함수 / 클래스 | 확인 목적 |
|---|---|---|
| `features/http_pack/pack.py` 등 | 최상단 `import` 목록 | PySide6 없이 pack 단독 로드 가능 여부 확인 |

### 막힌 경로

없음.
