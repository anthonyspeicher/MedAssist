# MedAssist AI
A chest X-ray diagnostic tool that classifies images of chest X-rays as 0 or more of these conditions:
 - Atelectasis
 - Consolidation
 - Infiltration
 - Pneumothorax
 - Edema
 - Emphysema
 - Fibrosis
 - Effusionand 
 - Pneumonia
 - Pleural thickening
 - Cardiomegaly
 - Nodule
 - Mass
 - Hernia

This is accomplished through a trained neural network that identifies these conditions and reports results to the user. Huge thanks to Ronald Summers and NIHCC for curating the dataset, which can be found at https://nihcc.app.box.com/v/ChestXray-NIHCC/folder/37178474737.

When no condition scores high enough, the answer is "No clear finding". That is not a clean bill of health: on test X-rays with a condition, about 3 in 10 get this answer. The reverse also happens: about 1 in 3 healthy ones still get a condition named.

## Setup
If you would like to train your own model:
1. Navigate to the [data] (back/data) folder and run `bash download_images.sh`
2. Navigate to the [backend] (back) folder and run `uv run python train.py`
   - AMD GPU (with ROCm installed): from the root directory, run `docker compose run --rm train` instead


## Use
1. After cloning this repo, run `sudo docker compose up --build` in the root directory. This builds the database, frontend, backend, and starts each service.
> [!NOTE] If the database takes more than 100s to start, the backend will fail to connect.

2. Visit the URL given by the frontend service starting, likely [localhost](http://localhost:5173/)

## Checks
Run `./check` for lint, secret and security scans, the frontend build and the backend tests. It needs [uv](https://docs.astral.sh/uv/), npm and [gitleaks](https://github.com/gitleaks/gitleaks). Run `git config core.hooksPath .githooks` once per clone to run it before every commit.
