from __future__ import annotations

from fastapi import FastAPI

from api.routes import hubs, metrics, validation


app = FastAPI(title="oil-supply-osint")


@app.get("/")
def root():
    return {"status": "ok"}


app.include_router(hubs.router)
app.include_router(metrics.router)
app.include_router(validation.router)
