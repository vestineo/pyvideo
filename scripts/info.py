import av
import plotext as plt
from av.video.stream import VideoStream

o = av.open("__temp_video1.mp4")
yst: VideoStream = o.streams.video[0]
y = []

# while True:
#     pckt = next(o.demux(yst))
#     if pckt is None:
#         break
#     try:        
#         for frame in pckt.decode():
#             y.append(frame.pts)
#     except av.EOFError:
#         break

# o.close()

for frame in o.decode(yst):
    y.append(frame.pts)
o.close()

o = av.open("output.mp4")
zst: VideoStream = o.streams.video[0]
z = []

for frame in o.decode(zst):
    z.append(frame.pts)

plt.scatter(y, label=f"y: {yst.frames} {yst.average_rate} {yst.duration * yst.time_base}")
plt.scatter(z, label=f"z: {zst.frames} {zst.average_rate} {zst.duration * zst.time_base}")
plt.title(f"Scatter Plot")  # to apply a title
plt.show()  # to finally plot
