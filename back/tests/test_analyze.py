import ast
import io
from pathlib import Path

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
    assert body["result"]["condition"] in analyze.CONDITIONS
    assert 0 <= body["result"]["confidence"] <= 1
    with localSession() as db:
        row = db.get(Analysis, body["id"])
        assert row.result == body["result"]["condition"]
        assert (tmp_path / row.filename).read_bytes() == image


@pytest.mark.parametrize("content", [b"", b"not an image", image_bytes("PNG")[:200], image_bytes("JPEG")[:400]])
def test_unreadable_upload_is_rejected_and_not_kept(tmp_path, monkeypatch, content):
    monkeypatch.setattr(main, "UPLOAD_DIR", str(tmp_path))
    with TestClient(main.app) as client:
        response = client.post("/analyze", files={"file": ("xray.png", content, "image/png")})
    assert response.status_code == 400
    assert "PNG" in response.json()["detail"]
    assert list(tmp_path.iterdir()) == []


def test_model_failure_is_not_blamed_on_the_upload(tmp_path, monkeypatch):
    def fail(img):
        raise InvalidArgumentError(None, None, "model fault")

    monkeypatch.setattr(main, "UPLOAD_DIR", str(tmp_path))
    monkeypatch.setattr(main, "analyze_image", fail)
    with TestClient(main.app, raise_server_exceptions=False) as client:
        response = client.post("/analyze", files={"file": ("xray.png", image_bytes("PNG"), "image/png")})
    assert response.status_code == 500
    assert len(list(tmp_path.iterdir())) == 1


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
