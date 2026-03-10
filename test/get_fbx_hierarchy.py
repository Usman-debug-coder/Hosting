import argparse
import json
import sys

try:
    import ufbx
except ImportError:
    print("Error: The 'ufbx' library is not installed.")
    print("Please install it by running: pip install ufbx")
    sys.exit(1)

def build_hierarchy(node):
    """Recursively builds a dictionary representing the FBX node hierarchy."""
    result = {"name": node.name if hasattr(node, "name") else "unknown"}
    
    if hasattr(node, "children") and node.children:
        children_list = []
        for child in node.children:
            try:
                children_list.append(build_hierarchy(child))
            except Exception as e:
                print(f"Skipping a child due to error: {e}")
        if children_list:
            result["children"] = children_list
            
    return result

def main():
    parser = argparse.ArgumentParser(description="Extract FBX hierarchy to JSON")
    parser.add_argument("fbx_file", help="Path to the FBX file")
    parser.add_argument("-o", "--output", help="Path to the output JSON file", default="hierarchy.json")
    
    args = parser.parse_args()
    
    try:
        print(f"Loading '{args.fbx_file}'...")
        # Load the scene with ufbx
        scene = ufbx.load_file(args.fbx_file)
    except Exception as e:
        print(f"Error loading FBX file: {e}")
        sys.exit(1)
        
    print("Building hierarchy...")
    # The root_node contains the entire hierarchy
    hierarchy = build_hierarchy(scene.root_node)
    
    try:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(hierarchy, f, indent=4)
        print(f"Successfully saved hierarchy to '{args.output}'!")
    except Exception as e:
        print(f"Error saving to JSON: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
