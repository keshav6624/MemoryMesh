from pathlib import Path

from app.core.config import ROOT

MODELS = {
    "sentence-transformers/all-MiniLM-L6-v2": "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    "cross-encoder/nli-deberta-v3-xsmall": "a150876415327c80daeff35ca6f68f5ed8cf5c24",
}


def model_path(name: str) -> Path:
    return ROOT / "models" / name / MODELS[name]
