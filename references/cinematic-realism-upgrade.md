# Cinematic Realism & Elite Polish Bible (v21.0)

Every psychological drama, thriller, or high-stakes film must follow these 4 non-negotiable upgrades (built natively into `cinema_postfx.py`, `pro_ui_renderer.py`, and `studio_characters.py`):

1. **Strictly Diegetic Telemetry (ZERO Floating UI in the Void)**:
   - Never float an EKG waveform, bank alert, or graph in mid-air above a character's head. Every piece of digital telemetry lives **inside a physical monitor bezel** or over-the-shoulder screen.
2. **Dynamic Environmental Screen Lighting + Film Grain + Vignette (`scripts/cinema_postfx.py`)**:
   - Characters in dark rooms are never lit flat. Cast dynamic colored screen light (`apply_screen_light_cast`) onto the character's face & headphones matching the active monitor color (cold blue → waveform green → harsh pulsing red), then finish every frame with `apply_thriller_postfx()` (heavy vignette + subtle 35mm organic film grain).
3. **Authentic Technical UI (`scripts/pro_ui_renderer.py`)**:
   - Never use cartoonish mobile-game sliders for pro tools. Render track headers (`M`/`S`/`R`), vertical mixer faders + live stereo LED peak meters, real-time adjusting **Parametric EQ curves**, and **spectral frequency heatmaps**.
4. **Continuous Micro-Expressions, Physical Weight & Audio Crossfades (`scripts/studio_characters.py`)**:
   - Drive horror and realization smoothly with `gaze_xy` (eyes tracking across the screen), `eye_widen` (creeping shock in the eyes before the mouth drops), `brow_tension`, and accelerating `breath_rate_hz`.
   - Give props physical weight (swinging headphone cord + heavy desk thud SFX), crossfade warm audio into cold audio via lowpass muffling instead of hard cuts, and honor **absolute vacuum silence** before shaky breathing.
