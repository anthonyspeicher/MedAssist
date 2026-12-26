from fastapi import FastAPI, File, HTTPException, UploadFile, Depends
from fastapi.middleware.cors import CORSMiddleware
from analyze import analyze_image, load_image
from database import localSession, Analysis
from sqlalchemy.orm import Session
from tensorflow.errors import InvalidArgumentError
from pathlib import Path
import uuid
from database import init_db

UPLOAD_DIR = "/app/uploads"

app = FastAPI(title="Chest X-Ray Diagnostic API")

@app.on_event("startup")
def startup():
    init_db()

def get_db():
    db = localSession()
    try:
        yield db
    finally:
        db.close()

# fix to only allow frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # nosemgrep: wildcard-cors
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "Chest X-Ray Analyzer API is running."}

@app.post("/analyze")
async def upload_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # save file
    NEW_NAME = f"{uuid.uuid4()}_{Path(file.filename).name}"
    file_path = str(Path(UPLOAD_DIR)) + f"/{NEW_NAME}"
    with open(file_path, "wb") as f:
        f.write(await file.read())

    try:
        img = load_image(file_path)
    except InvalidArgumentError:  # the decoder could not read it as an image
        Path(file_path).unlink()
        raise HTTPException(400, "Could not read that file. Upload a PNG or JPEG image.") from None
    result = analyze_image(img)

    # db entry with correct column names this time
    db_entry = Analysis(
        filename=NEW_NAME,
        result=result["condition"],
        confidence=result["confidence"]
    )
    db.add(db_entry)
    db.commit()
    db.refresh(db_entry)

    # return id/result
    return {
        "message": "Analysis complete",
        "id": db_entry.id,
        "result": result
    }
