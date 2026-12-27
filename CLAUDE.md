# Commands
- Full check: `./check` (about a minute, mostly loading TensorFlow). Needs `uv`, `npm` and `gitleaks`.
- One backend test: `cd back && uv run --frozen pytest -q tests/test_analyze.py::<name>`
- Once per clone: `git config core.hooksPath .githooks`, so every commit runs `./check`.

# Gotchas
- `CONDITIONS` in `back/analyze.py` must keep the same order as `CONDITION_VECTOR` in `back/train.py`. The model
  outputs numbers by position, so a mismatch reports the wrong condition.
- `MIN_SCORE` in `back/analyze.py` fits the committed model only. After training, choose it again from the value
  `train.py` prints, and update the percentages in its comment and in the README.
- Importing `analyze` or `main` loads the 85 MB model. Importing `train` starts training.
- Python packages are listed twice: `back/pyproject.toml` with `uv.lock` for local work, `back/requirements.txt`
  (no versions) for Docker. Change both.
- Never commit X-ray images or uploads. `back/medassist.keras` is committed on purpose; each new version makes every
  clone about 85 MB bigger.
