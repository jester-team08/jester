import logging

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import errors, personas, tests, workspaces
from app.api.deps import get_cipher
from app.config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

get_cipher()  # staging without CREDENTIAL_KEY stops here, not at the first request

app = FastAPI(
    title="Jester API",
    version="0.1.0",
    description="First Increment: SRS-UC-05, 07, 08, 09, 10 and 27.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

errors.install(app)

api = APIRouter(prefix="/api/v1")
api.include_router(workspaces.router)
api.include_router(personas.router)
api.include_router(tests.router)
app.include_router(api)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}
