"""
Combined Video Processing Pipeline for Google Colab
Processes videos by:
  1. Cutting the video in half and slowing it down to 0.5x speed.
  2. Extracting frames in-memory at 10 FPS (interval = 0.1).
  3. Processing the frames with MediaPipe Holistic.
  4. Saving the resulting animation data JSON into a Neon DB PostgreSQL instance.
"""

import os
import glob
import json
import psycopg2
import numpy as np
import mediapipe as mp
from pathlib import Path
from moviepy.editor import VideoFileClip
from moviepy.video.fx.all import speedx
from typing import List, Dict, Tuple

# We can use moviepy.video.fx.MultiplySpeed if preferred, but in newer moviepy versions it's speedx
try:
    from moviepy.video.fx import MultiplySpeed
    SPEED_FX = MultiplySpeed(0.5).apply
except ImportError:
    SPEED_FX = lambda clip: speedx(clip, factor=0.5)


# --- Configuration ---
DB_HOST = "ep-lingering-grass-ad60ie3x-pooler.c-2.us-east-1.aws.neon.tech"
DB_PORT = "5432"
DB_NAME = "neondb"
DB_USER = "neondb_owner"
DB_PASSWORD = "npg_uPKH64igIFDz"
DB_SSLMODE = "require"

# The path to your dataset in Colab (e.g., "/content/dataset")
DATASET_PATH = "/content/drive/MyDrive/psl_videos"
FPS_INTERVAL = 0.1  # Target interval for frame extraction (0.1 means 10 FPS)
START_INDEX = 1947   # Start processing from this count (useful for resuming)

class MotionAnalyzer:
    """In-memory adaptation of MotionAnalyzer for MediaPipe tracking."""
    
    def __init__(self):
        import os
        import urllib.request
        import mediapipe as mp
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision
        
        self.mp = mp
        self.vision = vision
        self.python = python
        
        # Download models if they don't exist
        self.pose_model_path = 'pose_landmarker.task'
        if not os.path.exists(self.pose_model_path):
            print("Downloading MediaPipe Pose Landmarker Model...")
            url = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/1/pose_landmarker_heavy.task"
            try:
                urllib.request.urlretrieve(url, self.pose_model_path)
            except Exception as e:
                print(f"Error downloading pose model: {e}")
                
        self.hand_model_path = 'hand_landmarker.task'
        if not os.path.exists(self.hand_model_path):
            print("Downloading MediaPipe Hand Landmarker Model...")
            url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
            try:
                urllib.request.urlretrieve(url, self.hand_model_path)
            except Exception as e:
                print(f"Error downloading hand model: {e}")
            
        pose_base_options = python.BaseOptions(model_asset_path=self.pose_model_path)
        self.pose_options = vision.PoseLandmarkerOptions(
            base_options=pose_base_options,
            running_mode=vision.RunningMode.IMAGE)
            
        hand_base_options = python.BaseOptions(model_asset_path=self.hand_model_path)
        self.hand_options = vision.HandLandmarkerOptions(
            base_options=hand_base_options,
            num_hands=2,
            running_mode=vision.RunningMode.IMAGE)
        
    def _get_allowed_joints(self) -> List[str]:
        """Returns the list of joints we care about for the avatar."""
        joints = [
            "Hips", "Spine", "Spine1", "Spine2", "Neck", "Head",
            "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand",
            "RightShoulder", "RightArm", "RightForeArm", "RightHand"
        ]
        for side in ["Left", "Right"]:
            for finger in ["Thumb", "Index", "Middle", "Ring", "Pinky"]:
                for i in range(1, 4):
                    joints.append(f"{side}Hand{finger}{i}")
        
        return [f"mixamorig{j}" for j in joints]
    
    def _calculate_angle(self, a: Tuple[float, float, float], 
                        b: Tuple[float, float, float], 
                        c: Tuple[float, float, float]) -> float:
        a = np.array(a)
        b = np.array(b)
        c = np.array(c)
        
        ba = a - b
        bc = c - b
        
        cosine_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc))
        angle = np.arccos(np.clip(cosine_angle, -1.0, 1.0))
        
        return np.degrees(angle)

    def _extract_pose_keypoints(self, landmarks_list) -> Dict:
        keypoints = {}
        if landmarks_list and len(landmarks_list) > 0:
            lm = landmarks_list[0]
            names = {
                0: 'nose', 1: 'left_eye_inner', 2: 'left_eye', 3: 'left_eye_outer',
                4: 'right_eye_inner', 5: 'right_eye', 6: 'right_eye_outer',
                7: 'left_ear', 8: 'right_ear', 9: 'mouth_left', 10: 'mouth_right',
                11: 'left_shoulder', 12: 'right_shoulder',
                13: 'left_elbow', 14: 'right_elbow',
                15: 'left_wrist', 16: 'right_wrist',
                17: 'left_pinky', 18: 'right_pinky',
                19: 'left_index', 20: 'right_index',
                21: 'left_thumb', 22: 'right_thumb',
                23: 'left_hip', 24: 'right_hip',
                25: 'left_knee', 26: 'right_knee',
                27: 'left_ankle', 28: 'right_ankle',
                29: 'left_heel', 30: 'right_heel',
                31: 'left_foot_index', 32: 'right_foot_index'
            }
            for i, landmark in enumerate(lm):
                name = names.get(i, f'landmark_{i}')
                keypoints[name] = (landmark.x, landmark.y, landmark.z)
        return keypoints
    
    def _extract_hand_keypoints(self, landmarks_list, hand_side: str) -> Dict:
        keypoints = {}
        if landmarks_list and len(landmarks_list) > 0:
            lm = landmarks_list[0]
            hand_label = hand_side.lower()
            
            keypoints[f'{hand_label}_wrist'] = (lm[0].x, lm[0].y, lm[0].z)
            
            keypoints[f'{hand_label}_thumb_cmc'] = (lm[1].x, lm[1].y, lm[1].z)
            keypoints[f'{hand_label}_thumb_mcp'] = (lm[2].x, lm[2].y, lm[2].z)
            keypoints[f'{hand_label}_thumb_ip'] = (lm[3].x, lm[3].y, lm[3].z)
            keypoints[f'{hand_label}_thumb_tip'] = (lm[4].x, lm[4].y, lm[4].z)
            
            keypoints[f'{hand_label}_index_mcp'] = (lm[5].x, lm[5].y, lm[5].z)
            keypoints[f'{hand_label}_index_pip'] = (lm[6].x, lm[6].y, lm[6].z)
            keypoints[f'{hand_label}_index_dip'] = (lm[7].x, lm[7].y, lm[7].z)
            keypoints[f'{hand_label}_index_tip'] = (lm[8].x, lm[8].y, lm[8].z)
            
            keypoints[f'{hand_label}_middle_mcp'] = (lm[9].x, lm[9].y, lm[9].z)
            keypoints[f'{hand_label}_middle_pip'] = (lm[10].x, lm[10].y, lm[10].z)
            keypoints[f'{hand_label}_middle_dip'] = (lm[11].x, lm[11].y, lm[11].z)
            keypoints[f'{hand_label}_middle_tip'] = (lm[12].x, lm[12].y, lm[12].z)
            
            keypoints[f'{hand_label}_ring_mcp'] = (lm[13].x, lm[13].y, lm[13].z)
            keypoints[f'{hand_label}_ring_pip'] = (lm[14].x, lm[14].y, lm[14].z)
            keypoints[f'{hand_label}_ring_dip'] = (lm[15].x, lm[15].y, lm[15].z)
            keypoints[f'{hand_label}_ring_tip'] = (lm[16].x, lm[16].y, lm[16].z)
            
            keypoints[f'{hand_label}_pinky_mcp'] = (lm[17].x, lm[17].y, lm[17].z)
            keypoints[f'{hand_label}_pinky_pip'] = (lm[18].x, lm[18].y, lm[18].z)
            keypoints[f'{hand_label}_pinky_dip'] = (lm[19].x, lm[19].y, lm[19].z)
            keypoints[f'{hand_label}_pinky_tip'] = (lm[20].x, lm[20].y, lm[20].z)
            
        return keypoints

    def _calculate_bend_angle(self, a: Tuple[float, float, float], 
                            b: Tuple[float, float, float], 
                            c: Tuple[float, float, float]) -> float:
        angle = self._calculate_angle(a, b, c)
        return 180 - angle

    def _calculate_shoulder_rotation(self, shoulder: Tuple[float, float, float], 
                                   elbow: Tuple[float, float, float], 
                                   is_left: bool) -> List[float]:
        v = np.array(elbow) - np.array(shoulder)
        if np.linalg.norm(v) > 0:
            v = v / np.linalg.norm(v)
        x, y, z = v[0], -v[1], -v[2]
        
        if is_left:
            rot_z = np.degrees(np.arcsin(y)) 
            rot_x = np.degrees(np.arctan2(-z, x))
            return [rot_z, 0, -rot_x] 
        else:
            rot_z = -np.degrees(np.arcsin(y))
            rot_x = np.degrees(np.arctan2(-z, -x))
            return [-rot_z, 0, rot_x]

    def _map_to_avatar_joints(self, pose_kp: Dict, left_hand_kp: Dict, right_hand_kp: Dict) -> Dict:
        joint_data = {}
        
        if pose_kp:
            if all(k in pose_kp for k in ['left_shoulder', 'left_elbow', 'left_wrist']):
                l_shoulder_rot = self._calculate_shoulder_rotation(
                    pose_kp['left_shoulder'], pose_kp['left_elbow'], is_left=True
                )
                l_elbow_angle = self._calculate_bend_angle(
                    pose_kp['left_shoulder'], pose_kp['left_elbow'], pose_kp['left_wrist']
                )
                joint_data['mixamorigLeftShoulder'] = {'rotation': [l_shoulder_rot[0], l_shoulder_rot[1], l_shoulder_rot[2]]}
                joint_data['mixamorigLeftArm'] = {'rotation': [l_shoulder_rot[0], l_shoulder_rot[1], l_shoulder_rot[2]]}
                joint_data['mixamorigLeftForeArm'] = {'rotation': [0, 0, -l_elbow_angle]} 
            
            if all(k in pose_kp for k in ['right_shoulder', 'right_elbow', 'right_wrist']):
                r_shoulder_rot = self._calculate_shoulder_rotation(
                    pose_kp['right_shoulder'], pose_kp['right_elbow'], is_left=False
                )
                r_elbow_angle = self._calculate_bend_angle(
                    pose_kp['right_shoulder'], pose_kp['right_elbow'], pose_kp['right_wrist']
                )
                joint_data['mixamorigRightShoulder'] = {'rotation': [r_shoulder_rot[0], r_shoulder_rot[1], r_shoulder_rot[2]]}
                joint_data['mixamorigRightArm'] = {'rotation': [r_shoulder_rot[0], r_shoulder_rot[1], r_shoulder_rot[2]]}
                joint_data['mixamorigRightForeArm'] = {'rotation': [0, 0, r_elbow_angle]}
        
        for hand_kp, prefix in [(left_hand_kp, 'left'), (right_hand_kp, 'right')]:
            if hand_kp:
                avatar_prefix = 'Left' if prefix == 'left' else 'Right'
                fingers = {
                    'Thumb': ['cmc', 'mcp', 'ip', 'tip'],
                    'Index': ['mcp', 'pip', 'dip', 'tip'],
                    'Middle': ['mcp', 'pip', 'dip', 'tip'],
                    'Ring': ['mcp', 'pip', 'dip', 'tip'],
                    'Pinky': ['mcp', 'pip', 'dip', 'tip']
                }
                
                for finger_name, joints in fingers.items():
                    for i in range(len(joints) - 1):
                        joint_key = f'{prefix}_{finger_name.lower()}_{joints[i]}'
                        next_joint_key = f'{prefix}_{finger_name.lower()}_{joints[i+1]}'
                        
                        if joint_key in hand_kp and next_joint_key in hand_kp:
                            avatar_joint = f'mixamorig{avatar_prefix}Hand{finger_name}{i+1}'
                            
                            if i > 0:
                                prev_joint_key = f'{prefix}_{finger_name.lower()}_{joints[i-1]}'
                                if prev_joint_key in hand_kp:
                                    angle = self._calculate_bend_angle(
                                        hand_kp[prev_joint_key], hand_kp[joint_key], hand_kp[next_joint_key]
                                    )
                                    curl_angle = angle
                                    if finger_name == 'Thumb':
                                        joint_data[avatar_joint] = {'rotation': [0, curl_angle, 0]}
                                    else:
                                        joint_data[avatar_joint] = {'rotation': [curl_angle, 0, 0]}
        
        return joint_data

    def process_frames(self, frames: List[np.ndarray], fps: int = 10) -> Dict:
        """Process an array of RGB frames and return the animation_data JSON dictionary."""
        animation_data = {
            "frames": [],
            "fps": fps,
            "total_frames": len(frames),
            "joints": self._get_allowed_joints()
        }
        
        with self.vision.PoseLandmarker.create_from_options(self.pose_options) as pose_landmarker, \
             self.vision.HandLandmarker.create_from_options(self.hand_options) as hand_landmarker:
            
            static_pose = {}
            for i, image_rgb in enumerate(frames, 1):
                # Convert the numpy array to MediaPipe Image
                mp_image = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=image_rgb)
                
                # Detect landmarks
                pose_results = pose_landmarker.detect(mp_image)
                hand_results = hand_landmarker.detect(mp_image)
                
                # Handle Pose
                pose_lms = getattr(pose_results, 'pose_landmarks', None)
                
                # Handle Hands (parse handedness)
                left_hand_lms = None
                right_hand_lms = None
                
                if hand_results and getattr(hand_results, 'handedness', None):
                    for idx, handedness in enumerate(hand_results.handedness):
                        # The hand category is a Category object inside a list
                        label = handedness[0].category_name.lower()
                        # Wrap the specific hand landmarker list into a 1-item array for extract method
                        if label == 'left':
                            left_hand_lms = [hand_results.hand_landmarks[idx]]
                        elif label == 'right':
                            right_hand_lms = [hand_results.hand_landmarks[idx]]
                
                current_pose = self._extract_pose_keypoints(pose_lms)
                
                dynamic_keys = [
                    'left_shoulder', 'right_shoulder',
                    'left_elbow', 'right_elbow',
                    'left_wrist', 'right_wrist',
                    'left_pinky', 'right_pinky',
                    'left_index', 'right_index',
                    'left_thumb', 'right_thumb'
                ]
                
                if not static_pose and current_pose:
                    static_pose = current_pose.copy()
                    
                if current_pose:
                    final_pose = static_pose.copy()
                    for key in dynamic_keys:
                        if key in current_pose:
                            final_pose[key] = current_pose[key]
                else:
                    final_pose = static_pose.copy()
                
                pose_kp = final_pose
                
                left_hand_kp = self._extract_hand_keypoints(
                    left_hand_lms, 'left'
                ) if left_hand_lms else {}
                
                right_hand_kp = self._extract_hand_keypoints(
                    right_hand_lms, 'right'
                ) if right_hand_lms else {}
                
                joint_data = self._map_to_avatar_joints(pose_kp, left_hand_kp, right_hand_kp)
                
                frame_data = {
                    "frame_number": i - 1,
                    "joints": joint_data,
                    "keypoints": {
                        "pose": pose_kp,
                        "left_hand": left_hand_kp,
                        "right_hand": right_hand_kp
                    }
                }
                animation_data["frames"].append(frame_data)
                
        return animation_data


# --- Main Pipeline ---

def connect_db():
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        sslmode=DB_SSLMODE
    )
    return conn

def process_dataset():
    try:
        conn = connect_db()
        cursor = conn.cursor()
        print("✅ Database Connected")
    except Exception as e:
        print(f"❌ Failed to connect to database: {e}")
        return

    analyzer = MotionAnalyzer()
    
    # Locate video files (modify extension if needed)
    video_files = glob.glob(f"{DATASET_PATH}/**/*.mp4", recursive=True)
    if not video_files:
        print(f"❌ No videos found in {DATASET_PATH}. Please check the path.")
        return
        
    print(f"🎬 Found {len(video_files)} videos in {DATASET_PATH}.")
    
    CATEGORIES = [
        "English_Alphabet", "Urdu_Alphabet", "Adjectives", "Adverbs", "Airport",
        "Appliances", "Around_The_House", "Arts", "Automobile", "Banking",
        "Bathroom", "Beach", "Beauty", "Bedroom", "Birds", "Body_Anatomy",
        "Brand_Names", "Buildings_and_Places", "Calendar_and_Time", "Carpentry",
        "Classroom", "Cleaning_Products", "Clothes_and_Accessories", "Colors",
        "Computer", "Construction", "Countries_and_Continents", "Death_and_Funerals",
        "Drinks", "Education", "Family_Marriage", "Famous_People", "Farming_Agriculture",
        "Flowers_Plants_Trees", "Food_General", "Food_Dishes", "Fruits", "Geography",
        "Government", "Grammar", "Health_Medical_Care", "Holidays_Celebrations",
        "Hospitality", "Hygiene", "Insects_Spiders_Reptiles", "Islamic_Signs",
        "Jewelry", "Kitchen", "Law_Order", "Life_Skills_Training", "Living_Room",
        "Mammals", "Marine_Life", "Mathematics", "Media", "Military", "Music_Dance",
        "Nouns_General", "Numbers", "Office", "Pakistan_Places", "Prepositions",
        "Professions", "Pronouns", "Science", "Sentences", "Sewing", "Space",
        "Spices", "Sports_Games", "Textile", "Transport", "Vegetables", "Verbs",
        "Vocational", "Weather", "Burger_King", "KFC"
    ]
    
    for count, video_path in enumerate(video_files, 1):
        if count < START_INDEX:
            continue
            
        path_obj = Path(video_path)
        filename_stem = path_obj.stem
        
        gloss_category = "General"
        gloss_word = filename_stem
        
        # Check against the predefined categories
        for category in CATEGORIES:
            if filename_stem.startswith(category + "_"):
                gloss_category = category
                # Remove the category and the underscore to get the word
                gloss_word = filename_stem[len(category) + 1:]
                break
            
        print(f"\n[{count}/{len(video_files)}] Processing '{gloss_word}' (Category: {gloss_category})")
        
        try:
            # 1. Video manipulation: Cut in half + slow down
            video = VideoFileClip(video_path, audio=False)
            half_duration = video.duration / 2
            first_half = video.subclip(0, half_duration)
            slow_half = SPEED_FX(first_half)
            
            # 2. Extract frames (in-memory)
            # frame.py used: end_time = video.duration - 1
            # Here we apply the same slightly trimmed condition
            end_time = slow_half.duration - 1
            if end_time < 0:
                end_time = slow_half.duration # fallback for very short videos
                
            current_time = 0.0
            
            frames = []
            while current_time < end_time:
                # get_frame returns numpy array in RGB format directly
                frame_rgb = slow_half.get_frame(current_time)
                frames.append(frame_rgb)
                current_time += FPS_INTERVAL
                
            # Close active connections / handles
            video.close()
            slow_half.close()
            first_half.close()
            
            if not frames:
                print(f"  ⚠️ Warning: No frames extracted for {gloss_word}. Skipping...")
                continue
                
            # 3. Analyze extracted in-memory frames using MediaPipe Holistic
            fps_val = int(1 / FPS_INTERVAL)  # defaults to 10
            animation_data = analyzer.process_frames(frames, fps=fps_val)
            
            # 4. Save to Neon PostgreSQL DB
            json_data = json.dumps(animation_data)
            frames_count = animation_data["total_frames"]
            
            insert_query = """
            INSERT INTO "Animations" (gloss_word, gloss_category, animation, frames)
            VALUES (%s, %s, %s, %s)
            """
            cursor.execute(insert_query, (gloss_word, gloss_category, json_data, frames_count))
            conn.commit()
            
            print(f"  ✓ Processed gracefully! Inserted into DB ({frames_count} frames)")
            
        except Exception as e:
            print(f"  ❌ Error processing {video_path}: {e}")
            conn.rollback()  # Reverse db transaction batch for this video to keep consistency
            continue
            
    # Final cleanup
    cursor.close()
    conn.close()
    print("=" * 60)
    print("✅ All videos processed successfully!")

if __name__ == "__main__":
    process_dataset()
