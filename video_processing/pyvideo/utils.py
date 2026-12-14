import random
from typing import Callable, List, Tuple

import ffmpeg
import numpy as np
from av.filter.context import FilterContext
from av.filter.graph import Graph


def add_filter(graph: Graph, name: str, **kwargs) -> FilterContext:
    key_value_pairs = ":".join(f"{key}={value}" for key, value in kwargs.items())
    return graph.add(name, key_value_pairs)


def create_speed_function(
    duration: float, start_speed: float = 1.0, end_speed: float = 5.0
) -> Callable[[float], float]:
    def speed_at_time(t: float) -> float:
        half_duration = 0.5 * duration
        if t < half_duration:
            return np.interp(t, [0, half_duration], [start_speed, end_speed])
        else:
            return np.interp(t, [half_duration, duration], [end_speed, start_speed])

    return speed_at_time


def create_segments(duration: float, segs: int, ratio: float = 0.25) -> Tuple[List[Tuple[float, float]], float]:
    diff = ratio * duration / segs
    segments = [(i * diff, (i + 1) * diff) for i in range(int(segs / ratio))]
    selected_segments = random.sample(segments, segs)
    return selected_segments, diff


def is_number_in_segments(number: float, segments: List[Tuple[float, float]]) -> float:
    return next((segment[0] for segment in segments if segment[0] <= number <= segment[1]), None)


def get_video_duration(input_video):
    probe = ffmpeg.probe(input_video)
    video_info = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
    return float(video_info["duration"])
