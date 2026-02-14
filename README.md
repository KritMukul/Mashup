# YouTube Mashup

Creates audio mashups from YouTube videos.

## Setup

```bash
pip install -r requirements.txt
```

Install FFmpeg: https://ffmpeg.org/download.html

## Usage

**Command Line:**
```bash
python 102303213.py "Singer Name" 20 20 output.mp3
```

**Web App:**
```bash
python app.py
```
Visit: http://localhost:5000

## Live Demo

https://5mashup.vercel.app

## Features

- Downloads N YouTube videos
- Converts to audio and cuts first Y seconds
- Merges into single MP3 file
- Web interface with email delivery
- Make sure you have a stable internet connection for downloading videos
- Processing time depends on the number of videos and their size
