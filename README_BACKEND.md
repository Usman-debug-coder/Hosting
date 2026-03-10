# Audio to Sign Language Backend Setup

This setup allows you to upload MP3 audio files through a web interface, process them using the Python pipeline, and view the generated sign language avatar animation.

## Setup Instructions

### 1. Install Dependencies

Make sure you have a virtual environment activated and install the required packages:

```bash
cd /home/sign-fyp/Downloads/Ishar-e-Bayan/backend/app/version3
source venv/bin/activate  # or your virtual environment
pip install -r requirements.txt
```

### 2. Start the Backend Server

Run the Flask server:

```bash
python app.py
```

The server will start on `http://localhost:5000`

### 3. Serve the Frontend

In a separate terminal, serve the HTML file. You can use Python's built-in HTTP server:

```bash
cd /home/sign-fyp/Downloads/Ishar-e-Bayan/backend/app/version3
python3 -m http.server 8000
```

Or use any other static file server.

### 4. Open the Web Interface

Open your browser and navigate to:
```
http://localhost:8000/index.html
```

## How It Works

1. **Upload**: User uploads an MP3 file through the web interface
2. **Processing**: Backend receives the file and processes it using the full pipeline:
   - Audio → Text (Whisper)
   - Text → Gloss
   - Gloss → Video Sequence
   - Videos → Keypoints (MediaPipe)
   - Keypoints → Avatar GLTF Animation
3. **Status Updates**: Frontend polls the backend for processing status
4. **Display**: Once complete, the avatar animation is displayed in the 3D viewer

## API Endpoints

- `POST /upload` - Upload an MP3 file and start processing
- `GET /status/<job_id>` - Get processing status for a job
- `GET /gltf/<job_id>` - Download the generated GLTF file
- `GET /health` - Health check endpoint

## File Structure

- `app.py` - Flask backend server
- `index.html` - Frontend web interface
- `run_full_pipeline.py` - Main processing pipeline
- `uploaded_audio/` - Directory where uploaded files are stored
- `keypoints_out/` - Directory where keypoint data is stored
- Generated GLTF files are saved in the current directory with format: `avatar_with_anim_<job_id>.gltf`

## Notes

- Make sure `avatar.gltf` exists in the version3 directory (base avatar file)
- Processing may take some time depending on audio length and system resources
- The Whisper model is loaded on first use (may take a moment)


