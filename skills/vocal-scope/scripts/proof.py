#!/usr/bin/env python3
"""Compare every decoded frame of a Vocal Scope film with its source and cue sheet."""
import argparse
import json
from pathlib import Path
import subprocess

import cv2
import numpy as np

from render import FPS, Film, frames, load


def difference(expected, actual):
    # Downsampling suppresses codec noise. A nearly flat field needs an absolute test.
    x, y = expected.astype(np.float32), actual.astype(np.float32)
    error = float(np.abs(x - y).mean())
    x -= x.mean()
    y -= y.mean()
    sx, sy = float(x.std()), float(y.std())
    corr = float((x*y).mean())/(sx*sy) if min(sx, sy) > 2 else None
    passed = error <= 4 and (corr >= .97 if corr is not None else max(sx, sy) <= 4)
    return error, corr, passed


def thumbnail(image):
    h, w = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    return cv2.resize(gray, (w//4, h//4), interpolation=cv2.INTER_AREA)


def proof(c, square, output):
    film = Film(c, square)
    shape = film.base.shape
    size = int(np.prod(shape))
    n = round(c.b * FPS)
    if not output.is_file():
        raise ValueError('Expected a local film')
    source = ['-protocol_whitelist', 'file,pipe', '-i', str(output.resolve())]
    dims = subprocess.check_output(['ffprobe', '-v', 'error', *source, '-select_streams', 'v:0',
                                    '-show_entries', 'stream=width,height', '-of', 'csv=p=0'], text=True)
    if dims.strip() != f'{shape[1]},{shape[0]}':
        raise ValueError('Output dimensions differ from the chosen layout')
    read = ['ffmpeg', '-v', 'error', '-nostdin', '-xerror', *source, '-map', '0:v:0', '-an',
            '-vsync', '0', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1']
    u, v = film.u//4, film.v//4
    regions = {'stage': np.s_[:v, :u], 'analysis': np.s_[:v, u:], 'score': np.s_[v:, :]}
    summary = {name: {'max_error': 0., 'min_corr': None, 'failed_frames': 0,
                      'first_failure_s': None} for name in regions}
    count = 0
    with subprocess.Popen(read, stdout=subprocess.PIPE) as movie:
        try:
            for expected in frames(c, film):
                raw = movie.stdout.read(size)
                if len(raw) != size:
                    raise ValueError(f'Incomplete movie at frame {count}')
                a = thumbnail(expected)
                b = thumbnail(np.frombuffer(raw, np.uint8).reshape(shape))
                for name, region in regions.items():
                    error, corr, passed = difference(a[region], b[region])
                    result = summary[name]
                    result['max_error'] = max(error, result['max_error'])
                    if corr is not None:
                        result['min_corr'] = corr if result['min_corr'] is None else min(corr, result['min_corr'])
                    if not passed:
                        if result['first_failure_s'] is None:
                            result['first_failure_s'] = count/FPS
                        result['failed_frames'] += 1
                count += 1
            if count != n or movie.stdout.read(1):
                raise ValueError('Unexpected frame count')
            if movie.wait():
                raise ValueError('Could not decode the complete movie')
        finally:
            if movie.poll() is None:
                movie.kill()
    return {'passed': all(r['failed_frames'] == 0 for r in summary.values()),
            'frames': count, 'regions': summary}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for label in ('source', 'csv', 'sheet', 'movie'):
        p.add_argument(label, type=Path)
    p.add_argument('--lang', choices=['zh', 'en'], required=True)
    p.add_argument('--shape', choices=['wide', 'square'], default='wide')
    a = p.parse_args()
    cv2.setNumThreads(1)
    try:
        c = load(a.source, a.csv, a.sheet, a.lang)
        result = proof(c, a.shape == 'square', a.movie)
    except (ValueError, OSError, KeyError, IndexError, subprocess.SubprocessError, cv2.error) as exc:
        result = {'passed': False, 'error': str(exc)}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(not result['passed'])


if __name__ == '__main__':
    raise SystemExit(main())
