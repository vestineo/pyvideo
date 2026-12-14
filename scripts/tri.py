import os
import subprocess

import av


input_video = "input.mp4"
overlay_video = "testsrc.mp4"
overlay_transparency = 0.3

inp = av.open(input_video)
vstream = inp.streams.video[0]

overlay = av.open(overlay_video)
overlay_vstream = overlay.streams.video[0]

inter_path = "night-sky.mp4"

Ffmpeg_command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]

if overlay.duration >= inp.duration:
    command = Ffmpeg_command + [
        "-i",
        overlay_video,
        "-i",
        input_video,
        "-filter_complex",
        f"[0:v]trim=duration={inp.duration*1e-3}ms[a];[a]scale={vstream.width}x{vstream.height}[b];[b]format=rgba,colorchannelmixer=aa={overlay_transparency}[c];[1][c]overlay",
        "-c:a",
        "copy",
        inter_path,
    ]
else:
    command = Ffmpeg_command + [
        "-stream_loop",
        "-1",
        "-i",
        overlay_video,
        "-i",
        input_video,
        "-filter_complex",
        f"[0:v]scale={vstream.width}x{vstream.height}[b];[b]format=rgba,colorchannelmixer=aa={overlay_transparency}[c];[1][c]overlay=shortest=1",
        "-c:a",
        "copy",
        inter_path,
    ]

subprocess.check_call(command)
