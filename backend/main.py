"""
KelanaAI API: app setup only.

    routers/    HTTP endpoints, one file per topic
    services/   business rules, AI and documents
    schemas/    request bodies and input limits
    models/     database tables
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from database import init_db
from rate_limit import limiter
from routers import auth, conversations, reference, trips

# Swagger/OpenAPI is on only in local dev (ENV=development). Anywhere else - any
# deploy - it's off so the public API exposes no endpoint catalog.
_docs = "/docs" if os.getenv("ENV") == "development" else None
app = FastAPI(
    docs_url=_docs,
    redoc_url=None,
    openapi_url="/openapi.json" if _docs else None,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# The Next.js frontend runs on its own origin, so the browser needs permission
# to call this API from there. In production set CORS_ORIGINS to the deployed
# frontend URL(s), comma-separated.
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

for module in (auth, trips, conversations, reference):
    app.include_router(module.router)


@app.get("/")
def home():
    return {"messages": "Welcome to KelanaAI"}


@app.get("/health")
def health_check():
    return {"status": "ok"}
