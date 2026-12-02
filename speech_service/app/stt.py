import os
import time
import logging

from threading import Lock
from typing import BinaryIO

from faster_whisper import WhisperModel


logger = logging.getLogger(__name__)


class SpeechToText:

    def __init__(self):
        self.model_name = os.getenv("STT_MODEL", "large-v3-turbo")
        self.device = os.getenv("STT_DEVICE", "cuda")
        self.compute_type = os.getenv(
            "STT_COMPUTE_TYPE", "int8_float16"
        )

        self.lock = Lock()

        logger.info("Loading STT model: %s", self.model_name)

        start = time.perf_counter()

        self.model = WhisperModel(
            self.model_name,
            device=self.device,
            compute_type=self.compute_type,
            local_files_only=True
        )

        logger.info(
            "STT model loaded in %.2f seconds",
            time.perf_counter() - start
        )

    def transcribe(
        self,
        audio: BinaryIO,
        language: str = "auto"
    ) -> dict:

        selected_language = (
            None if language == "auto" else language
        )

        with self.lock:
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

        text = "".join(
            segment.text for segment in segments
        ).strip()

        return {
            "text": text,
            "language": info.language,
            "language_probability": info.language_probability,
            "audio_duration": round(info.duration, 3),
            "inference_time": round(elapsed, 3),
            "model": self.model_name
        }
