
import time
import logging

from threading import Lock
from typing import BinaryIO

import ctranslate2

from faster_whisper import WhisperModel
from app.model_manager import ModelManager


logger = logging.getLogger(__name__)


class ModelNotActiveError(RuntimeError):
    pass


class SpeechToText:

    def __init__(self, model_manager: ModelManager):
        self.model_manager = model_manager

        self.model = None
        self.model_name = None
        self.device = None
        self.requested_device = None
        self.compute_type = None

        self.lock = Lock()

        logger.info("STT service initialized without an active model")

    def get_capabilities(self) -> dict:

        try:
            cuda_count = ctranslate2.get_cuda_device_count()
        except RuntimeError:
            cuda_count = 0

        return {
            "cpu_available": True,
            "cuda_available": cuda_count > 0,
            "cuda_device_count": cuda_count
        }

    def _resolve_device(self, device: str) -> str:

        if device not in ("auto", "cpu", "cuda"):
            raise ValueError(f"Unsupported device: {device}")

        if device == "cpu":
            return "cpu"

        capabilities = self.get_capabilities()

        if capabilities["cuda_available"]:
            return "cuda"

        logger.warning("CUDA unavailable. Using CPU.")

        return "cpu"

    def get_configuration(self) -> dict:

        with self.lock:
            return self._get_configuration()

    def _get_configuration(self) -> dict:

        return {
            "ready": self.model is not None,
            "model": self.model_name,
            "requested_device": self.requested_device,
            "active_device": self.device,
            "compute_type": self.compute_type,
            "fallback_used": (
                self.requested_device == "cuda"
                and self.device == "cpu"
            )
        }

    def activate_model(
        self,
        model_name: str,
        device: str = "auto"
    ) -> dict:

        local_path = self.model_manager.get_local_path(model_name)

        if local_path is None:
            raise ValueError(
                f"Model is not downloaded: {model_name}"
            )

        selected_device = self._resolve_device(device)

        compute_type = (
            "int8_float16"
            if selected_device == "cuda"
            else "int8"
        )

        with self.lock:

            if (
                self.model is not None
                and self.model_name == model_name
                and self.device == selected_device
            ):
                self.requested_device = device
                return self._get_configuration()

            start = time.perf_counter()

            logger.info(
                "Activating model %s on %s",
                model_name,
                selected_device
            )

            try:

                new_model = WhisperModel(
                    str(local_path),
                    device=selected_device,
                    compute_type=compute_type,
                    local_files_only=True
                )

            except RuntimeError:

                if selected_device != "cuda":
                    raise

                logger.warning(
                    "CUDA initialization failed. "
                    "Falling back to CPU.",
                    exc_info=True
                )

                selected_device = "cpu"
                compute_type = "int8"

                new_model = WhisperModel(
                    str(local_path),
                    device=selected_device,
                    compute_type=compute_type,
                    local_files_only=True
                )

            self.model = new_model
            self.model_name = model_name
            self.requested_device = device
            self.device = selected_device
            self.compute_type = compute_type

            logger.info(
                "Model %s activated on %s in %.2f seconds",
                self.model_name,
                self.device,
                time.perf_counter() - start
            )

            return self._get_configuration()

    def deactivate_model(self):

        with self.lock:

            self.model = None
            self.model_name = None
            self.device = None
            self.requested_device = None
            self.compute_type = None

            logger.info("STT model deactivated")

    def transcribe(
        self,
        audio: BinaryIO,
        language: str = "auto"
    ) -> dict:

        selected_language = (
            None if language == "auto" else language
        )

        with self.lock:

            if self.model is None:
                raise ModelNotActiveError(
                    "No STT model has been activated"
                )

            start = time.perf_counter()

            segments, info = self.model.transcribe(
                audio,
                language=selected_language,
                task="transcribe",
                beam_size=5,
                vad_filter=True,
                condition_on_previous_text=False
            )

            segments = list(segments)

            elapsed = time.perf_counter() - start

            model_name = self.model_name
            active_device = self.device
            compute_type = self.compute_type

        text = "".join(
            segment.text for segment in segments
        ).strip()

        return {
            "text": text,
            "language": info.language,
            "language_probability": info.language_probability,
            "audio_duration": round(info.duration, 3),
            "inference_time": round(elapsed, 3),
            "model": model_name,
            "device": active_device,
            "compute_type": compute_type
        }
