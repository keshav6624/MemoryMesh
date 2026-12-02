import pytest


@pytest.fixture(autouse=True)
def offline_inference(monkeypatch):
    monkeypatch.setenv("NEURAL_ENABLED", "false")
    monkeypatch.setenv("LLM_PROVIDER", "disabled")
