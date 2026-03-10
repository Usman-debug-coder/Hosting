# MediaPipe Joint Specification for Avatar Rigging

This document provides complete joint information for rigging an avatar skeleton compatible with MediaPipe Holistic output.

---

## Overview

**Total Joints Available:** 75
- **Pose Landmarks:** 33 joints
- **Left Hand Landmarks:** 21 joints
- **Right Hand Landmarks:** 21 joints

**Coordinate System:**
- **X-axis:** Horizontal (0.0 = left edge, 1.0 = right edge)
- **Y-axis:** Vertical (0.0 = top edge, 1.0 = bottom edge) *Note: Y increases downward*
- **Z-axis:** Depth (negative values = closer to camera, positive = farther)
- All coordinates are normalized (0.0 to 1.0 range for X and Y)

---

## 1. Pose Landmarks (33 Joints)

### Face & Head (Indices 0-10)
| Index | Joint Name | Description | Parent Joint |
|-------|------------|-------------|--------------|
| 0 | `nose` | Nose tip | - |
| 1 | `left_eye_inner` | Left eye inner corner | nose |
| 2 | `left_eye` | Left eye center | nose |
| 3 | `left_eye_outer` | Left eye outer corner | nose |
| 4 | `right_eye_inner` | Right eye inner corner | nose |
| 5 | `right_eye` | Right eye center | nose |
| 6 | `right_eye_outer` | Right eye outer corner | nose |
| 7 | `left_ear` | Left ear | nose |
| 8 | `right_ear` | Right ear | nose |
| 9 | `mouth_left` | Left mouth corner | nose |
| 10 | `mouth_right` | Right mouth corner | nose |

### Upper Body (Indices 11-22)
| Index | Joint Name | Description | Parent Joint |
|-------|------------|-------------|--------------|
| 11 | `left_shoulder` | Left shoulder | mid_shoulder |
| 12 | `right_shoulder` | Right shoulder | mid_shoulder |
| 13 | `left_elbow` | Left elbow | left_shoulder |
| 14 | `right_elbow` | Right elbow | right_shoulder |
| 15 | `left_wrist` | Left wrist | left_elbow |
| 16 | `right_wrist` | Right wrist | right_elbow |
| 17 | `left_pinky` | Left pinky MCP (base) | left_wrist |
| 18 | `right_pinky` | Right pinky MCP (base) | right_wrist |
| 19 | `left_index` | Left index MCP (base) | left_wrist |
| 20 | `right_index` | Right index MCP (base) | right_wrist |
| 21 | `left_thumb` | Left thumb CMC (base) | left_wrist |
| 22 | `right_thumb` | Right thumb CMC (base) | right_wrist |

### Lower Body (Indices 23-32)
| Index | Joint Name | Description | Parent Joint |
|-------|------------|-------------|--------------|
| 23 | `left_hip` | Left hip | mid_hip |
| 24 | `right_hip` | Right hip | mid_hip |
| 25 | `left_knee` | Left knee | left_hip |
| 26 | `right_knee` | Right knee | right_hip |
| 27 | `left_ankle` | Left ankle | left_knee |
| 28 | `right_ankle` | Right ankle | right_knee |
| 29 | `left_heel` | Left heel | left_ankle |
| 30 | `right_heel` | Right heel | right_ankle |
| 31 | `left_foot_index` | Left foot index toe | left_ankle |
| 32 | `right_foot_index` | Right foot index toe | right_ankle |

### Calculated Joints (Not in MediaPipe, derived)
| Joint Name | Calculation | Description |
|------------|-------------|-------------|
| `mid_shoulder` | Average of left_shoulder & right_shoulder | Neck/upper spine anchor |
| `mid_hip` | Average of left_hip & right_hip | Lower spine/pelvis anchor |

---

## 2. Hand Landmarks (21 Joints Each)

Both left and right hands follow the same structure. Below is the detailed finger hierarchy:

### Hand Joint Structure (Indices 0-20)
| Index | Joint Name | Description | Parent Joint |
|-------|------------|-------------|--------------|
| 0 | `wrist` | Wrist center | pose.{left/right}_wrist |
| **1-4** | **Thumb** | | |
| 1 | `thumb_cmc` | Carpometacarpal (base) | wrist |
| 2 | `thumb_mcp` | Metacarpophalangeal | thumb_cmc |
| 3 | `thumb_ip` | Interphalangeal | thumb_mcp |
| 4 | `thumb_tip` | Thumb tip | thumb_ip |
| **5-8** | **Index Finger** | | |
| 5 | `index_mcp` | Metacarpophalangeal (knuckle) | wrist |
| 6 | `index_pip` | Proximal interphalangeal | index_mcp |
| 7 | `index_dip` | Distal interphalangeal | index_pip |
| 8 | `index_tip` | Index fingertip | index_dip |
| **9-12** | **Middle Finger** | | |
| 9 | `middle_mcp` | Metacarpophalangeal | wrist |
| 10 | `middle_pip` | Proximal interphalangeal | middle_mcp |
| 11 | `middle_dip` | Distal interphalangeal | middle_pip |
| 12 | `middle_tip` | Middle fingertip | middle_dip |
| **13-16** | **Ring Finger** | | |
| 13 | `ring_mcp` | Metacarpophalangeal | wrist |
| 14 | `ring_pip` | Proximal interphalangeal | ring_mcp |
| 15 | `ring_dip` | Distal interphalangeal | ring_pip |
| 16 | `ring_tip` | Ring fingertip | ring_dip |
| **17-20** | **Pinky Finger** | | |
| 17 | `pinky_mcp` | Metacarpophalangeal | wrist |
| 18 | `pinky_pip` | Proximal interphalangeal | pinky_mcp |
| 19 | `pinky_dip` | Distal interphalangeal | pinky_pip |
| 20 | `pinky_tip` | Pinky fingertip | pinky_dip |

### Naming Convention in JSON
In `animation_data.json`, hand joints use the format: `{side}_{finger}_{joint}`
- **Side:** `left` or `right`
- **Finger:** `thumb`, `index`, `middle`, `ring`, `pinky`
- **Joint:** `cmc`, `mcp`, `pip`, `dip`, `ip`, `tip`

Examples: `left_thumb_mcp`, `right_index_tip`, `left_pinky_pip`

---

## 3. Skeletal Hierarchy for Rigging

### Recommended Bone Chain Structure

```
Root (Pelvis/Hips)
├── mid_hip
│   ├── left_hip
│   │   ├── left_knee
│   │   │   ├── left_ankle
│   │   │   │   ├── left_heel
│   │   │   │   └── left_foot_index
│   ├── right_hip
│   │   ├── right_knee
│   │   │   ├── right_ankle
│   │   │   │   ├── right_heel
│   │   │   │   └── right_foot_index
│   └── Spine (mid_shoulder)
│       ├── Neck (connection to nose)
│       │   ├── Head (nose)
│       │   │   ├── left_eye, left_ear
│       │   │   └── right_eye, right_ear
│       ├── left_shoulder
│       │   ├── left_elbow
│       │   │   ├── left_wrist
│       │   │   │   ├── Left Hand (21 joints)
│       ├── right_shoulder
│       │   ├── right_elbow
│       │   │   ├── right_wrist
│       │   │   │   ├── Right Hand (21 joints)
```

---

## 4. Joint Connections (Skeleton Lines)

### Body Connections
```javascript
// Arms
['left_shoulder', 'left_elbow']
['left_elbow', 'left_wrist']
['right_shoulder', 'right_elbow']
['right_elbow', 'right_wrist']

// Torso
['left_shoulder', 'right_shoulder']
['left_hip', 'right_hip']
['left_shoulder', 'left_hip']
['right_shoulder', 'right_hip']

// Spine
['mid_shoulder', 'mid_hip']

// Neck & Head
['mid_shoulder', 'nose']
['nose', 'left_eye']
['left_eye', 'left_ear']
['nose', 'right_eye']
['right_eye', 'right_ear']

// Legs
['left_hip', 'left_knee']
['left_knee', 'left_ankle']
['right_hip', 'right_knee']
['right_knee', 'right_ankle']
```

### Hand Connections (Per Hand)
```javascript
// Palm base (from wrist to finger bases)
['wrist', 'thumb_cmc']
['wrist', 'index_mcp']
['wrist', 'middle_mcp']
['wrist', 'ring_mcp']
['wrist', 'pinky_mcp']

// Thumb chain
['thumb_cmc', 'thumb_mcp', 'thumb_ip', 'thumb_tip']

// Finger chains (index, middle, ring, pinky)
['{finger}_mcp', '{finger}_pip', '{finger}_dip', '{finger}_tip']

// Palm connections (between finger bases)
['thumb_cmc', 'index_mcp']
['index_mcp', 'middle_mcp']
['middle_mcp', 'ring_mcp']
['ring_mcp', 'pinky_mcp']
```

---

## 5. Rotation Mapping Guidelines

### Coordinate System Conversion
MediaPipe uses image coordinates; your avatar likely uses a different space:

**MediaPipe → 3D Avatar:**
```
X_avatar = (X_mediapipe - 0.5) * scale
Y_avatar = -(Y_mediapipe - 0.5) * scale + vertical_offset
Z_avatar = -Z_mediapipe * scale  // Invert Z for correct depth
```

### Rotation Axes for Major Joints

| Joint Type | Primary Rotation Axis | Secondary Axes | Notes |
|------------|----------------------|----------------|-------|
| **Shoulder** | All 3 axes (ball joint) | X, Y, Z | Full 3D rotation |
| **Elbow** | Z-axis (hinge) | - | Flexion/extension only |
| **Wrist** | Y, Z axes | - | Twist + bend |
| **Hip** | All 3 axes (ball joint) | X, Y, Z | Full 3D rotation |
| **Knee** | Z-axis (hinge) | - | Flexion/extension only |
| **Ankle** | Y, Z axes | - | Rotation + bend |
| **Fingers** | X-axis (curl) | Z (splay) | Curl = X, Side-to-side = Z |
| **Thumb** | Y-axis (curl) | X, Z | Different from fingers |

### Recommended Rotation Calculation
```python
# For hinge joints (elbow, knee)
angle = calculate_bend_angle(parent_pos, joint_pos, child_pos)
rotation = [0, 0, ±angle]  # Sign depends on left/right

# For ball joints (shoulder, hip)
direction_vector = normalize(child_pos - parent_pos)
euler_angles = vector_to_euler(direction_vector, up_vector, side_vector)
rotation = [pitch, yaw, roll]
```

---

## 6. Important Rigging Considerations

### 1. **Joint Detection Reliability**
- **Pose landmarks:** Always detected (33 joints every frame)
- **Hand landmarks:** Only when hands are visible (0 or 21 per hand)
- **Avatar should have fallback/rest pose when hands not detected**

### 2. **Static vs Dynamic Joints** (Current Implementation)
Your `motion_analyzer.py` uses a hybrid approach:
- **Frame 1 cached (static):** Head, face, torso, legs
- **Every frame updated (dynamic):** Shoulders, elbows, wrists, all hand joints

### 3. **Handedness**
- Left/right are from the **subject's perspective**, not viewer
- Ensure your avatar rig matches this convention

### 4. **Scale Normalization**
- MediaPipe outputs are normalized (0-1 range)
- You must scale to your avatar's bone lengths
- Maintain proportions: measure distances between joints in frame 1

### 5. **Depth (Z-axis) Accuracy**
- Z-axis is less accurate than X/Y in MediaPipe
- Consider smoothing Z values over multiple frames
- Use Z primarily for forward/backward lean, not precise depth

---

## 7. Data Format in animation_data.json

```json
{
  "frames": [
    {
      "frame_number": 0,
      "keypoints": {
        "pose": {
          "nose": [x, y, z],
          "left_shoulder": [x, y, z],
          ...
        },
        "left_hand": {
          "left_wrist": [x, y, z],
          "left_thumb_mcp": [x, y, z],
          ...
        },
        "right_hand": {
          "right_wrist": [x, y, z],
          ...
        }
      }
    }
  ]
}
```

---

## 8. Validation Checklist

Before rigging your avatar, ensure:

- [ ] Bone hierarchy matches MediaPipe parent-child relationships
- [ ] Bone names/IDs map to MediaPipe joint names
- [ ] Forward kinematics chain: Hips → Spine → Shoulders → Arms → Hands
- [ ] Hand bone chains: Wrist → MCP → PIP → DIP → Tip (for each finger)
- [ ] Coordinate system conversion is correct (test with known poses)
- [ ] Rotation axes match joint types (hinge vs ball-and-socket)
- [ ] Scale is normalized or calibrated to first frame
- [ ] Fallback poses defined for missing hand detection

---

## 9. Testing Recommendations

1. **T-Pose Calibration:** Capture a T-pose as frame 1 to establish scale
2. **Range of Motion Tests:** Test extreme poses (arms up, down, crossed)
3. **Hand Gesture Tests:** Verify finger curl directions and ranges
4. **Depth Tests:** Move toward/away from camera to test Z-axis
5. **Occlusion Tests:** Verify behavior when hands/body parts are hidden

---

## Contact & References

- **MediaPipe Pose:** https://google.github.io/mediapipe/solutions/pose
- **MediaPipe Hands:** https://google.github.io/mediapipe/solutions/hands
- **Current Implementation:** `motion_analyzer.py` in this project
- **3D Viewer:** `openpose_3d_viewer.html` for visualization

For questions about the specific implementation or additional rigging support, refer to the existing `motion_analyzer.py` which contains the actual keypoint extraction and rotation calculation logic.
