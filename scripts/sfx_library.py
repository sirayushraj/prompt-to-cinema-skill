#!/usr/bin/env python3
"""Bundled SFX library: measure, search, place and de-duplicate sounds.

  refresh            measure every audio file and update catalog.json (keeps hand-written fields)
  find WORDS...      search id/category/tags/description/use_for (usable sounds only)
  show ID            print one catalog entry
  place ID SECONDS   ffmpeg filter that lands the sound's sync point exactly on SECONDS
  dupes              near-duplicate scan (needs NumPy)

Library: --library, else MVD_SFX_LIBRARY / config sfx_library, else <skill>/sound-effects.
Measurement uses FFmpeg + NumPy. find/show/place are stdlib only. No network access.
"""
import argparse, hashlib, itertools, json, pathlib, re, subprocess, sys
from mvd_paths import sfx_library, executable

AUDIO = {'.mp3', '.wav', '.ogg', '.flac', '.m4a', '.aif', '.aiff'}
SR = 48000
HUMAN = ('category', 'tags', 'description', 'use_for', 'avoid', 'intensity', 'sync_point', 'curated_notes')
REF_RMS, PEAK_CAP = -18.0, -1.0   # gain_db brings the loudest 100 ms to -18 dBFS RMS, peak capped at -1 dBFS


def ffmpeg():
    return executable('ffmpeg') or sys.exit('FFmpeg not found (set MVD_FFMPEG or install it)')


def decode(path, hp=False):
    import numpy as np
    af = ['-af', 'highpass=f=30:poles=2'] if hp else []
    raw = subprocess.run([ffmpeg(), '-v', 'error', '-i', str(path), *af, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)


def measure(path):
    import numpy as np
    db = lambda v: 20 * np.log10(v + 1e-12)
    raw = decode(path)
    if np.max(np.abs(raw)) < 1e-4:
        return dict(usable=False, measured_notes=[f'digitally silent (peak {db(np.max(np.abs(raw))):.0f} dBFS) - do not use'])
    x = raw.mean(1)
    P = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    sub, dc = P[f < 30].sum() / P.sum(), np.mean(x) / np.max(np.abs(x))
    needs_hp = sub > 0.15 or abs(dc) > 0.02
    st = decode(path, hp=True) if needs_hp else raw
    x = st.mean(1); pk = np.max(np.abs(st))
    h = int(0.005 * SR); k = len(x) // h
    e = db(np.sqrt(np.mean(x[:k * h].reshape(k, h) ** 2, 1))); top = e.max()
    act = np.nonzero(e > top - 30)[0]
    onset, peak = int(act[0] * 5), int(np.argmax(e) * 5)
    # perceived attack of the FIRST MAJOR hit: find the first moment the 5 ms envelope (1 ms hop) comes within 6 dB
    # of its maximum, then step back to that hit's fastest energy rise in the preceding 80 ms. A plain "50 % of peak
    # amplitude" rule lands ~50 ms late on soft-bodied sounds (bass thumps); searching up to the global peak instead
    # jumps to a later, louder hit on multi-hit sounds (tick runs, two-tone buttons, slide + snap).
    hop = SR // 1000
    env = 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(5 * hop) / (5 * hop), 'same'))[::hop] + 1e-9)
    first = int(np.nonzero(env >= env.max() - 6)[0][0])
    a0 = max(first - 80, 0)
    seg = np.diff(env[a0:first + 1])
    transient = int(a0 + 1 + np.argmax(seg)) if len(seg) else first
    gaps, run = [], 0
    for i in range(act[0], act[-1] + 1):
        if e[i] < top - 45: run += 1
        else:
            if run >= 8: gaps.append([int((i - run) * 5), int(i * 5)])
            run = 0
    w = int(0.1 * SR); loud = 10 * np.log10(np.max(np.convolve(x ** 2, np.ones(w) / w, 'valid')) + 1e-12)
    mono_loss = db(np.max(np.abs(st))) - db(np.max(np.abs(x)))
    info = json.loads(subprocess.run([executable('ffprobe') or 'ffprobe', '-v', 'error', '-show_entries',
                      'format=duration,bit_rate:stream=codec_name,sample_rate,channels', '-of', 'json', str(path)],
                      capture_output=True, text=True).stdout)
    s, fm = info['streams'][0], info['format']
    notes = []
    if needs_hp: notes.append(f'{sub:.0%} of raw energy is below 30 Hz (DC offset {dc:+.2f}): keep the highpass filter')
    if pk < 10 ** (-18 / 20): notes.append(f'exported very quietly (peak {db(pk):.0f} dBFS): apply gain_db')
    if onset >= 50: notes.append(f'{onset} ms of silence before the sound: always place via sync_ms')
    for a, b in gaps: notes.append(f'internal dropout {a}-{b} ms')
    if mono_loss > 4: notes.append(f'channels partly out of phase: {mono_loss:.1f} dB quieter in mono; mono-check the mix')
    return dict(usable=True, duration_s=round(float(fm['duration']), 3),
                quality=f"{s['codec_name'].upper()} {int(s['sample_rate']) / 1000:g} kHz {'stereo' if s['channels'] == 2 else 'mono'} ~{round(int(fm.get('bit_rate', 0)) / 1000)} kbps",
                onset_ms=onset, transient_ms=transient, peak_ms=peak,
                gain_db=round(float(min(REF_RMS - loud, PEAK_CAP - db(pk))), 1),
                filters='highpass=f=30:poles=2' if needs_hp else '', mono_loss_db=round(float(mono_loss), 1),
                measured_notes=notes)


def load(lib):
    p = lib / 'catalog.json'
    return json.loads(p.read_text(encoding='utf-8-sig')) if p.is_file() else []


def refresh(lib):
    old = {r['path']: r for r in load(lib)}
    files = sorted(p for p in lib.iterdir() if p.suffix.lower() in AUDIO)
    rows = []
    for p in files:
        prev = old.get(p.name, {})
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        slug = re.sub(r'[^a-z0-9]+', '-', p.stem.lower()).strip('-')
        row = dict(id=prev.get('id', slug), path=p.name, original_path=p.name,
                   source_url=prev.get('source_url', 'user-supplied library (original source not recorded)'),
                   author=prev.get('author', 'unknown (user-supplied)'),
                   license=prev.get('license', 'owner-supplied; original licence not recorded - confirm before commercial delivery'),
                   review_sha256=sha, original_sha256=sha)
        for k in HUMAN:
            if k in prev: row[k] = prev[k]
        row.setdefault('category', 'uncategorized'); row.setdefault('sync_point', 'transient')
        row.update(measure(p))
        if row['usable']:
            row['sync_ms'] = row[{'transient': 'transient_ms', 'peak': 'peak_ms', 'start': 'onset_ms'}[row['sync_point']]]
        if row['category'] == 'uncategorized': row['measured_notes'].append('not yet described: audition, then fill category/tags/description/use_for')
        rows.append(row)
        print(f"{'ok ' if row['usable'] else 'BAD'} {p.name}", file=sys.stderr)
    (lib / 'catalog.json').write_text(json.dumps(rows, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    gone = set(old) - {p.name for p in files}
    print(json.dumps(dict(catalog=str(lib / 'catalog.json'), sounds=len(rows), usable=sum(r['usable'] for r in rows),
                          removed_entries=sorted(gone))))


def find(lib, words):
    words = [w.lower() for w in words]
    hits = []
    for r in load(lib):
        if not r.get('usable', True): continue
        hay = ' '.join([r['id'], r.get('category', ''), ' '.join(r.get('tags', [])), r.get('description', ''),
                        ' '.join(r.get('use_for', []))]).lower()
        score = sum(len(re.findall(r'\b' + re.escape(w), hay)) for w in words)   # word-start match: 'ping' != 'typing'
        if score: hits.append((score, r))
    for _, r in sorted(hits, key=lambda t: -t[0]):
        print(f"{r['id']:34s} {r.get('category', ''):12s} {r['duration_s']:5.2f}s sync {r['sync_ms']:4d}ms  {r.get('description', '')[:90]}")


def place(lib, sid, t, level, idx):
    r = next((r for r in load(lib) if r['id'] == sid), None) or sys.exit(f'unknown id {sid}')
    if not r.get('usable', True): sys.exit(f'{sid} is not usable: {r["measured_notes"]}')
    start = t * 1000 - r['sync_ms']
    chain = [f'atrim=start={-start / 1000:.4f},asetpts=PTS-STARTPTS'] if start < 0 else []
    if r.get('filters'): chain.append(r['filters'])
    chain.append(f"volume={r['gain_db'] + level:+.1f}dB")
    if start > 0: chain.append(f'adelay={start:.0f}:all=1')
    print(json.dumps(dict(input=str(lib / r['path']), filter=f"[{idx}:a]{','.join(chain)}[sfx{idx}]",
                          sound_starts_s=round(max(start, 0) / 1000, 4), sync_ms=r['sync_ms'], sync_point=r['sync_point'],
                          notes=r.get('measured_notes', []) + r.get('curated_notes', [])), indent=1))


def dupes(lib, threshold):
    import numpy as np
    def band(p):
        x = decode(p).mean(1)
        if np.max(np.abs(x)) < 1e-4: return None
        X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < 200) | (f > 8000)] = 0   # ignore rumble/encoder HF
        x = np.fft.irfft(X, len(x)); i = np.nonzero(np.abs(x) > np.max(np.abs(x)) * 10 ** (-45 / 20))[0]
        return x[i[0]:i[-1] + 1]
    sig = {p.name: band(p) for p in sorted(lib.iterdir()) if p.suffix.lower() in AUDIO}
    out = []
    for a, b in itertools.combinations([k for k, v in sig.items() if v is not None], 2):
        s, l = sorted((sig[a], sig[b]), key=len)
        N = 1 << (len(s) + len(l) - 2).bit_length()
        c = np.fft.irfft(np.fft.rfft(l, N) * np.conj(np.fft.rfft(s, N)), N)
        c = np.r_[c[N - (len(s) - 1):], c[:len(l)]] if len(s) > 1 else c[:len(l)]
        lags = np.arange(-(len(s) - 1), len(l)); cs = np.r_[0, np.cumsum(l ** 2)]
        eb = cs[np.clip(lags + len(s), 0, len(l))] - cs[np.clip(lags, 0, len(l))]
        r = np.abs(c) / np.sqrt(np.dot(s, s) * eb + 1e-12); r[eb < 0.02 * eb.max()] = 0
        if r.max() >= threshold: out.append((float(r.max()), a, b))
    for r, a, b in sorted(out, reverse=True): print(f'{r:.3f}  {a}  <->  {b}')
    print(f'{len(out)} pair(s) >= {threshold} (same recording, possibly trimmed/re-encoded/re-levelled). '
          'Inspect before removing; 0.55-0.8 can be a re-processed copy, check slice-by-slice.', file=sys.stderr)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--library', default=None)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('refresh'); sub.add_parser('find').add_argument('words', nargs='+')
    sub.add_parser('show').add_argument('id')
    pl = sub.add_parser('place'); pl.add_argument('id'); pl.add_argument('seconds', type=float)
    pl.add_argument('--level', type=float, default=0.0, help='extra dB on top of gain_db (e.g. -12 under narration)')
    pl.add_argument('--input-index', type=int, default=1)
    sub.add_parser('dupes').add_argument('--threshold', type=float, default=0.85)
    a = ap.parse_args()
    lib = pathlib.Path(a.library).expanduser().resolve() if a.library else sfx_library()
    if a.cmd == 'refresh': refresh(lib)
    elif a.cmd == 'find': find(lib, a.words)
    elif a.cmd == 'show': print(json.dumps(next((r for r in load(lib) if r['id'] == a.id), None), indent=1))
    elif a.cmd == 'place': place(lib, a.id, a.seconds, a.level, a.input_index)
    else: dupes(lib, a.threshold)
