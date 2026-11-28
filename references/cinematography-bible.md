# Cinematography and Direction Bible

Use this reference during Phase 1 (Script Breakdown) and Phase 3 (Scene Rendering) to direct camera angles, framing, lighting, color grading, and transitions like an experienced animation director.

## 1. The 7-Shot Classic Short Film Arc

When a user provides a short story or narrative paragraph without explicit shot divisions, map the story onto this proven 7-shot emotional arc (totaling 45 to 80 seconds at 24 fps):

1. **Shot 1 - Extreme Wide Establishing (EWS, 7-10s)**: Establish the world, time of day, weather, and scale. Place the main subject small in the distance amidst mist, skyline, or landscape. Slow camera push-in or gentle lateral drift. Transition in: `fade_from_black (1.2s)`.
2. **Shot 2 - Intimate Scale Detail (CU/Insert, 6-8s)**: Cut close to a quiet living detail (a bird on a mossy shoulder, raindrop on a window, hand gripping a compass, glowing embers). Establishes texture, tenderness, and scale contrast. Subtle breathing/wind motion.
3. **Shot 3 - Catalyst Close-Up (CU, 6-9s)**: The inciting spark. A core ignites, eyes open, a letter unfolds, a door cracks open. Shift lighting temperature (cool shadow -> warm golden or electric glow). Slow push-in (`1.0x -> 1.12x`).
4. **Shot 4 - Framed Hero Reveal (MS/WS, 9-12s)**: Pull back to reveal the protagonist in full, naturally framed by dark foreground elements (tree trunks, pillars, doorway, overhanging foliage). Show weight and momentum via falling debris, dust motes, or cape sweep. Add subtle camera shake (`2-4 px`) on heavy movement.
5. **Shot 5 - Dramatic Angle Shift / POV (Worms-Eye or Birds-Eye, 5-7s)**: Break visual rhythm with a bold vertical perspective (looking straight up through a forest canopy into sunbeams, or looking down from a rooftop ledge). Builds anticipation right before the climax.
6. **Shot 6 - Dynamic Climax Tracking (Low-Angle Tracking, 10-14s)**: Maximum visual energy. Protagonist leaps, flies, runs, or confronts the peak moment against sweeping clouds, city lights, or storm skies. High parallax speed, motion trails, wind streaks, strong rim lighting.
7. **Shot 7 - Quiet Emotional Bookend (WS, 8-11s)**: Return to the exact framing of Shot 4 (or Shot 1), now transformed by the climax. Swirling leaves, fading light trail, or a small companion looking up into the empty sky. Hold stillness, then `fade_to_black (1.8s)`.

For shorter scripts (25 to 35 seconds), compress to 5 shots: `EWS -> Catalyst CU -> Hero Reveal -> Climax Tracking -> Emotional Bookend`.

## 2. Shot Scales and Framing Rules

- **EWS (Extreme Wide Shot)**: Subject height is 5% to 15% of frame height. Horizon sits in the lower third (`y = 0.65 * H`) for vast skies or upper third (`y = 0.35 * H`) for vast terrain.
- **WS (Wide Shot)**: Full body of protagonist is 45% to 65% of frame height, surrounded by environment.
- **MS (Medium Shot)**: Protagonist framed from waist/knees up (`65% to 85%` of frame height). Ideal for expressive gestures.
- **CU (Close-Up)**: Face, core, or key object fills 50% to 75% of the frame. Background softens with mist/haze.
- **Natural Foreground Vignette**: In Wide and Medium shots, place dark silhouettes (tree trunks, vines, grass blades, window frames, girders) along the left 12%, right 12%, top 10%, and bottom 10% of the frame. This immediately creates theatrical depth and directs the eye to the center.

## 3. Camera Movement and Parallax Math

Never move cameras linearly. Linear motion starts and stops abruptly and looks amateurish. Always pass normalized shot progress `t` (`0.0` to `1.0`) through an easing curve:

- **Smoothstep (gentle drift)**: `s(t) = t * t * (3 - 2 * t)`
- **Cubic Ease-In-Out (cinematic push/pan)**: `4*t^3` for `t < 0.5`, else `1 - (-2*t + 2)^3 / 2`
- **Ease-Out Expo (dramatic reveal / stop)**: `1 - 2^(-10 * t)`

Apply **Parallax Depth Multipliers** when panning or zooming across a 4-layer scene:

- **Layer 1 (Sky & Sun/Moon)**: `0.05x` camera offset (almost stationary).
- **Layer 2 (Far Mountains / Clouds / Skyline)**: `0.25x` camera offset.
- **Layer 3 (Midground Stage & Characters)**: `1.00x` camera offset (world anchor).
- **Layer 4 (Foreground Silhouettes & Particles)**: `1.35x` to `1.60x` camera offset (moves faster than midground, creating instant 3D illusion).

Add subtle organic camera life:

- **Handheld Micro-Drift**: `dx = 3.0 * sin(t * 2.1)`, `dy = 2.0 * cos(t * 1.7)` (keeps static shots feeling alive).
- **Impact Shake**: Exponentially damped noise `amp * exp(-8 * local_t) * sin(local_t * 65)` triggered at footsteps, landings, or ignitions.

## 4. Curated Cinema Lighting Palettes

Select one primary palette per scene and stick to it so color harmony never breaks. Every palette defines 6 coordinated hex colors:

### A. Sunrise Forest / Ghibli Dawn (Reference Default)

- `sky_top`: `#8bb8d4` (soft cerulean)
- `sky_horizon`: `#fde3a7` (warm golden peach)
- `mist`: `#eef3d8` (luminous morning haze)
- `shadow`: `#243832` (deep pine teal-green)
- `rim_light`: `#fff1b8` (warm sun rim)
- `accent_glow`: `#f2c879` (amber gold)

### B. Mystic Twilight / Moonlit Magic

- `sky_top`: `#0e1428` (midnight indigo)
- `sky_horizon`: `#3b3f6b` (dusk violet)
- `mist`: `#6c7aa8` (silver-blue fog)
- `shadow`: `#111322` (obsidian slate)
- `rim_light`: `#a8dcff` (cool moonlight)
- `accent_glow`: `#6ef3d6` (ethereal cyan)

### C. Neon Noir / Cyberpunk Rain

- `sky_top`: `#090814` (void black-violet)
- `sky_horizon`: `#241438` (hazy magenta-dark)
- `mist`: `#3a1e52` (neon smog)
- `shadow`: `#0c0d18` (wet asphalt)
- `rim_light`: `#ff4d94` (hot neon pink)
- `accent_glow`: `#00e5ff` (electric cyan)

### D. Golden Sunset / Desert Epic

- `sky_top`: `#4d385c` (dusky plum)
- `sky_horizon`: `#f4975c` (burnt tangerine)
- `mist`: `#f8cfa0` (warm dust haze)
- `shadow`: `#2d1b24` (deep umber-violet)
- `rim_light`: `#ffe49e` (molten gold)
- `accent_glow`: `#ff7a3d` (ember orange)

### E. Stormy Sea / Dramatic Monochrome-Blue

- `sky_top`: `#18222c` (storm slate)
- `sky_horizon`: `#4c6170` (overcast steel)
- `mist`: `#8ba0ad` (sea spray)
- `shadow`: `#0f161c` (deep abyss)
- `rim_light`: `#d7ecff` (lightning flash white-blue)
- `accent_glow`: `#f0b45b` (lighthouse amber)

## 5. Transition Grammar

Use transitions deliberately to control pacing and emotion:

- **Hard Cut (`0.0s`)**: Default for energetic action, scale contrast (Shot 1 EWS -> Shot 2 CU), and angle shifts (Shot 4 Hero -> Shot 5 Canopy POV).
- **Cross Dissolve (`0.6s - 1.2s`)**: Signals passage of time, dreamlike flow, or gentle emotional shift (Shot 2 -> Shot 3, or Shot 6 -> Shot 7).
- **Dip to Gold / White (`0.5s - 0.8s`)**: Use on moments of blinding light, sunrise breakthrough, teleportation, or awakening climax.
- **Fade from Black (`1.0s - 1.5s`) / Fade to Black (`1.5s - 2.2s`)**: Reserve strictly for film opening and film closing.
- **Audio L-Cut / J-Cut**: Start the next shot's musical swell or wind rush `0.5s to 1.0s` before the visual cut (J-Cut) so transitions feel seamless and theatrical.


## v29.0 Unified /cinema Master Engine (Zero-PowerPoint Law)
- **Unified `/cinema` Pipeline (`scripts/cinema_master.py`)**: Fuses continuous 2.5K/4K documentary evidence-board camera sweeps (`build_4k_documentary_board`, `sample_board_camera`), true 3D perspective geometry (`tilt_3d_layer`), 180-deg whip-pans & optical light-leak luma mattes (`editor_fx.py`), impact camera shake, cinema `.cube` LUTs + halation (`color_grade.py`), `Inter Display` typography (`font_resolver.py`), and 67 real studio MP3 SFX (`sound-effects/`) into ONE cohesive `/cinema` engine.
- **Strict Zero-PowerPoint Law**: Never render 2-column 'left paragraph + right icon' slides in `/cinema`. Every shot must be full-bleed visual storytelling paired with a single crisp 1-line cinema subtitle (`draw_cinema_subtitle`) inside 2.39:1 letterbox bars.

- **Aspect Safe-Frame & High Shot-Density Law (`safe_margins()`, `validate_cinema_pacing()`)**: Always fit every title, diagram, board card, and subtitle strictly inside `safe_margins(w, h)` (especially 9:16 vertical safe zones: `8%` side, `11%` top, `15%` bottom). Target **3.5–4.8s average shot length**: a 60s cinema video must have **>= 13 distinct shots/beats**, and a 2-minute (120s) video must have **>= 25 distinct shots/beats** (mixing establishing wides, macro close-ups, 3D geometry, documentary board sweeps, split comparisons, and impact reveals—never holding one shot for 10–15s).
