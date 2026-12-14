#!/usr/bin/env python3
"""Generate the seven-second synthetic cue-sheet fixture using NumPy and FFmpeg."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='fresh MP4 path')
    out = parser.parse_args().output
    if out.exists() or out.suffix.lower() != '.mp4':
        parser.error('Provide a new MP4 filename.')
    sheet = Path(__file__).resolve().parent.parent / 'assets' / 'phrase.json'
    cue = json.loads(sheet.read_text(encoding='utf-8'))
    sr = 32000
    t = np.arange(round(sr * cue['duration'])) / sr
    signal = np.zeros_like(t)
    for start, stop, midi in cue['notes']:
        keep = (start <= t) & (t < stop)
        u = t[keep]
        # Last second only. Fixed depth and rate make a verifiable pitch path.
        cents = 36 * np.sin(2 * np.pi * 5 * np.maximum(0, u - 5.6))
        frequency = 440 * 2 ** ((midi - 69 + cents / 100) / 12)
        phase = 2 * np.pi * np.cumsum(frequency) / sr
        amplitude = np.minimum(1, np.minimum((u - start) / .018, (stop - u) / .055))
        signal[keep] = amplitude * (.42*np.sin(phase) + .13*np.sin(2*phase) + .08*np.sin(3*phase))

    # 1280 samples per video frame at 25 fps. Both tracks use the same clock.
    subprocess.run([
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-n',
        '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', 'pipe:0',
        '-filter_complex', '[0:a]volume=0.56,showwaves=s=1280x720:n=1:mode=p2p:colors=0xa7deeb,format=gbrp,dilation[v]',
        '-map', '[v]', '-map', '0:a', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '160k', str(out.resolve())
    ], input=signal.astype('<f4').tobytes(), check=True)


if __name__ == '__main__':
    main()
