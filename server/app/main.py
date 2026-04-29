import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import evaluate, convert

app = FastAPI(
    title="Financial Calculator API",
    description="Server-side financial expression evaluation and unit conversion",
    version="1.0.0",
)

# CORS — allow the Vite dev server by default; override via env in production
_raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173")
origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(evaluate.router)
app.include_router(convert.router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
