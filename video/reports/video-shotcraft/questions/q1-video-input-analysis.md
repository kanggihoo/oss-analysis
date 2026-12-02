---
sha: "28c4648da7ad101cfdce7dd0576d646dca8dc439"
created: 2026-12-02
updated: 2026-12-02
sources:
  - SKILL.md
  - references/pipeline.md
  - references/aesthetic-rules.md
  - references/shots/ATTRIBUTION.md
  - assets/scripts/sfx-source.py
---

# Q1: video-shotcraft는 입력 영상을 어떻게 분석하나

## 결론

**입력 영상을 분석하는 코드는 없다.** 입력은 영상이 아니라 제품(프론트엔드 프로젝트·URL·녹화·스크린샷)이다(`SKILL.md` 36행 "用户提供了项目路径、网址、录屏或页面截图", 코드 확인). 자막 추출·전사·VLM 판독 파이프라인은 없다(`git grep`으로 whisper·transcri·asr 0건, 코드 확인).

영상을 "보는" 곳은 세 군데뿐이고, 모두 **프레임 이미지를 agent가 직접 보는** 방식이다. 전사로 토큰을 아끼는 설계가 아니다.

| 어디서 | 무엇을 | 근거 | 검증 수준 |
|---|---|---|---|
| 사용자가 참고 영상을 줬을 때 | ffmpeg `select=eq(n,…)`로 약 100프레임 → `tile=4x5` contact sheet → agent가 동작·전환·효과마다 "手法 / 参考片实现 / 取舍" 3열 표로 분해해 설계 spec에 기록 | `references/pipeline.md` 74~78행, `references/aesthetic-rules.md` P2 | 문서 확인(실행 코드 없음, agent가 따르는 지시) |
| 자기 렌더 결과 검수 | `npx remotion still`로 정지 프레임, 완성 mp4에서 ffmpeg로 키프레임 추출해 다시 봄. 최종 검수는 깨끗한 컨텍스트 subagent | `references/pipeline.md` 222~228행, `SKILL.md` 核心理念 8 | 문서 확인 |
| 소리 | 오디오 파일을 ffprobe·ffmpeg로 디코딩해 10ms RMS 에너지·피크·활성 구간을 숫자로 냄(내용 이해 아님). BGM은 librosa 비트 격자 피팅 | `assets/scripts/sfx-source.py` `analyze`(223행), `references/music-beat-sync.md` | 코드 확인 / 비트는 문서 |

샷 카드 124장 자체는 작성자가 공개 홍보 영상·사이트를 연구해 손으로 다시 구현한 결과다(`references/shots/ATTRIBUTION.md` "所有实现均为从零重写"). 그 분석 과정은 레포에 없다.

## 비교: 같은 폴더의 다른 레포

- 질문에 나온 "자막 추출·전사 → 필요하면 프레임 잘라 AI에 전달" 방식은 [claude-video](../../claude-video/overview.md)(`/watch`)다: yt-dlp 캡션 → 없으면 Whisper 전사 → ffmpeg scene/uniform 프레임 → agent가 프레임을 Read.
- "영상을 받아 분석하고 재현 계획을 만드는" 쪽은 [rea-video](../../rea-video/overview.md)다: shot 분할 → 제작방식 판정(결정 규칙 + VLM/agent 융합) → 재제작 계획.
- video-shotcraft는 그 뒤 단계, 즉 **만드는 쪽**이다.
