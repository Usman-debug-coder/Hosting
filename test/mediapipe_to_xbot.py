"""
MediaPipe to X Bot Joint Mapper
Converts MediaPipe Holistic output (75 joints) to X Bot Mixamorig skeleton (65 joints)
"""
import json
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple


class MediaPipeToXBotMapper:
    """Maps MediaPipe keypoints to X Bot skeleton joints."""
    
    def __init__(self):
        """Initialize the mapper with joint name mappings."""
        # MediaPipe -> X Bot name mapping
        self.joint_mappings = {
            # Spine/Torso (calculated)
            'hips': 'mixamorig:Hips',
            'spine': 'mixamorig:Spine',
            'spine1': 'mixamorig:Spine1',
            'spine2': 'mixamorig:Spine2',
            'neck': 'mixamorig:Neck',
            'head': 'mixamorig:Head',
            
            # Left Arm
            'left_shoulder': 'mixamorig:LeftShoulder',
            'left_arm': 'mixamorig:LeftArm',
            'left_elbow': 'mixamorig:LeftForeArm',
            'left_wrist': 'mixamorig:LeftHand',
            
            # Right Arm
            'right_shoulder': 'mixamorig:RightShoulder',
            'right_arm': 'mixamorig:RightArm',
            'right_elbow': 'mixamorig:RightForeArm',
            'right_wrist': 'mixamorig:RightHand',
            
            # Left Leg
            'left_hip': 'mixamorig:LeftUpLeg',
            'left_knee': 'mixamorig:LeftLeg',
            'left_ankle': 'mixamorig:LeftFoot',
            'left_foot': 'mixamorig:LeftToeBase',
            
            # Right Leg
            'right_hip': 'mixamorig:RightUpLeg',
            'right_knee': 'mixamorig:RightLeg',
            'right_ankle': 'mixamorig:RightFoot',
            'right_foot': 'mixamorig:RightToeBase',
        }
    
    def calculate_midpoint(self, p1: Tuple[float, float, float], 
                          p2: Tuple[float, float, float]) -> Tuple[float, float, float]:
        """Calculate midpoint between two 3D points."""
        return (
            (p1[0] + p2[0]) / 2,
            (p1[1] + p2[1]) / 2,
            (p1[2] + p2[2]) / 2
        )
    
    def calculate_spine_joints(self, pose_kp: Dict) -> Dict:
        """Calculate spine joint positions from shoulders and hips."""
        spine_joints = {}
        
        # Get shoulder and hip positions
        if all(k in pose_kp for k in ['left_shoulder', 'right_shoulder', 'left_hip', 'right_hip']):
            # Mid shoulder (base of neck)
            mid_shoulder = self.calculate_midpoint(
                pose_kp['left_shoulder'],
                pose_kp['right_shoulder']
            )
            
            # Mid hip (pelvis/root)
            mid_hip = self.calculate_midpoint(
                pose_kp['left_hip'],
                pose_kp['right_hip']
            )
            
            # Spine segments (divide the torso into 3 parts)
            # Hips = mid_hip
            spine_joints['hips'] = mid_hip
            
            # Spine (lower back) = 1/3 from hips to shoulders
            spine_joints['spine'] = (
                mid_hip[0] + (mid_shoulder[0] - mid_hip[0]) * 0.33,
                mid_hip[1] + (mid_shoulder[1] - mid_hip[1]) * 0.33,
                mid_hip[2] + (mid_shoulder[2] - mid_hip[2]) * 0.33
            )
            
            # Spine1 (mid back) = 2/3 from hips to shoulders
            spine_joints['spine1'] = (
                mid_hip[0] + (mid_shoulder[0] - mid_hip[0]) * 0.66,
                mid_hip[1] + (mid_shoulder[1] - mid_hip[1]) * 0.66,
                mid_hip[2] + (mid_shoulder[2] - mid_hip[2]) * 0.66
            )
            
            # Spine2 (upper back/chest) = at shoulders
            spine_joints['spine2'] = mid_shoulder
            
            # Neck = between mid_shoulder and nose
            if 'nose' in pose_kp:
                nose = pose_kp['nose']
                spine_joints['neck'] = self.calculate_midpoint(mid_shoulder, nose)
                spine_joints['head'] = nose
            else:
                # Fallback: neck is slightly above shoulders
                spine_joints['neck'] = (
                    mid_shoulder[0],
                    mid_shoulder[1] - 0.1,  # 10cm above
                    mid_shoulder[2]
                )
                spine_joints['head'] = (
                    mid_shoulder[0],
                    mid_shoulder[1] - 0.2,  # 20cm above
                    mid_shoulder[2]
                )
        
        return spine_joints
    
    def map_finger_joint(self, hand_side: str, finger_name: str, joint_num: int) -> str:
        """Map MediaPipe hand joint to X Bot finger joint name."""
        # MediaPipe: left_thumb_mcp, left_index_pip, etc.
        # X Bot: mixamorig:LeftHandThumb1, mixamorig:LeftHandIndex2, etc.
        
        side = "Left" if hand_side == "left" else "Right"
        finger = finger_name.capitalize()
        
        # Joint number mapping: mcp=1, pip=2, dip=3, tip=4
        # (Thumb: cmc=1, mcp=2, ip=3, tip=4)
        
        return f"mixamorig:{side}Hand{finger}{joint_num}"
    
    def map_hand_joints(self, hand_kp: Dict, hand_side: str) -> Dict:
        """Map MediaPipe hand keypoints to X Bot hand joints."""
        xbot_hand = {}
        
        # Finger mapping
        fingers = {
            'thumb': ['cmc', 'mcp', 'ip', 'tip'],
            'index': ['mcp', 'pip', 'dip', 'tip'],
            'middle': ['mcp', 'pip', 'dip', 'tip'],
            'ring': ['mcp', 'pip', 'dip', 'tip'],
            'pinky': ['mcp', 'pip', 'dip', 'tip']
        }
        
        for finger_name, joint_names in fingers.items():
            for i, joint_name in enumerate(joint_names, 1):
                mediapipe_key = f"{hand_side}_{finger_name}_{joint_name}"
                if mediapipe_key in hand_kp:
                    xbot_name = self.map_finger_joint(hand_side, finger_name, i)
                    xbot_hand[xbot_name] = hand_kp[mediapipe_key]
        
        return xbot_hand
    
    def map_frame(self, frame_data: Dict) -> Dict:
        """Map a single frame from MediaPipe to X Bot format."""
        keypoints = frame_data.get('keypoints', {})
        pose_kp = keypoints.get('pose', {})
        left_hand_kp = keypoints.get('left_hand', {})
        right_hand_kp = keypoints.get('right_hand', {})
        
        xbot_joints = {}
        
        # 1. Calculate and map spine/torso joints
        spine_joints = self.calculate_spine_joints(pose_kp)
        for mediapipe_name, position in spine_joints.items():
            if mediapipe_name in self.joint_mappings:
                xbot_name = self.joint_mappings[mediapipe_name]
                xbot_joints[xbot_name] = position
        
        # 2. Map direct pose joints (arms, legs)
        for mediapipe_name, xbot_name in self.joint_mappings.items():
            if mediapipe_name in pose_kp:
                xbot_joints[xbot_name] = pose_kp[mediapipe_name]
        
        # 3. Map hand joints
        if left_hand_kp:
            left_hand_mapped = self.map_hand_joints(left_hand_kp, 'left')
            xbot_joints.update(left_hand_mapped)
        
        if right_hand_kp:
            right_hand_mapped = self.map_hand_joints(right_hand_kp, 'right')
            xbot_joints.update(right_hand_mapped)
        
        return {
            'frame_number': frame_data.get('frame_number', 0),
            'image_name': frame_data.get('image_name', ''),
            'xbot_joints': xbot_joints,
            'joint_count': len(xbot_joints)
        }
    
    def process_animation(self, input_json: str, output_json: str = None):
        """Process entire animation from MediaPipe to X Bot format."""
        print(f"Loading MediaPipe animation data from: {input_json}")
        
        with open(input_json, 'r') as f:
            mediapipe_data = json.load(f)
        
        frames = mediapipe_data.get('frames', [])
        print(f"Processing {len(frames)} frames...")
        
        xbot_animation = {
            'skeleton_type': 'mixamorig',
            'total_frames': len(frames),
            'fps': mediapipe_data.get('fps', 30),
            'frames': []
        }
        
        for i, frame in enumerate(frames, 1):
            xbot_frame = self.map_frame(frame)
            xbot_animation['frames'].append(xbot_frame)
            
            if i % 10 == 0 or i == len(frames):
                print(f"  Processed {i}/{len(frames)} frames...")
        
        # Save output
        if output_json is None:
            output_json = input_json.replace('.json', '_xbot.json')
        
        with open(output_json, 'w') as f:
            json.dump(xbot_animation, f, indent=2)
        
        print(f"\n✅ Conversion complete!")
        print(f"   Output saved to: {output_json}")
        
        # Print statistics
        if xbot_animation['frames']:
            sample_frame = xbot_animation['frames'][0]
            print(f"\n📊 Statistics:")
            print(f"   Total frames: {len(frames)}")
            print(f"   Joints per frame: {sample_frame['joint_count']}")
            print(f"   Output format: X Bot (Mixamorig)")
        
        return xbot_animation
    
    def print_joint_summary(self, xbot_frame: Dict):
        """Print a summary of joints in a frame."""
        joints = xbot_frame.get('xbot_joints', {})
        
        print(f"\n### Frame {xbot_frame.get('frame_number', 0)} Joint Summary ###")
        print(f"Total joints: {len(joints)}")
        
        # Group by body part
        groups = {
            'Spine/Torso': [],
            'Left Arm': [],
            'Right Arm': [],
            'Left Hand': [],
            'Right Hand': [],
            'Left Leg': [],
            'Right Leg': []
        }
        
        for joint_name in joints.keys():
            if 'Spine' in joint_name or 'Hips' in joint_name or 'Neck' in joint_name or 'Head' in joint_name:
                groups['Spine/Torso'].append(joint_name)
            elif 'LeftShoulder' in joint_name or 'LeftArm' in joint_name or 'LeftForeArm' in joint_name:
                groups['Left Arm'].append(joint_name)
            elif 'RightShoulder' in joint_name or 'RightArm' in joint_name or 'RightForeArm' in joint_name:
                groups['Right Arm'].append(joint_name)
            elif 'LeftHand' in joint_name and 'Hand' == joint_name.split(':')[1][:4]:
                groups['Left Hand'].append(joint_name)
            elif 'RightHand' in joint_name and 'Hand' == joint_name.split(':')[1][:5]:
                groups['Right Hand'].append(joint_name)
            elif 'LeftUpLeg' in joint_name or 'LeftLeg' in joint_name or 'LeftFoot' in joint_name or 'LeftToe' in joint_name:
                groups['Left Leg'].append(joint_name)
            elif 'RightUpLeg' in joint_name or 'RightLeg' in joint_name or 'RightFoot' in joint_name or 'RightToe' in joint_name:
                groups['Right Leg'].append(joint_name)
        
        for group_name, joint_list in groups.items():
            if joint_list:
                print(f"\n{group_name} ({len(joint_list)}):")
                for joint in sorted(joint_list):
                    print(f"  - {joint}")


def main():
    """Main execution function."""
    import sys
    
    # Default input
    input_file = "output/animation_data.json"
    output_file = "output/animation_data_xbot.json"
    
    # Check command line args
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    if len(sys.argv) > 2:
        output_file = sys.argv[2]
    
    # Check if input exists
    if not Path(input_file).exists():
        print(f"❌ Error: Input file not found: {input_file}")
        print("\nUsage: python mediapipe_to_xbot.py <input_json> [output_json]")
        print("Example: python mediapipe_to_xbot.py output/animation_data.json output/xbot_animation.json")
        return
    
    # Create mapper and process
    mapper = MediaPipeToXBotMapper()
    xbot_data = mapper.process_animation(input_file, output_file)
    
    # Print detailed summary of first frame
    if xbot_data['frames']:
        mapper.print_joint_summary(xbot_data['frames'][0])
    
    print("\n" + "=" * 80)
    print("🎉 Ready to use with X Bot.fbx!")
    print("=" * 80)


if __name__ == "__main__":
    main()
