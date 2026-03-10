# FBX Loading Troubleshooting Guide

## Issue: Avatar Not Loading in Viewer

If you can't see the avatar in the viewer, follow these steps:

### Step 1: Open Browser Console

**Chrome/Edge:**
- Press `F12` or `Ctrl+Shift+I`
- Click on the "Console" tab

**Firefox:**
- Press `F12` or `Ctrl+Shift+I`
- Click on the "Console" tab

### Step 2: Reload the Page & Load Avatar

1. Refresh the page (`F5` or `Ctrl+R`)
2. Select the FBX file again
3. Watch the console for messages starting with `[Avatar]`

### Step 3: Check for Errors

Look for messages like:

#### ✅ **Success Messages:**
```
[Avatar] Starting to load file: avatarmodel.fbx Size: XXXXX bytes
[Avatar] Created object URL: blob:...
[Avatar] Loading progress: XX%
[Avatar] FBX loaded successfully!
[Avatar] Found mesh: ...
[Avatar] Found bone: ...
[Avatar] Total meshes: X
[Avatar] Total bones: X
✅ Avatar loaded! X meshes, X bones found.
```

#### ❌ **Error Messages:**

**If you see:** `inflate is not defined` or similar
- **Problem:** FBX file is compressed and requires additional libraries
- **Solution:** Try exporting an uncompressed FBX from your 3D software

**If you see:** `Error loading FBX: ...`
- **Problem:** FBX file may be corrupted or in wrong format
- **Solution:** Re-export the FBX file with these settings:
  - FBX Version: 2020 or earlier
  - Format: Binary (not ASCII)
  - Include: Meshes, Armature/Skeleton

**If you see:** `Failed to fetch` or CORS error
- **Problem:** File loading blocked by browser security
- **Solution:** Make sure you're using `http://localhost:8000` (which you are!)

### Step 4: Alternative Solutions

#### Option A: Convert FBX to GLB/GLTF

GLB/GLTF files are better supported in browsers. You can convert your FBX:

1. Use an online converter like: https://products.aspose.app/3d/conversion/fbx-to-glb
2. Or use Blender:
   - Import FBX (File → Import → FBX)
   - Export as GLB (File → Export → glTF 2.0)
   - Choose "GLB" format

Then I can update the viewer to support GLB files!

#### Option B: Check FBX File Details

Your FBX file should have:
- **File size:** At least a few KB (not empty)
- **Contains:** Mesh geometry + Skeleton/Armature
- **FBX Version:** 2020 or earlier is safest

### Step 5: Share Console Output

If still not working, copy the console output and share:
1. Right-click in the console
2. "Save as..." or copy all text
3. Share the errors you see

## Quick Test

The viewer should show:
- ✅ Grid (blue lines) - **YOU SEE THIS** ✓
- ✅ Axes (RGB arrows) - **YOU SEE THIS** ✓  
- ❓ Avatar model - **THIS IS MISSING**

The scene is rendering correctly, so the issue is specific to FBX loading.

## Most Common Fix

**Export FBX with these settings:**
- FBX 2020 or earlier
- Binary format
- Include: Mesh + Armature
- Embed textures: No (not needed)
- Apply modifiers: Yes
- Bake animations: No

Then try loading again!
