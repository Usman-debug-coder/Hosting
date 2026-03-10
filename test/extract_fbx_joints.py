"""
Extract joint/bone hierarchy from an FBX file.
"""
import pyassimp
import sys

def print_node_hierarchy(node, level=0):
    """Recursively print node hierarchy."""
    indent = "  " * level
    node_type = "BONE" if "bone" in node.name.lower() or "joint" in node.name.lower() else "NODE"
    print(f"{indent}[{node_type}] {node.name}")
    
    for child in node.children:
        print_node_hierarchy(child, level + 1)

def extract_bones(scene):
    """Extract bone information from the scene."""
    bones = []
    
    # Check meshes for bone/armature data
    for mesh in scene.meshes:
        if hasattr(mesh, 'bones'):
            for bone in mesh.bones:
                bone_info = {
                    'name': bone.name,
                    'offset_matrix': bone.offsetmatrix.tolist() if hasattr(bone, 'offsetmatrix') else None
                }
                bones.append(bone_info)
    
    return bones

def main(fbx_path):
    print(f"Loading FBX file: {fbx_path}")
    print("=" * 80)
    
    try:
        # Load the FBX file
        scene = pyassimp.load(fbx_path)
        
        print("\n### NODE HIERARCHY ###")
        print_node_hierarchy(scene.rootnode)
        
        print("\n\n### BONES/ARMATURE ###")
        bones = extract_bones(scene)
        
        if bones:
            print(f"Found {len(bones)} bones:")
            for i, bone in enumerate(bones, 1):
                print(f"{i:3d}. {bone['name']}")
        else:
            print("No explicit bone data found in meshes.")
            print("\nNote: Joint information may be in the node hierarchy above.")
        
        # Get all nodes that could be bones
        print("\n\n### ALL NODES (Potential Joints) ###")
        all_nodes = []
        
        def collect_nodes(node):
            all_nodes.append(node.name)
            for child in node.children:
                collect_nodes(child)
        
        collect_nodes(scene.rootnode)
        
        print(f"Total nodes in scene: {len(all_nodes)}")
        for i, node_name in enumerate(all_nodes, 1):
            print(f"{i:3d}. {node_name}")
        
        # Cleanup
        pyassimp.release(scene)
        
        print("\n" + "=" * 80)
        print("✅ Extraction complete!")
        
    except Exception as e:
        print(f"❌ Error loading FBX: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    if len(sys.argv) > 1:
        fbx_file = sys.argv[1]
    else:
        fbx_file = "X Bot.fbx"
    
    main(fbx_file)
