# SPEC: 1.8초가 0.4초가 되기까지 (storyline A)

GOAL:    a stranger finishes knowing "김도윤은 느린 API를 측정으로 찾아 고치는 개발자" and remembers 1.8초 → 0.4초.
OUTPUT:  HyperFrames, 1920 x 1080, 30 fps
TIME:    28.5 s x 30 = 855 frames. No music (no HeyGen sign-in, see SOUND). Clock = on-screen events.

LOOK:    ground #F7F7F5 flat, no texture; ink #111111; accent #E8590C only on the improved number of a beat
         (0.4초, 35%, 8분, 22회) and nowhere else.
         cause greys: #9E9E97 (N+1), #B9B9B3 (index), #D3D3CD (repeat lookup).
         display: Pretendard 800, counter 200 px tracking -4%; titles Pretendard 700 64 px tracking -2%;
         labels Pretendard 600 32 px; note Pretendard 500 28 px #6B6B66.
         medium: a profiler timing bar. One bar, 1600 x 96 px, left edge x=160, top y=600, square ends.
         1.8 s = 1600 px (888.9 px per second). No shadows, no grain, no vignette.
OBJECTS: the timing bar (reads as a profiler span: flat, a 2 px ink tick at its start and end, a 0 s / time axis
         label under the start); the counter (big seconds number, top-left x=160 y=200).
         Bar segments (illustrative split, the source gives only the total): base 0.4 s (356 px, ink),
         N+1 0.7 s (622 px), index 0.4 s (356 px), repeat lookup 0.3 s (266 px).
MOTION:  enter expo.out 0.6 s; cut-away power3.in 0.35 s; slide-to-close power2.inOut 0.4 s;
         counter steps power2.out 0.4 s; titles per-word blur 6 px → 0, 0.13 s, 0.067 s apart, no translate.
         Bar growth in s1 is linear (it is a progress).

SHOTS:   (seconds, frames)
  s1 hook    0.0–4.0  (0–120):   bar grows left→right linearly 0→1600 px over 0.2–2.4 s while the counter ticks
             0.0→1.8초. Title "피크 시간, 주문 조회 p95" in at 0.1. Lands still at 2.4; hold. Hands off: the full bar.
  s2 causes  4.0–9.0  (120–270): same full bar; at 0.3 it splits into 4 segments with 6 px gaps (base stays ink).
             Labels with 2 px leader lines appear under each cause as it greys in: "N+1 쿼리" 0.8,
             "인덱스 누락" 1.5, "같은 상품 반복 조회" 2.2. Title "측정해 보니, 원인은 셋". Note "구간 비율은 설명용 예시".
  s3 fixes   9.0–16.0 (270–480): three cuts at 0.8 / 2.8 / 4.8: the cause segment collapses (power3.in 0.35 s),
             its label swaps to the fix ("selectinload로 쿼리 수 감소", "복합 인덱스 추가", "Redis 상품 cache"),
             the segments to its right close the gap, the counter steps 1.8 → 1.1 → 0.7 → 0.4.
             Scissors sound on each cut. Hands off: the 356 px ink base bar.
  s4 payoff  16.0–20.0 (480–600): the base bar floods accent (0.4 s power2.inOut); counter "0.4초" in accent;
             secondary line "DB CPU 70% → 35%" at 1.2 with 35% in accent. Chime at 0.15. Holds.
  s5 deploy  20.0–24.5 (600–735): title swaps to "배포 시간"; the bar regrows grey to 1600 px = 40분 (0.6 s expo.out),
             then is cut to 320 px = 8분 at 1.6 (accent). Counter "40분" → "8분". Line "월 배포 4회 → 22회" at 2.4.
  s6 claim   24.5–28.5 (735–855): bar exits (scaleX→0 power3.in 0.3 s). "느린 API를 측정으로 찾아 고칩니다"
             per word grey→ink; at 1.6 "김도윤 · 백엔드 개발자" per letter. Last line holds ≥ 2 s.

SOUND:   no bed. sfx_002 (scissors, CC BY — credit) on the three cuts; sfx_003 (bundled chime) at 16.15.
BANNED:  dark void; glow/particles; gradients; cream paper + serif; centred everything; fade-and-slide-up;
         three cards in a row; KPI grid; logo in a corner; text moving after it lands; any number not in the source
         shown as fact (the segment split is labelled as an example).
QA:      f60 (s1 bar half grown, counter ~0.9), f119 (s1 end: full bar, 1.8초), f160 (s2 three labels visible),
         f300 / f360 / f420 (after each cut, counter 1.1 / 0.7 / 0.4), f540 (accent bar + 0.4초 + CPU line),
         f700 (8분 bar), f850 (claim + name, nothing else).
