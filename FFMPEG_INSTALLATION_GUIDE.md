# FFmpeg Installation Guide for Windows

Your antivirus is blocking the automatic installation, so you'll need to install FFmpeg manually.

## Step-by-Step Instructions:

### 1. Download FFmpeg
- Go to: https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip
- Or search for "ffmpeg windows download" in your browser
- Download the latest "essentials" build (green download button)

### 2. Extract the Files
- Extract the ZIP file to a location like: `C:\ffmpeg`
- The folder should contain `bin`, `doc`, and `presets` folders

### 3. Add FFmpeg to PATH
- Right-click "This PC" or "My Computer" → Properties
- Click "Advanced system settings"
- Click "Environment Variables"
- Under "System variables", find and select "Path" → Click "Edit"
- Click "New" and add: `C:\ffmpeg\bin` (or whatever path you extracted to)
- Click OK on all dialogs

### 4. Restart PowerShell
- Close and reopen your PowerShell/terminal
- Run: `ffmpeg -version` to verify installation

### Alternative: For Your Python Project Only

If you just need it for the Whisper library, you can also use `ffmpeg-python`:

```bash
pip install ffmpeg-python
```

This handles FFmpeg automatically without needing it in your system PATH.

## Quick Test
After installation, restart PowerShell and run:
```
ffmpeg -version
```

You should see FFmpeg version information instead of an error.

