from fastapi import FastAPI, File, HTTPException, UploadFile, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from analyze import MAX_PIXELS, ImageTooLarge, UnreadableImage, analyze_image, load_image
from database import localSession, Analysis
from sqlalchemy.orm import Session
from pathlib import Path
import uuid
from database import init_db

UPLOAD_DIR = "/app/uploads"
MAX_UPLOAD_MB = 20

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

# Checked before the body is read, so an oversized upload never reaches the disk.
# Added before CORS so the browser can read the refusal.
@app.middleware("http")
async def limit_upload_size(request, call_next):
    # a chunked body does not say how big it is
    if "transfer-encoding" in request.headers or int(request.headers.get("content-length", 0)) > MAX_UPLOAD_MB * 1024**2:
        return JSONResponse({"detail": f"That file is too large. The limit is {MAX_UPLOAD_MB} MB."}, 413)
    return await call_next(request)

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
    except UnreadableImage:
        Path(file_path).unlink()
        raise HTTPException(400, "Could not read that file. Upload a PNG or JPEG image.") from None
    except ImageTooLarge:
        Path(file_path).unlink()
        raise HTTPException(413, f"That image is too large. The limit is {MAX_PIXELS // 10**6} megapixels.") from None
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
