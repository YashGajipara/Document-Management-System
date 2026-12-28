import shutil, uuid
from pathlib import Path
from fastapi import UploadFile, HTTPException
from app.config import UPLOAD_DIR, ALLOWED_EXTENSIONS, MAX_FILE_SIZE

def save_file(file: UploadFile) -> str:
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "File type not allowed")
    if file.size > MAX_FILE_SIZE:
        raise HTTPException(413, "File too large")
    if file.size == 0:
        raise HTTPException(400, "File is empty")

    UPLOAD_DIR.mkdir(exist_ok=True)
    stored_name = f"{uuid.uuid4()}{ext}"
    with open(UPLOAD_DIR / stored_name, "wb") as out:
        shutil.copyfileobj(file.file, out)
    return stored_name