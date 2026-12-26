# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["supertonic==1.3.1", "numpy", "scipy"]
# ///
"""평가 답변 영상의 소리(evaluation.m4a)와 시간표(timeline.js)를 만든다. 필요: uv, ffmpeg

    uv run demo/evaluation/build_audio.py

음성, 악기, 마무리(음량 맞춤)는 demo/video/audio 의 것을 쓴다. 장면 길이는 말의 길이로 정하므로 대본(content.py)만 고치면
화면이 따라온다. 화면(scenes-*.js)은 각 문장이 시작하는 시각에 맞춰 움직인다."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "video" / "audio"))

import synth  # noqa: E402
from build_audio import SR, duck_gain, export, level, speak_all  # noqa: E402  (demo/video/audio/build_audio.py)
from content import scenes  # noqa: E402

OUT = HERE / "evaluation.m4a"
TIMELINE = HERE / "timeline.js"
FPS = 30
LEAD, GAP, TAIL = 0.8, 0.45, 1.3  # 첫 말까지, 말과 말 사이, 마지막 말 뒤(초)
READ_SPEED, MIN_CARD = 16, 4.2  # 질문을 1초에 읽는 글자 수, 질문 카드를 보여 주는 최소 시간
SHRINK = 1.0  # 질문 카드가 위로 줄어든 뒤 답이 시작될 때까지
CAPTION_SPEED = 13  # 자막을 1초에 읽는 글자 수
MUSIC = 0.42


def frame(t: float) -> float:
    return round(np.ceil(t * FPS) / FPS, 3)


def plan(items: list[dict]) -> tuple[list[dict], list[tuple[float, np.ndarray]]]:
    """장면마다 시작, 카드가 끝나는 시각, 문장 시각을 정한다. 시각은 모두 영상 처음부터의 초다."""
    texts = [text for s in items for text in ([s["ask"]] if s["ask"] else []) + [spoken for _, spoken in s["lines"]]]
    voices = dict(zip(texts, speak_all(texts)))
    planned, track, at = [], [], 0.0
    for s in items:
        t = at + LEAD
        card = 0.0
        if s["ask"]:
            voice = voices[s["ask"]]
            track.append((t, voice))
            card = frame(max(t + len(voice) / SR + 0.4, at + max(MIN_CARD, len(s["question"]) / READ_SPEED + LEAD)))
            t = card + SHRINK
        lines = []
        for caption, spoken in s["lines"]:
            t = frame(t)
            voice = voices[spoken]
            track.append((t, voice))
            lines.append({"at": t, "text": caption, "voice": spoken})
            t += max(len(voice) / SR, len(caption) / CAPTION_SPEED) + GAP
        end = frame(t - GAP + TAIL)
        planned.append({key: s[key] for key in ("id", "name", "group", "question", "note", "basis", "ask")} | {"at": at, "card": card, "end": end, "lines": lines})
        at = end
    return planned, track


def bed(seconds: float, planned: list[dict]) -> np.ndarray:
    """잔잔한 반주. 질문이 나오는 동안에는 화음만 남기고, 답이 시작되면 분산화음과 박자가 붙는다."""
    track = np.zeros((int(seconds * SR), 2))
    asking = [(s["at"], s["card"]) for s in planned if s["card"]]
    bars = int(np.ceil(seconds / synth.BAR))
    for n in range(bars):
        at = n * synth.BAR
        root, notes = synth.CHORDS[n % 4]
        synth.mix_at(track, synth.pad(notes[:4], synth.BAR + 0.9), at, 0.16)
        if any(start <= at + synth.BAR / 2 < end for start, end in asking):
            continue
        for k, degree in enumerate(synth.ARPEGGIO):
            if n % 8 < 4 and k % 2:
                continue  # 네 마디씩 성기고 촘촘하게 번갈아, 긴 영상에서 단조롭지 않게 한다
            synth.mix_at(track, synth.pan(synth.mallet(notes[degree] + 12, bright=0.6), 0.45 * (-1) ** k), at + k * synth.BEAT / 2, 0.075 if k % 4 == 0 else 0.05)
        synth.mix_at(track, synth.pan(synth.bass(root, 2 * synth.BEAT)), at, 0.22)
        synth.mix_at(track, synth.pan(synth.kick()), at, 0.13)
        synth.mix_at(track, synth.pan(synth.kick()), at + 2 * synth.BEAT, 0.1)
    return synth.reverb(synth.filtered(track, "highpass", 35), amount=0.3)


def effects(seconds: float, planned: list[dict]) -> np.ndarray:
    """질문 카드가 들어오고 줄어드는 소리, 문장마다 그림이 나타나는 소리, 답이 끝나는 소리"""
    track = np.zeros((int(seconds * SR), 2))
    scale = (74, 78, 81, 86)
    for s in planned:
        if s["at"]:
            synth.mix_at(track, synth.whoosh(0.8), s["at"] - 0.4, 0.13)
        if s["card"]:
            synth.mix_at(track, synth.whoosh(0.6, 300, 1800), s["card"] - 0.05, 0.11)
            synth.mix_at(track, synth.thud(), s["card"] + 0.5, 0.16)
        for k, line in enumerate(s["lines"]):
            synth.mix_at(track, synth.tap(scale[k]), line["at"], 0.1)
        synth.mix_at(track, synth.chime(), s["end"] - TAIL + 0.1, 0.07)
    return synth.reverb(track, seconds=0.9, amount=0.15)


def write_timeline(planned: list[dict], seconds: float) -> None:
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    starts = [s["at"] for s in planned]
    rows = ",\n".join("  " + json.dumps(s, ensure_ascii=False) for s in planned)
    TIMELINE.write_text("/* build_audio.py 가 만든다. 직접 고치지 않는다. at, card(질문 카드가 줄어드는 때), end 는 영상 처음부터의 초. */\n"
                        f'"use strict";\nconst AUDIO_SHA256 = "{digest}";\nconst DURATION = {seconds};\nconst STARTS = {json.dumps(starts)};\nconst ITEMS = [\n{rows}\n];\n', encoding="utf-8")


def main() -> None:
    planned, voices = plan(scenes())
    seconds = planned[-1]["end"]
    voice = np.zeros((int(seconds * SR), 2))
    for at, wave in voices:
        synth.mix_at(voice, synth.pan(level(wave)), at, np.sqrt(2))
    voice = synth.reverb(voice, seconds=0.5, amount=0.05)
    t = np.arange(len(voice)) / SR
    fade = np.minimum(1, np.minimum(t / 0.3, (seconds - t) / 1.2))[:, None]
    gain = duck_gain(voice)
    export((voice + MUSIC * bed(seconds, planned) * gain + effects(seconds, planned) * (0.4 + 0.6 * gain)) * fade, seconds, OUT, "96k")
    write_timeline(planned, seconds)
    for s in planned:
        print(f"{s['at']:7.2f} ~ {s['end']:7.2f}  {s['id']:6} 카드 {max(0, s['card'] - s['at']):.1f}초, 답 {s['end'] - (s['card'] or s['at']):.1f}초")
    print(OUT, f"{seconds:.1f}초")


if __name__ == "__main__":
    main()
