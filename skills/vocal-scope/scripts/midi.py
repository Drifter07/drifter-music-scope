#!/usr/bin/env python3
"""Write reviewed MIDI centers and a monophonic pitch bend track. One tick per millisecond."""
import math, argparse
from struct import pack
from render import load
from pathlib import Path
PPQ=500
BEND_RANGE=4
def vlq(n):
    out = [n & 127]
    while n >= 128:
        n >>= 7
        out.insert(0, 128 | (n & 127))
    return bytes(out)



def export(c, dest):
    start, end = 0, c.b
    freq = {round(t*1000): hz for t, hz in zip(c.t,c.f)}
    track = bytearray()
    now = round(start * 1000)

    def emit(ms, *data):
        nonlocal now
        if ms < now:
            raise ValueError(f'Overlap at {ms} ms')
        track.extend(vlq(ms - now) + bytes(data))
        now = ms

    for tag, text in [(3, 'Vocal Scope'),
                      (1, f'120 BPM is a timebase only. Set pitch bend to +/-{BEND_RANGE} semitones.')]:
        emit(now, 0xff, tag, len(text), *text.encode('ascii'))
    emit(now, 0xff, 0x51, 3, 7, 161, 32)  # 500000 microseconds per quarter
    # RPN 0,0 sets the receiver bend sensitivity. Deselect after data entry.
    for cc, value in [(101, 0), (100, 0), (6, BEND_RANGE), (38, 0), (101, 127), (100, 127)]:
        emit(now, 0xb0, cc, value)

    notes = clipped = samples = 0
    for a, b, key in c.notes:
        on, off = round(a * 1000), round(b * 1000)
        # Keep the base note fixed throughout each vibrato. Send only new F0 values.
        previous = 8192
        for ms in range(on, off):
            hz = freq.get(ms, math.nan)
            if math.isfinite(hz) and hz > 0:
                delta = 69 + 12 * math.log2(hz / 440) - key
                bend = min(16383, max(0, round(8192 + 8192 * delta / BEND_RANGE)))
                samples += 1
                clipped += abs(delta) > BEND_RANGE
                if bend != previous:
                    emit(ms, 0xe0, bend & 127, bend >> 7)
                    previous = bend
            elif ms%5==0 and previous!=8192:
                emit(ms, 0xe0, 0, 64)
                previous=8192
            if ms == on:
                emit(on, 0x90, key, 80)  # neutral fixed velocity, no dynamics inferred
        emit(off, 0x80, key, 0)
        emit(off, 0xe0, 0, 64)
        notes += 1
    emit(round(end * 1000), 0xff, 0x2f, 0)
    header = pack('>4sIHHH4sI', b'MThd', 6, 0, 1, PPQ, b'MTrk', len(track))
    if not notes:
        raise ValueError('No reviewed MIDI notes')
    if clipped:
        raise ValueError(f'{clipped} frames outside the bend range. Review the pitch and notes first.')
    with dest.open('xb') as file:
        file.write(header + track)
    print(f'{notes} notes with {samples} pitch estimates')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ['source','csv','sheet','out']:ap.add_argument(key,type=Path)
    ap.add_argument('--lang',choices=['zh','en'],default='zh')
    args=ap.parse_args()
    export(load(args.source,args.csv,args.sheet,args.lang),args.out)
