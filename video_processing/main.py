from pyvideo.video_processing import *
import tempfile
import os


def main():
    input_video = "videos/demo2.mp4"
    overlay_video = "overlay/sales.png"
    output_video = "output.mp4"
    audio_file = "audios/nature.mp3"  # If it is empty audio will be modified

    ## Control Parameters
    overlay_transparency = 0.3
    speedramp = 1.5  # Maxium 2 else frame will freeze
    speedramp_stages = 2
    brightness = 0.05
    brightness_stages = 4
    zoomlevel = 0.1
    hfactor = 1.2  # 1 means no top/bottom space

    ## Audio Modification
    pitch = 0.95  # from 2.0 to 0.0
    overlay_audio = "audios/sfx2.mp3"  # Audio is mixed with origial audio
    overlay_audio_interval = 5  # Interval between two overlay audio

    ## Temporary Files
    tempfolder = tempfile.TemporaryDirectory()
    print("INFO: Temproray Folder", tempfolder.name)
    tempvideo1 = os.path.join(tempfolder.name, "__temp_video1.mp4")
    tempvideo2 = os.path.join(tempfolder.name, "__temp_video2.mp4")

    print("INFO: Overlaying videos")
    overlay_videos(input_video, overlay_video, tempvideo1, overlay_transparency)

    print("INFO: Random speed and brightness")
    process_video(tempvideo1, tempvideo2, speedramp, speedramp_stages, brightness, brightness_stages)
    apply_constant_frame_rate(tempvideo2, tempvideo1, zoomlevel)

    print("INFO: Audio Processing")

    if os.path.exists(audio_file):
        audio_replace(tempvideo1, output_video, audio_file, hfactor)
    else:
        audio_modify(tempvideo1, input_video, output_video, overlay_audio, overlay_audio_interval, pitch, hfactor)

    print(f"INFO: Output saved {output_video}")


if __name__ == "__main__":
    main()
