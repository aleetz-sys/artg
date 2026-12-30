# Motion Remix

Turn a folder of images into a **29.48-second motion sequence** with kinetic type, a glassy search bar, a stack of prints and a gradient outro. Python draws every frame. A small C++ renderer shades the studio, and FFmpeg exports a 1920 × 1080 MP4 at 25 fps.

[Watch the original edit on X](https://x.com/redkendl/status/2131810927817466221) · [Run in Colab](https://colab.research.google.com/github/MaksZeD/motion-remix/blob/main/remix.ipynb) · [Use this template](https://github.com/MaksZeD/motion-remix/generate) · [Download ZIP](https://github.com/MaksZeD/motion-remix/archive/refs/heads/main.zip)

![Six frames from the template showing the glass intro, studio, search UI, illustrated prints, collage and outro](preview.jpg)

## Make a version of your own

**In the browser** · Open the [Colab notebook](https://colab.research.google.com/github/MaksZeD/motion-remix/blob/main/remix.ipynb) and run the cells in order. Change the text, preview six frames and download your MP4. The default demo generates the prints and soundtrack from code. Uploading personal files is optional and sends them to your Colab runtime.

**On your computer** · Download and unzip the project or use the green **Use this template** button to create your own repository. Open a terminal in the project folder. Use Python 3.12, a C++14 compiler available as `c++`, and FFmpeg with libx264. These commands work in a macOS or Linux shell.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python film.py --preview 36 201 326 442 565 710
python film.py -o remix.mp4
```

The first run compiles the rasterizer. Check the half-size PNGs in `preview/` while you edit. The last command overwrites `remix.mp4`. After setup the local renderer runs offline.

## Change the scene

The default text uses the original outlines, including the individual typing frames and the expanding closing line. Edit one field at a time in [scene.json](scene.json). Replacement text uses a built-in font and follows the same timing cues. Restore the original wording to recover the precise outlines.

To check the motion, run `python film.py --preview 127 132 140 267 285 301 627 633 640 645 650 701`. These frames show the thumbnail changes, close-up typing, word entrances and final exit.

| What you want to change | Where to start |
| --- | --- |
| Titles, prompt, progress text and ending | Edit [scene.json](scene.json). Use short lines of ASCII text. The built-in font fits each line into its box. |
| Paper and ink | Set `paper` and `ink` to six-digit RGB hex colors. Change `seed` for a new set of prints and sound variations. |
| Photo cards | Create `media/` next to `film.py`. Add JPG, PNG or WebP images. Name them `01.jpg`, `02.jpg` and so on for predictable alphabetical order. |
| Framing | In `scene.json`, add `"1": [0.35, 0.5]` inside `focus` to place the first crop toward the left. Coordinates run from 0 to 1, measured from the top left. |
| Studio and search background | Add `overrides/studio.jpg` or `overrides/screen.jpg`. Each fills a 16 × 9 frame. A custom studio replaces the entire room shot, including its monitor. |
| Sound | Add one WAV, MP3, M4A, FLAC or AAC file to `media/`, pass `--audio path/to/track.wav`, or use `--mute`. Short tracks get silence at the end and long tracks are trimmed. |

There are 28 print slots and two closing images. The first eight prints also appear as tiny title inserts. Fewer than 30 files repeat in order. The first 30 are used if you add more. Git ignores `media/`, `overrides/` and local renders by default.

## Edit any frame

[film.py](film.py) routes each frame to a drawing function. To replace a shot, write a function that takes the absolute frame number and returns a 1080 × 1920 × 3 NumPy array of 8-bit BGR pixels. Put it in the `SCENES` list at the frame where it should start. Keep the existing frame ranges for functions that read per-frame data.

| Frames | Source | What it draws |
| --- | --- | --- |
| 0–159 | [opening.py](opening.py) | Refraction, pixel wipe, animated type and selection handles |
| 160–356 | [studio.py](studio.py) | Camera moves, dithered screen, typing and pointer |
| 357–441 | [progress.py](progress.py) | Status rows and dot grid |
| 442–609 | [editions.py](editions.py) and [posters.py](posters.py) | Cut times, crops, overlapping cards and generated artwork |
| 610–736 | [finale.py](finale.py) | Gradient wash, tagline and closing card |
| All | [sound.py](sound.py) | Synthesized bells, swells, keystrokes and clicks |

To override an outlined word, add its key to `labels` in [scene.json](scene.json). For instance, add `"create": "build"` for the large word beside the final stack. The six closing card lines are `copy0` through `copy5`, followed by `settings`. [shared.py](shared.py) handles type masks, perspective and blending. [mesh.py](mesh.py) and [facet.cpp](facet.cpp) build and draw the triangle meshes.

## Source and license

This is a remix of an Appara motion design study. The studio meshes, timing, masks, type outlines and color fields in [art/](art/) were reconstructed from a reference video. The version on X uses different photos and audio. Those files are excluded from this template.

The [MIT license](LICENSE) covers the code and documentation. It does not grant rights to the reference video, third-party branding or media. Use material you have permission to publish.
