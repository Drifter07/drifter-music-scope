#!/usr/bin/env python3
"""Measure a pre-listened phrase or whole performance. A pitch candidate can belong to any source."""
import argparse
import hashlib
import csv
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from scipy.fft import rfft
from scipy.io import wavfile
from scipy.signal import find_peaks

SR, N, FFT = 32000, 2048, 8192
HOP = SR // 200
WIN = np.hanning(N)
HARM = np.arange(1, 9)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as src:
        for chunk in iter(lambda: src.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def decode(path, start, end):
    # Decode context on both sides so a cut through a vowel keeps its true centre.
    offset = max(0, start - N // 2)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / 'excerpt.wav'
        subprocess.run([
            'ffmpeg', '-v', 'error', '-nostdin', '-ss', str(offset / SR),
            '-protocol_whitelist', 'file,pipe', '-i', str(path.resolve()), '-map', '0:a:0', '-t', str((end - offset + N // 2) / SR),
            '-af', f'aresample={SR}:async=1:first_pts=0', '-c:a', 'pcm_f32le', str(wav)
        ], check=True)
        _, x = wavfile.read(wav)
    if len(x) < end - offset or not np.isfinite(x).all():
        raise ValueError('The selected interval extends past the audio or has invalid samples.')
    x = x.reshape(len(x), -1).astype(float)
    power = np.mean(x * x, axis=1)
    return x.mean(axis=1), power, offset


def estimate(x, low, high):
    """Fit harmonic families to interpolated spectral peaks. Drop competing solutions."""
    if len(x) != N:
        return None
    x = x - np.mean(x)
    total = 2 * np.mean(x * x)
    if total < 2e-6:  # below -60 dBFS RMS
        return None
    mag = abs(rfft(x * WIN, FFT)) * (2 / WIN.sum())
    if mag.max() ** 2 < .05 * total:
        return None
    p = find_peaks(mag, height=.035 * mag.max(), distance=5)[0]
    if not len(p):
        return None
    # Quadratic interpolation of log amplitude at each peak.
    a, b, c = np.log(mag[[p - 1, p, p + 1]] + 1e-15)
    hz = (p + .5 * (a - c) / (a - 2 * b + c)) * SR / FFT
    guesses = (hz[:, None] / HARM).ravel()
    guesses = guesses[(guesses >= low) & (guesses <= high)]
    if not len(guesses):
        return None
    targets = guesses[:, None] * HARM
    right = np.searchsorted(hz, targets).clip(max=len(hz) - 1)
    left = (right - 1).clip(min=0)
    idx = np.where(abs(hz[left] - targets) < abs(hz[right] - targets), left, right)
    error = abs(hz[idx] - targets)
    amp = mag[p[idx]] * (error < np.maximum(12, .015 * targets))
    # Even harmonics alone cannot establish the lower octave. Reject other divisors too.
    strong = amp > .08 * amp.max(axis=1, keepdims=True)
    primitive = np.gcd.reduce(HARM * strong, axis=1) == 1
    scores = np.sqrt(amp).sum(axis=1) * primitive
    k = scores.argmax()
    if not scores[k]:
        return None
    power = amp[k] ** 2
    if power.sum() < total * (.65 if strong[k].sum() == 1 else .30):
        return None
    f0 = np.average(hz[idx[k]] / HARM, weights=power)
    rivals = abs(np.log2(guesses / f0)) > .08
    if not low <= f0 <= high or np.any(scores[rivals] >= scores[k] * .86):
        return None
    return f0, 100 * power[2] / power.sum(), *power


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='local audio or video file')
    for name, unit in [('start', 'source seconds'), ('end', 'source seconds, exclusive'),
                       ('low', 'lower pitch bound, Hz'), ('high', 'upper pitch bound, Hz')]:
        parser.add_argument('--' + name, type=float, required=True, help=unit)
    parser.add_argument('--out', type=Path, required=True, help='new output directory')
    args = parser.parse_args()
    if not args.input.is_file() or args.out.exists():
        parser.error('Supply a local file and a new output directory.')
    if not 50 <= args.low < args.high <= 1600:
        parser.error('Use an independently heard pitch range within 50–1600 Hz.')
    if not 0 <= args.start < args.end < np.inf:
        parser.error('Choose nonnegative, increasing source times.')
    start, end = round(args.start * SR), round(args.end * SR)
    if not .08 * SR <= end - start <= 600 * SR:
        parser.error('Choose an interval of 0.08–600 seconds.')
    # Keep audio memory bounded while preserving the context of every centred window.
    # Neither the 5 ms measurement clock nor the voicing-run filter resets at a boundary.
    rows = []
    chunk_end = start
    for t in range(start, end, HOP):
        if t >= chunk_end:
            chunk_end = min(end, t + 20 * SR)
            try:
                mono, power, offset = decode(args.input, t, chunk_end)
            except (OSError, subprocess.CalledProcessError, ValueError) as exc:
                parser.error(str(exc))
        mid = t - offset
        window = slice(max(0, mid - N // 2), mid + N // 2)
        db = 10 * np.log10(max(1e-12, power[window].mean()))
        pair = estimate(mono[window], args.low, args.high)
        rows.append([t / SR, (t - start) / SR, None, round(db, 2), None] + [None] * 8)
        if pair:
            rows[-1][2], rows[-1][4] = (round(float(v), 2) for v in pair[:2])
            rows[-1][5:] = [float(v) for v in pair[2:]]
    # A few isolated estimates in a breath or attack are poor evidence for a note.
    valid = np.flatnonzero([r[2] is not None for r in rows])
    for run in np.split(valid, np.flatnonzero(np.diff(valid) > 1) + 1):
        if len(run) < 5:
            for i in run:
                rows[i][2] = None
                rows[i][4:] = [None] * 9
    fields = ['source_s', 'relative_s', 'f0_hz', 'mix_rms_dbfs', 'h3_pct'] + [f'h{k}_power' for k in HARM]
    kept = [r for r in rows if r[2] is not None]
    medians = {fields[i]: round(float(np.median([r[i] for r in kept])), 2) if kept else None
               for i in (2, 3, 4)}
    info = dict(source=args.input.name, source_seconds=[start / SR, end / SR],
                search_hz=[args.low, args.high], frames=len(rows), accepted=len(kept),
                accepted_frame_medians=medians, sample_rate=SR, hop_ms=5, window_ms=64,
                level='All-channel mean power, centred rectangular window, clipped at media edges, floor -120 dBFS.',
                pitch='Mono mean, Hann FFT peak families H1-H8. Gaps indicate rejected or incomplete frames.',
                h3_pct='100 times H3 peak power divided by summed matched H1-H8 peak powers, unsmoothed.',
                limits='Any instrument or voice can dominate. No automatic singer, register, resonance or emotion attribution.')
    args.out.mkdir(parents=True, exist_ok=False)
    with (args.out / 'frames.csv').open('w', newline='', encoding='utf-8') as f:
        csv.writer(f).writerows([fields, *rows])
    info.update(source_sha256=digest(args.input), frames_sha256=digest(args.out / "frames.csv"))
    (args.out / 'summary.json').write_text(json.dumps(info, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'{len(kept)}/{len(rows)} accepted frames in {args.out}')


if __name__ == '__main__':
    main()
