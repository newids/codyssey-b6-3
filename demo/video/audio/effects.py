"""효과음 배치표. 시각은 scenes-*.js 의 동작 시각과 같은 식으로 적는다(T = 장면 시작)."""
import numpy as np

import synth

Cue = tuple[float, np.ndarray, float]  # 시각(초), 소리, 크기
F = 1 / 30  # moves.js 와 같은 단위
SCALE = (74, 76, 78, 81, 83, 86, 88)  # 음악과 어울리는 D장조 5음


def typing(start: float, count: int, step: float) -> list[Cue]:
    return [(start + k * step, synth.key(), 0.10) for k in range(count)]


def opening(t: float) -> list[Cue]:
    done = t + 3.0  # retype() 이 끝나는 시각
    return [
        *typing(t + 0.5, 7, 3 * F), *typing(t + 1.733, 7, 2 * F), *typing(t + 2.2, 12, 2 * F),
        (t + 0.3, synth.pop(81), 0.10), (t + 0.5, synth.pop(86), 0.10), (done - 0.5, synth.pop(83), 0.10),
        (done + 0.5, synth.whoosh(1.0), 0.13), (done + 1.82, synth.thud(), 0.22), (done + 1.87, synth.chime(), 0.10),
    ]


def states(t: float) -> list[Cue]:
    return [(t + 0.95, synth.whoosh(0.7), 0.13), (t + 2.3, synth.pop(81), 0.12), (t + 2.36, synth.pop(86), 0.10),
            (t + 2.63, synth.melody((74, 78, 81, 86), gap=0.07), 0.08)]


def packages(t: float) -> list[Cue]:
    landings = [t + 1.5 + k * 12 * F + 22 * F * 0.8 for k in range(7)]
    return [*typing(t + 0.3, 30, 2.2 / 30), *((at, synth.tap(SCALE[k]), 0.12) for k, at in enumerate(landings)),
            (t + 4.8, synth.chime(), 0.10)]


def models(t: float) -> list[Cue]:
    lifts = [(t + at, synth.whoosh(0.5), 0.08) for at in (0.7, 1.75, 2.8)]
    lands = [(t + at + 32 * F, synth.thud(), 0.24) for at in (0.7, 1.75, 2.8)]
    links = [(t + at, synth.tap(SCALE[k]), 0.10) for k, at in enumerate((4.8, 5.3, 5.8, 6.3))]
    return [*lifts, *lands, *links, (t + 7.2, synth.pop(81), 0.10), (t + 7.4, synth.pop(86), 0.10),
            (t + 8.4, synth.tap(66), 0.14), (t + 9.0, synth.tap(62), 0.14), (t + 9.7, synth.chime(), 0.10)]


def gate(start: float) -> list[Cue]:
    t = start + 2.4
    sends = [(t + at, synth.whoosh(0.6, 700, 3200), 0.08) for at in (0.9, 3.5, 6.0, 7.0, 8.9, 9.9)]
    return [*typing(start + 0.3 + 8 * F, 20, 2 * F), (t + 0.05, synth.whoosh(0.7), 0.11), *sends,
            (t + 1.6, synth.deny(), 0.14), (t + 4.2, synth.deny(), 0.14),
            (t + 6.7, synth.tap(81), 0.12), (t + 9.6, synth.tap(81), 0.12), (t + 10.8, synth.chime(), 0.11)]


def layers(t: float) -> list[Cue]:
    stack = [(t + 0.7 + k * 0.38, synth.tap(SCALE[k]), 0.12) for k in range(5)]
    rules = [(t + 4.4 + k * 0.75, synth.pop(SCALE[k] + 12), 0.10) for k in range(4)]
    return [*stack, *rules, (t + 7.3, synth.pop(81), 0.10), (t + 8.1, synth.chime(), 0.10)]


def screens(t: float) -> list[Cue]:
    return [(t + 1.7, synth.click(), 0.30), (t + 1.9, synth.whoosh(1.4, 250, 1600), 0.13), (t + 6.2, synth.whoosh(0.7), 0.09),
            (t + 8.6, synth.click(), 0.30), (t + 8.95, synth.chime(), 0.11)]


def errors(t: float) -> list[Cue]:
    cuts = [(t + at - 0.35, synth.whoosh(0.7, 300, 1800), 0.12) for at in (2.9, 5.2)]
    return [*cuts, *((t + at, synth.deny(), 0.10) for at in (0.5, 3.15, 5.45))]


def tests(t: float) -> list[Cue]:
    dots = [(t + 0.5 + n * 0.035, synth.pop(SCALE[n % 7] + 12 * (n // 26)), 0.035) for n in range(51)]
    return [*dots, (t + 2.6, synth.chime(), 0.13)]


def closing(t: float) -> list[Cue]:
    rolls = [(t + at - 0.1, synth.whoosh(0.45, 500, 2400), 0.09) for at in (0.9, 1.9, 2.9)]
    return [*rolls, *((t + 3.5 + k * 0.15, synth.pop(SCALE[k] + 7), 0.08) for k in range(4))]


def effects(starts: list[float], seconds: float) -> np.ndarray:
    track = np.zeros((int(seconds * synth.SR), 2))
    scenes = (opening, states, packages, models, gate, layers, screens, errors, tests, closing)
    if len(scenes) != len(starts):
        raise ValueError(f"장면 수가 다릅니다: timeline.js {len(starts)}개, effects.py {len(scenes)}개")
    pans = [(at - 0.4, synth.whoosh(0.8), 0.16) for at in starts[1:]]  # 카메라가 다음 장면으로 넘어갈 때
    cues = [*pans, *(cue for scene, at in zip(scenes, starts) for cue in scene(at))]
    for at, sound, gain in cues:
        synth.mix_at(track, sound, at, gain)
    return synth.reverb(track, seconds=0.9, amount=0.15)
