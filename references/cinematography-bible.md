# Cinematography and Direction Bible (v2)

Use this reference during Phase 1 (Beat Sheet) and Phase 3 (Scene Rendering) to direct camera angles, framing, lighting, color grading, and transitions at theatrical quality.

## 1. The 12-Shot Theatrical Short Film Blueprint

Modeled on masterwork short films like *The Moss Keeper*, map full stories (50 to 85 seconds at 24 fps) onto this dynamic, non-repetitive shot arc:

1. **Shot 1 - Extreme Wide Establishing Pan (EWS, 5-7s)**: Slow pan across misty landscape, skyline, or ocean at golden/blue hour. Place the protagonist small in the distance. `fade_from_black (1.2s)`.
2. **Shot 2 - Wide Framed Tableau (WS, 5-6s)**: Reveal the hero's world with dark environment-matched foreground framing (trees, girders, window frame, rocks). Stillness and gentle wind/ambient motion.
3. **Shot 3 - Intimate Scale Insert (CU/Insert, 4-5s)**: Close-up on a small living companion or tactile detail (bird landing on mossy shoulder, raindrop on glass, hand on notebook). Establishes tenderness and scale.
4. **Shot 4 - Face / Expression Close-Up (CU, 4-5s)**: Tight framing on protagonist's face or visor. Introduce a subtle light shift or lens glint (`draw_lens_glint`) signaling inner awakening.
5. **Shot 5 - Catalyst Mechanism / Spark (ECU, 4-5s)**: Extreme close-up on the inciting spark (core igniting, lamp switching on, eyes opening). Shift temperature from cool shadow to warm `accent_glow`.
6. **Shot 6 - Cause-and-Effect World Insert (Insert, 2-3s)**: Quick cut to the environment reacting — water pond rippling (`draw_water_ripples`), dust vibrating off a desk, or lights flickering.
7. **Shot 7 - Reaction / Flock / Scatter (WS, 3-4s)**: Secondary life reacts — the small companion startles and a flock of birds bursts across the horizon (`draw_bird_flock`), building kinetic momentum.
8. **Shot 8 - Weighted Hero Rise (WS, 6-8s)**: Hero stands, steps forward, or acts with heavy physical weight — billowing dust plumes (`draw_dust_billow`), falling debris/leaves, and damped impact camera shake.
9. **Shot 9 - Dramatic Vertical POV (Worms-Eye or Birds-Eye, 3-4s)**: Bold vertical perspective shift (looking straight up through a canopy or skyscrapers into sunbeams) creating breathless anticipation.
10. **Shot 10 - Ignition / Pre-Climax Angle (Rear 3/4 or Low-Angle, 3-4s)**: Fresh camera angle (never repeating Shot 8). Acoustic drop-to-silence for `0.4s` right before the peak trigger.
11. **Shot 11 - Aerial / Climax Tracking (Top-Down -> Dynamic Tracking, 8-12s)**: Peak visual energy — expanding shockwave ring (`draw_shockwave_ring`), brief whiteout/gold flash, then dynamic low-angle tracking through clouds or lights with a curved contrail (`draw_contrail`).
12. **Shot 12 - Quiet Emotional Bookend (WS, 6-9s)**: Return to the exact Shot 2 framing, now transformed (empty clearing with fading contrail, swirling leaves, and the small companion returning to look up). Hold stillness, then `fade_to_black (1.8s)`.

For compact 30 to 45 second films, use 8 shots by keeping the core rhythm: `EWS -> Scale Insert -> Catalyst ECU -> World Reaction Insert -> Hero Rise -> Vertical POV -> Climax Tracking -> Emotional Bookend`.

## 2. Anti-Repetition & Framing Rules

- **Never Repeat Shot Scale Twice in a Row**: If Shot N is a Medium Shot, Shot N+1 MUST jump to a Close-Up, Insert, Extreme Wide, or bold vertical angle.
- **Environment-Matched Foreground Vignette**: Frame Wide shots with dark foreground silhouettes belonging strictly to that world (`forest` trunks/vines, `urban` building edges/girders, `interior` window/doorway mullions, `cliff` jagged rock ledges). Never mix forest foliage into a city or indoor room.
- **Horizon & Rule of Thirds**: Place horizons at `35%` or `68%` height (never dead center `50%` unless intentionally symmetrical).

## 3. Camera Movement and Parallax Math

Always ease normalized shot progress `t` (`0.0` to `1.0`) — never use raw linear motion:

- **Smoothstep (gentle drift)**: `s(t) = t * t * (3 - 2 * t)`
- **Cubic Ease-In-Out (cinematic push/pan)**: `4*t^3` for `t < 0.5`, else `1 - (-2*t + 2)^3 / 2`
- **Ease-Out Expo (dramatic reveal / stop)**: `1 - 2^(-10 * t)`

Parallax depth multipliers across the 4-layer world:

- **Layer 1 (Sky & Sun/Moon)**: `0.05x` camera offset.
- **Layer 2 (Far Mountains / Clouds / Skyline)**: `0.25x` camera offset.
- **Layer 3 (Midground Stage & Characters)**: `1.00x` camera offset.
- **Layer 4 (Foreground Framing & Particles)**: `1.35x` to `1.60x` camera offset.

## 4. Curated Cinema Lighting Palettes

Stick to 1 palette per scene (defined in `scripts/cinema_engine.py`):

- **`sunrise_forest` (Ghibli Dawn)**: Cerulean `#8bb8d4` -> Golden Peach `#fde3a7`, Mist `#eef3d8`, Deep Pine `#243832`, Rim `#fff1b8`, Accent `#f2c879`.
- **`mystic_twilight` (Moonlit Magic)**: Midnight `#0e1428` -> Dusk Violet `#3b3f6b`, Mist `#6c7aa8`, Obsidian `#111322`, Rim `#a8dcff`, Accent `#6ef3d6`.
- **`neon_noir` (Cyberpunk / Late-Night City)**: Void `#090814` -> Dark Magenta `#241438`, Mist `#3a1e52`, Asphalt `#0c0d18`, Rim `#ff4d94`, Accent `#00e5ff`.
- **`golden_sunset` (Desert / Epic Climax)**: Plum `#4d385c` -> Tangerine `#f4975c`, Mist `#f8cfa0`, Umber `#2d1b24`, Rim `#ffe49e`, Accent `#ff7a3d`.
- **`stormy_sea` (Coastal Drama)**: Storm Slate `#18222c` -> Steel `#4c6170`, Mist `#8ba0ad`, Abyss `#0f161c`, Rim `#d7ecff`, Accent `#f0b45b`.

## 5. Transition Grammar

- **Hard Cut (`0.0s`)**: Primary cinema cut for scale contrast (`EWS -> Insert`), cause-and-effect reactions (`Core -> Pond Ripple`), and angle shifts.
- **Cross Dissolve (`0.6s - 1.0s`)**: Time passage or emotional drift.
- **Dip to Gold / White (`0.4s - 0.6s`)**: Launch blast, sunrise breakthrough, or blinding light impact.
- **Fade from/to Black (`1.2s - 1.8s`)**: Strictly for opening and closing the film.
- **Audio J-Cut (`0.5s - 0.8s`)**: Let the next shot's sound swell enter before the visual cut.
