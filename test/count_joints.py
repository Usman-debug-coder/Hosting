import json

# Load animation data
with open('output/animation_data.json', 'r') as f:
    data = json.load(f)

frames = data['frames']
max_total = 0
max_frame = 0

print("Joint count per frame:")
print("=" * 80)

for i, frame in enumerate(frames):
    pose_count = len(frame['keypoints']['pose'])
    left_hand_count = len(frame['keypoints']['left_hand'])
    right_hand_count = len(frame['keypoints']['right_hand'])
    total = pose_count + left_hand_count + right_hand_count
    
    if total > max_total:
        max_total = total
        max_frame = i
    
    print(f"Frame {i:2d}: Pose={pose_count:2d}, Left Hand={left_hand_count:2d}, Right Hand={right_hand_count:2d}, TOTAL={total:2d}")

print("=" * 80)
print(f"\nSummary:")
print(f"  Total frames: {len(frames)}")
print(f"  Maximum joints in any single frame: {max_total} (Frame {max_frame})")
print(f"  Pose joints are always: 33")
print(f"  Hand joints vary by detection (0 or 21 per hand)")
