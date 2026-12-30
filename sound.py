"""Generate soft chimes, keystrokes and shutter clicks on the picture timeline."""

import wave

import numpy as np

RATE = 48000


def synthesize(path, cues, frames, fps, seed):
    rng = np.random.default_rng(seed)
    track = np.zeros((round(RATE * frames / fps), 2), np.float32)

    def put(frame, signal, pan=0.0):
        start = round(RATE * frame / fps)
        dest = track[start : start + len(signal)]
        dest += signal[: len(dest), None] * np.sqrt([1 - pan, 1 + pan])

    def bell(frame, note, volume=0.14, decay=0.55):
        t = np.arange(round(RATE * 6 * decay)) / RATE
        ph = t * 2 * np.pi * 440 * 2 ** ((note - 69) / 12)
        signal = np.sin(ph) + 0.26 * np.sin(2.003 * ph) + 0.15 * np.sin(3.01 * ph)
        signal *= (1 - np.exp(-t * 160)) * np.exp(-t / decay) * volume
        put(frame, signal, rng.uniform(-0.45, 0.45))
        put(frame + 4, signal * 0.20, 0.6)
        put(frame + 8, signal * 0.10, -0.6)

    def click(frame, volume):
        t = np.arange(round(RATE * 0.09)) / RATE
        pitch = rng.uniform(550, 940)
        noise = np.convolve(rng.normal(size=len(t)), np.ones(5) / 3, mode="same")
        key = 0.52 * np.sin(2 * np.pi * t * pitch) + noise * np.exp(-t * 94)
        put(frame, volume * key * np.exp(-t * 80), rng.uniform(-0.3, 0.3))

    def swell(frame):
        t = np.arange(RATE) / RATE
        air = np.convolve(rng.normal(size=RATE), np.hanning(55) / 5, mode="same")
        put(frame - 16, 0.065 * air * np.sin(np.pi * t) ** 3)

    for frame in [74, 160, 216, 250, 316, 357, 419, 442, 610, 702]:
        swell(frame)
    for frame, notes in [
        (10, [50, 57, 64]),
        (78, [54, 61, 69]),
        (117, [59, 66, 73]),
        (185, [43, 50, 59, 66]),
        (245, [50, 57, 64]),
        (328, [57, 69]),
        (359, [45, 64]),
        (440, [47, 54, 62]),
        (515, [43, 55, 62]),
        (585, [45, 52, 61]),
        (624, [50, 57, 64, 69]),
        (702, [62, 66, 73]),
    ]:
        for j, note in enumerate(notes):
            bell(frame + 3 * j, note, 0.125 if j else 0.17, 0.78)
    for frame in [
        255,
        257,
        260,
        261,
        264,
        267,
        270,
        275,
        280,
        283,
        285,
        290,
        292,
        294,
        296,
        300,
        303,
        307,
        309,
        311,
        313,
        315,
        317,
        319,
        322,
        325,
    ]:
        click(frame, 0.10)
    for frame, note in zip(
        [380, 388, 395, 405, 419, 424, 429, 434], [62, 66, 69, 76, 71, 73, 76, 78]
    ):
        bell(frame, note, 0.12, 0.18)
    for frame in [80, 105, 117, 140, 216, 327, *cues, 702, 715]:
        click(frame, 0.28)
        click(frame + 0.83, 0.09)
    fade = RATE // 3
    track[-fade:] *= np.linspace(1, 0, fade)[:, None]
    with wave.open(str(path), "wb") as file:
        file.setparams((2, 2, RATE, 0, "NONE", ""))
        file.writeframes(
            np.int16(np.tanh(track * 1.65) * 29500).astype("<i2").tobytes()
        )
