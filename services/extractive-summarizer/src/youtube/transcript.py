from youtube_transcript_api import YouTubeTranscriptApi
from dotenv import load_dotenv
import os
from youtube_transcript_api import YouTubeTranscriptApi, WebshareProxyConfig

load_dotenv()

proxy_username = os.getenv("PROXY_USERNAME")
proxy_password = os.getenv("PROXY_PASSWORD")

def fetch_transcript(video_id: str) -> str:
    """
    Return transcript text as a single string for a YouTube video id.

    """
    try:
            ytt = YouTubeTranscriptApi(
                 proxy_config=WebshareProxyConfig(
            proxy_username=proxy_username,
            proxy_password=proxy_password,
    )
            )
            transcript = ytt.fetch(video_id)

            texts = []
            for item in transcript:
                if isinstance(item, dict) and 'text' in item:
                    texts.append(item['text'])
                else:

                    texts.append(getattr(item, "text", str(item)))
            return " ".join(texts)
    except Exception :
            return "No transcript available"
