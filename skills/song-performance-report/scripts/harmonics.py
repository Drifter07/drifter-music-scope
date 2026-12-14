"""Local harmonic candidate detector shared with Vocal Scope 1.2."""
import numpy as np
from scipy.fft import rfft
from scipy.signal import find_peaks

SR, N, FFT = 32000, 2048, 8192
HOP = SR // 200
WIN = np.hanning(N)
HARM = np.arange(1, 9)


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
