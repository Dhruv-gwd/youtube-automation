import sys
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from googleapiclient.http import MediaFileUpload

save_dir = "C:/Users/dhruv/.n8n-files"
title = sys.argv[1].lstrip('=').strip() if len(sys.argv) > 1 else "Amazing Story"
description = sys.argv[2] if len(sys.argv) > 2 else "Amazing story! #shorts #viral"

creds = Credentials.from_authorized_user_file(
    f'{save_dir}/youtube_token.json',
    scopes=['https://www.googleapis.com/auth/youtube.upload']
)
youtube = build('youtube', 'v3', credentials=creds)

request = youtube.videos().insert(
    part="snippet,status",
    body={
        "snippet": {
            "title": f"{title} #shorts",
            "description": description,
            "tags": ["shorts", "viral", "facts", "story", "mystery", title],
            "categoryId": "22",
            "defaultLanguage": "en"
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False
        }
    },
    media_body=MediaFileUpload(
        f"{save_dir}/final_video.mp4",
        chunksize=-1,
        resumable=True
    )
)
response = request.execute()
print(f"Uploaded! Video ID: {response['id']}")
print(f"Title: {title}")