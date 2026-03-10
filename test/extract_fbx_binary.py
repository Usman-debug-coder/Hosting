"""
Extract joints from FBX using fbx-sdk or manual binary parsing.
"""
import struct
import sys

def read_fbx_binary(fbx_path):
    """Read FBX binary format and extract node names."""
    joints = []
    
    with open(fbx_path, 'rb') as f:
        # Read FBX header
        header = f.read(27)
        
        if not header.startswith(b'Kaydara FBX Binary'):
            print("Not a valid FBX binary file")
            return []
        
        print(f"FBX Binary Format Detected")
        print(f"Header: {header[:20].decode('ascii', errors='ignore')}")
        
        # Read version
        version = struct.unpack('<I', f.read(4))[0]
        print(f"FBX Version: {version}")
        
        # Scan for common bone/joint name patterns in binary
        f.seek(0)
        content = f.read()
        
        # Look for ASCII strings that might be joint names
        # Common patterns in Mixamo rigs
        potential_joints = []
        
        # Search for mixamorig prefix (common in X Bot)
        search_start = 0
        while True:
            idx = content.find(b'mixamorig', search_start)
            if idx == -1:
                break
            
            # Try to extract the full name
            # Look for null terminator or next non-printable
            end_idx = idx
            while end_idx < len(content) and end_idx < idx + 100:
                if content[end_idx] == 0 or content[end_idx] > 127:
                    break
                end_idx += 1
            
            joint_name = content[idx:end_idx].decode('ascii', errors='ignore')
            if joint_name and joint_name not in potential_joints:
                potential_joints.append(joint_name)
            
            search_start = idx + 1
        
        # Also search for common bone names without prefix
        bone_names = [b'Hips', b'Spine', b'Chest', b'Neck', b'Head', 
                     b'Shoulder', b'Arm', b'ForeArm', b'Hand',
                     b'LeftHand', b'RightHand', b'LeftArm', b'RightArm',
                     b'Finger', b'Thumb', b'Index', b'Middle', b'Ring', b'Pinky',
                     b'LeftLeg', b'RightLeg', b'Knee', b'Foot']
        
        for bone_name in bone_names:
            search_start = 0
            while True:
                idx = content.find(bone_name, search_start)
                if idx == -1:
                    break
                
                # Extract surrounding context
                start = max(0, idx - 20)
                end = min(len(content), idx + len(bone_name) + 20)
                context = content[start:end].decode('ascii', errors='ignore')
                
                # Check if it looks like a joint name
                if bone_name.decode('ascii') in context:
                    potential_joints.append(context.strip())
                
                search_start = idx + 1
        
        return potential_joints

def main(fbx_path):
    print(f"Extracting joints from: {fbx_path}")
    print("=" * 80)
    
    joints = read_fbx_binary(fbx_path)
    
    print(f"\n### EXTRACTED JOINTS/BONES ###")
    print(f"Found {len(joints)} potential joints:")
    
    # Clean and deduplicate
    clean_joints = []
    seen = set()
    
    for joint in joints:
        # Clean the string
        clean = joint.strip()
        if clean and clean not in seen and len(clean) > 2:
            clean_joints.append(clean)
            seen.add(clean)
    
    for i, joint in enumerate(sorted(clean_joints), 1):
        print(f"{i:3d}. {joint}")
    
    # Save to file
    output_file = "xbot_joints_extracted.txt"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(f"X Bot.fbx Extracted Joints\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Total: {len(clean_joints)} joints\n\n")
        for i, joint in enumerate(sorted(clean_joints), 1):
            f.write(f"{i:3d}. {joint}\n")
    
    print(f"\n💾 Saved to: {output_file}")
    print("=" * 80)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        fbx_file = sys.argv[1]
    else:
        fbx_file = "X Bot.fbx"
    
    main(fbx_file)
