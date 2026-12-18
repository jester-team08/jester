from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.test_start import router as test_start_router
from app.config import settings

app = FastAPI(title="Jester API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(test_start_router)
