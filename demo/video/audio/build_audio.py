# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["supertonic==1.3.1", "numpy", "scipy"]
# ///
"""영상 소리(나레이션 + 배경 음악 + 효과음)를 guide-film.m4a 로 만든다. 필요: uv, ffmpeg

    uv run demo/video/audio/build_audio.py

대본은 script.py, 효과음 시각은 effects.py 에 있다. 처음에는 음성 모델(약 400MB)을 내려받는다.
한 번 만든 음성은 .cache/ 에 두고, 문장이 바뀐 것만 다시 만든다."""
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d

from effects import effects
from script import NARRATION
from synth import SR, filtered, mix_at, music, pan, reverb

HERE = Path(__file__).parent
CACHE = HERE / ".cache"
OUT = HERE / "guide-film.m4a"
TIMING = HERE / "timing.json"
VOICE, SPEED, STEPS = "F2", 1.05, 12
VOICE_RMS = 0.11
MUSIC = 0.6
DUCK = 0.4  # 말하는 동안 음악을 이만큼으로 줄인다
MIN_GAP = 0.15


def read_timeline() -> tuple[float, list[float]]:
    source = (HERE.parent / "timeline.js").read_text(encoding="utf-8")
    duration = re.search(r"const DURATION = ([\d.]+);", source)
    starts = re.search(r"const STARTS = (\[[^\]]+\]);", source)
    if not duration or not starts:
        raise ValueError("timeline.js 에서 DURATION, STARTS 를 찾지 못했습니다")
    return float(duration[1]), json.loads(starts[1])


def trim(voice: np.ndarray, threshold: float = 0.01) -> np.ndarray:
    loud = np.flatnonzero(np.abs(voice) > threshold)
    return voice[max(0, loud[0] - SR // 50): loud[-1] + SR // 12]


def speak_all(texts: list[str]) -> list[np.ndarray]:
    CACHE.mkdir(exist_ok=True)
    paths = [CACHE / (hashlib.sha256(f"{VOICE}|{SPEED}|{STEPS}|{text}".encode()).hexdigest()[:16] + ".npy") for text in texts]
    missing = [(text, path) for text, path in zip(texts, paths) if not path.exists()]
    if missing:
        from supertonic import TTS
        tts = TTS(auto_download=True)
        if tts.sample_rate != SR:
            raise ValueError(f"음성 표본율이 {SR} 이 아닙니다: {tts.sample_rate}")
        style = tts.get_voice_style(voice_name=VOICE)
        for text, path in missing:
            np.random.seed(7)
            wave, _ = tts.synthesize(text, voice_style=style, lang="ko", total_steps=STEPS, speed=SPEED)
            np.save(path, trim(np.asarray(wave, dtype=np.float32).squeeze()))
    return [np.load(path) for path in paths]


def level(voice: np.ndarray) -> np.ndarray:
    clean = filtered(voice, "highpass", 80)
    spoken = clean[np.abs(clean) > 0.02]
    return clean * VOICE_RMS / np.sqrt(np.mean(spoken ** 2))


def narrate(starts: list[float], seconds: float) -> tuple[np.ndarray, list[dict]]:
    """나레이션 트랙과 문장별 시각을 돌려준다. 문장이 겹치거나 장면을 넘어가면 멈춘다."""
    ends = [*starts[1:], seconds]
    voices = speak_all([text for *_, text in NARRATION])
    lines = [{"at": round(starts[scene] + at, 2), "end": round(starts[scene] + at + len(v) / SR, 2), "text": text}
             for (scene, at, text), v in zip(NARRATION, voices)]
    nexts = [line["at"] for line in lines[1:]] + [seconds]
    problems = [f"{line['at']}~{line['end']}초 (한계 {min(nxt - MIN_GAP, ends[scene]):.2f}초): {line['text']}"
                for line, nxt, (scene, *_) in zip(lines, nexts, NARRATION) if line["end"] > min(nxt - MIN_GAP, ends[scene])]
    for line in lines:
        print(f"{line['at']:6.2f} ~ {line['end']:6.2f}  {line['text']}")
    if problems:
        raise ValueError("나레이션이 자리보다 깁니다:\n" + "\n".join(problems))
    track = np.zeros((int(seconds * SR), 2))
    for line, voice in zip(lines, voices):
        mix_at(track, pan(level(voice)), line["at"], np.sqrt(2))
    return reverb(track, seconds=0.5, amount=0.05), lines


def duck_gain(voice: np.ndarray) -> np.ndarray:
    """말하기 조금 전부터 음악을 낮추고 말이 끝나면 천천히 되돌린다."""
    speaking = (np.abs(voice).max(axis=1) > 0.01).astype(np.float32)
    held = maximum_filter1d(speaking, int(0.5 * SR))
    return (1 - (1 - DUCK) * uniform_filter1d(held, int(0.35 * SR)))[:, None]


def export(mix: np.ndarray, seconds: float, out: Path = OUT, bitrate: str = "160k") -> None:
    """-16 LUFS 로 맞춰 AAC 로 저장한다."""
    with tempfile.TemporaryDirectory() as folder:
        raw = Path(folder) / "mix.wav"
        wavfile.write(raw, SR, mix.astype(np.float32))
        target = "loudnorm=I=-16:TP=-1.5:LRA=11"
        probe = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", f"{target}:print_format=json", "-f", "null", "-"],
                               capture_output=True, text=True, check=True).stderr
        m = json.loads(probe[probe.rindex("{"): probe.rindex("}") + 1])
        measured = (f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
                    f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"{target}:{measured}", "-ar", str(SR), "-t", str(seconds),
                        "-c:a", "aac", "-b:a", bitrate, "-movflags", "+faststart", out], check=True)


def main() -> None:
    seconds, starts = read_timeline()
    voice, lines = narrate(starts, seconds)
    t = np.arange(len(voice)) / SR
    fade = np.minimum(1, np.minimum(t / 0.3, (seconds - t) / 1.2))[:, None]
    gain = duck_gain(voice)
    mix = (voice + MUSIC * music(seconds) * gain + effects(starts, seconds) * (0.4 + 0.6 * gain)) * fade
    export(mix, seconds)
    TIMING.write_text(json.dumps({"duration": seconds, "starts": starts, "lines": lines}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
