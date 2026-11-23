# REVIEW: 1.8초가 0.4초가 되기까지

## Creative calls
- Built storyline A (one timing bar worked from 1.8 s to 0.4 s, then reused for 배포 40분 → 8분). Not built: B "주문 한 건의 여행", C "22번" (`STORYLINES.md`).
- The 1.8 s split into four segments (0.4 / 0.7 / 0.4 / 0.3 s) is illustrative; the source gives only the total and the end value. It is labelled "구간 비율은 설명용 예시" on screen. Intermediate counter values 1.1 / 0.7 are part of that illustration.
- Korean text needs a non-bundled font: Pretendard Variable (OFL) in `assets/fonts/`, one `@font-face` per scene.
- No music: not signed in to HeyGen, so no catalog bed. SFX only: Openverse "scissors" (CC BY 3.0, credit in `.media/audio/sfx/CREDITS.md`) on the three cuts, bundled chime at the payoff.

## Measured vs looked
- Measured: `check --json` (lint, runtime, layout, contrast 36/36, craft, audio). Looked: `snapshot --review` beat, seam and phone sheets, plus exact-time stills around the fixes scene.
- Not checked: the sound was not heard; motion between beats was sampled only at 9.3–15.5 s.

## Notes
- P0 (fixed) t=9.3s · fixes · all four titles stacked visible and counter showing 0.7초 → `immediateRender: false` on the swap and counter tweens · layout unchanged.
- P0 (fixed) t=24.8s · claim · name visible at 30% over the outgoing bar → letters start at opacity 0.
- P1 (open) t=16.15s · payoff · chime `sfx_003.mp3` has 0.403 s of leading silence, so it sounds at 16.56 s, ~0.45 s after the bar floods (16.1 s); found by `audio --json` after render, not by `check` → `data-start="15.75"` or `data-media-start="0.4"`.
- P1 (kept) phone sheet · labels 28–32 px (axis, cause labels, the "예시" note) are hard to read at 360 px → raise to ≥ 40 px if the film goes to mobile.
- P2 (kept) t=4.0s · seam hook→causes · the start tick and "요청 시작 0초" axis label drop at the cut → carry them into causes/fixes.
- P2 (kept) t=20.3s · deploy · counter is empty for ~0.2 s between 0.4초 and 40분.

## Warnings kept on purpose
- None. The two `craft/line_unread` warnings came from title markup that differed across the seam (per-word `<span>` in one scene, one text node in the next), so the checker did not join them as one line. Matching the markup removed both.

## Weakest shot
- s5 deploy: the bar regrowing grey then cutting to 8분 is fast (1.6 s) and the "월 배포 4회 → 22회" line lands only 2.1 s before the cut. With more time: give deploy 1 s more and drop the GitHub Actions line.
