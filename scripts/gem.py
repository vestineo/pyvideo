import av
import av.datasets
import numpy as np
from av.filter.graph import Graph
import io

av.logging.set_level(av.logging.INFO)

input_ = av.open("funky.mp4")
in_stream = input_.streams.video[0]
in_duration = float(in_stream.duration)
in_stream.thread_type = "AUTO"

audio_stream = next((s for s in input_.streams if s.type == "audio"), None)

# asetrate=44100*0.9,aresample=44100


with av.open("funkyaudio.mp4", "w", format="mp4") as output:
    out_stream = output.add_stream("h264", rate=30)
    out_stream.width = in_stream.width
    out_stream.height = in_stream.height
    out_stream.pix_fmt = in_stream.pix_fmt
    out_stream.time_base = in_stream.time_base

    out_audio = output.add_stream("aac", rate=audio_stream.rate)


    # Setup filter graph
    graph = Graph()
    pitch = 0.8
    graph.link_nodes(
        graph.add_abuffer(template=audio_stream),
        graph.add("asetrate", f"{pitch*audio_stream.rate}"),
        graph.add("aresample", "44100"),
        graph.add("atempo", f"1/{pitch}"),
        graph.add("abuffersink"),
    )
    graph.configure()

    # Render audio
    for packet in input_.demux():

        if packet is None:
            continue

        if packet.stream.type == "audio":
            for frame in packet.decode():
                graph.push(frame)
                while True:
                    try:
                        output_frame = graph.pull()
                        for packet in out_audio.encode(output_frame):
                            output.mux(packet)
                    except av.BlockingIOError:
                        break
        elif packet.stream.type == "video":
            for frame in packet.decode():
                for packet in out_stream.encode(frame):
                    output.mux(packet)


    for packet in out_stream.encode(None):
        output.mux(packet)

    for packet in out_audio.encode(None):
        output.mux(packet)


input_.close()
