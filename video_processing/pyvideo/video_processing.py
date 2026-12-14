import av
import ffmpeg
from av.filter.graph import Graph
import filetype
from pyvideo.utils import add_filter, create_segments, create_speed_function, get_video_duration, is_number_in_segments

# av.logging.set_level(av.logging.INFO)


def overlay_videos(input_video: str, overlay_video: str, output_video: str, overlay_transparency: float) -> None:
    in1 = ffmpeg.input(input_video)
    in2 = ffmpeg.input(overlay_video)

    probe = ffmpeg.probe(input_video)
    video_info = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
    in_duration = float(video_info["duration"])
    width, height = video_info["width"], video_info["height"]

    if filetype.is_image(overlay_video):
        vfinal = in1.video.overlay(
            in2.video.filter("scale", f"{width}x{height}")
            .filter("format", "rgba")
            .filter("colorchannelmixer", aa=overlay_transparency)
        )
    else:
        overlay_duration = get_video_duration(overlay_video)

        if overlay_duration >= in_duration:
            vfinal = in1.video.overlay(
                in2.video.filter("trim", duration=f"{in_duration}ms")
                .filter("scale", f"{width}x{height}")
                .filter("format", "rgba")
                .filter("colorchannelmixer", aa=overlay_transparency),
            )
        else:
            in2 = ffmpeg.input(overlay_video, **{"stream_loop": "-1"})

            vfinal = in1.video.overlay(
                in2.video.filter("scale", f"{width}x{height}")
                .filter("format", "rgba")
                .filter("colorchannelmixer", aa=overlay_transparency),
                shortest=1,
            )

    (ffmpeg.output(vfinal, in1.audio, output_video, acodec="aac", map_metadata="-1").overwrite_output().run(quiet=True))


def process_video(
    input_video: str,
    output_video: str,
    speedramp: float,
    speedramp_stages: int,
    brightness: float,
    brightness_stages: int,
) -> None:
    input_container = av.open(input_video)
    in_stream = input_container.streams.video[0]
    in_stream.thread_type = "AUTO"
    duration = in_stream.duration

    output_container = av.open(output_video, "w")
    out_stream = output_container.add_stream("h264", rate=30)
    out_stream.width = in_stream.width
    out_stream.height = in_stream.height
    out_stream.pix_fmt = in_stream.pix_fmt
    out_stream.time_base = in_stream.time_base

    speed_func = create_speed_function(duration, end_speed=speedramp)
    speedramp_winds, speedramp_duration = create_segments(duration, speedramp_stages, 0.5)
    brightness_winds, _ = create_segments(duration, brightness_stages)

    brightness_graph = Graph()
    br_in_src = brightness_graph.add_buffer(template=in_stream)
    brightness_filter = brightness_graph.add("eq", f"brightness={brightness}")
    brightness_sink = brightness_graph.add("buffersink")
    brightness_graph.link_nodes(br_in_src, brightness_filter, brightness_sink)
    brightness_graph.configure()

    delay = 0
    delay_offset = 0

    for packet in input_container.demux(in_stream):
        if packet.dts is None:
            continue

        for frame in packet.decode():
            offset = is_number_in_segments(frame.pts, speedramp_winds)
            br_success = is_number_in_segments(frame.pts, brightness_winds)

            if offset:
                start_point = offset + delay_offset
                new_pts = start_point + (frame.pts - start_point) / speed_func(frame.pts - start_point)
                delay = new_pts - frame.pts
                frame.pts = new_pts
            else:
                delay_offset = delay
                frame.pts += delay

            if br_success:
                br_in_src.push(frame)
                while True:
                    try:
                        output_frame = brightness_graph.pull()
                        for pkt in out_stream.encode(output_frame):
                            output_container.mux(pkt)
                    except av.error.BlockingIOError:
                        break
            else:
                for pkt in out_stream.encode(frame):
                    output_container.mux(pkt)

    for packet in out_stream.encode(None):
        output_container.mux(packet)

    input_container.close()
    output_container.close()


def apply_constant_frame_rate(input_video: str, output_video: str, zoomlevel: float = 0.1) -> None:
    input_container = av.open(input_video)
    video_stream = input_container.streams.video[0]

    video_stream.thread_type = "AUTO"

    output_container = av.open(output_video, "w")
    out_video_stream = output_container.add_stream("h264", rate=video_stream.average_rate)
    out_video_stream.width = video_stream.width
    out_video_stream.height = video_stream.height
    out_video_stream.pix_fmt = video_stream.pix_fmt
    out_video_stream.time_base = video_stream.time_base

    graph = Graph()
    in_src = graph.add_buffer(template=video_stream)
    crop = add_filter(
        graph,
        "crop",
        w=f"iw*{1 - 0.5*zoomlevel}",
        h=f"ih*{1 - 0.5*zoomlevel}",
        x=f"{0.5*zoomlevel}*iw",
        y=f"{0.5*zoomlevel}*ih",
    )
    scale = add_filter(graph, "scale", w=f"{video_stream.width}", h=f"{video_stream.height}")
    cfps = graph.add("fps", str(int(video_stream.average_rate)))
    sink = graph.add("buffersink")
    graph.link_nodes(in_src, crop, scale, cfps, sink)
    graph.configure()

    for packet in input_container.demux(video_stream):
        for frame in packet.decode():
            in_src.push(frame)
            while True:
                try:
                    output_frame = graph.pull()
                    for pkt in out_video_stream.encode(output_frame):
                        output_container.mux(pkt)
                except av.error.BlockingIOError:
                    break

    for packet in out_video_stream.encode(None):
        output_container.mux(packet)

    input_container.close()
    output_container.close()


def set_video_size(video_info, hfactor):
    width, height = video_info["width"], video_info["height"]

    width, height = width, int(height * hfactor)

    if (width % 2) != 0:
        width = width + 1

    if (height % 2) != 0:
        height = height + 1

    return width, height


def audio_modify(input_video, main_video, output_video, overlay_audio, interval, pitch, hfactor):
    in1 = ffmpeg.input(input_video)
    in2 = ffmpeg.input(overlay_audio)

    a1 = ffmpeg.input(main_video).audio
    a1 = a1.filter("asetrate", pitch * 44100).filter("aresample", 44100).filter("atempo", f"1/{pitch}")
    a2 = in2.audio

    probe = ffmpeg.probe(input_video)
    video_info = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
    video_duration = float(video_info["duration"])

    if hfactor > 1:
        video_width, video_height = set_video_size(video_info, hfactor)

        ff = (
            in1.crop(x=0, y=0, width="in_w", height="trunc(in_h/2)*2")
            .filter("setdar", f"{video_width}/{video_height}")
            .filter("scale", video_width, video_height)
            .filter("gblur", sigma="15")
        )

        vfinal = ffmpeg.overlay(ff, in1, x="(W - w)/2", y="(H - h)/2")
    else:
        vfinal = in1.video

    audio_streams = []
    interval = interval * 1000
    delay_ms = 0
    while delay_ms < video_duration * 1000:
        audio_streams.append(a2.filter("adelay", f"{delay_ms}|{delay_ms}"))
        delay_ms += interval
    afinal1 = ffmpeg.filter(audio_streams, "amix", inputs=len(audio_streams)).filter("volume", 0.3)
    afinal = ffmpeg.filter([a1, afinal1], "amix", inputs=2, duration="first")

    (
        ffmpeg.output(vfinal, afinal, output_video, acodec="aac", map_metadata="-1")
        .overwrite_output()
        .run(quiet=True)
        # .run()
    )


def audio_replace(input_video, output_video, audio_file, hfactor):
    in1 = ffmpeg.input(input_video)
    in2 = ffmpeg.input(audio_file, **{"stream_loop": "-1"})

    probe = ffmpeg.probe(input_video)
    video_info = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
    if hfactor > 1:
        video_width, video_height = set_video_size(video_info, hfactor)

        ff = (
            in1.crop(x=0, y=0, width="in_w", height="trunc(in_h/2)*2")
            .filter("setdar", f"{video_width}/{video_height}")
            .filter("scale", video_width, video_height)
            .filter("gblur", sigma="15")
        )

        vfinal = ffmpeg.overlay(ff, in1, x="(W - w)/2", y="(H - h)/2")
    else:
        vfinal = in1.video
    a2 = in2.audio

    (ffmpeg.output(vfinal, a2, output_video, acodec="aac", shortest=None).overwrite_output().run(quiet=True))
