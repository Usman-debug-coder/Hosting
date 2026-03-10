import os
from moviepy import VideoFileClip
from PIL import Image

# Input video
video_path = "welcome_first_half.mp4"

# Output directory
output_dir = "frames"
os.makedirs(output_dir, exist_ok=True)

# Load video
video = VideoFileClip(video_path)

interval = 0.1 #(10 FPS)
start_time = 1
end_time = video.duration - 1
current_time = 0.0
frame_count = 0

while current_time < end_time:
    # Get frame at current time (returns numpy array)
    frame = video.get_frame(current_time)

    # Convert to image
    img = Image.fromarray(frame)

    # Save image
    filename = f"frame_{frame_count:05d}.png"
    img.save(os.path.join(output_dir, filename))

    frame_count += 1
    current_time += interval

video.close()

print(f"Extracted {frame_count} frames.")
