import re
from fastapi import FastAPI
from pydantic import BaseModel
import yt_dlp
from fastapi.staticfiles  import StaticFiles
from groq import Groq
import os 
import json
import tempfile 
import glob 
import subprocess
from fastapi.responses import RedirectResponse
from transcript import extract_video_id
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import IpBlocked, RequestBlocked, NoTranscriptFound, TranscriptsDisabled

client=Groq()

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

    
def fetch_with_groq(vid:str):
    with tempfile.TemporaryDirectory() as tmp:
        ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(tmp, "audio.%(ext)s"),
        "quiet": True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([f"https://www.youtube.com/watch?v={vid}"])
        downloaded=glob.glob(os.path.join(tmp,"audio.*"))[0] #glob find file by patter & os.path.join here it build path
        compressed=os.path.join(tmp,'audio.flac') # build path for file and store it that is mono 16khz flac.the output will be written here 
        subprocess.run(
        ["ffmpeg", "-y", "-i", downloaded, "-vn", "-ac", "1",
        "-ar", "16000", "-c:a", "flac", compressed],
        check=True,
        capture_output=True,
        )
        max_bytes=25 * 1024 * 1024 #in byte to change to byte first gb then mb then kb then byte
        if os.path.getsize(compressed) <= max_bytes:
            chunks=[compressed]
        else:
            pattern=os.path.join(tmp,"chunk_%03d.flac")
            subprocess.run(
                ["ffmpeg","-y","-i",compressed,"-f","segment","-segment_time","600","-c","copy",pattern],
                check=True,
                capture_output=True, 
            )
            chunks=sorted(glob.glob(os.path.join(tmp,"chunk_*.flac")))
        parts=[]
        for chunk in chunks:
            with open(chunk,"rb") as audio:
                result=client.audio.transcriptions.create(
                    file=audio,
                    model='whisper-large-v3-turbo',
                    response_format='text', 
                )
            parts.append(result.text if hasattr(result,"text") else result)
        return " ".join(parts)    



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
    except ( IpBlocked, RequestBlocked, NoTranscriptFound, TranscriptsDisabled):
        text = fetch_with_ytdlp(vid)
        if text is None:
            text=fetch_with_groq(vid)
        if text is None:
            return {"error": "Sorry :( Could not transcribe this video"}
        return {"transcript": text} 