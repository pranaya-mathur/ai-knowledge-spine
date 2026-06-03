import sys
from pathlib import Path

# Ensure shared ollama_client is importable before route modules load.
_shared = Path(__file__).resolve().parents[3] / "shared"
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from fastapi import FastAPI

from app.api.routes.gateway import router as gateway_router
from app.core.config import get_settings


settings = get_settings()
app = FastAPI(title=settings.app_name)


@app.get("/healthz")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(gateway_router)
