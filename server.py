import re
from fastapi import FastAPI
from pydantic import BaseModel
import yt_dlp
from fastapi.staticfiles  import StaticFiles

from fastapi.responses import RedirectResponse
from transcript import extract_video_id
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import IpBlocked, RequestBlocked

app = FastAPI()
def clean_caption(text: str) -> str:
    text = re.sub(r"\([^)]*\)", "", text)      # remove (clock ticking)
    text = re.sub(r"\[[^\]]*\]", "", text)     # remove [Music]
    text = text.replace("♪", "")               # remove music notes
    return text.strip()
@app.get("/")
def root():
    return RedirectResponse("/static/index.html")
app.mount("/static", StaticFiles(directory="static"), name="static")

class TranscriptRequest(BaseModel):
    url: str


def parse_vtt(vtt: str) -> str:
    lines = []
    for line in vtt.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith(("WEBVTT", "NOTE", "Kind:", "Language:")):
            continue
        if "-->" in line:
            continue
        if line.isdigit():
            continue
        line = clean_caption(line)
        if line:
            lines.append(line)
    return " ".join(lines)


def fetch_with_ytdlp(vid: str):
    ydl_opts = {
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["en"],
        "subtitlesformat": "vtt",
        "quiet": True,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(
                f"https://www.youtube.com/watch?v={vid}", download=False
            )
            subs = info.get("requested_subtitles") or {}
            en = subs.get("en")
            if not en:
                return None
            vtt_text = ydl.urlopen(en["url"]).read().decode("utf-8", errors="ignore")
        return parse_vtt(vtt_text)
    except Exception:
        return None


@app.post("/transcript")
def get_transcript(req: TranscriptRequest):
    vid = extract_video_id(req.url)
    if vid is None:
        return {"error": "could not find a video ID"}

    try:
        api = YouTubeTranscriptApi()
        fetched = api.fetch(vid)
        text = " ".join(
            cleaned for snippet in fetched
            if (cleaned := clean_caption(snippet.text))
        )
        return {"transcript": text}
    except (IpBlocked, RequestBlocked):
        text = fetch_with_ytdlp(vid)
        if text is None:
            return {"error": "no English subtitles available"}
        return {"transcript": text}