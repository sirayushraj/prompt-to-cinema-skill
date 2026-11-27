# Story Expansion, Emotion & Voice Direction Bible

Use this guide whenever a user provides a **short, non-detailed prompt** (1–3 sentences) and expects a deeply moving, twist-driven 60fps short film with real character voices.

## 1. Expanding a 1-Sentence Idea Into Cinema

Never animate a short prompt literally as 3 flat shots. Expand every brief prompt across **5 mandatory dramatic pillars**:

1. **The 0–3s Visual Hook**: Open *in media res* on an intriguing sensory detail—a flickering lantern in rain, a trembling hand holding a stopped pocket watch, a silhouette towering in golden mist—paired with an evocative sound cue (`rain`, `wind`, or `heartbeat`).
2. **Grounded Human Stakes**: Give the protagonist a clear emotional want (finding someone lost, refusing to give up, keeping a promise) and a visible physical tell (clutching a scarf, looking up at the sky, kneeling in the rain).
3. **The Midpoint Twist / Reversal (`is_twist_moment: true`)**: Around 55%–70% of the runtime, flip the audience's assumption. Examples:
   - The voice guiding the traveler isn't a stranger—it's a recording of their younger self.
   - The "monster" emerging from the fog is actually shielding a fragile sapling.
   - The empty letter was written in invisible ink that only glows under the lantern.
   Pair the twist with **4 synchronized cues**: a palette shift (e.g., `rainy_melancholy -> golden_sunset`), a camera shock (`dutch_tilt` or `impact_shake`), a facial emotion shift (`sorrow -> shock` or `fear -> awe`), and a `twist_sting` + `twist_riser` audio cue.
4. **Minute Living Details (`micro_details`)**: Specify concrete small details in every shot—eye blinks, breath vapor, swaying scarves, rippling reflections, falling leaves, shifting god rays.
5. **The Emotional Bookend**: End on a quiet 6–8s wide shot echoing Shot 1's framing, now transformed by what happened, letting the audience *feel* the aftermath.

## 2. Casting Distinct Character Voices

Never rely solely on background music. Cast every character in `film.json` with contrasting vocal profiles so the audience instantly distinguishes who is speaking:

| Role Archetype | Recommended `gender` & `age` | `tone` | `pitch_shift` | `speaking_rate` |
|---|---|---|---|---|
| Young Protagonist (Female) | `female` · `young_adult` | `warm` or `intense` | `+0.5` | `1.02` |
| Young Protagonist (Male) | `male` · `young_adult` | `calm` or `intense` | `0.0` | `1.00` |
| Wise Mentor / Elder | `male` or `female` · `elder` | `dramatic` or `warm` | `-1.5` | `0.88` |
| Child / Companion | `female` or `male` · `child` | `bright` | `+2.0` | `1.08` |
| Inner Monologue / Narrator | `neutral` or `male`/`female` · `adult` | `whisper` or `calm` | `-0.5` | `0.93` |

## 3. Dialogue Pacing Rules (For Crisp 60fps Lip-Sync)

- Keep each dialogue line **short and cinematic (5–16 words)**—never dump a 40-word essay into a 5-second shot.
- Leave **0.4s–0.8s of breathing room** before and after dialogue so the music bed can duck smoothly and swell back up.
- Match each line's `emotion` (`whisper`, `sad`, `intense`, `shock`, `warm`) to the actor's visual `emotion` on screen so voice acting and facial animation reinforce each other.
