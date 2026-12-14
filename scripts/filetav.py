import av
# av.logging.set_level(av.logging.INFO)

# Open the main video
input_container = av.open('input.mp4')
input_stream = input_container.streams.video[0]

# Open the overlay video
overlay_container = av.open('Cooker Informative Video.mp4')
overlay_stream = overlay_container.streams.video[0]

# Create output container
output_container = av.open('output_video.mp4', mode='w')
output_stream = output_container.add_stream('h264', rate=input_stream.average_rate)
output_stream.width = input_stream.width
output_stream.height = input_stream.height

# Create a filter graph
graph = av.filter.Graph()

# Add input pads
main_video = graph.add_buffer(template=input_stream)
overlay_video = graph.add_buffer(template=overlay_stream)

# Create overlay filter
overlay_filter = graph.add('overlay')

# Link the inputs to the overlay filter
main_video.link_to(overlay_filter, 0, 1)
overlay_video.link_to(overlay_filter, 0, 0)

# Add output pad
output = graph.add("buffersink")
overlay_filter.link_to(output)


while True:
    packet = next(input_container.demux(input_stream))
    overlay_packet = next(overlay_container.demux(overlay_stream))

    try:
        overlay_frames = overlay_packet.decode()
        for i, frame in enumerate(packet.decode()):
            try:
                overlay_frame = overlay_frames[i]
                main_video.push(frame)
                overlay_video.push(overlay_frame)
            except IndexError:
                break
    except av.EOFError as e:
        break

    while True:
        try:
            filtered_frame = output.pull()
            for packet in output_stream.encode(filtered_frame):
                output_container.mux(packet)
        except av.error.BlockingIOError as e:
            break
        
# Flush the filter graph
main_video.push(None)
overlay_video.push(None)
filtered_frame = output.pull()
for packet in output_stream.encode(filtered_frame):
    output_container.mux(packet)

# Close the output container
output_container.close()