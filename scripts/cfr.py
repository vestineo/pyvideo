import av
av.logging.set_level(av.logging.INFO)

def remux_video(input_file, output_file):
    # Open the input file
    input_container = av.open(input_file)
    in_stream = input_container.streams.video[0]
    # Create the output container
    output_container = av.open(output_file, mode='w')
    out_stream = output.add_stream(template=in_stream)

    # Loop through the streams in the input file
    for stream in input_container.streams:
        # Add a stream to the output container with the same parameters
        output_container.add_stream(template=stream)

    # Loop through the packets in the input file
    for packet in input_container.demux():
        # If the packet belongs to a stream that we're interested in (video/audio), write it
        if packet.stream.type in ('video', 'audio'):
            output_container.mux(packet)

    # Close the input and output containers
    output_container.close()
    input_container.close()



for packet in input_.demux(in_stream):
    print(packet)

    # We need to skip the "flushing" packets that `demux` generates.
    if packet.dts is None:
        continue

    # We need to assign the packet to the new stream.
    packet.stream = out_stream

    output.mux(packet)

input_.close()
output.close()

if __name__ == "__main__":
    # Define input and output files
    input_file = 'funky.mp4'
    output_file = 'output.mp4'

    # Remux the video
    remux_video(input_file, output_file)

    print(f"Remuxing completed: {output_file}")
