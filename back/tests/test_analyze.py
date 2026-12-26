import ast
import io
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

import analyze
import main
from database import Analysis, localSession


def test_upload_is_analyzed_and_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "UPLOAD_DIR", str(tmp_path))
    png = io.BytesIO()
    Image.new("RGB", (300, 200), "gray").save(png, "PNG")

    with TestClient(main.app) as client:
        response = client.post("/analyze", files={"file": ("xray.png", png.getvalue(), "image/png")})

    assert response.status_code == 200
    body = response.json()
    assert body["result"]["condition"] in analyze.CONDITIONS
    assert 0 <= body["result"]["confidence"] <= 1
    with localSession() as db:
        row = db.get(Analysis, body["id"])
        assert row.result == body["result"]["condition"]
        assert (tmp_path / row.filename).read_bytes() == png.getvalue()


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
