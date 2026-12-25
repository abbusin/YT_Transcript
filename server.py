from fastapi import FastAPI
from pydantic import BaseModel

from transcript import extract_video_id

from youtube_transcript_api import YouTubeTranscriptApi

app = FastAPI()


class TranscriptRequest(BaseModel):
    url: str


@app.post("/transcript")
def get_transcript(req: TranscriptRequest):
    vid = extract_video_id(req.url)
    if vid is None:
        return {"error": "could not find a video ID"}

    api = YouTubeTranscriptApi()
    fetched = api.fetch(vid)
    text = " ".join(snippet.text for snippet in fetched)
    return {"transcript": text}