import ffmpeg


def audio_reomve(input_video, output_video, audio_file):

    in1 = ffmpeg.input(input_video)
    in2 = ffmpeg.input(audio_file, **{"stream_loop": "-1"})

    v1 = in1.video

    a2 = in2.audio

    (ffmpeg.output(v1, a2, output_video, vcodec="copy", acodec="aac", shortest=None).overwrite_output().run())


def process_clip(input_video):
    video_width, video_height = set_video_size("input.mp4")
    in1 = ffmpeg.input(input_video)
    ff = (
        in1.crop(x=0, y=0, width="in_w", height="trunc(in_h/2)*2")
        .filter("setdar", f"{video_width}/{video_height}")
        .filter("scale", video_width, video_height)
        .filter("gblur", sigma="15")
    )

    (
        ffmpeg.overlay(ff, in1, x="(W - w)/2", y="(H - h)/2")
        .output("output_video.mp4")
        .overwrite_output()
        .run()
    )


def set_video_size(input_video):
    probe = ffmpeg.probe(input_video)
    video_info = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")

    width, height = video_info["width"], video_info["height"]
    hfactor = height / width

    width, height = width, int(1.4 * width * hfactor)

    if (width % 2) != 0:
        width = width + 1

    if (height % 2) != 0:
        height = height + 1

    return width, height


process_clip("input.mp4")
