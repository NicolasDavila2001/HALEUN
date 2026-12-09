import os
import io
import time
import logging

from threading import Lock

import torch
import numpy as np
import soundfile as sf

from kokoro import KModel, KPipeline
import wave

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

    DEFAULT_VOICES = {
        "en": "af_heart",
        "es": "ef_dora"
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

    
    def synthesize_multilingual(
        self,
        segments: list[dict],
        speed: float = 1.0
    ) -> dict:

        start = time.perf_counter()

        audio_chunks = []

        for segment in segments:

            language = segment["language"]
            text = segment["text"]

            if language not in self.DEFAULT_VOICES:
                raise ValueError(
                    f"Unsupported language: {language}"
                )

            voice = self.DEFAULT_VOICES[language]

            result = self.synthesize(
                text=text,
                language=language,
                voice=voice,
                speed=speed
            )

            with wave.open(
                io.BytesIO(result["audio"]), "rb"
            ) as wav:

                if (
                    wav.getnchannels() != 1
                    or wav.getsampwidth() != 2
                    or wav.getframerate() != self.sample_rate
                ):
                    raise RuntimeError(
                        "Incompatible audio format"
                    )

                frames = wav.readframes(
                    wav.getnframes()
                )

                audio_chunks.append(frames)

        if not audio_chunks:
            raise ValueError("No audio was generated")

        silence = b"\x00\x00" * int(
            self.sample_rate * 0.15
        )

        combined_audio = silence.join(audio_chunks)

        buffer = io.BytesIO()

        with wave.open(buffer, "wb") as output:

            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(self.sample_rate)
            output.writeframes(combined_audio)

        elapsed = time.perf_counter() - start

        duration = len(combined_audio) / (
            self.sample_rate * 2
        )

        return {
            "audio": buffer.getvalue(),
            "audio_duration": round(duration, 3),
            "inference_time": round(elapsed, 3)
        }

