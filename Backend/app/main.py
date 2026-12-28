from fastapi import FastAPI, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from app.routers import documents, categories, features

app = FastAPI(title="Document Management API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router, dependencies=[Depends(features.guard)])
app.include_router(categories.router, dependencies=[Depends(features.guard)])
app.include_router(features.auth)
app.include_router(features.router)

@app.exception_handler(RequestValidationError)
def invalid_input(request, exc):
    message = "; ".join(f"{e['loc'][-1]}: {e['msg']}" for e in exc.errors())
    return JSONResponse(status_code=422, content={"detail": message})

@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/docs")