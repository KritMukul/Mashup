import sys
import os
from yt_dlp import YoutubeDL
from pydub import AudioSegment
import shutil


def download_videos(singer_name, num_videos):
    """Download videos from YouTube for the given singer."""
    print(f"Searching for {num_videos} videos of {singer_name}...")
    
    search_query = f"{singer_name} official"
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': 'downloads/%(title)s.%(ext)s',
        'quiet': False,
        'no_warnings': False,
        'default_search': 'ytsearch' + str(num_videos),
        'noplaylist': True,
        'nocheckcertificate': True,
        'geo_bypass': True,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-us,en;q=0.5',
            'Sec-Fetch-Mode': 'navigate',
        },
    }
    
    try:
        # Create downloads directory
        os.makedirs('downloads', exist_ok=True)
        
        with YoutubeDL(ydl_opts) as ydl:
            search_url = f"ytsearch{num_videos}:{search_query}"
            info = ydl.extract_info(search_url, download=True)
            
            # Get the downloaded file paths
            downloaded_files = []
            if 'entries' in info:
                for entry in info['entries']:
                    if entry:
                        filename = ydl.prepare_filename(entry)
                        downloaded_files.append(filename)
            
            print(f"Successfully downloaded {len(downloaded_files)} videos")
            return downloaded_files
            
    except Exception as e:
        print(f"Error downloading videos: {e}")
        raise


def convert_to_audio(video_files):
    """Convert video files to audio format."""
    print("Converting videos to audio...")
    audio_files = []
    
    for video_file in video_files:
        try:
            # Load the audio from video file
            audio = AudioSegment.from_file(video_file)
            
            # Create audio filename
            audio_file = os.path.splitext(video_file)[0] + '.mp3'
            
            # Export as mp3
            audio.export(audio_file, format='mp3')
            audio_files.append(audio_file)
            
            print(f"Converted: {os.path.basename(audio_file)}")
            
        except Exception as e:
            print(f"Error converting {video_file}: {e}")
            continue
    
    print(f"Successfully converted {len(audio_files)} files to audio")
    return audio_files


def cut_audio(audio_files, duration):
    """Cut the first 'duration' seconds from each audio file."""
    print(f"Cutting first {duration} seconds from each audio...")
    cut_files = []
    
    for audio_file in audio_files:
        try:
            # Load the audio
            audio = AudioSegment.from_mp3(audio_file)
            
            # Cut first 'duration' seconds (duration is in seconds, pydub uses milliseconds)
            cut_audio = audio[:duration * 1000]
            
            # Save the cut file
            cut_file = os.path.splitext(audio_file)[0] + '_cut.mp3'
            cut_audio.export(cut_file, format='mp3')
            cut_files.append(cut_file)
            
            print(f"Cut: {os.path.basename(cut_file)}")
            
        except Exception as e:
            print(f"Error cutting {audio_file}: {e}")
            continue
    
    print(f"Successfully cut {len(cut_files)} audio files")
    return cut_files


def merge_audio(audio_files, output_file):
    """Merge all audio files into a single output file."""
    print(f"Merging {len(audio_files)} audio files...")
    
    try:
        # Start with empty audio
        merged = AudioSegment.empty()
        
        # Append each audio file
        for audio_file in audio_files:
            audio = AudioSegment.from_mp3(audio_file)
            merged += audio
            print(f"Added: {os.path.basename(audio_file)}")
        
        # Export the merged audio
        merged.export(output_file, format='mp3')
        print(f"\nSuccessfully created mashup: {output_file}")
        
    except Exception as e:
        print(f"Error merging audio files: {e}")
        raise


def cleanup():
    """Remove temporary downloads directory."""
    try:
        if os.path.exists('downloads'):
            shutil.rmtree('downloads')
            print("Cleaned up temporary files")
    except Exception as e:
        print(f"Warning: Could not clean up temporary files: {e}")


def validate_inputs(args):
    """Validate command line arguments."""
    if len(args) != 5:
        print("Error: Incorrect number of parameters")
        print("\nUsage: python <program.py> <SingerName> <NumberOfVideos> <AudioDuration> <OutputFileName>")
        print('Example: python mashup.py "Sharry Maan" 20 20 output.mp3')
        return False
    
    singer_name = args[1]
    num_videos = args[2]
    audio_duration = args[3]
    output_file = args[4]
    
    # Validate singer name
    if not singer_name or singer_name.strip() == "":
        print("Error: Singer name cannot be empty")
        return False
    
    # Validate number of videos
    try:
        num_videos = int(num_videos)
        if num_videos < 10:
            print("Error: Number of videos must be greater than 10")
            return False
    except ValueError:
        print("Error: Number of videos must be a valid integer")
        return False
    
    # Validate audio duration
    try:
        audio_duration = int(audio_duration)
        if audio_duration < 20:
            print("Error: Audio duration must be greater than 20 seconds")
            return False
    except ValueError:
        print("Error: Audio duration must be a valid integer")
        return False
    
    # Validate output filename
    if not output_file.endswith('.mp3'):
        print("Error: Output file must have .mp3 extension")
        return False
    
    return True


def main():
    """Main function to orchestrate the mashup creation."""
    print("=" * 60)
    print("YouTube Mashup Creator")
    print("=" * 60)
    
    # Validate inputs
    if not validate_inputs(sys.argv):
        sys.exit(1)
    
    singer_name = sys.argv[1]
    num_videos = int(sys.argv[2])
    audio_duration = int(sys.argv[3])
    output_file = sys.argv[4]
    
    print(f"\nSinger: {singer_name}")
    print(f"Number of Videos: {num_videos}")
    print(f"Audio Duration: {audio_duration} seconds")
    print(f"Output File: {output_file}")
    print("=" * 60 + "\n")
    
    try:
        # Step 1: Download videos
        video_files = download_videos(singer_name, num_videos)
        
        if not video_files:
            print("Error: No videos were downloaded")
            sys.exit(1)
        
        # Step 2: Convert to audio
        audio_files = convert_to_audio(video_files)
        
        if not audio_files:
            print("Error: No audio files were created")
            cleanup()
            sys.exit(1)
        
        # Step 3: Cut audio
        cut_files = cut_audio(audio_files, audio_duration)
        
        if not cut_files:
            print("Error: No audio files were cut")
            cleanup()
            sys.exit(1)
        
        # Step 4: Merge audio
        merge_audio(cut_files, output_file)
        
        # Step 5: Cleanup
        cleanup()
        
        print("\n" + "=" * 60)
        print("Mashup created successfully!")
        print("=" * 60)
        
    except KeyboardInterrupt:
        print("\n\nProcess interrupted by user")
        cleanup()
        sys.exit(1)
    except Exception as e:
        print(f"\nAn error occurred: {e}")
        cleanup()
        sys.exit(1)


if __name__ == "__main__":
    main()
