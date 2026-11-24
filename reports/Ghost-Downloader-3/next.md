---
sha: "83aaefb67bc2641b3f0bfff9f3773f219e35963a"
created: 2026-11-24
updated: 2026-11-24
---

# Next Session Plan: Ghost-Downloader-3

- **상위 개요**: [overview.md](./overview.md)

---

## 1. 이번 세션에서 확인한 범위

- [x] 2장 1~4번: clone(`83aaefb`, clean), LICENSE(GPL-3.0), tokei, `git ls-files`, README, 엔진 핵심(`engine.py`·`loader.py`·`feature_service.py`) 본문, 13개 pack의 parser 진입점, feature map 24행.
- [ ] 2장 5번(구조도)·6번(범위 승인)은 아래 상태를 따른다.

---

## 2. 해결되지 않은 남은 질문 (Unresolved Questions)

- [ ] **분석 목적**: 미정. 정해야 feature map 세밀도(24행을 묶을지)와 권장 범위가 정해진다.
- [ ] 같은 목적의 주제 폴더가 없어 루트에 뒀다. 다운로더·프로토콜 pack 구조를 비교할 주제 폴더가 필요하면 옮긴다.
- [ ] Android 본체가 이 레포 밖에 있는지(`android/` 부재, `GLOSSARY-MAP.md`는 존재를 전제).
- [ ] `pyproject.toml` 버전 `4.5.1` vs `constants.py`·`versions.json` `4.5.11`.
- [ ] `VideoParser`(ffmpeg, priority 97)가 일반 영상 URL에서 무엇을 하려는지(컨테이너 인덱스 → 구간 다운로드·remux?). `task.py`·`container.py`를 열어야 안다.
- [ ] `TaskStore`·`NameConflictQueue`·`task_draft`·`category_service`는 시그니처와 용어집으로만 썼다(6·7행 `추론`).

---

## 3. 기능 스펙 후보

없음(질문 문서 없음).

---

## 4. 다음에 볼 파일 및 함수 (Next Entry Points)

범위 승인 후 첫 스펙: `부팅·엔진 조립·단일 인스턴스`(1행) 또는 `Feature Pack 시스템`(2행) → 선행이 없어 먼저 쓴다.

| 대상 파일 경로 | 함수 / 클래스 | 확인 목적 |
|---|---|---|
| `app/startup.py` | `createEngine`, `loadPacks` | Engine 구성 인자와 pack 로드 시점 |
| `app/models/pack.py` | `PackConfig`, `BinaryRuntime` | pack 설정 저장·런타임 설치 계약 |
| `app/models/task.py` | `Task.run`, `Task.updateStatus`, `TaskOptions` | 상태 집계·실행 순서 |
| `app/services/task_service.py` | `TaskStore.add`, `TaskStore.flush`, `loadSaved` | 이름 충돌·저장 형식 |
| `features/http_pack/task.py` | `HttpTaskStep.run`, `_emptyRightOf` | 분할·재분할·`.ghd` 기록 |

### 막힌 경로

없음.
