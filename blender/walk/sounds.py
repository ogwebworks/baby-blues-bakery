"""Makes the walk's sounds from scratch, so nothing needs a licence: shop bell, latch, hinge, door shutting,
morning street, shop room.   python sounds.py <out folder>   (needs numpy and ffmpeg)"""
import os, subprocess, sys, wave
import numpy as np

SR = 44100; out = sys.argv[1]; os.makedirs(out, exist_ok=True); rnd = np.random.default_rng(7)
T = lambda s: np.arange(int(s * SR)) / SR


def band(n, lo, hi, slope=0.0):
    f = np.fft.rfftfreq(n, 1 / SR); x = np.fft.rfft(rnd.normal(size=n)); g = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4) * np.maximum(f, 20) ** -slope
    y = np.fft.irfft(x * g, n); return y / np.abs(y).max()


def add(a, b, at, g=1.0): i = int(at * SR); n = min(len(b), len(a) - i); a[i:i + n] += b[:n] * g


def room(x, secs=.5, wet=.18):
    t = T(secs); L, R = (rnd.normal(size=len(t)) * np.exp(-t * 9) * (t > .008) for _ in range(2)); n = len(x) + len(t); X = np.fft.rfft(x, n)
    w = [np.fft.irfft(X * np.fft.rfft(h / np.sqrt((h ** 2).sum()), n), n) for h in (L, R)]; d = np.r_[x, np.zeros(len(t))]; return np.stack([d + wet * v for v in w], 1)


def strike(f0, vel, dur=2.2):
    """One knock of the clapper. Small brass bell: partials are not a neat series and each is a close
    pair that beats; harder knocks are brighter."""
    t = T(dur); y = np.zeros_like(t)
    for r, a, d in ((1, .55, 2.0), (1.51, .22, 2.6), (2.03, .9, 2.9), (2.74, .5, 4.2), (3.62, .42, 6.0), (4.55, .30, 8.5), (5.9, .22, 12), (7.4, .15, 17)):
        a *= vel ** (1 + r * .22); p = rnd.uniform(0, 6.28); y += a * np.exp(-t * d) * (np.sin(6.2832 * f0 * r * t + p) + .6 * np.sin(6.2832 * f0 * r * (1 + .0016 / r) * t))
    c = band(len(t), 3000, 12000) * np.exp(-t * 900) * .5 * vel; return (y * np.minimum(1, t / .0004) + c) * .25


def bell(hits):
    x = np.zeros(int(3.2 * SR))
    for at, v in hits: add(x, strike(1290 * (1 + rnd.uniform(-.0006, .0006)), v), at)
    return room(x, .6, .22)


def knock(freqs, d, noise, vel=1.0, dur=.35):
    t = T(dur); y = sum(a * np.sin(6.2832 * f * t + rnd.uniform(0, 6)) * np.exp(-t * d * (f / freqs[0][0]) ** .5) for f, a in freqs); return vel * (y + band(len(t), *noise) * np.exp(-t * d * 2.6) * .8)


def hinge(dur, f, g):
    """Dry hinge: stick-slip ticks that speed up and slow down, ringing through the door"""
    x = np.zeros(int((dur + .3) * SR)); at = .02
    while at < dur:
        p = at / dur; rate = 38 + 85 * np.sin(p * 3.14) ** 1.4; add(x, knock([(f * (1 + .25 * p), .5), (f * 2.3, .35), (f * 4.1, .2)], 130, (900, 5000), rnd.uniform(.2, 1) * np.sin(p * 3.14) ** .6, .05), at); at += rnd.uniform(.7, 1.3) / rate
    return x * g


def save(name, x, peak=.8, kbps=112):
    x = np.asarray(x); x = x / np.abs(x).max() * peak; w = os.path.join(out, name + ".wav")
    with wave.open(w, "wb") as f: f.setnchannels(x.shape[1] if x.ndim > 1 else 1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", w, "-b:a", f"{kbps}k", os.path.join(out, name + ".mp3")], check=True); os.remove(w)


save("bell_open", bell([(0, 1), (.135, .55), (.30, .72), (.455, .38), (.63, .42), (.80, .24), (1.0, .2), (1.24, .12)]), .62)
save("bell_close", bell([(0, .62), (.15, .4), (.33, .3), (.52, .17), (.76, .1)]), .5)
x = np.zeros(int(1.9 * SR)); add(x, knock([(1900, .5), (3300, .4), (5200, .3)], 150, (1500, 9000), .55), .0); add(x, knock([(760, .5), (1450, .4), (2600, .3)], 100, (600, 6000), .8), .085); add(x, hinge(1.25, 330, .16), .22); add(x, band(int(1.2 * SR), 120, 900, .4) * np.sin(np.linspace(0, 3.14, int(1.2 * SR))) ** 2, .2, .10); save("door_open", room(x, .4, .15), .55)
x = np.zeros(int(1.9 * SR)); add(x, hinge(.62, 300, .10), 0); add(x, knock([(82, 1), (137, .7), (221, .4), (390, .2)], 17, (60, 900), 1.0, .5), .70); add(x, knock([(980, .4), (2100, .4), (3900, .25)], 110, (900, 8000), .5), .725); add(x, knock([(2300, .3), (4100, .3)], 160, (2000, 9000), .3), .775); t = T(.4); add(x, band(len(t), 500, 3500) * np.exp(-t * 11) * (.5 + .5 * np.sign(np.sin(6.28 * 31 * t))) * .16, .73); save("door_close", room(x, .5, .22), .58)
n = int(12 * SR); fade = lambda y, k=int(1.5 * SR): np.concatenate([y[:k] * np.linspace(0, 1, k)[:, None] ** .5 + y[-k:] * np.linspace(1, 0, k)[:, None] ** .5, y[k:-k]])  # loops with no seam
y = np.stack([band(n, 60, 700, .8) * .5 + band(n, 1500, 6000, .3) * .035 for _ in "LR"], 1)
for _ in range(17):  # songbirds, off to either side
    at, f, pan, g = rnd.uniform(.2, 10.6), rnd.uniform(3000, 5200), rnd.uniform(.15, .85), rnd.uniform(.02, .085)
    for k in range(rnd.integers(2, 7)): d = rnd.uniform(.05, .11); t = T(d); c = np.sin(6.2832 * (f * t + rnd.uniform(-1, 1) * 9000 * t * t + 60 * np.sin(t * 160) / 160)) * np.sin(np.pi * t / d) ** 1.5; [add(y[:, ch], c, at + k * rnd.uniform(.10, .15), g * p) for ch, p in ((0, 1 - pan), (1, pan))]
save("street", fade(y), .32, 80)
y = np.stack([band(n, 50, 350, 1.0) * .5 + band(n, 300, 2500, .7) * .06 for _ in "LR"], 1); t = np.arange(n) / SR
for f, g in ((60, .05), (120, .09), (180, .03), (240, .03)): y += (g * np.sin(6.2832 * f * t) * (1 + .1 * np.sin(6.2832 * t / 6)))[:, None]
save("shop", fade(y), .22, 80)
x = np.zeros(int(.4 * SR)); add(x, knock([(120, .8), (260, .4)], 38, (120, 1800), 1), 0); add(x, knock([(420, .2)], 60, (800, 5000), .25), .035); save("step", room(x, .3, .12), .4)
print({f: os.path.getsize(os.path.join(out, f)) for f in sorted(os.listdir(out))})
