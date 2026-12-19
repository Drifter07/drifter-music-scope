#!/usr/bin/env python3
"""Filter measured lead candidates against reviewed notes, preserving gaps and mix level."""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path

import numpy as np

RATE = 200
POWERS = [f'h{k}_power' for k in range(1, 9)]
FIELDS = ['source_s', 'relative_s', 'f0_hz', 'mix_rms_dbfs', 'h3_pct', *POWERS]


def table(path):
    """Validate both clocks before taking any row offsets."""
    with path.open(encoding='utf-8-sig') as f:
        if next(csv.reader(f), []) != FIELDS:
            raise ValueError(f'{path.name}: expected the measure.py CSV header.')
        data = np.loadtxt(f, delimiter=',', dtype=[(key, float) for key in FIELDS],
                          converters=lambda s: float(s or 'nan'), ndmin=1, comments=None)
    times = np.arange(len(data)) / RATE
    if (not len(data) or not 0 <= data['source_s'][0] < math.inf
            or not np.allclose(data['relative_s'], times, atol=1e-6, rtol=0)
            or not np.allclose(data['source_s'] - data['source_s'][0], times, atol=1e-6, rtol=0)):
        raise ValueError(f'{path.name}: expected continuous source and relative clocks at 5 ms.')
    return data


def cut(path, start, count):
    data = table(path)
    first = round((start - data['source_s'][0]) * RATE)
    # The 32 kHz measurement clock rounds the requested start to the nearest sample.
    if (first < 0 or first + count > len(data)
            or abs(data['source_s'][first] - start) > 2e-5):
        raise ValueError(f'{path.name}: check source coverage, 5 ms alignment and stem origin.')
    return data[first:first + count].copy()


def candidates(rows):
    hz = rows['f0_hz']
    power = np.column_stack([rows[k] for k in POWERS])
    total = power.sum(axis=1)
    valid = ((hz >= 40) & (hz <= 2000) & (power >= 0).all(axis=1)
             & np.isfinite(total) & (total > 0))
    return hz, power, valid


def intervals(sheet, key, times):
    previous = 0
    for row in sheet.get(key, []):
        if not isinstance(row, list) or len(row) != (3 if key == 'notes' else 2):
            raise ValueError(f'Check the fields in {key}.')
        a, b = row[:2]
        if not previous <= a < b <= sheet['duration']:
            raise ValueError(f'Check the order and bounds in {key} at {a}.')
        if key == 'notes' and not (type(row[2]) is int and 12 <= row[2] <= 120):
            raise ValueError(f'Check the MIDI note at {a}.')
        previous = b
        yield row, slice(*np.searchsorted(times, [a, b]))


def coverage(reasons):
    counts = Counter(reasons)
    kept = counts.pop('accepted', 0)
    return dict(frames=len(reasons), accepted=kept, rejected=dict(counts),
                coverage_pct=round(100 * kept / len(reasons), 2) if len(reasons) else None)


def review(mix, sheet, out, stem=None, stem_origin=None, tolerance=3.15, floor_db=None):
    if out.exists():
        raise ValueError('Choose a new output directory.')
    start, duration = sheet['start'], sheet['duration']
    if not (0 <= start < math.inf and 0 < duration <= 600
            and abs(round(duration * RATE) / RATE - duration) < 1e-6):
        raise ValueError('Use a nonnegative source start and a 5 ms duration up to 600 seconds.')
    if not 0 <= tolerance < math.inf or (floor_db is not None and not math.isfinite(floor_db)):
        raise ValueError('Use a finite nonnegative tolerance and a finite level floor.')
    if stem is None and (stem_origin is not None or sheet.get('mix_windows')):
        raise ValueError('Supply --stem to use --stem-origin or mix_windows.')
    if stem is not None:
        stem_origin = 0 if stem_origin is None else stem_origin
        if not math.isfinite(stem_origin):
            raise ValueError('Use a finite --stem-origin.')

    count = round(duration * RATE)
    times = np.arange(count) / RATE
    mix_rows = cut(mix, start, count)
    if not np.isfinite(mix_rows['mix_rms_dbfs']).all():
        raise ValueError('Missing or invalid mix levels.')
    rows = mix_rows
    use_mix = np.full(count, stem is None)
    if stem is not None:
        rows = cut(stem, start - stem_origin, count)
        for _, section in intervals(sheet, 'mix_windows', times):
            use_mix[section] = True
        rows[use_mix] = mix_rows[use_mix]

    if not sheet.get('notes'):
        raise ValueError('Supply reviewed note centers before filtering pitch candidates.')
    notes = list(intervals(sheet, 'notes', times))
    target = np.full(count, np.nan)
    for (_, _, key), section in notes:
        target[section] = key
    hz, power, valid = candidates(rows)
    reasons = np.full(count, 'accepted', dtype=object)
    pitch = 69 + 12 * np.log2(np.where(valid, hz, 440) / 440)
    reasons[np.abs(pitch - target) > tolerance] = 'outside_tolerance'
    if floor_db is not None:
        reasons[~(rows['mix_rms_dbfs'] >= floor_db)] = 'below_floor'
    reasons[~valid] = 'invalid_candidate'
    reasons[~np.isfinite(hz)] = 'missing_f0'
    reasons[np.isnan(target)] = 'outside_notes'
    for key in ('mute_pitch', 'overlap', 'breaths'):
        for _, section in intervals(sheet, key, times):
            reasons[section] = key

    # Log half-open runs so each rejection can be replayed in the edit.
    changes = (reasons[1:] != reasons[:-1]) | (use_mix[1:] != use_mix[:-1])
    edges = [0, *(np.flatnonzero(changes) + 1).tolist(), count]
    excluded = [dict(start=a / RATE, end=b / RATE, reason=reasons[a],
                     source='mix' if use_mix[a] else 'stem')
                for a, b in zip(edges, edges[1:]) if reasons[a] != 'accepted']
    report = dict(start=start, duration=duration, hop_ms=5, stem_origin=stem_origin,
                  mix_windows=sheet.get('mix_windows', []), tolerance_semitones=tolerance,
                  floor_db=floor_db, **coverage(reasons), exclusions=excluded,
                  notes=[dict(start=a, end=b, midi=key, **coverage(reasons[section]))
                         for (a, b, key), section in notes],
                  limits='Times within the edit are relative. Filtering cannot establish singer identity.')
    out.mkdir(parents=True)
    with (out / 'track.csv').open('x', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        for i, row in enumerate(mix_rows):
            keep = reasons[i] == 'accepted'
            h3 = round(float(100 * power[i, 2] / power[i].sum()), 2) if keep else None
            writer.writerow([row['source_s'], times[i], hz[i] if keep else None,
                             row['mix_rms_dbfs'], h3, *(power[i] if keep else [None] * 8)])
    (out / 'review.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mix', type=Path, help='mix frames.csv from measure')
    ap.add_argument('sheet', type=Path, help='reviewed cue sheet JSON')
    ap.add_argument('--out', required=True, type=Path, help='new output directory')
    ap.add_argument('--stem', type=Path, help='optional measured stem frames.csv')
    ap.add_argument('--stem-origin', type=float, help='source second at stem zero (default 0)')
    ap.add_argument('--tolerance', type=float, default=3.15, help='maximum distance from note in semitones')
    ap.add_argument('--floor-db', type=float, help='optional minimum dBFS in the selected mix or stem')
    args = ap.parse_args()
    try:
        sheet = json.loads(args.sheet.read_text(encoding='utf-8'))
        report = review(args.mix, sheet, args.out, args.stem, args.stem_origin, args.tolerance, args.floor_db)
    except (OSError, KeyError, ValueError, TypeError, OverflowError) as exc:
        ap.error(str(exc))
    print(f"{report['accepted']}/{report['frames']} frames retained. Check {args.out / 'review.json'} by ear.")


if __name__ == '__main__':
    main()
