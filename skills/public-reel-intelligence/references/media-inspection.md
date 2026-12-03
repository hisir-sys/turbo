# Local video inspection helper

`scripts/inspect_media.py` is bundled with this skill. It processes a local video file already supplied by the user; it does not fetch or download a URL.

## Requirements

- Python 3.10+
- FFmpeg and FFprobe available on PATH
- Optional OCR: Tesseract OCR available on PATH
- Optional speech transcription: `pip install -r requirements-media.txt`

## Run

```bash
python scripts/inspect_media.py ./input.mp4 --output ./video-analysis --interval 2 --max-frames 180 --transcribe
```

Outputs:

- `media-report.json`: metadata, frame index, OCR text, audio and transcript status
- `frames/`: sampled JPEG frames named with timestamps
- `audio-16khz-mono.wav`: extracted mono audio when the source has an audio stream
- `transcript.txt`: timestamped speech text when optional transcription is installed and requested

Use `--no-ocr` to skip OCR. Use `--model` to select a faster-whisper model and `--device cuda` when a compatible CUDA setup is available.

Frame sampling is periodic and capped; it cannot guarantee every moment is captured. OCR and ASR are fallible and require human/source verification. For large videos, choose a reasonable frame interval and output location with sufficient disk space.
