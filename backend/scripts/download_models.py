"""Fetch pinned CPU inference assets into the ignored repository models directory."""

from pathlib import Path
from shutil import copyfileobj
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

from app.intelligence.assets import MODELS, model_path

if __name__ == "__main__":
    for name, revision in MODELS.items():
        folder = model_path(name)
        folder.mkdir(parents=True, exist_ok=True)
        for asset in (
            "config.json",
            "tokenizer.json",
            "tokenizer_config.json",
            "special_tokens_map.json",
            "model.safetensors",
        ):
            final = folder / asset
            if final.exists():
                continue
            url = f"https://huggingface.co/{name}/resolve/{revision}/{asset}"
            stream = NamedTemporaryFile(dir=folder, suffix=".partial", delete=False)
            partial = Path(stream.name)
            try:
                with stream, urlopen(url, timeout=120) as response:
                    copyfileobj(response, stream)
                partial.replace(final)
            finally:
                partial.unlink(missing_ok=True)
            print(name, asset, final.stat().st_size, flush=True)
