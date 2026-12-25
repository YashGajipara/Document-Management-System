from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import Base, engine
from app.models import document
from app.routers import documents, categories
from fastapi.responses import RedirectResponse


Base.metadata.create_all(engine)

app = FastAPI(title="Document Management API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(documents.router)
app.include_router(categories.router)   


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/docs")