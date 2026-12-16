"""Optional sensitivity analysis on short, reviewed, same-note windows.

This is a conditional estimate near a nominated tone, not a general F0 tracker.
The scene, sound-source attribution and choice of reference still require listening.
"""
from pathlib import Path
import subprocess as sp

import numpy as np
from scipy.fft import rfft
from scipy.signal import find_peaks

from study import ensure, finite, digest, grid

RATE = 32000


def partials(x, target):
    """Local peak families within a semitone of an independently noted pitch."""
    mag = abs(rfft(x*np.hanning(len(x)), 8192))
    if mag.max() <= 1e-8:
        return None
    idx = find_peaks(mag, height=.025*mag.max(), distance=5)[0]
    if len(idx) < 3:
        return None
    a, b, c = np.log(mag[[idx-1, idx, idx+1]]+1e-8)
    freq = (idx + .5*(a-c)/(a-2*b+c))*RATE/8192
    amp = mag[idx]
    order = np.arange(1, 7)
    near = abs(1200*np.log2(freq[:, None]/(target*order))) < 100
    hits = (amp[:, None]*near).argmax(axis=0)
    valid = near.any(axis=0) & (amp[hits] > .052*amp.max())
    if valid.sum() < 3:
        return None
    estimates = freq[hits]/order
    valid &= abs(1200*np.log2(estimates/np.median(estimates[valid]))) < 26
    if valid.sum() < 3 or not valid[1:3].all():
        return None
    fundamental = round(float(np.median(estimates[valid])), 2)
    ok = abs(1200*np.log2(freq[:, None]/(fundamental*order[:4]))) < 26
    power = ((amp[:, None]*ok).max(axis=0))**2
    if not power.sum() or not power[2]:
        return None
    return fundamental, 100*power[2]/power.sum()


def inspect(audio, a, b, ref, window_ms):
    half = RATE*window_ms//2000
    ticks = grid(a,b,100)
    values = []
    for k in ticks:
        mid = k*(RATE//100)
        if mid < half or mid+half > len(audio):
            continue
        hit = partials(audio[mid-half:mid+half], ref)
        if hit:
            values.append(hit)
    record = dict(window=window_ms, valid=len(values), total=len(ticks))
    if len(values) >= max(20, .75*len(ticks)):
        hz, h3 = np.array(values).T
        width = np.ptp(np.percentile(1200*np.log2(hz/440), [5,95]))
        record.update(width=round(float(width),1), h3=round(float(np.median(h3)),2))
    return record


def crosscheck(report, source, info):
    requested = [q for q in report['comparisons'] if 'probe_hz' in q]
    if not requested:
        return
    ensure(source and digest(source)==info['id'], 'Use --check-source with the matching original.')
    ensure(len(requested) <= 2, 'Select one or two related comparisons to check.')
    # Keep only a mono 32 kHz working copy in memory. Read the original, not the preview.
    pcm = sp.check_output(['ffmpeg','-nostdin','-v','error','-protocol_whitelist','file',
                           '-i',str(Path(source).resolve()),'-map','0:a:0','-vn','-ar',str(RATE),
                           '-ac','1','-f','f32le','-'])
    audio = np.frombuffer(pcm,dtype='<f4')
    ensure(abs(len(audio)/RATE-info['duration']) < .002, 'Unexpected source clock.')
    cases = {}
    for q in requested:
        target = q['probe_hz']
        ensure(q['mode']=='pitch' and finite(target) and 70<=target<=1000,
               'Use a pitch comparison with a checked reference in 70–1000 Hz.')
        for item in q['items']:
            a,b = item['focus']
            ensure(.25-1e-7<=b-a<=4 and
                   abs(1200*np.log2(item['metrics']['hz']/target))<=50,
                   'Use a short steady note with both centres near the same reference.')
            key = (a,b,target)
            if key not in cases:
                cases[key] = dict(label=item['label'], focus=[a,b],ref=target,
                                  trials=[inspect(audio,a,b,target,n) for n in (48,64,80)])
    report['study']['checks'] = list(cases.values())

def band_power(report, source, info):
    """Optional mix descriptor. Ratio of time-averaged linear peak powers."""
    for q in report['comparisons']:
        q.pop('bands', None)
    selected = [q for q in report['comparisons'] if q.get('harmonics8')]
    if not selected:
        return
    ensure(source and digest(source)==info['id'], 'Use --check-source with the matching original.')
    audio = np.frombuffer(sp.check_output(['ffmpeg','-nostdin','-v','error','-protocol_whitelist','file',
                    '-i',str(Path(source).resolve()),'-map','0:a:0','-vn','-ac','1','-ar','16000',
                    '-f','f32le','-']),dtype='<f4')
    ensure(abs(len(audio)/16000-info['duration'])<.002, 'Unexpected source clock.')
    step=report['pitch_step']
    for q in selected:
        ensure(q['mode']=='pitch' and abs(q['items'][0]['metrics']['hz']/q['items'][1]['metrics']['hz']-1)<.035,
               'Use two reviewed sounds near the same note.')
        ensure(abs(q['items'][0]['metrics']['ms']-q['items'][1]['metrics']['ms'])<=1,
               'Choose equally long harmonic comparison windows.')
        bands = []
        for item in q['items']:
            a,b=item['focus']
            ensure(.25-1e-7<=b-a<=4 and a>=.03 and b<=info['duration']-.03,
                   'Choose 250 ms to 4 s, away from the recording edges.')
            values=[]
            for k in grid(a,b,round(1/step)):
                midi=report['pitch_MIDI'][k]
                if midi is None:
                    continue
                hz=440*2**((midi-69)/12)
                ensure(90<=hz<=950, 'Check harmonic separation and Nyquist limit.')
                mid=round(k*step*16000)
                power=abs(rfft(audio[mid-480:mid+480]*np.hanning(960),4096))**2
                bins=np.rint(np.arange(1,9)*hz*4096/16000).astype(int)
                values.append([np.max(power[i-2:i+3]) for i in bins])
            p=np.mean(values,axis=0)
            ensure(p.sum()>1e-7, 'No reliable power near these harmonics.')
            bands.append(dict(pct=(p*100/p.sum()).round(3).tolist(),n=len(values),
                              upper=round(float(100*p[2:].sum()/p.sum()),2)))
        q['bands']=bands
