import shutil
import subprocess
import tempfile
from pathlib import Path

from app.speech import speech_recognizer
from app.translator import translator


ALLOWED_EXTENSIONS = {
    ".aac",
    ".flac",
    ".m4a",
    ".mkv",
    ".mov",
    ".mp3",
    ".mp4",
    ".ogg",
    ".wav",
    ".webm",
}


def translate_media(input_path, source, target):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError(
            "FFmpeg is required for audio/video files. Install FFmpeg and add it to PATH."
        )

    with tempfile.TemporaryDirectory(prefix="aikh2eng-") as temp_dir:
        audio_path = Path(temp_dir) / "audio.wav"
        try:
            subprocess.run(
                [
                    ffmpeg,
                    "-nostdin",
                    "-v",
                    "error",
                    "-y",
                    "-protocol_whitelist",
                    "file,pipe",
                    "-i",
                    str(input_path),
                    "-vn",
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-f",
                    "wav",
                    str(audio_path),
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=1800,
            )
        except subprocess.CalledProcessError as error:
            detail = error.stderr.strip()[-500:] or "Unsupported or damaged media."
            raise ValueError("Could not read this media file: " + detail) from error
        except subprocess.TimeoutExpired as error:
            raise ValueError("Media audio extraction timed out.") from error

        transcript = speech_recognizer.transcribe(audio_path, source)
        results = []
        for segment in transcript:
            results.append(
                {
                    **segment,
                    "translation": translator.translate(
                        segment["text"], source, target
                    ),
                }
            )
        return results


def format_srt_timestamp(seconds):
    milliseconds = max(0, round(seconds * 1000))
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    whole_seconds, milliseconds = divmod(remainder, 1000)
    return (
        f"{hours:02}:{minutes:02}:{whole_seconds:02},"
        f"{milliseconds:03}"
    )


def build_srt(segments):
    blocks = []
    for index, segment in enumerate(segments, start=1):
        text = segment["translation"].replace("\r", " ").replace("\n", " ")
        blocks.append(
            f"{index}\n"
            f"{format_srt_timestamp(segment['start'])} --> "
            f"{format_srt_timestamp(segment['end'])}\n"
            f"{text}"
        )
    return "\n\n".join(blocks) + ("\n" if blocks else "")
