import os
from pathlib import Path
from threading import Lock


MODEL_PATH = Path(
    os.environ.get(
        "AIKH2ENG_SPEECH_MODEL",
        Path(__file__).resolve().parents[1] / "models" / "faster-whisper-small",
    )
)


class SpeechModelNotInstalledError(RuntimeError):
    pass


class LocalSpeechRecognizer:
    def __init__(self):
        self._model = None
        self._lock = Lock()

    @property
    def is_installed(self):
        return (MODEL_PATH / "model.bin").is_file()

    def transcribe(self, audio_path, language):
        if language not in ("km", "en"):
            raise ValueError("Choose Khmer or English as the source language.")
        with self._lock:
            model = self._load()
            segments, _ = model.transcribe(
                str(audio_path),
                language=language,
                beam_size=5,
                vad_filter=True,
            )
            return [
                {
                    "start": max(0.0, float(segment.start)),
                    "end": max(0.0, float(segment.end)),
                    "text": segment.text.strip(),
                }
                for segment in segments
                if segment.text.strip()
            ]

    def _load(self):
        if self._model is not None:
            return self._model
        if not self.is_installed:
            raise SpeechModelNotInstalledError(
                "The local speech model is not installed. "
                "Run: python scripts/download_models.py --speech"
            )
        try:
            from faster_whisper import WhisperModel
        except ImportError as error:
            raise SpeechModelNotInstalledError(
                "Speech dependencies are missing. Run: pip install -r requirements.txt"
            ) from error

        self._model = WhisperModel(
            str(MODEL_PATH),
            device="auto",
            compute_type="int8",
            local_files_only=True,
        )
        return self._model


speech_recognizer = LocalSpeechRecognizer()
