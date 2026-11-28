# Bundled sound library

`<skill>/sound-effects/` holds **66 usable sound effects** owned by this skill's owner, checked for duplicates and measured. `sound-effects/catalog.json` is the source of truth: per-sound `sync_ms`, `gain_db`, `filters`, intensity range, tags and notes. This page is the menu and the rules. When this page and the catalog disagree, trust the catalog.

**Use this library first for every sound cue.** Generate new sounds (ElevenLabs, `reference/elevenlabs-sfx.md`) or synthesize procedural ones only when no bundled sound fits the event. State the gap ("no realistic glass Foley in the library") before proposing a paid generation. A project's approved TASTE.md sound rules still override these defaults.

## Workflow for each cue
1. **Choose** from the event map below, or search: `python "<skill>/scripts/sfx_library.py" find <words>` (e.g. `find pop stagger`).
2. **Match the intensity.** Every sound has an intensity range (1 restrained to 5 hyper, the same scale as `visual-design.md` section 4). Don't use a sound whose minimum is above the project's intensity.
3. **Place it with the tool, not by eye:**
   `python "<skill>/scripts/sfx_library.py" place <id> <event_seconds> --level <dB> --input-index <n>`
   It prints the input path and an FFmpeg filter that applies any required highpass, adds the equal-loudness `gain_db` plus your `--level`, and offsets or trims the file so its sync point lands exactly on the event (tested to within 1 ms).
   - `hit` (transient): the contact lands on the frame. Used for clicks, pops and impacts.
   - `peak`: the climax lands on the event, so the sound starts *before* the cut. Used for risers, whooshes and swells.
   - `start`: the sound starts on the event. Used for beds, textures and typing runs.
4. **Set levels by role.** After `gain_db`, every sound sits at the same reference (loudest 100 ms = -18 dBFS RMS). Starting `--level` values under narration: clicks/ticks -14 to -10 · pops/notifications -12 to -8 · whooshes/sweeps -14 to -8 · impacts/bass -8 to -4 · beds/textures -20 to -14. Without narration, start about 6 dB higher. These are starting points only: verify them in a mixed preview (`local-sound-workflow.md`).
5. **Avoid machine-gun repetition.** Don't play the same file on more than ~3 identical consecutive events. Alternate within a family (e.g. clicks `09`/`10`/`12`, pops `25`/`37`/`07`) or vary the level by 1-2 dB.
6. **Record it.** Put the sound `id` in the cue table/`plan/beats.json`. In the project `manifest.json`, record `source: "bundled skill sound library"` and the file name.

## Event map — first choice, then alternatives
| Event | Reach for | Alternatives |
|---|---|---|
| Hover / micro tick | `03-ui-alert-click` | `12-beatbox-click-4`, `55-sci-fi-1` |
| Cursor click / button press | `47-button-19` | `11-beatbox-click-3` (double-click), `49-button-21`, `48-button-20` (soft), `09-beatbox-click-1` |
| Toggle / switch / checkbox | `14-switch` | `03-ui-alert-click` |
| Press + release / two-step confirm | `46-button-18` (tone, then a 2nd tone 0.7 s later) | `50-button-22` |
| Typing / type-on text | `24-macbook-keyboard` (cut per key) | `12-beatbox-click-4` for per-letter ticks |
| Kinetic caption words (int. 3-5) | `10-beatbox-click-2` | `09-beatbox-click-1`, `53-beatbox-4`, `12-beatbox-click-4` |
| Counter roll / progress / loading | `01-ui-counter` | `72-loading-transition`, `61-digital-click` |
| Panel / modal / card opens | `07-ui-pop-out` | `34-card-sound` (card lands), `25-soft-pluck` |
| Element pops in | `25-soft-pluck` (gentle) | `37-bubble-pop` (playful), `71-app-icon-pop` (staggered group) |
| Notification / message | `70-ui-notification-pop` | `36-start` (minimal ping), `74-social-notification-sweep` (social) |
| Success / confirm / done | `08-success-tap` | `26-soft-pulse` (calm), `35-fairy-sparkle` (premium) |
| Error / denied / wrong | `38-error` | `21-negative-glitch-1`, `22-negative-glitch-2`, `23-negative-glitch-3` (breakdown) |
| Photo / screenshot / freeze-frame | `02-camera-click` | |
| Phone / device handled or tapped (layer) | `73-device-click` | `66-mechanical-tap` |
| Element slides / camera move / transition | `33-swoosh` | `28-digital-sweep`, `62-soft-whoosh` (soft drift), `52-beatbox-2` (playful) |
| Outro / element exits | `69-final-whoosh` | `33-swoosh` |
| Flash / whiteout / light leak | `31-digital-tick` | `59-phill` (glint) |
| Build-up into a reveal | `65-rising-sweep` | `60-ambient-pulse`, `75-product-reveal` (hero reveal), `56-sci-fi-4` (short power-up) |
| Big impact / title slam | `04-reverb-impact` | `41-cinestrike` (trailer, int. 4-5), `63-short-impact` (light) |
| Low-end weight under a hit | `67-bass-hit` | `40-bassrack`, `27-low-pulse` |
| Glitch / tech transition | `39-cyber-shift` | `43-distortion-glitch` (heavy), `64-glitch-pulse`, `30-short-digital-hit` (tiny) |
| Sci-fi HUD element | `58-sci-fi-6` | `55-sci-fi-1`, `54-breast-twitch`, `32-electronic-riser`, `45-alienated-warps` (warp) |
| Sparkle / shine / magic | `35-fairy-sparkle` | `59-phill` |
| Mechanism / gear / machine | `06-gears-cycle` | `66-mechanical-tap`, `50-button-22` (keypad) |
| Tension / tech bed | `05-suspense-riser` | `68-electronic-texture`, `44-ripple-textures-2`, `42-ripple-textures`, `29-digital-texture` (quiet digital hum) |

Layering: a hero moment can stack one riser (peak on the cut) + one impact (hit on the cut) + one bass layer at -6 dB. Don't stack two big impacts. Leave about 0.3 s of near-silence before a logo hit so it lands.

## By intensity
- **1-2 (corporate, finance, SaaS clarity):** soft buttons `48`/`49`, `25`, `03`, `14`, `08`, `26`, `36`, low-level `33`/`62`, `24` typing. Avoid `41`, `43`, `39`, `23` and the beatbox clicks.
- **3 (education, tutorial):** also `07`, `70`, `01`, `65`, `34`, and `04` used sparingly.
- **4-5 (ads, UGC, reels, showcases):** the whole library, including `41`, `43`, `39`, `40`, `67` and the beatbox clicks on every keyword.

## Every usable sound
| id | category | length | sync | intensity | character |
|---|---|---|---|---|---|
| `03-ui-alert-click` | click | 0.18 s | hit 0 ms | 1-4 | Tiny bright click, about 50 ms. |
| `09-beatbox-click-1` | click | 0.27 s | hit 1 ms | 3-5 | Short organic mouth click (~0.1 s) with a low-mid body. |
| `10-beatbox-click-2` | click | 0.25 s | hit 28 ms | 3-5 | Round, wooden-sounding mouth 'tock', about 85 ms. |
| `11-beatbox-click-3` | click | 0.28 s | hit 15 ms | 2-5 | Crisp double click (two transients ~30 ms apart), about 0.12 s. |
| `12-beatbox-click-4` | click | 0.31 s | hit 101 ms | 2-5 | Very short bright tick (~40 ms) after ~90 ms of lead-in silence. |
| `14-switch` | click | 0.49 s | hit 31 ms | 1-5 | Toggle-switch click with a short mechanical tail (~0.3 s). |
| `53-beatbox-4` | click | 0.26 s | hit 8 ms | 3-5 | Bright double blip with short sustained tones, ~0.26 s. |
| `46-button-18` | button | 1.37 s | hit 0 ms | 1-4 | Two-part tonal button: a soft tone at 0 s, then a louder second tone at ~0.7 s. |
| `47-button-19` | button | 0.95 s | hit 83 ms | 1-4 | Bright tonal button press with a harmonic ring, ~0.65 s (80 ms lead-in). |
| `48-button-20` | button | 0.76 s | hit 4 ms | 1-3 | Soft low tonal button (~660 Hz) with a gentle decay, wide stereo. |
| `49-button-21` | button | 0.87 s | hit 1 ms | 1-4 | Low tonal button (~590 Hz) with a fluttering decay, ~0.7 s. |
| `50-button-22` | button | 0.54 s | hit 0 ms | 2-4 | Two short beeps followed by a run of small clicks (0.54 s). |
| `07-ui-pop-out` | pop | 0.60 s | hit 0 ms | 2-5 | Bright pop with a short shimmering tonal tail (~0.42 s); attack at 0 ms. |
| `25-soft-pluck` | pop | 0.28 s | hit 13 ms | 1-4 | Soft plucked tone (~1.5 kHz) with a quick second pluck, about 0.11 s. |
| `37-bubble-pop` | pop | 2.12 s | hit 564 ms | 2-5 | Wet bubble pop (the file has 0.56 s of silence before the pop). |
| `71-app-icon-pop` | pop | 1.05 s | hit 54 ms | 2-5 | Staggered pops at ~0.05, 0.18, 0.31, 0.51 and 0.61 s (plus one at 1.04 s), getting softer. |
| `36-start` | notification | 0.21 s | hit 25 ms | 1-4 | Clean pure-tone ping (~1.7 kHz sine), about 0.14 s with a fast decay. |
| `70-ui-notification-pop` | notification | 0.73 s | hit 18 ms | 2-5 | Run of five bubbly droplet pops over ~0.45 s, wide stereo. |
| `74-social-notification-sweep` | notification | 0.55 s | hit 67 ms | 2-5 | Social-style notification: quick blips and a bright burst at ~0.3 s. |
| `08-success-tap` | success | 0.72 s | hit 11 ms | 1-4 | Bright tonal chime preceded by two quick taps; mono, rings about 0.6 s. |
| `21-negative-glitch-1` | error | 0.60 s | hit 12 ms | 2-5 | Bright glitchy buzz with a second bump at ~0.19 s, gone by 0.43 s. |
| `22-negative-glitch-2` | error | 0.45 s | hit 39 ms | 2-5 | Shorter glitchy negative buzz, about 0.37 s. |
| `23-negative-glitch-3` | error | 0.89 s | peak 650 ms | 3-5 | Longer warbling glitch (0.9 s) with falling pitch, loudest at ~0.65 s. |
| `38-error` | error | 1.62 s | hit 607 ms | 1-5 | Classic double error buzz (~230 Hz), 0.6-0.92 s into the file. |
| `24-macbook-keyboard` | typing | 1.42 s | start 140 ms | 1-5 | Nine laptop keystrokes at a natural, irregular typing rhythm over ~1.1 s (first key at 0.14 s). |
| `01-ui-counter` | ticker | 1.55 s | hit 33 ms | 2-5 | 16 bright, evenly spaced digital ticks (~85 ms apart, ~12/s) over 1.4 s with a natural fade. |
| `72-loading-transition` | ticker | 1.25 s | start 0 ms | 1-4 | Quiet soft loading texture with a few ticks near the end (0.95-1.2 s), wide stereo. |
| `06-gears-cycle` | mechanical | 1.76 s | start 20 ms | 2-5 | Mechanical ratcheting / clockwork: about 14 small metallic ticks over 1.6 s, mono, bright. |
| `66-mechanical-tap` | mechanical | 0.90 s | hit 59 ms | 2-5 | Irregular mechanical taps (seven, low-mid), loudest at ~0.25 s, 0.9 s total. |
| `34-card-sound` | foley | 0.43 s | hit 276 ms | 2-5 | Card flick: soft slide followed by a snap at ~0.28 s. |
| `73-device-click` | foley | 0.64 s | hit 118 ms | 1-4 | Very soft, noisy device / hardware handling click (0.6 s), peak at ~0.13 s. |
| `02-camera-click` | camera | 0.39 s | hit 98 ms | 1-5 | Soft wide-stereo camera shutter: short noisy click with a ~0.4 s mechanical decay. |
| `28-digital-sweep` | whoosh | 0.89 s | peak 145 ms | 2-5 | Bright airy digital sweep (~10 kHz) peaking at 0.15 s and decaying over 0.9 s, wide stereo. |
| `31-digital-tick` | whoosh | 1.65 s | hit 3 ms | 2-5 | Bright airy noise burst with a 1.5 s decay. Despite the name it is not a single tick. |
| `33-swoosh` | whoosh | 0.78 s | peak 255 ms | 2-5 | Classic broadband whoosh: swells to its peak at 0.26 s and falls away by 0.6 s. |
| `52-beatbox-2` | whoosh | 0.45 s | hit 8 ms | 3-5 | Playful swooping mouth sound with pitch sweeps, ~0.45 s, wide stereo. |
| `62-soft-whoosh` | whoosh | 0.90 s | start 0 ms | 1-4 | Soft airy rhythmic texture (about 8 gentle pulses over 0.9 s) that gets brighter over time. A textured movement bed rather than a single pass-by whoosh. |
| `69-final-whoosh` | whoosh | 0.90 s | hit 27 ms | 2-5 | Downward whoosh: starts bright immediately and falls in pitch over 0.9 s. |
| `60-ambient-pulse` | riser | 0.90 s | peak 655 ms | 3-5 | Sparse crackling clicks that build toward a peak at ~0.65 s (0.15 s lead-in). |
| `65-rising-sweep` | riser | 0.90 s | peak 705 ms | 2-5 | Riser: brightness and level climb strongly to a peak at ~0.7 s. |
| `75-product-reveal` | riser | 1.12 s | peak 505 ms | 2-5 | Textured tonal build that blooms around ~0.5 s and sustains to ~1.1 s. |
| `04-reverb-impact` | impact | 1.41 s | hit 14 ms | 3-5 | Deep low boom (~85 Hz) with a long reverberant tail (~1.2 s); hits immediately. |
| `41-cinestrike` | impact | 1.05 s | peak 330 ms | 4-5 | Big cinematic trailer strike: dense low-mid hit with debris, loudest at ~0.33 s, ~1 s long. |
| `63-short-impact` | impact | 0.90 s | peak 125 ms | 2-4 | Light impact at ~0.13 s with a pulsing textured tail to 0.9 s. |
| `27-low-pulse` | bass | 0.93 s | hit 52 ms | 2-5 | Low thump (~75 Hz) with a brighter overtone, about 0.7 s. |
| `40-bassrack` | bass | 0.85 s | hit 0 ms | 3-5 | Low bass hit and rumble (~60 Hz) with a few smaller pulses, 0.85 s. |
| `67-bass-hit` | bass | 0.90 s | peak 260 ms | 3-5 | Bass hit landing at ~0.26 s with a textured tail. |
| `30-short-digital-hit` | glitch | 0.18 s | hit 0 ms | 2-5 | Tiny noisy digital burst, about 0.18 s. |
| `39-cyber-shift` | glitch | 1.35 s | hit 42 ms | 3-5 | Bright stuttering cyber/glitch texture (1.2 s) with several digital hits, loudest around 0.5 s. |
| `43-distortion-glitch` | glitch | 1.35 s | peak 280 ms | 4-5 | Heavy distorted glitch (1.35 s) with two dropouts in its second half. |
| `61-digital-click` | glitch | 0.90 s | hit 30 ms | 2-5 | Sequence of glitchy digital clicks over 0.9 s (six hits), loudest at ~0.19 s. |
| `64-glitch-pulse` | glitch | 0.90 s | peak 530 ms | 3-5 | Low glitchy texture that swells into a pulse peaking at ~0.53 s. |
| `32-electronic-riser` | scifi | 0.54 s | start 0 ms | 2-5 | Short wide-stereo synth tone (~1 kHz, 0.54 s) that fades slightly. Not a long build despite the name. |
| `45-alienated-warps` | scifi | 1.42 s | peak 775 ms | 3-5 | Low warping sci-fi texture that builds to a peak at ~0.67 s, ~1.25 s long. |
| `54-breast-twitch` | scifi | 0.21 s | hit 0 ms | 2-5 | Tiny stepped digital chirp (~0.2 s) with rising pitch steps. |
| `55-sci-fi-1` | scifi | 0.22 s | hit 0 ms | 2-5 | Very short high sci-fi blip (~6.5 kHz), about 90 ms. |
| `56-sci-fi-4` | scifi | 0.44 s | peak 140 ms | 2-5 | Two small ticks then a rising tonal swell peaking at ~0.14 s (power-up feel), ~0.3 s. |
| `58-sci-fi-6` | scifi | 0.27 s | hit 12 ms | 2-5 | Sharp bright sci-fi blip with short decaying tones, ~0.17 s. |
| `35-fairy-sparkle` | sparkle | 1.91 s | hit 25 ms | 1-5 | Shimmering magical sparkle / chime cascade decaying over ~1.25 s. |
| `59-phill` | sparkle | 0.49 s | peak 145 ms | 2-5 | Very bright airy fizz / glint (~0.3 s) with two small swells. |
| `26-soft-pulse` | tonal | 0.98 s | peak 330 ms | 1-3 | Smooth sine-like tonal swell (~2 kHz) that blooms to its peak at 0.33 s and fades by 0.7 s. |
| `05-suspense-riser` | texture | 1.92 s | start 0 ms | 3-5 | Wide-stereo pulsing tonal texture (~8 pulses/s, bright ~3 kHz), strongest at 0.5 s then fading. Despite the name it does not build in level. |
| `29-digital-texture` | texture | 0.59 s | start 0 ms | 2-4 | Quiet, steady digital noise texture (0.6 s). |
| `42-ripple-textures` | texture | 1.10 s | start 0 ms | 3-5 | Rippling granular clicks for ~0.75 s, then a low swell. |
| `44-ripple-textures-2` | texture | 1.05 s | hit 5 ms | 3-5 | Granular rippling texture with fine clicks, strongest at the start, about 1 s. |
| `68-electronic-texture` | texture | 0.90 s | start 10 ms | 2-5 | Electronic blip texture (0.9 s): a few blips, a soft swell around 0.2-0.5 s, brighter blips at the end. |

## Known quirks (the catalog and `place` already handle the numbers)
- **Not usable:** `57-sci-fi-5` is digitally silent (catalog `usable: false`). `find` and `place` skip it.
- **Inaudible rumble + DC offset:** `29-digital-texture`, `40-bassrack`, `42-ripple-textures`, `43-distortion-glitch`, `64-glitch-pulse`, `67-bass-hit` need `highpass=f=30`. Never drop the `filters` field, or the sub-30 Hz energy eats headroom and pumps the master limiter.
- **Exported very quietly (large positive `gain_db`):** `02-camera-click` (+24 dB), `03-ui-alert-click` (+31 dB), `29-digital-texture` (+29 dB), `30-short-digital-hit` (+36 dB), `32-electronic-riser` (+29 dB), `38-error` (+10 dB), `54-breast-twitch` (+33 dB), `55-sci-fi-1` (+18 dB), `73-device-click` (+34 dB). Listen for raised noise after boosting.
- **Silence before the sound:** `12-beatbox-click-4` (85 ms), `24-macbook-keyboard` (140 ms), `34-card-sound` (55 ms), `37-bubble-pop` (560 ms), `38-error` (600 ms), `47-button-19` (80 ms), `60-ambient-pulse` (160 ms), `71-app-icon-pop` (50 ms). Always place via `sync_ms`.
- **Partly out of phase (quieter in mono):** `73-device-click` (-5 dB), `75-product-reveal` (-5 dB). Mono-check the mix, because phones often play in mono.
- **Names that mislead:** `05` "Suspense riser" pulses but does not build in level. `31` "Digital Tick" is a 1.5 s noise burst. `32` "Electronic Riser" is a short tone. `62` "Soft Whoosh" is a rhythmic texture. `46` "Button 18" has two tones 0.7 s apart.
- **Descriptions were written from file names plus measured spectrograms and envelopes, not from human listening.** Audition every chosen sound in the mixed preview before the final render, and correct a description in `catalog.json` when it is wrong.

## Provenance and rights
The owner supplied these files. Their original sources and licences are not recorded, and the catalog says so instead of inventing provenance. Before a commercial or client delivery, the owner should confirm the rights. The QA checklist's licence item applies to these files as well.

## Duplicates already removed (2026-11-25)
These eight files were the same recordings as kept files: trimmed, re-encoded, re-levelled or polarity-flipped. They were moved to the system Trash and can be restored from there. `16 Data Loading` = `01`, `17 Reverb Hit` = `04` (plus a stray pre-blip), `51 Click Wav` = `11`, `20 Success UI` = `08`, `19 Open UI` = `07` minus its first 150 ms, `13 Beatbox Click 5` = `12`, `15 Zap` = `03`, `18 Glitch Transition` = `05`.

`dupes` still reports `09` ↔ `50` (0.90). Both were kept on purpose: `50 Button 22` is a beeps-and-clicks sequence that contains the `09` click at -15 dB (about 6% of its energy), so they are different sound effects.

## Adding sounds later
1. Copy the files into `sound-effects/`.
2. Run `python "<skill>/scripts/sfx_library.py" dupes` and resolve each pair at 0.85 or above. These are the same recording; keep the cleaner one: no cut-off ending, no clipping, transient near 0 ms.
3. Run `python "<skill>/scripts/sfx_library.py" refresh`. It measures the new files, keeps existing descriptions, and marks new entries as "not yet described".
4. Audition the new sounds and fill in `category`, `tags`, `description`, `use_for`, `intensity` and `sync_point` in `catalog.json`. Then run `refresh` again so `sync_ms` follows the chosen sync point.
5. Run `python "<skill>/scripts/verify_sfx.py"` to check the hashes, and add each new sound to the event map above.
