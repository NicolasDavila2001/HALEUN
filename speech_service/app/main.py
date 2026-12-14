import logging
import os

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
from pydantic import BaseModel, Field
from fastapi.responses import Response
from app.stt import SpeechToText, ModelNotActiveError
from app.tts import TextToSpeech
from app.model_manager import ModelManager
from app.config_store import ConfigStore, ConfigurationError
from threading import Lock
from uuid import uuid4

from fastapi import BackgroundTasks


logger = logging.getLogger("uvicorn.error")

STATIC_DIR = Path(__file__).resolve().parent / "static"

MAX_AUDIO_SIZE = 10 * 1024 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Initializing Speech Service...")

    app.state.model_manager = ModelManager()
    app.state.config_store = ConfigStore()

    app.state.stt = SpeechToText(
        app.state.model_manager
    )

    app.state.tts = None
    app.state.tts_lock = Lock()

    app.state.downloads = {}
    app.state.download_lock = Lock()

    logger.info("Speech Service ready")
    try:
        configuration = app.state.config_store.read()
        os.environ["TTS_MODEL"] = configuration["tts"]["model"]
        os.environ["TTS_DEVICE"] = configuration["tts"]["device"]
        if configuration["stt"]["model"]:
            app.state.stt.activate_model(
                configuration["stt"]["model"],
                configuration["stt"]["device"],
            )
            logger.info("Persisted STT configuration applied")
    except Exception:
        logger.exception("Could not apply persisted STT configuration")

    yield

    del app.state.stt
    del app.state.tts
    del app.state.model_manager
    del app.state.config_store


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


@app.get("/v1/status")
def service_status(request: Request, _=Depends(verify_api_key)):
    configuration = request.app.state.config_store.read()
    stt = request.app.state.stt.get_configuration()
    tts = request.app.state.tts
    return {
        "status": "ok",
        "configuration": configuration,
        "stt": stt,
        "tts": {
            "ready": tts is not None,
            "model": getattr(tts, "model_name", None),
            "device": getattr(tts, "device", None),
        },
    }


@app.get("/v1/configuration")
def get_configuration(request: Request, _=Depends(verify_api_key)):
    return request.app.state.config_store.read()


class SpeechConfigurationRequest(BaseModel):
    stt: dict
    tts: dict


@app.put("/v1/configuration")
def update_configuration(
    request: Request,
    payload: SpeechConfigurationRequest,
    _=Depends(verify_api_key),
):
    try:
        requested = payload.model_dump()
        configuration = request.app.state.config_store.validate(requested)
        stt_config = configuration["stt"]
        if request.app.state.model_manager.get_local_path(stt_config["model"]) is None:
            raise ConfigurationError(
                f"Model is not downloaded: {stt_config['model']}"
            )
        active = request.app.state.stt.activate_model(
            model_name=stt_config["model"],
            device=stt_config["device"],
        )
        request.app.state.config_store.write(configuration)
        return {
            "configuration": configuration,
            "applied": {"stt": active, "tts_restart_required": True},
        }
    except (ConfigurationError, ValueError) as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        logger.exception("Speech configuration update failed")
        raise HTTPException(status_code=502, detail="Unable to apply speech configuration")


@app.get("/auth-check")
def auth_check(_=Depends(verify_api_key)):
    return {"authenticated": True}

@app.get("/v1/stt/models")
def list_stt_models(request: Request, _=Depends(verify_api_key)):
    manager = request.app.state.model_manager

    return {
        "models": manager.list_models()
    }

@app.get("/v1/stt/capabilities")
def stt_capabilities(
    request: Request,
    _=Depends(verify_api_key)
):
    return request.app.state.stt.get_capabilities()

@app.get("/v1/stt/configuration")
def get_stt_configuration(
    request: Request,
    _=Depends(verify_api_key)
):
    return request.app.state.stt.get_configuration()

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

    except ModelNotActiveError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except Exception:
        logger.exception("Transcription failed")

        raise HTTPException(
            status_code=500,
            detail="Transcription failed"
        )

    finally:
        audio.file.close()


class SynthesisRequest(BaseModel):

    text: str = Field(
        min_length=1,
        max_length=1000
    )

    language: Literal["en", "es"] = "en"

    voice: str = "af_heart"

    speed: float = Field(
        default=1.0,
        ge=0.5,
        le=2.0
    )

@app.post(
    "/v1/syntheses",
    response_class=Response,
    responses={
        200: {
            "content": {
                "audio/wav": {
                    "schema": {
                        "type": "string",
                        "format": "binary"
                    }
                }
            }
        }
    }
)
def synthesize(
    request: Request,
    payload: SynthesisRequest,
    _=Depends(verify_api_key)
):

    try:
        with request.app.state.tts_lock:

            if request.app.state.tts is None:
                request.app.state.tts = TextToSpeech()
        result = request.app.state.tts.synthesize(
            text=payload.text,
            language=payload.language,
            voice=payload.voice,
            speed=payload.speed
        )

        return Response(
            content=result["audio"],
            media_type="audio/wav",
            headers={
                "X-Inference-Time": str(
                    result["inference_time"]
                ),
                "X-Audio-Duration": str(
                    result["audio_duration"]
                ),
                "Cache-Control": "no-store"
            }
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        logger.exception("Speech synthesis failed")

        raise HTTPException(
            status_code=500,
            detail="Speech synthesis failed"
        )

class STTConfigurationRequest(BaseModel):
    model: str
    device: Literal["auto", "cpu", "cuda"] = "auto"


@app.put("/v1/stt/configuration")
def set_stt_configuration(
    request: Request,
    payload: STTConfigurationRequest,
    _=Depends(verify_api_key)
):
    try:
        return request.app.state.stt.activate_model(
            model_name=payload.model,
            device=payload.device
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        logger.exception("STT activation failed")

        raise HTTPException(
            status_code=500,
            detail="Model activation failed"
        )

class ModelDownloadRequest(BaseModel):
    models: list[str] = Field(
        min_length=1,
        max_length=18
    )


def download_models(app, job_id, models):

    manager = app.state.model_manager

    with app.state.download_lock:
        job = app.state.downloads[job_id]
        job["status"] = "downloading"

    try:
        for model_name in models:

            with app.state.download_lock:
                job["current_model"] = model_name

            manager.download(model_name)

            with app.state.download_lock:
                job["completed"].append(model_name)

        with app.state.download_lock:
            job["status"] = "completed"

    except Exception:
        logger.exception("Model download failed")

        with app.state.download_lock:
            job["status"] = "failed"
            job["error"] = "Model download failed"

    finally:
        with app.state.download_lock:
            job["current_model"] = None


@app.post("/v1/stt/downloads", status_code=202)
def create_download(
    request: Request,
    payload: ModelDownloadRequest,
    background_tasks: BackgroundTasks,
    _=Depends(verify_api_key)
):
    manager = request.app.state.model_manager

    models = list(dict.fromkeys(payload.models))

    try:
        for model_name in models:
            manager.validate_model(model_name)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    with request.app.state.download_lock:

        for job in request.app.state.downloads.values():
            if job["status"] in ("pending", "downloading"):
                raise HTTPException(
                    status_code=409,
                    detail="Another download is in progress"
                )

        job_id = str(uuid4())

        request.app.state.downloads[job_id] = {
            "id": job_id,
            "status": "pending",
            "models": models,
            "completed": [],
            "current_model": None,
            "error": None
        }

    background_tasks.add_task(
        download_models,
        request.app,
        job_id,
        models
    )

    return {
        "id": job_id,
        "status": "pending"
    }


@app.get("/v1/stt/downloads/{job_id}")
def get_download_status(
    request: Request,
    job_id: str,
    _=Depends(verify_api_key)
):
    with request.app.state.download_lock:
        job = request.app.state.downloads.get(job_id)

        if job is None:
            raise HTTPException(
                status_code=404,
                detail="Download job not found"
            )

        return {
            **job,
            "completed": list(job["completed"])
        }


class SynthesisSegment(BaseModel):

    language: Literal["en", "es"]

    text: str = Field(
        min_length=1,
        max_length=1000
    )


class MultilingualSynthesisRequest(BaseModel):

    segments: list[SynthesisSegment] = Field(
        min_length=1,
        max_length=20
    )

    speed: float = Field(
        default=1.0,
        ge=0.5,
        le=2.0
    )


@app.post(
    "/v1/syntheses/multilingual",
    response_class=Response
)
def synthesize_multilingual(
    request: Request,
    payload: MultilingualSynthesisRequest,
    _=Depends(verify_api_key)
):

    try:

        segments = [
            segment.model_dump()
            for segment in payload.segments
        ]

        if any(
            not segment["text"].strip()
            for segment in segments
        ):
            raise ValueError("Empty synthesis segment")

        total_length = sum(
            len(segment["text"])
            for segment in segments
        )

        if total_length > 1000:
            raise ValueError(
                "Combined text exceeds 1000 characters"
            )

        with request.app.state.tts_lock:

            if request.app.state.tts is None:
                request.app.state.tts = TextToSpeech()

        result = (
            request.app.state.tts.synthesize_multilingual(
                segments=segments,
                speed=payload.speed
            )
        )

        return Response(
            content=result["audio"],
            media_type="audio/wav",
            headers={
                "X-Inference-Time": str(
                    result["inference_time"]
                ),
                "X-Audio-Duration": str(
                    result["audio_duration"]
                ),
                "Cache-Control": "no-store"
            }
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        logger.exception(
            "Multilingual speech synthesis failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Multilingual synthesis failed"
        )
