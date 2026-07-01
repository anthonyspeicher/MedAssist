# MedAssist AI
A chest X-ray diagnostic tool that classifies images of chest X-rays as 0 or more of these conditions:
 - Atelectasis
 - Consolidation
 - Infiltration
 - Pneumothorax
 - Edema
 - Emphysema
 - Fibrosis
 - Effusion
 - Pneumonia
 - Pleural_thickening
 - Cardiomegaly
 - Nodule
 - Mass
 - Hernia

This is accomplished through a trained neural network that identifies these conditions and reports results to the user.


## Use
1. After cloning this repo, run `sudo docker compose up --build` in the root directory. This builds the database, frontend, and backend and starts each service.
> [!NOTE]
> If the database takes more than 100s to start, the backend will fail to connect.

2. Visit the URL given by the frontend service starting, likely [localhost](http://localhost:5173/)
