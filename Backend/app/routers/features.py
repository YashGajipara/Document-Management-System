import hashlib, hmac, os, time
from datetime import datetime, timedelta
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.config import UPLOAD_DIR
from app.database import get_db
from app.models.document import Activity, Category, Document, DocumentVersion, User
from app.routers.documents import find_document

load_dotenv()
SECRET = os.environ["SECRET_KEY"].encode()

def hash_password(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()

def sign(text: str) -> str:
    return hmac.new(SECRET, text.encode(), hashlib.sha256).hexdigest()

def current_user(request: Request) -> tuple[str, str]:
    try:
        name, role, expires, signature = request.cookies["session"].split(".")
        expected = sign(f"{name}.{role}.{expires}")
        if hmac.compare_digest(signature, expected) and int(expires) > time.time():
            return name, role
    except (KeyError, ValueError, TypeError):
        pass
    raise HTTPException(401, "Please log in")

def guard(request: Request, user: tuple = Depends(current_user), db: Session = Depends(get_db)):
    name, role = user
    if request.method == "DELETE" and role != "admin":
        raise HTTPException(403, "Only admin can delete")
    yield
    path = request.url.path
    if request.method != "GET" or path.endswith(("/download", "/preview")):
        db.add(Activity(user=name, action=f"{request.method} {path}"))
        db.commit()

auth = APIRouter(tags=["Login"])
router = APIRouter(tags=["Extras"], dependencies=[Depends(guard)])

class Login(BaseModel):
    username: str
    password: str

class Register(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern="^[A-Za-z0-9_]+$")
    password: str = Field(min_length=8, max_length=100)

class Text(BaseModel):
    text: str = Field(max_length=200)

@auth.post("/register", status_code=201)
def register(data: Register, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.username == data.username)):
        raise HTTPException(409, "Username already taken")
    salt = os.urandom(16)
    stored = f"{salt.hex()}:{hash_password(data.password, salt)}"
    db.add(User(username=data.username, password_hash=stored))
    db.commit()
    return {"username": data.username}

@auth.post("/login")
def login(data: Login, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == data.username))
    if user:
        salt, saved = user.password_hash.split(":")
        if hmac.compare_digest(hash_password(data.password, bytes.fromhex(salt)), saved):
            value = f"{user.username}.{user.role}.{int(time.time()) + 8 * 3600}"
            response.set_cookie("session", f"{value}.{sign(value)}", httponly=True, samesite="lax")
            return {"username": user.username, "role": user.role}
    raise HTTPException(401, "Wrong username or password")

@auth.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie("session")

@router.get("/trash")
def trash(db: Session = Depends(get_db)):
    limit = datetime.now() - timedelta(days=30)
    result, expired = [], []
    for doc in db.scalars(select(Document).where(Document.deleted_at.is_not(None))):
        if doc.deleted_at < limit:  # older than 30 days: remove for good
            expired += [v.stored_filename for v in doc.versions]
            db.delete(doc)
        else:
            result.append({"id": doc.id, "name": doc.name})
    db.commit()
    for name in expired:
        (UPLOAD_DIR / name).unlink(missing_ok=True)
    return result

@router.post("/trash/{document_id}/restore")
def restore(document_id: int, db: Session = Depends(get_db)):
    doc = db.get(Document, document_id)
    if not doc or not doc.deleted_at:
        raise HTTPException(404, "Not in trash")
    doc.deleted_at = None
    db.commit()
    return {"id": doc.id}

@router.put("/documents/{document_id}/tags")
def set_tags(document_id: int, data: Text, db: Session = Depends(get_db)):
    find_document(document_id, db).tags = data.text.strip()
    db.commit()

@router.put("/documents/{document_id}/versions/{number}/note")
def set_note(document_id: int, number: int, data: Text, db: Session = Depends(get_db)):
    for version in find_document(document_id, db).versions:
        if version.version_number == number:
            version.note = data.text.strip()
            db.commit()
            return
    raise HTTPException(404, "Version not found")

@router.get("/documents/{document_id}/preview")
def preview(document_id: int, db: Session = Depends(get_db)):
    latest = max(find_document(document_id, db).versions, key=lambda v: v.version_number)
    types = {".pdf": "application/pdf", ".txt": "text/plain"}
    path = UPLOAD_DIR / latest.stored_filename
    if latest.file_type not in types or not path.exists():
        raise HTTPException(400, "Preview is only for available PDF and TXT files")
    return FileResponse(path, media_type=types[latest.file_type], content_disposition_type="inline")

@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    live = Document.deleted_at.is_(None)
    per_category = db.execute(
        select(Category.name, func.count(Document.id))
        .outerjoin(Document, (Document.category_id == Category.id) & live)
        .group_by(Category.name)).all()
    return {
        "documents": db.scalar(select(func.count(Document.id)).where(live)),
        "bytes": db.scalar(select(func.coalesce(func.sum(DocumentVersion.file_size), 0))),
        "categories": [{"name": n, "count": c} for n, c in per_category],
    }

@router.get("/activity")
def activity(db: Session = Depends(get_db)):
    rows = db.scalars(select(Activity).order_by(Activity.id.desc()).limit(20))
    return [{"user": a.user, "action": a.action, "at": a.at} for a in rows]
