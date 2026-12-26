import ast
import io
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from tensorflow.errors import InvalidArgumentError

import analyze
import main
from database import Analysis, localSession


def image_bytes(format):
    data = io.BytesIO()
    Image.new("RGB", (300, 200), "gray").save(data, format)
    return data.getvalue()


@pytest.mark.parametrize("format", ["PNG", "JPEG"])
def test_upload_is_analyzed_and_saved(tmp_path, monkeypatch, format):
    monkeypatch.setattr(main, "UPLOAD_DIR", str(tmp_path))
    image = image_bytes(format)

    with TestClient(main.app) as client:
        response = client.post("/analyze", files={"file": ("scans/xray", image, "image/png")})

    assert response.status_code == 200
    body = response.json()
    assert body["result"]["condition"] in [*analyze.CONDITIONS, "No clear finding"]
    with localSession() as db:
        row = db.get(Analysis, body["id"])
        assert row.result == body["result"]["condition"]
        assert (tmp_path / row.filename).read_bytes() == image


@pytest.mark.parametrize("content", [
    b"",
    b"not an image",
    image_bytes("PNG")[:200],
    image_bytes("JPEG")[:400],
    image_bytes("PNG").replace(b"\0\0\0\rIHDR", b"\0\0\0\1IHDR"),  # Pillow raises ValueError
    image_bytes("BMP"),
])
def test_unreadable_upload_is_rejected_and_not_kept(tmp_path, monkeypatch, content):
    monkeypatch.setattr(main, "UPLOAD_DIR", str(tmp_path))
    with TestClient(main.app) as client:
        response = client.post("/analyze", files={"file": ("xray.png", content, "image/png")})
    assert response.status_code == 400
    assert "PNG" in response.json()["detail"]
    assert list(tmp_path.iterdir()) == []


# the second size is also over Pillow's own limit
@pytest.mark.parametrize("size", [(5001, 5000), (20000, 20000)])
def test_image_with_too_many_pixels_is_rejected_and_not_kept(tmp_path, monkeypatch, size):
    monkeypatch.setattr(main, "UPLOAD_DIR", str(tmp_path))
    data = io.BytesIO()
    Image.new("1", size).save(data, "PNG")
    with TestClient(main.app) as client:
        response = client.post("/analyze", files={"file": ("xray.png", data.getvalue(), "image/png")})
    assert response.status_code == 413
    assert "25 megapixels" in response.json()["detail"]
    assert list(tmp_path.iterdir()) == []


def test_image_at_the_pixel_limit_is_read(tmp_path):
    Image.new("L", (5000, 5000)).save(tmp_path / "xray.png")
    assert analyze.load_image(str(tmp_path / "xray.png")).shape == (analyze.IMG_HEIGHT, analyze.IMG_WIDTH, 1)


def chunks():
    yield b"x"


@pytest.mark.parametrize("content", [bytes(main.MAX_UPLOAD_MB * 1024**2 + 1), chunks()])
def test_oversized_request_is_refused_and_the_browser_can_read_why(content):
    with TestClient(main.app) as client:
        response = client.post("/analyze", content=content, headers={"Origin": "http://localhost:5173"})
    assert response.status_code == 413
    assert "20 MB" in response.json()["detail"]
    assert response.headers["access-control-allow-origin"] == "*"


def test_model_failure_is_not_blamed_on_the_upload(tmp_path, monkeypatch):
    def fail(img):
        raise InvalidArgumentError(None, None, "model fault")

    monkeypatch.setattr(main, "UPLOAD_DIR", str(tmp_path))
    monkeypatch.setattr(main, "analyze_image", fail)
    with TestClient(main.app, raise_server_exceptions=False) as client:
        response = client.post("/analyze", files={"file": ("xray.png", image_bytes("PNG"), "image/png")})
    assert response.status_code == 500
    assert len(list(tmp_path.iterdir())) == 1


@pytest.mark.parametrize("score, condition, confidence", [(0.19, "No clear finding", None), (0.21, "Edema", 0.21)])
def test_low_top_score_names_no_condition(tmp_path, monkeypatch, score, condition, confidence):
    scores = np.full((1, len(analyze.CONDITIONS)), 0.01)
    scores[0, analyze.CONDITIONS.index("Edema")] = score
    monkeypatch.setattr(analyze.model, "predict", lambda img, verbose: scores)
    monkeypatch.setattr(main, "UPLOAD_DIR", str(tmp_path))
    with TestClient(main.app) as client:
        body = client.post("/analyze", files={"file": ("xray.png", image_bytes("PNG"), "image/png")}).json()
    result = body["result"]
    assert (result["condition"], result["confidence"]) == (condition, confidence)
    assert ("does not rule out" in result.get("note", "")) == (confidence is None)
    with localSession() as db:
        row = db.get(Analysis, body["id"])
        assert (row.result, row.confidence) == (condition, confidence)


def test_labels_match_training_order():
    # The model outputs numbers by position, so a different order reports the wrong condition.
    # train.py starts training when imported, so read the list from its source.
    tree = ast.parse((Path(analyze.__file__).parent / "train.py").read_text())
    trained = next(
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign) and node.targets[0].id == "CONDITION_VECTOR"
    )
    assert analyze.CONDITIONS == trained
    assert analyze.model.output_shape[-1] == len(trained)
