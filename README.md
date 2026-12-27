# Video to Text

Get the text of a YouTube video.

## Browser extension

1. On GitHub, click **Code > Download ZIP** and unzip it.
2. Open `chrome://extensions` and turn on **Developer mode**.
3. Click **Load unpacked** and choose the `video-to-text` folder.

## Python script

Run `pip install -U youtube-transcript-api "yt-dlp[default]" faster-whisper`,
then `python transcript.py`. Videos without captions also need Deno.
