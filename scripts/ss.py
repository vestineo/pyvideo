import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst, GLib

class CustomData:
    def __init__(self):
        self.pipeline = None
        self.video_sink = None
        self.loop = None
        self.playing = False
        self.rate = 1.0
        self.duration = None
        self.segments = 2  # Dividing into 10 parts

def send_seek_event(data):
    position = data.pipeline.query_position(Gst.Format.TIME)[1]
    if position == -1:
        print("Unable to retrieve current position.")
        return

    seek_event = Gst.Event.new_seek(
        data.rate, Gst.Format.TIME,
        Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE,
        Gst.SeekType.SET, position,
        Gst.SeekType.NONE, -1
    )

    if data.video_sink is None:
        data.video_sink = data.pipeline.get_property('video-sink').get_by_name("mux")
    data.video_sink.send_event(seek_event)
    print(f"Current rate: {data.rate:.2f}x")

def update_speed(data):
    success, position = data.pipeline.query_position(Gst.Format.TIME)
    if not success:
        print("Couldn't fetch current position")
        return True

    if 5.0 - data.rate > 0.01:
        data.rate = 5.0
        seek_event = Gst.Event.new_seek(
            data.rate, Gst.Format.TIME,
            Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE,
            Gst.SeekType.SET, position,
            Gst.SeekType.NONE, -1
        )

        if data.video_sink is None:
            data.video_sink = data.pipeline.get_property('video-sink')

        data.video_sink.send_event(seek_event)

    if data.duration is None:
        success, data.duration = data.pipeline.query_duration(Gst.Format.TIME)
        if not success:
            print("Couldn't fetch video duration")
            return True
        print(f"Video duration: {data.duration / Gst.SECOND} seconds")

    progress = position / data.duration
    
    print(progress, "/", data.duration)
    segment = int(progress * data.segments)

    if segment >= data.segments:
        return False

    # Calculate new rate (linear interpolation from 1x to 2x)
    new_rate = 1 + (segment / (data.segments - 1))
    if progress > 0.5:
        new_rate = 5
    else:
        new_rate = 1

    if abs(new_rate - data.rate) > 0.01:
        data.rate = new_rate
        send_seek_event(data)

    return True  # Continue updating

def on_bus_message(bus, message, loop):
    t = message.type
    if t == Gst.MessageType.EOS:
        print("End of stream")
        loop.quit()
    elif t == Gst.MessageType.ERROR:
        err, debug = message.parse_error()
        print(f"Error: {err}, {debug}")
        loop.quit()

def main():

    Gst.init(None)
    
    data = CustomData()

    data.loop = GLib.MainLoop()
    
    data.pipeline = Gst.parse_launch("playbin uri=file:///F:/input.mp4")
    # video_bin = Gst.parse_bin_from_description(
    #     "videoconvert ! vp9enc ! matroskamux ! filesink name=out location=output.mkv", True)
    video_bin = Gst.parse_bin_from_description(
        "videoconvert name=out ! autovideosink", True)

    pr = video_bin.get_static_pad("sink")
    video_bin.remove_pad(pr)
    outelm = video_bin.get_by_name("out")
    sink = outelm.get_static_pad("sink")
    gp =  Gst.GhostPad.new_no_target("sink", sink.direction)
    gp.set_target(sink)
    video_bin.add_pad(gp)

    data.pipeline.set_property("video-sink", video_bin)

    data.pipeline.set_state(Gst.State.PLAYING)
    data.playing = True

    bus = data.pipeline.get_bus()
    bus.add_signal_watch()
    bus.connect("message", on_bus_message, data.loop)

    # Create a GLib Main Loop and set it to run
    GLib.timeout_add(1000, update_speed, data)
    
    try:
        data.loop.run()
    except KeyboardInterrupt:
        pass

    # Free resources
    data.pipeline.set_state(Gst.State.NULL)

if __name__ == "__main__":
    main()