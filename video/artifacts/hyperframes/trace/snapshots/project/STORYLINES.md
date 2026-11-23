# Storylines: 김도윤 포트폴리오 explainer

Source: `portfolio.md` (가상 샘플). The one idea: "이 사람은 느린 API를 측정으로 찾아서 고친다." Every number below comes from the source.

Assumptions: 25–30 s, 1920×1080, 30 fps, no voiceover, on-screen text in Korean. Music: free local bed if `/media-use` finds one without a HeyGen sign-in, else silent with one line on how to add it. No paid items.

## A. 1.8초가 0.4초가 되기까지 (recommended: one concrete example worked start to finish, the explainer spine)

- Device + form: a number lands / the worked example · one frame that rebuilds.
- What the viewer sees and feels: one real order-lookup request drawn as a long timing bar labelled 1.8 s; each cause (N+1 queries, missing index, repeated product lookups) appears as a segment of that bar and is cut away by its fix until the bar is 0.4 s. The viewer feels the slowness, then the relief, and learns how this developer works.
- First two seconds: a bar already crawling across the frame with the label "주문 조회 p95 1.8초" ticking up; nothing else on screen.
- Beats: hook (slow bar) → tension (bar splits into 3 causes) → fix 1 selectinload → fix 2 index → fix 3 Redis cache → payoff 0.4초 + DB CPU 70%→35% → second proof: the same bar becomes 배포 40분→8분 → claim "느린 API를 측정으로 찾아 고칩니다" → name card 김도윤.
- Look: white ground #F7F7F5, ink #111, one accent (signal orange) only on the number that improves; a monospace-free sans; the medium is a profiler/flame-graph chart.
- Sound: low ticking pulse while the bar is slow, a click on each cut, the bed opens at 0.4 s.

## B. 주문 한 건의 여행

- Device + form: the object is the explanation · a flight through one world.
- What the viewer sees and feels: a single order request travels as a dot through a diagram that grows (API → DB → Redis), stopping at each place where it used to wait; then a deploy pipeline (test → build → deploy, blue/green) appears as the next stop on the same map. Systematic, calm.
- First two seconds: a dot labelled "GET /orders/123" leaves a phone icon and hits a wall of 30 repeated DB calls.
- Beats: hook (request) → N+1 wall → index → cache shortcut → arrives 0.4 s → camera pans to the pipeline → 40분→8분, 4회→22회 → claim → name.
- Look: blueprint-free light grey ground, thin ink lines, accent on the travelling dot only.
- Sound: soft whoosh following the dot, a bright tick when the shortcut opens.

## C. 22번 (bold)

- Device + form: type carries the argument · cut on the beat.
- What the viewer sees and feels: giant kinetic numbers only — 1.8 → 0.4, 70% → 35%, 40 → 8, 4 → 22 — each slammed over a full-bleed colour field, cut on the beat; confident and fast.
- First two seconds: "1.8초" fills the frame in black on orange, and is struck through on the first beat.
- Beats: 1.8→0.4 → 70→35 → 40→8 → 4→22 → "측정으로 찾아 고칩니다" → 김도윤.
- Look: alternating full-bleed orange / off-black fields, one heavy display face at 40% frame height.
- Sound: 120 bpm percussive bed, every number lands on a downbeat.
