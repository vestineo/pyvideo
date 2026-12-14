from typing import cast
import av
import av.datasets
import numpy as np
from av.filter.graph import Graph
import random
from av.video.stream import VideoStream

# av.logging.set_level(av.logging.INFO)


def add_filter(graph, name, **kwargs):
    key_value_pairs = ":".join(f"{key}={value}" for key, value in kwargs.items())
    return graph.add(name, key_value_pairs)


# TODO catmull interpolation, accel
def create_speed_function(duration, start_speed=1.0, end_speed=5):

    def speed_at_time(t):
        if t < 0.5 * duration:
            return np.interp(t, [0, 0.5 * duration], [start_speed, end_speed])
        else:
            return np.interp(t, [0.5 * duration, duration], [end_speed, start_speed])

    return speed_at_time


def create_segments(duration, segs, ratio=0.25):
    diff = ratio * duration / segs
    segments = [(i * diff, (i + 1) * diff) for i in range(int(segs / ratio))]
    selected_segments = random.sample(segments, segs)
    return selected_segments, diff


def is_number_in_segments(number, segments):
    for segment in segments:
        start, end = segment
        if start <= number <= end:
            return segment[0]
    return None


input_file = "testsrc.mp4"
output_file = "remuxed_double.mp4"
segments = 4

## Initilise

input_video = av.open(input_file)
output_video = av.open(output_file, "w")

in_stream = input_video.streams.video[0]
in_stream.thread_type = "AUTO"
input_stream_duration = in_stream.duration

if input_stream_duration is None:
    print("Error: getting video duration")
    exit()

out_stream = cast(
    VideoStream, output_video.add_stream("h264", rate=in_stream.average_rate)
)
out_stream.width = in_stream.width
out_stream.height = in_stream.height
out_stream.pix_fmt = in_stream.pix_fmt
out_stream.time_base = in_stream.time_base


## Random segments
speedramp_winds, speedramp_duration = create_segments(
    input_stream_duration, segments, 0.5
)
speed_func = create_speed_function(speedramp_duration)

## Graphs
graph = Graph()

in_src = graph.add_buffer(template=in_stream)
drawtext = graph.add("fps", str(int(in_stream.average_rate)))
sink = graph.add("buffersink")

graph.link_nodes(in_src, drawtext, sink)

graph.configure()

delay = 0
delay_offset = 0

for packet in input_video.demux(in_stream):
    if packet.dts is None:
        continue

    for frame in packet.decode():
        offset = is_number_in_segments(frame.pts, speedramp_winds)
        if offset:
            start_point = offset + delay_offset
            new_pts = start_point + (frame.pts - start_point) / speed_func(
                frame.pts - start_point
            )
            delay = new_pts - frame.pts
            frame.pts = new_pts
        else:
            delay_offset = delay
            frame.pts += delay
            pass

        times.append(frame.pts)

        for pkt in out_stream.encode(frame):
            output_video.mux(pkt)

        # graph.push(frame)
        # while True:
        #     try:
        #         output_frame = graph.pull()
        #         for pkt in out_stream.encode(output_frame):
        #             output_video.mux(pkt)
        #     except av.error.BlockingIOError as e:
        #         break

for packet in out_stream.encode(None):
    output_video.mux(packet)

input_video.close()
output_video.close()
