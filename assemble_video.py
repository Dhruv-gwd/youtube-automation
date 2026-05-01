import sys
import os
import subprocess

save_dir = "C:/Users/dhruv/.n8n-files"
MIN_DURATION = 30.0

def get_audio_duration(audio_path):
    result = subprocess.run(
        ['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration',
         '-of', 'csv=p=0', audio_path],
        capture_output=True, text=True
    )
    try:
        return float(result.stdout.strip())
    except:
        return 30.0

def create_video():
    audio_path = f"{save_dir}/voiceover.mp3"

    if not os.path.exists(audio_path):
        print("ERROR: voiceover.mp3 not found")
        sys.exit(1)

    images = []
    for i in range(5):
        img_path = f"{save_dir}/img_{i}.jpg"
        if os.path.exists(img_path):
            images.append(img_path)
            print(f"Found: img_{i}.jpg")
        else:
            print(f"Missing: img_{i}.jpg")

    if len(images) == 0:
        print("ERROR: No images found")
        sys.exit(1)

    audio_duration = get_audio_duration(audio_path)
    print(f"Audio duration: {audio_duration:.1f}s")

    # Use full audio duration, minimum 30 seconds
    total_duration = max(audio_duration, MIN_DURATION)
    per_image = total_duration / len(images)

    # Each image shows minimum 5 seconds
    if per_image < 5.0:
        per_image = 5.0
        total_duration = per_image * len(images)

    print(f"Total video: {total_duration:.1f}s, per image: {per_image:.1f}s")

    effects = [
        "zoompan=z='min(zoom+0.0008,1.3)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920",
        "zoompan=z='1.2':x='if(lte(on,1),0,x+0.8)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920",
        "zoompan=z='if(lte(on,1),1.3,max(1.001,zoom-0.0008))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920",
        "zoompan=z='1.2':x='if(lte(on,1),iw/4,x-0.8)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920",
        "zoompan=z='min(zoom+0.0008,1.3)':x='iw/2-(iw/zoom/2)':y='ih-(ih/zoom)':d={frames}:s=1080x1920",
    ]

    clip_files = []
    for i, img in enumerate(images):
        clip_path = f"{save_dir}/clip_{i}.mp4"
        frames = int(per_image * 25)
        effect = effects[i % len(effects)].replace('{frames}', str(frames))

        cmd = [
            'ffmpeg', '-y',
            '-loop', '1',
            '-i', img,
            '-vf', f"scale=3840:2160,{effect},setsar=1",
            '-c:v', 'libx264',
            '-t', str(per_image),
            '-pix_fmt', 'yuv420p',
            '-r', '25',
            clip_path
        ]
        print(f"Creating clip {i+1}/{len(images)} ({per_image:.1f}s)...")
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"Error: {result.stderr[-300:]}")
            sys.exit(1)
        clip_files.append(clip_path)
        print(f"Clip {i+1} done")

    concat_file = f"{save_dir}/concat.txt"
    with open(concat_file, 'w') as f:
        for clip in clip_files:
            f.write(f"file '{clip}'\n")

    merged_path = f"{save_dir}/merged.mp4"
    cmd = [
        'ffmpeg', '-y',
        '-f', 'concat',
        '-safe', '0',
        '-i', concat_file,
        '-c', 'copy',
        merged_path
    ]
    print("Merging clips...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Merge error: {result.stderr[-300:]}")
        sys.exit(1)

    output_path = f"{save_dir}/final_video.mp4"
    cmd = [
        'ffmpeg', '-y',
        '-i', merged_path,
        '-i', audio_path,
        '-c:v', 'copy',
        '-c:a', 'aac',
        '-shortest',
        output_path
    ]
    print("Adding audio...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Audio error: {result.stderr[-300:]}")
        sys.exit(1)

    for clip in clip_files:
        try:
            os.remove(clip)
        except:
            pass
    try:
        os.remove(merged_path)
        os.remove(concat_file)
    except:
        pass

    final_dur = get_audio_duration(output_path)
    print(f"SUCCESS: Video saved - {final_dur:.1f} seconds long")

create_video()