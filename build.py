"""Render the Manim film, encode delivery assets, and inspect the output.

Default: native 4K/60 Manim render. Use --draft for a quick 720p/24 review.
Requires the packages in requirements.txt. No LaTeX installation is needed.
"""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent


def run(args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--from-video", type=Path, help="Only generate assets from an existing film")
    args = parser.parse_args()
    os.chdir(ROOT)
    os.environ["PYTHONUTF8"] = "1"
    (ROOT/"assets").mkdir(exist_ok=True)
    (ROOT/"renders").mkdir(exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    if args.from_video:
        video = args.from_video.resolve()
    else:
        width, height, fps = (1280,720,24) if args.draft else (3840,2160,60)
        name = "universe-draft" if args.draft else "universe-4k"
        run([sys.executable, "-m", "manim", "--renderer", "cairo",
             "--disable_caching", "--format", "mp4", "-r", f"{width},{height}",
             "--fps", str(fps), "--media_dir", "media", "-o", name,
             "universe.py", "Universe"])
        candidates = list((ROOT/"media"/"videos"/"universe").rglob(name+".mp4"))
        if len(candidates) != 1:
            raise RuntimeError(f"Expected one rendered movie, found {candidates}")
        video = ROOT/"renders"/(name+".mp4")
        shutil.copy2(candidates[0], video)
    # Lanczos resizing and palette quantization keep the preview modest in size.
    palette = ROOT/"media"/"preview-palette.png"
    palette.parent.mkdir(exist_ok=True)
    run([ffmpeg, "-y", "-loglevel", "error", "-i", video, "-vf",
         "fps=10,scale=800:-1:flags=lanczos,palettegen=stats_mode=diff",
         "-frames:v", "1", palette])
    run([ffmpeg, "-y", "-loglevel", "error", "-i", video, "-i", palette,
         "-lavfi", "fps=10,scale=800:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3",
         "-loop", "0", ROOT/"assets"/"preview.gif"])
    run([ffmpeg, "-y", "-loglevel", "error", "-ss", "19", "-i", video,
         "-frames:v", "1", "-vf", "scale=1920:-1:flags=lanczos",
         ROOT/"assets"/"thumbnail.png"])
    probe = shutil.which("ffprobe")
    if not probe:
        try:
            dist = importlib.metadata.distribution("ffmpeg-binaries")
            for entry in dist.files or []:
                if entry.name.lower() in ("ffprobe", "ffprobe.exe"):
                    probe = str(dist.locate_file(entry))
                    break
        except importlib.metadata.PackageNotFoundError:
            pass
    if probe:
        result = run([probe, "-v", "error", "-select_streams", "v:0",
                      "-show_entries", "stream=codec_name,width,height,r_frame_rate,duration",
                      "-of", "json", video], capture_output=True, text=True)
        print(result.stdout)
    else:
        import av
        with av.open(str(video)) as container:
            stream = container.streams.video[0]
            print(json.dumps({"codec": stream.codec_context.name, "width": stream.width,
                              "height": stream.height, "fps": str(stream.average_rate),
                              "duration_seconds": float(container.duration / 1_000_000)}, indent=2))
        print("ffprobe was not found. PyAV inspected the video stream.")
    print(f"Video: {video}")


if __name__ == "__main__":
    main()
