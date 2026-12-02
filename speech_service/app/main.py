import logging

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import (
    FastAPI,
    Depends,
    File,
    Form,
    UploadFile,
    HTTPException,
    Request
)

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.auth import verify_api_key
from app.stt import SpeechToText


logger = logging.getLogger("uvicorn.error")

STATIC_DIR = Path(__file__).resolve().parent / "static"

MAX_AUDIO_SIZE = 10 * 1024 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Initializing Speech Service...")

    app.state.stt = SpeechToText()

    logger.info("Speech Service ready")

    yield

    del app.state.stt


app = FastAPI(
    title="Haleun Speech Service",
    description="Speech-to-Text and Text-to-Speech service",
    version="0.1.0",
    lifespan=lifespan
)


app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static"
)


@app.get("/playground", include_in_schema=False)
def playground():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/auth-check")
def auth_check(_=Depends(verify_api_key)):
    return {"authenticated": True}


@app.post("/v1/transcriptions")
def transcribe(
    request: Request,
    audio: UploadFile = File(...),
    language: Literal["auto", "en", "es"] = Form("auto"),
    _=Depends(verify_api_key)
):

    if audio.size == 0:
        raise HTTPException(
            status_code=400,
            detail="Empty audio file"
        )

    if audio.size is not None and audio.size > MAX_AUDIO_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Audio file exceeds 10 MiB limit"
        )

    try:
        audio.file.seek(0)

        return request.app.state.stt.transcribe(
            audio=audio.file,
            language=language
        )

    except Exception:
        logger.exception("Transcription failed")

        raise HTTPException(
            status_code=500,
            detail="Transcription failed"
        )

    finally:
        audio.file.close()