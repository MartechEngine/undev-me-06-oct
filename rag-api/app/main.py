from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routes import router as api_router
from .middleware import RequestIDMiddleware

app = FastAPI(title="RAG API", version="0.1.0")

# Basic CORS for local dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Attach request ID middleware for traceability
app.add_middleware(RequestIDMiddleware)

@app.get("/")
def root():
    return {"service": "rag-api", "status": "ok"}

app.include_router(api_router, prefix="")
