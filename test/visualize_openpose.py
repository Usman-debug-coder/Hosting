import cv2
import mediapipe as mp
import numpy as np
import os
import glob
from tqdm import tqdm

def draw_openpose_style(image, results):
    # Create black background
    h, w, c = image.shape
    canvas = np.zeros((h, w, c), dtype=np.uint8)
    
    mp_pose = mp.solutions.pose
    mp_holistic = mp.solutions.holistic

    # OpenPose Colors (approximate BGR)
    # Nose, Neck, RSho, RElb, RWri, LSho, LElb, LWri, MidHip, RHip, RKnee, RAnk, LHip, LKnee, LAnk, REye, LEye, REar, LEar, LBigToe, LSmallToe, LHeel, RBigToe, RSmallToe, RHeel
    # We map MediaPipe Pose landmarks to this style roughly
    
    # Define connections and colors
    # Format: (start_idx, end_idx, color_bgr)
    
    # MediaPipe Pose Landmarks Mapping
    # 0: nose
    # 11: left_shoulder, 12: right_shoulder
    # 13: left_elbow, 14: right_elbow
    # 15: left_wrist, 16: right_wrist
    # 23: left_hip, 24: right_hip
    
    thickness = 3
    
    # Draw Pose
    if results.pose_landmarks:
        lm = results.pose_landmarks.landmark
        
        # Helper to get coords
        def get_pt(idx):
            return (int(lm[idx].x * w), int(lm[idx].y * h))
        
        def draw_line(idx1, idx2, color):
            if lm[idx1].visibility > 0.5 and lm[idx2].visibility > 0.5:
                cv2.line(canvas, get_pt(idx1), get_pt(idx2), color, thickness)
                
        def draw_point(idx, color):
            if lm[idx].visibility > 0.5:
                cv2.circle(canvas, get_pt(idx), 4, color, -1)

        # Body Colors (BGR)
        c_right = (0, 0, 255) # Red
        c_left = (255, 0, 0)  # Blue
        c_center = (0, 255, 255) # Yellow/Orange
        
        # Torso
        draw_line(11, 12, c_center) # Shoulders
        draw_line(23, 24, c_center) # Hips
        draw_line(11, 23, c_center) # Left Body
        draw_line(12, 24, c_center) # Right Body
        
        # Central Spine (Mid-Shoulder to Mid-Hip)
        # Calculate midpoints
        if lm[11].visibility > 0.5 and lm[12].visibility > 0.5 and lm[23].visibility > 0.5 and lm[24].visibility > 0.5:
            shoulder_mid = ((lm[11].x + lm[12].x) / 2, (lm[11].y + lm[12].y) / 2)
            hip_mid = ((lm[23].x + lm[24].x) / 2, (lm[23].y + lm[24].y) / 2)
            
            pt1 = (int(shoulder_mid[0] * w), int(shoulder_mid[1] * h))
            pt2 = (int(hip_mid[0] * w), int(hip_mid[1] * h))
            
            cv2.line(canvas, pt1, pt2, c_center, thickness) # Spine
        
        # Arms
        draw_line(12, 14, c_right) # R Upper
        draw_line(14, 16, c_right) # R Lower
        draw_line(11, 13, c_left)  # L Upper
        draw_line(13, 15, c_left)  # L Lower
        
        # Face (Pose only has primitive face)
        draw_line(0, 2, c_center)
        draw_line(2, 5, c_center)
        draw_line(0, 1, c_center)
        draw_line(1, 4, c_center)
        
        # Draw joints
        for i in [11, 12, 13, 14, 15, 16, 23, 24]:
            draw_point(i, (255, 255, 255))

    # Hands
    # OpenPose hands are colorful. We'll use a rainbow scheme.
    # Thumb: Pink, Index: Blue, Middle: Green, Ring: Orange, Pinky: Red
    
    mp_hands = mp.solutions.hands
    
    def draw_hand(landmarks, is_right=False):
        if not landmarks: return
        lm = landmarks.landmark
        
        def g(i): return (int(lm[i].x * w), int(lm[i].y * h))
        
        # Colors
        c_thumb = (255, 0, 255)
        c_index = (255, 255, 0)
        c_middle = (0, 255, 0)
        c_ring = (0, 165, 255)
        c_pinky = (0, 0, 255)
        c_wrist = (255, 255, 255)
        
        # Wrist
        cv2.circle(canvas, g(0), 3, c_wrist, -1)
        
        # Fingers
        fingers = [
            (range(1, 5), c_thumb),
            (range(5, 9), c_index),
            (range(9, 13), c_middle),
            (range(13, 17), c_ring),
            (range(17, 21), c_pinky)
        ]
        
        for idxs, color in fingers:
            # Connect wrist to knuckle
            cv2.line(canvas, g(0), g(idxs[0]), color, 2)
            
            # Connect finger segments
            for i in range(len(idxs) - 1):
                cv2.line(canvas, g(idxs[i]), g(idxs[i+1]), color, 2)
                cv2.circle(canvas, g(idxs[i+1]), 3, color, -1)

    draw_hand(results.left_hand_landmarks)
    draw_hand(results.right_hand_landmarks)
    
    # Face Mesh (Optional, adds white dots)
    if results.face_landmarks:
        for lm in results.face_landmarks.landmark:
            x, y = int(lm.x * w), int(lm.y * h)
            # Only draw a subset to avoid clutter? Or all?
            # OpenPose face is usually specific keypoints. MediaPipe is 468.
            # Let's draw contour only or just sparse points.
            # For "demonstration", subtle dots are fine.
            cv2.circle(canvas, (x, y), 1, (255, 255, 255), -1)

    return canvas

def main():
    input_dir = "frames"
    output_dir = "output/openpose_viz"
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    image_files = sorted(glob.glob(os.path.join(input_dir, "*.png")))
    if not image_files:
        print("No images found in frames/")
        return

    print(f"Found {len(image_files)} frames. Processing...")

    mp_holistic = mp.solutions.holistic
    with mp_holistic.Holistic(
        static_image_mode=True,
        model_complexity=2,
        enable_segmentation=False,
        refine_face_landmarks=True # Gives iris too
    ) as holistic:
        
        for img_path in tqdm(image_files):
            basename = os.path.basename(img_path)
            img = cv2.imread(img_path)
            if img is None: continue
            
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            results = holistic.process(img_rgb)
            
            viz = draw_openpose_style(img, results)
            
            out_path = os.path.join(output_dir, basename)
            cv2.imwrite(out_path, viz)
            
    print(f"Done! Check {output_dir}")

if __name__ == "__main__":
    main()
