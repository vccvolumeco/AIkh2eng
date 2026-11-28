import os
from pathlib import Path
from threading import Lock


MODEL_PATH = Path(
    os.environ.get(
        "AIKH2ENG_TRANSLATION_MODEL",
        Path(__file__).resolve().parents[1]
        / "models"
        / "nllb-200-distilled-600M",
    )
)
LANGUAGE_CODES = {
    "km": "khm_Khmr",
    "en": "eng_Latn",
}


class ModelNotInstalledError(RuntimeError):
    pass


class LocalTranslator:
    def __init__(self):
        self._model = None
        self._tokenizer = None
        self._torch = None
        self._device = None
        self._lock = Lock()

    @property
    def is_installed(self):
        return (MODEL_PATH / "config.json").is_file()

    def translate(self, text, source, target):
        if source not in LANGUAGE_CODES or target not in LANGUAGE_CODES:
            raise ValueError("Choose Khmer or English as the source and target.")
        if source == target:
            raise ValueError("Source and target languages must be different.")
        text = text.strip()
        if not text:
            raise ValueError("Enter text to translate.")
        if len(text) > 5000:
            raise ValueError("Text must be 5,000 characters or fewer.")

        with self._lock:
            self._load()
            self._tokenizer.src_lang = LANGUAGE_CODES[source]
            inputs = self._tokenizer(
                text,
                return_tensors="pt",
                truncation=False,
            )
            if inputs["input_ids"].shape[1] > 512:
                raise ValueError(
                    "This text is too long for one translation (maximum 512 model tokens). "
                    "Split it into shorter passages."
                )
            inputs = inputs.to(self._device)
            with self._torch.inference_mode():
                output = self._model.generate(
                    **inputs,
                    forced_bos_token_id=self._tokenizer.convert_tokens_to_ids(
                        LANGUAGE_CODES[target]
                    ),
                    max_new_tokens=512,
                )
            return self._tokenizer.batch_decode(
                output, skip_special_tokens=True
            )[0].strip()

    def _load(self):
        if self._model is not None:
            return
        if not self.is_installed:
            raise ModelNotInstalledError(
                "The local translation model is not installed. "
                "Run: python scripts/download_models.py --translation"
            )
        try:
            import torch
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        except ImportError as error:
            raise ModelNotInstalledError(
                "Translation dependencies are missing. Run: pip install -r requirements.txt"
            ) from error

        self._torch = torch
        self._device = "cuda" if torch.cuda.is_available() else "cpu"
        self._tokenizer = AutoTokenizer.from_pretrained(
            str(MODEL_PATH), local_files_only=True
        )
        self._model = AutoModelForSeq2SeqLM.from_pretrained(
            str(MODEL_PATH), local_files_only=True
        ).to(self._device)
        self._model.eval()


translator = LocalTranslator()
