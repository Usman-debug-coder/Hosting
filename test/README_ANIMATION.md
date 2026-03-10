# Hand Movement Animation System - User Guide

## Quick Start

### Step 1: Install Dependencies

Make sure your virtual environment is activated, then install:

```bash
pip install opencv-python mediapipe numpy
```

### Step 2: Prepare Your Images

Place all your image frames in a folder (e.g., `images/`). Images should be in order (alphabetically sorted).

### Step 3: Run Motion Analysis

```bash
python motion_analyzer.py images
```

This will:
- Process each image with MediaPipe
- Detect hand and arm movements
- Create annotated frames showing the detection process
- Export animation data to `output/animation_data.json`

#### Output:
- `output/annotated_frames/` - Frames with visualized keypoint detection
- `output/animation_data.json` - Animation data for the avatar

### Step 4: View Animation

1. Open `avatar_viewer.html` in a modern web browser (Chrome, Firefox, Edge)
2. Click "Choose File" next to "Avatar Model" and select `avatarmodel.fbx`
3. Click "Choose File" next to "Animation Data" and select `output/animation_data.json`
4. Press **Play** to see your avatar animate!

## Features

### Motion Analyzer (`motion_analyzer.py`)

**Detection:**
- ✅ Full arm tracking (shoulders, elbows, wrists)
- ✅ Complete hand tracking (21 landmarks per hand)
- ✅ Finger joint detection (all 5 fingers, both hands)

**Visualization:**
- Shows real-time detection on each frame
- Color-coded landmarks (green for arms, styled for hands)
- Frame number and detection status overlay

**Mapping:**
Only the following joints will move:
- Left/Right Shoulder
- Left/Right Arm
- Left/Right ForeArm
- Left/Right ForeArm1, ForeArm2
- Left/Right Hand
- All finger joints (Thumb, Index, Middle, Ring, Pinky)

**HEAD, NECK, SPINE, HIPS, LEGS, and FEET remain STATIONARY!**

### HTML Viewer (`avatar_viewer.html`)

**Controls:**
- ▶ **Play** - Start animation playback
- ⏸ **Pause** - Pause at current frame
- ⏹ **Stop** - Reset to first frame
- **Speed Control** - Adjust playback speed (0.1x to 2.0x)
- **Timeline** - Click to jump to specific frame

**Camera:**
- Left-click + drag: Rotate view
- Right-click + drag: Pan view
- Scroll: Zoom in/out
- Auto-centers on avatar

## Example Usage

```bash
# If your images are in a folder called "my_frames"
python motion_analyzer.py my_frames

# Output will be in:
# - my_frames/output/animation_data.json
# - my_frames/output/annotated_frames/
```

## Troubleshooting

### "No images found"
- Make sure your folder contains .jpg, .png, or .bmp files
- Check the folder path is correct

### "No hands detected"
- Ensure hands are visible in the images
- Check lighting and image quality
- MediaPipe works best with clear, well-lit images

### Avatar not loading in HTML viewer
- Make sure you're using a modern browser
- Check browser console (F12) for errors
- Ensure FBX file is valid

### Animation looks wrong
- Check annotated frames to see if detection is accurate
- Verify your images are in the correct order
- Try adjusting camera angle in the viewer

## Technical Details

**Coordinate System:**
- MediaPipe uses normalized coordinates (0-1 range)
- Mapped to avatar's bone rotations using angle calculations
- Supports 3D depth information where available

**Frame Rate:**
- Default: 30 FPS
- Adjustable in the viewer with speed control
- Smooth interpolation between frames

**Joint Mapping:**
```
MediaPipe Pose Landmarks → Avatar Arm Bones
MediaPipe Hand Landmarks → Avatar Finger Bones
```

## Tips for Best Results

1. **Image Quality**: Use high-resolution, well-lit images
2. **Hand Visibility**: Ensure hands are clearly visible
3. **Consistent Framing**: Keep subject at similar distance
4. **Frame Order**: Name files so they sort correctly (e.g., frame_001.jpg, frame_002.jpg)
5. **Background**: Plain backgrounds help detection accuracy

## What's Moving?

**MOVING JOINTS:**
- Shoulders, arms, forearms (upper body)
- All hand joints (wrists, palms, fingers)

**STATIONARY JOINTS:**
- Head, neck
- Spine, chest, hips
- Legs, feet, toes

This ensures your avatar only animates the hands and arms, as specified!
