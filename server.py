from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import subprocess
import os
import requests
import random

SAVE_DIR = "C:/Users/dhruv/.n8n-files"
PEXELS_KEY = "h8veSLMEopajA4AK9tp1kFgz5EQd6XiDpcIxDvJEZhJn4uJ7ny2XOJGR"

def run_tts(script):
    script = script.replace('"', "'").replace('\n', ' ').replace('\r', ' ')
    output = f"{SAVE_DIR}/voiceover.mp3"
    if os.path.exists(output):
        os.remove(output)
    cmd = f'edge-tts --text "{script}" --voice "en-US-GuyNeural" --rate=-10% --pitch=-5Hz --write-media "{output}"'
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.returncode == 0:
        print("TTS done")
        return "TTS done"
    else:
        print(f"TTS error: {r.stderr}")
        return f"TTS error: {r.stderr}"

def run_download_images(keywords, pexels_key):
    for i in range(10):
        old = f"{SAVE_DIR}/img_{i}.jpg"
        if os.path.exists(old):
            os.remove(old)
            print(f"Deleted old img_{i}.jpg")

    downloaded = 0
    for i, keyword in enumerate(keywords):
        success = False
        attempts = [
            keyword,
            ' '.join(keyword.split()[:2]),
            keyword.split()[0],
            'dramatic dark scene',
            'mystery suspense'
        ]
        for attempt in attempts:
            if success:
                break
            try:
                page = random.randint(1, 5)
                resp = requests.get(
                    "https://api.pexels.com/v1/search",
                    headers={"Authorization": pexels_key},
                    params={
                        "query": attempt,
                        "per_page": 15,
                        "page": page,
                        "orientation": "portrait"
                    },
                    timeout=15
                )
                if resp.status_code == 200:
                    photos = resp.json().get("photos", [])
                    if photos:
                        photo = random.choice(photos)
                        img_url = photo["src"]["large2x"]
                        img_resp = requests.get(
                            img_url,
                            headers={"User-Agent": "Mozilla/5.0"},
                            timeout=30
                        )
                        if img_resp.status_code == 200:
                            with open(f"{SAVE_DIR}/img_{i}.jpg", "wb") as f:
                                f.write(img_resp.content)
                            downloaded += 1
                            success = True
                            print(f"Downloaded img_{i}.jpg using: {attempt}")
                        else:
                            print(f"Image download failed: {img_resp.status_code}")
                    else:
                        print(f"No photos for: {attempt}")
                else:
                    print(f"Pexels error: {resp.status_code}")
            except Exception as e:
                print(f"Error for '{attempt}': {e}")

        if not success:
            print(f"Failed all attempts for image {i}")

    return f"Downloaded {downloaded} of {len(keywords)} images"

def run_make_video():
    old = f"{SAVE_DIR}/final_video.mp4"
    if os.path.exists(old):
        os.remove(old)
        print("Deleted old video")

    cmd = f'python "{SAVE_DIR}/assemble_video.py"'
    r = subprocess.run(
        cmd,
        shell=True,
        capture_output=True,
        text=True,
        timeout=600
    )
    if r.returncode == 0:
        print("Video done")
        print(r.stdout)
        return "Video done"
    else:
        print(f"Video error: {r.stderr}")
        print(f"Video stdout: {r.stdout}")
        return f"Video error: {r.stderr} {r.stdout}"

def run_upload(topic, description):
    topic = topic.lstrip('=').strip().replace('"', "'")
    description = description.replace('"', "'").replace('\n', ' ').replace('\r', ' ')
    cmd = f'python "{SAVE_DIR}/upload_youtube.py" "{topic}" "{description}"'
    r = subprocess.run(
        cmd,
        shell=True,
        capture_output=True,
        text=True,
        timeout=300
    )
    if r.returncode == 0:
        print(f"Upload done: {r.stdout}")
        return r.stdout
    else:
        print(f"Upload error: {r.stderr}")
        return f"Upload error: {r.stderr}"

def run_save_topic(topic):
    topic = topic.lstrip('=').strip()
    filepath = f"{SAVE_DIR}/topics_used.json"
    try:
        with open(filepath, 'r') as f:
            topics = json.load(f)
    except:
        topics = []
    if topic not in topics:
        topics.append(topic)
    with open(filepath, 'w') as f:
        json.dump(topics, f, indent=2)
    print(f"Saved topic: {topic}")
    return f"Saved: {topic}"

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length = int(self.headers['Content-Length'])
            body = json.loads(self.rfile.read(length))
            action = body.get('action')
            result = ""

            print(f"\n--- Action: {action} ---")

            if action == "tts":
                script = body.get('script', '')
                result = run_tts(script)

            elif action == "download_images":
                keywords = body.get('keywords', [])
                pexels_key = body.get('pexels_key', PEXELS_KEY)
                if isinstance(keywords, str):
                    keywords = [k.strip() for k in keywords.split(',')]
                result = run_download_images(keywords, pexels_key)

            elif action == "make_video":
                result = run_make_video()

            elif action == "upload_youtube":
                topic = body.get('topic', 'Amazing Story')
                description = body.get('description', '#shorts #viral')
                result = run_upload(topic, description)

            elif action == "save_topic":
                topic = body.get('topic', '')
                result = run_save_topic(topic)

            else:
                result = f"Unknown action: {action}"

            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"result": result}).encode())

        except Exception as e:
            print(f"Server error: {e}")
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())

    def log_message(self, format, *args):
        print(f"Request: {args[0]}")

print("=" * 40)
print("Server running on http://0.0.0.0:8765")
print("=" * 40)
HTTPServer(('0.0.0.0', 8765), Handler).serve_forever()