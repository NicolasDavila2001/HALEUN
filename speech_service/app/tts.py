import os
import io
import time
import logging

from threading import Lock

import torch
import numpy as np
import soundfile as sf

from kokoro import KModel, KPipeline


logger = logging.getLogger("uvicorn.error")


class TextToSpeech:

    LANGUAGE_CODES = {
        "en": "a",
        "es": "e"
    }

    VOICES = {
        "en": ["af_heart", "am_michael"],
        "es": ["ef_dora", "em_alex"]
    }

    def __init__(self):

        self.model_name = os.getenv(
            "TTS_MODEL", "hexgrad/Kokoro-82M"
        )

        self.device = os.getenv("TTS_DEVICE", "cpu")
        self.sample_rate = 24000
        self.lock = Lock()

        logger.info("Loading TTS model: %s", self.model_name)

        start = time.perf_counter()

        self.model = KModel(
            repo_id=self.model_name
        ).to(self.device).eval()

        self.pipelines = {
            language: KPipeline(
                lang_code=code,
                repo_id=self.model_name,
                model=self.model,
                device=self.device
            )
            for language, code in self.LANGUAGE_CODES.items()
        }

        logger.info(
            "TTS model loaded in %.3f seconds",
            time.perf_counter() - start
        )

    def synthesize(
        self,
        text: str,
        language: str,
        voice: str,
        speed: float = 1.0
    ) -> dict:

        if language not in self.pipelines:
            raise ValueError("Unsupported language")

        if voice not in self.VOICES[language]:
            raise ValueError("Invalid voice for selected language")

        if not text.strip():
            raise ValueError("Text cannot be empty")

        pipeline = self.pipelines[language]

        with self.lock:
            start = time.perf_counter()

            with torch.inference_mode():
                chunks = [
                    audio.cpu().numpy()
                    for _, _, audio in pipeline(
                        text,
                        voice=voice,
                        speed=speed
                    )
                    if audio is not None
                ]

            if not chunks:
                raise ValueError("No audio was generated")

            audio = np.concatenate(chunks)

            duration = len(audio) / self.sample_rate

            buffer = io.BytesIO()

            sf.write(
                buffer,
                audio,
                self.sample_rate,
                format="WAV",
                subtype="PCM_16"
            )

            elapsed = time.perf_counter() - start

        return {
            "audio": buffer.getvalue(),
            "audio_duration": round(duration, 3),
            "inference_time": round(elapsed, 3)
        }
