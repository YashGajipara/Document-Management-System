from pathlib import Path
from fastapi import APIRouter, UploadFile, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.document import Document, DocumentVersion
from app.schemas.document import DocumentOut
from app.services.docs_storage import save_file
from fastapi import HTTPException
from sqlalchemy import select
from app.config import UPLOAD_DIR
from app.models.document import Category
from app.schemas.document import DocumentUpdate
from fastapi.responses import FileResponse
from app.schemas.document import VersionOut
from datetime import date, timedelta
from fastapi import Query
from sqlalchemy import func
from app.schemas.document import DocumentPage
from app.validation import Id, FilterDate, MAX_INT
from datetime import datetime

router = APIRouter(prefix="/documents", tags=["Documents"])

@router.post("", status_code=201, response_model=DocumentOut)
def upload_document(file: UploadFile, db: Session = Depends(get_db)):
    stored_name = save_file(file)
    document = Document(name=file.filename)
    document.versions.append(DocumentVersion(
        version_number=1,
        stored_filename=stored_name,
        file_type=Path(file.filename).suffix.lower(),
        file_size=file.size,
    ))
    db.add(document)
    db.commit()
    db.refresh(document)
    return document

def find_document(document_id: int, db: Session):
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    return document

@router.get("", response_model=DocumentPage)
def list_documents(
    search: str | None = None,
    category_id: int | None = Query(None, ge=1, le=MAX_INT),
    file_type: str | None = None,
    uploaded_from: FilterDate = None,
    uploaded_to: FilterDate = None,
    page: int = Query(1, ge=1, le=MAX_INT),
    size: int = Query(10, ge=1, le=100),    
    db: Session = Depends(get_db),
):
    query = select(Document).where(Document.deleted_at.is_(None))
    if search:
        query = query.where(Document.name.icontains(search, autoescape=True) | Document.tags.icontains(search, autoescape=True))
    if category_id is not None:
        query = query.where(Document.category_id == category_id)
    if file_type: 
        latest = (select(DocumentVersion.document_id,
                         func.max(DocumentVersion.version_number).label("number"))
                  .group_by(DocumentVersion.document_id).subquery())
        query = (query.join(latest, latest.c.document_id == Document.id)
                 .join(DocumentVersion,
                       (DocumentVersion.document_id == Document.id)
                       & (DocumentVersion.version_number == latest.c.number))
                 .where(DocumentVersion.file_type == "." + file_type.lower().lstrip(".")))
    if uploaded_from:
        query = query.where(Document.created_at >= uploaded_from)
    if uploaded_to: 
        query = query.where(Document.created_at < uploaded_to + timedelta(days=1))
    if uploaded_from and uploaded_to and uploaded_from > uploaded_to:
        raise HTTPException(400, "uploaded_from cannot be after uploaded_to")

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(Document.id)
                       .offset((page - 1) * size).limit(size)).all()
    return {"total": total, "page": page, "size": size, "items": items}

@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: Id, db: Session = Depends(get_db)):
    return find_document(document_id, db)

@router.patch("/{document_id}", response_model=DocumentOut)
def update_document(document_id: Id, data: DocumentUpdate, db: Session = Depends(get_db)):
    document = find_document(document_id, db)
    changes = data.model_dump(exclude_unset=True) 
    category_id = changes.get("category_id")
    if category_id is not None and not db.get(Category, category_id):
        raise HTTPException(404, "Category not found")
    for field, value in changes.items():
        setattr(document, field, value)
    db.commit()
    return document

@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: Id, db: Session = Depends(get_db)):
    find_document(document_id, db).deleted_at = datetime.now()
    db.commit()

@router.get("/{document_id}/download")
def download_document(document_id: Id, db: Session = Depends(get_db)):
    document = find_document(document_id, db)
    latest = max(document.versions, key=lambda v: v.version_number)
    path = UPLOAD_DIR / latest.stored_filename
    if not path.exists():
        raise HTTPException(404, "File is missing from storage")
    filename = Path(document.name).stem + latest.file_type
    return FileResponse(path, filename=filename)

@router.post("/{document_id}/versions", status_code=201, response_model=VersionOut)
def upload_version(document_id: Id, file: UploadFile, db: Session = Depends(get_db)):
    document = db.get(Document, document_id, with_for_update=True)
    if not document:
        raise HTTPException(404, "Document not found")
    latest = max(v.version_number for v in document.versions)
    version = DocumentVersion(
        version_number=latest + 1,
        stored_filename=save_file(file),
        file_type=Path(file.filename).suffix.lower(),
        file_size=file.size,
    )
    document.versions.append(version)
    db.commit()
    return version

@router.get("/{document_id}/versions", response_model=list[VersionOut])
def version_history(document_id: Id, db: Session = Depends(get_db)):
    document = find_document(document_id, db)
    return sorted(document.versions, key=lambda v: v.version_number, reverse=True)

@router.get("/{document_id}/versions/latest", response_model=VersionOut)
def latest_version(document_id: Id, db: Session = Depends(get_db)):
    document = find_document(document_id, db)
    return max(document.versions, key=lambda v: v.version_number)

@router.get("/{document_id}/versions/{version_number}/download")
def download_version(document_id: Id, version_number: Id, db: Session = Depends(get_db)):
    document = find_document(document_id, db)
    for v in document.versions:
        if v.version_number == version_number:
            path = UPLOAD_DIR / v.stored_filename
            if not path.exists():
                raise HTTPException(404, "File is missing from storage")
            filename = f"{Path(document.name).stem}_v{version_number}{v.file_type}"
            return FileResponse(path, filename=filename)
    raise HTTPException(404, "Version not found")