from pathlib import Path
import logging
from urllib.parse import urlparse
import tempfile

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware

from app.media import ALLOWED_EXTENSIONS, translate_media
from app.speech import (
    SpeechModelNotInstalledError,
    speech_recognizer,
)
from app.translator import (
    ModelNotInstalledError,
    translator,
)


ROOT = Path(__file__).resolve().parents[1]
STATIC_DIR = ROOT / "static"
MAX_UPLOAD_BYTES = 500 * 1024 * 1024
logger = logging.getLogger(__name__)

app = FastAPI(title="AIបកប្រែរ", docs_url=None, redoc_url=None)


class LocalOriginMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.url.path.startswith("/api/"):
            host = urlparse("//" + request.headers.get("host", "")).hostname
            host = (host or "").lower()
            if host not in {"127.0.0.1", "localhost", "::1"}:
                return JSONResponse(
                    {"detail": "Local access only."}, status_code=403
                )
            origin = request.headers.get("origin")
            if origin and urlparse(origin).hostname != host:
                return JSONResponse(
                    {"detail": "Cross-origin request denied."}, status_code=403
                )
            content_length = request.headers.get("content-length")
            if request.url.path == "/api/media" and content_length:
                try:
                    if int(content_length) > MAX_UPLOAD_BYTES + 2 * 1024 * 1024:
                        return JSONResponse(
                            {"detail": "Media files must be 500 MB or smaller."},
                            status_code=413,
                        )
                except ValueError:
                    return JSONResponse(
                        {"detail": "Invalid Content-Length header."},
                        status_code=400,
                    )
        return await call_next(request)


app.add_middleware(LocalOriginMiddleware)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class TranslationRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    source: str
    target: str


@app.get("/")
async def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/status")
async def status():
    return {
        "translation_model": translator.is_installed,
        "speech_model": speech_recognizer.is_installed,
    }


@app.post("/api/translate")
async def translate(request: TranslationRequest):
    try:
        result = await run_in_threadpool(
            translator.translate, request.text, request.source, request.target
        )
        return {"translation": result}
    except (ValueError, ModelNotInstalledError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        logger.exception("Unexpected local text translation failure")
        raise HTTPException(
            status_code=500, detail="Local translation failed. Check the app log."
        ) from error


@app.post("/api/media")
async def translate_uploaded_media(
    file: UploadFile = File(...),
    source: str = Form(...),
    target: str = Form(...),
):
    if source not in ("km", "en") or target not in ("km", "en") or source == target:
        raise HTTPException(status_code=400, detail="Choose different Khmer and English directions.")

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Use an audio or video file such as MP3, WAV, MP4, MOV, or MKV.",
        )

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix="aikh2eng-upload-", suffix=suffix, delete=False
        ) as temp_file:
            temp_path = Path(temp_file.name)
            total_bytes = 0
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=413, detail="Media files must be 500 MB or smaller."
                    )
                temp_file.write(chunk)
        results = await run_in_threadpool(
            translate_media, temp_path, source, target
        )
        return {"segments": results}
    except HTTPException:
        raise
    except (ValueError, SpeechModelNotInstalledError, ModelNotInstalledError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        logger.exception("Unexpected local media translation failure")
        raise HTTPException(
            status_code=500, detail="Local media translation failed. Check the app log."
        ) from error
    finally:
        await file.close()
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
