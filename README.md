# YouTube Mashup Assignment

## Requirements

Before running the program, you need to install the required dependencies and ffmpeg.

### Step 1: Install Python Dependencies

```bash
pip install -r requirements.txt
```

Or install individually:
```bash
pip install yt-dlp pydub ffmpeg-python
```

### Step 2: Install FFmpeg

FFmpeg is required for audio processing. Download and install from:
- Windows: https://ffmpeg.org/download.html or use `choco install ffmpeg` (if you have Chocolatey)
- Or download from: https://github.com/BtbN/FFmpeg-Builds/releases

After installation, make sure ffmpeg is in your system PATH.


### Example:
```bash
python 102303213.py "Sharry Maan" 20 20 output.mp3
```

### Parameters:
- **SingerName**: Name of the singer (use quotes if name has spaces)
- **NumberOfVideos**: Number of videos to download (must be > 10)
- **AudioDuration**: Duration in seconds to cut from each audio (must be > 20)
- **OutputFileName**: Name of the output mashup file (must end with .mp3)

## Features

-  Downloads N videos from YouTube
-  Converts videos to audio
-  Cuts first Y seconds from each audio
-  Merges all audio clips into one file
-  Input validation
-  Error handling
-  Automatic cleanup of temporary files

## Notes

- The program will create a temporary 'downloads' folder which will be cleaned up after execution
- Make sure you have a stable internet connection for downloading videos
- Processing time depends on the number of videos and their size
