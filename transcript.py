# import os
# import re
# import tempfile

# from youtube_transcript_api import (
#     NoTranscriptFound,
#     TranscriptsDisabled,
#     YouTubeTranscriptApi,
# )


# def get_video_id(url):
#     match = re.search(r"(?:v=|youtu\.be/|shorts/|live/)([\w-]{11})", url)
#     if not match:
#         raise SystemExit("That does not look like a YouTube video link.")
#     return match.group(1)


# def text_from_captions(video_id):
#     captions = list(YouTubeTranscriptApi().list(video_id))
#     if not captions:
#         return None
#     captions.sort(key=lambda c: not c.language_code.startswith("en"))  # English first
#     return " ".join(line.text for line in captions[0].fetch())


# def text_from_speech(video_id):
#     # Imported here so videos with captions stay fast
#     import yt_dlp
#     from faster_whisper import WhisperModel

#     with tempfile.TemporaryDirectory() as folder:  # audio is deleted afterwards
#         options = {
#             "format": "bestaudio/best",
#             "outtmpl": os.path.join(folder, "audio.%(ext)s"),
#         }
#         with yt_dlp.YoutubeDL(options) as ydl:
#             info = ydl.extract_info(f"https://www.youtube.com/watch?v={video_id}")
#             path = ydl.prepare_filename(info)

#         # "small" is a good balance. Use "base" if it is too slow.
#         model = WhisperModel("small", device="cpu", compute_type="int8")
#         segments, _ = model.transcribe(path)
#         return " ".join(segment.text.strip() for segment in segments)


# def main():
#     video_id = get_video_id(input("Paste a YouTube link: "))

#     try:
#         text = text_from_captions(video_id)
#     except (TranscriptsDisabled, NoTranscriptFound):
#         text = None

#     if not text:
#         print("No captions found. Listening to the audio instead (this can take a while)...")
#         text = text_from_speech(video_id)

#     with open("transcript.txt", "w", encoding="utf-8") as f:
#         f.write(text)
#     print(text)


# if __name__ == "__main__":
#     main()

import re
from youtube_transcript_api import YouTubeTranscriptApi


def extract_video_id(url: str):
    match = re.search(r"(?:v=|youtu\.be/|embed/|shorts/)([a-zA-Z0-9_-]{11})", url)
    return match.group(1) if match else None


def main():
    url = input("Paste a YouTube URL: ").strip()
    vid = extract_video_id(url)

    if vid is None:
        print("Could not find a video ID in that URL.")
        return

    api = YouTubeTranscriptApi()
    fetched = api.fetch(vid)

    lines = []
    for snippet in fetched:
        lines.append(snippet.text)

    filename = f"{vid}.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(" ".join(lines))

    print(f"Saved {len(lines)} lines to {filename}")


if __name__ == "__main__":
    main()