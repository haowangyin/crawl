from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import analysis, auth, contents, crawl, sites, system, users
from app.core.config import get_settings


settings = get_settings()
web_dir = Path(__file__).parent / "web"

app = FastAPI(title=settings.app_name, version="0.1.0")
app.mount("/assets", StaticFiles(directory=web_dir / "assets"), name="assets")

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/v1", tags=["users"])
app.include_router(sites.router, prefix="/api/v1", tags=["sites"])
app.include_router(crawl.router, prefix="/api/v1/crawl", tags=["crawl"])
app.include_router(contents.router, prefix="/api/v1", tags=["contents"])
app.include_router(analysis.router, prefix="/api/v1", tags=["analysis"])
app.include_router(system.router, prefix="/api/v1/system", tags=["system"])


@app.get("/")
def root() -> FileResponse:
    return FileResponse(web_dir / "index.html")


@app.get("/health")
def health() -> dict:
    return {"message": f"{settings.app_name} is running", "environment": settings.app_env}
