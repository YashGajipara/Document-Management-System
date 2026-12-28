from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.validation import Id
from app.database import get_db
from app.models.document import Category, Document
from app.schemas.category import CategoryIn, CategoryOut

router = APIRouter(prefix="/categories", tags=["Categories"])

def find_category(category_id: int, db: Session):
    category = db.get(Category, category_id)
    if not category:
        raise HTTPException(404, "Category not found")
    return category

def check_name_free(name: str, db: Session):
    if db.scalar(select(Category).where(Category.name == name)):
        raise HTTPException(409, "Category already exists")

@router.post("", status_code=201, response_model=CategoryOut)
def create_category(data: CategoryIn, db: Session = Depends(get_db)):
    check_name_free(data.name, db)
    category = Category(name=data.name)
    db.add(category)
    db.commit()
    return category

@router.get("", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.scalars(select(Category).order_by(Category.id)).all()

@router.put("/{category_id}", response_model=CategoryOut)
def update_category(category_id: Id, data: CategoryIn, db: Session = Depends(get_db)):
    category = find_category(category_id, db)
    if data.name != category.name:
        check_name_free(data.name, db)
    category.name = data.name
    db.commit()
    return category

@router.delete("/{category_id}", status_code=204)
def delete_category(category_id: Id, db: Session = Depends(get_db)):
    category = find_category(category_id, db)
    if db.scalar(select(Document).where(Document.category_id == category_id).limit(1)):
        raise HTTPException(409, "Category is used by documents")
    db.delete(category)
    db.commit()