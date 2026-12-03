#!/bin/sh

set -e

echo "Checking STT model availability..."

python3 - <<'PY'
import os
from faster_whisper.utils import download_model
from huggingface_hub.errors import LocalEntryNotFoundError

model = os.getenv("STT_MODEL", "large-v3-turbo")

try:
    path = download_model(
        model,
        local_files_only=True
    )
    print(f"Model already cached: {path}")

except LocalEntryNotFoundError:
    print(f"Downloading STT model: {model}")

    path = download_model(
        model,
        local_files_only=False
    )

    print(f"Model downloaded: {path}")
PY

echo "Starting Speech Service..."

exec "$@"
