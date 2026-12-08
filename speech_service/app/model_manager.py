import logging

from pathlib import Path

from faster_whisper.utils import available_models, download_model
from huggingface_hub.errors import LocalEntryNotFoundError


logger = logging.getLogger(__name__)


class ModelManager:

    def __init__(self):
        self.supported_models = available_models()

    def validate_model(self, model_name: str):
        if model_name not in self.supported_models:
            raise ValueError(f"Unsupported model: {model_name}")

    def get_local_path(self, model_name: str) -> Path | None:
        self.validate_model(model_name)

        try:
            path = Path(
                download_model(
                    model_name,
                    local_files_only=True
                )
            )

            required_files = (
                "model.bin",
                "config.json",
                "tokenizer.json"
            )

            if not all(
                (path / filename).is_file()
                for filename in required_files
            ):
                return None

            if (
                model_name in ("large-v3", "large-v3-turbo", "turbo")
                or model_name.startswith("distil-large-v3")
            ):
                if not (path / "preprocessor_config.json").is_file():
                    return None

            return path

        except LocalEntryNotFoundError:
            return None

    def is_downloaded(self, model_name: str) -> bool:
        return self.get_local_path(model_name) is not None

    def list_models(self) -> list[dict]:
        return [
            {
                "id": model_name,
                "downloaded": self.is_downloaded(model_name)
            }
            for model_name in self.supported_models
        ]

    def download(self, model_name: str) -> Path:
        self.validate_model(model_name)

        existing_path = self.get_local_path(model_name)

        if existing_path is not None:
            logger.info("Model already downloaded: %s", model_name)
            return existing_path

        logger.info("Downloading model: %s", model_name)

        download_model(
            model_name,
            local_files_only=False
        )

        path = self.get_local_path(model_name)

        if path is None:
            raise RuntimeError(
                f"Model download incomplete: {model_name}"
            )

        logger.info("Model downloaded: %s", model_name)

        return path
