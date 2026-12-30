"""Render the sequence or a few individual frames."""

import subprocess
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from editions import cues, cut_at, insert
from finale import ending
from opening import opening
from progress import dots, progress
from scene import audio, config
from shared import cv, np, scale
from sound import synthesize
from studio import search, studio

FPS = 25
FRAMES = 737


@lru_cache(1)
def held(i):
    return insert(i)


# Start frame and drawing function. All functions receive the absolute frame.
SCENES = [
    (0, opening),
    (160, studio),
    (250, search),
    (357, progress),
    (419, dots),
    (442, lambda n: held(cut_at(n))),
    (610, ending),
]


def frame(n):
    if not 0 <= n < FRAMES:
        raise ValueError(f"Frame must be in 0..{FRAMES - 1}")
    draw = next(draw for start, draw in reversed(SCENES) if start <= n)
    return draw(n)


def encode(path, soundtrack):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "bgr24",
        "-s",
        "1920x1080",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
    ]
    if soundtrack:
        cmd.extend(
            [
                "-i",
                str(soundtrack),
                "-map",
                "0:v",
                "-map",
                "1:a:0",
                "-af",
                f"apad,atrim=duration={FRAMES / FPS}",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
            ]
        )
    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-threads",
            "8",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(path),
        ]
    )
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for n in range(FRAMES):
                if n % 50 == 0:
                    print(f"Frame {n}/{FRAMES}", flush=True)
                proc.stdin.write(np.ascontiguousarray(frame(n)))
        finally:
            proc.stdin.close()
        if proc.wait():
            raise SystemExit("Encoding failed")


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("remix.mp4"),
        help="Output MP4 (overwritten)",
    )
    ap.add_argument(
        "--check", type=Path, default=Path("preview"), help="Preview directory"
    )
    ap.add_argument(
        "--preview",
        nargs="+",
        type=int,
        help="Save these frame numbers as PNGs and stop",
    )
    audio_group = ap.add_mutually_exclusive_group()
    audio_group.add_argument(
        "--audio", type=Path, default=audio, help="Override media folder audio"
    )
    audio_group.add_argument(
        "--mute", action="store_true", help="Render without an audio stream"
    )
    args = ap.parse_args()
    cv.setNumThreads(3)
    if args.preview:
        args.check.mkdir(exist_ok=True, parents=True)
        for n in args.preview:
            path = args.check / f"{n:03}.png"
            if not cv.imwrite(str(path), scale(frame(n), 960, 540, cv.INTER_AREA)):
                raise SystemExit(f"Could not save {path}")
        return
    if args.output.suffix.lower() != ".mp4":
        ap.error("Choose an .mp4 output file")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory() as temp:
        track = None if args.mute else args.audio
        if not args.mute and track is None:
            track = Path(temp) / "score.wav"
            synthesize(track, cues, FRAMES, FPS, config["seed"])
        if track and (not track.is_file() or track.resolve() == args.output.resolve()):
            ap.error("Choose an existing audio file distinct from the output")
        encode(args.output, track)
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
