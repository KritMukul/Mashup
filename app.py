from flask import Flask, render_template, request, flash, redirect, url_for
import os
import threading
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders
import zipfile
import shutil
from yt_dlp import YoutubeDL
from pydub import AudioSegment
import re
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# Email configuration from environment variables
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
EMAIL_USER = os.environ.get('EMAIL_USER')
EMAIL_PASSWORD = os.environ.get('EMAIL_PASSWORD')


def validate_email(email):
    """Validate email format."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def download_videos(singer_name, num_videos, output_dir):
    """Download videos from YouTube for the given singer."""
    print(f"Searching for {num_videos} videos of {singer_name}...")
    
    search_query = f"{singer_name} official"
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': f'{output_dir}/%(title)s.%(ext)s',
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
    
    with YoutubeDL(ydl_opts) as ydl:
        search_url = f"ytsearch{num_videos}:{search_query}"
        info = ydl.extract_info(search_url, download=True)
        
        downloaded_files = []
        if 'entries' in info:
            for entry in info['entries']:
                if entry:
                    filename = ydl.prepare_filename(entry)
                    downloaded_files.append(filename)
        
        print(f"Successfully downloaded {len(downloaded_files)} videos")
        return downloaded_files


def convert_to_audio(video_files, output_dir):
    """Convert video files to audio format."""
    print("Converting videos to audio...")
    audio_files = []
    
    for video_file in video_files:
        try:
            audio = AudioSegment.from_file(video_file)
            audio_file = os.path.join(output_dir, os.path.splitext(os.path.basename(video_file))[0] + '.mp3')
            audio.export(audio_file, format='mp3')
            audio_files.append(audio_file)
            print(f"Converted: {os.path.basename(audio_file)}")
        except Exception as e:
            print(f"Error converting {video_file}: {e}")
            continue
    
    return audio_files


def cut_audio(audio_files, duration, output_dir):
    """Cut the first 'duration' seconds from each audio file."""
    print(f"Cutting first {duration} seconds from each audio...")
    cut_files = []
    
    for audio_file in audio_files:
        try:
            audio = AudioSegment.from_mp3(audio_file)
            cut_audio = audio[:duration * 1000]
            cut_file = os.path.join(output_dir, os.path.splitext(os.path.basename(audio_file))[0] + '_cut.mp3')
            cut_audio.export(cut_file, format='mp3')
            cut_files.append(cut_file)
            print(f"Cut: {os.path.basename(cut_file)}")
        except Exception as e:
            print(f"Error cutting {audio_file}: {e}")
            continue
    
    return cut_files


def merge_audio(audio_files, output_file):
    """Merge all audio files into a single output file."""
    print(f"Merging {len(audio_files)} audio files...")
    
    merged = AudioSegment.empty()
    
    for audio_file in audio_files:
        audio = AudioSegment.from_mp3(audio_file)
        merged += audio
        print(f"Added: {os.path.basename(audio_file)}")
    
    merged.export(output_file, format='mp3')
    print(f"Successfully created mashup: {output_file}")


def create_zip(file_path, zip_path):
    """Create a zip file containing the mashup."""
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        zipf.write(file_path, os.path.basename(file_path))
    print(f"Created zip file: {zip_path}")


def send_email(recipient_email, zip_file_path, singer_name):
    """Send email with zip file attachment."""
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_USER
        msg['To'] = recipient_email
        msg['Subject'] = f'Your {singer_name} Mashup is Ready!'
        
        body = f"""
        <html>
        <body>
            <h2>Your Mashup is Ready!</h2>
            <p>Hello,</p>
            <p>Your mashup for <strong>{singer_name}</strong> has been created successfully!</p>
            <p>Please find the attached zip file containing your mashup.</p>
            <br>
            <p>Enjoy your music!</p>
            <p><i>This is an automated email. Please do not reply.</i></p>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(body, 'html'))
        
        # Attach the zip file
        with open(zip_file_path, 'rb') as attachment:
            part = MIMEBase('application', 'zip')
            part.set_payload(attachment.read())
            encoders.encode_base64(part)
            part.add_header('Content-Disposition', f'attachment; filename={os.path.basename(zip_file_path)}')
            msg.attach(part)
        
        # Send email
        server = smtplib.SMTP(EMAIL_HOST, EMAIL_PORT)
        server.starttls()
        server.login(EMAIL_USER, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        
        print(f"Email sent successfully to {recipient_email}")
        return True
        
    except Exception as e:
        print(f"Error sending email: {e}")
        return False


def process_mashup(singer_name, num_videos, duration, email):
    """Background task to process mashup and send email."""
    temp_dir = None
    try:
        # Create temporary directory
        temp_dir = f'temp_{email.replace("@", "_").replace(".", "_")}'
        os.makedirs(temp_dir, exist_ok=True)
        
        print(f"\n{'='*60}")
        print(f"Processing mashup for {singer_name}")
        print(f"{'='*60}\n")
        
        # Step 1: Download videos
        video_files = download_videos(singer_name, num_videos, temp_dir)
        
        if not video_files:
            print("Error: No videos were downloaded")
            return
        
        # Step 2: Convert to audio
        audio_files = convert_to_audio(video_files, temp_dir)
        
        if not audio_files:
            print("Error: No audio files were created")
            return
        
        # Step 3: Cut audio
        cut_files = cut_audio(audio_files, duration, temp_dir)
        
        if not cut_files:
            print("Error: No audio files were cut")
            return
        
        # Step 4: Merge audio
        output_file = os.path.join(temp_dir, f'{singer_name.replace(" ", "_")}_mashup.mp3')
        merge_audio(cut_files, output_file)
        
        # Step 5: Create zip file
        zip_file = os.path.join(temp_dir, f'{singer_name.replace(" ", "_")}_mashup.zip')
        create_zip(output_file, zip_file)
        
        # Step 6: Send email
        send_email(email, zip_file, singer_name)
        
        print(f"\n{'='*60}")
        print("Mashup process completed successfully!")
        print(f"{'='*60}\n")
        
    except Exception as e:
        print(f"Error in mashup process: {e}")
        
    finally:
        # Cleanup temporary directory
        if temp_dir and os.path.exists(temp_dir):
            try:
                shutil.rmtree(temp_dir)
                print("Cleaned up temporary files")
            except Exception as e:
                print(f"Warning: Could not clean up temporary files: {e}")


def validate_email_config():
    """Check if email configuration is set."""
    if not EMAIL_USER or not EMAIL_PASSWORD:
        return False
    return True


@app.route('/', methods=['GET', 'POST'])
def index():
    """Main page with form."""
    if request.method == 'POST':
        # Check email configuration
        if not validate_email_config():
            flash('Email service is not configured. Please contact the administrator.', 'error')
            return redirect(url_for('index'))
        singer_name = request.form.get('singer_name', '').strip()
        num_videos = request.form.get('num_videos', '').strip()
        duration = request.form.get('duration', '').strip()
        email = request.form.get('email', '').strip()
        
        # Validation
        errors = []
        
        if not singer_name:
            errors.append('Singer name is required')
        
        if not num_videos:
            errors.append('Number of videos is required')
        else:
            try:
                num_videos = int(num_videos)
                if num_videos < 10:
                    errors.append('Number of videos must be at least 10')
            except ValueError:
                errors.append('Number of videos must be a valid number')
        
        if not duration:
            errors.append('Duration is required')
        else:
            try:
                duration = int(duration)
                if duration < 20:
                    errors.append('Duration must be at least 20 seconds')
            except ValueError:
                errors.append('Duration must be a valid number')
        
        if not email:
            errors.append('Email is required')
        elif not validate_email(email):
            errors.append('Email format is invalid')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return redirect(url_for('index'))
        
        # Start background processing
        flash(f'Processing your mashup for {singer_name}. You will receive an email at {email} once it\'s ready!', 'success')
        
        # Run in background thread
        thread = threading.Thread(target=process_mashup, args=(singer_name, num_videos, duration, email))
        thread.daemon = True
        thread.start()
        
        return redirect(url_for('index'))
    
    return render_template('index.html')


if __name__ == '__main__':
    app.run(debug=True, port=5000)
