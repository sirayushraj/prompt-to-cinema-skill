# Typography mastery for video

Load this **before placing any on-screen text**: captions, titles, lower thirds, keywords, UI labels, end cards, thumbnails. Every rule here is a default. Break one only for a reason written in TASTE.md §8, and never break a readability rule.

The guide is distilled from three typography lessons (studied from both transcripts and frames):
- aayusucks, *Typography Without Bullsh\*t (Masterclass)*
- Ritu Solanki, *The Ultimate Beginner's Guide to Typography*: the FRAME method
- Editing Explained, *Give me 2 Hours, I'll teach you EVERYTHING about Typography*: rules for video captions

Those lessons mix web, print and video advice. Points marked **[video]** are this skill's translation to moving, timed, phone-watched text. Left out on purpose: the "algorithm detects your font" claims and precise study percentages quoted without sources. The underlying principle is kept: fonts carry meaning, and readers judge them before reading.

## 1. The mindset
1. **Typography is part of the video, not an addition.** It carries communication, storytelling, branding and attention. Every text element must help tell the story.
2. **Fonts evoke emotion.** People judge a font's feeling before they read the words (serif reads as authority, script as personal, display as urgent, sans as modern). Choose by the feeling the scene needs, never "because it looks nice".
3. **Typography is performance, not taste.** It works only if the viewer reads it correctly, at a glance, at phone size, while it moves. Test it (section 12).
4. **Know the rules before breaking them.** Rules can be broken for creative effect, but only knowingly and for a reason. An agent must state that reason in TASTE.md before breaking one.

## 2. Vocabulary (use these words precisely)
- **Typeface:** the design (Helvetica, Times New Roman). **Font:** one specific weight and style of it (Helvetica Bold Italic). **Weight:** thin, light, regular, medium, semibold, bold, black. **Style:** italic, condensed or expanded.
- **Anatomy:**
  - **baseline:** the line the letters sit on.
  - **x-height:** the height of lowercase letters. A large x-height reads better at small sizes; this is the most important readability measurement.
  - **cap height**, **ascenders** (b, d, h, l) and **descenders** (g, p, y).
  - **aperture:** the opening in c, e, s. Open apertures stay legible.
  - **counters:** the holes in o, p, b, e. They fill in at small sizes or heavy weights, and the text turns to mush.
- **Spacing:** **kerning** is the space between one specific pair of letters. **Tracking** (letter-spacing) is uniform spacing across a whole word or line. **Leading** (line-height) is the distance between lines.

## 3. Font classes, their feeling and where they belong in video
| Class | Look | Feels | Video use | Examples |
|---|---|---|---|---|
| **Serif** (old-style, transitional) | small strokes at the ends of letters | traditional, elegant, authority, credibility | documentaries, case studies, education, history, news, premium editorial | Times New Roman, Georgia, Garamond, Playfair Display, Merriweather |
| **Didone / high-contrast serif** | ultra-thin hairlines, thick stems | fashion, luxury, expensive | fashion and luxury **headlines only**. Hairlines vanish at small sizes and under video compression | Bodoni, Didot-style |
| **Slab serif** | thick block serifs | impact, sturdy, confident | punchy titles, sport, industrial | Roboto Slab, Rockwell-style |
| **Sans serif: humanist** | open, slightly calligraphic | friendly, clean, readable | captions, UI, explainers. The safe default for reading | Open Sans, Gill Sans, Source Sans |
| **Sans serif: neo-grotesk** | neutral, solid | modern, minimal, reliable; huge weight range | motion graphics, education, vlogs, tech, captions | Helvetica, Inter, Roboto, Montserrat-like |
| **Sans serif: geometric** | circles and straight lines | tech, startup, minimal, confident | titles, brand lockups, short lines | Futura, Montserrat, General Sans, Satoshi |
| **Display** | bold, dramatic, sometimes stylised | attention in seconds, urgency | titles, intros, hook words, sport, gaming, promos, thumbnails. **Never for long reading** | Bebas Neue, Anton, Impact, Syne, Abril Fatface |
| **Handwriting** | human hand, imperfect, organic | personal, emotional, authentic | vlogs, DIY/craft, lifestyle, personal notes, one accent word | Pacifico, Indie Flower, Caveat, Permanent Marker |
| **Script / calligraphy** | connected cursive strokes | elegant, romantic, refined | weddings, fashion, poetry. **Accent words only** | Great Vibes, Alex Brush, signature fonts |
| **Monospace** | every character equally wide | technical, precise, intentional | tech, coding, true crime, retro, data, timestamps | Courier Prime, Roboto Mono, Source Code Pro, JetBrains Mono |

**Fonts by industry or feel** (starting points for the research in section 4, not defaults; `fonts.md` still forbids reaching for Inter or Poppins out of habit): 

| Client or genre | Safe professional choice (from the editing class) |
|---|---|
| Clean or modern look: tech, aesthetic brands, subtitles | Inter, Helvetica |
| News, tech YouTubers, bold headline styles | Bebas Neue (all caps) |
| Documentaries, history shows | Times New Roman, Garamond |
| Bold, entrepreneur, fitness, "masculine" brands | Lemon Milk (best in all caps), Montserrat |

Additional pairings from the other lessons: luxury and fashion take a Didone headline with a light sans; tech takes a grotesk or geometric sans plus mono; playful takes a rounded sans or a handwriting accent.

The class's point stands: a plain, readable sans that gets read beats a stylised font that doesn't.

Comic Sans is never used except as a deliberate joke, and a beautiful font that reads slowly loses to a plain font that reads instantly.

## 4. Choosing fonts: mandatory process (record in TASTE.md §3)
1. **Roles:** list what text the video needs: hook/hero word, headline, caption/body, keyword accent, lower third, labels/UI, numbers.
2. **Feel:** write 3-4 feel keywords from the brief and the colour decision (they must agree with `color.md`).
3. **Class per role** from section 3, matched to the feel and the industry.
4. **Readability tests per candidate**, rendered on the real canvas at the real size:
   - **x-height:** generous for captions.
   - **apertures:** open; e and c don't close up.
   - **counters:** the e, a and 8 stay open at the smallest planned size.
   - **I / l / 1 and O / 0** are distinguishable when names, numbers or codes appear.
   - The **glyph set** covers every character in the script: the language, ₹ $ € %, curly quotes, dashes.
   - The **weights** needed exist as real files (no faux bold or italic).
5. **Source and licence** via `reference/fonts.md`. Brand fonts first.
6. **Shortlist** 2-3 candidates per role in `plan/design.html` with the real script lines, then get approval.
- **Find-it-faster tip** (Ritu Solanki): search Google for the font name. Many results render in that font, so you can preview it in context before downloading.

## 5. Restriction: fewer fonts, fewer weights
- **Two families is the target and three is the hard maximum.** More causes cognitive overload: the eye can't build a hierarchy and the frame looks like a ransom note. Big brands run on two fonts.
- **At most three weights in the whole video** (e.g. regular, semibold and black, or thin and black for the caption system in section 9). Get variety from size, weight, case and colour, not from more fonts.
- **Pairing rules:**
  - **Contrast or nothing.** Pair opposites: serif with sans, geometric with humanist, thin with heavy. Two similar sans fonts look like a mistake.
  - **Same era and mood.** Don't pair a Victorian serif with an ultra-modern geometric unless the irony is deliberate.
  - **The super-family shortcut:** use one family with serif and sans versions designed together (IBM Plex Sans + Serif, Source Sans + Source Serif, Roboto + Roboto Slab).
  - **Hx test:** set a capital H next to a lowercase x from each font. Their proportions should feel related, not fighting.
- **Combinations taught in the lessons:** Playfair Display + Source Sans (classic editorial); Space Grotesk + Inter (modern tech); Bodoni + Futura (luxury fashion); Merriweather + Montserrat (friendly corporate); Bodoni + Source Sans Pro; a display font (Syne, Bebas Neue) + mono (Courier Prime) for tech or retro.

## 6. Hierarchy: control where the eye goes
- **Three clear levels per frame at most:** primary (bold, big), secondary (medium), tertiary (small details, dates, tags). Each level must be visibly different, so never set 18 px next to 16 px.
- **Size contrast is the strongest tool.** Jump by about 3× between headline and body or caption. Use a **modular scale** rather than guessing:
  - Generate it with `design_check.py scale --base <caption px> --ratio 1.333` (perfect fourth, calm) or `--ratio 1.618` (golden ratio, dramatic).
  - Use only values from that scale across the whole video.
- **Weight contrast** creates drama: regular next to black.
- **Opacity hierarchy:** 100 % for headlines, about 85 % for body, about 60 % for captions and meta text. It creates depth without another font. Re-check contrast after lowering opacity.
- **Colour:** hierarchy must work in black and white first. Colour then enhances it, with the accent reserved for the single keyword (`color.md`).
- **Position:** viewers scan from the top-left (an F-pattern) in text-heavy layouts. Put the most important thing where the eye lands first. **[video]** In captioned talking-head video the eye goes face first, then caption, so keep captions close to the face (`visual-design.md` §12).
- **Focus tools** (Ritu Solanki's "Main character" step), from lightest to strongest:
  - a lower third for supporting information (least distracting, easy to read)
  - a change in colour, size or opacity
  - an underline or highlight bar
  - an arrow or circle
  - a vignette or background blur behind centred text
  - a solid or blurred backing card
  - a **contrast callout**: dim everything else so one value stands out

## 7. Spacing: tracking, leading, line length, proximity
- **Tracking:**
  - **All caps always need extra space:** +5 to +15 % (about +50 to +150 units). Wide-tracked caps read as premium and luxury, at +150 to +200 for brand marks.
  - **Big headlines and display text get tighter:** -2 to -4 % (-20 to -40 units). The editing class tightens every title, because tighter reads as more premium; lowercase and mixed-case titles are where this applies.
  - **Small text gets looser:** +2 % or more.
  - Never track lowercase body text wide.
  - **[video]** Reduce tracking on chunky caption keywords so the word reads as one shape.
- **Leading:** about 1.5 × size for body or multi-line paragraphs, and about 1.2 × for headlines (e.g. 48 px headline → about 58 px line height). Display caps stacked as a lockup can go to 0.9-1.05 ×, as long as ascenders and descenders don't collide.
- **Line length:** 45-75 characters per line for any paragraph. **[video]** Captions are much shorter: 1-3 words per group for reels, and at most about 32-42 characters per line for subtitle-style captions, with no more than 2 lines on screen.
- **Proximity:** related items sit close together and separate groups sit far apart. Spacing alone tells the viewer what belongs together. **[video]** Use a consistent spacing unit (multiples of 8 px at 1080-wide canvas) for margins, padding and gaps.

## 8. Alignment, grid and consistency
- **Grid first:** lay out text on a grid that respects the safe zones (`visual-design.md` §8). Text snaps to the grid, and images may break it for tension. Text never does.
- **Alignment:**
  - **Left** gives the natural reading flow and is the default for any text block of 2+ lines in explainers, lists and lower thirds.
  - **Centre** is formal and balanced, for headlines, single lines, hero words and short reel captions.
  - **Right** is bold and graphic. Use it rarely, for balance in two-column layouts.
  - **Never mix alignments inside one text group.**
- **Optical over mathematical:**
  - Round letters (O, C, S) and points (A, V) must overshoot the line slightly to *look* aligned.
  - Centre text in a box by its cap height, not its bounding box.
  - Hang punctuation (quotes, bullets) outside the text edge.
  - Nudge until it *looks* right on the contact sheet.
- **Consistency:** the same role always looks identical (same font, size, weight, colour, tracking, position and animation) across the whole video. An inconsistency reads as amateur.

## 9. Caption and kinetic-type system for video [video core]
These rules come from the 2-hour editing class and are adapted to this skill's renderer. **Every rule exists to build contrast.** The eye is trained to spot contrast first (the lion in the grass), so the word that differs is the word that gets read. Pick the **one word that triggers the emotion or answer the video exists for** (the "jobs" in a video about getting jobs), and give *that* word the contrast. Never put text on screen just "to look lovely": every treatment needs a reason.
1. **Skip weights:** skip the neighbouring weight, e.g. regular filler with a bold keyword, not semibold next to bold, where the difference can't be felt.
   - **Don't overshoot.** Hairline-thin next to black looks "dirty", like over-pushed colour contrast, and thin strokes break up at caption size. Light or regular against bold or black is the usual sweet spot.
2. **Change hue:** the important word takes the accent colour, and the rest stays neutral (white or black).
3. **Mix cases:** the important word in UPPERCASE (tracked a little wider), the rest in lowercase or sentence case. Don't capitalise other words at random.
4. **Change size:** the important word is bigger, 2-4× the filler size, taken from the type scale.
5. **Mix, by choosing:** combine the subset of rules 1-4 that suits the frame; never pile all four on by default.
   - Busy or text-heavy frames get fewer treatments (e.g. only size + hue). A short hook line can take three or four.
   - Only **one** treated word per caption group, on a word that carries meaning (number, result, emotion, name, offer). Filler stays quiet.

**Creative extras** (bonus tips from the class; deliberately *not* core rules, because each can cost readability). Use them only on hooks and hero moments, and only when the core rules already work:
6. **Pair different fonts:** an accent word in a second family from TASTE.md (a serif or script word inside a sans caption). A stylised version: the hero word cycles through fonts every ~3 frames as it lands, synced to a sound effect, then settles on the TASTE font.
7. **Composite and blend modes:** try blend modes on text over footage (exclusion is the popular one; difference, overlay and screen also work) and see how they interact with the background and faces. Also build words into a designed lockup (stacked, overlapped, a small word tucked into a big word's negative space, rotated label stickers, text layered in depth). It must still read in order and pass the frame-contrast check.
8. **Reduce tracking (slightly):** a small negative tracking on titles and caption keywords reads as premium. The class uses a factor of about 0.965 (about −3.5 %) on Inter.
   - Too much positive tracking looks cheap. Too much negative makes letters touch.
   - All-caps still needs its extra space (section 7).
   - Tracking used *as* contrast (one word wide, one tight) is a creative choice, not a rule.
9. **Sentence structure (common-sense line breaks):** like poetry, each line completes a thought *within the area it occupies on screen*, rather than showing random words. This is the most common caption mistake, even among hired editors.
   - Keep compound terms and phrases together on one line: "sound effects", "editing school", "40% off", a first and last name, a number with its unit.
   - Break where speech pauses or meaning breaks.
   - Never strand an article or preposition at the end of a line ("of the / best" is wrong).
   - No orphan word alone on a line unless it is the deliberate hero word.
   - When auto-captioning splits a phrase, merge the pieces back into one line.
10. **Words per group and timing:**
    - Reels and ads: 1-4 words per group.
    - Explainers and subtitles: at most 2 lines.
    - On screen for at least 0.3 s per word + 0.5 s (`visual-design.md` §3), and never shorter than ~0.6 s for any group.
    - The caption text must match the spoken words exactly.
11. **Placement:** near the speaker's face and hands, never over eyes or mouth. Inside safe zones. Keep the same zone unless moving it deliberately drives eye-trace.
12. **Animation and texture serve reading:**
    - Words enter fast (180-250 ms) and are fully readable for most of their time on screen.
    - Exits are faster than entrances.
    - Texture (grain, paper, halftone) is subtle and never cuts contrast below the threshold.
    - Each word gets one effect stack. Don't stack glow, shadow, outline, gradient and 3D on one word.

## 10. Micro-typography: correctness checklist
- Use **curly quotes and apostrophes** (" " ' ') in display text, never straight ones (" '). Use **primes** (′ ″) only for feet and inches or coordinates.
- **Hyphen** (-) joins compound words (state-of-the-art). **En dash** (–) marks ranges (2022–2024, 9–5, pages 4–7). **Em dash** (—) marks a break in thought.
- Use the real **ellipsis** (…), the **× sign** for dimensions and multipliers (3× faster, 1920×1080), and a real **minus** (−) in numbers.
- **Ligatures stay on** (fi, fl), and are disabled only for tracked-out caps or mono code.
- **[video] Use tabular (fixed-width) figures for counters, timers and prices that animate.** Proportional figures make the number jitter sideways as it counts. Enable them with `font-feature-settings: "tnum"` or pick a font with tabular numerals.
- **Never fake** bold, italic or small caps, and **never stretch or squash** type horizontally or vertically. Use the real weight or a condensed or extended family.
- **No widows or orphans:** never leave a single short word alone on the last line of a block, or one line stranded across a cut or slide. Fix it by rewording, adjusting the break, or slightly adjusting tracking.
- Check spelling, capitalisation of names and brands (iPhone, YouTube, LinkedIn), number formats and units against the approved script.

## 11. Sizes for video canvases [video]
Sizes are in canvas px. The design is read on a phone, at a glance, while it moves, so these are minimums, not targets.

| Element | 9:16 (1080×1920) | 16:9 (1920×1080) |
|---|---|---|
| Absolute minimum for any text the viewer must read | 36 px | 28 px |
| Labels, tags, dates (tertiary) | 36-44 px | 28-36 px |
| Subtitle-style captions | 52-64 px | 44-56 px |
| Reel caption filler | 56-80 px | 48-64 px |
| Keyword / hero word | 2-4 × filler (110-300 px) | 2-4 × filler (100-260 px) |
| Lower-third name / title | 48-60 / 32-40 px | 40-52 / 28-36 px |

- Thin weights (100-200) need a larger size and a solid contrast backing over footage.
- Didone hairlines and fine script strokes need at least ~1.5× these sizes, or they disappear under compression.
- Re-check sizes when exporting to another aspect ratio. Re-lay text natively; never scale the whole frame.

## 12. Required tests before approval
1. **Render test:** fonts load from `assets/fonts/`, with `document.fonts.ready` awaited and no fallback font or missing glyph boxes. Render one still per text style.
2. **Phone-size test:** view the contact sheet or still at about 25-33 % scale, roughly a real phone in hand. Every word that must be read is readable.
3. **Squint test:** blur your eyes or the image. Three distinct levels of importance must still show. If everything blurs together, add size contrast and space.
4. **Five-second test:** after 5 seconds on a frame (or one caption group's on-screen time), state the headline or keyword. If you can't, the hierarchy failed.
5. **Black-and-white test:** the hierarchy still works in greyscale (`color.md` §9).
6. **Contrast on real frames:** run `design_check.py frame` for each text block on a **text-free background plate** of that moment (`render.js --query plate=1`; see `color.md` §9). The 10th-percentile contrast must reach 4.5:1 or more.
7. **Consistency pass:** the same role has the same style in every scene, every value comes from the type scale and TASTE.md, and there are no strays.
8. **Micro-typography pass:** run section 10 against the approved script. Put every on-screen text group in a file, one screen line per line with a blank line between groups, and run `python "<skill>/scripts/design_check.py" text --file plan/onscreen-text.txt --max-words <limit from TASTE>`. Prefix a deliberate hero line in a kinetic stack with `*` (`Their blood is` / `*BLUE.`). That group then skips the orphan check, and the setup line before the hero may end on its setup word. Mark only true hero words; normal caption groups stay fully checked. It must print `ok`, unless a flagged item is a deliberate, recorded exception (e.g. a straight quote inside a code snippet set in mono).

## 13. Common mistakes: never ship these
- More than 3 families or 3 weights, or a different font per scene. Neighbouring weights (regular next to medium) as "contrast".
- Hierarchy by tiny size steps, or everything bold and everything accent-coloured.
- Display or script fonts used for long or small text. Thin or hairline fonts over busy footage with no backing.
- Wide-tracked lowercase, tight-tracked small caps, or stretched, squashed or faux-bold type.
- Random line breaks, an orphan word on its own line, or words split from their phrase.
- Straight quotes, hyphens used as dashes, proportional digits in an animating counter.
- Centred multi-line paragraphs, or mixed alignment inside one block.
- Text in platform UI zones, or over eyes and mouth.
- Captions that don't match the voiceover, or that leave the screen before they can be read.
- A pretty font chosen for its look rather than for the video's feeling, audience and industry.
