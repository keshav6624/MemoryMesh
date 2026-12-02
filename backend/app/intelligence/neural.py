from functools import lru_cache
from threading import Lock
from time import perf_counter

from app.core.config import Settings
from app.intelligence.assets import MODELS, model_path


class Neural:
    """One local model pair per application, bounded caches and one CPU inference at a time."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.state = {"embedding": "not_initialized", "nli": "not_initialized"}
        self.models = {}
        self.lock = Lock()
        self.vector = lru_cache(maxsize=1024)(self._vector)
        self.relation = lru_cache(maxsize=256)(self._relation)

    def load(self, component):
        if component not in self.models:
            import torch
            from transformers import AutoModel, AutoModelForSequenceClassification, AutoTokenizer

            torch.set_num_threads(4)
            name = (
                self.settings.embedding_model
                if component == "embedding"
                else self.settings.nli_model
            )
            path = model_path(name)
            cls = AutoModel if component == "embedding" else AutoModelForSequenceClassification
            model = cls.from_pretrained(path, local_files_only=True, use_safetensors=True).eval()
            tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
            if component == "nli" and set(model.config.id2label.values()) != {
                "entailment",
                "contradiction",
                "neutral",
            }:
                raise ValueError("Unknown NLI labels")
            self.models[component] = tokenizer, model
        return self.models[component]

    def _vector(self, text):
        import torch

        with self.lock, torch.inference_mode():
            tokenizer, model = self.load("embedding")
            inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=256)
            hidden = model(**inputs).last_hidden_state
            mask = inputs.attention_mask.unsqueeze(-1)
            vec = torch.nn.functional.normalize((hidden * mask).sum(1) / mask.sum(1), dim=1)
            if vec.shape != (1, 384) or not torch.isfinite(vec).all():
                raise ValueError("Invalid embedding")
            self.state["embedding"] = "ready"
            return vec[0].numpy()

    def _relation(self, old, new):
        import torch

        with self.lock, torch.inference_mode():
            tokenizer, model = self.load("nli")
            inputs = tokenizer(
                [old, new],
                [new, old],
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=256,
            )
            probs = model(**inputs).logits.softmax(-1)
            if not torch.isfinite(probs).all():
                raise ValueError("Invalid NLI output")
            labels = model.config.id2label
            self.state["nli"] = "ready"
            return [{labels[i]: float(value) for i, value in enumerate(row)} for row in probs]

    def similarities(self, text, candidates):
        if not self.settings.neural_enabled:
            return None
        try:
            vector = self.vector(text)
            return {rid: float(vector @ self.vector(candidate)) for rid, candidate in candidates}
        except Exception:
            self.state["embedding"] = "unavailable"
            return None

    def assess(self, claim, rows):
        if not rows or not self.settings.neural_enabled:
            return None
        start = perf_counter()
        exact = [r for r in rows if r[2]]
        scores = self.similarities(claim.quote, [(r[0], r[1]) for r in rows])
        neighbors = sorted(
            (r for r in rows if not r[2] and scores and scores[r[0]] >= 0.45),
            key=lambda r: -scores[r[0]],
        )
        pairs = []
        try:
            for rid, text, same, same_entity in (exact + neighbors)[:8]:
                forward, reverse = self.relation(text, claim.quote)
                pairs.append(
                    dict(
                        revision_id=rid,
                        premise=text,
                        hypothesis=claim.quote,
                        exact_slot=same,
                        semantic_review=(
                            same_entity and not same and forward["contradiction"] >= 0.75
                        ),
                        cosine=scores[rid] if scores else None,
                        forward=forward,
                        reverse=reverse,
                    )
                )
        except Exception:
            self.state["nli"] = "unavailable"
            return None
        if not pairs:
            return None
        forward = pairs[0]["forward"]
        label = max(forward, key=forward.get)
        return dict(
            model=self.settings.nli_model,
            revision=MODELS[self.settings.nli_model],
            label=label,
            score=forward[label],
            pairs=pairs,
            exact_overflow=len(exact) > 8,
            duration_ms=round((perf_counter() - start) * 1000, 2),
        )
