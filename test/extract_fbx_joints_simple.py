"""
Extract joint/bone hierarchy from an FBX file using simple text parsing.
This works by reading the FBX as text and extracting node names.
"""
import re

def parse_fbx_text(fbx_path):
    """Parse FBX file as text to extract node/bone names."""
    joints = []
    hierarchy = []
    
    try:
        # Try reading as binary first, then fall back to text
        with open(fbx_path, 'rb') as f:
            content = f.read()
            
        # Try to decode as text (ASCII/UTF-8)
        try:
            text_content = content.decode('utf-8', errors='ignore')
        except:
            text_content = content.decode('latin-1', errors='ignore')
        
        # Look for Model/NodeAttribute definitions in FBX
        # Pattern: Model:: "name" or NodeAttribute:: "name"
        model_pattern = r'Model::\s*"([^"]+)"'
        node_pattern = r'NodeAttribute::\s*"([^"]+)"'
        
        models = re.findall(model_pattern, text_content)
        nodes = re.findall(node_pattern, text_content)
        
        print(f"Found {len(models)} Models")
        print(f"Found {len(nodes)} NodeAttributes")
        
        # Common bone/joint keywords
        bone_keywords = ['mixamorig', 'bone', 'joint', 'spine', 'head', 'neck', 'shoulder', 
                        'arm', 'hand', 'finger', 'thumb', 'leg', 'hip', 'knee', 'foot', 
                        'toe', 'ankle', 'wrist', 'elbow', 'root', 'pelvis', 'chest']
        
        # Filter for likely bone/joint names
        for name in models:
            name_lower = name.lower()
            if any(keyword in name_lower for keyword in bone_keywords):
                if name not in joints:
                    joints.append(name)
        
        return joints, models, nodes
        
    except Exception as e:
        print(f"Error reading FBX: {e}")
        return [], [], []

def main(fbx_path):
    print(f"Parsing FBX file: {fbx_path}")
    print("=" * 80)
    
    joints, all_models, all_nodes = parse_fbx_text(fbx_path)
    
    print("\n### DETECTED JOINTS/BONES ###")
    if joints:
        print(f"Found {len(joints)} joints:")
        for i, joint in enumerate(joints, 1):
            print(f"{i:3d}. {joint}")
    else:
        print("No joints detected with automatic filtering.")
    
    print("\n\n### ALL MODELS IN FBX ###")
    print(f"Total models: {len(all_models)}")
    for i, model in enumerate(all_models, 1):
        print(f"{i:3d}. {model}")
    
    if all_nodes:
        print("\n\n### ALL NODE ATTRIBUTES ###")
        print(f"Total nodes: {len(all_nodes)}")
        for i, node in enumerate(all_nodes[:50], 1):  # Limit to first 50
            print(f"{i:3d}. {node}")
        if len(all_nodes) > 50:
            print(f"... and {len(all_nodes) - 50} more")
    
    print("\n" + "=" * 80)
    print("✅ Parsing complete!")
    
    # Save to file
    output_file = "xbot_joints_list.txt"
    with open(output_file, 'w') as f:
        f.write(f"X Bot.fbx Joint List\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Total Joints/Bones Detected: {len(joints)}\n\n")
        for i, joint in enumerate(joints, 1):
            f.write(f"{i:3d}. {joint}\n")
        f.write("\n\n")
        f.write(f"All Models ({len(all_models)}):\n")
        f.write("-" * 80 + "\n")
        for i, model in enumerate(all_models, 1):
            f.write(f"{i:3d}. {model}\n")
    
    print(f"\n💾 Results saved to: {output_file}")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        fbx_file = sys.argv[1]
    else:
        fbx_file = "X Bot.fbx"
    
    main(fbx_file)
