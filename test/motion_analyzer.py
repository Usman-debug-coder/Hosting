"""
Hand Movement Motion Analyzer
Processes images frame-by-frame using MediaPipe to detect hand and arm movements,
then maps them to avatar skeleton joints.
"""

import cv2
import mediapipe as mp
import numpy as np
import json
import os
from pathlib import Path
from typing import List, Dict, Tuple
import math


class MotionAnalyzer:
    def __init__(self, images_folder: str, output_folder: str = "output"):
        """
        Initialize the motion analyzer.
        
        Args:
            images_folder: Path to folder containing input images
            output_folder: Path to folder for output files
        """
        self.images_folder = Path(images_folder)
        self.output_folder = Path(output_folder)
        self.annotated_folder = self.output_folder / "annotated_frames"
        
        # Create output directories
        self.output_folder.mkdir(exist_ok=True)
        self.annotated_folder.mkdir(exist_ok=True)
        
        # Initialize MediaPipe
        self.mp_holistic = mp.solutions.holistic
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # Animation data storage
        self.animation_data = {
            "frames": [],
            "fps": 30,
            "total_frames": 0,
            "joints": self._get_allowed_joints()
        }
        
    def _get_allowed_joints(self) -> List[str]:
        """Returns the list of joints we care about for the avatar."""
        # Standard Mixamo joint names
        joints = [
            "Hips", "Spine", "Spine1", "Spine2", "Neck", "Head",
            "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand",
            "RightShoulder", "RightArm", "RightForeArm", "RightHand"
        ]
        # Add fingers
        for side in ["Left", "Right"]:
            for finger in ["Thumb", "Index", "Middle", "Ring", "Pinky"]:
                for i in range(1, 4):
                    joints.append(f"{side}Hand{finger}{i}")
        
        # Prepend mixamorig (No colon as Three.js / FBX loader often strips it)
        return [f"mixamorig{j}" for j in joints]
    
    def _calculate_angle(self, a: Tuple[float, float, float], 
                        b: Tuple[float, float, float], 
                        c: Tuple[float, float, float]) -> float:
        """Calculate angle between three 3D points."""
        a = np.array(a)
        b = np.array(b)
        c = np.array(c)
        
        ba = a - b
        bc = c - b
        
        cosine_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc))
        angle = np.arccos(np.clip(cosine_angle, -1.0, 1.0))
        
        return np.degrees(angle)
        

    def _extract_pose_keypoints(self, pose_landmarks) -> Dict:
        """Extract full pose keypoints."""
        keypoints = {}
        
        if pose_landmarks:
            lm = pose_landmarks.landmark
            
            # Map indices to names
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
    
    def process_images(self):
        """Process all images in the folder."""
        # Get all image files
        image_files = sorted([
            f for f in self.images_folder.iterdir()
            if f.suffix.lower() in ['.jpg', '.jpeg', '.png', '.bmp']
        ])
        
        if not image_files:
            print(f"❌ No images found in {self.images_folder}")
            return
        
        print(f"🎬 Processing {len(image_files)} images...")
        print(f"📁 Input folder: {self.images_folder}")
        print(f"📁 Output folder: {self.output_folder}")
        print("=" * 60)
        
        # Initialize MediaPipe Holistic
        with self.mp_holistic.Holistic(
            static_image_mode=True,
            model_complexity=2,
            enable_segmentation=False,
            refine_face_landmarks=False
        ) as holistic:
            
            static_pose = {}
            
            for i, image_path in enumerate(image_files, 1):
                print(f"\n[{i}/{len(image_files)}] Processing: {image_path.name}")
                
                # Read image
                image = cv2.imread(str(image_path))
                if image is None:
                    print(f"  ⚠️  Failed to read image, skipping...")
                    continue
                
                # Convert to RGB
                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                
                # Process with MediaPipe
                results = holistic.process(image_rgb)
                
                # Extract keypoints
                current_pose = self._extract_pose_keypoints(results.pose_landmarks)
                
                # Frame 1: Cache static pose
                if i == 1:
                    static_pose = current_pose.copy()
                    final_pose = current_pose
                else:
                    # Merge static pose with dynamic arms
                    final_pose = static_pose.copy()
                    
                    # Update dynamic keys (Shoulders, Elbows, Wrists, Hands on Pose)
                    dynamic_keys = [
                        'left_shoulder', 'right_shoulder',
                        'left_elbow', 'right_elbow',
                        'left_wrist', 'right_wrist',
                        'left_pinky', 'right_pinky',
                        'left_index', 'right_index',
                        'left_thumb', 'right_thumb'
                    ]
                    
                    for key in dynamic_keys:
                        if key in current_pose:
                            final_pose[key] = current_pose[key]
                
                pose_kp = final_pose
                
                left_hand_kp = self._extract_hand_keypoints(
                    results.left_hand_landmarks,
                    'left'
                ) if results.left_hand_landmarks else {}
                right_hand_kp = self._extract_hand_keypoints(
                    results.right_hand_landmarks,
                    'right'
                ) if results.right_hand_landmarks else {}
                
                # Map to avatar joints
                joint_data = self._map_to_avatar_joints(pose_kp, left_hand_kp, right_hand_kp)
                
                # Store frame data
                frame_data = {
                    "frame_number": i - 1,
                    "image_name": image_path.name,
                    "joints": joint_data,
                    "keypoints": {
                        "pose": pose_kp,
                        "left_hand": left_hand_kp,
                        "right_hand": right_hand_kp
                    }
                }
                self.animation_data["frames"].append(frame_data)
                
                # Draw annotations
                annotated = self._draw_annotations(image, results, i)
                
                # Save annotated image
                output_path = self.annotated_folder / f"frame_{i:04d}_{image_path.name}"
                cv2.imwrite(str(output_path), annotated)
                
                # Print detection info
                print(f"  ✓ Pose detected: {'Yes' if results.pose_landmarks else 'No'}")
                print(f"  ✓ Left hand detected: {'Yes' if results.left_hand_landmarks else 'No'}")
                print(f"  ✓ Right hand detected: {'Yes' if results.right_hand_landmarks else 'No'}")
                print(f"  ✓ Joints mapped: {len(joint_data)}")
                print(f"  ✓ Saved: {output_path.name}")
    
    def _extract_hand_keypoints(self, hand_landmarks, hand_side: str) -> Dict:
        """Extract finger keypoints from hand landmarks."""
        keypoints = {}
        
        if hand_landmarks:
            lm = hand_landmarks.landmark
            hand_label = hand_side.lower()  # 'left' or 'right'
            
            # Wrist
            keypoints[f'{hand_label}_wrist'] = (lm[0].x, lm[0].y, lm[0].z)
            
            # Thumb
            keypoints[f'{hand_label}_thumb_cmc'] = (lm[1].x, lm[1].y, lm[1].z)
            keypoints[f'{hand_label}_thumb_mcp'] = (lm[2].x, lm[2].y, lm[2].z)
            keypoints[f'{hand_label}_thumb_ip'] = (lm[3].x, lm[3].y, lm[3].z)
            keypoints[f'{hand_label}_thumb_tip'] = (lm[4].x, lm[4].y, lm[4].z)
            
            # Index
            keypoints[f'{hand_label}_index_mcp'] = (lm[5].x, lm[5].y, lm[5].z)
            keypoints[f'{hand_label}_index_pip'] = (lm[6].x, lm[6].y, lm[6].z)
            keypoints[f'{hand_label}_index_dip'] = (lm[7].x, lm[7].y, lm[7].z)
            keypoints[f'{hand_label}_index_tip'] = (lm[8].x, lm[8].y, lm[8].z)
            
            # Middle
            keypoints[f'{hand_label}_middle_mcp'] = (lm[9].x, lm[9].y, lm[9].z)
            keypoints[f'{hand_label}_middle_pip'] = (lm[10].x, lm[10].y, lm[10].z)
            keypoints[f'{hand_label}_middle_dip'] = (lm[11].x, lm[11].y, lm[11].z)
            keypoints[f'{hand_label}_middle_tip'] = (lm[12].x, lm[12].y, lm[12].z)
            
            # Ring
            keypoints[f'{hand_label}_ring_mcp'] = (lm[13].x, lm[13].y, lm[13].z)
            keypoints[f'{hand_label}_ring_pip'] = (lm[14].x, lm[14].y, lm[14].z)
            keypoints[f'{hand_label}_ring_dip'] = (lm[15].x, lm[15].y, lm[15].z)
            keypoints[f'{hand_label}_ring_tip'] = (lm[16].x, lm[16].y, lm[16].z)
            
            # Pinky
            keypoints[f'{hand_label}_pinky_mcp'] = (lm[17].x, lm[17].y, lm[17].z)
            keypoints[f'{hand_label}_pinky_pip'] = (lm[18].x, lm[18].y, lm[18].z)
            keypoints[f'{hand_label}_pinky_dip'] = (lm[19].x, lm[19].y, lm[19].z)
            keypoints[f'{hand_label}_pinky_tip'] = (lm[20].x, lm[20].y, lm[20].z)
            
        return keypoints

    def _calculate_bend_angle(self, a: Tuple[float, float, float], 
                            b: Tuple[float, float, float], 
                            c: Tuple[float, float, float]) -> float:
        """Calculate amount of bend (0=straight, 180=fully bent)."""
        angle = self._calculate_angle(a, b, c)
        return 180 - angle

    def _calculate_shoulder_rotation(self, shoulder: Tuple[float, float, float], 
                                   elbow: Tuple[float, float, float], 
                                   is_left: bool) -> List[float]:
        """Calculate 3D shoulder rotation (pitch, yaw, roll)."""
        # Vector from shoulder to elbow
        v = np.array(elbow) - np.array(shoulder)
        v = v / np.linalg.norm(v)
        
        # Convert MP coords (Y-down) to Avatar (Y-up)
        # MP: x goes right, y goes down, z goes into screen (or out?)
        # Let's assume standard MP world landmarks: x right, y down, z from camera
        x, y, z = v[0], -v[1], -v[2]  # Invert Y for graphics world, invert Z for depth
        
        # Current Arm Direction
        # For left arm, base vector is (-1, 0, 0)
        # For right arm, base vector is (1, 0, 0)
        
        # Elevation (Rotation around Z axis in T-pose, but X or Z in local)
        # Let's calculate Euler angles relative to T-pose
        
        # Pitch (X-axis): Raising arm forward/back? No.
        # Let's use simple geometric approach for first pass
        
        # Elevation (how much arm is raised from side)
        # side_vector = (0, -1, 0) # Down
        # angle_from_down = acos(dot(v, side_vector))
        
        # Let's try direct Euler approach
        # Pitch (X): Rotation around X axis (Flexion/Extension - raising forward)
        pitch = np.degrees(np.arctan2(y, z))
        
        # Yaw (Y): Rotation around Y axis (Abduction/Adduction - swinging out)
        # This depends on rotation order.
        
        # Simplified approach:
        # X Rot: Front/Back lift
        # Z Rot: Up/Down lift
        
        # Calculate X rotation (Forward/Back)
        # Measured against Z-axis usually
        rot_x = np.degrees(np.arcsin(z)) 
        
        # Calculate Z rotation (Up/Down)
        # Measured against Y-axis
        # If left arm, pointing left (-1,0,0) is 0 rot. Pointing down (0,-1,0) is -90?
        if is_left:
            # Vector magnitude in XY plane
            xy_mag = np.sqrt(x*x + y*y)
            rot_z = np.degrees(np.arctan2(y, -x)) # Angle from Left (-x)
        else:
            rot_z = np.degrees(np.arctan2(y, x))  # Angle from Right (+x)
            
        # Refined Logic
        # Pitch (X): Lift forward (-90 to 90)
        # Yaw (Y): Twist (cannot detect easily)
        # Roll (Z): Lift sideways (-90 to 90)
        
        # Actually simplest is:
        # Z-rot = atan2(y, x)  (Sideways motion)
        # Y-rot = atan2(z, x)  (Forward motion)
        
        pitch = np.degrees(np.arctan2(z, y)) # Forward/Back relative to down
        
        # Let's stick to a robust basic constraints approach
        # If arm is down (0, -1, 0): Z-rot = -90 (approx)
        
        # Let's use the X,Y,Z components directly mapped to rotation
        # Left Arm:
        # X-rot: Swing forward/back. (Z component)
        # Z-rot: Swing up/down. (Y component)
        
        rot_x = z * 90  # Forward/back
        rot_z = -(y + 1) * 90 if is_left else (y + 1) * 90 # Down -> 0 rot?
        
        # For T-pose Rig:
        # Left Arm: (+x axis along bone). Down is -90 Z rot.
        # Right Arm: (-x axis along bone). Down is +90 Z rot.
        
        if is_left:
            # T-pose is 0. Arm down is -80 to -90 Z rot.
            # dot(-x_axis, v_xy)
            angle_z = np.degrees(np.arctan2(y, x)) # 0 at -x (left), -90 at -y (down)
            # Adjust so T-pose (left) is 0
            # arctan2(0, -1) = 180/ -180. We want 0.
            # arctan2(-1, 0) = -90. We want -90.
            if x < 0:
                angle_z = -(180 + angle_z) if angle_z < 0 else (180 - angle_z)
            
            # Use raw math
            angle_z = np.degrees(np.arctan2(y, x))
            # Left: (-1,0) -> 180. Down: (0,-1) -> -90.
            # We want Left -> 0. Down -> -90.
            # So angle_z_final = angle_z - 180.
            # Left: 180-180 = 0. Down: -90-180 = -270 (+90). 
            
            # Simply:
            angle_z_deg = np.degrees(np.arctan2(y, x)) # -180 to 180
            # Left (-1, 0) = 180. Down (0, -1) = -90.
            # Target: Left=0, Down=-80.
            
            final_z = angle_z_deg
            if final_z > 0: final_z -= 360 # 180 becomes -180
            # Now Left is -180... 
            
            # Let's try simpler:
            # Down is (0, -1). Left is (-1, 0).
            # We want relative to Left.
            cos_a = x # Projection on X
            sin_a = y # Projection on Y
            # Angle from Left:
            final_z = np.degrees(np.arctan2(y, x)) 
            if final_z > 0: final_z -= 360 # Make it negative for down
            
            # Adjust for T-pose offset (Left arm points +X in some rigs, -X in others)
            # Usually Left Arm points +X in Blender indices? No, typically Left is +X, Right is -X relative to body center? 
            # Actually usually Left flows to +X.
            # So (1,0) is straight. (0,-1) is down (-90).
            
            # Let's assume standard rig:
            # Z rotation controls up/down
            # X rotation controls forward/back
            
            rot_z = np.degrees(np.arcsin(y)) # -90 (down) to 0 (T-pose) to 90 (up)
            rot_x = np.degrees(np.arctan2(-z, x)) # Forward component
            
            # Correction for Left vs Right
            return [rot_z, 0, -rot_x] # Switch Z and X based on observation
            
        else:
            # Right Arm
            rot_z = -np.degrees(np.arcsin(y)) # -90 (down) to 0 (T-pose)
            rot_x = np.degrees(np.arctan2(-z, -x))
            
            return [-rot_z, 0, rot_x]

    def _map_to_avatar_joints(self, pose_kp: Dict, left_hand_kp: Dict, right_hand_kp: Dict) -> Dict:
        """Map MediaPipe keypoints to avatar skeleton joints."""
        joint_data = {}
        
        # Map pose keypoints to arm joints
        if pose_kp:
            # Left arm
            if all(k in pose_kp for k in ['left_shoulder', 'left_elbow', 'left_wrist']):
                # Shoulder Rotation (3D)
                # Shoulders are complex. Let's try a stable X-Z mapping
                # X: Pitch (Up/Down), Z: Roll (Forward/Back)
                l_shoulder_rot = self._calculate_shoulder_rotation(
                    pose_kp['left_shoulder'], pose_kp['left_elbow'], is_left=True
                )
                
                # Elbow Bend (1D) - Rotate around Z axis (Hinge) usually
                l_elbow_angle = self._calculate_bend_angle(
                    pose_kp['left_shoulder'],
                    pose_kp['left_elbow'],
                    pose_kp['left_wrist']
                )
                
                # Left Arm: Shoulder
                joint_data['mixamorigLeftShoulder'] = {'rotation': [l_shoulder_rot[0], l_shoulder_rot[1], l_shoulder_rot[2]]}
                joint_data['mixamorigLeftArm'] = {'rotation': [l_shoulder_rot[0], l_shoulder_rot[1], l_shoulder_rot[2]]}
                
                # Left ForeArm: Elbow Bend
                # Try Z-axis for hinge. If Negative/Positive depends on rig. 
                # Usually flexion is positive Z or Y.
                # Previous was X (twist). Let's try Z.
                # NOTE: For Left arm, flexion might be -Z or +Z.
                joint_data['mixamorigLeftForeArm'] = {'rotation': [0, 0, -l_elbow_angle]} 
            
            # Right arm
            if all(k in pose_kp for k in ['right_shoulder', 'right_elbow', 'right_wrist']):
                r_shoulder_rot = self._calculate_shoulder_rotation(
                    pose_kp['right_shoulder'], pose_kp['right_elbow'], is_left=False
                )
                
                r_elbow_angle = self._calculate_bend_angle(
                    pose_kp['right_shoulder'],
                    pose_kp['right_elbow'],
                    pose_kp['right_wrist']
                )
                
                # Right Arm: Shoulder
                joint_data['mixamorigRightShoulder'] = {'rotation': [r_shoulder_rot[0], r_shoulder_rot[1], r_shoulder_rot[2]]}
                joint_data['mixamorigRightArm'] = {'rotation': [r_shoulder_rot[0], r_shoulder_rot[1], r_shoulder_rot[2]]}
                
                # Right ForeArm: Elbow Bend
                # Try Z-axis.
                joint_data['mixamorigRightForeArm'] = {'rotation': [0, 0, r_elbow_angle]}
        
        # Map hand keypoints to finger joints
        for hand_kp, prefix in [(left_hand_kp, 'left'), (right_hand_kp, 'right')]:
            if hand_kp:
                avatar_prefix = 'Left' if prefix == 'left' else 'Right'
                
                # Finger mapping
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
                            
                            # Calculate bend angle
                            if i > 0:
                                prev_joint_key = f'{prefix}_{finger_name.lower()}_{joints[i-1]}'
                                if prev_joint_key in hand_kp:
                                    angle = self._calculate_bend_angle(
                                        hand_kp[prev_joint_key],
                                        hand_kp[joint_key],
                                        hand_kp[next_joint_key]
                                    )
                                    
                                    # Fingers: X-axis is usually Curl (Flexion)
                                    # Z-axis is Splay (Side-to-side)
                                    # User said "Scary", previous was Z. So shifting to X.
                                    
                                    # Check polarity: Usually positive X curls in.
                                    curl_angle = angle
                                    
                                    if finger_name == 'Thumb':
                                        # Thumb is special. Usually Y or Z rotation.
                                        # Let's try Y for thumb curl
                                        joint_data[avatar_joint] = {'rotation': [0, curl_angle, 0]}
                                    else:
                                        # Fingers: Curl on X
                                        joint_data[avatar_joint] = {'rotation': [curl_angle, 0, 0]}
        
        return joint_data
    
    def _draw_annotations(self, image: np.ndarray, results, frame_num: int) -> np.ndarray:
        """Draw MediaPipe landmarks on the image."""
        annotated = image.copy()
        h, w = annotated.shape[:2]
        
        # Draw pose landmarks (arms only)
        if results.pose_landmarks:
            # Draw only arm connections
            arm_connections = [
                (11, 13), (13, 15),  # Left arm
                (12, 14), (14, 16),  # Right arm
            ]
            
            for connection in arm_connections:
                start_idx, end_idx = connection
                start = results.pose_landmarks.landmark[start_idx]
                end = results.pose_landmarks.landmark[end_idx]
                
                start_point = (int(start.x * w), int(start.y * h))
                end_point = (int(end.x * w), int(end.y * h))
                
                cv2.line(annotated, start_point, end_point, (0, 255, 0), 3)
                cv2.circle(annotated, start_point, 5, (0, 255, 0), -1)
                cv2.circle(annotated, end_point, 5, (0, 255, 0), -1)
        
        # Draw hand landmarks
        if results.left_hand_landmarks:
            self.mp_drawing.draw_landmarks(
                annotated,
                results.left_hand_landmarks,
                self.mp_hands.HAND_CONNECTIONS,
                self.mp_drawing_styles.get_default_hand_landmarks_style(),
                self.mp_drawing_styles.get_default_hand_connections_style()
            )
        
        if results.right_hand_landmarks:
            self.mp_drawing.draw_landmarks(
                annotated,
                results.right_hand_landmarks,
                self.mp_hands.HAND_CONNECTIONS,
                self.mp_drawing_styles.get_default_hand_landmarks_style(),
                self.mp_drawing_styles.get_default_hand_connections_style()
            )
        
        # Add frame number and info
        cv2.putText(annotated, f"Frame: {frame_num}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        
        # Add detection status
        status_y = 70
        if results.pose_landmarks:
            cv2.putText(annotated, "Arms: DETECTED", (10, status_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            status_y += 30
        
        if results.left_hand_landmarks:
            cv2.putText(annotated, "Left Hand: DETECTED", (10, status_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            status_y += 30
        
        if results.right_hand_landmarks:
            cv2.putText(annotated, "Right Hand: DETECTED", (10, status_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        return annotated
    
    def process_images(self):
        """Process all images in the folder."""
        # Get all image files
        image_files = sorted([
            f for f in self.images_folder.iterdir()
            if f.suffix.lower() in ['.jpg', '.jpeg', '.png', '.bmp']
        ])
        
        if not image_files:
            print(f"❌ No images found in {self.images_folder}")
            return
        
        print(f"🎬 Processing {len(image_files)} images...")
        print(f"📁 Input folder: {self.images_folder}")
        print(f"📁 Output folder: {self.output_folder}")
        print("=" * 60)
        
        # Initialize MediaPipe Holistic
        with self.mp_holistic.Holistic(
            static_image_mode=True,
            model_complexity=2,
            enable_segmentation=False,
            refine_face_landmarks=False
        ) as holistic:
            
            for i, image_path in enumerate(image_files, 1):
                print(f"\n[{i}/{len(image_files)}] Processing: {image_path.name}")
                
                # Read image
                image = cv2.imread(str(image_path))
                if image is None:
                    print(f"  ⚠️  Failed to read image, skipping...")
                    continue
                
                # Convert to RGB
                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                
                # Process with MediaPipe
                results = holistic.process(image_rgb)
                
                # Extract keypoints
                pose_kp = self._extract_pose_keypoints(results.pose_landmarks)
                left_hand_kp = self._extract_hand_keypoints(
                    results.left_hand_landmarks,
                    'left'
                ) if results.left_hand_landmarks else {}
                right_hand_kp = self._extract_hand_keypoints(
                    results.right_hand_landmarks,
                    'right'
                ) if results.right_hand_landmarks else {}
                
                # Map to avatar joints
                joint_data = self._map_to_avatar_joints(pose_kp, left_hand_kp, right_hand_kp)
                
                # Store frame data
                frame_data = {
                    "frame_number": i - 1,
                    "image_name": image_path.name,
                    "joints": joint_data,
                    "keypoints": {
                        "pose": pose_kp,
                        "left_hand": left_hand_kp,
                        "right_hand": right_hand_kp
                    }
                }
                self.animation_data["frames"].append(frame_data)
                
                # Draw annotations
                annotated = self._draw_annotations(image, results, i)
                
                # Save annotated image
                output_path = self.annotated_folder / f"frame_{i:04d}_{image_path.name}"
                cv2.imwrite(str(output_path), annotated)
                
                # Print detection info
                print(f"  ✓ Pose detected: {'Yes' if results.pose_landmarks else 'No'}")
                print(f"  ✓ Left hand detected: {'Yes' if results.left_hand_landmarks else 'No'}")
                print(f"  ✓ Right hand detected: {'Yes' if results.right_hand_landmarks else 'No'}")
                print(f"  ✓ Joints mapped: {len(joint_data)}")
                print(f"  ✓ Saved: {output_path.name}")
        
        # Update metadata
        self.animation_data["total_frames"] = len(image_files)
        
        # Save animation data
        output_json = self.output_folder / "animation_data.json"
        with open(output_json, 'w') as f:
            json.dump(self.animation_data, f, indent=2)
        
        print("\n" + "=" * 60)
        print("✅ Processing complete!")
        print(f"📊 Total frames processed: {self.animation_data['total_frames']}")
        print(f"💾 Animation data saved: {output_json}")
        print(f"🖼️  Annotated frames saved: {self.annotated_folder}")
        print("=" * 60)


def main():
    import sys
    
    # Check if images folder is provided
    if len(sys.argv) > 1:
        images_folder = sys.argv[1]
    else:
        # Default to 'images' folder in current directory
        images_folder = "images"
    
    # Check if folder exists
    if not Path(images_folder).exists():
        print(f"❌ Error: Folder '{images_folder}' not found!")
        print("\nUsage: python motion_analyzer.py <images_folder>")
        print("Example: python motion_analyzer.py ./my_images")
        return
    
    # Create analyzer and process
    analyzer = MotionAnalyzer(images_folder)
    analyzer.process_images()


if __name__ == "__main__":
    main()
