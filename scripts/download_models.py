import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODELS = {
    "translation": (
        "facebook/nllb-200-distilled-600M",
        ROOT / "models" / "nllb-200-distilled-600M",
    ),
    "speech": (
        "Systran/faster-whisper-small",
        ROOT / "models" / "faster-whisper-small",
    ),
}


def main():
    parser = argparse.ArgumentParser(
        description="Download AIបកប្រែរ models for offline use."
    )
    parser.add_argument(
        "--translation",
        action="store_true",
        help="Download the NLLB Khmer-English translation model.",
    )
    parser.add_argument(
        "--speech",
        action="store_true",
        help="Download the Whisper speech recognition model.",
    )
    args = parser.parse_args()
    selected = [
        key for key in MODELS if getattr(args, key)
    ] or list(MODELS)

    try:
        from huggingface_hub import snapshot_download
    except ImportError as error:
        raise SystemExit(
            "Install app dependencies first: pip install -r requirements.txt"
        ) from error

    for key in selected:
        repository, destination = MODELS[key]
        destination.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {repository} to {destination} …")
        snapshot_download(
            repo_id=repository,
            local_dir=str(destination),
            ignore_patterns=["*.h5", "*.msgpack", "*.ot"],
        )
        print(f"Ready: {key}")


if __name__ == "__main__":
    main()
