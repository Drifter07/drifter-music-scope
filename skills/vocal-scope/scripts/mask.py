#!/usr/bin/env python3
"""Pixelate marked regions of an authorized 25 fps SDR master and retain its audio."""
import argparse
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import tempfile

from verify import packet_signature, run


def picture(path):
    data = json.loads(run('ffprobe', '-v', 'error', '-protocol_whitelist', 'file,pipe',
                          '-select_streams', 'v:0', '-show_frames', '-show_entries',
                          'stream=width,height,time_base,duration_ts,color_transfer:stream_side_data_list:'
                          'stream_tags=rotate:frame=pts,pkt_pts:format=format_name',
                          '-of', 'json', str(path.resolve())))
    if 'mp4' not in data['format']['format_name'].split(',') or not data.get('streams'):
        raise ValueError('Expected an MP4 with video.')
    v = data['streams'][0]
    if (float(v.get('tags', {}).get('rotate', 0)) or
            any(d.get('rotation') for d in v.get('side_data_list', [])) or
            v.get('color_transfer') in ('smpte2084', 'arib-std-b67')):
        raise ValueError('Use an unrotated SDR master.')
    size = [v['width'], v['height']]
    if any(n % 2 for n in size):
        raise ValueError('Both video dimensions must be even.')
    # Check decoded presentation order. An average of 25 fps can hide dropped frames.
    frames = data.get('frames', [])
    tick = Fraction(v['time_base']) * 25
    if (not frames or tick * v.get('duration_ts', -1) != len(frames) or
            any(tick * f.get('pts', f.get('pkt_pts', -1)) != i for i, f in enumerate(frames))):
        raise ValueError('Use a constant 25 fps master starting at video time zero.')
    return size, len(frames)


def filters(config, size, count):
    if (not isinstance(config, dict) or set(config) != {'size', 'masks'} or
            config['size'] != size or not isinstance(config['masks'], list) or not config['masks']):
        raise ValueError(f'Provide size {size} and a nonempty masks list.')
    graph = []
    base = '0:v:0'
    last = 0
    for i, row in enumerate(config['masks'], 1):
        if not isinstance(row, list) or len(row) != 6:
            raise ValueError(f'Mask {i} needs [start, end, x, y, width, height].')
        a, b, x, y, w, h = row
        if (not all(type(t) in (int, float) and math.isfinite(t) and
                    abs(25*t-round(25*t)) < 1e-7 for t in (a, b)) or
                not last <= round(25*a) < round(25*b) <= count):
            raise ValueError(f'Mask {i} needs ordered 25 fps boundaries inside the video.')
        last, stop = round(25*a), round(25*b)
        if (not all(type(n) is int and n % 2 == 0 for n in (x, y, w, h)) or
                not (0 <= x < x+w <= size[0] and 0 <= y < y+h <= size[1])):
            raise ValueError(f'Mask {i} needs even integer coordinates and a rectangle inside the video.')
        # Only the patch is downsampled. The base retains its full dimensions.
        graph += [f'[{base}]split[bg{i}][patch{i}]',
                  f'[patch{i}]crop={w}:{h}:{x}:{y},scale={max(1,w//16)}:{max(1,h//16)}:flags=area,'
                  f'scale={w}:{h}:flags=neighbor[p{i}]',
                  f"[bg{i}][p{i}]overlay={x}:{y}:enable='between(n,{last},{stop-1})'[out{i}]"]
        base = f'out{i}'
    return ';'.join(graph), f'[{base}]'


def mask(master, sheet, out):
    if not master.is_file() or master.suffix.lower() != '.mp4':
        raise ValueError('Supply a local MP4 master.')
    if out.suffix.lower() != '.mp4' or os.path.lexists(out):
        raise ValueError('Choose a fresh MP4 output path.')
    config = json.loads(sheet.read_text(encoding='utf-8'))
    size, count = picture(master)
    graph, video = filters(config, size, count)
    original = packet_signature(master)
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        tmp = Path(folder).resolve() / 'revision.mp4'
        run('ffmpeg', '-nostdin', '-v', 'error', '-n', '-xerror', '-protocol_whitelist', 'file,pipe',
            '-i', str(master.resolve()), '-filter_complex', graph, '-map', video, '-map', '0:a',
            '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', '-c:a', 'copy',
            '-movflags', '+faststart', str(tmp))
        if picture(tmp) != (size, count) or packet_signature(tmp) != original:
            raise ValueError('Video timing, dimensions or audio packets changed. Revision discarded.')
        os.link(tmp, out)  # Publish only a verified file and never replace a concurrent output.
    return {'frames': count, 'size': size, 'masks': len(config['masks']), 'audio_copy': True}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('approved', type=Path)
    p.add_argument('masks', type=Path, help='JSON size [W,H] and masks [[start_s,end_s,x,y,w,h], ...]. End exclusive.')
    p.add_argument('revised', type=Path)
    args = p.parse_args()
    try:
        print(json.dumps(mask(args.approved, args.masks, args.revised)))
    except (ValueError, OSError, KeyError, OverflowError) as exc:
        p.error(str(exc))


if __name__ == '__main__':
    main()
