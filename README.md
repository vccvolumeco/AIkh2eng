# AIបកប្រែរ

AIបកប្រែរ is a free, local-first Khmer ↔ English translator. Text translation, speech recognition, and audio/video subtitle translation run on your computer after you download the model files. Media is processed temporarily and removed after each job.

## What works

- Khmer ↔ English text translation with a local NLLB model.
- Khmer or English speech transcription from audio and video using local Whisper.
- Translation of timestamped speech segments and download as an `.srt` subtitle file.
- A responsive browser interface served only from `127.0.0.1`.
- No cloud API keys, uploads, account, or telemetry.

The current release exports translated subtitles; it does not generate dubbed speech or burn subtitles into a video.

## Requirements

- Windows, macOS, or Linux.
- Python 3.11 recommended.
- FFmpeg installed and available on `PATH` for audio/video processing.
- Several GB of free disk space for the models and dependencies. CPU inference works; a compatible NVIDIA GPU can improve speed.
- An internet connection for the one-time dependency and model downloads. Translation and transcription run offline after setup.

## Install and run

From the repository folder, in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts\download_models.py
python -m app
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Keep the terminal open while using the app. Stop the local server with `Ctrl+C`.

If PowerShell prevents environment activation, run commands through `.venv\Scripts\python.exe` instead.

Models can be downloaded separately:

```powershell
python scripts\download_models.py --translation
python scripts\download_models.py --speech
```

`AIKH2ENG_TRANSLATION_MODEL` and `AIKH2ENG_SPEECH_MODEL` can point to existing local model directories. The app does not fetch models automatically at startup.

## Privacy and model licenses

The server binds to loopback only. Uploaded media is written to a temporary file for processing and deleted when the request finishes. Model files remain in `models/` and are excluded from Git.

The NLLB-200 model is distributed under CC-BY-NC 4.0 and is restricted to non-commercial use; review the model card and license before use. Whisper model files have their own licensing terms. The application code does not change those terms. “Free” here means no application subscription or remote translation API; model license restrictions still apply.

## Development and tests

```powershell
python -m unittest discover -s tests -v
python -m compileall app scripts tests
```

## Current limitations

- Translation and transcription quality depends on the selected models, recording quality, accents, and context. Review important translations before relying on them.
- Speech output/dubbing and video rendering are not implemented yet.
- This initial release processes one uploaded file at a time; it does not watch folders or run unattended batch jobs.
