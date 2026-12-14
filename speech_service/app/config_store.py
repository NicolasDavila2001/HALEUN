"""Persistent speech-service configuration backed by an atomic JSON file."""

import json
import os
from pathlib import Path
from threading import RLock


class ConfigurationError(ValueError):
    """Raised when the persisted configuration is invalid."""


class ConfigStore:
    def __init__(self, path: str | None = None):
        self.path = Path(path or os.getenv("SPEECH_CONFIG_PATH", "/config/speech-service.json"))
        self.lock = RLock()
        self.defaults = {
            "version": 1,
            "stt": {
                "model": os.getenv("STT_MODEL", "small"),
                "device": os.getenv("STT_DEVICE", "auto"),
            },
            "tts": {
                "model": os.getenv("TTS_MODEL", "hexgrad/Kokoro-82M"),
                "device": os.getenv("TTS_DEVICE", "cpu"),
            },
        }

    def validate(self, value: dict) -> dict:
        if not isinstance(value, dict):
            raise ConfigurationError("Configuration must be a JSON object")

        stt = value.get("stt", {})
        tts = value.get("tts", {})
        if not isinstance(stt, dict) or not isinstance(tts, dict):
            raise ConfigurationError("stt and tts must be JSON objects")
        if stt.get("device", "auto") not in ("auto", "cpu", "cuda"):
            raise ConfigurationError("Unsupported STT device")
        if tts.get("device", "cpu") not in ("cpu", "cuda"):
            raise ConfigurationError("Unsupported TTS device")

        model = stt.get("model", "")
        if not isinstance(model, str) or not model.strip():
            raise ConfigurationError("STT model must be a string")
        if not isinstance(tts.get("model", ""), str) or not tts.get("model", "").strip():
            raise ConfigurationError("TTS model must be a string")

        return {
            "version": 1,
            "stt": {"model": model, "device": stt.get("device", "auto")},
            "tts": {
                "model": tts.get("model", self.defaults["tts"]["model"]),
                "device": tts.get("device", "cpu"),
            },
        }

    def _ensure_parent(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def read(self) -> dict:
        with self.lock:
            if not self.path.exists():
                self.write(self.defaults)
            try:
                return self.validate(json.loads(self.path.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError) as exc:
                raise ConfigurationError(f"Unable to read configuration: {exc}") from exc

    def write(self, value: dict) -> dict:
        validated = self.validate(value)
        with self.lock:
            self._ensure_parent()
            temporary = self.path.with_suffix(".json.tmp")
            temporary.write_text(
                json.dumps(validated, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            temporary.replace(self.path)
        return validated
