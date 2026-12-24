"""배경 음악과 효과음을 만드는 작은 합성기. 외부 음원을 쓰지 않는다. 소리는 모두 (샘플 수, 2) 배열이다."""
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
BAR = 2.5  # 96 BPM 의 4박. 36마디가 정확히 90초다.
BEAT = BAR / 4
rng = np.random.default_rng(63)


def hz(midi: float) -> float:
    return 440 * 2 ** ((midi - 69) / 12)


def times(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * SR)) / SR


def pan(mono: np.ndarray, position: float = 0.0) -> np.ndarray:
    """position = -1(왼쪽) ~ 1(오른쪽)"""
    angle = (position + 1) * np.pi / 4
    return np.stack([mono * np.cos(angle), mono * np.sin(angle)], axis=1)


def filtered(x: np.ndarray, kind: str, cutoff: float | tuple[float, float]) -> np.ndarray:
    return sosfilt(butter(2, cutoff, kind, fs=SR, output="sos"), x, axis=0)


def mix_at(track: np.ndarray, sound: np.ndarray, at: float, gain: float = 1.0) -> None:
    """track 의 at 초 자리에 sound 를 더한다. 이 모듈에서 유일하게 배열을 제자리에서 고친다(90초 버퍼 복사를 피한다)."""
    start = max(0, int(at * SR))
    part = sound[: max(0, len(track) - start)]
    track[start:start + len(part)] += gain * part


def reverb(x: np.ndarray, seconds: float = 1.8, amount: float = 0.25) -> np.ndarray:
    t = times(seconds)
    tail = filtered(rng.standard_normal((len(t), 2)) * np.exp(-5 * t / seconds)[:, None], "lowpass", 5000)
    tail = tail / np.sqrt((tail ** 2).sum(axis=0))
    return x + amount * fftconvolve(x, tail, axes=0)[: len(x)]


# ── 악기 ──────────────────────────────────────────────

def mallet(midi: int, seconds: float = 1.2, bright: float = 1.0) -> np.ndarray:
    t, f = times(seconds), hz(midi)
    body = np.sin(2 * np.pi * f * t) * np.exp(-4.5 * t)
    knock = 0.35 * bright * np.sin(2 * np.pi * 4 * f * t) * np.exp(-22 * t)
    return (body + knock) * np.minimum(1, t / 0.003)


def pad(midis: tuple[int, ...], seconds: float) -> np.ndarray:
    t = times(seconds)
    envelope = np.minimum(1, t / 0.9) * np.minimum(1, (seconds - t) / 0.9)
    out = np.zeros((len(t), 2))
    for k, midi in enumerate(midis):
        for detune, side in ((-0.05, -0.7), (0.05, 0.7)):
            phase = 2 * np.pi * hz(midi + detune) * t + k
            out += pan(np.sin(phase) + 0.3 * np.sin(2 * phase) + 0.1 * np.sin(3 * phase), side)
    return out * envelope[:, None] / len(midis)


def bass(midi: int, seconds: float) -> np.ndarray:
    t = times(seconds)
    phase = 2 * np.pi * hz(midi) * t
    return (np.sin(phase) + 0.25 * np.sin(2 * phase)) * np.minimum(1, t / 0.01) * np.exp(-1.6 * t) * np.minimum(1, (seconds - t) / 0.05)


def kick() -> np.ndarray:
    t = times(0.3)
    return np.sin(2 * np.pi * (48 * t + 5 * (1 - np.exp(-30 * t)))) * np.exp(-14 * t)


def shaker() -> np.ndarray:
    t = times(0.08)
    return filtered(rng.standard_normal(len(t)), "highpass", 6000) * np.exp(-55 * t) * np.minimum(1, t / 0.008)


# ── 배경 음악 ──────────────────────────────────────────

CHORDS = [  # (베이스, 화음). D장조: Dmaj9 - Bm7 - Gmaj9 - A6
    (38, (62, 66, 69, 73, 76)), (35, (62, 66, 69, 71, 74)), (31, (62, 66, 67, 71, 74)), (33, (61, 64, 66, 69, 73)),
]
ARPEGGIO = (0, 2, 4, 1, 3, 2, 4, 3)


def music(seconds: float) -> np.ndarray:
    """잔잔히 시작해 만드는 과정에서 리듬이 붙고, 검증(28마디)에서 가장 넓어졌다가 으뜸화음으로 맺는다."""
    track = np.zeros((int(seconds * SR), 2))
    bars = round(seconds / BAR)
    last = bars - 1
    for n in range(bars):
        at = n * BAR
        root, notes = CHORDS[0] if n >= last else CHORDS[n % 4]
        is_wide = 28 <= n < last
        mix_at(track, pad(notes[:4], min(BAR + 0.9, seconds - at)), at, 0.16)
        if n == last:
            for k, note in enumerate(notes):
                mix_at(track, pan(mallet(note + 12, 2.2), -0.4 + 0.2 * k), at + 0.07 * k, 0.13)
            mix_at(track, pan(bass(root, seconds - at)), at, 0.3)
            break
        for k, degree in enumerate(ARPEGGIO):
            if n < 2 and k % 2:
                continue
            accent = 1.0 if k % 4 == 0 else 0.7
            mix_at(track, pan(mallet(notes[degree] + 12, bright=0.6), 0.45 * (-1) ** k), at + k * BEAT / 2, 0.085 * accent)
        if is_wide:
            mix_at(track, pan(mallet(notes[4] + 24), 0.2), at, 0.05)
        if n >= 3:
            mix_at(track, pan(bass(root, 2 * BEAT)), at, 0.26)
            mix_at(track, pan(bass(root, 1.5 * BEAT)), at + 2.5 * BEAT, 0.18)
        if n >= 5:
            for beat in (0, 2) if not is_wide else (0, 1, 2, 3):
                mix_at(track, pan(kick()), at + beat * BEAT, 0.2)
            for k in range(8):
                mix_at(track, pan(shaker(), 0.3), at + k * BEAT / 2, 0.035 if k % 2 else 0.018)
    return reverb(filtered(track, "highpass", 35), amount=0.3)


# ── 효과음 ────────────────────────────────────────────

def whoosh(seconds: float = 0.8, low: float = 400, high: float = 2600) -> np.ndarray:
    """가운데에서 가장 크고, 왼쪽에서 오른쪽으로 지나간다."""
    t = times(seconds)
    p = t / seconds
    noise = rng.standard_normal(len(t))
    swell = np.sin(np.pi * p) ** 2
    air = filtered(noise, "bandpass", (low, high)) * (1 - 0.5 * p) + 0.6 * filtered(noise, "bandpass", (high, 2.5 * high)) * p
    angle = p * np.pi / 2
    return np.stack([air * np.cos(angle), air * np.sin(angle)], axis=1) * swell[:, None]


def key() -> np.ndarray:
    t = times(0.05)
    click = filtered(rng.standard_normal(len(t)), "bandpass", (1800, 5200)) * np.exp(-130 * t)
    return pan(click + 0.3 * np.sin(2 * np.pi * rng.uniform(170, 210) * t) * np.exp(-90 * t), rng.uniform(-0.2, 0.2))


def pop(midi: int = 86) -> np.ndarray:
    t = times(0.16)
    f = hz(midi)
    return pan(np.sin(2 * np.pi * (f * t - 0.25 * f * 0.03 * (1 - np.exp(-t / 0.03)))) * np.exp(-30 * t) * np.minimum(1, t / 0.002))


def tap(midi: int = 74) -> np.ndarray:
    return pan(mallet(midi, 0.5))


def thud() -> np.ndarray:
    t = times(0.25)
    return pan(np.sin(2 * np.pi * (85 * t + 1.2 * (1 - np.exp(-40 * t)))) * np.exp(-20 * t))


def click() -> np.ndarray:
    t = times(0.09)
    noise = filtered(rng.standard_normal(len(t)), "bandpass", (1500, 6000))
    return pan(noise * (np.exp(-220 * t) + 0.6 * np.exp(-220 * np.abs(t - 0.055)) * (t > 0.05)))


def melody(midis: tuple[int, ...], gap: float = 0.09, seconds: float = 0.9) -> np.ndarray:
    out = np.zeros((int((seconds + gap * len(midis)) * SR), 2))
    for k, midi in enumerate(midis):
        mix_at(out, pan(mallet(midi, seconds), 0.15 * (-1) ** k), k * gap)
    return out


def chime() -> np.ndarray:
    return melody((81, 86, 90))  # 라-레-파#: 성공


def deny() -> np.ndarray:
    return melody((62, 59), gap=0.13, seconds=0.45)  # 레-시: 거절
