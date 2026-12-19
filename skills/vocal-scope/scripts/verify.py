#!/usr/bin/env python3
"""Read-only CFR film checks. Positive lag means the output audio is late."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import subprocess

import numpy as np
from scipy.signal import correlate

SR = 16000  # common analysis rate, no assumptions about source sample rate


def run(*args):
    p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode or p.stderr:
        raise ValueError(p.stderr.decode(errors='replace')[:600] or 'Decoder failed')
    return p.stdout


def decode(path, start, length):
    data = run('ffmpeg', '-v', 'error', '-nostdin', '-xerror', '-protocol_whitelist', 'file,pipe',
               '-ss', str(start), '-i', str(path), '-map', '0:a:0', '-t', str(length),
               '-af', f'aresample={SR}:async=1:first_pts=0:min_hard_comp=0.001',
               '-ac', '2', '-f', 'f32le', 'pipe:1')
    return np.frombuffer(data, '<f4').reshape(-1, 2).astype(float)


def match(x, y, radius, limit):
    # Each shift uses the same number of samples, with local mean and norm.
    n = len(x)
    x = x - x.mean()
    def sums(z):
        c = np.r_[0., z.cumsum()]
        return c[n:] - c[:-n]
    ss = np.maximum(sums(y*y) - sums(y)**2/n, 0)
    silent = np.std(x) < 1e-5
    if silent or ss.max() < n*1e-10:
        return {'state': 'silent' if silent and ss[radius] < n*1e-10 else 'mismatch'}
    corr = correlate(y, x, mode='valid', method='fft') / np.sqrt(np.maximum(ss*(x@x), 1e-24))
    k = int(np.argmax(corr))
    score = float(corr[k])
    other = corr[np.abs(np.arange(len(corr))-k) > max(1, limit)]
    if not math.isfinite(score) or score < .95:
        return {'state': 'mismatch'}
    if other.size and other.max() >= score - .0005:
        return {'state': 'ambiguous', 'peak': round(score, 5)}
    lag = k - radius
    return {'state': 'ok' if abs(lag) <= limit else 'late' if lag > 0 else 'early',
            'lag_ms': 1000 * lag / SR, 'peak': round(score, 5)}


def packet_signature(path):
    """Compare an already cut master and a picture-only revision, including priming."""
    if not path.is_file():
        raise ValueError('Missing reference master')
    data = json.loads(run('ffprobe', '-v', 'error', '-protocol_whitelist', 'file,pipe',
                          '-select_streams', 'a:0', '-show_packets', '-show_streams',
                          '-show_data_hash', 'sha256', '-show_entries',
                          'stream=codec_name,sample_rate,channels,time_base,extradata_hash:'
                          'packet=pts,dts,duration,size,data_hash',
                          '-of', 'json', str(path.resolve())))
    packets = data.get('packets', [])
    if not packets or any(not p.get('data_hash') or 'pts' not in p for p in packets):
        raise ValueError('Audio packet hashes or timestamps unavailable')
    codec = {k: data["streams"][0].get(k) for k in ("codec_name", "sample_rate", "channels", "time_base", "extradata_hash")}
    return hashlib.sha256(json.dumps([codec, packets], sort_keys=True).encode()).hexdigest()


def verify(path, ref, args):
    meta = json.loads(run('ffprobe', '-v', 'error', '-protocol_whitelist', 'file,pipe',
                          '-select_streams', 'v:0', '-show_frames', '-show_streams',
                          '-show_entries', 'stream=width,height,time_base,duration:frame=pts,pkt_pts,duration,pkt_duration',
                          '-of', 'json', str(path)))
    video = meta['streams'][0]
    shape = f"{video['width']}x{video['height']}"
    step = float(Fraction(video['time_base']))
    fps = float(args.fps)
    frames = meta['frames']  # decoded display order, not packet order
    pts = np.array([int(f['pts'] if 'pts' in f else f['pkt_pts']) for f in frames]) * step
    durations = np.array([int(f.get('duration', f.get('pkt_duration', -1))) for f in frames]) * step
    expected = round(args.duration*fps)
    atol = max(1e-6, step * 1.001)
    tests = {
        'size': args.size is None or shape == args.size,
        'count': len(frames) == expected,
        'pts': bool(np.all(np.diff(pts) > 0) and np.all(abs(pts-np.arange(len(pts))/fps) < atol)),
        'frame_duration': bool(np.all(durations > 0) and np.all(abs(durations-1/fps) < atol)),
        'video_duration': abs(float(video['duration'])-args.duration) <= max(atol, .5/fps)
    }
    audio = decode(path, 0, args.duration + 1)
    tests['audio_duration'] = abs(len(audio)/SR-args.duration) <= max(.025, 1/fps)
    n = min(len(ref), len(audio), round(args.duration*SR))
    if n < SR//10:
        raise ValueError('Insufficient decoded audio')
    radius = min(round(.12 * SR), n//8)
    length = min(SR, n-2*radius)
    limit = round(args.lag_ms*SR/1000)
    if limit >= radius:
        raise ValueError('Lag tolerance exceeds search radius')
    windows = []
    # Sample both ends and the middle, with extra checks spaced at most 10 s apart
    # on long performances. Keep separate statuses for quiet or ambiguous excerpts.
    probes = set(np.linspace(radius, n-radius-length, 3).round().astype(int))
    if args.duration > 20:
        probes.update(range(radius, n-radius-length, 10*SR))
    for i in sorted(probes):
        channels = [match(ref[i:i+length, ch], audio[i-radius:i+length+radius, ch], radius, limit)
                    for ch in range(2)]
        windows.append({'start_s': float(i/SR), 'length_s': length/SR, 'LR': channels})
    states = [r['state'] for w in windows for r in w['LR']]
    tests['audio_match'] = 'ok' in states and set(states) <= {'ok', 'silent', 'ambiguous'}
    return {'passed': all(tests.values()), 'size': shape, 'frames': len(frames),
            'audio_s': len(audio)/SR, 'tests': tests, 'windows': windows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('outputs', type=Path, nargs='+')
    p.add_argument('--start', required=True, type=float)
    p.add_argument('--duration', required=True, type=float)
    p.add_argument('--audio-copy', type=Path, metavar='MASTER',
                   help='Require identical first audio packets and timing to an already cut master.')
    p.add_argument('--size', help='e.g. 1920x1080')
    p.add_argument('--fps', type=Fraction, default=Fraction(25))
    p.add_argument('--lag-ms', type=float, default=2.)
    a = p.parse_args()
    if not (0 <= a.start < math.inf and .1 <= a.duration <= 600 and 0 < a.fps <= 240 and 0 <= a.lag_ms < 120):
        p.error('Check start, duration (0.1–600 seconds), fps and lag tolerance.')
    report = {'source': str(a.source), 'start_s': a.start, 'duration_s': a.duration,
              'fps': str(a.fps), 'lag_limit_ms': a.lag_ms, 'outputs': []}
    try:
        if not a.source.is_file():
            raise ValueError('Missing local source file')
        if a.audio_copy:
            report['master_packet_signature'] = packet_signature(a.audio_copy)
        ref = decode(a.source.resolve(), a.start, a.duration)
        if len(ref) < (a.duration-.002)*SR:
            raise ValueError('The reference does not cover the requested cut')
    except (OSError, ValueError) as e:
        print(json.dumps(dict(report, passed=False, error=str(e)), ensure_ascii=False, indent=2))
        return 1
    seen = {}
    for path in a.outputs:
        row = {'file': str(path), 'passed': False}
        try:
            if not path.is_file():
                raise ValueError('Missing local output file')
            sha = hashlib.sha256()
            with path.open('rb') as f:
                for block in iter(lambda: f.read(1 << 20), b''):
                    sha.update(block)
            row['sha256'] = key = sha.hexdigest()
            if key in seen:
                row['duplicate_of'] = seen[key]
            else:
                seen[key] = str(path)
                row.update(verify(path.resolve(), ref, a))
                if a.audio_copy:
                    row['passed'] = False
                    row['packet_signature'] = packet_signature(path)
                    row['tests']['audio_copy'] = row['packet_signature'] == report['master_packet_signature']
                    row['passed'] = all(row['tests'].values())
        except (OSError, ValueError, IndexError, KeyError) as e:
            row['error'] = str(e)
        report['outputs'].append(row)
    report['passed'] = all(r['passed'] for r in report['outputs'])
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(not report['passed'])


if __name__ == '__main__':
    raise SystemExit(main())
