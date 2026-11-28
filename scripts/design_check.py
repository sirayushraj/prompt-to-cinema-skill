#!/usr/bin/env python3
"""Colour + typography checks for video frames (stdlib only; `frame` also needs FFmpeg).

  contrast FG BG                      WCAG contrast ratio + grayscale gap for one text/background pair
  palette role=#hex ...               audit a role-based palette (bg, primary, secondary, accent, text, neutral, functional)
  frame IMAGE --box X,Y,W,H --text #hex [--min 4.5]
                                      contrast of a text colour against what is actually behind it in a rendered frame
  text "LINE\\nLINE" | --file captions.txt [--max-words N]
                                      micro-typography lint: quotes, dashes, ellipsis, ×, weak line endings, orphan words
  scale --base PX [--ratio 1.333] [--steps 6]
                                      modular type scale (sizes are canvas px; see reference/typography.md)

Exit code 1 when a check fails, so it can gate a render.
"""
import argparse, colorsys, json, subprocess, sys
from mvd_paths import executable


def rgb(hexstr):
    h = hexstr.strip().lstrip('#')
    if len(h) == 3: h = ''.join(c * 2 for c in h)
    if len(h) != 6: raise SystemExit(f'not a hex colour: {hexstr}')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def lum(c): r, g, b = (lin(v) for v in c); return 0.2126 * r + 0.7152 * g + 0.0722 * b
def ratio(a, b): la, lb = sorted((lum(a), lum(b)), reverse=True); return (la + 0.05) / (lb + 0.05)
def gray(c): return round(lum(c) ** (1 / 2.2) * 100)   # perceptual grey level 0-100 (what a B&W check shows)


def hsl(c):
    h, l, s = colorsys.rgb_to_hls(*c)
    return round(h * 360), round(s * 100), round(l * 100)


def verdict(r, minimum):
    return 'PASS' if r >= minimum else 'FAIL'


def cmd_contrast(a):
    fg, bg = rgb(a.fg), rgb(a.bg); r = ratio(fg, bg)
    print(f'{a.fg} on {a.bg}: {r:.2f}:1  grey {gray(fg)} vs {gray(bg)}')
    print(f'  captions/body (>=4.5): {verdict(r, 4.5)} · large display >= ~6% of frame height (>=3.0): {verdict(r, 3.0)} · '
          f'premium target (>=7): {verdict(r, 7)}')
    return r >= a.min


def cmd_palette(a):
    pal = {}
    for item in a.colors:
        role, _, hx = item.partition('=')
        if not hx: raise SystemExit(f'use role=#hex, got {item}')
        pal.setdefault(role.lower(), []).append((hx, rgb(hx)))
    ok, out = True, []
    bg = pal.get('bg') or pal.get('background') or pal.get('neutral')
    if not bg: raise SystemExit('palette needs a bg= (or neutral=) colour')
    bgc = bg[0][1]
    # 1. how many real hues (neutrals = saturation < 12 % or near black/white)
    chroma = [(r, hx, c) for r, lst in pal.items() for hx, c in lst if hsl(c)[1] >= 12 and 8 < hsl(c)[2] < 90]   # near-white/near-black/greys count as neutrals
    hues = []
    for _, hx, c in chroma:
        h = hsl(c)[0]
        if all(min(abs(h - x), 360 - abs(h - x)) > 20 for x in hues): hues.append(h)
    if len(hues) > 3:
        ok = False; out.append(f'FAIL {len(hues)} distinct hues; keep 2-3 + neutrals (tints/shades of one hue are fine)')
    else: out.append(f'ok   {len(hues)} distinct hue(s) + neutrals')
    # 2. text roles on bg
    for role in ('text', 'primary', 'secondary', 'accent'):
        for hx, c in pal.get(role, []):
            r = ratio(c, bgc); need = 4.5 if role == 'text' else 3.0
            good = r >= need
            hard = role in ('text', 'accent')   # text must read, accent must pop; primary/secondary may be large panels (check text ON them)
            if hard: ok &= good
            tag = 'ok  ' if good else ('FAIL' if hard else 'warn')
            out.append(f"{tag} {role:9s} {hx} on bg {bg[0][0]}: {r:.2f}:1 (needs {need} as {'text' if role == 'text' else 'a visible element'})"
                       + ('' if good or hard else ' - fine as a panel/fill, but then check text on it: contrast TEXT PANEL'))
    # 3. accent must be the most attention-grabbing (saturation/contrast vs bg) and distinct from primary
    for hx, c in pal.get('accent', []):
        for phx, pc in pal.get('primary', []):
            dh = min(abs(hsl(c)[0] - hsl(pc)[0]), 360 - abs(hsl(c)[0] - hsl(pc)[0]))
            if dh < 25 and abs(gray(c) - gray(pc)) < 15:
                ok = False; out.append(f'FAIL accent {hx} is too close to primary {phx} (hue {dh} deg, grey gap {abs(gray(c) - gray(pc))}); it will not pull focus')
            if dh > 150 and hsl(c)[1] > 80 and hsl(pc)[1] > 80 and abs(hsl(c)[2] - hsl(pc)[2]) < 15:
                out.append(f'warn accent {hx} + primary {phx} are pure complementary at full saturation: vibrates; '
                           'darken/desaturate one or keep the accent to ~10 % area')
    # 4. grayscale hierarchy
    greys = {f'{r}:{hx}': gray(c) for r, lst in pal.items() for hx, c in lst}
    out.append('     greyscale (B&W check): ' + ', '.join(f'{k}={v}' for k, v in greys.items()))
    # 5. mood read-out
    for r, lst in pal.items():
        for hx, c in lst:
            h, s, l = hsl(c)
            mood = ('calm/soft' if s < 45 and l > 55 else 'intense/strong' if s > 70 and l < 60 else
                    'dark/premium' if l < 20 else 'neutral' if s < 12 else 'balanced')
            out.append(f'     {r:9s} {hx}  H{h} S{s} L{l}  -> {mood}')
    print('\n'.join(out)); return ok


def cmd_frame(a):
    x, y, w, h = (int(v) for v in a.box.split(','))
    ff = executable('ffmpeg') or 'ffmpeg'
    raw = subprocess.run([ff, '-v', 'error', '-i', a.image, '-vf', f'crop={w}:{h}:{x}:{y},scale=64:-1:flags=area',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    px = [tuple(raw[i + k] / 255 for k in range(3)) for i in range(0, len(raw) - 2, 3)]
    fg = rgb(a.text)
    rs = sorted(ratio(fg, p) for p in px)
    worst, p10, med = rs[0], rs[len(rs) // 10], rs[len(rs) // 2]
    good = p10 >= a.min
    same = sum(r < 1.15 for r in rs) / len(rs)
    if same > 0.04:
        print(f'  warning: {same:.0%} of the box matches the text colour, so the box probably contains the text itself. '
              'Measure a background PLATE (the frame rendered without this text, e.g. render.js --query plate=1), not the final frame.')
    print(f'{a.text} over {a.image} box {a.box}: worst {worst:.2f}:1 · 10th percentile {p10:.2f}:1 · median {med:.2f}:1 -> '
          f"{'PASS' if good else 'FAIL'} (needs {a.min} at the 10th percentile)")
    if not good: print('  fix: add a backing (blurred shadow / scrim 40-60 %), outline 2-4 px, move the text, or darken/lighten the footage there')
    return good


WEAK_END = {'a', 'an', 'the', 'of', 'to', 'in', 'on', 'at', 'for', 'and', 'or', 'but', 'with', 'by', 'from', 'my', 'your',
            'our', 'is', 'are', 'was', 'be', 'as', 'if', 'so', 'that', 'this'}


def cmd_text(a):
    """Micro-typography lint for on-screen text. Lines = screen line breaks; blank line = new caption group.
    Prefix a line with '*' to mark a deliberate hero line (kinetic stack): that group skips the orphan check,
    and the line right before a hero line may end on a setup word ("Their blood is / *BLUE.")."""
    import re
    src = open(a.file, encoding='utf-8').read() if a.file else a.string.replace('\\n', '\n')
    issues = []
    for gi, group in enumerate(re.split(r'\n\s*\n', src.strip()), 1):
        raw = [l for l in group.split('\n') if l.strip()]
        hero = [l.lstrip().startswith('*') for l in raw]
        lines = [l.lstrip().lstrip('*').strip() if h else l for l, h in zip(raw, hero)]
        group = '\n'.join(lines)
        for li, line in enumerate(lines, 1):
            where = f'group {gi} line {li} "{line.strip()}"'
            if re.search(r'["\']', line) and not re.search(r'\d["\']', line): issues.append(f'{where}: straight quote/apostrophe -> use curly " " \' \'')
            if re.search(r'\d\s?-\s?\d', line): issues.append(f'{where}: hyphen in a number range -> en dash – (2022–2024)')
            if re.search(r'\s-\s|--', line): issues.append(f'{where}: spaced hyphen or "--" -> em dash —')
            if '...' in line: issues.append(f'{where}: three dots -> ellipsis …')
            if re.search(r'\d\s?[xX]\s?\d|\d[xX]\b', line): issues.append(f'{where}: letter x as multiplier/dimension -> ×')
            if '  ' in line: issues.append(f'{where}: double space')
            last = re.sub(r'[^\w]', '', line.split()[-1].lower()) if line.split() else ''
            if li < len(lines) and last in WEAK_END and not hero[li]:
                issues.append(f'{where}: line ends on "{last}" -> keep it with the next words (sense-based break)')
        if not any(hero) and len(lines) >= 2 and len(lines[-1].split()) == 1 and len(lines[-1]) <= 6:
            issues.append(f'group {gi}: orphan word "{lines[-1].strip()}" alone on the last line -> rebalance the break')
        words = len(group.split())
        if a.max_words and words > a.max_words: issues.append(f'group {gi}: {words} words > max {a.max_words} per caption group')
    print('\n'.join(issues) if issues else 'ok: no micro-typography issues found')
    return not issues


def cmd_scale(a):
    sizes = [round(a.base * a.ratio ** i) for i in range(-2, a.steps - 1)]
    names = ['micro', 'small', 'body/caption', 'subhead', 'headline', 'display', 'hero', 'giant', 'giant+']
    for n, s in zip(names, sizes): print(f'{n:13s} {s:5d} px   line-height {round(s * (1.5 if s <= a.base else 1.2 if s < a.base * 3 else 1.0))} px')
    return True


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest='cmd', required=True)
    c = s.add_parser('contrast'); c.add_argument('fg'); c.add_argument('bg'); c.add_argument('--min', type=float, default=4.5)
    c = s.add_parser('palette'); c.add_argument('colors', nargs='+')
    c = s.add_parser('frame'); c.add_argument('image'); c.add_argument('--box', required=True); c.add_argument('--text', required=True)
    c.add_argument('--min', type=float, default=4.5)
    c = s.add_parser('text'); c.add_argument('string', nargs='?', default=''); c.add_argument('--file'); c.add_argument('--max-words', type=int, default=0)
    c = s.add_parser('scale'); c.add_argument('--base', type=float, required=True); c.add_argument('--ratio', type=float, default=1.333)
    c.add_argument('--steps', type=int, default=6)
    a = p.parse_args()
    sys.exit(0 if {'contrast': cmd_contrast, 'palette': cmd_palette, 'frame': cmd_frame, 'text': cmd_text, 'scale': cmd_scale}[a.cmd](a) else 1)
