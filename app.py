import os
import time
import requests
import subprocess
from flask import Flask, request, send_file, jsonify
from tempfile import NamedTemporaryFile

app = Flask(__name__)

def download_file(url, extension):
    """Downloads a file from a URL to a temporary file."""
    response = requests.get(url, stream=True)
    response.raise_for_status()
    temp_file = NamedTemporaryFile(suffix=extension, delete=False)
    with open(temp_file.name, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
    return temp_file.name

def render_video_ffmpeg(image_path, audio_path, output_path):
    """Renders video using FFmpeg."""
    cmd = [
        'ffmpeg',
        '-loop', '1',
        '-i', image_path,
        '-i', audio_path,
        '-c:v', 'libx264',
        '-tune', 'stillimage',
        '-c:a', 'aac',
        '-b:a', '192k',
        '-pix_fmt', 'yuv420p',
        '-shortest',
        '-y',
        output_path
    ]
    subprocess.run(cmd, check=True)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"}), 200

@app.route('/render', methods=['POST'])
def render():
    data = request.json
    image_url = data.get('image_url')
    audio_url = data.get('audio_url')

    if not image_url or not audio_url:
        return jsonify({"error": "Missing image_url or audio_url"}), 400

    image_path = None
    audio_path = None
    output_video_path = None

    try:
        # 1. Download Assets
        image_path = download_file(image_url, '.png')
        audio_path = download_file(audio_url, '.mp3')
        
        # 2. Render Video
        output_video_path = f"/tmp/render_{int(time.time())}.mp4"
        render_video_ffmpeg(image_path, audio_path, output_video_path)

        # 3. Return Video File
        return send_file(output_video_path, mimetype='video/mp4')

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
    finally:
        # Cleanup temp files
        if image_path and os.path.exists(image_path):
            os.remove(image_path)
        if audio_path and os.path.exists(audio_path):
            os.remove(audio_path)
        # Note: We don't delete output_video_path immediately because send_file needs it. 
        # In a production app, you'd use a background task or write to a cloud bucket.

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
