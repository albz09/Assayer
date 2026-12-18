from fastapi import FastAPI
from starlette.middleware.base import BaseHTTPMiddleware

import app.models
from app.database import Base, engine
from app.routes import admin, assay, auth, backups, library, search, services

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Assayer Enterprise API",
    version="1.0",
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response


app.add_middleware(SecurityHeadersMiddleware)

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(assay.router)
app.include_router(library.router)
app.include_router(search.router)
app.include_router(backups.router)
app.include_router(services.router)


@app.get("/health")
def health():
    return {
        "status": "online",
        "service": "assayer-api",
    }


from app.token_refresh import router as token_refresh_router
app.include_router(token_refresh_router)
