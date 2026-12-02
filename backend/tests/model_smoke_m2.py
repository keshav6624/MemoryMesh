"""Run explicitly with pytest tests/model_smoke_m2.py -m model_smoke after downloading weights."""

import pytest

from app.core.config import Settings
from app.intelligence.neural import Neural

pytestmark = pytest.mark.model_smoke


@pytest.fixture(scope="module")
def neural():
    return Neural(Settings(_env_file=None, neural_enabled=True))


def test_real_minilm(neural):
    text = "What interpreter runs on the production server?"
    similarities = neural.similarities(
        text, [("match", "The server runs Python."), ("other", "My kitchen light is blue.")]
    )
    vector = neural.vector(text)
    assert vector.shape == (384,) and float(vector @ vector) == pytest.approx(1, abs=1e-5)
    assert similarities["match"] > similarities["other"]
    assert neural.vector(text) is vector


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("The door is open.", "The door is closed.", "contradiction"),
        ("A dog is running.", "An animal is moving.", "entailment"),
        ("The door is open.", "The wall is blue.", "neutral"),
    ],
)
def test_real_deberta(neural, old, new, expected):
    forward, reverse = neural.relation(old, new)
    for scores in (forward, reverse):
        assert set(scores) == {"contradiction", "entailment", "neutral"}
        assert sum(scores.values()) == pytest.approx(1, abs=1e-5)
    assert max(forward, key=forward.get) == expected
