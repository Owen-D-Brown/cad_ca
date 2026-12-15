import os
from pathlib import Path

from huggingface_hub import snapshot_download
from filelock import FileLock

def download_ner_model():
    model_path = Path(os.environ["MODEL_PATH"])

    with FileLock(str(model_path / ".download.lock")):
        snapshot_download(
            repo_id="dslim/bert-base-ner",
            local_dir=str(model_path),
            allow_patterns=[
                "config.json",
                "model.safetensors",
                "vocab.txt",
                "tokenizer_config.json",
                "special_tokens_map.json",
                "added_tokens.json",
            ],
        )