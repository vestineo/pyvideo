import bisect
import random

import av

# av.logging.set_level(av.logging.INFO)


def is_number_in_segments(number, segments):
    segments.sort()

    starts = [s[0] for s in segments]
    ends = [s[1] for s in segments]

    idx = bisect.bisect_right(starts, number) - 1

    if idx >= 0 and starts[idx] <= number <= ends[idx]:
        return True
    return False


def create_segments(duration, segs):
    diff = duration / (4 * segs)
    segments = [(i * diff, (i + 1) * diff) for i in range(4 * segs)]
    selected_segments = random.sample(segments, segs)
    return selected_segments, diff


segs = 4

input_container = av.open("__temp_video1.mp4")
input_stream = input_container.streams.video[0]

output_container = av.open("output_video.mp4", mode="w")
output_stream = output_container.add_stream("h264", rate=input_stream.average_rate)
output_stream.width = input_stream.width
output_stream.height = input_stream.height

# Brightness
duration = input_stream.duration
brightness_winds, _ = create_segments(duration, segs)

# Create a filter graph
graph = av.filter.Graph()

main_video = graph.add_buffer(template=input_stream)
overlay_filter = graph.add("eq", "brightness=0.1")
output = graph.add("buffersink")

main_video.link_to(overlay_filter, 0, 0)
overlay_filter.link_to(output)

for frame in input_container.decode(input_stream):
    print(frame.pts)
    if is_number_in_segments(frame.pts, brightness_winds):
        main_video.push(frame)
        filtered_frame = output.pull()
        for packet in output_stream.encode(filtered_frame):
            output_container.mux(packet)
    else:
        for packet in output_stream.encode(frame):
            output_container.mux(packet)

main_video.push(None)
for packet in output_stream.encode(None):
    output_container.mux(packet)

output_container.close()
