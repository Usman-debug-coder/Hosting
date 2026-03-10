import * as THREE from 'three';
import { OrbitControls } from 'OrbitControls';
import { FBXLoader } from 'FBXLoader';

// --- Global Variables ---
let scene, camera, renderer, controls;
let avatar = null;
let animationData = null;
const boneMap = new Map(); // Name -> THREE.Bone

let currentFrame = 0;
let isPlaying = true;
const FPS = 30;
let lastTime = 0;

// UI Elements
const statusEl = document.getElementById('status');
const frameSlider = document.getElementById('frame-slider');
const frameDisplay = document.getElementById('frame-display');
const btnPlay = document.getElementById('btn-play');

// --- Initialization ---
function init() {
    // 1. Scene Setup
    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x1a1a2e);
    scene.fog = new THREE.Fog(0x1a1a2e, 20, 100);

    // 2. Camera Setup
    camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 1000);
    camera.position.set(0, 1.5, 3); // Look at upper body

    // 3. Renderer Setup
    renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(window.devicePixelRatio);
    renderer.shadowMap.enabled = true;
    document.body.appendChild(renderer.domElement);

    // 4. Lighting
    const hemiLight = new THREE.HemisphereLight(0xffffff, 0x444444, 0.6);
    hemiLight.position.set(0, 200, 0);
    scene.add(hemiLight);

    const dirLight = new THREE.DirectionalLight(0xffffff, 0.8);
    dirLight.position.set(0, 20, 10);
    dirLight.castShadow = true;
    scene.add(dirLight);

    // 5. Ground Grid
    const grid = new THREE.GridHelper(20, 40, 0x444444, 0x222222);
    scene.add(grid);

    // 6. Controls
    controls = new OrbitControls(camera, renderer.domElement);
    controls.target.set(0, 1, 0);
    controls.update();

    // 7. Event Listeners
    window.addEventListener('resize', onWindowResize);

    btnPlay.addEventListener('click', () => {
        isPlaying = !isPlaying;
        btnPlay.innerText = isPlaying ? "Pause" : "Play";
    });

    frameSlider.addEventListener('input', (e) => {
        currentFrame = parseInt(e.target.value);
        frameDisplay.innerText = currentFrame;
        applyFrame(currentFrame);
        if (isPlaying) {
            isPlaying = false;
            btnPlay.innerText = "Play";
        }
    });

    // 8. Load Assets
    loadAssets();

    // 9. Start Loop
    requestAnimationFrame(animate);
}

function updateStatus(msg, type = 'loading-text') {
    statusEl.innerHTML = `<span class="${type}">${msg}</span>`;
}

// --- Asset Loading ---
async function loadAssets() {
    try {
        updateStatus("Loading Animation Data (output/animation_data.json)...");
        const res = await fetch('output/animation_data.json');
        if (!res.ok) throw new Error("Could not find output/animation_data.json");
        animationData = await res.json();

        // Setup slider limits
        const totalFrames = animationData.frames.length;
        frameSlider.max = totalFrames - 1;
        updateStatus(`Loaded ${totalFrames} frames. Loading FBX Avatar...`);

        // Load FBX
        const loader = new FBXLoader();
        loader.load('X Bot.fbx', (object) => {
            avatar = object;

            // Many FBX models have a default animation that overrides manual bone transforms
            // We need to disable default animations if any exist so our manual rotations work.
            if (avatar.animations && avatar.animations.length > 0) {
                console.log("FBX has built-in animations. Disabling them so manual control works.");
                avatar.animations = [];
            }

            // Optimize materials & collect bones
            avatar.traverse((child) => {
                if (child.isMesh) {
                    child.castShadow = true;
                    child.receiveShadow = true;
                }
                if (child.isBone) {
                    boneMap.set(child.name, child);
                    // Also map the sanitized version (no colon) if a colon exists
                    if (child.name.includes(':')) {
                        const sanitized = child.name.replace(':', '');
                        boneMap.set(sanitized, child);
                    }
                    // IMPORTANT: By default Three.js recomputes world matrices from parents downward
                    // and might fight our manual updates or be bound to a skin rest pose.
                }
            });

            // Scale down Mixamo default (usually x100)
            avatar.scale.set(0.01, 0.01, 0.01);
            scene.add(avatar);

            console.log("Registered Bones:", Array.from(boneMap.keys()).join(", "));

            updateStatus(`Success! Mapped ${boneMap.size} bones. Ready.`, 'success-text');
            setTimeout(() => statusEl.style.display = 'none', 3000); // hide after 3s

            // Apply first frame initially
            applyFrame(0);

        }, (xhr) => {
            updateStatus(`Loading FBX: ${Math.round(xhr.loaded / xhr.total * 100)}%`);
        }, (error) => {
            console.error(error);
            updateStatus("Error loading FBX avatar.", 'error-text');
        });

    } catch (e) {
        console.error(e);
        updateStatus(e.message, 'error-text');
    }
}

// --- Animation Logic ---

// Helper function to map MediaPipe landmarks to a generic 3D Vector mapped to ThreeJS coordinates
function getMpVec(handData, landmarkName) {
    if (!handData || !handData[landmarkName]) return null;
    const pt = handData[landmarkName];
    // IMPORTANT: Three.js is Right-Handed coordinates (Y Up, Z Front)
    // MediaPipe uses X Right, Y Down, Z depth 
    // Usually mapping is: Three.X = MP.X, Three.Y = -MP.Y, Three.Z = -MP.Z
    return new THREE.Vector3(pt[0], -pt[1], -pt[2]);
}

// Helper to compute local bone axis direction at rest
function getLocalBoneRestDir(bone) {
    if (bone.children && bone.children.length > 0) {
        // Direction to first child
        const childPos = bone.children[0].position.clone();
        if (childPos.lengthSq() > 0.0001) {
            return childPos.normalize();
        }
    }
    // Mixamo default is roughly positive Y for fingers
    return new THREE.Vector3(0, 1, 0);
}

// Compute rotational mapping for a Bone between parent and child MediaPipe points
function applyBoneRotation(boneName, mpHandData, parentLm, childLm) {
    const bone = boneMap.get(boneName);
    if (!bone) return;

    const p1 = getMpVec(mpHandData, parentLm);
    const p2 = getMpVec(mpHandData, childLm);

    if (!p1 || !p2) return;

    // The direction vector in World Space from MediaPipe
    const dirWorld = new THREE.Vector3().subVectors(p2, p1).normalize();

    // Dynamically calculate the bone's rest local axis (usually points to its child)
    const boneAxisLocal = getLocalBoneRestDir(bone);

    // We need the parent's current world rotation to convert dirWorld to local space
    const parentWorldQuat = new THREE.Quaternion();
    if (bone.parent) {
        bone.parent.updateWorldMatrix(true, false);
        bone.parent.getWorldQuaternion(parentWorldQuat);
    }

    // Inverse parent rotation to bring the world direction into local space
    const invParentQuat = parentWorldQuat.clone().invert();
    const dirLocal = dirWorld.clone().applyQuaternion(invParentQuat).normalize();

    // Now compute the quaternion that rotates the bone's default axis to the target local direction
    const targetQuat = new THREE.Quaternion().setFromUnitVectors(boneAxisLocal, dirLocal);

    // Smooth blending via slerp makes jitter less apparent
    bone.quaternion.slerp(targetQuat, 0.8);
    bone.updateMatrix();
}

function applyFrame(frameIndex) {
    if (!animationData || !avatar) return;

    const frame = animationData.frames[frameIndex];
    if (!frame) return;

    // 1. Apply Arm & Shoulder rotations directly from joints JSON data using Euler angles (degrees)
    if (frame.joints) {
        const bodyJoints = [
            'mixamorigLeftShoulder', 'mixamorigLeftArm', 'mixamorigLeftForeArm',
            'mixamorigRightShoulder', 'mixamorigRightArm', 'mixamorigRightForeArm'
        ];
        bodyJoints.forEach(jointName => {
            const data = frame.joints[jointName];
            const b = boneMap.get(jointName);
            if (b && data && data.rotation) {
                // Assuming data.rotation is [x, y, z] in degrees
                b.rotation.set(
                    THREE.MathUtils.degToRad(data.rotation[0]),
                    THREE.MathUtils.degToRad(data.rotation[1]),
                    THREE.MathUtils.degToRad(data.rotation[2])
                );
                b.updateMatrix();
            }
        });
    }

    // Force update the entire skeleton's world matrices so parents of the fingers have correct orientations
    avatar.updateMatrixWorld(true);

    // 2. Compute Hand/Finger Rotations from MediaPipe Points
    const mpPose = frame.keypoints;
    if (!mpPose) return;

    const lh = mpPose.left_hand;
    const rh = mpPose.right_hand;

    // -- Map Left Hand --
    if (lh && Object.keys(lh).length > 0) {
        applyBoneRotation("mixamorigLeftHandThumb1", lh, "left_thumb_cmc", "left_thumb_mcp");
        applyBoneRotation("mixamorigLeftHandThumb2", lh, "left_thumb_mcp", "left_thumb_ip");
        applyBoneRotation("mixamorigLeftHandThumb3", lh, "left_thumb_ip", "left_thumb_tip");

        applyBoneRotation("mixamorigLeftHandIndex1", lh, "left_index_mcp", "left_index_pip");
        applyBoneRotation("mixamorigLeftHandIndex2", lh, "left_index_pip", "left_index_dip");
        applyBoneRotation("mixamorigLeftHandIndex3", lh, "left_index_dip", "left_index_tip");

        applyBoneRotation("mixamorigLeftHandMiddle1", lh, "left_middle_mcp", "left_middle_pip");
        applyBoneRotation("mixamorigLeftHandMiddle2", lh, "left_middle_pip", "left_middle_dip");
        applyBoneRotation("mixamorigLeftHandMiddle3", lh, "left_middle_dip", "left_middle_tip");

        applyBoneRotation("mixamorigLeftHandRing1", lh, "left_ring_mcp", "left_ring_pip");
        applyBoneRotation("mixamorigLeftHandRing2", lh, "left_ring_pip", "left_ring_dip");
        applyBoneRotation("mixamorigLeftHandRing3", lh, "left_ring_dip", "left_ring_tip");

        applyBoneRotation("mixamorigLeftHandPinky1", lh, "left_pinky_mcp", "left_pinky_pip");
        applyBoneRotation("mixamorigLeftHandPinky2", lh, "left_pinky_pip", "left_pinky_dip");
        applyBoneRotation("mixamorigLeftHandPinky3", lh, "left_pinky_dip", "left_pinky_tip");
    }

    // -- Map Right Hand --
    if (rh && Object.keys(rh).length > 0) {
        applyBoneRotation("mixamorigRightHandThumb1", rh, "right_thumb_cmc", "right_thumb_mcp");
        applyBoneRotation("mixamorigRightHandThumb2", rh, "right_thumb_mcp", "right_thumb_ip");
        applyBoneRotation("mixamorigRightHandThumb3", rh, "right_thumb_ip", "right_thumb_tip");

        applyBoneRotation("mixamorigRightHandIndex1", rh, "right_index_mcp", "right_index_pip");
        applyBoneRotation("mixamorigRightHandIndex2", rh, "right_index_pip", "right_index_dip");
        applyBoneRotation("mixamorigRightHandIndex3", rh, "right_index_dip", "right_index_tip");

        applyBoneRotation("mixamorigRightHandMiddle1", rh, "right_middle_mcp", "right_middle_pip");
        applyBoneRotation("mixamorigRightHandMiddle2", rh, "right_middle_pip", "right_middle_dip");
        applyBoneRotation("mixamorigRightHandMiddle3", rh, "right_middle_dip", "right_middle_tip");

        applyBoneRotation("mixamorigRightHandRing1", rh, "right_ring_mcp", "right_ring_pip");
        applyBoneRotation("mixamorigRightHandRing2", rh, "right_ring_pip", "right_ring_dip");
        applyBoneRotation("mixamorigRightHandRing3", rh, "right_ring_dip", "right_ring_tip");

        applyBoneRotation("mixamorigRightHandPinky1", rh, "right_pinky_mcp", "right_pinky_pip");
        applyBoneRotation("mixamorigRightHandPinky2", rh, "right_pinky_pip", "right_pinky_dip");
        applyBoneRotation("mixamorigRightHandPinky3", rh, "right_pinky_dip", "right_pinky_tip");
    }
}

// --- Render Loop ---
function animate(time) {
    requestAnimationFrame(animate);

    // Auto Play Logic
    if (isPlaying && animationData && avatar) {
        const delta = time - lastTime;
        const frameTime = 1000 / FPS;
        if (delta > frameTime) {
            currentFrame = (currentFrame + 1) % animationData.frames.length;
            frameSlider.value = currentFrame;
            frameDisplay.innerText = currentFrame;
            applyFrame(currentFrame);
            lastTime = time;
        }
    }

    controls.update();
    renderer.render(scene, camera);
}

// Window Responsive
function onWindowResize() {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
}

// Boot
init();
