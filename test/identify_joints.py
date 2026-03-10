"""
FBX Joint Identifier
This program reads an FBX file and identifies all joints/bones in the skeletal hierarchy.
"""

import sys

def identify_joints_with_assimp(fbx_path):
    """Identify joints using pyassimp library"""
    try:
        import pyassimp
        from pyassimp import pyassimp as api
    except ImportError:
        print("Note: pyassimp not installed.")
        return None
    except BaseException as e:
        # Catch all other errors during pyassimp initialization
        print(f"Note: Error initializing pyassimp: {e}")
        print("pyassimp may require the Assimp C++ library to be installed.")
        return None
    
    try:
        scene = api.load(fbx_path)
        joints = []
        
        def traverse_nodes(node, depth=0):
            """Recursively traverse the scene graph to find bones"""
            indent = "  " * depth
            
            # Check if this node has meshes with bones
            is_bone = False
            for mesh in node.meshes:
                if scene.meshes[mesh].bones:
                    is_bone = True
                    break
            
            # Also check if node name suggests it's a bone/joint
            bone_keywords = ['bone', 'joint', 'jnt', 'spine', 'arm', 'leg', 'hand', 
                           'finger', 'thumb', 'head', 'neck', 'hip', 'shoulder', 
                           'elbow', 'knee', 'wrist', 'ankle', 'foot', 'toe']
            node_name_lower = node.name.lower()
            
            if is_bone or any(keyword in node_name_lower for keyword in bone_keywords):
                joint_info = {
                    'name': node.name,
                    'depth': depth,
                    'transformation': node.transformation
                }
                joints.append(joint_info)
                print(f"{indent}[JOINT] {node.name}")
            else:
                print(f"{indent}[NODE] {node.name}")
            
            # Recursively process children
            for child in node.children:
                traverse_nodes(child, depth + 1)
        
        print("\n=== Scene Hierarchy ===\n")
        traverse_nodes(scene.rootnode)
        
        # Also check for bones in meshes
        print("\n=== Bones from Mesh Data ===\n")
        mesh_bones = set()
        for mesh in scene.meshes:
            for bone in mesh.bones:
                mesh_bones.add(bone.name)
                if not any(j['name'] == bone.name for j in joints):
                    joints.append({
                        'name': bone.name,
                        'depth': -1,
                        'transformation': None
                    })
                print(f"  [BONE] {bone.name}")
        
        api.release(scene)
        return joints
        
    except BaseException as e:
        error_msg = str(e)
        if "assimp library not found" in error_msg.lower():
            print("Note: Assimp native library not found.")
            print("pyassimp requires the Assimp C++ library to be installed.")
        else:
            print(f"Error loading FBX with pyassimp: {e}")
        return None


def identify_joints_with_fbx_sdk():
    """Identify joints using FBX SDK (if available)"""
    try:
        import FbxCommon
        import fbx
    except ImportError:
        print("FBX SDK not available. Please use pyassimp method instead.")
        return None
    
    # FBX SDK implementation would go here
    # This is more complex and requires FBX SDK installation
    pass


def identify_joints_simple(fbx_path):
    """Simple binary inspection method (fallback)"""
    print("\n=== Binary Inspection Method ===\n")
    print("Analyzing FBX file structure...\n")
    
    try:
        with open(fbx_path, 'rb') as f:
            content = f.read()
            
        # Try to find text strings that might be joint names
        # FBX files contain ASCII strings even in binary format
        text_parts = content.split(b'\x00')
        
        # Common patterns in humanoid rigs
        joint_patterns = [
            'Hips', 'Spine', 'Chest', 'Neck', 'Head',
            'Shoulder', 'Arm', 'ForeArm', 'Elbow', 'Hand', 
            'Finger', 'Thumb', 'Index', 'Middle', 'Ring', 'Pinky',
            'Leg', 'UpLeg', 'Knee', 'Foot', 'Toe',
            'Left', 'Right',
        ]
        
        found_joints = []
        seen_names = set()
        
        for part in text_parts:
            part_stripped = part.strip()
            if len(part_stripped) > 2 and len(part_stripped) < 100:
                try:
                    # Try to decode as text
                    text = part_stripped.decode('utf-8', errors='ignore')
                    
                    # Filter out non-printable characters
                    clean_text = ''.join(c for c in text if c.isprintable())
                    
                    # Check if it looks like a joint name
                    if clean_text and len(clean_text) > 2 and len(clean_text) < 50:
                        # Must contain at least one letter
                        if any(c.isalpha() for c in clean_text):
                            # Check if it matches common joint patterns
                            for pattern in joint_patterns:
                                if pattern in clean_text:
                                    # Avoid duplicates and noise
                                    if clean_text not in seen_names:
                                        # Additional filtering: should start with letter or contain common prefixes
                                        if (clean_text[0].isalpha() or 
                                            clean_text.startswith('mixamorig') or
                                            'Left' in clean_text or 'Right' in clean_text):
                                            seen_names.add(clean_text)
                                            found_joints.append(clean_text)
                                            break
                except:
                    pass
        
        # Sort joints for better readability
        found_joints.sort()
        
        # Categorize joints
        categories = {
            'Head & Neck': [],
            'Spine & Torso': [],
            'Left Arm': [],
            'Right Arm': [],
            'Left Hand': [],
            'Right Hand': [],
            'Left Leg': [],
            'Right Leg': [],
            'Other': []
        }
        
        for joint in found_joints:
            if 'Head' in joint or 'Neck' in joint:
                categories['Head & Neck'].append(joint)
            elif 'Spine' in joint or 'Chest' in joint or 'Hips' in joint:
                categories['Spine & Torso'].append(joint)
            elif 'Left' in joint and ('Arm' in joint or 'Shoulder' in joint or 'Elbow' in joint):
                categories['Left Arm'].append(joint)
            elif 'Right' in joint and ('Arm' in joint or 'Shoulder' in joint or 'Elbow' in joint):
                categories['Right Arm'].append(joint)
            elif 'Left' in joint and ('Hand' in joint or 'Finger' in joint or 'Thumb' in joint):
                categories['Left Hand'].append(joint)
            elif 'Right' in joint and ('Hand' in joint or 'Finger' in joint or 'Thumb' in joint):
                categories['Right Hand'].append(joint)
            elif 'Left' in joint and ('Leg' in joint or 'Foot' in joint or 'Toe' in joint):
                categories['Left Leg'].append(joint)
            elif 'Right' in joint and ('Leg' in joint or 'Foot' in joint or 'Toe' in joint):
                categories['Right Leg'].append(joint)
            else:
                categories['Other'].append(joint)
        
        # Print categorized results
        for category, joints in categories.items():
            if joints:
                print(f"\n{category}:")
                for joint in joints:
                    print(f"  • {joint}")
        
        if found_joints:
            print(f"\n{'─' * 60}")
            print(f"Total: {len(found_joints)} joints identified")
        else:
            print("\nNo joint names found in binary inspection.")
            
        return found_joints
        
    except Exception as e:
        print(f"Error during binary inspection: {e}")
        return None


def main():
    fbx_path = r"c:\Users\Ayesha Siraj\Downloads\TestKey\TestKey\X Bot.fbx"
    
    print("=" * 60)
    print("FBX Joint Identifier")
    print("=" * 60)
    print(f"\nAnalyzing: {fbx_path}\n")
    
    # Try pyassimp first (most reliable)
    joints = identify_joints_with_assimp(fbx_path)
    
    # If pyassimp is not available, try simple inspection
    if joints is None:
        print("\n" + "=" * 60)
        joints = identify_joints_simple(fbx_path)
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    if joints:
        print(f"\nTotal joints identified: {len(joints)}\n")
        print("Joint Names:")
        for i, joint in enumerate(joints, 1):
            if isinstance(joint, dict):
                print(f"  {i}. {joint['name']}")
            else:
                print(f"  {i}. {joint}")
    else:
        print("\nNo joints were identified.")
        print("\nTo get detailed joint information, please install pyassimp:")
        print("  pip install pyassimp")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
