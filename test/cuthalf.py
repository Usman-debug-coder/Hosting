from moviepy import VideoFileClip
from moviepy.video.fx import MultiplySpeed

video = VideoFileClip("mine.mp4")
half = video.duration / 2

first_half = video.subclipped(0, half)
slow_half = MultiplySpeed(0.5).apply(first_half)

slow_half.write_videofile(
    "mine_first_half.mp4",
    codec="libx264",
    audio_codec="aac"
)
