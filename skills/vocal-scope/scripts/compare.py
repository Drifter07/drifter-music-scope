#!/usr/bin/env python3
"""Compare two equal vocal windows. Spectral cues cannot identify register or resonance."""
import argparse
import math
from pathlib import Path
import subprocess

import numpy as np

from measure import decode, SR, WIN, N, HARM
from review import candidates, RATE, table


def shares(power):
    summed = power.sum(axis=0)
    total = summed.sum()
    if not 0 < total < math.inf:
        raise ValueError('No usable harmonic energy in this window.')
    return ' '.join(f'H{i} {v:.1f}%' for i, v in enumerate(100 * (summed / total), 1))


def original(source, times, f0):
    """Project the aligned mix onto each retained F0 and its harmonics through H8."""
    centers = np.rint(times * SR).astype(int)
    phase = (-2j * np.pi / SR) * np.outer(HARM, np.arange(N))
    powers = []
    end = 0
    for center, hz in zip(centers, f0):
        if center >= end:
            end = min(int(center) + 20 * SR, int(centers[-1]) + 1)
            x, _, offset = decode(source, int(center), end)
        i = center - offset - N // 2
        if i < 0 or i + N > len(x):
            raise ValueError('Move the window at least 32 ms inside the source.')
        frame = x[i:i + N]
        amp = np.sum(np.exp(phase * hz) * ((frame - frame.mean()) * WIN), axis=1)
        powers.append(np.abs(amp) ** 2)
    return np.asarray(powers)


def frame(seconds):
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError('Use finite, nonnegative times.')
    index = round(seconds * RATE)
    if abs(index / RATE - seconds) > 1e-6:
        raise ValueError('Choose times on the 5 ms grid.')
    return index


def compare(path, a, b, length, source=None):
    if source is not None and not source.is_file():
        raise ValueError('Use a local audio or video file for --source.')
    data = table(path)
    count = frame(length)
    starts = frame(a), frame(b)
    if count < 1 or max(starts) + count > len(data):
        raise ValueError('Choose a positive duration and windows fully inside the clip.')
    lines = []
    for i, first in enumerate(starts, 1):
        rows = data[first:first + count]
        hz, power, ok = candidates(rows)
        if not ok.any():
            raise ValueError(f'No valid frames in window {i}.')
        lo, mid, hi = np.percentile(hz[ok], [10, 50, 90])
        lines.append(f'{i}  {first / RATE:.3f}–{(first + count) / RATE:.3f} s  {ok.sum()}/{count} valid  '
                     f'F0 median {mid:.2f} Hz  P10–P90 {lo:.2f}–{hi:.2f} Hz')
        lines.append('  Matched peaks    ' + shares(power[ok]))
        if source is not None:
            mix = original(source, rows['source_s'][ok], hz[ok])
            lines.append('  Original at F0   ' + shares(mix))
    lines.append('Shares use summed H1–H8 power per window. Check the vowel, singer and mix by ear.')
    print('\n'.join(lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('table', type=Path, help='reviewed track.csv')
    for name in ('start_a', 'start_b', 'duration'):
        ap.add_argument(name, type=float, help='clip-relative seconds on the 5 ms grid')
    ap.add_argument('--source', type=Path, help='original mix aligned with source_s in the table')
    args = ap.parse_args()
    try:
        compare(args.table, args.start_a, args.start_b, args.duration, args.source)
    except (OSError, ValueError, OverflowError, subprocess.CalledProcessError) as exc:
        ap.error(str(exc))


if __name__ == '__main__':
    main()
