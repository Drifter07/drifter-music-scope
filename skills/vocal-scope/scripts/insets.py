"""Inline phrase comparisons and lyric timers for Vocal Scope."""
import math
from gold import BLUE, GOLD, BRASS, PAPER, cv2, dot, fit, label, line, note, np, path, text


def _compare(o, c, card, t):
    h, w = o.shape[:2]
    rows = card['compare']
    names = card.get('legend', {}).get(c.lang, ('First', 'Return') if c.lang == 'en' else ('第一遍', '第二遍'))
    # Use half-open windows on the same 5 ms grid as the film's live F0.
    windows = []
    for a, b in rows:
        i, j = (math.ceil(s * 200 - 1e-8) for s in (a, b))
        windows.append((np.arange(i, j) / 200 - a, 12 * np.log2(c.f[i:j] / 440)))
    pitches = np.concatenate([p for _, p in windows])
    pitched = pitches[np.isfinite(pitches)]
    # Keep both scales fixed through playback. A one-semitone minimum range
    # resolves gentle vibrato without magnifying tiny measurement fluctuations.
    lo, hi = (pitched.min(), pitched.max()) if pitched.size else (0, 0)
    center = (hi + lo) / 2
    dy = (h // 2 - 50) / max(hi - lo, 1)
    dx = (w - 12) / max(b - a for a, b in rows)
    for k, ((a, b), (seconds, pitch), name, tint) in enumerate(zip(rows, windows, names, (GOLD, BLUE))):
        top = k * (h // 2)
        y = top + (h // 2 + 28) // 2
        elapsed = min(max(0, t - a), b - a)
        stamp = f'{elapsed:.2f} s' if t >= a else '—'
        text(o, name, 0, top + 14, fit(name, 'med', 22, w - 100), 'med', tint)
        text(o, stamp, w - 1, top + 14, 18, 'num' if t >= a else 'med', PAPER, anchor='r')
        line(o, 6, y, w - 6, y, (71, 67, 61))
        for tick in np.linspace(6, w - 6, 5):
            line(o, tick, y - 4, tick, y + 4, (93, 85, 75))
        n = np.searchsorted(seconds, t - a + 1e-8, side='right')
        x = 6 + seconds[:n] * dx
        v = y - (pitch[:n] - center) * dy
        # Never span a breath, an unvoiced frame or a rejected measurement.
        edges = np.flatnonzero(np.diff(np.isfinite(v), prepend=False, append=False))
        for start, end in edges.reshape(-1, 2):
            if end - start == 1:
                dot(o, x[start], v[start], 1, tint)
            else:
                path(o, x[start:end], v[start:end], tint, 2)
        if n and np.isfinite(v[-1]) and t < b:
            dot(o, x[-1], v[-1], 4, tint)


def _hold(o, c, card, t):
    h, w = o.shape[:2]
    a, b = card['hold']
    elapsed = min(max(0, t - a), b - a)
    when = min(max(t, a), math.nextafter(b, a))
    lyric = next(word for start, end, word in c.lyric if start <= a and b <= end)
    key = next((note(m) for start, end, m in c.notes if start <= when < end), '')
    if key == lyric:
        lyric = 'Sustain' if c.lang == 'en' else '延音'
    text(o, lyric, 0, h // 6, fit(lyric, 'med', 26, w - 76 if key else w), 'med', BRASS)
    if key:
        text(o, key, w - 1, h // 6, 25, 'med', BLUE, anchor='r')
    total = f'{b - a:.2f}'
    size = fit(total, 'num', 60, w - 36)
    right = (w + label(total, 'num', size, PAPER)[0].shape[1] - 27) // 2
    text(o, f'{elapsed:.2f}', right, h // 2, size, 'num', PAPER, anchor='r')
    text(o, 's', right + 27, h // 2 + size // 5, 27, 'num', BRASS, anchor='r')
    y = h * 5 // 6
    tip = 6 + (w - 12) * elapsed / (b - a)
    line(o, 6, y, w - 6, y, (93, 85, 75), 2)
    line(o, 6, y, tip, y, GOLD, 2)
    dot(o, tip, y, 4, GOLD)


def widget(film, o, card, t, x, alpha):
    """Draw inside the card's inset and return the left edge of its copy."""
    w = min(260, film.r - x - 485 - 28)
    h = 196 if film.square else 164
    y = film.Y(480) - h // 2
    if alpha > 0:
        region = o[y:y + h, x:x + w]
        inset = region.copy()
        draw = _compare if 'compare' in card else _hold
        draw(inset, film.c, card, t)
        cv2.addWeighted(region, 1 - alpha, inset, alpha, 0, dst=region)
    return x + w + 28
