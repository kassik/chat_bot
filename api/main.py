from fastapi import FastAPI
from .routers import settings_router, inference

app = FastAPI(title="ModBot API")

app.include_router(settings_router.router)
app.include_router(inference.router)

@app.get("/")
async def root():
    return {"status": "ok"}
