# Cinematography and Direction Bible

Use this reference during Phase 1 (Script Breakdown) and Phase 3 (Scene Rendering) to direct camera angles, framing, lighting, emotional pacing, and transitions.

## 1. The 7-Shot Short Film Arc (Adapt to Your Genre)

When a user provides a short story or narrative script without explicit shot divisions, map the story onto this flexible 7-shot emotional arc (totaling 40 to 80 seconds at 24 fps). Adapt every visual beat to the script's actual genre (drama, sci-fi, fantasy, documentary, or fable):

1. **Shot 1 - Extreme Wide Establishing (EWS, 6-9s)**: Establish the world, time of day, weather, and mood. Place the subject small within the environment. Slow camera push-in or lateral pan. Transition in: `fade_from_black (1.2s)`.
2. **Shot 2 - Intimate Scale / Texture Detail (CU/Insert, 5-7s)**: Cut close to a quiet tactile detail that grounds the story emotionally (a bird on a shoulder, rain on a window, a hand resting on a notebook, glowing embers).
3. **Shot 3 - Catalyst Close-Up (CU, 5-8s)**: The turning point or inner spark. Eyes lift, a lamp clicks on, a core ignites, a decision forms. Shift lighting temperature subtly from cool shadow toward warm key light. Slow push-in (`1.0x -> 1.10x`).
4. **Shot 4 - Framed Hero Shot (MS/WS, 7-10s)**: Pull back to show the protagonist in context, framed naturally by environment-matched foreground silhouettes (trees in a forest, building edges in a city, window frame indoors).
5. **Shot 5 - Perspective / Angle Shift (High, Low, or POV, 4-6s)**: Break visual rhythm with a fresh angle (looking up at the sky or skyline, over-the-shoulder view of work, or wide silhouette). Builds anticipation before the peak beat.
6. **Shot 6 - Climax Motion Shot (Dynamic Tracking / Push-In, 8-12s)**: Peak emotional or kinetic energy. Strongest rim lighting, broadest parallax motion, and full musical swell (optionally preceded by a `0.4s` breath of acoustic silence).
7. **Shot 7 - Quiet Emotional Bookend (WS, 6-9s)**: Return to the opening framing or visual motif, now transformed by what happened. Hold 2 seconds of stillness, then `fade_to_black (1.8s)`.

For shorter scripts (25 to 35 seconds), compress to 5 shots: `EWS -> Detail/Catalyst CU -> Framed Hero -> Climax Motion -> Emotional Bookend`.

## 2. Shot Scales and Anti-Repetition Rules

- **Never Repeat the Same Shot Scale Twice in a Row**: Alternate between Wide (`EWS`/`WS`), Medium (`MS`), Close-Up (`CU`), and Insert/Angle shots so the edit feels alive rather than stagnant.
- **EWS (Extreme Wide Shot)**: Subject height is 5% to 15% of frame height. Horizon sits near `35%` or `68%` height (Rule of Thirds).
- **WS (Wide Shot)**: Full subject is 45% to 65% of frame height, surrounded by environment.
- **MS (Medium Shot)**: Subject framed from waist/chest up (`60% to 80%` of frame height).
- **CU / Insert**: Face, hands, or key object fills 50% to 75% of the frame with softened background.
- **Environment-Matched Foreground Vignette**: Only use dark foreground silhouettes that belong naturally to the scene (`forest` trunks/vines, `urban` building edges/wires, `interior` window/doorway frame, or `none` for open skies/interiors).

## 3. Camera Movement and Parallax Math

Never move cameras linearly. Always pass normalized shot progress `t` (`0.0` to `1.0`) through an easing curve:

- **Smoothstep (gentle drift)**: `s(t) = t * t * (3 - 2 * t)`
- **Cubic Ease-In-Out (cinematic push/pan)**: `4*t^3` for `t < 0.5`, else `1 - (-2*t + 2)^3 / 2`
- **Ease-Out Expo (dramatic reveal / stop)**: `1 - 2^(-10 * t)`

Apply **Parallax Depth Multipliers** across a 4-layer scene:

- **Layer 1 (Sky & Sun/Moon)**: `0.05x` camera offset.
- **Layer 2 (Far Mountains / Clouds / Skyline)**: `0.25x` camera offset.
- **Layer 3 (Midground Stage & Characters)**: `1.00x` camera offset.
- **Layer 4 (Foreground Silhouettes & Particles)**: `1.35x` to `1.55x` camera offset.

## 4. Curated Cinema Lighting Palettes

Select one primary palette per scene and shift color temperature gradually across the film (for example, cool twilight isolation -> warm sunrise resolve):

### A. Sunrise Forest / Ghibli Dawn

- `sky_top`: `#8bb8d4` | `sky_horizon`: `#fde3a7` | `mist`: `#eef3d8`
- `shadow`: `#243832` | `rim_light`: `#fff1b8` | `accent_glow`: `#f2c879`

### B. Mystic Twilight / Moonlit Night

- `sky_top`: `#0e1428` | `sky_horizon`: `#3b3f6b` | `mist`: `#6c7aa8`
- `shadow`: `#111322` | `rim_light`: `#a8dcff` | `accent_glow`: `#6ef3d6`

### C. Neon Noir / Late-Night City

- `sky_top`: `#090814` | `sky_horizon`: `#241438` | `mist`: `#3a1e52`
- `shadow`: `#0c0d18` | `rim_light`: `#ff4d94` | `accent_glow`: `#00e5ff`

### D. Golden Sunset / Warm Resolve

- `sky_top`: `#4d385c` | `sky_horizon`: `#f4975c` | `mist`: `#f8cfa0`
- `shadow`: `#2d1b24` | `rim_light`: `#ffe49e` | `accent_glow`: `#ff7a3d`

### E. Stormy Sea / Moody Drama

- `sky_top`: `#18222c` | `sky_horizon`: `#4c6170` | `mist`: `#8ba0ad`
- `shadow`: `#0f161c` | `rim_light`: `#d7ecff` | `accent_glow`: `#f0b45b`

## 5. Transition Grammar and Typography Restraint

- **Hard Cut (`0.0s`)**: Default for scale contrast (`EWS -> CU`) and energetic momentum.
- **Cross Dissolve (`0.6s - 1.0s`)**: Passage of time or emotional reflection.
- **Dip to Gold / White (`0.4s - 0.6s`)**: Bright sunrise or climax release.
- **Fade from/to Black (`1.2s - 1.8s`)**: Strictly for film opening and closing.
- **Audio J-Cut**: Bring in the next shot's sound swell `0.5s` before the visual cut.
- **Typography**: Default to zero subtitles when visuals carry the story. If captions are used, fade them in softly, keep them inside 12% horizontal safe margins (`draw_cinema_caption`), and fade them out `0.25s` before any scene cut.
