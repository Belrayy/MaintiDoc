from fastapi import FastAPI

from maintidoc.api.routes import router

app = FastAPI(title="MaintiDoc", version="0.1.0")
app.include_router(router)
