from fastapi import FastAPI

from maintidoc.api.routes import router
from maintidoc.config import settings
from maintidoc.security.rate_limit import RateLimitMiddleware

app = FastAPI(title="MaintiDoc", version="0.1.0")
app.add_middleware(
    RateLimitMiddleware,
    limit=settings.rate_limit_requests,
    window_seconds=settings.rate_limit_window_seconds,
)
app.include_router(router)
