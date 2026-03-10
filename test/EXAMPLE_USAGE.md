# Hand Movement Animation System - Example Usage

## Quick Test

Here's how to test the system with your images:

### 1. Check Your Image Folder

Let's say your images are in a folder called `test_images`. Make sure they're named in order, for example:
- `frame_001.jpg`
- `frame_002.jpg`
- `frame_003.jpg`
- etc.

### 2. Run the Motion Analyzer

```bash
# Navigate to the project folder
cd "c:\Users\Ayesha Siraj\Downloads\TestKey\TestKey"

# Run the analyzer (replace 'test_images' with your actual folder name)
python motion_analyzer.py test_images
```

**What you'll see:**
```
🎬 Processing 25 images...
📁 Input folder: test_images
📁 Output folder: test_images\output
============================================================

[1/25] Processing: frame_001.jpg
  ✓ Pose detected: Yes
  ✓ Left hand detected: Yes
  ✓ Right hand detected: Yes
  ✓ Joints mapped: 54
  ✓ Saved: frame_0001_frame_001.jpg

[2/25] Processing: frame_002.jpg
...
```

### 3. Check the Output

After processing, you'll have:

**Annotated Frames:**
```
test_images/output/annotated_frames/
  ├── frame_0001_frame_001.jpg  (shows detected keypoints)
  ├── frame_0002_frame_002.jpg
  └── ...
```

**Animation Data:**
```
test_images/output/animation_data.json  (ready for the viewer)
```

### 4. View in Browser

1. **Open** `avatar_viewer.html` in your browser (Chrome/Firefox/Edge)

2. **Load Avatar:**
   - Click "Choose File" next to "Avatar Model"
   - Select `avatarmodel.fbx`
   - Wait for "Avatar loaded!" message

3. **Load Animation:**
   - Click "Choose File" next to "Animation Data"
   - Navigate to `test_images/output/animation_data.json`
   - Wait for "Animation data loaded!" message

4. **Play!**
   - Press the **▶ Play** button
   - Watch your avatar's hands move!

### 5. Controls

**Playback:**
- **▶ Play** - Start the animation
- **⏸ Pause** - Freeze at current frame
- **⏹ Stop** - Return to beginning
- **Speed slider** - Adjust from 0.1x (slow motion) to 2.0x (fast)

**Camera:**
- **Left-click + drag** - Rotate around avatar
- **Right-click + drag** - Pan view
- **Mouse wheel** - Zoom in/out

**Timeline:**
- **Click anywhere** - Jump to that frame

## Example File Structure

```
TestKey/
├── avatarmodel.fbx              ← Your avatar model
├── motion_analyzer.py           ← The CV program
├── avatar_viewer.html           ← The viewer
├── README_ANIMATION.md          ← Full documentation
├── test_images/                 ← Your input images
│   ├── frame_001.jpg
│   ├── frame_002.jpg
│   └── ...
│   └── output/                  ← Generated automatically
│       ├── animation_data.json  ← Use this in the viewer!
│       └── annotated_frames/    ← Check detection quality
│           ├── frame_0001_...jpg
│           └── ...
```

## Tips

### For Best Detection

✅ **Good:**
- Clear, well-lit images
- Hands fully visible
- Person facing camera
- High resolution

❌ **Problematic:**
- Dark/blurry images
- Hands behind objects
- Extreme angles
- Low resolution

### Checking Detection Quality

Always check the annotated frames to see if MediaPipe detected the hands correctly:

- **Green lines** = Arm skeleton detected
- **Colored dots and lines** = Hand landmarks detected
- **Status text** = Shows what was detected in each frame

If detection is poor, try:
- Better lighting in your images
- Clearer hand visibility
- Higher resolution images

## Common Issues

### "No images found"
→ Check your folder path and make sure it contains .jpg, .png, or .bmp files

### "Error loading FBX"
→ Make sure you're loading the correct `avatarmodel.fbx` file

### Hands not detected
→ Check the annotated frames to see if MediaPipe can see the hands clearly

### Animation looks jerky
→ Try lowering the playback speed or ensure your images have smooth transitions

## What's Next?

Once everything works:
1. Try different hand gestures in your images
2. Adjust playback speed for smooth animation
3. Use the timeline to find interesting moments
4. Export or screenshot your favorite poses!

Enjoy animating! 🎉
